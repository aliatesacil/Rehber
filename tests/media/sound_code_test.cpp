// Sessiz ses kodu (SoundCode.h) ve "ses duydum" tactonu (SoundHeard).
// Derleme (tek satır): g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I.
//   tests/media/sound_code_test.cpp -o /tmp/sound_code_test && /tmp/sound_code_test
#include <cstdio>
#include <cstdlib>
#include <vector>

#include "../../firmware/haptics/AdaptiveHaptics.h"
#include "../../firmware/haptics/SoundCode.h"
#include "../../firmware/haptics/TactonPerception.h"
#include "../../firmware/sensors/SoundAlertDetector.h"

using namespace rehber::haptics;
namespace per = rehber::haptics::perception;
using rehber::sensors::SoundAlert;

static int g_failures = 0;
static int g_checks = 0;
#define CHECK(cond)                                                     \
  do {                                                                  \
    ++g_checks;                                                         \
    if (!(cond)) {                                                      \
      std::printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);       \
      ++g_failures;                                                     \
    }                                                                   \
  } while (0)

// The plain numbers in SoundCode.h are the SoundAlert enum values.
static_assert(sound_alert::kDoorbell == uint8_t(SoundAlert::Doorbell), "SoundAlert value");
static_assert(sound_alert::kDoorKnock == uint8_t(SoundAlert::DoorKnock), "SoundAlert value");
static_assert(sound_alert::kCough == uint8_t(SoundAlert::Cough), "SoundAlert value");
static_assert(sound_alert::kBabyCry == uint8_t(SoundAlert::BabyCry), "SoundAlert value");
static_assert(sound_alert::kDog == uint8_t(SoundAlert::Dog), "SoundAlert value");
static_assert(sound_alert::kCat == uint8_t(SoundAlert::Cat), "SoundAlert value");
static_assert(sound_alert::kWaterRunning == uint8_t(SoundAlert::WaterRunning), "SoundAlert value");
static_assert(sound_alert::kBeep == uint8_t(SoundAlert::Beep), "SoundAlert value");
static_assert(sound_alert::kKettle == uint8_t(SoundAlert::Kettle), "SoundAlert value");
static_assert(soundCodeNumber(sound_alert::kDoorbell) == 1 && soundAlertOfCode(11) == sound_alert::kCat,
              "constexpr");

struct Preset {
  const char* name;
  ClockTiming t;
  uint32_t assignedMaxMs;  // longest code of an assigned sound
  uint32_t anyMaxMs;       // any number 1..12 (= the direction code's limits)
};
static const Preset kPresets[] = {{"standard", ClockTiming::standard(), 3200, 4000},
                                  {"senior", ClockTiming::senior(), 3800, 5000},
                                  {"child", ClockTiming::child(), 3200, 4000},
                                  {"fast", ClockTiming::fast(), 2600, 3500}};

static const char* soundName(uint8_t v) {
  switch (v) {
    case sound_alert::kDoorbell: return "kapi zili";
    case sound_alert::kDoorKnock: return "kapi tiklatma";
    case sound_alert::kBabyCry: return "bebek";
    case sound_alert::kCough: return "oksuruk";
    case sound_alert::kBeep: return "bip";
    case sound_alert::kKettle: return "caydanlik";
    case sound_alert::kWaterRunning: return "akan su";
    case sound_alert::kDog: return "kopek";
    case sound_alert::kCat: return "kedi";
    default: return "(bos)";
  }
}

static per::Signature sig(const TactonStep* s, uint8_t n) { return per::signatureOf(TactonPattern{s, n, true}); }

static uint8_t pulsesOf(uint8_t number) { return uint8_t(number / 5u + number % 5u); }

