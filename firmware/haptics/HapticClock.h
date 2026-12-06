#pragma once
#include <cstdint>
#include "TactonHaptic.h"
// Silent time by touch: the bracelet taps the time so it can be read without any sound.
//
// Asking a talking device for the time is exactly what cannot be done in a lesson, a meeting, a
// mosque, a cinema or next to a sleeping child - and blind users report a strong preference for
// tactile aids over spoken ones. The code is deliberately tiny so it can be learned in a minute:
//
//   hours (12-hour clock)   LONG = 5 hours, short = 1 hour      e.g. 7 o'clock = LONG short short
//   pause
//   minutes (nearest 5)     LONG = 15 minutes, short = 5 minutes e.g. 40 min    = LONG LONG short short
//
// No minute taps means "on the hour". At most 5 taps per group; the whole time takes under 6 s.
// Long and short differ 3.5:1 in length, which is far above the duration difference people can
// tell apart on the wrist. Minutes round to the nearest 5 (xx:58 becomes the next hour).
namespace rehber::haptics {

struct ClockPattern {
  static constexpr uint8_t kMaxSteps = 10;
  TactonStep steps[kMaxSteps];
  uint8_t count;
  uint8_t hourTaps;  // steps [0, hourTaps) are the hour group
};

struct ClockTiming {
  uint16_t longMs = 420;
  uint16_t shortMs = 120;
  uint16_t gapMs = 200;
  uint16_t groupGapMs = 900;
  uint16_t intensityPermille = 700;

  static constexpr ClockTiming standard() { return {420, 120, 200, 900, 700}; }
  // Older wearers / reduced tactile temporal resolution: wider gaps & stronger taps (<7.5 s max).
  static constexpr ClockTiming senior() { return {480, 140, 280, 1100, 850}; }
  // Child wrists: lighter drive and clear separation (<6.3 s max).
  static constexpr ClockTiming child() { return {400, 120, 220, 950, 580}; }
  // Expert users: crisp fast readout (<4.5 s max).
  static constexpr ClockTiming fast() { return {320, 95, 150, 700, 680}; }
};

// What the pattern says, after rounding: hour12 in 1..12, minute in {0, 5, .. 55}.
struct ClockReading {
  uint8_t hour12;
  uint8_t minute;
};

constexpr ClockReading roundedReading(uint8_t hour24, uint8_t minute) {
  uint16_t total = uint16_t((hour24 % 24u) * 60u + (minute % 60u));
  total = uint16_t(((total + 2u) / 5u) * 5u % 1440u);
  const uint8_t h = uint8_t((total / 60u) % 12u);
  return {uint8_t(h == 0 ? 12 : h), uint8_t(total % 60u)};
}

inline ClockPattern encodeTime(uint8_t hour24, uint8_t minute, ClockTiming t = {}) {
  const ClockReading r = roundedReading(hour24, minute);
  ClockPattern p{};
  auto add = [&](uint8_t longs, uint8_t shorts) {
    for (uint8_t i = 0; i < longs; ++i) p.steps[p.count++] = {t.longMs, t.gapMs, t.intensityPermille};
    for (uint8_t i = 0; i < shorts; ++i) p.steps[p.count++] = {t.shortMs, t.gapMs, t.intensityPermille};
  };
  // 10, 11 and 12 would need LONG LONG + 0..2; keep groups <= 5 taps: 9 = LONG + 4 short.
  add(uint8_t(r.hour12 / 5u), uint8_t(r.hour12 % 5u));
  p.hourTaps = p.count;
  const uint8_t fives = uint8_t(r.minute / 5u);
  if (fives > 0) {
    p.steps[p.count - 1].gapMs = t.groupGapMs;
    add(uint8_t(fives / 3u), uint8_t(fives % 3u));
  }
  p.steps[p.count - 1].gapMs = 0;
  return p;
}

// Reads a pattern back the way a wearer would (long vs short by duration, groups by the long
// pause). Used by tests to prove every minute of the day is encoded unambiguously.
inline ClockReading decodeTime(const ClockPattern& p, ClockTiming t = {}) {
  const uint16_t split = uint16_t((t.longMs + t.shortMs) / 2u);
  const uint16_t groupSplit = uint16_t((t.gapMs + t.groupGapMs) / 2u);
  uint8_t hours = 0, minutes = 0;
  bool inMinutes = false;
  for (uint8_t i = 0; i < p.count; ++i) {
    const bool isLong = p.steps[i].onMs > split;
    if (!inMinutes) hours = uint8_t(hours + (isLong ? 5 : 1));
    else minutes = uint8_t(minutes + (isLong ? 15 : 5));
    if (p.steps[i].gapMs > groupSplit) inMinutes = true;
  }
  return {hours, minutes};
}

inline uint32_t durationMs(const ClockPattern& p) {
  uint32_t sum = 0;
  for (uint8_t i = 0; i < p.count; ++i) sum += uint32_t(p.steps[i].onMs) + p.steps[i].gapMs;
  return sum;
}

// Plays any step list on a TactonOutput. Same safety behaviour as TactonPlayer: the motor is
// switched off on stop(), at the end, and when polling stalls for more than 100 ms.
class StepSequencePlayer {
 public:
  explicit StepSequencePlayer(TactonOutput& out) : out_(out) {}

  bool play(const ClockPattern& pattern, uint32_t nowMs) {
    if (pattern.count == 0 || pattern.count > ClockPattern::kMaxSteps) return false;
    pattern_ = pattern;
    index_ = 0;
    on_ = true;
    active_ = true;
    atMs_ = lastMs_ = nowMs;
    if (!out_.setDrive(pattern_.steps[0].intensityPermille)) return fail();
    return true;
  }

  void stop() {
    out_.setDrive(0);
    active_ = false;
  }

  bool active() const { return active_; }

  void poll(uint32_t nowMs) {
    if (!active_) return;
    if (uint32_t(nowMs - lastMs_) > 100u) {
      fail();
      return;
    }
    lastMs_ = nowMs;
    const TactonStep& step = pattern_.steps[index_];
    if (on_) {
      if (uint32_t(nowMs - atMs_) < step.onMs) return;
      if (!out_.setDrive(0)) {
        fail();
        return;
      }
      atMs_ = nowMs;
      on_ = false;
      if (index_ + 1 >= pattern_.count) active_ = false;
      return;
    }
    if (uint32_t(nowMs - atMs_) < step.gapMs) return;
    ++index_;
    atMs_ = nowMs;
    on_ = true;
    if (!out_.setDrive(pattern_.steps[index_].intensityPermille)) fail();
  }

 private:
  bool fail() {
    out_.setDrive(0);
    active_ = false;
    return false;
  }

  TactonOutput& out_;
  ClockPattern pattern_{};
  uint8_t index_ = 0;
  bool on_ = false;
  bool active_ = false;
  uint32_t atMs_ = 0;
  uint32_t lastMs_ = 0;
};

}  // namespace rehber::haptics
