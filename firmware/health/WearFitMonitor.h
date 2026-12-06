#pragma once
#include <cstdint>
#include <cmath>
// On-wrist detection and strap-fit advice from the PPG front end (MAX30101 on the v84 floating
// island) and the accelerometer.
//
// Why: a band that is too tight is felt all day (and dampens the pulse signal); a loose band slides,
// rocks and lets light leak under the sensor. A blind user cannot see a fit indicator, so the band
// speaks one short, rate-limited hint ("Kayış gevşek, bir kademe sıkın") only while the arm is still.
// Off the wrist the band stops non-urgent vibration and lets the dock charge (ComfortGuard).
//
// Inputs per ~1 s window (all fractions of the ADC full scale):
//   irDc       : IR LED-on DC level      (skin proximity / optical coupling)
//   ambient    : LED-off level           (light leaking under the island -> gap)
//   piPct      : perfusion index, AC/DC % (pulsatile strength)
//   motionRmsG : wrist acceleration RMS with gravity removed
// Thresholds are starting values for calibration on the real sensor stack, not measured limits.
namespace rehber::health {

enum class WearState : uint8_t { Unknown = 0, OffWrist, OnWrist };
enum class FitAdvice : uint8_t { Unknown = 0, Good, Loose, Tight };

inline const char* fitAdviceText(FitAdvice a) {
  switch (a) {
    case FitAdvice::Good:
      return "Kayış oturuşu iyi.";
    case FitAdvice::Loose:
      return "Kayış gevşek. Bir kademe sıkın; bileklik kemiğin bir parmak üstünde dursun.";
    case FitAdvice::Tight:
      return "Kayış sıkı. Bir kademe gevşetin; altından bir parmak geçebilmeli.";
    default:
      return "";
  }
}

struct WearSample {
  uint32_t nowMs = 0;
  float irDc = 0.0f;
  float ambient = 0.0f;
  float piPct = 0.0f;
  float motionRmsG = 0.0f;
};

struct WearFitConfig {
  float onDc = 0.12f;            // put-on threshold
  float offDc = 0.06f;           // take-off threshold (hysteresis)
  uint32_t onDebounceMs = 1500;
  uint32_t offDebounceMs = 4000;
  float stillRmsG = 0.05f;       // fit is judged only while the arm rests
  float ambientLeakMax = 0.05f;
  float looseDcMax = 0.30f;
  float tightDcMin = 0.85f;
  float tightPiMax = 0.15f;
  float goodPiMin = 0.25f;
  uint32_t fitDebounceMs = 20000;     // still time a new fit verdict must persist
  uint32_t adviceIntervalMs = 600000; // at most one spoken hint per 10 min
  uint32_t maxSampleGapMs = 5000;     // ignore debounce jump across deep-sleep/stalled gaps
  bool breakawayDetect = false;       // child safety: flag sudden high-jerk strap pull-off
  float breakawayMotionG = 1.20f;     // pull/tug acceleration RMS threshold
  uint32_t breakawayWindowMs = 6000;  // off-wrist transition within this window after jerk

  static constexpr WearFitConfig standard() { return {}; }
  // Older wearers with thin/fragile skin: advise loosening earlier (~1.0 N target tension).
  static constexpr WearFitConfig fragileSkin() {
    WearFitConfig c{};
    c.tightDcMin = 0.78f;
    c.tightPiMax = 0.22f;
    return c;
  }
  // Child profile: enable breakaway / sudden strap-open alert for guardian safety.
  static constexpr WearFitConfig childSafety() {
    WearFitConfig c{};
    c.breakawayDetect = true;
    return c;
  }
};

class WearFitMonitor {
 public:
  explicit WearFitMonitor(WearFitConfig c = {}) : c_(c) {}

  void setConfig(WearFitConfig c) { c_ = c; }
  const WearFitConfig& config() const { return c_; }

