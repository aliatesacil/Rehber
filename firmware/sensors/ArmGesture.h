#pragma once
#include <cmath>
#include <cstdint>

#include "AttitudeFilter.h"
// One-armed control: the arm that wears the watch gives the command, the other hand keeps the cane (23 Dec 2026).
//
//   DoubleTwist   the forearm turned out and back twice, quickly. raised() says where the arm is.
//   Shown         a DoubleTwist with the arm up, then the arm held still with the watch face not turned to the sky:
//                 the user is showing something. A photo needs both anyway.
//
// PocRuntime.h: anything running = stop; idle and arm down = listen; Shown = read. Raising the arm and holding it is not
// a command: a phone at the ear, a bus pole and a palm on the table look the same (tests/media/arm_gesture_benchmark.cpp).
//
// DoubleTwist is four half turns in alternating directions about the forearm. Each must be quick enough (peakDps), of
// a human size (minDeg..maxDeg), short (maxHalfMs) and mostly about the forearm (offAxis); no other turn may come
// shortly before the first or after the last. So one, three or five half turns, a key, a jar and a waving hand do not
// count. The answer comes settleMs after the last turn.
//
// Feed 50 Hz samples: accelerometer in mg, gyro in deg/s with the learned bias taken off. No heap. Thresholds come from
// simulated arms; nothing was measured on a wrist.
namespace rehber::sensors {

enum class ArmEvent : uint8_t { None = 0, DoubleTwist, Shown };

class ArmGesture {
 public:
  struct Config {
    uint8_t axis = 1;             // the sensor axis along the forearm (0 X, 1 Y, 2 Z)
    int8_t sign = 1;              // +1: it points to the hand
    float startDps = 90.0f;       // a turn begins above this and ends below endDps
    float endDps = 45.0f;
    float peakDps = 150.0f;
    float minDeg = 28.0f, maxDeg = 170.0f;
    float wobbleDeg = 18.0f;      // smaller turns are the hand settling
    float offAxis = 0.75f;        // rotation about the other axes, relative to the forearm's (RMS)
    uint16_t maxHalfMs = 620;
    uint16_t maxGapMs = 260;      // between two half turns
    uint16_t quietBeforeMs = 300;
    uint16_t settleMs = 350;
    uint16_t refractoryMs = 1200;
    float raisedDeg = -20.0f;     // the forearm at or above this elevation counts as raised
    uint8_t faceAxis = 2;         // the sensor axis out of the watch face, where the camera looks
    int8_t faceSign = 1;
    float faceMaxDeg = 30.0f;     // the camera may look this far above the horizon
    float stillDps = 25.0f, stillMg = 120.0f;
    uint16_t stillMs = 1200;
    uint16_t showWaitMs = 2100;   // it has to come to rest within this time after the DoubleTwist
  };

  ArmGesture() = default;
  explicit ArmGesture(const Config& c) : c_(c) {}

  ArmEvent update(uint32_t nowMs, const Vec3f& acc, const Vec3f& gyro) {
    if (!attitude_detail::finite(acc) || !attitude_detail::finite(gyro)) return ArmEvent::None;
    const uint32_t gap = started_ ? uint32_t(nowMs - lastMs_) : 20u;
    lastMs_ = nowMs;
    if (!started_ || gap > 200) {   // after a hole nothing is known about the turn before it
      started_ = true;
      quietSince_ = nowMs;
      restSince_ = nowMs;
      count_ = 0;
      turning_ = showing_ = false;
    }
    const float dt = float(gap > 200 ? 20u : gap) * 1e-3f;
    const float mag = attitude_detail::norm(acc);
    if (std::fabs(mag - 1000.0f) < 350.0f) {
      const float k = dt / (0.15f + dt);
      elevation_ += (elevation(acc, c_.axis, c_.sign, mag) - elevation_) * k;
      face_ += (elevation(acc, c_.faceAxis, c_.faceSign, mag) - face_) * k;
    }
    const float w = part(gyro, c_.axis, c_.sign);
    const float total = attitude_detail::dot(gyro, gyro);
    const ArmEvent twist = twistStep(nowMs, w, total - w * w, dt);
    if (std::sqrt(total) > c_.stillDps || std::fabs(mag - 1000.0f) > c_.stillMg) restSince_ = nowMs;
    if (twist != ArmEvent::None) {
      showing_ = raised();
      return twist;
    }
    if (showing_ && (turning_ || uint32_t(nowMs - firedMs_) > c_.showWaitMs)) showing_ = false;
    if (!showing_ || uint32_t(nowMs - restSince_) < c_.stillMs) return ArmEvent::None;
    showing_ = false;
    return raised() && face_ <= c_.faceMaxDeg ? ArmEvent::Shown : ArmEvent::None;
  }

