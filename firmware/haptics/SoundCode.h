#pragma once
#include <cstdint>

#include "DirectionCode.h"
// Silent sound code: which information sound was heard (doorbell, knock, baby ...), by vibration only,
// for quiet mode and for deafblind wearers - see docs/architecture/SES_TANIMA.md §5.
//
//   marker   .  .  .  —     three quick shorts, then a long (= TactonId::SoundHeard): "a SOUND follows"
//   pause    the clock's group pause (900 ms standard)
//   number   the haptic clock's own hour group: LONG = 5, short = 1    e.g. 2 = . .   6 = — .
//
// One grammar for every code the wearer reads: the haptic clock, the direction code and this code all
// say their number with the clock's hour group. Both code markers put a short right before a long,
// which a clock group never does (longs come first), so neither can start a time readout:
//   direction  . — — .   (two longs in the middle, ends short)
//   sound      . . . —   (three shorts, ends long)
// The two markers differ in 3 of 4 pulses (3 robust cues). Under the perception model the sound marker
// is >= kCoreMarginX100 from every tacton for every ClockTiming preset (tests/media/sound_code_test.cpp).
//
// Numbers. The number of LONGs (0 / 1 / 2: the robust cue, 3.5:1 in length) tells the kind of sound,
// the shorts tell which one. A miscounted short still gives the right kind:
//   no long  door and people     1 doorbell   2 door knock   3 baby crying   4 cough
//   1 long   devices and water   5 beep       6 kettle       7 water running   (8, 9 free)
//   2 longs  animals            10 dog       11 cat                            (12 free)
// The sounds that are on by default and need an answer (someone at the door) get the shortest codes:
// one / two shorts. No group has more than 4 pulses (9 = — . . . . is left free). Free numbers keep
// room for new sounds (a taught sound, shouting) without renumbering codes people have learned.
//
// Length: marker 4 + number <= 4 steps = 8 <= ClockPattern::kMaxSteps (a free number 9 would be 9).
// Longest assigned code (11, cat): standard 3.16 s, fast 2.54 s, child 3.19 s, senior 3.72 s.
namespace rehber::haptics {

constexpr uint16_t kSoundMarkShortMs = kDirectionMarkShortMs;  // TactonHaptic.h short "." (70 ms)
constexpr uint16_t kSoundMarkGapMs = kDirectionMarkGapMs;      // TactonHaptic.h fast gap (90 ms)
constexpr uint8_t kSoundMarkSteps = 4;

// SoundAlert values (firmware/sensors/SoundAlertDetector.h; numbers are stable, append only). Kept as
// plain numbers so haptics does not depend on sensors; the test checks them against the enum.
namespace sound_alert {
constexpr uint8_t kDoorbell = 4;
constexpr uint8_t kDoorKnock = 6;
constexpr uint8_t kCough = 7;
constexpr uint8_t kBabyCry = 8;
constexpr uint8_t kDog = 9;
constexpr uint8_t kCat = 10;
constexpr uint8_t kWaterRunning = 11;
constexpr uint8_t kBeep = 12;
constexpr uint8_t kKettle = 13;
}  // namespace sound_alert

// The code number (1..12) of an information sound; 0 for safety sounds (smoke, siren, horn, glass: they
// keep their alarm tactons) and for anything unknown.
constexpr uint8_t soundCodeNumber(uint8_t soundAlertValue) {
  switch (soundAlertValue) {
    case sound_alert::kDoorbell: return 1;
    case sound_alert::kDoorKnock: return 2;
    case sound_alert::kBabyCry: return 3;
    case sound_alert::kCough: return 4;
    case sound_alert::kBeep: return 5;
    case sound_alert::kKettle: return 6;
    case sound_alert::kWaterRunning: return 7;
    case sound_alert::kDog: return 10;
    case sound_alert::kCat: return 11;
    default: return 0;
  }
}

// The SoundAlert value of a code number; 0 for a free or invalid number.
constexpr uint8_t soundAlertOfCode(uint8_t number) {
  if (number == 0) return 0;
  for (uint8_t v = 1; v < 64; ++v) {
    if (soundCodeNumber(v) == number) return v;
  }
  return 0;
}

// The marker alone (no number): what SoundHeard feels like at this timing. Ends clean (no trailing gap).
inline ClockPattern encodeSoundMarker(ClockTiming t = {}) {
  ClockPattern p{};
  const uint16_t lvl = t.intensityPermille;
  p.steps[p.count++] = {kSoundMarkShortMs, kSoundMarkGapMs, lvl};
  p.steps[p.count++] = {kSoundMarkShortMs, kSoundMarkGapMs, lvl};
  p.steps[p.count++] = {kSoundMarkShortMs, kSoundMarkGapMs, lvl};
  p.steps[p.count++] = {t.longMs, 0, lvl};
  p.hourTaps = 0;
  return p;
}

// Marker, the clock's group pause, then the number as the clock's hour group. number 1..12 (free
// numbers are valid codes too); count == 0 for anything else.
inline ClockPattern encodeSoundCode(uint8_t number, ClockTiming t = {}) {
  if (number < 1 || number > 12) return ClockPattern{};
  ClockPattern p = encodeSoundMarker(t);
  const uint16_t lvl = t.intensityPermille;
  p.steps[p.count - 1].gapMs = t.groupGapMs;
  // Number group: identical to encodeTime()'s hour group (9 = LONG + 4 short, 10-12 = LONG LONG + 0-2).
  for (uint8_t i = 0; i < number / 5u; ++i) p.steps[p.count++] = {t.longMs, t.gapMs, lvl};
  for (uint8_t i = 0; i < number % 5u; ++i) p.steps[p.count++] = {t.shortMs, t.gapMs, lvl};
  p.steps[p.count - 1].gapMs = 0;
  p.hourTaps = uint8_t(p.count - kSoundMarkSteps);  // here: the taps of the number group
  return p;
}

// Is group `g` of a pattern the sound marker (short short short LONG)?
inline bool isSoundMarker(const TapGroups& g, uint8_t group) {
  if (group >= g.n || g.len[group] != kSoundMarkSteps) return false;
  const uint8_t s = g.start[group];
  return !g.isLong[s] && !g.isLong[s + 1] && !g.isLong[s + 2] && g.isLong[s + 3];
}

// Code number 1..12 of a sound code, read the way a wearer does (DirectionCode.h readGroups());
// 0 = not a sound code (a time, a direction, a tacton, anything else).
inline uint8_t decodeSoundCode(const ClockPattern& p, ClockTiming t = {}) {
  const TapGroups g = readGroups(p, t);
  if (!g.endsClean || g.n != 2 || !isSoundMarker(g, 0)) return 0;
  return hourOfGroup(g, 1);
}

}  // namespace rehber::haptics
