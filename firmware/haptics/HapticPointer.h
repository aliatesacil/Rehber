#pragma once
#include <cmath>
#include <cstdint>
#include "TapticEffects.h"
// Haptic pointer: silent direction finding by turning the forearm (pure C++17, no Arduino, no heap).
//
// After a glass-shard scan the server returns up to 4 targets as (azimuth, distance). For ~20 s the
// wearer turns the forearm like a dial; every call to update() gets the forearm's current azimuth
// (AttitudeFilter::azimuthDeg of the pointing axis, relative to the scan start) and may return one Tap:
//   - Detents: a light Tick each time the pointer crosses a clock-hour sector edge (30 deg sectors
//     centred on the hours: edges at +-15, +-45, ... deg). A crossing counts only once the pointer is
//     hysteresisDeg past the edge, so jitter at an edge never double-ticks; each edge crossed gives
//     exactly one Tick (held back up to kTickStaleMs if another tap is too close, then dropped).
//   - Targets: entering a target's cone (+-halfWidthDeg; wider for near or large targets, see
//     halfWidthOf) gives a Click, or a StrongClick if the target is near (0 < distance <= nearCm).
//     While inside: Click every repeatMs, or DoubleClick every nearRepeatMs for a near target. The cone
//     is left at halfWidth + hysteresisDeg; leaving is silent. Inside two cones the nearer target wins
//     (unknown distance 0 counts as farthest).
//   - Spacing: no two taps closer than minGapMs (after a DoubleClick, minGapMs + kDoubleSpanMs). A due
//     target tap goes first and drops ticks waiting behind it.
//   - Time: update() returns Tap::None once durationMs has passed since begin() or after stop()
//     (heading drifts without a magnetometer, so the pointer is always time-limited).
// Angles wrap at +-180 deg; sweeps across 180 tick and track targets normally.
namespace rehber::haptics {

struct PointerTarget {
  int16_t azimuthDeg = 0;   // clockwise-positive, relative to the scan start (wrapped to (-180, 180])
  uint16_t distanceCm = 0;  // 0 = unknown
  bool large = false;       // a cluster rather than a single piece
};

// tap: what to play now (Tap::None most of the time). target: index (into begin()'s array) of the target
// the pointer is in at this moment, -1 if none; reported with every cue, also with Tap::None.
struct PointerCue {
  Tap tap = Tap::None;
  int8_t target = -1;
};

class HapticPointer {
 public:
  static constexpr uint8_t kMaxTargets = 4;
  struct Config {
    uint16_t detentDeg = 30;      // sector width; 0 = no detents
    uint16_t halfWidthDeg = 12;   // target cone half width
    uint16_t hysteresisDeg = 3;   // detent edges and cone exit
    uint16_t repeatMs = 400;      // Click period while on a target
    uint16_t nearRepeatMs = 250;  // DoubleClick period while on a near target
    uint16_t nearCm = 100;        // near: 0 < distance <= nearCm
    uint16_t minGapMs = 60;       // minimum spacing of any two taps
  };

  static constexpr float kNearRadiusCm = 15.0f;   // near targets: cone at least atan(15 cm / distance) wide
  static constexpr uint16_t kLargeExtraDeg = 5;   // clusters: wider cone
  static constexpr uint16_t kMaxHalfWidthDeg = 30;
  static constexpr uint16_t kDoubleSpanMs = 60;   // a DoubleClick lasts ~60 ms (TapticEffects.h)
  static constexpr uint16_t kTickStaleMs = 150;   // a Tick held back longer than this is dropped
  static constexpr uint8_t kMaxPendingTicks = 3;

  void setConfig(const Config& c) {
    cfg_ = c;
    if (cfg_.detentDeg > 180) cfg_.detentDeg = 180;
    if (cfg_.detentDeg > 0 && cfg_.hysteresisDeg > cfg_.detentDeg / 4) cfg_.hysteresisDeg = cfg_.detentDeg / 4;
    if (cfg_.hysteresisDeg > 30) cfg_.hysteresisDeg = 30;
    if (cfg_.halfWidthDeg > 90) cfg_.halfWidthDeg = 90;
    for (uint8_t i = 0; i < n_; ++i) hw_[i] = halfWidthOf(t_[i]);
  }
  const Config& config() const { return cfg_; }

