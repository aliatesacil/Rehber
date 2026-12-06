// Wrist ToF "haptic sonar" (ObstacleRanger.h): status handling, median + hysteresis, zones per
// profile, distance -> pulse period, floor / ceiling geometry, fast-move and pointing-down
// suppression, still-standing behaviour, urgent event rate limit, stale data and the accelerometer
// tilt helper. Time-to-contact urgency and gait-swing handling: obstacle_ranger_ttc_test.cpp.
// Changed with the time-to-contact redesign (intended): a steady approach turns urgent at
// time to contact = ttcHorizonMs (1.8 m at 1.2 m/s for the standard profile, skipping Near) instead
// of at urgentMm; the swing test uses a non-gait 350 deg/s move (260 deg/s is now a gait swing).
#include "../../firmware/sensors/ObstacleRanger.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <initializer_list>
#include <vector>
using namespace rehber::sensors;
static unsigned checks = 0, cases = 0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);assert(v);}}while(0)

static TofSample tgt(uint16_t mm) { return TofSample{mm, 0}; }
static TofSample none() { return TofSample{0, 2}; }   // signal fail: nothing in range
static ImuPose walk(float pitch = 0) { return ImuPose{pitch, 10.0f, true}; }

struct Run {
  unsigned pulses = 0, urgentEvents = 0, zoneChanges = 0;
  std::vector<uint32_t> pulseTimes;
  std::vector<ObstacleZone> zones;
};

// Walks straight at a wall from startMm to endMm at speed (mm/s), one sample every 20 ms (50 Hz).
static Run approach(ObstacleRanger& r, uint16_t startMm, uint16_t endMm, float mmPerS, uint32_t t0,
                    uint32_t* urgentAtMm = nullptr, float pitch = 0) {
  Run out;
  float d = startMm;
  for (uint32_t t = t0; d > endMm; t += 20) {
    TofSample s = tgt(uint16_t(d));
    ObstacleCue c = r.update(t, walk(pitch), &s);
    if (c.pulse) { ++out.pulses; out.pulseTimes.push_back(t); }
    if (c.urgentEvent) { ++out.urgentEvents; if (urgentAtMm) *urgentAtMm = uint32_t(d); }
    if (c.zoneChanged) { ++out.zoneChanges; out.zones.push_back(c.zone); }
    d -= mmPerS * 0.02f;
  }
  return out;
}

