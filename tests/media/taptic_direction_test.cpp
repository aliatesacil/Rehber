// Taptic tıkları (DRV2605L ROM etkileri, yedek darbe), DRV2605L yazmaç hesapları ve sessiz yön kodu.
// Derleme (tek satır): g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I.
//   tests/media/taptic_direction_test.cpp -o /tmp/taptic_direction_test && /tmp/taptic_direction_test
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <vector>

#include "../../firmware/haptics/DirectionCode.h"
#include "../../firmware/haptics/TactonPerception.h"
#include "../../firmware/haptics/TapticEffects.h"

using namespace rehber::haptics;
namespace drv = rehber::haptics::drv2605l;
namespace per = rehber::haptics::perception;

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

static const Tap kTaps[] = {Tap::Tick, Tap::Click, Tap::StrongClick, Tap::DoubleClick, Tap::Bump};

// The enum is shared with HapticPointer.h / PocRuntime.h: values and order are fixed.
static_assert(uint8_t(Tap::None) == 0 && uint8_t(Tap::Tick) == 1 && uint8_t(Tap::Click) == 2 &&
                  uint8_t(Tap::StrongClick) == 3 && uint8_t(Tap::DoubleClick) == 4 && uint8_t(Tap::Bump) == 5,
              "Tap is append-only");
// The register values PocHaptic writes are compile-time constants.
static_assert(drv::setupFor(drv::kPocLra).ratedVoltage == 70, "LRA rated voltage");
static_assert(drv::setupFor(drv::kPocErm).odClamp == 136, "ERM 3 V clamp");

static void testEffects() {
  for (bool lra : {false, true}) {
    CHECK(drv2605lEffect(Tap::None, lra) == 0);
    CHECK(drv2605lEffectAt(Tap::None, lra, 1000) == 0);
    for (Tap t : kTaps) {
      const uint8_t id = drv2605lEffect(t, lra);
      CHECK(id >= 1 && id <= 123);  // ROM range (SLOS854D §8.5.8.2.5)
      CHECK(drv2605lEffectAt(t, lra, 1000) == id);
      CHECK(drv2605lEffectAt(t, lra, 0) == 0);
      const EffectFamily f = drv2605lFamily(t, lra);
      CHECK(f.n >= 2 && f.v[0].percent == 100);
      for (uint8_t i = 1; i < f.n; ++i) CHECK(f.v[i].percent < f.v[i - 1].percent && f.v[i].id >= 1 && f.v[i].id <= 123);
      // Never weaker than asked: the chosen variant's strength covers the level.
      for (uint16_t lvl = 1; lvl <= 1000; ++lvl) {
        const uint8_t e = drv2605lEffectAt(t, lra, lvl);
        uint8_t pct = 0;
        for (uint8_t i = 0; i < f.n; ++i) if (f.v[i].id == e) pct = f.v[i].percent;
        CHECK(pct * 10u >= lvl || pct == 100);
      }
      for (Tap u : kTaps) if (u != t) CHECK(drv2605lEffect(u, lra) != id);  // every tap its own shape
    }
  }
  // Names from the TI effect list (SLOS854D §12.1.2).
  CHECK(drv2605lEffect(Tap::Tick, true) == 24);         // Sharp Tick 1 - 100 %
  CHECK(drv2605lEffect(Tap::Click, true) == 21);        // Medium Click 1 - 100 %
  CHECK(drv2605lEffect(Tap::StrongClick, true) == 17);  // Strong Click 1 - 100 %
  CHECK(drv2605lEffect(Tap::DoubleClick, true) == 27);  // Short Double Click Strong 1 - 100 %
  CHECK(drv2605lEffect(Tap::DoubleClick, false) == 10); // Double Click - 100 % (wider pair for an ERM)
  CHECK(drv2605lEffect(Tap::Bump, true) == 7);          // Soft Bump - 100 %
  CHECK(drv2605lEffectAt(Tap::Tick, true, 700) == 25);  // 80 %
  CHECK(drv2605lEffectAt(Tap::Tick, true, 500) == 26);  // 60 %
  CHECK(drv2605lEffectAt(Tap::Tick, true, 1200) == 24);
  CHECK(drv2605lEffectAt(Tap::StrongClick, true, 250) == 20);  // 30 %
  CHECK(drv2605lEffectAt(Tap::DoubleClick, false, 700) == 10);
  CHECK(drv2605lEffectAt(Tap::DoubleClick, false, 600) == 11);
  CHECK(drv2605lEffectAt(Tap::Bump, false, 200) == 9);

  // Libraries (SLOS854D Table 1).
  CHECK(drv2605lLibrary(true) == 6);
  CHECK(drv2605lLibrary(false) == 3);  // 3 V coin ERM, 87 ms rise -> C
  CHECK(drv2605lErmLibrary(1300, 50) == 1);
  CHECK(drv2605lErmLibrary(3000, 50) == 2);
  CHECK(drv2605lErmLibrary(3000, 70) == 3);
  CHECK(drv2605lErmLibrary(3000, 95) == 4);
  CHECK(drv2605lErmLibrary(3000, 120) == 4);
  CHECK(drv2605lErmLibrary(3000, 200) == 5);
  CHECK(drv2605lErmLibrary(4500, 40) == 7);
}

