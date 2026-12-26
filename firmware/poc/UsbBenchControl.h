#pragma once
#include <cstdint>
// Pure C++17 control logic for the bench ESP32-CAM sketch (firmware/esp32/RehberUsbRead):
//   1. FlashGuard: thermal & glare safety for the built-in GPIO4 white LED (soft ramp,
//      burst duration limit, cooldown, visibility beacon pulse).
//   2. BenchButton: optional tactile push-button on free GPIO13 (INPUT_PULLUP -> GND,
//      never GPIO0/XCLK) with debounce, short press (READ), double press (LIGHT),
//      and long hold (STOP / cancel).
// No Arduino dependency so host tests verify every edge case under ASan/UBSan.
namespace rehber::poc::bench {

constexpr uint8_t kFlashMaxDuty = 255;
constexpr uint8_t kFlashSoftCap = 180;      // glare-safe ceiling for auto/torch (<= ~70 %)
constexpr uint8_t kBeaconDuty = 140;        // noticeable in dark without blinding
constexpr uint32_t kBeaconPeriodMs = 1000;
constexpr uint32_t kBeaconOnMs = 60;

// Thermal protection for the tiny AI-Thinker on-board white LED + AMS1117 5V/3.3V drop.
// High duty (>160) caps at 5 s; medium duty (61..160) caps at 15 s; gentle fill (<=60) at 45 s.
// A torch is never brighter than kFlashSoftCap (glare). Capture flashes may use the full 255 for a moment, but their
// on-time fills a leaky heat bucket (noteShot) so a fast auto-read loop cannot keep the LED near full power.
// The limits are engineering assumptions for this LED, not a thermal measurement on the board.
class FlashGuard {
 public:
  void setTorch(uint8_t duty, uint32_t nowMs) {
    if (duty > kFlashSoftCap) duty = kFlashSoftCap;
    if (duty == 0) {
      torchDuty_ = 0;
      torchActive_ = false;
      return;
    }
    if (coolingDown(nowMs)) {
      torchDuty_ = 0;
      torchActive_ = false;
      return;
    }
    if (!torchActive_) torchStartMs_ = nowMs;
    torchActive_ = true;
    torchDuty_ = duty;
  }

  void setBeacon(bool on, uint32_t nowMs) {
    if (beaconOn_ == on) return;
    beaconOn_ = on;
    beaconPhaseMs_ = nowMs;
  }

  // Clamp a single-shot capture flash (always brief, < 600 ms, capped at kFlashMaxDuty). 0 while cooling down.
  uint8_t shotDuty(uint8_t requested, uint32_t nowMs) const {
    if (coolingDown(nowMs)) return 0;
    return requested;
  }

  // Account for a capture flash that was on for `onMs` at `duty`. Weighted like maxTorchMs (1 above 160, 1/3 for
  // 61..160, 1/9 at <= 60) into "high-duty milliseconds"; the bucket drains 1 ms per kShotDrainDiv ms, so shots may
  // average a quarter duty cycle at high duty indefinitely. Reaching kShotBudgetMs starts the normal cooldown, which
  // also switches a torch off (reported once by pollIdle's timedOut).
  void noteShot(uint8_t duty, uint32_t onMs, uint32_t nowMs) {
    drainShotHeat(nowMs);
    if (duty == 0 || onMs == 0) return;
    const uint32_t add = duty > 160 ? onMs : (duty > 60 ? (onMs + 2u) / 3u : (onMs + 8u) / 9u);
    shotHeatMs_ += add;
    if (shotHeatMs_ >= kShotBudgetMs) {
      shotHeatMs_ = 0;
      startCooldown(nowMs);
      if (torchActive_) {
        torchActive_ = false;
        torchDuty_ = 0;
        torchCutPending_ = true;
      }
    }
  }
  uint32_t shotHeatMs() const { return shotHeatMs_; }

  // Poll every loop iteration; returns the PWM duty (0..255) for GPIO4 when idle (not shooting).
  // Sets `timedOut` true on the single tick where thermal protection shuts the torch off.
  uint8_t pollIdle(uint32_t nowMs, bool* timedOut = nullptr) {
    if (timedOut) *timedOut = torchCutPending_;
    torchCutPending_ = false;
    drainShotHeat(nowMs);
    if (cooldownActive_ && int32_t(nowMs - cooldownUntilMs_) >= 0) cooldownActive_ = false;
    if (torchActive_) {
      const uint32_t limit = maxTorchMs(torchDuty_);
      if (uint32_t(nowMs - torchStartMs_) >= limit) {
        torchActive_ = false;
        torchDuty_ = 0;
        startCooldown(nowMs);
        if (timedOut) *timedOut = true;
        return 0;
      }
      return torchDuty_;
    }
    if (beaconOn_ && !cooldownActive_) {
      const uint32_t phase = uint32_t(nowMs - beaconPhaseMs_) % kBeaconPeriodMs;
      return phase < kBeaconOnMs ? kBeaconDuty : uint8_t(0);
    }
    return 0;
  }

  bool torchOn() const { return torchActive_; }
  uint8_t torchDuty() const { return torchDuty_; }
  bool beaconOn() const { return beaconOn_; }
  bool coolingDown(uint32_t nowMs) const {
    return cooldownActive_ && int32_t(nowMs - cooldownUntilMs_) < 0;
  }