int main() {
  // ---- ULD status mapping (ST VL53L1X_GetRangeStatus table) and classification ----
  {++cases;
   CHECK(vl53l1xUldStatus(9) == 0 && vl53l1xUldStatus(6) == 1 && vl53l1xUldStatus(4) == 2);
   CHECK(vl53l1xUldStatus(5) == 4 && vl53l1xUldStatus(7) == 7 && vl53l1xUldStatus(19) == 6);
   CHECK(vl53l1xUldStatus(0x29) == 0);   // upper bits masked off (0x29 & 0x1F = 9)
   CHECK(vl53l1xUldStatus(0) == 255 && vl53l1xUldStatus(31) == 255);
   CHECK(classifyTof(0) == TofReading::Target);
   CHECK(classifyTof(2) == TofReading::NoTarget && classifyTof(4) == TofReading::NoTarget);
   for (uint8_t s : {1, 3, 5, 6, 7, 9, 13, 255}) CHECK(classifyTof(s) == TofReading::Invalid);}

  // ---- configs: valid, ordered by profile ----
  {++cases;
   for (auto c : {ObstacleConfig::standard(), ObstacleConfig::child(), ObstacleConfig::senior(), ObstacleConfig::expert()}) CHECK(c.valid());
   CHECK(ObstacleConfig::child().urgentMm > ObstacleConfig::standard().urgentMm);
   CHECK(ObstacleConfig::senior().urgentMm > ObstacleConfig::standard().urgentMm);
   CHECK(ObstacleConfig::expert().urgentMm < ObstacleConfig::standard().urgentMm);
   CHECK(ObstacleConfig::senior().pulseMs > ObstacleConfig::standard().pulseMs);
   ObstacleConfig bad = ObstacleConfig::standard(); bad.nearMm = bad.urgentMm;
   CHECK(!bad.valid());
   ObstacleRanger r; CHECK(!r.setConfig(bad) && r.config().nearMm == 1500);}

  // ---- distance -> pulse period: shorter when closer, Sunu-style ----
  {++cases;const ObstacleConfig c = ObstacleConfig::standard();
   CHECK(ObstacleRanger::intervalFor(c, ObstacleZone::Near, c.urgentMm) == c.nearestIntervalMs);
   CHECK(ObstacleRanger::intervalFor(c, ObstacleZone::Far, c.farMm) == c.farthestIntervalMs);
   CHECK(ObstacleRanger::intervalFor(c, ObstacleZone::Urgent, 300) == c.urgentIntervalMs);
   uint16_t prev = 0;
   for (uint16_t mm = c.urgentMm; mm <= c.farMm; mm += 10) {
     uint16_t i = ObstacleRanger::intervalFor(c, ObstacleZone::Far, mm);
     CHECK(i >= prev && i >= c.nearestIntervalMs && i <= c.farthestIntervalMs); prev = i;}
   CHECK(c.urgentIntervalMs < c.nearestIntervalMs);}

  // ---- zones with hysteresis ----
  {++cases;const ObstacleConfig c = ObstacleConfig::standard();
   CHECK(ObstacleRanger::zoneFor(c, 799, ObstacleZone::Clear) == ObstacleZone::Urgent);
   CHECK(ObstacleRanger::zoneFor(c, 900, ObstacleZone::Urgent) == ObstacleZone::Urgent);   // inside 150 mm hysteresis
   CHECK(ObstacleRanger::zoneFor(c, 950, ObstacleZone::Urgent) == ObstacleZone::Near);
   CHECK(ObstacleRanger::zoneFor(c, 1600, ObstacleZone::Near) == ObstacleZone::Near);
   CHECK(ObstacleRanger::zoneFor(c, 1600, ObstacleZone::Far) == ObstacleZone::Far);
   CHECK(ObstacleRanger::zoneFor(c, 2600, ObstacleZone::Far) == ObstacleZone::Far);
   CHECK(ObstacleRanger::zoneFor(c, 2600, ObstacleZone::Clear) == ObstacleZone::Clear);
   CHECK(ObstacleRanger::zoneFor(c, ObstacleRanger::kNoTarget, ObstacleZone::Urgent) == ObstacleZone::Clear);
   // a wall sitting right on the near edge: +-50 mm noise must not flip the rhythm
   ObstacleRanger r; uint32_t t = 0; unsigned flipsAfterNear = 0; bool sawNear = false;
   for (int i = 0; i < 300; ++i, t += 20) {
     TofSample s = tgt(uint16_t(i % 2 ? 1450 : 1550));
     ObstacleCue cue = r.update(t, walk(), &s);
     if (sawNear && cue.zoneChanged) ++flipsAfterNear;
     if (cue.zone == ObstacleZone::Near) sawNear = true;}
   CHECK(sawNear && flipsAfterNear == 0 && r.zone() == ObstacleZone::Near);}

  // ---- median: one stray near reading never starts a cue ----
  {++cases;ObstacleRanger r; uint32_t t = 0; unsigned pulses = 0, urgent = 0;
   for (int i = 0; i < 200; ++i, t += 20) {
     TofSample s = tgt(i % 25 == 7 ? 250 : 3200);
     ObstacleCue c = r.update(t, walk(), &s);
     pulses += c.pulse; urgent += c.urgentEvent;
     if (i > 2) CHECK(c.zone == ObstacleZone::Clear);}
   CHECK(pulses == 0 && urgent == 0);
   // invalid statuses (sigma fail, wrap-around) carrying a near distance are dropped
   for (int i = 0; i < 20; ++i, t += 20) {
     TofSample s{300, uint8_t(i % 2 ? 1 : 7)};
     ObstacleCue c = r.update(t, walk(), &s);
     CHECK(!c.pulse && !c.urgentEvent && c.zone != ObstacleZone::Near && c.zone != ObstacleZone::Urgent);}
   // only invalid samples: data goes stale and cues stop
   CHECK(r.update(t, walk()).suppressed == ObstacleSuppress::Stale);}

  // ---- approach a wall at 1.2 m/s: zones in order, faster pulses, one urgent event ----
  // Urgent at time to contact 1.5 s (1.8 m), still in the distance-Far band: Near is skipped.
  uint32_t urgentStd = 0, urgentChild = 0, urgentExpert = 0, urgentSenior = 0, urgentChildLevel = 0;
  double firstGap = 0, lastGap = 0;
  {++cases;ObstacleRanger r; Run run = approach(r, 3600, 300, 1200, 1000, &urgentStd);
   CHECK(run.urgentEvents == 1);
   CHECK(urgentStd >= 1200 * 1.4 && urgentStd <= 1200 * 1.6);   // within 0.1 s of the 1.5 s horizon
   std::vector<ObstacleZone> expect{ObstacleZone::Clear, ObstacleZone::Far, ObstacleZone::Urgent};
   CHECK(run.zones.size() >= 3);
   if (run.zones.size() >= 3) for (size_t i = 0; i < 3; ++i) CHECK(run.zones[run.zones.size() - 3 + i] == expect[i]);
   CHECK(run.pulseTimes.size() >= 7);
   firstGap = run.pulseTimes[1] - run.pulseTimes[0];
   lastGap = run.pulseTimes.back() - run.pulseTimes[run.pulseTimes.size() - 2];
   CHECK(firstGap >= 500 && lastGap <= 120);   // ~0.6 s in the far zone, 110 ms (one 20 ms tick late) at the end
   // pulse gaps never grow while closing in (allowing one 20 ms tick of quantisation)
   for (size_t i = 2; i < run.pulseTimes.size(); ++i)
     CHECK(run.pulseTimes[i] - run.pulseTimes[i - 1] <= run.pulseTimes[i - 1] - run.pulseTimes[i - 2] + 20);}
  {++cases;
   // forearm 10 deg up (no floor in the cone for any profile): urgent distance = speed x horizon
   uint32_t urgentStdUp = 0;
   ObstacleRanger u(ObstacleConfig::standard()); approach(u, 3600, 300, 1200, 1000, &urgentStdUp, 10);
   ObstacleRanger r(ObstacleConfig::child()); approach(r, 3600, 300, 1200, 1000, &urgentChild, 10);
   ObstacleRanger s(ObstacleConfig::senior()); approach(s, 3600, 300, 1200, 1000, &urgentSenior, 10);
   ObstacleRanger e(ObstacleConfig::expert()); approach(e, 3600, 300, 1200, 1000, &urgentExpert, 10);
   CHECK(urgentChild > urgentStdUp && urgentSenior > urgentStdUp && urgentExpert < urgentStdUp);
   CHECK(urgentChild >= 1200 * 1.9 && urgentChild <= 1200 * 2.1 && urgentExpert >= 1200 * 1.1 && urgentExpert <= 1200 * 1.3);
   // a child's level forearm (0.75 m) sees the floor through the cone beyond ~2.1 m: the wall is
   // only accepted from there, so the fit needs ~0.4 s more and urgency comes later
   ObstacleRanger cl(ObstacleConfig::child()); approach(cl, 3600, 300, 1200, 1000, &urgentChildLevel);
   CHECK(urgentChildLevel < 2140 && urgentChildLevel >= 1200 * 1.3);
   // expert: no pulses in the far zone
   ObstacleRanger e2(ObstacleConfig::expert()); uint32_t t = 0; unsigned pulses = 0;
   for (int i = 0; i < 100; ++i, t += 20) { TofSample s2 = tgt(1800); pulses += e2.update(t, walk(), &s2).pulse; }
   CHECK(pulses == 0 && e2.zone() == ObstacleZone::Far);}

  // ---- geometry: floor and ceiling are not obstacles; head height is flagged ----
  {++cases;ObstacleRanger r; uint32_t t = 0;
   // forearm 30 deg down, wrist 1.0 m up: the floor is 2.0 m away along the beam
   for (int i = 0; i < 50; ++i, t += 20) { TofSample s = tgt(2000); ObstacleCue c = r.update(t, walk(-30), &s);
     if (i > 2) CHECK(c.zone == ObstacleZone::Clear && !c.pulse); }
   // a waist-high box 1.5 m away at the same pitch: hit point 0.25 m up -> below floorClear (cane's job)
   for (int i = 0; i < 20; ++i, t += 20) { TofSample s = tgt(1500); CHECK(r.update(t, walk(-30), &s).zone != ObstacleZone::Near); }
   // a wall 1.4 m away with the forearm 10 deg down: hit point 0.76 m up -> Near
   ObstacleCue c{};
   for (int i = 0; i < 5; ++i, t += 20) { TofSample s = tgt(1400); c = r.update(t, walk(-10), &s); }
   CHECK(c.zone == ObstacleZone::Near && !c.headHeight);
   // forearm 10 deg up, 1.0 m: hit at 1.17 m -> head/chest height
   for (int i = 0; i < 5; ++i, t += 20) { TofSample s = tgt(1000); c = r.update(t, walk(10), &s); }
   CHECK(c.zone == ObstacleZone::Near && c.headHeight);
   // forearm 45 deg up: the ceiling at 2.0 m along the beam is 2.41 m high -> not an obstacle
   for (int i = 0; i < 5; ++i, t += 20) { TofSample s = tgt(2000); c = r.update(t, walk(45), &s); }
   CHECK(c.zone == ObstacleZone::Clear);
   // beyond the sensor's range: clear
   for (int i = 0; i < 5; ++i, t += 20) { TofSample s = tgt(4500); c = r.update(t, walk(), &s); }
   CHECK(c.zone == ObstacleZone::Clear);
   // no return at all (signal fail): clear, and the data stays fresh
   for (int i = 0; i < 30; ++i, t += 20) { TofSample s = none(); c = r.update(t, walk(), &s); }
   CHECK(c.zone == ObstacleZone::Clear && c.suppressed == ObstacleSuppress::None && !c.pulse);}

  // ---- arm hanging / aimed at the floor: no cues at all ----
  {++cases;ObstacleRanger r; uint32_t t = 0; unsigned pulses = 0;
   for (int i = 0; i < 100; ++i, t += 20) { TofSample s = tgt(400); ObstacleCue c = r.update(t, walk(-75), &s);
     pulses += c.pulse; CHECK(c.suppressed == ObstacleSuppress::PointingDown && c.zone == ObstacleZone::Unknown && !c.urgentEvent); }
   CHECK(pulses == 0);
   // raising the arm: needs two fresh samples before anything fires (no stale reading from the old pose)
   TofSample s = tgt(600);
   CHECK(!r.update(t += 20, walk(0), &s).pulse);
   ObstacleCue c = r.update(t += 20, walk(0), &s);
   CHECK(c.pulse && c.urgentEvent && c.zone == ObstacleZone::Urgent);}

  // ---- fast non-gait move (faster than fastDps): suppressed, settleMs of quiet, fresh samples ----
  {++cases;ObstacleRanger r; uint32_t t = 0; ObstacleCue c{};
   for (int i = 0; i < 10; ++i, t += 20) { TofSample s = tgt(1200); c = r.update(t, walk(), &s); }
   CHECK(c.zone == ObstacleZone::Near);
   for (int i = 0; i < 10; ++i, t += 20) { TofSample s = tgt(500); c = r.update(t, ImuPose{0, 350, true}, &s);
     CHECK(c.suppressed == ObstacleSuppress::Swinging && !c.pulse && !c.urgentEvent); }
   const uint32_t swingEnd = t - 20; unsigned early = 0; uint32_t firstCue = 0;
   for (int i = 0; i < 40; ++i, t += 20) { TofSample s = tgt(1200); c = r.update(t, walk(), &s);
     if (t - swingEnd < 250) early += c.pulse || c.zone != ObstacleZone::Unknown;
     if (!firstCue && c.zone != ObstacleZone::Unknown) firstCue = t; }
   CHECK(early == 0 && firstCue >= swingEnd + 250 && firstCue <= swingEnd + 250 + 60);}

  // ---- standing still: only the urgent entry, no periodic buzzing ----
  {++cases;ObstacleRanger r; uint32_t t = 0; unsigned pulses = 0, urgent = 0;
   ImuPose still{0, 5, false};
   for (int i = 0; i < 250; ++i, t += 20) { TofSample s = tgt(1200); pulses += r.update(t, still, &s).pulse; }
   CHECK(pulses == 0 && r.zone() == ObstacleZone::Near);   // a seated user facing a wall: silent
   for (int i = 0; i < 250; ++i, t += 20) { TofSample s = tgt(500); ObstacleCue c = r.update(t, still, &s); pulses += c.pulse; urgent += c.urgentEvent; }
   CHECK(urgent == 1 && pulses == 1);}                      // someone stepped close: one firm pulse

  // ---- urgent event rate limit while bouncing in and out of the zone ----
  {++cases;ObstacleRanger r; uint32_t t = 0; std::vector<uint32_t> ev;
   for (int i = 0; i < 300; ++i, t += 20) {            // 6 s: 0.5 s at 700 mm, 0.5 s at 1100 mm, repeated
     TofSample s = tgt((i / 25) % 2 ? 1100 : 700);
     if (r.update(t, walk(), &s).urgentEvent) ev.push_back(t); }
   CHECK(ev.size() >= 3 && ev.size() <= 5);
   for (size_t i = 1; i < ev.size(); ++i) CHECK(ev[i] - ev[i - 1] >= 1500);}

  // ---- urgent pulses: strongest, longest; near weaker; disabled -> nothing ----
  {++cases;ObstacleRanger r; uint32_t t = 0; ObstacleCue near{}, urg{};
   for (int i = 0; i < 60; ++i, t += 20) { TofSample s = tgt(1200); ObstacleCue c = r.update(t, walk(), &s); if (c.pulse) near = c; }
   for (int i = 0; i < 60; ++i, t += 20) { TofSample s = tgt(500); ObstacleCue c = r.update(t, walk(), &s); if (c.pulse) urg = c; }
   CHECK(near.intensityPermille == 700 && near.pulseMs == 50);
   CHECK(urg.intensityPermille == 1000 && urg.pulseMs == 70 && urg.intervalMs == 110);
   r.setEnabled(false);
   TofSample s = tgt(500);
   ObstacleCue c = r.update(t, walk(), &s);
   CHECK(c.suppressed == ObstacleSuppress::Disabled && !c.pulse && c.zone == ObstacleZone::Unknown);}

  // ---- millisecond clock wrap ----
  {++cases;ObstacleRanger r; uint32_t t = 0xFFFFFF00u; unsigned pulses = 0, urgent = 0;
   for (int i = 0; i < 100; ++i, t += 20) { TofSample s = tgt(600); ObstacleCue c = r.update(t, walk(), &s); pulses += c.pulse; urgent += c.urgentEvent; }
   CHECK(urgent == 1 && pulses >= 15 && pulses <= 20);}   // 2 s at a 110 ms period

  // ---- accelerometer tilt ----
  {++cases;
   CHECK(std::fabs(axisElevationDeg(0, 0, 1000, 2, 1) - 90) < 1e-3f);
   CHECK(std::fabs(axisElevationDeg(0, 0, 1000, 1, 1)) < 1e-3f);
   CHECK(std::fabs(axisElevationDeg(0, 500, 866, 1, 1) - 30) < 0.1f);
   CHECK(std::fabs(axisElevationDeg(0, 500, 866, 1, -1) + 30) < 0.1f);
   CHECK(axisElevationDeg(0, 0, 0, 1, 1) == 0.0f);
   TiltFilter f(250); float v = f.update(0, 20);
   for (int i = 0; i < 100; ++i) v = f.update(-40, 20);      // 2 s
   CHECK(std::fabs(v + 40) < 1.0f);
   TiltFilter g(250); g.update(0, 20); float one = g.update(-40, 20);
   CHECK(one > -5 && one < 0);}                               // one jolt barely moves it

  std::printf("obstacle_ranger_test: %u scenarios, %u checks passed (urgent at mm, 1.2 m/s: standard %u level; forearm +10 deg: child %u, senior %u, expert %u; child level %u; pulse gap %.0f -> %.0f ms)\n",
              cases, checks, urgentStd, urgentChild, urgentSenior, urgentExpert, urgentChildLevel, firstGap, lastGap);
}
