#include "PocMic.h"
#include "Config.h"
#if REHBER_POC_VOICE
#include <driver/i2s_pdm.h>
#include <esp_heap_caps.h>
#include <esp_private/periph_ctrl.h>
#include <esp_timer.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/semphr.h>
#include <freertos/task.h>
#include <hal/i2s_ll.h>
#include <atomic>
#include <cmath>
#include <new>
#include "../../poc/AgentLink.h"
#include "PocBoard.h"
#include "PocAudio.h"
#if REHBER_POC_SPEECH_FRONTEND
#include "../../sensors/AudioFrontEnd.h"
#endif
// The log-mel and classifier loops at -O2. The core builds everything with -Os, where the classifier's
// pointwise MAC loop (83 % of its 1.5 M MACs) is 8 instructions with two taken branches per MAC and the
// depthwise loop spills its pointers to the stack; -O2 makes both zero-overhead `loop`s (5 and 8
// instructions, no spills) for ~1 KB more flash. Checked with this toolchain: the command line's
// -fstack-protector and -fno-jump-tables still apply inside the region. Only the headers first included
// here are affected; the rule detectors (SoundAlertDetector.h, included by PocMic.h) keep -Os.
#pragma GCC push_options
#pragma GCC optimize("O2")
#include "../../sensors/SoundRecognizer.h"
#if REHBER_POC_SOUND_INT8
#include "../../sensors/SoundClassifierInt8.h"
#endif
#if REHBER_POC_WAKE_WORD
#include "../../sensors/PreRoll.h"
#include "../../sensors/WakeWordNet.h"
#endif
#pragma GCC pop_options