static void testFallback() {
  CHECK(fallbackPulse(Tap::None).count == 0 && fallbackDurationMs(Tap::None) == 0);
  uint32_t prevEnergy = 0;
  for (Tap t : kTaps) {
    const TapPulse p = fallbackPulse(t);
    CHECK(p.count == 1 || p.count == 2);
    // >= 2 loop periods (10 ms): the runtime's timing jitter keeps at least half the pulse.
    CHECK(p.onMs >= 20);
    // <= the tacton "short": a tap is never felt as a long pulse or a notice.
    CHECK(p.onMs <= per::kShortMaxMs && per::classifyPulse(p.onMs) == per::PulseClass::Short);
    CHECK(p.intensityPermille > 0 && p.intensityPermille <= 1000);
    if (p.count == 2) CHECK(p.gapMs >= 80);  // an unbraked coin ERM coasts ~100 ms
    if (p.count == 1) CHECK(p.gapMs == 0);
    CHECK(fallbackDurationMs(t) <= 200);
    // Drive energy per tap <= 60 ms at full drive: a fast dial sweep (6 ticks/s) stays far below the
    // ERM path's 75 % duty / 3 V mean limit (ermDutyPermille applies on top).
    const uint32_t energy = uint32_t(p.count) * p.onMs * p.intensityPermille;
    CHECK(energy <= 60u * 1000u);
    if (t == Tap::Tick || t == Tap::Click || t == Tap::StrongClick) {
      CHECK(energy > prevEnergy);  // light < firm < strong
      prevEnergy = energy;
    }
  }
  CHECK(fallbackPulse(Tap::Bump).intensityPermille < fallbackPulse(Tap::Click).intensityPermille);
  CHECK(fallbackPulse(Tap::Bump).onMs > fallbackPulse(Tap::StrongClick).onMs);  // soft = slower, rounder
  CHECK(fallbackPulse(Tap::DoubleClick).count == 2);
}

