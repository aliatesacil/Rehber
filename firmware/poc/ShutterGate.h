#pragma once
#include <atomic>
#include <cstdint>
// Waits for a still wrist before a read frame, for at most a few hundred milliseconds (pure C++17, host-tested in
// tests/poc/shutter_gate_test.cpp).
//
// Motion blur comes from the arm's ROTATION: px = rate [deg/s] x exposure [s] x 1600 px / 54 deg. At 33 ms of exposure
// 3 deg/s smear a UXGA frame by 3 px, 20 deg/s by 20 px. system/LowLightAssist.h StillnessGate only looks at |a| and
// only in a dim scene; a slow turn does not change |a|. This gate looks at the gyro, in any light.
//
// The rate must have its zero-rate offset removed (AttitudeFilter::gyroBiasDps): up to +-20 deg/s on an MPU6050, more
// than the threshold, so a raw rate would never look still and every read would wait for the full time. Until the
// offset is known the caller sends no samples, and without fresh samples (no IMU either) the gate is open.
//
// sample() runs on the loop task (core 1), open() on the camera task (core 0): each shared word is written by one side.
namespace rehber::poc {

class ShutterGate {
 public:
  // Starting values, not measured on a wrist.
  static constexpr float kStillDps = 5.0f;       // ~5 px at 33 ms, ~1.5 px at 10 ms
  static constexpr uint32_t kHoldMs = 60;        // still for this long (three 50 Hz samples): not a turning point
  static constexpr uint32_t kStaleMs = 100;      // no sample for this long: no IMU, do not wait

  void sample(float rateDps, uint32_t nowMs) {
    if (!(rateDps < kStillDps) || !seen_.load(std::memory_order_relaxed)) {   // NaN counts as moving
      movedMs_.store(nowMs, std::memory_order_relaxed);
    } else if (uint32_t(nowMs - movedMs_.load(std::memory_order_relaxed)) > 0x3FFFFFFFu) {
      movedMs_.store(nowMs - kHoldMs, std::memory_order_relaxed);   // weeks on a table: keep the age below the wrap
    }
    sampleMs_.store(nowMs, std::memory_order_relaxed);
    seen_.store(true, std::memory_order_release);
  }

  // True: take the frame now. `sinceMs` = when the wait began, `maxMs` = its limit (0 = never wait).
  bool open(uint32_t nowMs, uint32_t sinceMs, uint32_t maxMs) const {
    if (uint32_t(nowMs - sinceMs) >= maxMs || !seen_.load(std::memory_order_acquire)) return true;
    // Signed ages: the loop task may have stamped a sample just after the camera task read its clock.
    const uint32_t last = sampleMs_.load(std::memory_order_relaxed);
    if (int32_t(nowMs - last) >= int32_t(kStaleMs)) return true;
    // Measured up to the last sample, not up to now: a loop that is busy for a moment does not prove stillness.
    return int32_t(last - movedMs_.load(std::memory_order_relaxed)) >= int32_t(kHoldMs);
  }

 private:
  std::atomic<uint32_t> movedMs_{0}, sampleMs_{0};
  std::atomic<bool> seen_{false};
};

}  // namespace rehber::poc