namespace poc_mic {
namespace {
namespace board = poc_board;
namespace snd = rehber::sensors;

constexpr int32_t kGainQ8 = 4 * 256;     // +12 dB after DC removal: a starting value, tune on the wrist
constexpr int64_t kPoleQ15 = 32604;      // DC-removal pole 0.995 (-3 dB near 13 Hz at 16 kHz)
constexpr size_t kSettleSamples = 800;   // first 50 ms: mic wake-up and the PDM filter settling
constexpr size_t kProbeSamples = 1600;   // then 100 ms for the boot probe

i2s_chan_handle_t rx_ = nullptr;
bool enabled_ = false, present_ = false;
TaskHandle_t reader_ = nullptr;
SemaphoreHandle_t done_ = nullptr;
volatile bool run_ = false;
uint8_t* buf_ = nullptr;
volatile size_t len_ = 0;
size_t skip_ = 0;
int32_t hpX_ = 0, hpY_ = 0;
#if REHBER_POC_SPEECH_FRONTEND
snd::SpeechConditioner speech_{float(kGainQ8) / 256.f};   // recorded question only; the same +12 dB
#endif
int16_t raw_[256];   // one 16 ms DMA frame; static, not on a task stack
// The reader task (core 1, priority 4) and the loop task (core 1, priority 1) share these: the loop never
// runs while the reader is inside process(), so plain volatile flags are enough.
volatile bool rec_ = false, watch_ = false;
volatile bool feReset_ = false;   // loop -> reader: reset the front end before the next frame
volatile bool motor_ = false;     // loop -> reader: the vibration motor runs (self-noise)
volatile uint16_t level_ = 0;     // mean |sample| of the last 20 ms of the recording: reader -> loop
volatile bool levelNew_ = false;
uint32_t levelSum_ = 0;           // reader task only
uint16_t levelN_ = 0;
bool leading_ = false;   // recording start: skip samples while the speaker still plays the tone
int16_t frame_[snd::SoundFrontEnd::kFrameSamples];
size_t frameN_ = 0;
#if REHBER_POC_WAKE_WORD
snd::WakeWordNet wakeNet_;        // reader task only; ~12 KB, in internal RAM with the task that runs it
snd::WakeWordSpotter wakeSpot_;
constexpr size_t kPreFrames = 80;   // 1.6 s: the name (heard ~0.7 s after it ended) and what followed it
snd::PreRoll pre_;                // 51 KB in PSRAM; written by the reader, read by the loop while the reader is out of process()
volatile bool wakeHit_ = false;   // reader -> loop
volatile uint32_t statWakeMaxUs_ = 0;
#endif
QueueHandle_t alerts_ = nullptr;   // final alerts: sound task -> loop task (pollAlert)

// ---- sound recognition (SoundRecognizer.h thread split) ----
// Heap buffers, allocated once in begin() and never freed. fe_: reader task only. box_: reader writes,
// sound task reads (nullptr = no classifier). scratch_ / recognizer_ / probs_: sound task only.
snd::SoundFrontEnd* fe_ = nullptr;
snd::SoundWindowMailbox* box_ = nullptr;
#if REHBER_POC_SOUND_INT8
using Classifier = snd::SoundClassifierInt8;   // ~16 KB scratch, ~30 KB tables (speed not measured on the board)
using Scratch = uint8_t;
constexpr const char* kModelName = snd::sound_model_int8::kModelId;
#else
using Classifier = snd::SoundClassifier;
using Scratch = float;
constexpr const char* kModelName = snd::sound_model::kModelId;
#endif
Scratch* scratch_ = nullptr;
bool fePsram_ = false;
snd::SoundRecognizer recognizer_;   // < 0.3 KB, static
float probs_[snd::SoundClassifier::kClasses];
uint16_t modelMask_ = 0;   // sounds the classifier can raise (from the recognizer's policy, set in begin())
TaskHandle_t sound_ = nullptr;
struct RuleHit {
  snd::SoundAlert alert;
  uint32_t ms;
};
QueueHandle_t ruleQ_ = nullptr;   // rule detector hits: reader -> sound task
// Bumped by the loop task whenever listening starts or stops: a window posted before the bump is stale.
std::atomic<uint32_t> epoch_{0};
std::atomic<uint16_t> mask_{rehber::poc::agent::kSoundMaskDefault};
volatile uint32_t statWindows_ = 0, statClassified_ = 0, statSkipped_ = 0, statQuiet_ = 0, statLastUs_ = 0, statMaxUs_ = 0;

// esp32-camera (the build inside this core) does not take the IDF I2S port lock
// (i2s_platform_acquire_occupation): it enables I2S0 with the ref-counted periph_module_enable() and then
// programs only the registers it needs, relying on the others' reset values. The PDM driver leaves its own
// configuration behind (on the ESP32 the HAL never gates I2S0's clock on release, and the camera's next
// periph_module_enable() is not the first one, so nothing resets the block). Put I2S0 back to its reset
// state with its clock on, exactly as the driver itself does when it takes the port.
void resetI2s0() {
#if REHBER_BOARD_V13
  return;   // nothing else runs on I2S0 here: the S3's camera has its own peripheral
#endif
  PERIPH_RCC_ATOMIC() {
    i2s_ll_enable_bus_clock(0, true);
    i2s_ll_reset_register(0);
  }
}

void closeChannel() {
  if (rx_) {
    if (enabled_) i2s_channel_disable(rx_);
    i2s_del_channel(rx_);
    rx_ = nullptr;
    enabled_ = false;
    resetI2s0();
  }
  // No clock: the mic sleeps and leaves DATA high-Z (MTDI strapping, EspCamBoard.h namespace voice).
  pinMode(board::voice::MIC_CLK, OUTPUT);
  digitalWrite(board::voice::MIC_CLK, LOW);
  pinMode(board::voice::MIC_DATA, INPUT);
}

bool openChannel() {
  i2s_chan_config_t cc = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
  cc.dma_desc_num = 6;
  cc.dma_frame_num = 256;   // 6 x 16 ms of DMA buffering
  if (i2s_new_channel(&cc, nullptr, &rx_) != ESP_OK) {
    rx_ = nullptr;
    return false;
  }
  i2s_pdm_rx_config_t pc{};
  pc.clk_cfg = I2S_PDM_RX_CLK_DEFAULT_CONFIG(kRate);
  pc.clk_cfg.dn_sample_mode = I2S_PDM_DSR_16S;   // PDM clock 128 x 16 kHz = 2.048 MHz (MP34DT05: 1.2-3.25 MHz)
  pc.slot_cfg = I2S_PDM_RX_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO);   // hardware PDM -> PCM
  pc.gpio_cfg.clk = gpio_num_t(board::voice::MIC_CLK);
  pc.gpio_cfg.din = gpio_num_t(board::voice::MIC_DATA);
  pc.gpio_cfg.invert_flags.clk_inv = 0;
  if (i2s_channel_init_pdm_rx_mode(rx_, &pc) != ESP_OK || i2s_channel_enable(rx_) != ESP_OK) {
    closeChannel();
    return false;
  }
  enabled_ = true;
  return true;
}

// One 20 ms frame through the front end (reader task). Rule hits and posted windows wake the sound task;
// nothing heavier happens here (budget <= 2 ms per frame, estimated ~0.3-0.7 ms with the state in PSRAM).
void feedFrame(bool selfNoise) {
  const uint32_t now = millis();
  const snd::SoundAlertResult r = fe_->processFrame(frame_, now, selfNoise, box_);
#if REHBER_POC_WAKE_WORD
  // One row per layer at most: the dearest frame in eight asks for ~0.27 M multiply-adds (time on the board not measured).
  const int64_t t0 = esp_timer_get_time();
  if (wakeNet_.push(fe_->lastMel()) && !rec_ && wakeSpot_.onScore(wakeNet_.probability(), now, selfNoise)) wakeHit_ = true;
  if (selfNoise) wakeSpot_.onScore(0.f, now, true);   // between two scores too: the watch's own voice never wakes it
  if (!rec_) pre_.push(frame_);
  const uint32_t us = uint32_t(esp_timer_get_time() - t0);
  if (us > statWakeMaxUs_) statWakeMaxUs_ = us;
#endif
  bool wake = fe_->windowPosted();
  if (r.alert != snd::SoundAlert::None) {
    const RuleHit h{r.alert, now};
    if (xQueueSend(ruleQ_, &h, 0) == pdTRUE) wake = true;   // full (sound task far behind): dropped
  }
  if (wake) xTaskNotifyGive(sound_);
}

// DC removal (one-pole high-pass), then two paths:
//  - sound watch: fixed gain and int16 clip, in 20 ms frames to the front end. The model was trained and the
//    rule levels were measured on exactly this signal (ESC-50 at up to +12 dB, clipped): do not shape it.
//  - recording: 120 Hz high-pass, the same gain and a peak limiter (SpeechConditioner) into the PSRAM buffer
//    while it has room; a loud word is turned down instead of being cut flat.
// selfNoise: speaker or vibration motor active.
void process(const int16_t* s, size_t n, bool speaker, bool selfNoise) {
  int16_t* out = reinterpret_cast<int16_t*>(buf_);
  if (watch_ && feReset_) {   // listening (re)started: no state or half frame from before
    feReset_ = false;
    fe_->reset();
#if REHBER_POC_WAKE_WORD
    wakeNet_.reset();
    pre_.clear();
#endif
    frameN_ = 0;
  }
  for (size_t i = 0; i < n; ++i) {
    if (skip_) {
      --skip_;
      continue;
    }
    const int32_t x = s[i];
    const int32_t y = int32_t(x - hpX_ + ((int64_t(hpY_) * kPoleQ15) >> 15));
    hpX_ = x;
    hpY_ = y;
    int32_t o = (y * kGainQ8) >> 8;
    if (o > 32767) o = 32767;
    if (o < -32768) o = -32768;
    if (watch_) {
      frame_[frameN_++] = int16_t(o);
      if (frameN_ == snd::SoundFrontEnd::kFrameSamples) {
        frameN_ = 0;
        feedFrame(selfNoise);
      }
    }
    if (!rec_ || !out) continue;
#if REHBER_POC_SPEECH_FRONTEND
    o = speech_.step(float(y));   // before the two checks below: the filter must not start in mid-signal
#endif
    if (leading_ && speaker) continue;   // the "listening" tone is not part of the question
    leading_ = false;
    levelSum_ += uint32_t(o < 0 ? -o : o);
    if (++levelN_ == kRate / 50) {
      level_ = uint16_t(levelSum_ / levelN_);
      levelNew_ = true;
      levelSum_ = 0;
      levelN_ = 0;
    }
    if (len_ + 2 > kMaxBytes) continue;   // 15 s: the rest is read and dropped until stop()
    out[len_ / 2] = int16_t(o);
    len_ = len_ + 2;
  }
}

void readerTask(void*) {
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    while (run_) {
      size_t got = 0;
      i2s_channel_read(rx_, raw_, sizeof raw_, &got, pdMS_TO_TICKS(20));
      if (got) {
        const bool speaker = poc_audio::busy();
        process(raw_, got / 2, speaker, speaker || motor_);
      }
    }
    xSemaphoreGive(done_);
  }
}

