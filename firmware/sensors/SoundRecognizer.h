#pragma once
#include <atomic>
#include <cstddef>
#include <cstdint>
#include "LogMel.h"
#include "SoundActivityGate.h"
#include "SoundAlertDetector.h"
#include "SoundClassifier.h"
// Apple "Sound Recognition"-style decision layer for the wristband (C++17, header-only, zero heap).
// Design: docs/architecture/SES_TANIMA.md; measurements: firmware/sensors/README.md.
//
// Two detectors feed one decision owner:
//   rules   SoundAlertDetector (smoke T3, siren, horn, doorbell, glass, kettle), per 20 ms frame
//   model   LogMel -> 1 s window -> SoundClassifier (door knock, cough, baby, dog, cat, water, beep,
//           glass, siren, horn), one window every 0.5 s
// Glass, siren and horn come from both: OR fusion (either source raises the alert; the class cooldown
// merges the two into one alert).
//
// ---- Thread split on the device (ESP32 PoC; the header itself has no RTOS calls) -------------------
//  1. Mic reader task (PocMic, priority 4, 3 KB stack; must stay cheap: budget <= 2 ms per 20 ms):
//       SoundAlertResult r = frontEnd.processFrame(frame320, millis(), speakerOrHapticActive, &mailbox);
//       if (r.alert != SoundAlert::None) { queue r.alert to the sound task; notify it; }
//       if (frontEnd.windowPosted()) notify the sound task;
//     processFrame = rule detectors + one LogMel hop + ring write; every 25th frame it also copies the
//     last 50 mel frames (8 KB) into the mailbox if the sound task has released it (else the window is
//     dropped and counted). No classification here.
//  2. Sound task (low priority, e.g. 1-2, ~3 KB stack; the only owner of SoundRecognizer):
//       drain the rule queue:  out = recognizer.onRuleAlert(alert, millis());
//       if (const SoundWindow* w = mailbox.peek()) {
//         if (w->quiet) {
//           out = recognizer.onQuietWindow(w->endMs, w->seq);             // nothing above the room: no model run
//         } else {
//           SoundClassifier::classify(w->mel, scratch, probs);            // ~1.5 M MACs
//           out = recognizer.onModelWindow(probs, w->endMs, w->seq, w->selfNoise);
//         }
//         mailbox.release();
//       }
//       final alerts (out.alert != None) -> the queue the runtime already polls (PocMic::pollAlert).
//  3. Runtime / loop task: speaks / vibrates final alerts and owns the per-sound enable mask (it may
//     pass the mask to the sound task, which forwards it with setEnabledMask() to skip disabled classes).
// Static buffers to allocate: SoundFrontEnd (~20 KB: LogMel ~9 KB, mel ring 8 KB, rule detector ~3 KB),
// SoundWindowMailbox (~8 KB), classifier scratch SoundClassifier::kScratchFloats floats (~62 KB, PSRAM
// is fine), SoundRecognizer (< 0.3 KB). Weights (~96 KB) stay in flash. Nothing needs IRAM.
// "speakerActive" should be true while REHBER plays sound AND while its vibration motor runs: both
// reach the microphone. Windows that overlap it (or its echo tail) are discarded, not classified late.
//
// SoundPipeline at the bottom runs all of it in one thread (host tests, evaluation harness).
namespace rehber::sensors {

// One 1 s window copied from the reader task to the classifier task.
struct SoundWindow {
  float mel[SoundClassifier::kWindowFloats];  // [frame][band], oldest first
  uint32_t endMs = 0;      // timestamp of the newest frame
  uint32_t seq = 0;        // window counter since reset; a jump means windows were dropped
  bool selfNoise = false;  // speaker / motor active in the window or its echo tail: do not trust it
  bool quiet = false;      // no frame rose above the room's background (SoundActivityGate): mel is not filled in
};

// Single-producer (reader task) / single-consumer (sound task) one-slot mailbox. While the slot is full
// only the consumer touches it; the producer drops new windows instead of waiting.
class SoundWindowMailbox {
 public:
  SoundWindow* beginWrite() { return full_.load(std::memory_order_acquire) ? nullptr : &slot_; }
  void commit() { full_.store(true, std::memory_order_release); }
  void noteDropped() { dropped_.fetch_add(1, std::memory_order_relaxed); }
  const SoundWindow* peek() const { return full_.load(std::memory_order_acquire) ? &slot_ : nullptr; }
  void release() { full_.store(false, std::memory_order_release); }
  uint32_t dropped() const { return dropped_.load(std::memory_order_relaxed); }

