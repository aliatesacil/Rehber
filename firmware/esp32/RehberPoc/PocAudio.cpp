#include "PocAudio.h"
#include <LittleFS.h>
#include <driver/ledc.h>
#include <esp_heap_caps.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/semphr.h>
#include <freertos/task.h>
#include <math.h>
#include "mp3dec.h"   // libhelix-mp3, part of the esp32 core's IDF libraries (used by ESP_I2S::playMP3)
#include "../../poc/PromptPack.h"
#include "PocBoard.h"
#if REHBER_BOARD_V14
#include <driver/i2s_std.h>
#include "PocBus.h"
#endif

namespace poc_audio {
namespace {
using rehber::poc::Prompt;
using rehber::poc::PromptTone;
using rehber::system::EarconSpec;
namespace board = poc_board;
// The ESP32-S3 has only the low-speed LEDC group.
#if SOC_LEDC_SUPPORT_HS_MODE
constexpr ledc_mode_t kLedcMode = LEDC_HIGH_SPEED_MODE;
#else
constexpr ledc_mode_t kLedcMode = LEDC_LOW_SPEED_MODE;
#endif

constexpr uint32_t kRate = 16000;
constexpr uint32_t kRing = 4096;                        // 256 ms of samples
#if REHBER_BOARD_V14
constexpr uint16_t kIdle = 0;                           // the ring holds signed samples here
#else
constexpr uint16_t kIdle = 1u << (board::AUDIO_BITS - 1);
#endif
constexpr size_t kMaxClip = 96 * 1024;

uint16_t ring_[kRing];
volatile uint32_t head_ = 0, tail_ = 0;                // producer writes head_, the ISR moves tail_
volatile bool flush_ = false;
volatile uint16_t last_ = kIdle;
uint8_t channel_ = 2;
volatile uint16_t gainQ8_ = 160;
volatile uint32_t gen_ = 0;                             // stop() bumps it: older work is dropped
volatile bool playing_ = false, answerDone_ = false;
// Deney B trace: when the playing answer's first sample and first loud sample (~-30 dBFS: the first syllable) reach
// the speaker, i.e. push time + what is queued ahead of them in the ring. 0 = not yet.
volatile uint32_t answerStartMs_ = 0, answerVoiceMs_ = 0;
constexpr int16_t kVoiceLevel = 1000;
bool fsOk_ = false;
uint8_t* answer_ = nullptr;
size_t answerLen_ = 0;
SemaphoreHandle_t answerLock_ = nullptr;
QueueHandle_t q_ = nullptr;
#if !REHBER_BOARD_V14
hw_timer_t* timer_ = nullptr;
#endif
int16_t pcm_[MAX_NCHAN * MAX_NGRAN * MAX_NSAMP];

enum class Kind : uint8_t { Prompt = 0, Earcon, Answer };
struct Req {
  Kind kind;
  uint8_t prompt;
  bool replay;
  EarconSpec earcon;
  uint32_t gen;
};

#if REHBER_BOARD_V14
i2s_chan_handle_t tx_ = nullptr;
volatile bool clocks_ = false;

// The ring -> I2S1 (MAX98357A, both slots the same). DMA holds at most 32 ms and sends zeros when it runs dry.
void feeder(void*) {
  int16_t out[2 * 64];
  for (;;) {
    if (flush_) {
      tail_ = head_;
      flush_ = false;
    }
    size_t n = 0;
    while (clocks_ && n < 64 && tail_ != head_) {
      out[2 * n] = out[2 * n + 1] = int16_t(ring_[tail_]);
      tail_ = (tail_ + 1u) % kRing;
      ++n;
    }
    size_t sent = 0;
    if (n) i2s_channel_write(tx_, out, n * 4, &sent, pdMS_TO_TICKS(50));
    else vTaskDelay(1);
  }
}

bool openI2s() {
  i2s_chan_config_t cc = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_1, I2S_ROLE_MASTER);   // I2S0 is the PDM microphone's
  cc.dma_desc_num = 4;
  cc.dma_frame_num = 128;
  cc.auto_clear_after_cb = true;
  if (i2s_new_channel(&cc, &tx_, nullptr) != ESP_OK) return false;
  i2s_std_config_t sc{};
  sc.clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(kRate);
  sc.slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO);
  sc.gpio_cfg.mclk = I2S_GPIO_UNUSED;
  sc.gpio_cfg.bclk = gpio_num_t(board::I2S_BCLK);
  sc.gpio_cfg.ws = gpio_num_t(board::I2S_LRCK);
  sc.gpio_cfg.dout = gpio_num_t(board::I2S_DOUT);
  sc.gpio_cfg.din = I2S_GPIO_UNUSED;
  return i2s_channel_init_std_mode(tx_, &sc) == ESP_OK;
}
#else
void onTick() {
  if (flush_) {
    tail_ = head_;
    flush_ = false;
  }
  uint16_t d = kIdle;
  if (tail_ != head_) {
    d = ring_[tail_];
    tail_ = (tail_ + 1u) % kRing;
  }
  if (d == last_) return;
  last_ = d;
  ledc_set_duty(kLedcMode, ledc_channel_t(channel_ % 8u), d);
  ledc_update_duty(kLedcMode, ledc_channel_t(channel_ % 8u));
}
#endif