void deliver(const snd::SoundAlertResult& r) {
  if (r.alert != snd::SoundAlert::None) xQueueSend(alerts_, &r.alert, 0);   // full (loop stalled): dropped
}

// The only owner of recognizer_ (SoundRecognizer.h, thread split step 2). Sleeps until the reader posts a
// rule hit or a window, or the loop starts / stops listening; idle while the microphone is off.
void soundTask(void*) {
  uint32_t seenEpoch = epoch_.load(std::memory_order_acquire);
  uint16_t applied = 0xFFFF;   // no stored mask has bits above kSoundMaskAll
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    for (;;) {
      const uint32_t epoch = epoch_.load(std::memory_order_acquire);
      if (epoch != seenEpoch) {   // listening stopped or restarted: a waiting window is from before
        seenEpoch = epoch;
        if (box_ && box_->peek()) box_->release();
      }
      const uint16_t mask = mask_.load(std::memory_order_relaxed);
      if (mask != applied) {
        recognizer_.setEnabledMask(mask);
        applied = mask;
      }
      RuleHit h;
      while (xQueueReceive(ruleQ_, &h, 0) == pdTRUE) deliver(recognizer_.onRuleAlert(h.alert, h.ms));
      const snd::SoundWindow* w = box_ ? box_->peek() : nullptr;
      if (!w) break;
      statWindows_ = statWindows_ + 1;
      if (!(mask & modelMask_)) {
        // No model sound switched on: skip the classifier (CPU, battery). The window's seq is not reported,
        // so the next classified window starts a fresh k-of-n history (seq gap).
        statSkipped_ = statSkipped_ + 1;
      } else if (w->selfNoise) {
        recognizer_.onModelWindow(probs_, w->endMs, w->seq, true);   // not classified; clears the history
      } else if (w->quiet) {   // nothing rose above the room (SoundActivityGate): counts as "nothing heard"
        statQuiet_ = statQuiet_ + 1;
        deliver(recognizer_.onQuietWindow(w->endMs, w->seq));
      } else {
        const int64_t t0 = esp_timer_get_time();
        Classifier::classify(w->mel, scratch_, probs_);
        const uint32_t us = uint32_t(esp_timer_get_time() - t0);
        statLastUs_ = us;
        if (us > statMaxUs_) statMaxUs_ = us;
        statClassified_ = statClassified_ + 1;
        // Listening stopped while the classifier ran: the window is from before; drop the result.
        if (epoch_.load(std::memory_order_acquire) == seenEpoch) {
          deliver(recognizer_.onModelWindow(probs_, w->endMs, w->seq, false));
        }
      }
      box_->release();
    }
  }
}