 private:
  SoundWindow slot_{};
  std::atomic<bool> full_{false};
  std::atomic<uint32_t> dropped_{0};
};

// Reader-task side: rules + features + ring + window hand-off.
class SoundFrontEnd {
 public:
  static constexpr size_t kFrameSamples = SoundAlertDetector::kFrameSamples;  // 320
  static constexpr uint32_t kFrameMs = SoundAlertDetector::kFrameMs;          // 20
  static constexpr int kWindowFrames = SoundClassifier::kFrames;              // 50 (1 s)
  static constexpr int kHopFrames = 25;                                       // a window every 0.5 s
  static constexpr int kMels = SoundClassifier::kMels;
  static constexpr uint32_t kEchoTailFrames = 15;  // 300 ms after the speaker / motor stops
  static_assert(LogMel::kMels == size_t(SoundClassifier::kMels), "feature size mismatch");
  static_assert(LogMel::kHop == kFrameSamples, "hop mismatch");

  SoundFrontEnd() {
    rules_.setHornRule(false);   // horns come from the model only (SoundRecognizer::setDefaults)
    reset();
  }

  void reset() {
    rules_.reset();
    mel_.reset();
    gate_.reset();
    activeUntil_ = 0;
    head_ = 0;
    frames_ = 0;
    sinceWindow_ = kHopFrames - 1;  // the first window as soon as 50 frames exist
    seq_ = 0;
    taintUntil_ = 0;
    tainted_ = false;
    posted_ = false;
  }

  // One 20 ms frame (320 samples). Returns the rule detectors' result for this frame.
  SoundAlertResult processFrame(const int16_t* frame, uint32_t nowMs, bool speakerActive,
                                SoundWindowMailbox* mailbox) {
    posted_ = false;
    const SoundAlertResult r = rules_.processFrame(frame, kFrameSamples, nowMs, speakerActive);
    float* mel = ring_ + size_t(head_) * kMels;
    mel_.push(frame, mel);
    head_ = head_ + 1 == kWindowFrames ? 0 : head_ + 1;
    ++frames_;
    if (speakerActive) {
      tainted_ = true;
      taintUntil_ = frames_ + kEchoTailFrames;
    }
    if (gate_.push(mel, !tainted_ || frames_ > taintUntil_)) activeUntil_ = frames_ + uint32_t(kWindowFrames);
    if (frames_ >= uint32_t(kWindowFrames) && ++sinceWindow_ >= kHopFrames) {
      sinceWindow_ = 0;
      ++seq_;
      SoundWindow* w = mailbox ? mailbox->beginWrite() : nullptr;
      if (w) {
        w->endMs = nowMs;
        w->seq = seq_;
        // Frames [frames_ - 49, frames_] are in the window (1-based frame count).
        w->selfNoise = tainted_ && taintUntil_ + uint32_t(kWindowFrames) > frames_;
        w->quiet = gateOn_ && !w->selfNoise && frames_ >= activeUntil_;
        if (!w->quiet) {
          // ring_[head_] is the oldest frame once the ring is full.
          float* dst = w->mel;
          for (int i = 0; i < kWindowFrames; ++i) {
            const float* src = ring_ + size_t((head_ + i) % kWindowFrames) * kMels;
            for (int b = 0; b < kMels; ++b) *dst++ = src[b];
          }
        }
        mailbox->commit();
        posted_ = true;
      } else if (mailbox) {
        mailbox->noteDropped();
      }
    }
    if (tainted_ && frames_ > taintUntil_ + uint32_t(kWindowFrames)) tainted_ = false;
    return r;
  }

  bool windowPosted() const { return posted_; }  // this frame handed a window to the mailbox
  const float* lastMel() const { return ring_ + size_t(head_ == 0 ? kWindowFrames - 1 : head_ - 1) * kMels; }   // this frame's
  void setGate(bool on) { gateOn_ = on; }        // off: every window is classified (evaluation, tests)
  const SoundAlertDetector& rules() const { return rules_; }