  bool raised() const { return elevation_ >= c_.raisedDeg; }
  float elevationDeg() const { return elevation_; }

 private:
  static float part(const Vec3f& v, uint8_t axis, int8_t sign) {
    return (axis == 0 ? v.x : axis == 1 ? v.y : v.z) * (sign < 0 ? -1.0f : 1.0f);
  }
  static float elevation(const Vec3f& acc, uint8_t axis, int8_t sign, float mag) {
    return std::asin(attitude_detail::clampf(part(acc, axis, sign) / mag, -1.0f, 1.0f)) * attitude_detail::kRadToDeg;
  }

  ArmEvent twistStep(uint32_t nowMs, float w, float off2, float dt) {
    if (turning_ && (std::fabs(w) < c_.endDps || (w > 0) != (dir_ > 0))) finish(nowMs);
    if (!turning_ && std::fabs(w) >= c_.startDps) {
      turning_ = true;
      dir_ = w > 0 ? 1 : -1;
      beginMs_ = nowMs;
      peak_ = angle_ = on2_ = off2_ = 0;
    }
    if (turning_) {
      peak_ = std::fmax(peak_, std::fabs(w));
      angle_ += std::fabs(w) * dt;
      on2_ += w * w;
      off2_ += off2;
      return ArmEvent::None;
    }
    if (count_ == 4 && uint32_t(nowMs - endMs_) >= c_.settleMs) {
      count_ = 0;
      if (fired_ && uint32_t(nowMs - firedMs_) < c_.refractoryMs) return ArmEvent::None;
      fired_ = true;
      firedMs_ = nowMs;
      return ArmEvent::DoubleTwist;
    }
    if (count_ > 0 && count_ < 4 && uint32_t(nowMs - endMs_) > c_.maxGapMs) count_ = 0;
    return ArmEvent::None;
  }

  void finish(uint32_t nowMs) {   // a turn has ended: does it carry the gesture on?
    turning_ = false;
    if (angle_ < c_.wobbleDeg) return;
    const bool good = peak_ >= c_.peakDps && angle_ >= c_.minDeg && angle_ <= c_.maxDeg &&
                      uint32_t(nowMs - beginMs_) <= c_.maxHalfMs && off2_ <= c_.offAxis * c_.offAxis * on2_;
    const bool first = good && uint32_t(beginMs_ - quietSince_) >= c_.quietBeforeMs;
    const bool next = good && count_ > 0 && count_ < 4 && dir_ != lastDir_ && uint32_t(beginMs_ - endMs_) <= c_.maxGapMs;
    count_ = next ? uint8_t(count_ + 1) : first ? uint8_t(1) : uint8_t(0);
    lastDir_ = dir_;
    endMs_ = quietSince_ = nowMs;
  }

  Config c_{};
  bool started_ = false, turning_ = false, fired_ = false, showing_ = false;
  int8_t dir_ = 0, lastDir_ = 0;
  uint8_t count_ = 0;
  uint32_t lastMs_ = 0, beginMs_ = 0, endMs_ = 0, quietSince_ = 0, firedMs_ = 0, restSince_ = 0;
  float peak_ = 0, angle_ = 0, on2_ = 0, off2_ = 0, elevation_ = -60.0f, face_ = 0;
};

}  // namespace rehber::sensors