static void testNumbers() {
  const uint8_t info[] = {sound_alert::kDoorbell, sound_alert::kDoorKnock, sound_alert::kCough,
                          sound_alert::kBabyCry,  sound_alert::kDog,       sound_alert::kCat,
                          sound_alert::kWaterRunning, sound_alert::kBeep,  sound_alert::kKettle};
  bool used[13] = {};
  for (uint8_t v : info) {
    const uint8_t n = soundCodeNumber(v);
    CHECK(n >= 1 && n <= 12);
    CHECK(!used[n]);  // one number per sound
    used[n] = true;
    CHECK(soundAlertOfCode(n) == v);
    CHECK(pulsesOf(n) <= 4);  // no 5-pulse group (9 = — . . . . stays free)
  }
  // Safety sounds keep their alarm tactons and have no number; so does anything unknown.
  for (SoundAlert a : {SoundAlert::None, SoundAlert::SmokeAlarm, SoundAlert::Siren, SoundAlert::CarHorn,
                       SoundAlert::GlassBreak}) {
    CHECK(soundCodeNumber(uint8_t(a)) == 0);
    if (a != SoundAlert::None) CHECK(isSafetyAlarmTacton(rehber::sensors::soundAlertTacton(a)));
  }
  for (unsigned v = rehber::sensors::kSoundAlertCount + 1u; v < 256u; ++v) CHECK(soundCodeNumber(uint8_t(v)) == 0);
  CHECK(soundAlertOfCode(0) == 0 && soundAlertOfCode(8) == 0 && soundAlertOfCode(9) == 0 &&
        soundAlertOfCode(12) == 0 && soundAlertOfCode(13) == 0);
  // Every information sound of the detector has a number (and plays SoundHeard, see below).
  for (uint8_t v = 1; v <= rehber::sensors::kSoundAlertCount; ++v) {
    const rehber::haptics::TactonId t = rehber::sensors::soundAlertTacton(SoundAlert(v));
    const bool safety = isSafetyAlarmTacton(t);
    CHECK(safety == (soundCodeNumber(v) == 0));
    if (!safety && v != sound_alert::kDoorbell) CHECK(t == TactonId::SoundHeard);
  }
  // Doorbell: an information sound with code 1. Until SoundAlertDetector.h maps it to SoundHeard the
  // detector still says AlertDoorbell (a speech-paired notice, Ambient: dropped in quiet mode).
  {
    const TactonId t = rehber::sensors::soundAlertTacton(SoundAlert::Doorbell);
    CHECK(t == TactonId::SoundHeard || t == TactonId::AlertDoorbell);
    if (t != TactonId::SoundHeard) std::printf("  NOT: kapi zili hala AlertDoorbell (SoundAlertDetector.h esleme degisikligi bekleniyor)\n");
  }
  // The number of longs tells the kind: none = door and people, 1 = devices and water, 2 = animals.
  CHECK(soundCodeNumber(sound_alert::kDoorbell) / 5 == 0 && soundCodeNumber(sound_alert::kDoorKnock) / 5 == 0);
  CHECK(soundCodeNumber(sound_alert::kBabyCry) / 5 == 0 && soundCodeNumber(sound_alert::kCough) / 5 == 0);
  CHECK(soundCodeNumber(sound_alert::kBeep) / 5 == 1 && soundCodeNumber(sound_alert::kKettle) / 5 == 1);
  CHECK(soundCodeNumber(sound_alert::kWaterRunning) / 5 == 1);
  CHECK(soundCodeNumber(sound_alert::kDog) / 5 == 2 && soundCodeNumber(sound_alert::kCat) / 5 == 2);
  // The default-on information sounds (mask 0x003F: doorbell, knock) get the shortest codes.
  CHECK(pulsesOf(soundCodeNumber(sound_alert::kDoorbell)) == 1 && pulsesOf(soundCodeNumber(sound_alert::kDoorKnock)) == 2);
}

