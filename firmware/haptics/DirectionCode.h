#pragma once
#include <cmath>
#include <cstdint>

#include "HapticClock.h"
// Silent direction code: a clock direction ("saat 3 yönünde") told by vibration only, for places
// where speech is not possible (bus, lesson) - see docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md.
//
//   marker   .  —  —  .     short-LONG-LONG-short, 90 ms apart: "a DIRECTION follows"
//   pause    (the clock's group pause, 900 ms standard)
//   hour     the haptic clock's own hour group: LONG = 5, short = 1    e.g. 3 = . . .   9 = — . . . .
//
// Why this marker:
//  - One numeric code for the user: the hour part is exactly HapticClock's hour group, same
//    durations and gaps, so whoever reads the time by touch already reads directions.
//  - It cannot start a time readout: in the clock grammar longs always come before shorts inside
//    a group (7 = LONG short short), so a short followed by a long within a group never happens.
//    The wearer's rule is one sentence: "kısa, hemen ardından uzun geldiyse saat değil, yöndür".
//  - It is not a tacton: under the perception model (TactonPerception.h) the marker alone is at
//    least kCoreMarginX100 (1.5 robust cues) from every tacton for every ClockTiming preset; the
//    nearest are Arrived (. — .: one extra long) and the — — — alarm family (first pulse short).
//    Shorter markers cannot reach that margin: the best 1-3 pulse rhythm that breaks the clock
//    grammar stays at 1.25 cues (exhaustive search in tests/media/taptic_direction_test.cpp).
//  - The marker uses the vocabulary's short tap (70 ms, as Left/Arrived) and the clock's long, so
//    it reads as short / long both against tactons (<= 100 / >= 200 ms) and against the clock
//    (split at the middle of its long and short).
// Length: marker 4 + hour <= 5 steps = 9 <= ClockPattern::kMaxSteps. Longest code (9 o'clock):
// standard 3.85 s, fast 3.05 s, child 3.92 s, senior 4.63 s.
namespace rehber::haptics {

constexpr uint16_t kDirectionMarkShortMs = 70;  // TactonHaptic.h short "."
constexpr uint16_t kDirectionMarkGapMs = 90;    // TactonHaptic.h fast gap
constexpr uint8_t kDirectionMarkSteps = 4;

// Azimuth (degrees, clockwise positive: right = +90, see CAM_PARCASI_VE_SESSIZ_YON.md §4.1) to a
// clock hour 1..12: 0 -> 12, +90 -> 3, -90 -> 9, +-180 -> 6. Any angle wraps. 30 deg sectors centred
// on the hours, half-open [h*30 - 15, h*30 + 15). Not finite -> 0 (encodeDirection(0) is empty).
inline uint8_t clockFromAzimuth(float azimuthDeg) {
  if (!std::isfinite(azimuthDeg)) return 0;
  float a = std::fmod(azimuthDeg + 15.0f, 360.0f);
  if (a < 0.0f) a += 360.0f;
  uint8_t sector = uint8_t(a / 30.0f);  // 0..12 (12 only when a rounds up to 360)
  sector = uint8_t(sector % 12u);
  return sector == 0 ? uint8_t(12) : sector;
}

// Pattern for one clock hour (1..12); count == 0 for anything else.
inline ClockPattern encodeDirection(uint8_t clockHour, ClockTiming t = {}) {
  ClockPattern p{};
  if (clockHour < 1 || clockHour > 12) return p;
  const uint16_t lvl = t.intensityPermille;
  p.steps[p.count++] = {kDirectionMarkShortMs, kDirectionMarkGapMs, lvl};
  p.steps[p.count++] = {t.longMs, kDirectionMarkGapMs, lvl};
  p.steps[p.count++] = {t.longMs, kDirectionMarkGapMs, lvl};
  p.steps[p.count++] = {kDirectionMarkShortMs, t.groupGapMs, lvl};
  // Hour group: identical to encodeTime()'s (9 = LONG + 4 short, 10-12 = LONG LONG + 0-2 short).
  for (uint8_t i = 0; i < clockHour / 5u; ++i) p.steps[p.count++] = {t.longMs, t.gapMs, lvl};
  for (uint8_t i = 0; i < clockHour % 5u; ++i) p.steps[p.count++] = {t.shortMs, t.gapMs, lvl};
  p.steps[p.count - 1].gapMs = 0;
  p.hourTaps = uint8_t(p.count - kDirectionMarkSteps);  // here: the taps of the hour group
  return p;
}

// ---- Reading a pattern the way a wearer does (tests, and a strict check for the clock) ----
// Pulses are long or short by the middle of the clock's long and short; groups are split by the
// middle of the in-group gap and the group pause.
struct TapGroups {
  static constexpr uint8_t kMax = ClockPattern::kMaxSteps;
  uint8_t n = 0;                 // groups
  uint8_t start[kMax] = {};
  uint8_t len[kMax] = {};
  bool isLong[kMax] = {};
  bool endsClean = false;        // last step has no trailing gap
};

inline TapGroups readGroups(const ClockPattern& p, ClockTiming t) {
  TapGroups g;
  if (p.count == 0 || p.count > ClockPattern::kMaxSteps) return g;
  const uint16_t split = uint16_t((t.longMs + t.shortMs) / 2u);
  const uint16_t groupSplit = uint16_t((t.gapMs + t.groupGapMs) / 2u);
  bool open = false;
  for (uint8_t i = 0; i < p.count; ++i) {
    g.isLong[i] = p.steps[i].onMs > split;
    if (!open) {
      g.start[g.n] = i;
      g.len[g.n] = 0;
      ++g.n;
      open = true;
    }
    ++g.len[g.n - 1];
    if (p.steps[i].gapMs > groupSplit) open = false;
  }
  g.endsClean = p.steps[p.count - 1].gapMs == 0;
  return g;
}

// Hour group L^a S^b with a <= 2, b <= 4: 5a + b in 1..12; anything else 0.
inline uint8_t hourOfGroup(const TapGroups& g, uint8_t group) {
  if (group >= g.n) return 0;
  const uint8_t s = g.start[group], n = g.len[group];
  uint8_t longs = 0, shorts = 0;
  for (uint8_t i = 0; i < n; ++i) {
    if (g.isLong[s + i]) {
      if (shorts) return 0;  // a long after a short: not a number
      ++longs;
    } else {
      ++shorts;
    }
  }
  if (longs > 2 || shorts > 4) return 0;
  const uint8_t h = uint8_t(5u * longs + shorts);
  return h >= 1 && h <= 12 ? h : 0;
}

// Minute group L^a S^b with a <= 3, b <= 2 (15 / 5 minutes): 5..55; anything else 0.
inline uint8_t minuteOfGroup(const TapGroups& g, uint8_t group) {
  if (group >= g.n) return 0;
  const uint8_t s = g.start[group], n = g.len[group];
  uint8_t longs = 0, shorts = 0;
  for (uint8_t i = 0; i < n; ++i) {
    if (g.isLong[s + i]) {
      if (shorts) return 0;
      ++longs;
    } else {
      ++shorts;
    }
  }
  if (longs > 3 || shorts > 2 || longs + shorts == 0) return 0;
  return uint8_t(15u * longs + 5u * shorts);
}

// Strict haptic-clock grammar: one hour group, optionally one minute group. decodeTime() in
// HapticClock.h is deliberately lenient (it reads anything); this is the check a wearer applies.
inline bool isClockTime(const ClockPattern& p, ClockTiming t = {}) {
  const TapGroups g = readGroups(p, t);
  if (!g.endsClean || g.n < 1 || g.n > 2) return false;
  if (hourOfGroup(g, 0) == 0) return false;
  return g.n == 1 || minuteOfGroup(g, 1) != 0;
}

// Clock hour 1..12 of a direction code; 0 = not a direction code.
inline uint8_t decodeDirection(const ClockPattern& p, ClockTiming t = {}) {
  const TapGroups g = readGroups(p, t);
  if (!g.endsClean || g.n != 2 || g.len[0] != kDirectionMarkSteps) return 0;
  const bool marker = !g.isLong[0] && g.isLong[1] && g.isLong[2] && !g.isLong[3];
  if (!marker) return 0;
  return hourOfGroup(g, 1);
}

}  // namespace rehber::haptics
