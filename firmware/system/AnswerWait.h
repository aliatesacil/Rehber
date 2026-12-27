#pragma once
#include <cstdint>
#include "../haptics/TactonHaptic.h"
// What the wearer feels and hears between asking and getting the answer (standalone bracelet).
//
// A sighted user watches a spinner. A blind user gets silence, and silence cannot be told apart
// from "it did not register my press" or "it crashed". The wait is therefore staged; the same
// policy runs in the Android app (WaitCoach.java) so both feel identical:
//
//   0 ms        Ack           one crisp tap: "heard you". No words - words would delay the answer.
//   < quietMs   (nothing)     fast answers stay clean.
//   quietMs..   Tick          light heartbeat tap every tickEveryMs: the spinner replacement.
//   fillerMs    Filler        one short natural phrase ("Bakıyorum."). Natural spoken fillers
//                             improve the perceived wait; passive wait sounds alone do not.
//   stillMs     StillWorking  one reassurance, around the ~4-6 s point where waiting starts to hurt.
//   slowMs      SlowHint      says it is slow and how to give up (STOP always works).
//   timeoutMs   Timeout       ends with a reason and a next step, never with silence.
//
// Each spoken cue is emitted once per wait, a late poll gets only the current stage (no backlog),
// ticks are held back after speech, and finish() cuts everything the moment the answer is ready.
// All time arithmetic is wrap-safe for a uint32 millisecond clock.
namespace rehber::system {

enum class WaitCue : uint8_t { None = 0, Ack, Tick, Filler, StillWorking, SlowHint, Timeout, StageNotice };
enum class WaitTask : uint8_t { Answer = 0, ReadText, Location, Connect };
// Live pipeline stage synced with Android WaitCoach.Stage and OCR server progressive stages.
enum class WaitStage : uint8_t {
  Idle = 0,
  Capturing,
  BoostingLowLight,
  HoldingSteady,
  Analyzing,
  Speaking,
};

// Non-startling audio earcon descriptor (presbycusis-clamped to [minHz..maxHz], e.g. 500..2000 Hz
// for Senior profile; distinct from urgent alarm frequencies >=3 kHz or loud sweeping sirens).
struct EarconSpec {
  uint16_t freqHz = 0;
  uint16_t freqEndHz = 0;
  uint16_t durationMs = 0;
  uint16_t gapMs = 0;
  uint8_t pulses = 0;
  uint16_t volumePermille = 0;
};

constexpr uint16_t clampEarconHz(uint16_t hz, uint16_t minHz, uint16_t maxHz) {
  if (minHz > maxHz) return hz;
  return hz < minHz ? minHz : (hz > maxHz ? maxHz : hz);
}

constexpr EarconSpec earconFor(WaitCue cue, uint16_t minHz = 500u, uint16_t maxHz = 2000u) {
  switch (cue) {
    case WaitCue::Ack:
      // Crisp warm rising micro-chirp: immediate "heard you" at 0 ms.
      return {clampEarconHz(720u, minHz, maxHz), clampEarconHz(960u, minHz, maxHz), 35, 0, 1, 550};
    case WaitCue::Tick:
      // Ultra-soft low-energy heartbeat tick: spinner replacement, never startling.
      return {clampEarconHz(620u, minHz, maxHz), clampEarconHz(620u, minHz, maxHz), 18, 0, 1, 220};
    case WaitCue::StageNotice:
      // Gentle breath step when transitioning stage (e.g. BoostingLowLight).
      return {clampEarconHz(780u, minHz, maxHz), clampEarconHz(920u, minHz, maxHz), 30, 0, 1, 320};
    case WaitCue::Timeout:
      // Clear descending 2-tone failure earcon (distinct from urgent danger alarms).
      return {clampEarconHz(880u, minHz, maxHz), clampEarconHz(560u, minHz, maxHz), 90, 60, 2, 700};
    default:
      return {};
  }
}

struct WaitTiming {
  uint32_t quietMs;
  uint32_t tickEveryMs;
  uint32_t fillerMs;
  uint32_t stillMs;
  uint32_t slowMs;
  uint32_t timeoutMs;
  bool spokenFiller;