static void testRegisters() {
  // SLOS854D eq. 5, inverted. TI's own example (SLOA189 Table 6): 2 Vrms at 175 Hz -> 0x53.
  CHECK(drv::ratedVoltageLra(2000, 175) == 0x53);
  // VG0832012, 1.8 Vrms, 235 Hz, SAMPLE_TIME 300 us: 1.8 x sqrt(1 - 1.5e-3 x 235) / 20.58e-3 = 70.38 -> 70.
  CHECK(drv::ratedVoltageLra(1800, 235) == 70);
  // SAMPLE_TIME 150 us: 1.8 x sqrt(1 - 0.9e-3 x 235) / 20.58e-3 = 77.66 -> 77.
  CHECK(drv::ratedVoltageLra(1800, 235, 0) == 77);
  CHECK(drv::ratedVoltageLra(1800, 1200) == 0);  // impossible combination: nothing, not garbage
  // Round trip never above the rated Vrms (rounded down), within one step.
  CHECK(drv::lraVrmsMv(70, 235) <= 1800 && drv::lraVrmsMv(70, 235) + 30 >= 1800);
  CHECK(drv::lraVrmsMv(drv::kPocLra.ratedVrmsMv > 0 ? drv::setupFor(drv::kPocLra).ratedVoltage : 0, 235) <= 1850);
  // Eq. 9: 21.22 mV per step. 3 V -> 141.4 -> 141; 2.6 V -> 122.5 -> 122.
  CHECK(drv::odClampLra(3000) == 141);
  CHECK(drv::odClampLra(2600) == 122);
  // ERM open loop: 3 V -> 136 (the value PocHaptic used before, now derived). Both chips <= 3.0 V.
  CHECK(drv::odClampErmOpenLoop(3000) == 136);
  CHECK(136u * 2159u / 100u <= 3000u);           // DRV2605L, eq. 6: 21.59 mV -> 2936 mV
  CHECK(136u * 5600u / 255u <= 3000u);           // DRV2605, SLOA189 eq. 3: 21.96 mV -> 2986 mV
  CHECK(137u * 5600u / 255u > 3000u);            // one more step would exceed 3 V on a DRV2605
  // Eq. 4: 21.18 mV per step, 3 V -> 141.6 -> 141.
  CHECK(drv::ratedVoltageErmClosedLoop(3000) == 141);
  // DRIVE_TIME: LRA half period (200 Hz -> 2.5 ms -> 20, the datasheet's own example).
  CHECK(drv::driveTimeLra(200) == 20 && drv::driveTimeLraUs(20) == 2500);
  CHECK(drv::driveTimeLra(235) == 16);   // 2.128 ms -> 2.1 ms
  CHECK(drv::driveTimeLra(175) == 24);   // 2.857 ms -> 2.9 ms
  CHECK(drv::driveTimeLra(0) == 31 && drv::driveTimeLra(20) == 31 && drv::driveTimeLra(2000) == 0);
  CHECK(drv::driveTimeErm(4800) == 19);  // 0x13, the chip's default
  // LRA_PERIOD: 98.46 us per step.
  CHECK(drv::lraPeriodUs(43) == 4234 && drv::lraHzFromPeriod(43) == 236);
  CHECK(drv::lraHzFromPeriod(0) == 0);
  // Register builders against the datasheet defaults (SLOS854D Table 4) and SLOA189 Table 6.
  CHECK(drv::feedback(false, 3, 1, 2) == 0x36);
  CHECK(drv::feedback(true, 3, 1, 2) == 0xB6);
  CHECK(drv::control1(true, 19) == 0x93);
  CHECK(drv::control1(false, 19) == 0x13);
  CHECK(drv::control2(true, true, 3, 1, 1) == 0xF5);
  CHECK(drv::control3(2, true, false, false, false, false, false) == 0xA0);
  CHECK(drv::control3(2, false, false, false, false, false, false) == 0x80);
  CHECK(drv::control4(0, 2) == 0x20 && drv::control4(0, 3) == 0x30);
  CHECK(drv::rtpFromPermille(0) == 0 && drv::rtpFromPermille(1000) == 0x7F && drv::rtpFromPermille(5000) == 0x7F);
  CHECK(drv::rtpFromPermille(500) == 64);

  const drv::Setup l = drv::setupFor(drv::kPocLra);
  CHECK(l.ratedVoltage == 70 && l.odClamp == 122 && l.feedback == 0xAA && l.control1 == 0x90 &&
        l.control2 == 0xF5 && l.control3 == 0x80 && l.control4 == 0x30 && l.library == 6);
  // Steady drive below the overdrive clamp (the clamp wins otherwise): 20.58 x 70 = 1.44 V < 2.59 V.
  CHECK(uint32_t(l.ratedVoltage) * 2058u / 100u < uint32_t(l.odClamp) * 2122u / 100u);
  CHECK(uint32_t(l.odClamp) * 2122u / 100u <= drv::kPocLra.maxPeakMv);
  const drv::Setup e = drv::setupFor(drv::kPocErm);
  CHECK(e.ratedVoltage == 141 && e.odClamp == 136 && e.feedback == 0x36 && e.control1 == 0x93 &&
        e.control2 == 0xF5 && e.control3 == 0xA0 && e.control4 == 0x30 && e.library == 3);
  CHECK((e.feedback & drv::kFeedbackLra) == 0 && (l.feedback & drv::kFeedbackLra) != 0);
  CHECK(drv::calibrationFits(0xAA, true) && !drv::calibrationFits(0x36, true) && drv::calibrationFits(0x36, false));
  CHECK(drv::sampleTimeUs(0) == 150 && drv::sampleTimeUs(3) == 300);
  CHECK(drv::isqrt(0) == 0 && drv::isqrt(1) == 1 && drv::isqrt(15) == 3 && drv::isqrt(1000000000000ull) == 1000000);
}