static void testSoundHeard() {
  const TactonPattern p = patternFor(TactonId::SoundHeard);
  const per::Signature heard = per::signatureOf(p);
  // SoundHeard is the standard-timing marker step for step: the same head with speech and in quiet mode.
  const ClockPattern m = encodeSoundMarker(ClockTiming::standard());
  CHECK(p.count == kSoundMarkSteps && m.count == kSoundMarkSteps);
  for (uint8_t i = 0; i < kSoundMarkSteps && i < p.count; ++i) {
    CHECK(p.steps[i].onMs == m.steps[i].onMs && p.steps[i].gapMs == m.steps[i].gapMs &&
          p.steps[i].intensityPermille == m.steps[i].intensityPermille);
  }
  // Not a Taptic tap: a Tap is one transient <= 100 ms (TapticEffects.h); SoundHeard has a long.
  bool hasLong = false;
  for (uint8_t i = 0; i < p.count; ++i) hasLong = hasLong || p.steps[i].onMs > per::kShortMaxMs;
  CHECK(hasLong && p.count > 1);
  // Information, not danger: Normal class. Felt in quiet mode at the softest reliable level; the old
  // doorbell notice (Ambient) is dropped there.
  CHECK(classOf(TactonId::SoundHeard) == CueClass::Normal);
  CHECK(classOf(TactonId::AlertDoorbell) == CueClass::Ambient);
  struct Raw final : TactonOutput {
    uint16_t d = 0;
    bool setDrive(uint16_t v) override { d = v; return true; }
  } raw;
  AdaptiveTactonOutput out(raw);
  out.setContext({true, true, 0.0f});  // worn, quiet
  CHECK(!out.suppressed(classOf(TactonId::SoundHeard)) && out.suppressed(classOf(TactonId::AlertDoorbell)));
  CHECK(out.map(700, CueClass::Normal) == out.floorPermille());
  CHECK(out.map(700, CueClass::Normal) < out.map(1000, classOf(TactonId::AlertGlass)));  // never as strong as glass
  // AlertGlass shares the first three shorts: it differs at the 4th pulse and stays >= 1.5 cues away.
  CHECK(per::distanceX100(TactonId::SoundHeard, TactonId::AlertGlass) >= per::kCoreMarginX100);
  CHECK(heard.count == 4);
}