  static constexpr WaitTiming standard() { return {1000, 1500, 2500, 6000, 10000, 20000, true}; }
  // New, young or older users: words sooner, more patience before giving up.
  static constexpr WaitTiming guided() { return {800, 1500, 1800, 5000, 9000, 25000, true}; }
  // Child: encouraging, shorter quiet window so kids never wonder if it froze.
  static constexpr WaitTiming child() { return {700, 1400, 1600, 4500, 8500, 22000, true}; }
  // Senior: calm, clear cadence with longer timeout patience.
  static constexpr WaitTiming senior() { return {800, 1600, 1800, 5000, 9500, 25000, true}; }
  // Expert users: ticks only until something is really wrong.
  static constexpr WaitTiming concise() { return {1000, 1500, 2500, 7000, 12000, 20000, false}; }
  // LTE read on the bracelet: the modelled answer takes ~3.4 s, so the filler comes a little
  // earlier and the link gets longer before the wait is abandoned.
  static constexpr WaitTiming cellularRead() { return {800, 1500, 2000, 6000, 12000, 30000, true}; }

  constexpr bool valid() const {
    return tickEveryMs > 0 && fillerMs >= quietMs && stillMs > fillerMs && slowMs > stillMs &&
           timeoutMs > slowMs;
  }
};

class AnswerWait {
 public:
  // A tick is held back this long after a spoken cue so it never lands on top of speech.
  static constexpr uint32_t kSpeechHoldMs = 1800;

  explicit AnswerWait(WaitTiming timing = WaitTiming::standard())
      : t_(timing.valid() ? timing : WaitTiming::standard()) {}

  void setTiming(WaitTiming timing) {
    if (timing.valid()) t_ = timing;
  }
  const WaitTiming& timing() const { return t_; }

  // Begins a wait; always Ack so the press/question is confirmed the moment it is registered.
  WaitCue start(uint32_t nowMs, WaitStage initialStage = WaitStage::Capturing) {
    active_ = true;
    stage_ = initialStage;
    stageMask_ = uint8_t(1u << static_cast<uint8_t>(initialStage));
    startMs_ = nowMs;
    tickBaseMs_ = nowMs;
    tickWaitMs_ = t_.quietMs;
    fillerDone_ = stillDone_ = slowDone_ = false;
    extraMs_ = 0;
    return WaitCue::Ack;
  }

  // Time in which the work could not go on (something more urgent had the network): the wait ends that much later. The cues
  // before its end come as always, because the wearer waits all the same.
  void extend(uint32_t ms) { extraMs_ += ms; }

  // Updates real live pipeline stage (Capturing -> BoostingLowLight -> HoldingSteady -> Analyzing
  // -> Speaking). Speaking immediately terminates the wait so ticks never overlap the answer.
  // Low-light/steady stages emit a single StageNotice when spoken guidance is enabled.
  WaitCue setStage(WaitStage nextStage, uint32_t nowMs) {
    if (!active_) return WaitCue::None;
    stage_ = nextStage;
    if (nextStage == WaitStage::Speaking || nextStage == WaitStage::Idle) {
      finish(nowMs);
      return WaitCue::None;
    }
    const uint8_t bit = uint8_t(1u << static_cast<uint8_t>(nextStage));
    const bool firstTime = (stageMask_ & bit) == 0u;
    stageMask_ |= bit;
    if (firstTime &&
        (nextStage == WaitStage::BoostingLowLight || nextStage == WaitStage::HoldingSteady)) {
      if (t_.spokenFiller) {
        holdTicks(nowMs, kSpeechHoldMs);
        return WaitCue::StageNotice;
      }
      holdTicks(nowMs, t_.tickEveryMs);
      return WaitCue::Tick;
    }
    return WaitCue::None;
  }

  // Call a few times per second while waiting; returns at most one cue per call.
  WaitCue poll(uint32_t nowMs) {
    if (!active_) return WaitCue::None;
    const uint32_t elapsed = uint32_t(nowMs - startMs_);
    if (elapsed >= t_.timeoutMs + extraMs_) {
      active_ = false;
      stage_ = WaitStage::Idle;
      return WaitCue::Timeout;
    }
    if (!slowDone_ && elapsed >= t_.slowMs) {
      slowDone_ = stillDone_ = fillerDone_ = true;
      holdTicks(nowMs, 2u * kSpeechHoldMs);
      return WaitCue::SlowHint;
    }
    if (!stillDone_ && elapsed >= t_.stillMs) {
      stillDone_ = fillerDone_ = true;
      holdTicks(nowMs, kSpeechHoldMs);
      return WaitCue::StillWorking;
    }
    if (!fillerDone_ && elapsed >= t_.fillerMs) {
      fillerDone_ = true;
      if (t_.spokenFiller) {
        holdTicks(nowMs, kSpeechHoldMs);
        return WaitCue::Filler;
      }
    }
    if (uint32_t(nowMs - tickBaseMs_) >= tickWaitMs_) {
      holdTicks(nowMs, t_.tickEveryMs);
      return WaitCue::Tick;
    }
    return WaitCue::None;
  }