  void update(const WearSample& s) {
    if (!started_) {
      started_ = true;
      lastMs_ = s.nowMs;
    }
    const uint32_t rawDt = uint32_t(s.nowMs - lastMs_);
    lastMs_ = s.nowMs;
    const bool valid = std::isfinite(s.irDc) && std::isfinite(s.ambient) && std::isfinite(s.piPct) &&
                       std::isfinite(s.motionRmsG);
    if (!valid) return;

    // Clear expired cooldown / jerk flags so a 49.7-day rollover never reactivates old timestamps.
    if (haveSpoken_ && uint32_t(s.nowMs - lastAdviceMs_) >= c_.adviceIntervalMs) {
      haveSpoken_ = false;
    }
    if (recentJerk_ && uint32_t(s.nowMs - lastJerkMs_) > c_.breakawayWindowMs) {
      recentJerk_ = false;
    }

    // Large sampling gap (e.g. deep sleep wake): do not jump past debounce timers on 1 sample.
    if (c_.maxSampleGapMs > 0u && rawDt > c_.maxSampleGapMs) {
      onMs_ = offMs_ = candMs_ = 0;
      return;
    }
    const uint32_t dt = rawDt;

    if (wear_ == WearState::OnWrist && c_.breakawayDetect && s.motionRmsG >= c_.breakawayMotionG) {
      recentJerk_ = true;
      lastJerkMs_ = s.nowMs;
    }

    // ---- wear state (debounced, hysteresis) ----
    const bool looksOn = s.irDc >= c_.onDc;
    const bool looksOff = s.irDc < c_.offDc;
    if (wear_ != WearState::OnWrist && looksOn) {
      onMs_ += dt;
      offMs_ = 0;
      if (onMs_ >= c_.onDebounceMs || wear_ == WearState::Unknown) setWear(WearState::OnWrist, s.nowMs);
    } else if (wear_ != WearState::OffWrist && looksOff) {
      offMs_ += dt;
      onMs_ = 0;
      if (offMs_ >= c_.offDebounceMs || wear_ == WearState::Unknown) setWear(WearState::OffWrist, s.nowMs);
    } else {
      onMs_ = offMs_ = 0;
    }
    if (wear_ == WearState::OnWrist) {
      wornMs_ = (UINT32_MAX - wornMs_ < dt) ? UINT32_MAX : (wornMs_ + dt);
    }
    if (wear_ != WearState::OnWrist) return;

    // ---- fit verdict (only while still) ----
    if (s.motionRmsG > c_.stillRmsG) return;
    FitAdvice cand = candidate_;
    if (s.ambient > c_.ambientLeakMax || s.irDc < c_.looseDcMax) cand = FitAdvice::Loose;
    else if (s.irDc > c_.tightDcMin && s.piPct < c_.tightPiMax) cand = FitAdvice::Tight;
    else if (s.piPct >= c_.goodPiMin) cand = FitAdvice::Good;
    if (cand != candidate_) {
      candidate_ = cand;
      candMs_ = 0;
    } else {
      candMs_ += dt;
    }
    if (candidate_ != FitAdvice::Unknown && candidate_ != fit_ && candMs_ >= c_.fitDebounceMs) {
      const FitAdvice prev = fit_;
      fit_ = candidate_;
      // Speak a problem; speak "good" only to confirm a fix the user just made.
      if (fit_ == FitAdvice::Loose || fit_ == FitAdvice::Tight || prev == FitAdvice::Loose ||
          prev == FitAdvice::Tight) {
        pending_ = fit_;
      }
    }
  }

  WearState wear() const { return wear_; }
  FitAdvice fit() const { return fit_; }
  bool worn() const { return wear_ == WearState::OnWrist; }
  uint32_t wornMs() const { return wornMs_; }
  bool wearChanged() {
    const bool c = wearChanged_;
    wearChanged_ = false;
    return c;
  }

  // Child safety: true once when a sudden tug/jerk immediately preceded an OffWrist transition.
  bool takeBreakawayAlert() {
    const bool b = breakawayPending_;
    breakawayPending_ = false;
    return b;
  }

  // BLE v1 FIT_ADVICE result encoding: 0=Unknown, 1=Good, 2=Loose, 3=Tight.
  uint8_t bleFitCode() const { return static_cast<uint8_t>(fit_); }

  // Returns true once for a new verdict, respecting the minimum interval between hints.
  bool takeAdvice(FitAdvice& out, uint32_t nowMs) {
    if (pending_ == FitAdvice::Unknown) return false;
    if (haveSpoken_ && uint32_t(nowMs - lastAdviceMs_) < c_.adviceIntervalMs && pending_ != FitAdvice::Good)
      return false;
    out = pending_;
    pending_ = FitAdvice::Unknown;
    lastAdviceMs_ = nowMs;
    haveSpoken_ = true;
    return true;
  }

 private:
  void setWear(WearState w, uint32_t nowMs) {
    if (w == wear_) return;
    const WearState prev = wear_;
    wear_ = w;
    wearChanged_ = true;
    onMs_ = offMs_ = 0;
    candidate_ = FitAdvice::Unknown;
    candMs_ = 0;
    if (w == WearState::OffWrist && prev == WearState::OnWrist && c_.breakawayDetect &&
        recentJerk_ && uint32_t(nowMs - lastJerkMs_) <= c_.breakawayWindowMs) {
      breakawayPending_ = true;
    }
    if (w != WearState::OnWrist) {
      fit_ = FitAdvice::Unknown;
      pending_ = FitAdvice::Unknown;
      recentJerk_ = false;
    }
  }

  WearFitConfig c_;
  WearState wear_ = WearState::Unknown;
  FitAdvice fit_ = FitAdvice::Unknown;
  FitAdvice candidate_ = FitAdvice::Unknown;
  FitAdvice pending_ = FitAdvice::Unknown;
  bool started_ = false;
  bool wearChanged_ = false;
  bool haveSpoken_ = false;
  bool recentJerk_ = false;
  bool breakawayPending_ = false;
  uint32_t lastMs_ = 0;
  uint32_t onMs_ = 0;
  uint32_t offMs_ = 0;
  uint32_t candMs_ = 0;
  uint32_t wornMs_ = 0;
  uint32_t lastAdviceMs_ = 0;
  uint32_t lastJerkMs_ = 0;
};

}  // namespace rehber::health