// Blocks while the ring is full; false when the request was stopped.
bool push(int16_t s, uint32_t gen) {
#if REHBER_BOARD_V14
  const uint16_t d = uint16_t(int16_t(int32_t(s) * int32_t(gainQ8_) / 256));
#else
  const uint16_t d = board::audioDuty(s, gainQ8_);
#endif
  for (;;) {
    if (gen != gen_) return false;
    const uint32_t next = (head_ + 1u) % kRing;
    if (next != tail_) {
      ring_[head_] = d;
      head_ = next;
      return true;
    }
    vTaskDelay(1);
  }
}

bool tone(float f0, float f1, uint16_t ms, uint16_t gapMs, float amp, uint32_t gen) {
  const uint32_t n = uint32_t(ms) * kRate / 1000u, ramp = kRate / 200u;   // 5 ms fade in/out: no clicks
  float phase = 0.0f;
  for (uint32_t i = 0; i < n; ++i) {
    const float f = f0 + (f1 - f0) * float(i) / float(n ? n : 1u);
    phase += 6.2831853f * f / float(kRate);
    if (phase > 6.2831853f) phase -= 6.2831853f;
    float env = 1.0f;
    if (i < ramp) env = float(i) / float(ramp);
    else if (n - i < ramp) env = float(n - i) / float(ramp);
    if (!push(int16_t(sinf(phase) * env * amp * 32767.0f), gen)) return false;
  }
  for (uint32_t i = 0; i < uint32_t(gapMs) * kRate / 1000u; ++i)
    if (!push(0, gen)) return false;
  return true;
}

bool playEarcon(const EarconSpec& e, uint32_t gen) {
  const float amp = 0.7f * float(e.volumePermille ? e.volumePermille : 500u) / 1000.0f;
  for (uint8_t p = 0; p < (e.pulses ? e.pulses : 1u); ++p)
    if (!tone(e.freqHz, e.freqEndHz ? e.freqEndHz : e.freqHz, e.durationMs, e.gapMs, amp, gen)) return false;
  return true;
}

bool promptTone(Prompt p, uint32_t gen) {
  switch (rehber::poc::promptTone(p)) {
    case PromptTone::Ok: return tone(660, 660, 90, 40, 0.5f, gen) && tone(880, 880, 120, 0, 0.5f, gen);
    case PromptTone::Warn: return tone(880, 880, 110, 50, 0.6f, gen) && tone(560, 560, 160, 0, 0.6f, gen);
    case PromptTone::Alarm:
      for (int i = 0; i < 3; ++i)
        if (!tone(1000, 1000, 90, 60, 0.8f, gen)) return false;
      return true;
    default: return tone(740, 740, 120, 0, 0.5f, gen);
  }
}

