// ObstacleRanger.h time-to-contact urgency and gait-swing handling: urgency follows the closing
// speed (the urgent distance grows with speed, the hard floor covers slow approaches), a stopped
// wearer gets proximity cues instead of urgent ones, implausible speeds and a beam whose mean
// direction drifts give no line, a gait swing does not mute cues, only stable-beam samples feed
// the fit, and a close return seen while the tilt estimate may lag is not taken for an obstacle.
#include "../../firmware/sensors/ObstacleRanger.h"
#include <cassert>
#include <cmath>
#include <cstdio>
using namespace rehber::sensors;
static unsigned checks = 0, cases = 0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);assert(v);}}while(0)

namespace {
constexpr double kPi = 3.14159265358979323846;

struct Result {
  unsigned urgentEvents = 0, urgentPulses = 0, pulses = 0, enterUrgent = 0, leaveUrgent = 0, swingSuppressed = 0;
  uint16_t lastPulsePermille = 0;
  float firstUrgentMm = -1;     // true distance at the first urgent event
  bool firstByTtc = false;
  int16_t closingAtFirst = 0;
  uint16_t ttcAtFirst = 0xFFFF;
  ObstacleCue last{};
};

// Control tick every 10 ms, ToF sample every 50 ms (20 Hz). distMm(t) is the true distance,
// pose(t) the IMU input; noise is a fixed +-noiseMm pattern.
template <class Dist, class Pose>
Result run(ObstacleRanger& r, uint32_t t0, uint32_t durMs, Dist distMm, Pose pose, int noiseMm = 0) {
  Result out;
  ObstacleZone prev = ObstacleZone::Unknown;
  unsigned k = 0;
  for (uint32_t e = 0; e <= durMs; e += 10) {
    const uint32_t t = t0 + e;
    const float d = distMm(e);
    TofSample s{};
    const bool fresh = e % 50 == 0;
    if (fresh) {
      const int n = noiseMm == 0 ? 0 : (int((k * 7u) % 5u) - 2) * noiseMm / 2;   // -n..+n
      ++k;
      const float v = d + float(n);
      s = v > 4000.0f ? TofSample{0, 2} : TofSample{uint16_t(v < 1.0f ? 1.0f : v), 0};
    }
    const ObstacleCue c = r.update(t, pose(e), fresh ? &s : nullptr);
    if (c.urgentEvent) {
      if (!out.urgentEvents) {
        out.firstUrgentMm = d;
        out.firstByTtc = c.urgentByTtc;
        out.closingAtFirst = c.closingMmPerS;
        out.ttcAtFirst = c.ttcMs;
      }
      ++out.urgentEvents;
    }
    out.pulses += c.pulse;
    if (c.pulse) out.lastPulsePermille = c.intensityPermille;
    out.urgentPulses += c.pulse && c.zone == ObstacleZone::Urgent;
    out.enterUrgent += c.zone == ObstacleZone::Urgent && prev != ObstacleZone::Urgent;
    out.leaveUrgent += prev == ObstacleZone::Urgent && c.zone != ObstacleZone::Urgent;
    out.swingSuppressed += c.suppressed == ObstacleSuppress::Swinging;
    prev = c.zone;
    out.last = c;
  }
  return out;
}

ImuPose steady(float pitch = 5.0f, bool walking = true) { return ImuPose{pitch, 10.0f, walking}; }
}  // namespace