 private:
  SoundAlertDetector rules_;
  LogMel mel_;
  SoundActivityGate gate_;
  float ring_[size_t(kWindowFrames) * size_t(kMels)]{};
  int head_ = 0;
  uint32_t frames_ = 0, seq_ = 0, taintUntil_ = 0;
  uint32_t activeUntil_ = 0;   // windows ending before this frame count contain an active frame
  int sinceWindow_ = 0;
  bool tainted_ = false, posted_ = false, gateOn_ = true;
};

// Per-sound decision policy (index = SoundAlert value).
struct SoundClassPolicy {
  bool fromRule = false;    // the rule detector raises it
  bool fromModel = false;   // the classifier raises it
  float threshold = 2.f;    // model probability threshold (> 1: never)
  uint8_t confirmK = 1;     // ... in >= confirmK of the last confirmN windows
  uint8_t confirmN = 1;
  float ruleSupport = 0.f;  // > 0: a rule alert needs this much model probability within kSupportMs
  uint32_t cooldownMs = 4000;  // after an alert, the same sound is not announced again for this long
};

enum class SoundSource : uint8_t { None = 0, Rule, Model };

// Single owner of the decision logic. Not thread-safe by design: call it from one task only.
class SoundRecognizer {
 public:
  static constexpr int kAlerts = int(kSoundAlertCount) + 1;  // index 0 unused (None)
  static constexpr int kClasses = SoundClassifier::kClasses;
  static constexpr uint32_t kSupportMs = 1000;    // the model may agree this long before or after the rule
  static constexpr uint32_t kModelAliveMs = 2000; // no window for longer: the rule stands alone
  enum class Fusion : uint8_t { Either = 0, RuleOnly, ModelOnly };  // glass / siren / horn (evaluation)

  SoundRecognizer() {
    setDefaults();
    reset();
  }

  // Defaults: thresholds and k-of-n from SoundModelWeights.h (chosen by cross-validation), cooldowns
  // from docs/architecture/SES_TANIMA.md §5.
  void setDefaults() {
    for (int a = 0; a < kAlerts; ++a) policy_[a] = SoundClassPolicy{};
    const auto rule = [&](SoundAlert a, uint32_t cooldownMs) {
      policy_[int(a)].fromRule = true;
      policy_[int(a)].cooldownMs = cooldownMs;
    };
    rule(SoundAlert::SmokeAlarm, 4000);
    rule(SoundAlert::Siren, 15000);
    // Siren: the rule only with the model's agreement. In the ESC-50 cross-validation "either" caught 25/40 with 16
    // false clips; with this, 24/40 with 5 (24 Dec 2026; seen folds: optimistic, README "Ses tanıma").
    policy_[int(SoundAlert::Siren)].ruleSupport = 0.5f;
    // Car horn: model only. In the ESC-50 cross-validation the rule detector caught 2/40 horns and raised
    // 39 false clip alerts; the model alone caught 24/40 with 11 (README "Ses tanıma"). Decided after
    // seeing those test folds, so the horn numbers are optimistic; re-check on wrist recordings.
    policy_[int(SoundAlert::CarHorn)].cooldownMs = 4000;
    rule(SoundAlert::Doorbell, 4000);
    rule(SoundAlert::GlassBreak, 20000);
    rule(SoundAlert::Kettle, 60000);
    const uint32_t cooldown[kAlerts] = {0,     4000,  15000, 4000,  4000,  20000, 10000,
                                        30000, 30000, 30000, 30000, 60000, 30000, 60000};
    for (int k = 1; k < kClasses; ++k) {
      const int a = sound_model::kLabelAlert[k];
      if (a <= 0 || a >= kAlerts) continue;
      SoundClassPolicy& p = policy_[a];
      p.fromModel = true;
      p.threshold = sound_model::kThreshold[k];
      p.confirmK = sound_model::kConfirmK[k];
      p.confirmN = sound_model::kConfirmN;
      p.cooldownMs = cooldown[a];
    }
  }

  void reset() {
    for (int a = 0; a < kAlerts; ++a) {
      hist_[a] = 0;
      fired_[a] = false;
      lastFireMs_[a] = 0;
      supported_[a] = held_[a] = false;
      supportMs_[a] = heldMs_[a] = 0;
    }
    hasSeq_ = false;
    lastSeq_ = 0;
    lastSource_ = SoundSource::None;
  }

  SoundClassPolicy& policy(SoundAlert a) { return policy_[int(a) < kAlerts ? int(a) : 0]; }
  const SoundClassPolicy& policy(SoundAlert a) const { return policy_[int(a) < kAlerts ? int(a) : 0]; }
  // Bit (value - 1) per sound; disabled sounds are never raised. The runtime still owns the mask.
  void setEnabledMask(uint16_t mask) { mask_ = mask; }
  void setFusion(Fusion f) { fusion_ = f; }
  SoundSource lastSource() const { return lastSource_; }