struct Preset {
  const char* name;
  ClockTiming t;
  uint32_t maxMs;
};

static per::Signature signatureOfSteps(const TactonStep* s, uint8_t n) {
  return per::signatureOf(TactonPattern{s, n, true});
}

static void testAzimuth() {
  CHECK(clockFromAzimuth(0.0f) == 12);
  CHECK(clockFromAzimuth(90.0f) == 3);
  CHECK(clockFromAzimuth(-90.0f) == 9);
  CHECK(clockFromAzimuth(180.0f) == 6 && clockFromAzimuth(-180.0f) == 6);
  CHECK(clockFromAzimuth(30.0f) == 1 && clockFromAzimuth(60.0f) == 2 && clockFromAzimuth(-30.0f) == 11);
  CHECK(clockFromAzimuth(14.9f) == 12 && clockFromAzimuth(15.0f) == 1);
  CHECK(clockFromAzimuth(-15.0f) == 12 && clockFromAzimuth(-15.1f) == 11);
  CHECK(clockFromAzimuth(360.0f) == 12 && clockFromAzimuth(810.0f) == 3 && clockFromAzimuth(-450.0f) == 9);
  CHECK(clockFromAzimuth(-0.0001f) == 12 && clockFromAzimuth(359.999f) == 12);
  CHECK(clockFromAzimuth(std::numeric_limits<float>::quiet_NaN()) == 0);
  CHECK(clockFromAzimuth(std::numeric_limits<float>::infinity()) == 0);
  CHECK(clockFromAzimuth(-std::numeric_limits<float>::infinity()) == 0);
  for (int h = 1; h <= 12; ++h) {
    for (int k = -3; k <= 3; ++k) {
      const float c = float(h * 30 + k * 360);
      CHECK(clockFromAzimuth(c) == h);
      CHECK(clockFromAzimuth(c + 14.0f) == h && clockFromAzimuth(c - 14.0f) == h);
    }
  }
  for (int d = -1080; d <= 1080; ++d) {
    const uint8_t h = clockFromAzimuth(float(d));
    CHECK(h >= 1 && h <= 12);
    // Sector [h*30 - 15, h*30 + 15): the angle to the hour's centre is within -15..+15.
    int off = ((d - (h % 12) * 30) % 360 + 540) % 360 - 180;
    CHECK(off >= -15 && off < 15);
  }
}

