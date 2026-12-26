#pragma once
#include <cstdint>
#include "HapticClock.h"
#include "TactonHaptic.h"
// Per-user, context-aware vibration strength for the single wrist LRA.
//
// "Not felt" means the band is silent on the skin except when it has something to say, and then
// it is felt the first time without being startling. Two parts:
//
// 1. PerceptionStaircase: an adaptive 1-up / 2-down staircase (Levitt, 1971) that converges on the
//    level the wearer detects ~70.7 % of the time. Run once while seated (app: "Titreşimi bana göre
//    ayarla"); the band plays a short tap, the user answers felt / not felt with a key or by voice.
//    Wrist sensitivity differs widely between people, with age and with neuropathy (common with
//    diabetes, a leading cause of vision loss), so one factory strength is too strong for some
//    users and too weak for others.
//
// 2. AdaptiveTactonOutput: a TactonOutput decorator that maps the authored pattern intensities
//    (TactonHaptic.h, 0..1000) onto [reliable floor .. ceiling] for this user, raises the drive while
//    walking (arm movement raises the detection threshold), mutes ambient cues in quiet hours and
//    when the band is not worn, and never lets a safety cue fall below a firm floor.
namespace rehber::haptics {

struct StaircaseConfig {
  uint16_t startPermille = 600;
  uint16_t minPermille = 40;
  uint16_t maxPermille = 1000;
  uint16_t initialStep = 160;
  uint16_t minStep = 20;
  uint8_t reversalsToFinish = 8;
  uint8_t reversalsToAverage = 6;
  uint8_t maxTrials = 40;
};

class PerceptionStaircase {
 public:
  explicit PerceptionStaircase(StaircaseConfig c = {}) : c_(sanitize(c)), level_(c_.startPermille), step_(c_.initialStep) {}

  uint16_t level() const { return level_; }
  bool done() const { return done_; }
  uint8_t trials() const { return trials_; }
  uint8_t reversals() const { return reversals_; }
  // True when the user did not feel the strongest drive: the band cannot be felt where it sits
  // (strap too loose, or a different position / actuator is needed).
  bool ceilingHit() const { return ceilingMisses_ >= 2; }

  void answer(bool felt) {
    if (done_) return;
    ++trials_;
    int dir = 0;
    if (felt) {
      if (++feltRun_ >= 2) {
        feltRun_ = 0;
        dir = -1;
      }
      ceilingMisses_ = 0;
    } else {
      feltRun_ = 0;
      dir = +1;
      if (level_ >= c_.maxPermille) ++ceilingMisses_;
    }
    if (dir != 0) {
      if (lastDir_ != 0 && dir != lastDir_) {
        if (reversals_ < kMaxRev) revLevels_[reversals_] = level_;
        ++reversals_;
        if (step_ / 2 >= c_.minStep) step_ = uint16_t(step_ / 2);
        else step_ = c_.minStep;
      }
      lastDir_ = dir;
      int next = int(level_) + dir * int(step_);
      if (next < c_.minPermille) next = c_.minPermille;
      if (next > c_.maxPermille) next = c_.maxPermille;
      level_ = uint16_t(next);
    }
    if (reversals_ >= c_.reversalsToFinish || trials_ >= c_.maxTrials || ceilingHit()) done_ = true;
  }

  // Mean of the last reversal levels (or the current level if too few reversals were seen).
  uint16_t threshold() const {
    if (ceilingHit()) return c_.maxPermille;
    const uint8_t have = reversals_ < kMaxRev ? reversals_ : kMaxRev;
    if (have == 0) return level_;
    const uint8_t n = have < c_.reversalsToAverage ? have : c_.reversalsToAverage;
    uint32_t sum = 0;
    for (uint8_t i = 0; i < n; ++i) sum += revLevels_[have - 1 - i];
    return uint16_t((sum + n / 2) / n);
  }

 private:
  static constexpr StaircaseConfig sanitize(StaircaseConfig c) {
    if (c.maxPermille > 1000u) c.maxPermille = 1000u;
    if (c.minPermille > c.maxPermille) c.minPermille = c.maxPermille;
    if (c.startPermille < c.minPermille) c.startPermille = c.minPermille;
    if (c.startPermille > c.maxPermille) c.startPermille = c.maxPermille;
    if (c.minStep == 0u) c.minStep = 1u;
    if (c.initialStep < c.minStep) c.initialStep = c.minStep;
    if (c.reversalsToFinish == 0u) c.reversalsToFinish = 1u;
    if (c.reversalsToAverage == 0u) c.reversalsToAverage = 1u;
    if (c.maxTrials == 0u) c.maxTrials = 1u;
    return c;
  }

