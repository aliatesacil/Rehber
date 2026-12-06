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

namespace poc_audio {
namespace {
using rehber::poc::Prompt;
using rehber::poc::PromptTone;
using rehber::system::EarconSpec;
namespace board = rehber::poc::espcam;

constexpr uint32_t kRate = 16000;
constexpr uint32_t kRing = 4096;                        // 256 ms of samples
constexpr uint16_t kIdle = 1u << (board::AUDIO_BITS - 1);
constexpr size_t kMaxClip = 96 * 1024;

uint16_t ring_[kRing];
volatile uint32_t head_ = 0, tail_ = 0;                // producer writes head_, the ISR moves tail_
volatile bool flush_ = false;
volatile uint16_t last_ = kIdle;
uint8_t channel_ = 2;
volatile uint16_t gainQ8_ = 160;
volatile uint32_t gen_ = 0;                             // stop() bumps it: older work is dropped
volatile bool playing_ = false, answerDone_ = false;
bool fsOk_ = false;
uint8_t* answer_ = nullptr;
size_t answerLen_ = 0;
SemaphoreHandle_t answerLock_ = nullptr;
QueueHandle_t q_ = nullptr;
hw_timer_t* timer_ = nullptr;
int16_t pcm_[MAX_NCHAN * MAX_NGRAN * MAX_NSAMP];

enum class Kind : uint8_t { Prompt = 0, Earcon, Answer };
struct Req {
  Kind kind;
  uint8_t prompt;
  bool replay;
  EarconSpec earcon;
  uint32_t gen;
};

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
  ledc_set_duty(LEDC_HIGH_SPEED_MODE, ledc_channel_t(channel_ % 8u), d);
  ledc_update_duty(LEDC_HIGH_SPEED_MODE, ledc_channel_t(channel_ % 8u));
}

// Blocks while the ring is full; false when the request was stopped.
bool push(int16_t s, uint32_t gen) {
  const uint16_t d = board::audioDuty(s, gainQ8_);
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

// Decodes an MP3 into the ring; mono or stereo (averaged), resampled to 16 kHz by sample-and-hold.
bool playMp3(uint8_t* data, size_t len, uint32_t gen) {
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
      while (outCount * sr < inCount * kRate && ok) {
        ok = push(s, gen);
        ++outCount;
      }
    }
    if (!ok) break;
  }
  MP3FreeDecoder(dec);
  return ok;
}

bool playClip(Prompt p, uint32_t gen) {
  if (!fsOk_) return false;
  char path[16];
  snprintf(path, sizeof path, "/p/%02u.mp3", unsigned(p));
  if (!LittleFS.exists(path)) return false;
  File f = LittleFS.open(path, "r");
  if (!f) return false;
  const size_t n = f.size();
  if (n == 0 || n > kMaxClip) return false;
  uint8_t* buf = static_cast<uint8_t*>(heap_caps_malloc(n, MALLOC_CAP_SPIRAM));
  if (!buf) return false;
  const bool read = f.read(buf, n) == n;
  f.close();
  if (read) playMp3(buf, n, gen);
  heap_caps_free(buf);
  return read;
}

void task(void*) {
  Req r;
  for (;;) {
    if (xQueueReceive(q_, &r, portMAX_DELAY) != pdTRUE) continue;
    if (r.gen != gen_) {
      if (r.kind == Kind::Answer) answerDone_ = true;
      continue;
    }
    playing_ = true;
    switch (r.kind) {
      case Kind::Earcon: playEarcon(r.earcon, r.gen); break;
      case Kind::Prompt:
        if (!playClip(Prompt(r.prompt), r.gen)) promptTone(Prompt(r.prompt), r.gen);
        break;
      case Kind::Answer:
        if (xSemaphoreTake(answerLock_, pdMS_TO_TICKS(100)) == pdTRUE) {
          if (answer_ && answerLen_) playMp3(answer_, answerLen_, r.gen);
          xSemaphoreGive(answerLock_);
        }
        break;
    }
    while (head_ != tail_ && r.gen == gen_) vTaskDelay(2);   // let the ring drain before "done"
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
  // 80 MHz / 2^10 = 78.125 kHz: the carrier the RC filter removes (EspCamBoard.h).
  if (!ledcAttachChannel(pin, 80000000u >> board::AUDIO_BITS, board::AUDIO_BITS, ledcChannel)) return false;
  ledcWriteChannel(ledcChannel, kIdle);
  fsOk_ = LittleFS.begin(false);
  answerLock_ = xSemaphoreCreateMutex();
  q_ = xQueueCreate(12, sizeof(Req));
  if (!answerLock_ || !q_) return false;
  if (xTaskCreatePinnedToCore(task, "poc_audio", 6144, nullptr, 2, nullptr, 1) != pdPASS) return false;
  timer_ = timerBegin(16000000u);             // 16 MHz tick, alarm every 1000 ticks = 16 kHz
  if (!timer_) return false;
  timerAttachInterrupt(timer_, &onTick);
  timerAlarm(timer_, 1000, true, 0);
  return true;
}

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

bool clipsAvailable() { return fsOk_ && LittleFS.exists("/p"); }

}  // namespace poc_audio
