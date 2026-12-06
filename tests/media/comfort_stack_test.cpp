// Host ASan/UBSan test for the v84 "not felt" comfort stack:
// skin-temperature governor, per-user adaptive haptics and wear/fit monitor.
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>
#include "../../firmware/haptics/AdaptiveHaptics.h"
#include "../../firmware/health/WearFitMonitor.h"
#include "../../firmware/system/ComfortGuard.h"

namespace {
struct RawOut final : rehber::haptics::TactonOutput {
  std::vector<uint16_t> writes;
  uint16_t current = 0;
  bool setDrive(uint16_t permille) override {
    current = permille;
    writes.push_back(permille);
    return true;
  }
};

void testComfortGuard() {
  using namespace rehber::system;
  ComfortGuard g;
  uint32_t t = 0;
  ThermalBudget b = g.update(t, 33.0f, true, false);
  assert(g.level() == ThermalLevel::Normal && b.cameraAllowed && b.lightMaxPermille == 1000);
  assert(g.takeNotice() == ComfortNotice::None);

  // Slow warming (0.02 degC/s) through the levels.
  float c = 33.0f;
  while (c < 40.05f) { t += 1000; c += 0.02f; b = g.update(t, c, true, false); }
  assert(g.level() == ThermalLevel::Warm && b.lightMaxPermille == 500 && b.lteDutyMaxPermille == 500);
  assert(b.cameraAllowed && g.takeNotice() == ComfortNotice::None);
  while (c < 41.05f) { t += 1000; c += 0.02f; b = g.update(t, c, true, false); }
  assert(g.level() == ThermalLevel::Hot && !b.cameraAllowed && b.lteSosOnly && !b.chargeAllowed);
  assert(g.takeNotice() == ComfortNotice::Cooling);
  assert(g.takeNotice() == ComfortNotice::None);  // one notice per change
  while (c < 42.05f) { t += 1000; c += 0.02f; b = g.update(t, c, true, false); }
  assert(g.level() == ThermalLevel::Critical && b.lteDutyMaxPermille == 50 && b.hapticsAllowed);
  assert(g.takeNotice() == ComfortNotice::None);  // still "cooling", not re-announced

  // Hysteresis: 41.6 is below 42.0 but above 42.0-0.6 -> stays Critical.
  t += 1000; b = g.update(t, 41.9f, true, false);
  t += 1000; b = g.update(t, 41.6f, true, false);
  assert(g.level() == ThermalLevel::Critical);
  t += 1000; b = g.update(t, 41.3f, true, false);
  assert(g.level() == ThermalLevel::Hot);
  // Cool down in steps; Recovered only once Normal is reached.
  for (float x = 41.3f; x > 39.0f; x -= 0.2f) { t += 1000; b = g.update(t, x, true, false); }
  assert(g.level() == ThermalLevel::Normal && b.cameraAllowed);
  assert(g.takeNotice() == ComfortNotice::Recovered);
  assert(g.warmMs() > 0);

  // A 10 degC jump in one second is a glitch, not skin: ignored.
  t += 1000; b = g.update(t, 49.0f, true, false);
  assert(g.level() == ThermalLevel::Normal && std::fabs(g.lastSkinC() - 39.1f) < 0.3f);

  // Stale sensor -> fail safe Hot budget with a SensorFault notice; fresh data recovers.
  t += 6000; b = g.update(t, NAN, true, false);
  assert(g.sensorFault() && g.level() == ThermalLevel::Hot && !b.cameraAllowed);
  assert(g.takeNotice() == ComfortNotice::SensorFault);
  t += 1000; b = g.update(t, 34.0f, true, false);
  assert(!g.sensorFault() && g.level() == ThermalLevel::Normal && g.takeNotice() == ComfortNotice::Recovered);

  // Charging is refused on the wrist, allowed on the dock (not worn).
  t += 1000; b = g.update(t, 34.0f, true, true);
  assert(!b.chargeAllowed && b.chargeCurrentMaxPermille == 0);
  t += 1000; b = g.update(t, 34.0f, false, true);
  assert(b.chargeAllowed && b.chargeCurrentMaxPermille == 1000);

  // No sample ever -> fault from the first call.
  ComfortGuard g2;
  b = g2.update(0, NAN, true, false);
  assert(g2.sensorFault() && !b.cameraAllowed && g2.takeNotice() == ComfortNotice::SensorFault);
  assert(comfortNoticeText(ComfortNotice::Cooling)[0] != '\0');
}

// Simulated observer: feels any drive >= trueThreshold with probability given by a logistic
// psychometric curve (deterministic pseudo-random sequence).
struct Observer {
  uint16_t trueThreshold;
  uint32_t seed = 12345;
  bool feels(uint16_t level) {
    seed = seed * 1103515245u + 12345u;
    const double u = double((seed >> 8) & 0xFFFF) / 65536.0;
    const double p = 1.0 / (1.0 + std::exp(-(double(level) - double(trueThreshold)) / 25.0));
    return u < p;
  }
};

void testStaircase() {
  using namespace rehber::haptics;
  for (uint16_t truth : {120, 300, 520}) {
    PerceptionStaircase s;
    Observer o{truth};
    int guard = 0;
    while (!s.done() && guard++ < 100) s.answer(o.feels(s.level()));
    assert(s.done() && !s.ceilingHit());
    const int th = s.threshold();
    // 1-up/2-down converges near the 70.7 % point (~truth + 22 for this observer slope).
    assert(th > int(truth) - 90 && th < int(truth) + 140);
  }
  // A user who feels nothing even at full drive -> ceiling flag, threshold = max.
  PerceptionStaircase numb;
  int guard = 0;
  while (!numb.done() && guard++ < 100) numb.answer(false);
  assert(numb.done() && numb.ceilingHit() && numb.threshold() == 1000);
  // Bounds are respected.
  PerceptionStaircase low;
  for (int i = 0; i < 40 && !low.done(); ++i) low.answer(true);
  assert(low.level() >= 40);
}

void testAdaptiveOutput() {
  using namespace rehber::haptics;
  RawOut raw;
  AdaptiveTactonOutput out(raw);
  out.setThreshold(200);                       // floor = 300
  assert(out.floorPermille() == 300);
  assert(out.map(1000, CueClass::Normal) == 1000);
  assert(out.map(500, CueClass::Normal) == 650);
  assert(out.map(0, CueClass::Normal) == 0);
  // Authored ordering is preserved (soft pre-turn < firm turn).
  assert(out.map(480, CueClass::Normal) < out.map(900, CueClass::Normal));

  // Walking boost raises normal cues, capped at the ceiling.
  HapticContext walk; walk.motionRmsG = 0.35f;
  out.setContext(walk);
  assert(out.map(500, CueClass::Normal) == 1000);   // 650 * 1.6 -> capped
  walk.motionRmsG = 0.225f; out.setContext(walk);   // half way -> 1.3 x
  assert(out.map(500, CueClass::Normal) == 845);

  // Quiet hours: ambient muted, normal at the floor, urgent untouched and firm.
  HapticContext quiet; quiet.quiet = true; out.setContext(quiet);
  assert(out.suppressed(CueClass::Ambient) && out.map(350, CueClass::Ambient) == 0);
  assert(out.map(900, CueClass::Normal) == 300);
  assert(out.map(1000, CueClass::Urgent) == 1000);

  // Low-threshold user: urgent cues never drop below the 900 floor.
  out.setContext(HapticContext{});
  out.setThreshold(60);
  assert(out.map(1000, CueClass::Urgent) >= 900 && out.map(500, CueClass::Urgent) >= 900);

  // Off the wrist: only urgent cues play.
  HapticContext off; off.worn = false; out.setContext(off);
  assert(out.suppressed(CueClass::Normal) && out.suppressed(CueClass::Ambient) && !out.suppressed(CueClass::Urgent));

  // Through the player: a suppressed cue does not occupy it; preemption keeps the class.
  RawOut raw2;
  AdaptiveTactonOutput ad(raw2);
  ad.setThreshold(200);
  TactonPlayer p(ad);
  p.begin(0);
  HapticContext offw; offw.worn = false; ad.setContext(offw);
  assert(!playAdaptive(p, ad, TactonId::Left, 10) && !p.busy());
  ad.setContext(HapticContext{});
  assert(playAdaptive(p, ad, TactonId::OffRoute, 20) && ad.cueClass() == CueClass::Urgent);
  assert(raw2.current == 1000);
  assert(!playAdaptive(p, ad, TactonId::Straight, 30));      // OffRoute is not interruptible
  assert(ad.cueClass() == CueClass::Urgent);                  // class of the playing cue kept
  // OffRoute "- . ." lasts 260+90+70+90+70 = 580 ms (TactonHaptic.h, 5 Aralık 2026 sözlüğü).
  for (uint32_t t = 40; t <= 700; t += 10) p.poll(t);
  assert(!p.busy() && raw2.current == 0);
  assert(playAdaptive(p, ad, TactonId::PreTurnLeft, 800));
  assert(raw2.current == ad.map(patternFor(TactonId::PreTurnLeft).steps[0].intensityPermille, CueClass::Normal) &&
         raw2.current >= 300);
  assert(classOf(TactonId::WorkingTick) == CueClass::Ambient && classOf(TactonId::SosSent) == CueClass::Urgent);
}

void feed(rehber::health::WearFitMonitor& m, uint32_t& t, uint32_t ms, float dc, float amb, float pi, float rms) {
  for (uint32_t e = 0; e < ms; e += 1000) {
    t += 1000;
    rehber::health::WearSample s;
    s.nowMs = t; s.irDc = dc; s.ambient = amb; s.piPct = pi; s.motionRmsG = rms;
    m.update(s);
  }
}

void testWearFit() {
  using namespace rehber::health;
  WearFitMonitor m;
  uint32_t t = 0;
  FitAdvice a;
  feed(m, t, 3000, 0.01f, 0.30f, 0.0f, 0.0f);          // on the table
  assert(m.wear() == WearState::OffWrist && !m.worn());
  feed(m, t, 1000, 0.50f, 0.01f, 1.2f, 0.02f);          // put on: debounce 1.5 s not yet met
  assert(m.wear() == WearState::OffWrist);
  feed(m, t, 2000, 0.50f, 0.01f, 1.2f, 0.02f);
  assert(m.worn() && m.wearChanged());
  // Good fit is not announced (nothing to fix).
  feed(m, t, 30000, 0.50f, 0.01f, 1.2f, 0.02f);
  assert(m.fit() == FitAdvice::Good && !m.takeAdvice(a, t));

  // Loose: light leaks under the sensor. Judged only while still.
  feed(m, t, 60000, 0.25f, 0.12f, 0.6f, 0.30f);         // walking: no verdict
  assert(m.fit() == FitAdvice::Good);
  feed(m, t, 25000, 0.25f, 0.12f, 0.6f, 0.02f);
  assert(m.fit() == FitAdvice::Loose && m.takeAdvice(a, t) && a == FitAdvice::Loose);
  assert(fitAdviceText(a)[0] != '\0');
  // User tightens: "good" confirmation is spoken right away (not rate-limited).
  feed(m, t, 25000, 0.55f, 0.01f, 1.0f, 0.02f);
  assert(m.fit() == FitAdvice::Good && m.takeAdvice(a, t) && a == FitAdvice::Good);
  // Over-tightened: blanched skin, damped pulse -> Tight, but rate limit holds it back.
  feed(m, t, 25000, 0.92f, 0.00f, 0.08f, 0.02f);
  assert(m.fit() == FitAdvice::Tight && !m.takeAdvice(a, t));
  feed(m, t, 600000, 0.92f, 0.00f, 0.08f, 0.02f);
  assert(m.takeAdvice(a, t) && a == FitAdvice::Tight);

  // Take off: needs 4 s below the off threshold, then fit resets to Unknown.
  feed(m, t, 2000, 0.02f, 0.30f, 0.0f, 0.0f);
  assert(m.worn());
  feed(m, t, 3000, 0.02f, 0.30f, 0.0f, 0.0f);
  assert(m.wear() == WearState::OffWrist && m.fit() == FitAdvice::Unknown && !m.takeAdvice(a, t));
  assert(m.wornMs() > 700000);

  // Invalid samples are ignored.
  WearSample bad; bad.nowMs = t + 1000; bad.irDc = NAN;
  m.update(bad);
  assert(m.wear() == WearState::OffWrist);
}

// End to end: off-wrist detection mutes navigation buzz and frees the dock charger.
void testStack() {
  using namespace rehber;
  health::WearFitMonitor wear;
  system::ComfortGuard guard;
  RawOut raw;
  haptics::AdaptiveTactonOutput out(raw);
  haptics::TactonPlayer player(out);
  player.begin(0);
  uint32_t t = 0;
  feed(wear, t, 3000, 0.01f, 0.3f, 0.0f, 0.0f);
  haptics::HapticContext ctx; ctx.worn = wear.worn(); out.setContext(ctx);
  assert(!haptics::playAdaptive(player, out, haptics::TactonId::Left, t));
  assert(guard.update(t, 30.0f, wear.worn(), true).chargeAllowed);
  feed(wear, t, 3000, 0.5f, 0.0f, 1.0f, 0.0f);
  ctx.worn = wear.worn(); out.setContext(ctx);
  assert(haptics::playAdaptive(player, out, haptics::TactonId::Left, t));
  assert(!guard.update(t, 33.0f, wear.worn(), true).chargeAllowed);
}
}  // namespace

int main() {
  testComfortGuard();
  testStaircase();
  testAdaptiveOutput();
  testWearFit();
  testStack();
  std::puts("comfort_stack_test: OK");
  return 0;
}
