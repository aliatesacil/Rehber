// One-armed control (firmware/sensors/ArmGesture.h) on the simulated arm of arm_model.h: does the double turn of the
// wrist fire, and do walking and everyday movements leave it alone? The rates come from arm_gesture_benchmark.cpp.
#include "../../firmware/sensors/ArmGesture.h"
#include "arm_model.h"
#include <cassert>
#include <cstdio>

using rehber::sensors::ArmEvent;
using rehber::sensors::ArmGesture;
using rehber::sensors::Vec3f;

static unsigned checks = 0;
#define CHECK(v) \
  do { ++checks; if (!(v)) { std::fprintf(stderr, "arm_gesture_test line %d: %s\n", __LINE__, #v); assert(v); } } while (0)

struct Count { int twist = 0, shown = 0; };
static Count feed(const std::vector<arm::Sample>& in, ArmGesture g = ArmGesture{}, uint32_t t = 1000) {
  Count n;
  for (const arm::Sample& s : in) {
    const ArmEvent e = g.update(t, Vec3f{s.a[0], s.a[1], s.a[2]}, Vec3f{s.g[0], s.g[1], s.g[2]});
    n.twist += e == ArmEvent::DoubleTwist;
    n.shown += e == ArmEvent::Shown;
    t += 20;
  }
  return n;
}

// The model itself: at rest it reads 1 g on the right axis, and a turn of the forearm shows up on the forearm axis.
static void modelReadsLikeASensor() {
  arm::Rng r(1);
  arm::Track t(r);
  t.now = {0, 0, 0, 0};
  t.go(t.now, 1.0);
  arm::Pose q = t.now;
  q.twist = 90;
  t.go(q, 0.5);
  t.go(q, 0.5);
  const auto s = arm::sense(t.p, arm::Wearing{}, r);
  CHECK(std::fabs(s[20].a[1] + 1000) < 40 && std::fabs(s[20].a[2]) < 40);   // the hand points down
  double angle = 0, peak = 0;
  for (const auto& x : s) { angle += x.g[1] * 0.02; peak = std::max(peak, double(std::fabs(x.g[1]))); }
  CHECK(std::fabs(std::fabs(angle) - 90) < 4);
  CHECK(std::fabs(peak - 1.875 * 90 / 0.5) < 25);                            // a smooth reach peaks at 1.875 x mean
}

static std::vector<arm::Sample> twist(uint64_t seed, double size, double half, bool walking = false, arm::Wearing w = {}) {
  arm::Rng r(seed);
  arm::Track t(r);
  t.now = arm::armDown(r);
  if (walking) arm::walk(t, 3, 15, 1.6, 0.02);
  else t.hold(1.5);
  arm::doubleTwist(t, size, half);
  t.hold(1.5);
  return arm::sense(t.p, w, r);
}

static void theGestureFiresOnce() {
  for (double half : {0.18, 0.25, 0.34, 0.45})
    for (double size : {60.0, 90.0})
      for (bool walking : {false, true}) CHECK(feed(twist(7, size, half, walking)).twist == 1);
  arm::Wearing inner;
  inner.turn = 180;
  CHECK(feed(twist(8, 80, 0.25, false, inner)).twist == 1);
  CHECK(feed(twist(9, 80, 0.25), ArmGesture{}, 0xFFFFFFFFu - 1500u).twist == 1);   // the clock wraps during it
}

static std::vector<arm::Sample> turns(int halves, double size, double half, double pause = 0) {
  arm::Rng r(3);
  arm::Track t(r);
  t.now = {20, 8, 80, 0};
  t.hold(1.5);
  for (int k = 0; k < halves; ++k) {
    arm::Pose q = t.now;
    q.twist += k % 2 ? -size : size;
    t.go(q, half);
    if (pause > 0) t.hold(pause);
  }
  t.hold(1.5);
  return arm::sense(t.p, arm::Wearing{}, r);
}

static void otherTurnsDoNot() {
  CHECK(feed(turns(4, 80, 0.25)).twist == 1);
  for (int halves : {1, 2, 3, 5, 6, 8, 12}) CHECK(feed(turns(halves, 80, 0.25)).twist == 0);   // a jar, a wave, one turn
  CHECK(feed(turns(4, 80, 0.9)).twist == 0);          // slow turning
  CHECK(feed(turns(4, 80, 0.25, 0.6)).twist == 0);    // a key: turn, pause, turn
  CHECK(feed(turns(4, 15, 0.12)).twist == 0);         // shaking, scratching
}

static void theArmTellsWhatTheGestureMeans() {
  for (bool up : {false, true}) {
    arm::Rng r(5);
    arm::Track t(r);
    t.now = up ? arm::showFront(r, false) : arm::armDown(r);
    t.hold(1.5);
    arm::doubleTwist(t, 80, 0.25);
    t.hold(1.0);
    ArmGesture g;
    uint32_t ms = 0;
    bool seen = false;
    for (const auto& s : arm::sense(t.p, arm::Wearing{}, r))
      if (g.update(ms += 20, Vec3f{s.a[0], s.a[1], s.a[2]}, Vec3f{s.g[0], s.g[1], s.g[2]}) == ArmEvent::DoubleTwist) {
        seen = true;
        CHECK(g.raised() == up);
      }
    CHECK(seen);
  }
}

// Reading needs the arm up, the double turn, and then a still arm with the camera on something: not on the sky.
static Count show(arm::Pose pose, bool turn, double still) {
  arm::Rng r(6);
  arm::Track t(r);
  t.now = arm::armDown(r);
  t.hold(1.5);
  t.go(pose, 0.8);
  t.hold(0.6);
  if (turn) arm::doubleTwist(t, 80, 0.25);
  for (double s = 0; s < 2.4; s += 0.6) {
    if (still > 0) { t.hold(still); still = 0; }
    arm::Pose q = t.now;
    q.elbow += s > 1 ? 25 : -25;
    t.go(q, 0.5);
  }
  return feed(arm::sense(t.p, arm::Wearing{}, r));
}
static void readingNeedsAStillRaisedArm() {
  arm::Rng r(6);
  const arm::Pose front = arm::showFront(r, false), table = arm::showTable(r, false);
  CHECK(show(front, true, 1.5).shown == 1);
  CHECK(show(table, true, 1.5).shown == 1);
  CHECK(show(front, false, 2.5).twist == 0 && show(front, false, 2.5).shown == 0);   // raising alone is no command
  const Count moving = show(front, true, 0.1);
  CHECK(moving.twist == 1 && moving.shown == 0);
  const Count down = show(arm::armDown(r), true, 1.5);
  CHECK(down.twist == 1 && down.shown == 0);
  arm::Pose up = table;                                                              // the watch face looks at the sky
  up.twist = 90;
  CHECK(show(up, true, 1.5).twist == 1 && show(up, true, 1.5).shown == 0);
}

// One simulated hour of slow and fast walking.
static void anHourOfWalkingIsQuiet() {
  arm::Rng r(11);
  arm::Track t(r);
  while (t.seconds() < 3600) arm::activities()[size_t(r.pick(0, 1))].play(t);
  CHECK(feed(arm::sense(t.p, arm::Wearing::draw(r), r)).twist == 0);
}

int main() {
  modelReadsLikeASensor();
  theGestureFiresOnce();
  otherTurnsDoNot();
  theArmTellsWhatTheGestureMeans();
  readingNeedsAStillRaisedArm();
  anHourOfWalkingIsQuiet();
  std::printf("arm_gesture_test: %u kontrol geçti\n", checks);
}