  static constexpr uint32_t kCooldownMs = 6000;
  static constexpr uint32_t kShotBudgetMs = 5000;   // same as the high-duty torch limit
  static constexpr uint32_t kShotDrainDiv = 4;
  static constexpr uint32_t maxTorchMs(uint8_t duty) {
    return duty > 160 ? 5000u : (duty > 60 ? 15000u : 45000u);
  }

 private:
  void startCooldown(uint32_t nowMs) {
    cooldownActive_ = true;
    cooldownUntilMs_ = nowMs + kCooldownMs;
  }
  // Drains whole steps only and keeps the remainder, so frequent polling does not slow the drain.
  void drainShotHeat(uint32_t nowMs) {
    const uint32_t steps = uint32_t(nowMs - shotHeatAtMs_) / kShotDrainDiv;
    shotHeatAtMs_ += steps * kShotDrainDiv;
    shotHeatMs_ = shotHeatMs_ > steps ? shotHeatMs_ - steps : 0u;
  }

  bool torchActive_ = false;
  bool torchCutPending_ = false;
  uint32_t shotHeatMs_ = 0;
  uint32_t shotHeatAtMs_ = 0;
  uint8_t torchDuty_ = 0;
  uint32_t torchStartMs_ = 0;
  bool cooldownActive_ = false;
  uint32_t cooldownUntilMs_ = 0;
  bool beaconOn_ = false;
  uint32_t beaconPhaseMs_ = 0;
};

// Decides when the auto exposure has absorbed a capture flash. Measured on the board (OV3660, 10 Dec 2026): a read
// frame taken two frames after the LED came on was 50-100 % clipped white at duty 120-255 on a near page, and the AEC
// needed 0.4-1.4 s to settle, sometimes hunting. The sketch feeds the mean luma of each frame (1/8-scale decode) and
// sends the first frame that ends a steady run (kSteadyPairs consecutive small steps) and is not blown out; after
// kMaxMs it gives up and sends the latest frame.
class FlashSettle {
 public:
  static constexpr int kMaxStep = 6;        // mean luma change between consecutive frames that counts as steady
  static constexpr int kSteadyPairs = 2;    // three frames in a row within kMaxStep: one small step can be a turn
  static constexpr int kMaxLuma = 215;      // a steady but still blown-out frame is not accepted
  static constexpr int kMinFrames = 3;      // the first frame may predate the LED (GRAB_LATEST)
  static constexpr uint32_t kMaxMs = 1500;  // then the latest frame goes, whatever it looks like

  void start(uint32_t nowMs) {
    startMs_ = nowMs;
    frames_ = 0;
    prev_ = -1;
    run_ = 0;
    timedOut_ = false;
  }
  // `luma` 0..255, or -1 when the frame could not be measured. True: send this frame.
  bool settled(int luma, uint32_t nowMs) {
    ++frames_;
    const bool small = luma >= 0 && prev_ >= 0 && (luma > prev_ ? luma - prev_ : prev_ - luma) <= kMaxStep;
    run_ = small ? run_ + 1 : 0;
    prev_ = luma;
    if (frames_ >= kMinFrames && run_ >= kSteadyPairs && luma <= kMaxLuma) return true;
    timedOut_ = uint32_t(nowMs - startMs_) >= kMaxMs;
    return timedOut_;
  }
  int frames() const { return frames_; }
  bool timedOut() const { return timedOut_; }

 private:
  uint32_t startMs_ = 0;
  int frames_ = 0;
  int prev_ = -1;
  int run_ = 0;
  bool timedOut_ = false;
};

enum class BenchBtnEvent : uint8_t { None = 0, Read, Light, Stop };

// Debounced single physical button (optional on GPIO13, active-low to GND).
//   1 short tap   -> Read  (emitted after double-tap window so double-tap does not double-fire)
//   2 short taps  -> Light (instant room-light check / Light Seeker toggle)
//   long hold     -> Stop  (emitted immediately at 700 ms for instant cancel/barge-in)
class BenchButton {
 public:
  static constexpr uint32_t kDebounceMs = 35;
  static constexpr uint32_t kLongHoldMs = 700;
  static constexpr uint32_t kDoubleGapMs = 360;

  BenchBtnEvent update(bool pressedRaw, uint32_t nowMs) {
    if (pressedRaw != lastRaw_) {
      lastRaw_ = pressedRaw;
      rawChangedMs_ = nowMs;
    }
    if (uint32_t(nowMs - rawChangedMs_) >= kDebounceMs && stable_ != lastRaw_) {
      stable_ = lastRaw_;
      if (stable_) {
        pressMs_ = nowMs;
        longFired_ = false;
      } else if (!longFired_) {
        if (pendingTap_ && uint32_t(nowMs - tapMs_) <= kDoubleGapMs) {
          pendingTap_ = false;
          return BenchBtnEvent::Light;
        }
        pendingTap_ = true;
        tapMs_ = nowMs;
      }
    }
    if (stable_ && !longFired_ && uint32_t(nowMs - pressMs_) >= kLongHoldMs) {
      longFired_ = true;
      pendingTap_ = false;
      return BenchBtnEvent::Stop;
    }
    if (pendingTap_ && !stable_ && uint32_t(nowMs - tapMs_) >= kDoubleGapMs) {
      pendingTap_ = false;
      return BenchBtnEvent::Read;
    }
    return BenchBtnEvent::None;
  }

 private:
  bool lastRaw_ = false;
  bool stable_ = false;
  bool longFired_ = false;
  bool pendingTap_ = false;
  uint32_t rawChangedMs_ = 0;
  uint32_t pressMs_ = 0;
  uint32_t tapMs_ = 0;
};

}  // namespace rehber::poc::bench