static void testDirectionCode() {
  const Preset presets[] = {{"standard", ClockTiming::standard(), 4000},
                            {"senior", ClockTiming::senior(), 5000},
                            {"child", ClockTiming::child(), 4000},
                            {"fast", ClockTiming::fast(), 3500}};
  CHECK(encodeDirection(0).count == 0 && encodeDirection(13).count == 0 && encodeDirection(255).count == 0);
  CHECK(decodeDirection(ClockPattern{}) == 0);
  std::printf("Yon kodu (uzun = 5, kisa = 1; once isaret . - - .):\n");
  for (const Preset& pr : presets) {
    const ClockTiming t = pr.t;
    uint32_t longest = 0;
    uint16_t nearestTacton = 0xFFFF;
    TactonId nearestId = TactonId::None;
    for (uint8_t h = 1; h <= 12; ++h) {
      const ClockPattern p = encodeDirection(h, t);
      CHECK(p.count >= kDirectionMarkSteps + 1 && p.count <= ClockPattern::kMaxSteps);
      CHECK(p.steps[p.count - 1].gapMs == 0);
      CHECK(decodeDirection(p, t) == h);   // round trip
      CHECK(!isClockTime(p, t));           // never a time
      // The hour group is the haptic clock's own hour group, step for step.
      const ClockPattern clk = encodeTime(h, 0, t);
      CHECK(p.hourTaps == clk.hourTaps && p.count == kDirectionMarkSteps + clk.hourTaps);
      for (uint8_t i = 0; i < clk.hourTaps; ++i) {
        const TactonStep& a = p.steps[kDirectionMarkSteps + i];
        const TactonStep& b = clk.steps[i];
        CHECK(a.onMs == b.onMs && a.gapMs == b.gapMs && a.intensityPermille == b.intensityPermille);
      }
      const uint32_t d = durationMs(p);
      CHECK(d <= pr.maxMs);
      if (d > longest) longest = d;
      // The whole code is a tacton-distinct pattern too.
      const per::Signature whole = signatureOfSteps(p.steps, p.count);
      for (uint8_t i = uint8_t(per::kFirstTacton); i <= uint8_t(per::kLastTacton); ++i) {
        const uint16_t dist = per::distanceX100(whole, per::signatureOf(patternFor(TactonId(i))));
        CHECK(dist >= per::kCoreMarginX100);
      }
      if (&pr == &presets[0]) {
        std::printf("  saat %2u: ", unsigned(h));
        for (uint8_t i = 0; i < p.count; ++i) {
          std::printf("%s%s", p.steps[i].onMs > (t.longMs + t.shortMs) / 2 ? "-" : ".", i == 3 ? " | " : " ");
        }
        std::printf("%*s%u ms\n", int(2 * (ClockPattern::kMaxSteps - p.count)), "", unsigned(d));
      }
    }
    // The marker alone: >= 1.5 robust cues from every tacton.
    const ClockPattern any = encodeDirection(1, t);
    TactonStep mark[kDirectionMarkSteps];
    for (uint8_t i = 0; i < kDirectionMarkSteps; ++i) mark[i] = any.steps[i];
    mark[kDirectionMarkSteps - 1].gapMs = 0;
    const per::Signature ms = signatureOfSteps(mark, kDirectionMarkSteps);
    CHECK(ms.count == 4 && ms.cls[0] == per::PulseClass::Short && ms.cls[1] == per::PulseClass::Long &&
          ms.cls[2] == per::PulseClass::Long && ms.cls[3] == per::PulseClass::Short);
    for (uint8_t i = uint8_t(per::kFirstTacton); i <= uint8_t(per::kLastTacton); ++i) {
      const uint16_t dist = per::distanceX100(ms, per::signatureOf(patternFor(TactonId(i))));
      CHECK(dist >= per::kCoreMarginX100);
      if (dist < nearestTacton) {
        nearestTacton = dist;
        nearestId = TactonId(i);
      }
    }
    std::printf("  %-8s en uzun %u ms (sinir %u); isaretin en yakin tactonu id %u, mesafe %u\n", pr.name,
                unsigned(longest), unsigned(pr.maxMs), unsigned(nearestId), unsigned(nearestTacton));

    // Every time of the day is a clock time and never a direction; no time has "short, then long"
    // inside a group (the wearer's rule that tells the marker apart at its second pulse).
    for (int hh = 0; hh < 24; ++hh) {
      for (int mm = 0; mm < 60; ++mm) {
        const ClockPattern tp = encodeTime(uint8_t(hh), uint8_t(mm), t);
        CHECK(isClockTime(tp, t));
        CHECK(decodeDirection(tp, t) == 0);
        const TapGroups g = readGroups(tp, t);
        for (uint8_t gi = 0; gi < g.n; ++gi) {
          for (uint8_t k = 1; k < g.len[gi]; ++k) {
            const uint8_t s = g.start[gi];
            CHECK(!(!g.isLong[s + k - 1] && g.isLong[s + k]));
          }
        }
      }
    }
  }
  // Why the marker has 4 pulses: no 1-3 pulse rhythm that breaks the clock grammar (a short before a
  // long, or three longs; a valid hour group such as ". . ." would read as a number) reaches 1.5 robust
  // cues from every tacton (short 70 / long 420 ms, fast 90 or slow 300 ms gaps, three levels).
  {
    uint16_t bestShort = 0;
    for (uint8_t n = 1; n <= 3; ++n) {
      for (uint8_t bits = 0; bits < (1u << n); ++bits) {
        bool shortBeforeLong = false, seenShort = false;
        uint8_t longs = 0;
        for (uint8_t i = 0; i < n; ++i) {
          const bool isLong = (bits >> i) & 1u;
          longs = uint8_t(longs + isLong);
          if (isLong && seenShort) shortBeforeLong = true;
          if (!isLong) seenShort = true;
        }
        if (!shortBeforeLong && longs <= 2) continue;  // a valid hour group: a number, not a marker
        for (uint16_t gap : {uint16_t(90), uint16_t(300)}) {
          for (uint16_t lvl : {uint16_t(450), uint16_t(700), uint16_t(1000)}) {
            TactonStep s[3];
            for (uint8_t i = 0; i < n; ++i) s[i] = {uint16_t((bits >> i) & 1u ? 420 : 70), gap, lvl};
            s[n - 1].gapMs = 0;
            const per::Signature c = signatureOfSteps(s, n);
            uint16_t nearest = 0xFFFF;
            for (uint8_t i = uint8_t(per::kFirstTacton); i <= uint8_t(per::kLastTacton); ++i) {
              const uint16_t d = per::distanceX100(c, per::signatureOf(patternFor(TactonId(i))));
              if (d < nearest) nearest = d;
            }
            if (nearest > bestShort) bestShort = nearest;
          }
        }
      }
    }
    CHECK(bestShort < per::kCoreMarginX100);
    std::printf("  1-3 vuruslu en iyi isaret adayi: mesafe %u (gereken %u)\n", unsigned(bestShort),
                unsigned(per::kCoreMarginX100));
  }
  // HapticClock's own decoder is lenient: it would read direction 3 as "12:15". That is why the
  // strict grammar check (isClockTime) exists and why the marker breaks the grammar on purpose.
  {
    const ClockReading r = decodeTime(encodeDirection(3));
    CHECK(r.hour12 == 12 && r.minute == 15);
    CHECK(!isClockTime(encodeDirection(3)));
  }
  // A pattern that is neither: rejected by both.
  {
    ClockPattern odd{};
    odd.steps[odd.count++] = {420, 200, 700};
    odd.steps[odd.count++] = {420, 200, 700};
    odd.steps[odd.count++] = {420, 0, 700};  // three longs: 15 hours
    CHECK(!isClockTime(odd) && decodeDirection(odd) == 0);
  }
  // Played on the step player like the clock: one pulse per step, motor off at the end.
  {
    struct Out final : TactonOutput {
      std::vector<uint16_t> w;
      bool setDrive(uint16_t p) override {
        w.push_back(p);
        return true;
      }
    } out;
    StepSequencePlayer player(out);
    const ClockPattern p = encodeDirection(9);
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
  testEffects();
  testFallback();
  testRegisters();
  testAzimuth();
  testDirectionCode();
  if (g_failures) {
    std::printf("%d hata / %d kontrol\n", g_failures, g_checks);
    return EXIT_FAILURE;
  }
  std::printf("taptic_direction_test: OK (%d kontrol)\n", g_checks);
  return EXIT_SUCCESS;
}