  // A rule detector alert (SoundAlertDetector::processFrame result).
  SoundAlertResult onRuleAlert(SoundAlert a, uint32_t nowMs) {
    SoundAlertResult out{};
    const int i = int(a);
    if (i <= 0 || i >= kAlerts || !policy_[i].fromRule) return out;
    if (isFused(a) && fusion_ == Fusion::ModelOnly) return out;
    if (policy_[i].ruleSupport > 0.f && fusion_ != Fusion::RuleOnly && hasSeq_ && !past(nowMs, lastWindowMs_, kModelAliveMs) &&
        !(supported_[i] && !past(nowMs, supportMs_[i], kSupportMs))) {
      held_[i] = true;   // the next windows may still agree
      heldMs_[i] = nowMs;
      return out;
    }
    if (!fire(i, nowMs)) return out;
    lastSource_ = SoundSource::Rule;
    out.alert = a;
    out.tacton = soundAlertTacton(a);
    return out;
  }

  // One classified window: kClasses probabilities (index 0 = Other). At most one alert per window:
  // safety sounds first, then the most probable.
  SoundAlertResult onModelWindow(const float* probs, uint32_t endMs, uint32_t seq, bool selfNoise) {
    SoundAlertResult out{};
    const bool consecutive = hasSeq_ && seq == lastSeq_ + 1u;
    hasSeq_ = true;
    lastSeq_ = seq;
    lastWindowMs_ = endMs;
    if (!consecutive || selfNoise) clearHistory();  // never confirm across a gap or our own sound
    if (selfNoise) {
      for (int a = 0; a < kAlerts; ++a) supported_[a] = held_[a] = false;
      return out;
    }
    int best = 0;
    float bestP = 0.f;
    bool bestSafety = false;
    int agreed = 0;   // a held rule alert this window agrees with
    for (int k = 1; k < kClasses; ++k) {
      const int a = sound_model::kLabelAlert[k];
      if (a <= 0 || a >= kAlerts) continue;
      const SoundClassPolicy& p = policy_[a];
      if (p.ruleSupport > 0.f && probs[k] >= p.ruleSupport) {
        supported_[a] = true;
        supportMs_[a] = endMs;
        if (held_[a] && !past(endMs, heldMs_[a], kSupportMs) && enabled(a) && !cooling(a, endMs)) agreed = a;
        held_[a] = false;
      } else if (held_[a] && past(endMs, heldMs_[a], kSupportMs)) {
        held_[a] = false;
      }
      if (!p.fromModel || (isFused(SoundAlert(a)) && fusion_ == Fusion::RuleOnly)) continue;
      const uint8_t nMask = uint8_t(p.confirmN >= 8 ? 0xFF : (1u << p.confirmN) - 1u);
      hist_[a] = uint8_t(((hist_[a] << 1) | (probs[k] >= p.threshold ? 1u : 0u)) & nMask);
      if (popcount(hist_[a]) < p.confirmK || !enabled(a) || cooling(a, endMs)) continue;
      const bool safety = rehber::haptics::isSafetyAlarmTacton(soundAlertTacton(SoundAlert(a)));
      if (best == 0 || (safety && !bestSafety) || (safety == bestSafety && probs[k] > bestP)) {
        best = a;
        bestP = probs[k];
        bestSafety = safety;
      }
    }
    // a safety sound the rule raised goes before an information sound of the model
    const bool byRule = agreed != 0 && (best == 0 || (!bestSafety && best != agreed));
    if (byRule) best = agreed;
    if (best == 0 || !fire(best, endMs)) return out;
    hist_[best] = 0;
    lastSource_ = byRule ? SoundSource::Rule : SoundSource::Model;
    out.alert = SoundAlert(best);
    out.tacton = soundAlertTacton(out.alert);
    return out;
  }

  // A window the gate skipped: the same as a classified one in which no sound was heard. The sequence goes
  // on, so a sound that stops and starts again still needs its k-of-n votes inside the last n windows.
  SoundAlertResult onQuietWindow(uint32_t endMs, uint32_t seq) {
    static constexpr float kNothing[kClasses] = {1.f};
    return onModelWindow(kNothing, endMs, seq, false);
  }