  // The answer is ready or the user pressed STOP. Returns the length of the wait in ms.
  uint32_t finish(uint32_t nowMs) {
    if (!active_) return 0;
    active_ = false;
    stage_ = WaitStage::Idle;
    return uint32_t(nowMs - startMs_);
  }

  // Instant single-press barge-in cancellation.
  uint32_t cancel(uint32_t nowMs) { return finish(nowMs); }

  bool active() const { return active_; }
  WaitStage stage() const { return stage_; }

 private:
  void holdTicks(uint32_t nowMs, uint32_t waitMs) {
    tickBaseMs_ = nowMs;
    tickWaitMs_ = waitMs;
  }

  WaitTiming t_;
  bool active_ = false;
  WaitStage stage_ = WaitStage::Idle;
  uint8_t stageMask_ = 0;
  uint32_t startMs_ = 0;
  uint32_t extraMs_ = 0;
  uint32_t tickBaseMs_ = 0;
  uint32_t tickWaitMs_ = 0;
  bool fillerDone_ = false;
  bool stillDone_ = false;
  bool slowDone_ = false;
};

constexpr bool isSpoken(WaitCue cue) {
  return cue == WaitCue::Filler || cue == WaitCue::StillWorking || cue == WaitCue::SlowHint ||
         cue == WaitCue::Timeout || cue == WaitCue::StageNotice;
}

// The tap that goes with a cue. Spoken cues carry no tap of their own (speech is the signal),
// except StageNotice (soft transition breath) and Timeout (must be noticed even when muted).
constexpr haptics::TactonId tactonFor(WaitCue cue) {
  return cue == WaitCue::Ack           ? haptics::TactonId::ReadAccepted
         : cue == WaitCue::Tick        ? haptics::TactonId::WorkingTick
         : cue == WaitCue::StageNotice ? haptics::TactonId::WaitStageStep
         : cue == WaitCue::Timeout     ? haptics::TactonId::ReadFailed
                                       : haptics::TactonId::None;
}

// Stage-aware Turkish wording so waiting feedback reflects real pipeline progress.
inline const char* stagePromptFor(WaitCue cue, WaitTask task, WaitStage stage) {
  if (cue == WaitCue::StageNotice) {
    switch (stage) {
      case WaitStage::BoostingLowLight: return "Işık az, ışığı ayarlıyorum.";
      case WaitStage::HoldingSteady: return "Kolunu bir an sabit tut.";
      case WaitStage::Analyzing: return "İnceliyorum.";
      case WaitStage::Capturing: return "Çekiyorum.";
      default: return "Bakıyorum.";
    }
  }
  if (cue == WaitCue::Filler) {
    if (stage == WaitStage::BoostingLowLight) return "Işığı ayarlıyorum.";
    if (stage == WaitStage::HoldingSteady) return "Kolunu sabit tut.";
    if (stage == WaitStage::Analyzing && task == WaitTask::Answer) return "İnceliyorum.";
  }
  switch (cue) {
    case WaitCue::Filler:
      switch (task) {
        case WaitTask::ReadText: return "Okuyorum.";
        case WaitTask::Location: return "Konumuna bakıyorum.";
        case WaitTask::Connect: return "Bağlanıyorum.";
        default: return "Bakıyorum.";
      }
    case WaitCue::StillWorking:
      switch (task) {
        case WaitTask::ReadText: return "Hâlâ okuyorum, az kaldı.";
        case WaitTask::Location: return "Konum hâlâ aranıyor. Açık alanda bekle.";
        case WaitTask::Connect: return "Hâlâ bağlanıyorum.";
        default: return "Hâlâ çalışıyorum, az kaldı.";
      }
    case WaitCue::SlowHint:
      return task == WaitTask::Connect
                 ? "Bağlantı zayıf. Vazgeçmek için durdurma tuşuna bas."
                 : "Bu biraz uzun sürdü. Beklemek istemezsen durdurma tuşuna bas.";
    case WaitCue::Timeout:
      switch (task) {
        case WaitTask::ReadText: return "Okunamadı. Bağlantı yok olabilir. Tekrar denemek için okuma tuşuna bas.";
        case WaitTask::Location: return "Konum bulunamadı. Açık alanda tekrar dene.";
        case WaitTask::Connect: return "Bağlanılamadı. Biraz sonra tekrar dene.";
        default: return "Cevap alınamadı. Biraz sonra tekrar dene.";
      }
    default:
      return "";
  }
}

// Short Turkish wording (UTF-8) for the speech/prompt layer; empty for cues that are not spoken.
inline const char* promptFor(WaitCue cue, WaitTask task) {
  return stagePromptFor(cue, task, WaitStage::Idle);
}

}  // namespace rehber::system