static void testCodes() {
  CHECK(encodeSoundCode(0).count == 0 && encodeSoundCode(13).count == 0 && encodeSoundCode(255).count == 0);
  CHECK(decodeSoundCode(ClockPattern{}) == 0);
  const per::Signature heardSig = per::signatureOf(patternFor(TactonId::SoundHeard));
  uint16_t longestTactonGap = 0;
  for (uint8_t i = uint8_t(per::kFirstTacton); i <= uint8_t(per::kLastTacton); ++i) {
    const TactonPattern tp = patternFor(TactonId(i));
    for (uint8_t j = 0; j < tp.count; ++j) {
      if (tp.steps[j].gapMs > longestTactonGap) longestTactonGap = tp.steps[j].gapMs;
    }
  }
  CHECK(longestTactonGap == 300);
  std::printf("Ses kodu (once isaret . . . -, sonra numara: uzun = 5, kisa = 1):\n");
  for (const Preset& pr : kPresets) {
    const ClockTiming t = pr.t;
    uint32_t longestAssigned = 0, longestAny = 0;
    uint32_t longestDirection = 0;
    for (uint8_t h = 1; h <= 12; ++h) {
      const uint32_t d = durationMs(encodeDirection(h, t));
      if (d > longestDirection) longestDirection = d;
    }
    // The marker alone.
    const ClockPattern mk = encodeSoundMarker(t);
    CHECK(mk.count == kSoundMarkSteps && mk.steps[kSoundMarkSteps - 1].gapMs == 0);
    const per::Signature ms = sig(mk.steps, mk.count);
    CHECK(ms.count == heardSig.count && ms.tempo == heardSig.tempo);
    for (uint8_t i = 0; i < ms.count; ++i) CHECK(ms.cls[i] == heardSig.cls[i]);  // same rhythm as SoundHeard
    uint16_t nearest = 0xFFFF;
    TactonId nearestId = TactonId::None;
    for (uint8_t i = uint8_t(per::kFirstTacton); i <= uint8_t(per::kLastTacton); ++i) {
      if (TactonId(i) == TactonId::SoundHeard) continue;  // the marker is SoundHeard
      const uint16_t dist = per::distanceX100(ms, per::signatureOf(patternFor(TactonId(i))));
      CHECK(dist >= per::kCoreMarginX100);
      if (dist < nearest) {
        nearest = dist;
        nearestId = TactonId(i);
      }
    }
    // The direction marker is 3 robust cues away (it differs in 3 of 4 pulses).
    const ClockPattern dir = encodeDirection(1, t);
    TactonStep dmark[kDirectionMarkSteps];
    for (uint8_t i = 0; i < kDirectionMarkSteps; ++i) dmark[i] = dir.steps[i];
    dmark[kDirectionMarkSteps - 1].gapMs = 0;
    const uint16_t toDirection = per::distanceX100(ms, sig(dmark, kDirectionMarkSteps));
    CHECK(toDirection >= 2 * per::kCoreMarginX100);
    // The marker breaks the clock grammar (a short right before a long): neither an hour nor a minute.
    {
      const TapGroups g = readGroups(mk, t);
      CHECK(g.n == 1 && isSoundMarker(g, 0) && hourOfGroup(g, 0) == 0 && minuteOfGroup(g, 0) == 0);
      CHECK(!isClockTime(mk, t) && decodeDirection(mk, t) == 0 && decodeSoundCode(mk, t) == 0);
    }

    for (uint8_t n = 1; n <= 12; ++n) {
      const ClockPattern p = encodeSoundCode(n, t);
      CHECK(p.count >= kSoundMarkSteps + 1 && p.count <= ClockPattern::kMaxSteps);
      CHECK(p.steps[p.count - 1].gapMs == 0);
      CHECK(decodeSoundCode(p, t) == n);  // round trip
      CHECK(!isClockTime(p, t));          // never a time
      CHECK(decodeDirection(p, t) == 0);  // never a direction
      // Marker = encodeSoundMarker, then exactly the clock's group pause.
      for (uint8_t i = 0; i < kSoundMarkSteps; ++i) {
        CHECK(p.steps[i].onMs == mk.steps[i].onMs && p.steps[i].intensityPermille == mk.steps[i].intensityPermille);
        CHECK(p.steps[i].gapMs == (i + 1 < kSoundMarkSteps ? mk.steps[i].gapMs : t.groupGapMs));
      }
      // The number group is the haptic clock's own hour group, step for step.
      const ClockPattern clk = encodeTime(n, 0, t);
      CHECK(p.hourTaps == clk.hourTaps && p.count == kSoundMarkSteps + clk.hourTaps);
      for (uint8_t i = 0; i < clk.hourTaps; ++i) {
        const TactonStep& a = p.steps[kSoundMarkSteps + i];
        const TactonStep& b = clk.steps[i];
        CHECK(a.onMs == b.onMs && a.gapMs == b.gapMs && a.intensityPermille == b.intensityPermille);
      }
      // The whole code against the tactons (SoundHeard aside: the code starts with it on purpose). The
      // model reads one group: its tempo is the mean gap, so the group pause is averaged away (fast
      // preset, code 1 vs AlertGlass: 1 cue). The wearer decides at the marker (>= 1.5 cues, above), and
      // the pause itself is a cue no tacton has: >= 2x the longest gap of any tacton.
      const per::Signature whole = sig(p.steps, p.count);
      for (uint8_t i = uint8_t(per::kFirstTacton); i <= uint8_t(per::kLastTacton); ++i) {
        if (TactonId(i) == TactonId::SoundHeard) continue;
        CHECK(per::distanceX100(whole, per::signatureOf(patternFor(TactonId(i)))) >= per::kDistinctX100);
      }
      CHECK(p.steps[kSoundMarkSteps - 1].gapMs >= 2u * longestTactonGap);
      const uint32_t d = durationMs(p);
      CHECK(d <= pr.anyMaxMs && d <= longestDirection);
      if (d > longestAny) longestAny = d;
      const uint8_t v = soundAlertOfCode(n);
      if (v != 0) {
        CHECK(d <= pr.assignedMaxMs);
        if (d > longestAssigned) longestAssigned = d;
      }
      if (&pr == &kPresets[0]) {
        std::printf("  %2u %-14s ", unsigned(n), soundName(v));
        for (uint8_t i = 0; i < p.count; ++i) {
          std::printf("%s%s", p.steps[i].onMs > (t.longMs + t.shortMs) / 2 ? "-" : ".", i == 3 ? " | " : " ");
        }
        std::printf("%*s%u ms\n", int(2 * (ClockPattern::kMaxSteps - p.count)), "", unsigned(d));
      }
    }
    std::printf("  %-8s isaret %u ms; en uzun atanmis %u ms (sinir %u), herhangi %u ms (sinir %u, en uzun yon %u);"
                " isaretin en yakin tactonu id %u mesafe %u, yon isaretine %u\n",
                pr.name, unsigned(durationMs(mk)), unsigned(longestAssigned), unsigned(pr.assignedMaxMs),
                unsigned(longestAny), unsigned(pr.anyMaxMs), unsigned(longestDirection), unsigned(nearestId),
                unsigned(nearest), unsigned(toDirection));

    // No direction and no time of day reads as a sound code.
    for (uint8_t h = 1; h <= 12; ++h) CHECK(decodeSoundCode(encodeDirection(h, t), t) == 0);
    for (int hh = 0; hh < 24; ++hh) {
      for (int mm = 0; mm < 60; ++mm) CHECK(decodeSoundCode(encodeTime(uint8_t(hh), uint8_t(mm), t), t) == 0);
    }
  }
  // Why . . . — : of all 4-pulse rhythms (70 ms short, clock long, one gap, all three levels) that break
  // the clock grammar, list those >= 1.5 cues from every tacton and from the direction marker.
  {
    const ClockTiming t = ClockTiming::standard();
    const ClockPattern dir = encodeDirection(1, t);
    TactonStep dmark[kDirectionMarkSteps];
    for (uint8_t i = 0; i < kDirectionMarkSteps; ++i) dmark[i] = dir.steps[i];
    dmark[kDirectionMarkSteps - 1].gapMs = 0;
    const per::Signature dsig = sig(dmark, kDirectionMarkSteps);
    int passing = 0;
    bool chosenPasses = false;
    std::printf("  4 vuruslu uygun isaretler:");
    for (uint8_t bits = 0; bits < 16; ++bits) {
      bool sbl = false, seenShort = false;
      uint8_t longs = 0;
      for (uint8_t i = 0; i < 4; ++i) {
        const bool isLong = (bits >> i) & 1u;
        longs = uint8_t(longs + isLong);
        if (isLong && seenShort) sbl = true;
        if (!isLong) seenShort = true;
      }
      if (!sbl && longs <= 2) continue;  // a valid clock group: a number, not a marker
      for (uint16_t gap : {uint16_t(90), uint16_t(180), uint16_t(300)}) {
        bool ok = true;
        for (uint16_t lvl : {uint16_t(500), uint16_t(700), uint16_t(900)}) {
          TactonStep s[4];
          for (uint8_t i = 0; i < 4; ++i) s[i] = {uint16_t((bits >> i) & 1u ? t.longMs : 70), gap, lvl};
          s[3].gapMs = 0;
          const per::Signature c = sig(s, 4);
          if (per::distanceX100(c, dsig) < per::kCoreMarginX100) ok = false;
          for (uint8_t i = uint8_t(per::kFirstTacton); i <= uint8_t(per::kLastTacton); ++i) {
            if (TactonId(i) == TactonId::SoundHeard) continue;
            if (per::distanceX100(c, per::signatureOf(patternFor(TactonId(i)))) < per::kCoreMarginX100) ok = false;
          }
        }
        if (!ok) continue;
        ++passing;
        std::printf(" ");
        for (uint8_t i = 0; i < 4; ++i) std::printf("%c", (bits >> i) & 1u ? '-' : '.');
        std::printf("/%u", unsigned(gap));
        if (bits == 0x8 && gap == 90) chosenPasses = true;  // . . . —, fast
      }
    }
    std::printf("  (%d)\n", passing);
    CHECK(chosenPasses);
  }
  // Played on the step player like the clock: one pulse per step, motor off at the end.
  {
    struct Out final : TactonOutput {
      std::vector<uint16_t> w;
      bool setDrive(uint16_t v) override {
        w.push_back(v);
        return true;
      }
    } out;
    StepSequencePlayer player(out);
    const ClockPattern p = encodeSoundCode(soundCodeNumber(sound_alert::kCat));
    CHECK(player.play(p, 0));
    uint32_t t = 0;
    for (; player.active() && t < 10000; t += 10) player.poll(t);
    int pulses = 0;
    for (uint16_t v : out.w) pulses += v > 0;
    CHECK(!player.active() && out.w.back() == 0 && pulses == p.count);
    CHECK(t >= durationMs(p) && t <= durationMs(p) + 60);
  }
}

int main() {
  testNumbers();
  testSoundHeard();
  testCodes();
  if (g_failures) {
    std::printf("%d hata / %d kontrol\n", g_failures, g_checks);
    return EXIT_FAILURE;
  }
  std::printf("sound_code_test: OK (%d kontrol)\n", g_checks);
  return EXIT_SUCCESS;
}