  // Copies up to kMaxTargets targets (null or count 0: detents only) and starts a session of durationMs
  // (0: inactive). The first update() sets the starting sector without a Tick; if it is already inside a
  // target cone, that target's entry tap plays.
  void begin(const PointerTarget* targets, uint8_t count, uint32_t nowMs, uint32_t durationMs) {
    n_ = (targets == nullptr) ? 0 : (count > kMaxTargets ? kMaxTargets : count);
    for (uint8_t i = 0; i < n_; ++i) {
      t_[i] = targets[i];
      az_[i] = wrap180(float(targets[i].azimuthDeg));
      hw_[i] = halfWidthOf(targets[i]);
    }
    startMs_ = nowMs;
    durationMs_ = durationMs;
    running_ = durationMs > 0;
    haveAz_ = false;
    lastAz_ = unwrapped_ = 0.0f;
    sector_ = 0;
    active_ = -1;
    targetDue_ = entry_ = false;
    lastTargetTapMs_ = nowMs;
    pendingTicks_ = 0;
    lastCrossingMs_ = nowMs;
    hasTap_ = lastWasDouble_ = false;
    lastTapMs_ = nowMs;
  }

  void stop() { running_ = false; }

  bool active(uint32_t nowMs) const { return running_ && uint32_t(nowMs - startMs_) < durationMs_; }

  // pointingAzDeg: forearm azimuth (clockwise-positive). Call every ~10-20 ms.
  PointerCue update(float pointingAzDeg, uint32_t nowMs) {
    PointerCue cue;
    if (!active(nowMs)) {
      running_ = false;
      return cue;
    }
    if (!std::isfinite(pointingAzDeg)) {
      cue.target = active_;
      return cue;
    }
    const float az = wrap180(pointingAzDeg);

    // Detents on the unwrapped angle: one Tick per sector edge crossed, hysteresis past each edge.
    if (!haveAz_) {
      haveAz_ = true;
      unwrapped_ = az;
      sector_ = cfg_.detentDeg > 0 ? int32_t(std::floor(az / float(cfg_.detentDeg) + 0.5f)) : 0;
    } else {
      unwrapped_ += wrap180(az - lastAz_);
    }
    lastAz_ = az;
    if (cfg_.detentDeg > 0) {
      const float d = float(cfg_.detentDeg), h = float(cfg_.hysteresisDeg);
      while (unwrapped_ > (float(sector_) + 0.5f) * d + h) {
        ++sector_;
        crossing(nowMs);
      }
      while (unwrapped_ < (float(sector_) - 0.5f) * d - h) {
        --sector_;
        crossing(nowMs);
      }
      // Keep the unwrapped angle small after full turns (exact when the detent divides 360).
      if (std::fabs(unwrapped_) > 720.0f && 360u % cfg_.detentDeg == 0u) {
        const float turns = std::round(unwrapped_ / 360.0f);
        unwrapped_ -= turns * 360.0f;
        sector_ -= int32_t(turns) * int32_t(360u / cfg_.detentDeg);
      }
    }

    // Target under the pointer.
    const int8_t best = pick(az);
    if (best != active_) {
      active_ = best;
      targetDue_ = entry_ = best >= 0;
    } else if (best >= 0 && !targetDue_ && uint32_t(nowMs - lastTargetTapMs_) >= periodOf(best)) {
      targetDue_ = true;
    }

    // At most one tap per call; a due target tap wins over waiting ticks.
    if (pendingTicks_ > 0 && uint32_t(nowMs - lastCrossingMs_) > kTickStaleMs) pendingTicks_ = 0;
    if (gapOk(nowMs)) {
      if (targetDue_) {
        const bool near = isNear(active_);
        cue.tap = entry_ ? (near ? Tap::StrongClick : Tap::Click) : (near ? Tap::DoubleClick : Tap::Click);
        targetDue_ = entry_ = false;
        lastTargetTapMs_ = nowMs;
        pendingTicks_ = 0;
      } else if (pendingTicks_ > 0) {
        cue.tap = Tap::Tick;
        --pendingTicks_;
      }
      if (cue.tap != Tap::None) {
        hasTap_ = true;
        lastTapMs_ = nowMs;
        lastWasDouble_ = cue.tap == Tap::DoubleClick;
      }
    }
    cue.target = active_;
    return cue;
  }