// Listening started or stopped (loop task): the sound task drops a window posted before this.
void listenChanged() {
  epoch_.store(epoch_.load(std::memory_order_relaxed) + 1u, std::memory_order_release);   // one writer
  if (sound_) xTaskNotifyGive(sound_);
}

// Recognition buffers and the sound task, once at boot (only with a microphone). Front end and mailbox
// prefer PSRAM: internal RAM stays for Wi-Fi, TLS and BLE. The classifier needs PSRAM for its scratch.
bool beginRecognition() {
  void* fe = heap_caps_malloc(sizeof(snd::SoundFrontEnd), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
  fePsram_ = fe != nullptr;
  if (!fe) fe = heap_caps_malloc(sizeof(snd::SoundFrontEnd), MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
  if (!fe) return false;
  fe_ = new (fe) snd::SoundFrontEnd();
  void* box = heap_caps_malloc(sizeof(snd::SoundWindowMailbox), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
  void* scratch = heap_caps_malloc(Classifier::kScratchBytes, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
  if (box && scratch) {
    box_ = new (box) snd::SoundWindowMailbox();
    scratch_ = static_cast<Scratch*>(scratch);
  } else {   // rule detectors only: no window is ever posted
    heap_caps_free(box);
    heap_caps_free(scratch);
  }
#if REHBER_POC_WAKE_WORD
  pre_ = snd::PreRoll(static_cast<int16_t*>(heap_caps_malloc(kPreFrames * snd::PreRoll::kFrame * 2u, MALLOC_CAP_SPIRAM)), kPreFrames);
#endif
  for (int a = 1; a <= int(snd::kSoundAlertCount); ++a) {
    if (recognizer_.policy(snd::SoundAlert(a)).fromModel) modelMask_ = uint16_t(modelMask_ | (1u << (a - 1)));
  }
  ruleQ_ = xQueueCreate(4, sizeof(RuleHit));
  // Priority 1 = the Arduino loop's: the two share core 1 by time slicing, the audio task (2) and the
  // reader (4) preempt it. Stack: classify() needs a few scalars; no printf here.
  return ruleQ_ && xTaskCreatePinnedToCore(soundTask, "poc_snd", 3072, nullptr, 1, &sound_, 1) == pdPASS;
}
}  // namespace

bool begin() {
  pinMode(board::voice::MIC_CLK, OUTPUT);   // no clock until the first recording
  digitalWrite(board::voice::MIC_CLK, LOW);
  done_ = xSemaphoreCreateBinary();
  alerts_ = xQueueCreate(4, sizeof(rehber::sensors::SoundAlert));
  if (!done_ || !alerts_ || !openChannel()) return false;
  // A mic's noise floor moves the low bits; DATA held low by the 10 k (no mic) gives a constant output.
  size_t total = 0;
  int16_t first = 0;
  bool varies = false;
  const uint32_t t0 = millis();
  while (!varies && total < kSettleSamples + kProbeSamples && millis() - t0 < 400u) {
    size_t got = 0;
    i2s_channel_read(rx_, raw_, sizeof raw_, &got, pdMS_TO_TICKS(50));
    for (size_t i = 0; i < got / 2; ++i, ++total) {
      if (total < kSettleSamples) continue;
      if (total == kSettleSamples) first = raw_[i];
      else if (raw_[i] != first) varies = true;
    }
  }
  closeChannel();
  present_ = varies &&
             xTaskCreatePinnedToCore(readerTask, "poc_mic", 3072, nullptr, 4, &reader_, 1) == pdPASS;
  if (present_) {
    const bool ok = beginRecognition();
    Serial.printf("sound: %s, front end %u B in %s, classifier %s (model %s, scratch %u B, window %u B)\n",
                  ok ? "ready" : "NO WATCH (allocation or task failed)", unsigned(sizeof(snd::SoundFrontEnd)),
                  fePsram_ ? "PSRAM" : "internal RAM", scratch_ ? "on" : "OFF: no PSRAM, rule detectors only",
                  kModelName, unsigned(Classifier::kScratchBytes),
                  unsigned(sizeof(snd::SoundWindowMailbox)));
  }
  return present_;
}

bool present() { return present_; }

// Reader running on an open channel (opened here when needed).
bool openAndRun() {
  if (rx_) return true;
  skip_ = kSettleSamples;
  hpX_ = hpY_ = 0;
  frameN_ = 0;
  if (!openChannel()) return false;
  xSemaphoreTake(done_, 0);   // no stale "done"
  run_ = true;
  xTaskNotifyGive(reader_);
  return true;
}

// Reader out, channel deleted, I2S0 reset. False: the reader did not leave (the channel stays, so nobody
// re-initialises the camera on an I2S0 that is still running PDM).
bool stopAndClose() {
  if (!rx_) return true;
  run_ = false;
  if (xSemaphoreTake(done_, pdMS_TO_TICKS(500)) != pdTRUE) return false;
  closeChannel();
  return true;
}

bool start(bool afterWake) {
  if (!present_ || buf_) return false;
  buf_ = static_cast<uint8_t*>(heap_caps_malloc(kMaxBytes, MALLOC_CAP_SPIRAM));
  if (!buf_) return false;
  len_ = 0;
#if REHBER_POC_SPEECH_FRONTEND
  speech_.reset();
#endif
  leading_ = true;
#if REHBER_POC_WAKE_WORD
  if (afterWake && watch_) {   // no tone was played: the recording begins with the name, and goes on without a gap
    len_ = pre_.copy(reinterpret_cast<int16_t*>(buf_)) * 2u;
    memcpy(buf_ + len_, frame_, frameN_ * 2u);
    len_ = len_ + frameN_ * 2u;
    leading_ = false;
  }
  pre_.clear();
#else
  (void)afterWake;
#endif
  levelSum_ = 0;
  levelN_ = 0;
  levelNew_ = false;
  rec_ = true;   // the reader cannot be inside process() now (same core, higher priority)
  if (openAndRun()) return true;
  rec_ = false;
  heap_caps_free(buf_);
  buf_ = nullptr;
  return false;
}

uint8_t* stop(size_t& len) {
  len = 0;
  if (!buf_) return nullptr;
  rec_ = false;
  if (!watch_ && !stopAndClose()) return nullptr;   // watching: the channel stays open for the alarms
  uint8_t* b = buf_;
  buf_ = nullptr;
  len = len_;
  if (len < kMinBytes) {
    memset(b + len, 0, kMinBytes - len);
    len = kMinBytes;
  }
  return b;
}

bool canWatch() { return present_ && sound_ && fe_; }

bool watchStart() {
  if (!canWatch()) return false;
  if (!watch_) {
    feReset_ = true;   // the reader resets the front end before its next frame
    listenChanged();
  }
  watch_ = true;
  if (openAndRun()) return true;
  watch_ = false;
  listenChanged();
  return false;
}

void watchStop() {
  if (watch_) listenChanged();
  watch_ = false;
  if (!rec_) stopAndClose();
}

void suspendForCamera() {
  if (rec_ || !rx_) return;
  if (stopAndClose()) {
    if (watch_) listenChanged();
    watch_ = false;
  }
}

bool watching() { return watch_ && rx_ != nullptr; }

bool capturing() { return rec_; }

bool level(uint16_t& meanAbs) {
  if (!levelNew_) return false;
  levelNew_ = false;
  meanAbs = level_;
  return true;
}

bool pollAlert(rehber::sensors::SoundAlert& out) { return alerts_ && xQueueReceive(alerts_, &out, 0) == pdTRUE; }

uint8_t wakeLevels(uint16_t* out, uint8_t max) {
#if REHBER_POC_WAKE_WORD
  return uint8_t(pre_.levels(out, max));
#else
  (void)out;
  (void)max;
  return 0;
#endif
}

bool pollWake() {
#if REHBER_POC_WAKE_WORD
  if (!wakeHit_) return false;
  wakeHit_ = false;
  return true;
#else
  return false;
#endif
}

bool recording() { return rx_ != nullptr; }

void setSoundMask(uint16_t mask) {
  mask_.store(uint16_t(mask & rehber::poc::agent::kSoundMaskAll), std::memory_order_relaxed);
}

void setMotorActive(bool on) { motor_ = on; }

SoundStats soundStats() {
  SoundStats s;
  s.windows = statWindows_;
  s.classified = statClassified_;
  s.skipped = statSkipped_;
  s.quiet = statQuiet_;
  s.dropped = box_ ? box_->dropped() : 0;
  s.lastUs = statLastUs_;
  s.maxUs = statMaxUs_;
  s.model = scratch_ != nullptr;
  s.frontEndPsram = fePsram_;
#if REHBER_POC_WAKE_WORD
  s.wakeMaxUs = statWakeMaxUs_;
#endif
  return s;
}

}  // namespace poc_mic
#else
namespace poc_mic {
bool begin() { return false; }
bool present() { return false; }
bool start(bool) { return false; }
uint8_t wakeLevels(uint16_t*, uint8_t) { return 0; }
uint8_t* stop(size_t& len) {
  len = 0;
  return nullptr;
}
bool recording() { return false; }
bool capturing() { return false; }
bool level(uint16_t&) { return false; }
bool canWatch() { return false; }
bool watchStart() { return false; }
void watchStop() {}
void suspendForCamera() {}
bool watching() { return false; }
bool pollAlert(rehber::sensors::SoundAlert&) { return false; }
bool pollWake() { return false; }
void setSoundMask(uint16_t) {}
void setMotorActive(bool) {}
SoundStats soundStats() { return SoundStats{}; }
}  // namespace poc_mic
#endif