// Milliseconds until a sample pushed now is heard (what is still queued in the ring).
uint32_t ringDelayMs() { return ((head_ + kRing - tail_) % kRing) * 1000u / kRate; }

// Decodes an MP3 into the ring; mono or stereo (averaged), resampled to 16 kHz by sample-and-hold.
// trace: note the answer's first and first loud sample (answerStartMs_ / answerVoiceMs_).
bool playMp3(uint8_t* data, size_t len, uint32_t gen, bool trace = false) {
  HMP3Decoder dec = MP3InitDecoder();
  if (!dec) return false;
  uint8_t* p = data;
  int left = int(len);
  uint64_t outCount = 0, inCount = 0;
  bool ok = true;
  while (left > 0 && gen == gen_) {
    const int off = MP3FindSyncWord(p, left);
    if (off < 0) break;
    p += off;
    left -= off;
    const int err = MP3Decode(dec, &p, &left, pcm_, 0);
    if (err == ERR_MP3_INDATA_UNDERFLOW) break;
    if (err == ERR_MP3_MAINDATA_UNDERFLOW) continue;   // needs the next frame's main data
    if (err != ERR_MP3_NONE) {                          // damaged frame: skip a byte and resync
      if (left > 0) { ++p; --left; }
      continue;
    }
    MP3FrameInfo fi;
    MP3GetLastFrameInfo(dec, &fi);
    const int ch = fi.nChans > 1 ? 2 : 1;
    const uint32_t sr = fi.samprate > 0 ? uint32_t(fi.samprate) : kRate;
    for (int i = 0; i + ch - 1 < fi.outputSamps && ok; i += ch) {
      const int16_t s = ch == 2 ? int16_t((int32_t(pcm_[i]) + pcm_[i + 1]) / 2) : pcm_[i];
      ++inCount;
      if (trace) {
        if (!answerStartMs_) answerStartMs_ = millis() + ringDelayMs();
        if (!answerVoiceMs_ && (s > kVoiceLevel || s < -kVoiceLevel)) {
          answerVoiceMs_ = millis() + ringDelayMs();
          trace = false;
        }
      }
      while (outCount * sr < inCount * kRate && ok) {
        ok = push(s, gen);
        ++outCount;
      }
    }
    if (!ok) break;
  }
  MP3FreeDecoder(dec);
  return outCount > 0 || gen != gen_;   // false: nothing in it could be decoded
}

// `n` bytes at `offset` of an open file in a PSRAM buffer (the caller frees it), or nullptr.
uint8_t* readSpan(File& f, size_t offset, size_t n) {
  if (n == 0 || n > kMaxClip || !f.seek(offset)) return nullptr;
  uint8_t* buf = static_cast<uint8_t*>(heap_caps_malloc(n, MALLOC_CAP_SPIRAM));
  if (buf && f.read(buf, n) != n) {
    heap_caps_free(buf);
    buf = nullptr;
  }
  return buf;
}

// Plays and frees a clip read by readSpan (the file is already closed); false for nullptr.
bool playBuffer(uint8_t* buf, size_t n, uint32_t gen) {
  if (!buf) return false;
  const bool ok = playMp3(buf, n, gen);
  heap_caps_free(buf);
  return ok;
}

// The clip from the one-file pack "/prompts.rpk" (firmware/poc/PromptPack.h).
bool playPackClip(Prompt p, uint32_t gen) {
  namespace pack = rehber::poc::pack;
  if (!LittleFS.exists(pack::kPath)) return false;
  File f = LittleFS.open(pack::kPath, "r");
  if (!f) return false;
  const size_t size = f.size();
  uint8_t head[pack::kHeaderBytes], entry[pack::kEntryBytes];
  size_t at = 0;
  pack::Span span;
  uint8_t* buf = nullptr;
  const uint16_t count = f.read(head, sizeof head) == sizeof head ? pack::entryCount(head, sizeof head, size) : 0;
  if (count && pack::entryAt(unsigned(p), count, at) && f.seek(at) && f.read(entry, sizeof entry) == sizeof entry &&
      pack::parseEntry(entry, size, count, kMaxClip, span)) {
    buf = readSpan(f, span.offset, span.length);
  }
  f.close();
  return playBuffer(buf, span.length, gen);
}