 private:
  static bool isFused(SoundAlert a) {
    return a == SoundAlert::GlassBreak || a == SoundAlert::Siren || a == SoundAlert::CarHorn;
  }
  static int popcount(uint8_t v) {
    int n = 0;
    for (; v; v &= uint8_t(v - 1u)) ++n;
    return n;
  }
  bool enabled(int a) const { return (mask_ >> (a - 1)) & 1u; }
  bool cooling(int a, uint32_t nowMs) const {
    return fired_[a] && uint32_t(nowMs - lastFireMs_[a]) < policy_[a].cooldownMs;
  }
  bool fire(int a, uint32_t nowMs) {
    if (!enabled(a) || cooling(a, nowMs)) return false;
    fired_[a] = true;
    lastFireMs_[a] = nowMs;
    return true;
  }
  void clearHistory() {
    for (int a = 0; a < kAlerts; ++a) hist_[a] = 0;
  }
  // More than `span` later than `thenMs`; a rule alert may be stamped a little before the window that ended with it.
  static bool past(uint32_t nowMs, uint32_t thenMs, uint32_t span) { return int32_t(nowMs - thenMs) > int32_t(span); }

  SoundClassPolicy policy_[kAlerts];
  uint8_t hist_[kAlerts]{};
  bool fired_[kAlerts]{};
  uint32_t lastFireMs_[kAlerts]{};
  bool supported_[kAlerts]{}, held_[kAlerts]{};        // SoundClassPolicy::ruleSupport
  uint32_t supportMs_[kAlerts]{}, heldMs_[kAlerts]{}, lastWindowMs_ = 0;
  uint16_t mask_ = uint16_t((1u << kSoundAlertCount) - 1u);
  Fusion fusion_ = Fusion::Either;
  bool hasSeq_ = false;
  uint32_t lastSeq_ = 0;
  SoundSource lastSource_ = SoundSource::None;
};

// Everything in one thread: frames in -> final alerts out (host tests, evaluation harness).
// The caller provides the classifier scratch (SoundClassifier::kScratchFloats floats) and may pass
// another weight blob of the same architecture.
class SoundPipeline {
 public:
  explicit SoundPipeline(float* scratch, const float* weights = sound_model::kWeights)
      : scratch_(scratch), weights_(weights) {
    reset();
  }

  void reset() {
    fe_.reset();
    rec_.reset();
    if (box_.peek()) box_.release();
    pending_ = SoundAlertResult{};
    classified_ = false;
  }

  SoundAlertResult processFrame(const int16_t* frame320, uint32_t nowMs, bool speakerActive = false) {
    classified_ = windowSeen_ = false;
    SoundAlertResult out = pending_;
    pending_ = SoundAlertResult{};
    const SoundAlertResult r = fe_.processFrame(frame320, nowMs, speakerActive, &box_);
    SoundAlertResult ruleOut{}, modelOut{};
    if (r.alert != SoundAlert::None) ruleOut = rec_.onRuleAlert(r.alert, nowMs);
    if (const SoundWindow* w = box_.peek()) {
      windowSeen_ = true;
      if (w->quiet) {
        modelOut = rec_.onQuietWindow(w->endMs, w->seq);
      } else {
        if (!w->selfNoise) {
          if (classify_) {
            classify_(w->mel, probs_);
          } else {
            SoundClassifier::classify(w->mel, scratch_, probs_, nullptr, weights_);
          }
          classified_ = true;
        }
        modelOut = rec_.onModelWindow(probs_, w->endMs, w->seq, w->selfNoise);
      }
      box_.release();
    }
    // At most one alert per call; a second one waits one frame (20 ms).
    take(out, ruleOut);
    take(out, modelOut);
    out.rms = r.rms;
    return out;
  }

  // Another implementation of the network (the int8 one) instead of SoundClassifier.
  void setClassifier(void (*fn)(const float* mel, float* probs)) { classify_ = fn; }

  bool classifiedThisFrame() const { return classified_; }
  bool windowThisFrame() const { return windowSeen_; }   // a window was due: classified, quiet or self-noise
  const float* lastProbs() const { return probs_; }
  SoundFrontEnd& frontEnd() { return fe_; }
  SoundRecognizer& recognizer() { return rec_; }

 private:
  void take(SoundAlertResult& out, const SoundAlertResult& x) {
    if (x.alert == SoundAlert::None) return;
    if (out.alert == SoundAlert::None) {
      out = x;
    } else {
      pending_ = x;
    }
  }

  SoundFrontEnd fe_;
  SoundWindowMailbox box_;
  SoundRecognizer rec_;
  float* scratch_;
  const float* weights_;
  void (*classify_)(const float* mel, float* probs) = nullptr;
  float probs_[SoundClassifier::kClasses]{};
  SoundAlertResult pending_{};
  bool classified_ = false, windowSeen_ = false;
};

}  // namespace rehber::sensors