  static constexpr uint8_t kMaxRev = 16;
  StaircaseConfig c_;
  uint16_t level_;
  uint16_t step_;
  uint16_t revLevels_[kMaxRev] = {};
  uint8_t reversals_ = 0;
  uint8_t trials_ = 0;
  uint8_t feltRun_ = 0;
  uint8_t ceilingMisses_ = 0;
  int lastDir_ = 0;
  bool done_ = false;
};

enum class CueClass : uint8_t { Ambient = 0, Normal, Urgent };

inline CueClass classOf(TactonId id) {
  switch (id) {
    case TactonId::OffRoute:
    case TactonId::Stopped:
    case TactonId::SosCountdown:
    case TactonId::SosSent:
    case TactonId::AlarmSmoke:
    case TactonId::AlertSiren:
    case TactonId::AlertHorn:
    case TactonId::ChargePoorContact:
    case TactonId::FallWarning:
    case TactonId::BreakawayAlert:
    case TactonId::AlertGlass:  // glass break: safety cue, never below the 900 floor, plays in quiet mode
      return CueClass::Urgent;
    case TactonId::WorkingTick:
    case TactonId::WaitStageStep:
    case TactonId::KeyClick:
    case TactonId::ChargeFull:
    case TactonId::ChargeStarted:
    case TactonId::ChargeDisconnected:
    case TactonId::AlertDoorbell:
      return CueClass::Ambient;
    case TactonId::SoundHeard:  // information the wearer switched on, not danger: Normal, so it is still
    case TactonId::Reminder:    // felt in quiet mode, at the softest reliable level (not dropped like Ambient)
      return CueClass::Normal;
    default:
      return CueClass::Normal;
  }
}

struct HapticContext {
  bool worn = true;
  bool quiet = false;        // user quiet hours / sleep / meeting
  float motionRmsG = 0.0f;   // wrist acceleration RMS (gravity removed) over ~1 s
};

struct AdaptiveHapticConfig {
  uint16_t thresholdPermille = 300;   // from PerceptionStaircase; factory default until calibrated
  uint16_t reliableX100 = 150;        // floor = 1.5 x threshold: felt every time, not only 70 %
  uint16_t ceilingPermille = 1000;
  uint16_t urgentFloorPermille = 900; // safety cues never weaker than this
  uint16_t walkingBoostX100 = 160;    // up to 1.6 x while walking
  float walkStartRmsG = 0.10f;
  float walkFullRmsG = 0.35f;
};

class AdaptiveTactonOutput final : public TactonOutput {
 public:
  explicit AdaptiveTactonOutput(TactonOutput& raw, AdaptiveHapticConfig cfg = {}) : raw_(raw), cfg_(cfg) {}

  void setContext(const HapticContext& ctx) { ctx_ = ctx; }
  const HapticContext& context() const { return ctx_; }
  void setThreshold(uint16_t permille) { cfg_.thresholdPermille = permille > 1000 ? 1000 : permille; }
  uint16_t thresholdPermille() const { return cfg_.thresholdPermille; }
  void setProfileScalePermille(uint16_t scalePermille) {
    if (scalePermille < 400u) scalePermille = 400u;
    if (scalePermille > 1600u) scalePermille = 1600u;
    profileScalePermille_ = scalePermille;
  }
  uint16_t profileScalePermille() const { return profileScalePermille_; }
  void setCueClass(CueClass c) { cls_ = c; }
  CueClass cueClass() const { return cls_; }

  // Integrates PerceptionStaircase outcome. When ceilingHit() is true (e.g., diabetic neuropathy
  // or loose strap), enables pulse-width stretching (1.5x) and flags audio earcon reinforcement.
  void applyCalibration(const PerceptionStaircase& staircase) {
    setThreshold(staircase.threshold());
    neuropathyFallback_ = staircase.ceilingHit();
  }
  bool neuropathyFallback() const { return neuropathyFallback_; }
  uint16_t recommendedPulseScaleX100() const { return neuropathyFallback_ ? 150u : 100u; }
  bool requiresAudioReinforcement() const { return neuropathyFallback_; }