// A loose clip "/p/NN.mp3" (images made before 9 Dec 2026).
bool playLooseClip(Prompt p, uint32_t gen) {
  char path[16];
  snprintf(path, sizeof path, "/p/%02u.mp3", unsigned(p));
  if (!LittleFS.exists(path)) return false;
  File f = LittleFS.open(path, "r");
  if (!f) return false;
  const size_t n = f.size();
  uint8_t* buf = readSpan(f, 0, n);
  f.close();
  return playBuffer(buf, n, gen);
}

bool playClip(Prompt p, uint32_t gen) {
  return fsOk_ && (playPackClip(p, gen) || playLooseClip(p, gen));
}

#if REHBER_BOARD_V13
board::AmpPower amp_;   // audio task only
#if REHBER_BOARD_V14
volatile bool ampHeld_ = false, ampOn_ = false;
void ampLine() {   // switching it joins or parts the pulse sensor's wires: only between two transfers on the bus
  poc_hw::BusGuard quiet;
  digitalWrite(board::AMP_ON, ampOn_ || ampHeld_ ? HIGH : LOW);
}
#endif
void ampStep(bool sounding) {
  const bool on = amp_.on(sounding, millis());
#if REHBER_BOARD_V14   // clocks before the amplifier, the amplifier off before the clocks stop
  if (on && !clocks_) clocks_ = i2s_channel_enable(tx_) == ESP_OK;
  if (on != ampOn_) {
    ampOn_ = on;
    ampLine();
  }
#else
  digitalWrite(board::AMP_ON, on ? HIGH : LOW);
#endif
#if REHBER_BOARD_V14
  if (!on && clocks_) {
    clocks_ = false;
    vTaskDelay(pdMS_TO_TICKS(60));   // the feeder's last write has ended
    i2s_channel_disable(tx_);
  }
#endif
}
// Feeds the amplifier and waits until it can be heard: the first syllable must not be lost.
void ampWake() {
  do {
    ampStep(true);
    if (amp_.ready(millis())) return;
    vTaskDelay(pdMS_TO_TICKS(5));
  } while (true);
}
#endif

void task(void*) {
  Req r;
  for (;;) {
#if REHBER_BOARD_V13
    if (xQueueReceive(q_, &r, pdMS_TO_TICKS(100)) != pdTRUE) {
      ampStep(false);
      continue;
    }
#else
    if (xQueueReceive(q_, &r, portMAX_DELAY) != pdTRUE) continue;
#endif
    if (r.gen != gen_) {
      if (r.kind == Kind::Answer) answerDone_ = true;
      continue;
    }
    playing_ = true;
#if REHBER_BOARD_V13
    ampWake();
#endif
    switch (r.kind) {
      case Kind::Earcon: playEarcon(r.earcon, r.gen); break;
      case Kind::Prompt:
        if (!playClip(Prompt(r.prompt), r.gen)) promptTone(Prompt(r.prompt), r.gen);
        break;
      case Kind::Answer: {
        bool heard = false;
        if (xSemaphoreTake(answerLock_, pdMS_TO_TICKS(100)) == pdTRUE) {
          answerStartMs_ = 0;
          answerVoiceMs_ = 0;
          heard = answer_ && answerLen_ && playMp3(answer_, answerLen_, r.gen, true);
          xSemaphoreGive(answerLock_);
        }
        // An answer without a sound looks like "there is nothing here" to somebody who cannot see.
        if (!heard && !playClip(Prompt::ReadFailed, r.gen)) promptTone(Prompt::ReadFailed, r.gen);
        break;
      }
    }
    while (head_ != tail_ && r.gen == gen_) vTaskDelay(2);   // let the ring drain before "done"
#if REHBER_BOARD_V13
    ampStep(true);   // the hold time runs from the last sample
#endif
    if (r.kind == Kind::Answer) answerDone_ = true;
    playing_ = false;
  }
}

