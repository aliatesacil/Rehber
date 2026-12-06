// ObstacleRanger.h floor geometry with the 27 deg cone and the wrist turning about the elbow.
// The cases are false alarms found by tests/media/obstacle_sim_benchmark.cpp (dev seed): the
// forearm points down slower than the swing gate, the tilt estimate still lags above the -50 deg
// gate, the cone's lowest ray already sees the floor 0.5..1.0 m away and the wrist has dropped.
// Before the fix the axis-only test called that floor an urgent obstacle.
#include "../../firmware/sensors/ObstacleRanger.h"
#include <cassert>
#include <cmath>
#include <cstdio>
using namespace rehber::sensors;
static unsigned checks = 0, cases = 0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);assert(v);}}while(0)

struct Run {
  ObstacleZone zone = ObstacleZone::Unknown;
  unsigned urgentEvents = 0, pulses = 0;
  bool head = false;
};

// 20 Hz samples at a fixed distance and estimated pitch while walking (gyro rateDps).
static Run hold(ObstacleConfig cfg, uint16_t mm, float pitchDeg, int samples = 20, float rateDps = 20.0f) {
  ObstacleRanger r(cfg);
  Run out;
  for (int i = 0; i < samples; ++i) {
    const TofSample s{mm, 0};
    const ObstacleCue c = r.update(uint32_t(1000 + 50 * i), ImuPose{pitchDeg, rateDps, true}, &s);
    out.urgentEvents += c.urgentEvent;
    out.pulses += c.pulse;
    out.zone = c.zone;
    out.head = c.headHeight;
  }
  return out;
}

int main() {
  // ---- sensor height follows the forearm about the elbow ----
  {++cases;const ObstacleConfig c = ObstacleConfig::standard();
   CHECK(std::fabs(ObstacleRanger::sensorHeightAt(c, 0) - 1000.0f) < 0.01f);
   CHECK(ObstacleRanger::sensorHeightAt(c, -40) < 850.0f && ObstacleRanger::sensorHeightAt(c, -40) > 830.0f);
   CHECK(ObstacleRanger::sensorHeightAt(c, 10) > 1040.0f);
   CHECK(std::fabs(ObstacleRanger::sensorHeightAt(ObstacleConfig::child(), 0) - 750.0f) < 0.01f);}

  // ---- floor through the cone's lower edge is not an obstacle ----
  {++cases;
   // standard: estimate -44 deg (true beam ~-58 deg, wrist at ~0.64 m), floor return at 0.75 m
   Run a = hold(ObstacleConfig::standard(), 747, -44.0f);
   CHECK(a.urgentEvents == 0 && a.pulses == 0 && a.zone == ObstacleZone::Clear);
   // child: estimate -26 deg (true beam ~-40 deg), floor return at 0.88 m (inside the 1.0 m urgent zone)
   Run b = hold(ObstacleConfig::child(), 884, -26.0f);
   CHECK(b.urgentEvents == 0 && b.pulses == 0 && b.zone == ObstacleZone::Clear);
   // senior: estimate -40 deg, floor return at 0.80 m
   Run d = hold(ObstacleConfig::senior(), 800, -40.0f);
   CHECK(d.urgentEvents == 0 && d.zone == ObstacleZone::Clear);}

  // ---- real obstacles close by are still found ----
  {++cases;
   Run a = hold(ObstacleConfig::standard(), 700, 0.0f);             // wall ahead, forearm level
   CHECK(a.urgentEvents == 1 && a.zone == ObstacleZone::Urgent);
   Run b = hold(ObstacleConfig::standard(), 700, -20.0f);           // forearm 20 deg down
   CHECK(b.urgentEvents == 1 && b.zone == ObstacleZone::Urgent);
   // 30 deg down: lowest ray hits 0.31 m up -> Near with a still beam. With 20 deg/s on the gyro
   // the tilt estimate may lag by 5 deg; 5 deg lower the hit is 0.24 m up (maybe floor) -> Far
   // (changed with the tilt-lag bound, intended).
   CHECK(hold(ObstacleConfig::standard(), 820, -30.0f, 20, 0.0f).zone == ObstacleZone::Near);
   Run c = hold(ObstacleConfig::standard(), 820, -30.0f);
   CHECK(c.zone == ObstacleZone::Far && c.urgentEvents == 0);
   CHECK(hold(ObstacleConfig::standard(), 900, -30.0f).zone == ObstacleZone::Clear);   // 0.26 m: may be a kerb
   Run d = hold(ObstacleConfig::child(), 900, 0.0f);                // child, level forearm
   CHECK(d.urgentEvents == 1 && d.zone == ObstacleZone::Urgent);
   Run e = hold(ObstacleConfig::expert(), 500, -25.0f);
   CHECK(e.urgentEvents == 1 && e.zone == ObstacleZone::Urgent);}

  // ---- the price: a child's level forearm (0.75 m) ends far cues where the floor could be ----
  {++cases;
   CHECK(hold(ObstacleConfig::child(), 2000, 0.0f).zone == ObstacleZone::Far);    // lowest ray 0.28 m up
   CHECK(hold(ObstacleConfig::child(), 2400, 0.0f).zone == ObstacleZone::Clear);  // lowest ray 0.19 m up
   CHECK(hold(ObstacleConfig::child(), 2400, 10.0f).zone == ObstacleZone::Far);   // tilted up: fine
   CHECK(hold(ObstacleConfig::standard(), 2400, 0.0f).zone == ObstacleZone::Far);}

  // ---- head height and ceiling still use the beam axis (and the raised wrist) ----
  {++cases;
   Run a = hold(ObstacleConfig::standard(), 1000, 10.0f);           // axis hit ~1.22 m
   CHECK(a.zone == ObstacleZone::Near && a.head);
   Run b = hold(ObstacleConfig::standard(), 1000, 0.0f);
   CHECK(b.zone == ObstacleZone::Near && !b.head);
   CHECK(hold(ObstacleConfig::standard(), 2000, 45.0f).zone == ObstacleZone::Clear);   // ceiling
  }

  std::printf("obstacle_ranger_floor_cone_test: %u scenarios, %u checks passed\n", cases, checks);
}