  // Ambient cues are dropped when the band is off the wrist or in quiet hours;
  // normal cues are dropped off the wrist (no buzzing on a table). Urgent cues always play.
  bool suppressed(CueClass c) const {
    if (c == CueClass::Urgent) return false;
    if (!ctx_.worn) return true;
    return ctx_.quiet && c == CueClass::Ambient;
  }

  uint16_t floorPermille() const {
    uint32_t f = uint32_t(cfg_.thresholdPermille) * cfg_.reliableX100 / 100u;
    return uint16_t(f > cfg_.ceilingPermille ? cfg_.ceilingPermille : f);
  }

  uint16_t map(uint16_t authored, CueClass c) const {
    if (authored == 0 || suppressed(c)) return 0;
    if (authored > 1000) authored = 1000;
    uint32_t scaledAuthored = uint32_t(authored) * profileScalePermille_ / 1000u;
    if (scaledAuthored > 1000u) scaledAuthored = 1000u;
    const uint32_t lo = floorPermille();
    const uint32_t hi = cfg_.ceilingPermille;
    uint32_t d = lo + (hi - lo) * scaledAuthored / 1000u;
    if (ctx_.quiet && c == CueClass::Normal) d = lo;   // quiet: the softest level still felt
    else d = d * boostX100() / 100u;
    if (c == CueClass::Urgent && d < cfg_.urgentFloorPermille) d = cfg_.urgentFloorPermille;
    if (d > hi) d = hi;
    return uint16_t(d);
  }

  bool setDrive(uint16_t authored) override { return raw_.setDrive(map(authored, cls_)); }

 private:
  uint32_t boostX100() const {
    if (cfg_.walkingBoostX100 <= 100u) return 100u;
    const float r = ctx_.motionRmsG;
    if (!(r > cfg_.walkStartRmsG)) return 100u;
    const float span = cfg_.walkFullRmsG - cfg_.walkStartRmsG;
    if (!(span > 1e-6f)) return cfg_.walkingBoostX100;
    float u = (r - cfg_.walkStartRmsG) / span;
    if (u > 1.0f) u = 1.0f;
    return 100u + uint32_t(float(cfg_.walkingBoostX100 - 100u) * u + 0.5f);
  }

  TactonOutput& raw_;
  AdaptiveHapticConfig cfg_;
  HapticContext ctx_;
  CueClass cls_ = CueClass::Normal;
  uint16_t profileScalePermille_ = 1000;
  bool neuropathyFallback_ = false;
};

// Play a tacton through the adaptive output. A suppressed cue does not occupy the player,
// and a rejected cue (preemption rules) leaves the class of the cue still playing untouched.
// `c` other than classOf(id): the same rhythm, stronger (the alarm clock wakes a sleeper with the reminder's shape).
inline bool playAdaptive(TactonPlayer& player, AdaptiveTactonOutput& out, TactonId id, uint32_t nowMs, CueClass c) {
  if (out.suppressed(c)) return false;
  player.setPulseWidthScaleX100(out.recommendedPulseScaleX100());
  const CueClass prev = out.cueClass();
  out.setCueClass(c);
  if (!player.play(id, nowMs)) {
    out.setCueClass(prev);
    return false;
  }
  return true;
}

inline bool playAdaptive(TactonPlayer& player, AdaptiveTactonOutput& out, TactonId id, uint32_t nowMs) {
  return playAdaptive(player, out, id, nowMs, classOf(id));
}

// Play a silent haptic clock pattern through AdaptiveTactonOutput (plays at quiet-mode floor when
// worn, suppressed automatically when off-wrist so it never buzzes on a table).
inline bool playAdaptiveClock(StepSequencePlayer& player, AdaptiveTactonOutput& out,
                              const ClockPattern& pattern, uint32_t nowMs) {
  if (out.suppressed(CueClass::Normal)) return false;
  const CueClass prev = out.cueClass();
  out.setCueClass(CueClass::Normal);
  if (!player.play(pattern, nowMs)) {
    out.setCueClass(prev);
    return false;
  }
  return true;
}

}  // namespace rehber::haptics