int main() {
  // ---- urgency follows the time to contact: farther when faster; the hard floor for slow ----
  {++cases;
   const ObstacleConfig c = ObstacleConfig::standard();
   float at[3] = {};
   const float speeds[3] = {800, 1200, 1600};
   for (int i = 0; i < 3; ++i) {
     ObstacleRanger r;
     const float v = speeds[i];
     const Result x = run(r, 1000, uint32_t(3700.0f / v * 1000.0f), [v](uint32_t e) { return 4000.0f - v * e / 1000.0f; },
                          [](uint32_t) { return steady(); });
     CHECK(x.urgentEvents == 1 && x.firstByTtc);
     // within 0.15 s of the 1.5 s horizon (fit latency, 20 Hz sampling)
     CHECK(x.firstUrgentMm >= v * 1.35f && x.firstUrgentMm <= v * 1.6f);
     CHECK(std::abs(x.closingAtFirst - int(v)) <= int(0.1f * v));
     CHECK(x.ttcAtFirst <= c.ttcHorizonMs && x.ttcAtFirst >= c.ttcHorizonMs - 150);
     at[i] = x.firstUrgentMm;
   }
   CHECK(at[0] < at[1] && at[1] < at[2]);   // a distance edge would give the same distance
   // 0.4 m/s: 1.5 s is only 0.6 m away, so the 0.8 m hard floor fires first
   ObstacleRanger r;
   const Result slow = run(r, 1000, 8000, [](uint32_t e) { return 3500.0f - 0.4f * e; }, [](uint32_t) { return steady(); });
   CHECK(slow.urgentEvents == 1 && !slow.firstByTtc && slow.firstUrgentMm <= c.urgentMm && slow.firstUrgentMm >= c.urgentMm - 100);}

  // ---- profiles: same speed, different horizons ----
  {++cases;
   float at[3] = {};
   const ObstacleConfig cfgs[3] = {ObstacleConfig::expert(), ObstacleConfig::standard(), ObstacleConfig::senior()};
   for (int i = 0; i < 3; ++i) {
     ObstacleRanger r(cfgs[i]);
     const Result x = run(r, 1000, 3000, [](uint32_t e) { return 4000.0f - 1.0f * e; }, [](uint32_t) { return steady(); });
     CHECK(x.urgentEvents == 1 && x.firstByTtc);
     CHECK(x.firstUrgentMm >= cfgs[i].ttcHorizonMs * 0.9f && x.firstUrgentMm <= cfgs[i].ttcHorizonMs * 1.05f);   // 1.0 m/s
     at[i] = x.firstUrgentMm;
   }
   CHECK(at[0] < at[1] && at[1] < at[2]);}

  // ---- the wearer stops 0.6 m from a wall (arm still moving): proximity, not urgent spam ----
  {++cases;ObstacleRanger r;
   const ObstacleConfig c = r.config();
   auto dist = [](uint32_t e) { return e < 3000 ? 4200.0f - 1.2f * e : 600.0f; };
   const Result walkIn = run(r, 1000, 3000, dist, [](uint32_t) { return steady(); }, 20);
   CHECK(walkIn.urgentEvents == 1 && walkIn.firstByTtc);
   const Result stopped = run(r, 4010, 3000, [](uint32_t) { return 600.0f; }, [](uint32_t) { return steady(); }, 20);
   CHECK(stopped.urgentEvents == 0);
   CHECK(stopped.last.zone == ObstacleZone::Near && std::abs(stopped.last.closingMmPerS) < 150);
   const Result later = run(r, 7020, 2000, [](uint32_t) { return 600.0f; }, [](uint32_t) { return steady(); }, 20);
   CHECK(later.urgentEvents == 0 && later.urgentPulses == 0 && later.enterUrgent == 0);
   CHECK(later.pulses + 1u >= 2000u / c.nearestIntervalMs && later.lastPulsePermille == c.nearPermille);
   // the same 0.6 m with no line yet (a first glimpse) is still urgent: the hard floor
   ObstacleRanger fresh;
   const Result glimpse = run(fresh, 1000, 300, [](uint32_t) { return 600.0f; }, [](uint32_t) { return steady(); });
   CHECK(glimpse.urgentEvents == 1 && !glimpse.firstByTtc);}

  // ---- someone walking ahead at the same pace (constant 1.1 m): never urgent ----
  {++cases;ObstacleRanger r;
   const Result x = run(r, 1000, 6000, [](uint32_t) { return 1100.0f; }, [](uint32_t) { return steady(); }, 30);
   CHECK(x.urgentEvents == 0 && x.enterUrgent == 0 && x.last.zone == ObstacleZone::Near);
   // receding: never urgent either
   ObstacleRanger q;
   const Result y = run(q, 1000, 3000, [](uint32_t e) { return 1000.0f + 0.5f * e; }, [](uint32_t) { return steady(); }, 30);
   CHECK(y.urgentEvents == 0 && y.last.closingMmPerS < 0);}

  // ---- someone walks at a wearer who stands still: one urgent event, one pulse ----
  {++cases;ObstacleRanger r;
   const Result x = run(r, 1000, 2600, [](uint32_t e) { return 4000.0f - 1.4f * e; }, [](uint32_t) { return steady(5, false); });
   CHECK(x.urgentEvents == 1 && x.firstByTtc && x.pulses == 1);}

  // ---- noisy approach: urgency entered once, never left (hysteresis) ----
  {++cases;ObstacleRanger r;
   const Result x = run(r, 1000, 3600, [](uint32_t e) { return 3900.0f - 1.0f * e; }, [](uint32_t) { return steady(); }, 40);
   CHECK(x.urgentEvents == 1 && x.enterUrgent == 1 && x.leaveUrgent == 0);}

  // ---- range falling at 5 m/s (no walker closes that fast): no line, only the hard floor ----
  {++cases;ObstacleRanger r;
   bool anyClosing = false;
   unsigned urgentByTtc = 0;
   for (uint32_t e = 0; e <= 700; e += 10) {
     TofSample s{uint16_t(3800.0f - 5.0f * float(e)), 0};
     const ObstacleCue c = r.update(1000 + e, steady(), e % 50 == 0 ? &s : nullptr);
     anyClosing = anyClosing || c.closingMmPerS != 0;
     urgentByTtc += c.urgentByTtc;
   }
   CHECK(!anyClosing && urgentByTtc == 0 && r.zone() == ObstacleZone::Urgent);}

  // ---- gait swing (up to 230 deg/s, below fastDps) does not mute: urgent by time to contact ----
  {++cases;ObstacleRanger r;
   auto swing = [](uint32_t e) {
     const double w = 2 * kPi * 0.9 * e / 1000.0;
     return ImuPose{float(5.0 + 8.0 * std::sin(w - 1.0)), float(30.0 + 200.0 * std::fabs(std::cos(w))), true};
   };
   const Result x = run(r, 1000, 3200, [](uint32_t e) { return 4200.0f - 1.2f * e; }, swing, 30);
   CHECK(x.swingSuppressed == 0);
   CHECK(x.urgentEvents == 1 && x.firstByTtc && x.firstUrgentMm >= 1200 * 1.2f && x.firstUrgentMm <= 1200 * 1.6f);
   CHECK(x.pulses >= 10);
   // the same approach through the same swing with a ranger that only keeps stable samples finds
   // the same speed: the fit uses the turning points
   CHECK(std::abs(x.closingAtFirst - 1200) <= 150);}

  // ---- no stable sample (beam always turning faster than stableDps): no closing speed ----
  {++cases;ObstacleRanger r;
   const ObstacleConfig c = r.config();
   bool anyClosing = false;
   unsigned byTtc = 0;
   for (uint32_t e = 0; e <= 3000; e += 10) {
     TofSample s{uint16_t(4200.0f - 1.2f * float(e)), 0};
     const ObstacleCue cue = r.update(1000 + e, ImuPose{5, float(c.stableDps + 20), true}, e % 50 == 0 ? &s : nullptr);
     anyClosing = anyClosing || cue.closingMmPerS != 0;
     byTtc += cue.urgentByTtc;
   }
   CHECK(!anyClosing && byTtc == 0);}

  // ---- arm slowly lowered (stable beam, 20 deg/s for 2 s) while the range shrinks: the mean beam
  //      direction moved, so the shrinking range is rotation, not an approach. (A rotation shorter
  //      than ~1 s is not caught by this rule: the 1 s mean lags it. Those are faster than
  //      stableDps or end below floorPitchDeg.)
  {++cases;
   auto dist = [](uint32_t e) { return 3000.0f - 1.0f * float(e); };   // 3.0 -> 1.0 m in 2 s
   ObstacleRanger lowered;
   const Result x = run(lowered, 1000, 2000, dist, [](uint32_t e) { return ImuPose{20.0f - 0.02f * float(e), 20.0f, true}; });
   CHECK(x.urgentEvents == 0 && x.last.closingMmPerS == 0);
   // control: the same ranges with the arm held still are an approach
   ObstacleRanger held;
   const Result y = run(held, 1000, 2000, dist, [](uint32_t) { return ImuPose{0.0f, 20.0f, true}; });
   CHECK(y.urgentEvents == 1 && y.firstByTtc);}

  // ---- tilt lag: a close return right after a quick downward wrist move may be the floor ----
  {++cases;
   // 250 deg/s for 150 ms (below fastDps), the 250 ms tilt estimate still says -10 deg; three
   // returns at 0.75 m. With the beam as low as the lag allows, that is the floor -> not urgent.
   ObstacleRanger quick;
   ObstacleCue c{};
   unsigned urgent = 0;
   for (uint32_t e = 0; e < 1000; e += 10) {   // walking, arm forward, nothing in range
     TofSample s{0, 2};
     c = quick.update(1000 + e, steady(0), e % 50 == 0 ? &s : nullptr);
   }
   for (uint32_t e = 0; e <= 300; e += 10) {
     TofSample s{750, 0};
     c = quick.update(2000 + e, ImuPose{-10.0f, e < 150 ? 250.0f : 200.0f, true}, (e >= 150 && e % 50 == 0) ? &s : nullptr);
     urgent += c.urgentEvent;
   }
   CHECK(urgent == 0 && c.zone != ObstacleZone::Urgent && c.zone != ObstacleZone::Unknown);
   // control: the same returns with a still beam are an obstacle inside the hard floor
   ObstacleRanger still;
   for (uint32_t e = 0; e < 1000; e += 10) {
     TofSample s{0, 2};
     c = still.update(1000 + e, steady(0), e % 50 == 0 ? &s : nullptr);
   }
   urgent = 0;
   for (uint32_t e = 0; e <= 300; e += 10) {
     TofSample s{750, 0};
     c = still.update(2000 + e, ImuPose{-10.0f, 5.0f, true}, (e >= 150 && e % 50 == 0) ? &s : nullptr);
     urgent += c.urgentEvent;
   }
   CHECK(urgent == 1 && c.zone == ObstacleZone::Urgent);}

  // ---- millisecond clock wrap in the middle of the fit ----
  {++cases;ObstacleRanger r;
   const Result x = run(r, 0xFFFFF800u, 3000, [](uint32_t e) { return 4000.0f - 1.2f * e; }, [](uint32_t) { return steady(); });
   CHECK(x.urgentEvents == 1 && x.firstByTtc && x.firstUrgentMm >= 1200 * 1.35f && x.firstUrgentMm <= 1200 * 1.6f);}

  // ---- distance-only mode (ttcHorizonMs 0) keeps the old urgent edge ----
  {++cases;ObstacleConfig c = ObstacleConfig::standard(); c.ttcHorizonMs = 0;
   ObstacleRanger r(c);
   const Result x = run(r, 1000, 3200, [](uint32_t e) { return 4000.0f - 1.2f * e; }, [](uint32_t) { return steady(); });
   CHECK(x.urgentEvents == 1 && !x.firstByTtc && x.firstUrgentMm <= c.urgentMm && x.firstUrgentMm >= c.urgentMm - 150);
   ObstacleConfig bad = ObstacleConfig::standard(); bad.stableDps = bad.fastDps;
   CHECK(!bad.valid());}

  std::printf("obstacle_ranger_ttc_test: %u scenarios, %u checks passed\n", cases, checks);
}