void enqueue(const Req& r) {
  if (q_) xQueueSend(q_, &r, 0);
}
}  // namespace

bool begin(uint8_t pin, uint8_t ledcChannel) {
  channel_ = ledcChannel;
#if REHBER_BOARD_V13
  pinMode(board::AMP_ON, OUTPUT);
  digitalWrite(board::AMP_ON, LOW);
#endif
#if REHBER_BOARD_V14
  (void)pin;
  if (!openI2s()) return false;
#else
  // 80 MHz / 2^10 = 78.125 kHz: the carrier the RC filter removes (EspCamBoard.h).
  if (!ledcAttachChannel(pin, 80000000u >> board::AUDIO_BITS, board::AUDIO_BITS, ledcChannel)) return false;
  ledcWriteChannel(ledcChannel, kIdle);
#endif
  fsOk_ = LittleFS.begin(false);
  answerLock_ = xSemaphoreCreateMutex();
  q_ = xQueueCreate(12, sizeof(Req));
  if (!answerLock_ || !q_) return false;
  if (xTaskCreatePinnedToCore(task, "poc_audio", 6144, nullptr, 2, nullptr, 1) != pdPASS) return false;
#if REHBER_BOARD_V14
  return xTaskCreatePinnedToCore(feeder, "poc_i2s", 3072, nullptr, 3, nullptr, 1) == pdPASS;
#else
  timer_ = timerBegin(16000000u);             // 16 MHz tick, alarm every 1000 ticks = 16 kHz
  if (!timer_) return false;
  timerAttachInterrupt(timer_, &onTick);
  timerAlarm(timer_, 1000, true, 0);
  return true;
#endif
}

#if REHBER_BOARD_V14
void holdAmp(bool on) {
  ampHeld_ = on;
  ampLine();
}
#endif

void prompt(Prompt p) { enqueue(Req{Kind::Prompt, uint8_t(p), false, {}, gen_}); }
void earcon(const EarconSpec& e) { enqueue(Req{Kind::Earcon, 0, false, e, gen_}); }
void playAnswer(bool replay) { enqueue(Req{Kind::Answer, 0, replay, {}, gen_}); }

void stop() {
  gen_ = gen_ + 1u;
  if (q_) xQueueReset(q_);
  flush_ = true;
}

void setVolume(rehber::system::VolumeLevel v) {
  gainQ8_ = v == rehber::system::VolumeLevel::Low ? 96 : v == rehber::system::VolumeLevel::Medium ? 160 : 256;
}

void adoptAnswer(uint8_t* mp3, size_t len) {
  if (!answerLock_ || xSemaphoreTake(answerLock_, pdMS_TO_TICKS(500)) != pdTRUE) {
    heap_caps_free(mp3);
    return;
  }
  if (answer_) {
    memset(answer_, 0, answerLen_);   // read text is private: do not leave it in PSRAM
    heap_caps_free(answer_);
  }
  answer_ = mp3;
  answerLen_ = mp3 ? len : 0;
  xSemaphoreGive(answerLock_);
}

bool busy() { return playing_ || (q_ && uxQueueMessagesWaiting(q_) > 0) || head_ != tail_; }

bool takeAnswerDone() {
  if (!answerDone_) return false;
  answerDone_ = false;
  return true;
}

uint32_t answerStartMs() { return answerStartMs_; }
uint32_t answerVoiceMs() { return answerVoiceMs_; }

bool clipsAvailable() { return fsOk_ && (LittleFS.exists(rehber::poc::pack::kPath) || LittleFS.exists("/p")); }

}  // namespace poc_audio