  // Effective cone half width of a target: halfWidthDeg, +kLargeExtraDeg for a cluster, at least
  // atan(kNearRadiusCm / distance) (position error matters more up close), at most kMaxHalfWidthDeg.
  float halfWidthOf(const PointerTarget& t) const {
    float hw = float(cfg_.halfWidthDeg) + (t.large ? float(kLargeExtraDeg) : 0.0f);
    if (t.distanceCm > 0) {
      const float nearHw = std::atan(kNearRadiusCm / float(t.distanceCm)) * 57.29578f;
      if (nearHw > hw) hw = nearHw;
    }
    return hw > float(kMaxHalfWidthDeg) ? float(kMaxHalfWidthDeg) : hw;
  }

 private:
  static float wrap180(float d) {
    if (!std::isfinite(d)) return 0.0f;
    if (d > 180.0f || d <= -180.0f) d = std::fmod(d, 360.0f);
    if (d > 180.0f) d -= 360.0f;
    if (d <= -180.0f) d += 360.0f;
    return d;
  }

  bool isNear(int8_t i) const {
    return i >= 0 && t_[i].distanceCm > 0 && t_[i].distanceCm <= cfg_.nearCm;
  }
  uint32_t periodOf(int8_t i) const { return isNear(i) ? cfg_.nearRepeatMs : cfg_.repeatMs; }

  // Inside cones: the current target keeps its cone until halfWidth + hysteresis; others enter at halfWidth.
  // The nearest inside wins (distance 0 = unknown = farthest), then the smaller angular error.
  int8_t pick(float az) const {
    int8_t best = -1;
    uint32_t bestDist = 0;
    float bestErr = 0.0f;
    for (uint8_t i = 0; i < n_; ++i) {
      const float err = std::fabs(wrap180(az - az_[i]));
      const float limit = hw_[i] + (int8_t(i) == active_ ? float(cfg_.hysteresisDeg) : 0.0f);
      if (err > limit) continue;
      const uint32_t dist = t_[i].distanceCm > 0 ? t_[i].distanceCm : 0x10000u;
      if (best < 0 || dist < bestDist || (dist == bestDist && err < bestErr)) {
        best = int8_t(i);
        bestDist = dist;
        bestErr = err;
      }
    }
    return best;
  }

  void crossing(uint32_t nowMs) {
    if (pendingTicks_ < kMaxPendingTicks) ++pendingTicks_;
    lastCrossingMs_ = nowMs;
  }

  bool gapOk(uint32_t nowMs) const {
    if (!hasTap_) return true;
    const uint32_t gap = uint32_t(cfg_.minGapMs) + (lastWasDouble_ ? kDoubleSpanMs : 0u);
    return uint32_t(nowMs - lastTapMs_) >= gap;
  }

  Config cfg_{};
  PointerTarget t_[kMaxTargets]{};
  float az_[kMaxTargets]{};
  float hw_[kMaxTargets]{};
  uint8_t n_ = 0;
  uint32_t startMs_ = 0, durationMs_ = 0;
  bool running_ = false;
  bool haveAz_ = false;
  float lastAz_ = 0.0f, unwrapped_ = 0.0f;
  int32_t sector_ = 0;
  int8_t active_ = -1;
  bool targetDue_ = false, entry_ = false;
  uint32_t lastTargetTapMs_ = 0;
  uint8_t pendingTicks_ = 0;
  uint32_t lastCrossingMs_ = 0;
  bool hasTap_ = false, lastWasDouble_ = false;
  uint32_t lastTapMs_ = 0;
};

}  // namespace rehber::haptics
