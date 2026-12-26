// Two-axis camera aim (firmware/sensors/GimbalAim.h, docs/architecture/COK_EKSENLI_KAMERA.md):
// mount kinematics, inverse kinematics, the hold controller on a simulated wrist, and a comparison of a
// fixed camera, the PoC's single drum axis and two axes while the wrist moves over a label.
// Truth is simulated in double precision. The controller only sees an AttitudeFilter fed with noisy, biased,
// range-clipped 50 Hz IMU samples, and it drives a modelled SG90 (one pulse period of latency, 450 deg/s,
// 0.9 deg deadband). Wrist motion amplitudes are assumptions, not measurements; the numbers printed at the
// end are a model result.
#include "../../firmware/sensors/GimbalAim.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <initializer_list>
#include <vector>

using namespace rehber::sensors;

static unsigned checks = 0;
#define CHECK(v)                                                                \
  do {                                                                          \
    ++checks;                                                                   \
    if (!(v)) {                                                                 \
      std::fprintf(stderr, "gimbal_aim_test line %d: %s\n", __LINE__, #v);      \
      assert(v);                                                                \
    }                                                                           \
  } while (0)

static const double kPi = 3.14159265358979323846;
static const double D2R = kPi / 180.0, R2D = 180.0 / kPi;

// ---- deterministic RNG ----
struct Rng {
  uint64_t s;
  explicit Rng(uint64_t seed) : s(seed * 0x9E3779B97F4A7C15ull + 1) {}
  uint32_t next() {
    s ^= s << 13;
    s ^= s >> 7;
    s ^= s << 17;
    return uint32_t(s >> 32);
  }
  double uni() { return (next() + 0.5) / 4294967296.0; }
  double uni(double a, double b) { return a + (b - a) * uni(); }
  double gauss() { return std::sqrt(-2.0 * std::log(uni())) * std::cos(2.0 * kPi * uni()); }
};

// ---- double-precision truth ----
struct V3 {
  double x = 0, y = 0, z = 0;
};
static V3 v3(double x, double y, double z) { return V3{x, y, z}; }
static V3 vadd(V3 a, V3 b) { return v3(a.x + b.x, a.y + b.y, a.z + b.z); }
static V3 vsub(V3 a, V3 b) { return v3(a.x - b.x, a.y - b.y, a.z - b.z); }
static V3 vscale(V3 a, double s) { return v3(a.x * s, a.y * s, a.z * s); }
static double vdot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V3 vcross(V3 a, V3 b) { return v3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static double vnorm(V3 a) { return std::sqrt(vdot(a, a)); }
static V3 vunit(V3 a) { return vscale(a, 1.0 / vnorm(a)); }
static V3 tod(Vec3f a) { return v3(a.x, a.y, a.z); }
static Vec3f tof(V3 a) { return Vec3f{float(a.x), float(a.y), float(a.z)}; }
static double angleDeg(V3 a, V3 b) {
  double c = vdot(vunit(a), vunit(b));
  c = c > 1 ? 1 : (c < -1 ? -1 : c);
  return std::acos(c) * R2D;
}

struct Qd {
  double w = 1, x = 0, y = 0, z = 0;
};
static Qd qmul(Qd a, Qd b) {
  return Qd{a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z, a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
            a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x, a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w};
}
static Qd qconj(Qd q) { return Qd{q.w, -q.x, -q.y, -q.z}; }
static Qd qaxis(V3 axis, double deg) {
  const V3 u = vunit(axis);
  const double h = 0.5 * deg * D2R;
  return Qd{std::cos(h), u.x * std::sin(h), u.y * std::sin(h), u.z * std::sin(h)};
}
static Qd qx(double deg) { return qaxis(v3(1, 0, 0), deg); }
static Qd qy(double deg) { return qaxis(v3(0, 1, 0), deg); }
static Qd qz(double deg) { return qaxis(v3(0, 0, 1), deg); }
static V3 qrot(Qd q, V3 v) {
  const Qd r = qmul(qmul(q, Qd{0, v.x, v.y, v.z}), qconj(q));
  return v3(r.x, r.y, r.z);
}
static V3 rotvec(Qd q) {  // log map, radians
  if (q.w < 0) q = Qd{-q.w, -q.x, -q.y, -q.z};
  const double s = std::sqrt(q.x * q.x + q.y * q.y + q.z * q.z);
  if (s < 1e-15) return v3(2 * q.x, 2 * q.y, 2 * q.z);
  const double a = 2.0 * std::atan2(s, q.w);
  return v3(q.x / s * a, q.y / s * a, q.z / s * a);
}
static Qd qrandom(Rng& r) {
  Qd q{r.gauss(), r.gauss(), r.gauss(), r.gauss()};
  const double n = std::sqrt(q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z);
  return Qd{q.w / n, q.x / n, q.y / n, q.z / n};
}
// Rotation whose columns (body axes in world) are bx, by, bz (a proper orthonormal frame).
static Qd qFromCols(V3 bx, V3 by, V3 bz) {
  const double m00 = bx.x, m11 = by.y, m22 = bz.z;
  const double tr = m00 + m11 + m22;
  Qd q;
  if (tr > 0) {
    const double s = std::sqrt(tr + 1.0) * 2;
    q = Qd{0.25 * s, (by.z - bz.y) / s, (bz.x - bx.z) / s, (bx.y - by.x) / s};
  } else if (m00 > m11 && m00 > m22) {
    const double s = std::sqrt(1.0 + m00 - m11 - m22) * 2;
    q = Qd{(by.z - bz.y) / s, 0.25 * s, (by.x + bx.y) / s, (bz.x + bx.z) / s};
  } else if (m11 > m22) {
    const double s = std::sqrt(1.0 + m11 - m00 - m22) * 2;
    q = Qd{(bz.x - bx.z) / s, (by.x + bx.y) / s, 0.25 * s, (bz.y + by.z) / s};
  } else {
    const double s = std::sqrt(1.0 + m22 - m00 - m11) * 2;
    q = Qd{(bx.y - by.x) / s, (bz.x + bx.z) / s, (bz.y + by.z) / s, 0.25 * s};
  }
  return q;
}
static Mat3f matOf(Qd q) {
  const V3 c[3] = {qrot(q, v3(1, 0, 0)), qrot(q, v3(0, 1, 0)), qrot(q, v3(0, 0, 1))};
  Mat3f m;
  for (int j = 0; j < 3; ++j) {
    m.m[0][j] = float(c[j].x);
    m.m[1][j] = float(c[j].y);
    m.m[2][j] = float(c[j].z);
  }
  return m;
}
static double maxDiff(const Mat3f& a, const Mat3f& b) {
  double d = 0;
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j) d = std::max(d, std::fabs(double(a.m[i][j]) - double(b.m[i][j])));
  return d;
}

// The v82/v85 PoC in the MPU6050 chip frame (firmware/esp32/RehberPoc/Config.h): optical axis chip +Z, image
// right chip -X, drum (inner, tilt) about chip -X; the new outer axis rolls the drum about the forearm (chip +Y,
// toward the hand).
static GimbalMountConfig pocMount() {
  GimbalMountConfig m;
  m.opticalAxis = Vec3f{0, 0, 1};
  m.imageRight = Vec3f{-1, 0, 0};
  m.innerAxis = Vec3f{-1, 0, 0};
  m.outerAxis = Vec3f{0, 1, 0};
  return m;
}
static CameraMountConfig drumOf(const GimbalMountConfig& g) {
  CameraMountConfig c;
  c.opticalAxis = g.opticalAxis;
  c.imageRight = g.imageRight;
  c.drumAxis = g.innerAxis;
  c.hfovDeg = g.hfovDeg;
  c.vfovDeg = g.vfovDeg;
  return c;
}
// Truth camera -> body for servo angles (outer, inner): the outer rotation is fixed to the case and carries
// the inner one. Built from quaternions so it does not reuse the code under test.
static Qd truthCamToBody(const GimbalMountConfig& g, double outerDeg, double innerDeg) {
  const V3 z = vunit(tod(g.opticalAxis));
  const V3 x = vunit(tod(g.imageRight));
  const Qd mount0 = qFromCols(x, vcross(z, x), z);
  return qmul(qmul(qaxis(tod(g.outerAxis), outerDeg), qaxis(tod(g.innerAxis), innerDeg)), mount0);
}

// ---- a wrist with an IMU (as in attitude_pointer_test.cpp) ----
struct Rig {
  AttitudeFilter f;
  Qd q;
  V3 biasDps;
  double gyroNoiseDps = 0.08, accNoiseMg = 5.0, dt = 0.02;
  Rng rng;
  explicit Rig(uint64_t seed) : rng(seed) {}
  static double clip500(double v) { return v > 500 ? 500 : (v < -500 ? -500 : v); }
  void step(Qd qn, V3 linG = V3{}) {
    const V3 w = vscale(rotvec(qmul(qconj(q), qn)), R2D / dt);
    const Vec3f g{float(clip500(w.x + biasDps.x + rng.gauss() * gyroNoiseDps)),
                  float(clip500(w.y + biasDps.y + rng.gauss() * gyroNoiseDps)),
                  float(clip500(w.z + biasDps.z + rng.gauss() * gyroNoiseDps))};
    const V3 a = qrot(qconj(qn), v3(linG.x, linG.y, linG.z + 1.0));
    f.update(Vec3f{float(a.x * 1000 + rng.gauss() * accNoiseMg), float(a.y * 1000 + rng.gauss() * accNoiseMg),
                   float(a.z * 1000 + rng.gauss() * accNoiseMg)},
             g, float(dt));
    q = qn;
  }
  void start(Qd q0) {
    q = q0;
    f.reset();
    step(q0);
  }
  void hold(double seconds) {
    for (int i = 0, n = int(seconds / dt + 0.5); i < n; ++i) step(q);
  }
};

// True optical axis in world for the commanded servo angles (servos assumed to have arrived).
static V3 trueAxis(const Rig& r, const GimbalMountConfig& g, const GimbalAim& aim) {
  return qrot(qmul(r.q, truthCamToBody(g, aim.outerDeg(), aim.innerDeg())), v3(0, 0, 1));
}

// ======================================================================================================
// Kinematics
// ======================================================================================================

static void testInnerAxisMatchesCameraMount() {
  const GimbalMountConfig g = pocMount();
  const CameraMountConfig c = drumOf(g);
  for (float b : {-45.0f, -12.5f, 0.0f, 20.0f, 45.0f}) CHECK(maxDiff(gimbalCameraToBody(g, 0.0f, b), cameraToBody(c, b)) < 1e-5);
}

static void testOuterAxisCarriesInnerAxis() {
  for (const GimbalMountConfig& g : {pocMount(), [] {
                                       GimbalMountConfig m = pocMount();
                                       m.outerAxis = Vec3f{0, -1, 0};  // other mounting sense
                                       return m;
                                     }()}) {
    for (float a : {-40.0f, -5.0f, 30.0f})
      for (float b : {-30.0f, 0.0f, 15.0f}) CHECK(maxDiff(gimbalCameraToBody(g, a, b), matOf(truthCamToBody(g, a, b))) < 2e-5);
  }
}

// ======================================================================================================
// Inverse kinematics
// ======================================================================================================

static GimbalMountConfig rotatedMount(Rng& r) {
  const Qd q = qrandom(r);
  GimbalMountConfig g = pocMount();
  g.opticalAxis = tof(qrot(q, tod(g.opticalAxis)));
  g.imageRight = tof(qrot(q, tod(g.imageRight)));
  g.innerAxis = tof(qrot(q, tod(g.innerAxis)));
  g.outerAxis = tof(qrot(q, tod(g.outerAxis)));
  return g;
}

static void testSolveRoundTrip() {
  Rng r(11);
  GimbalMountConfig flipped = pocMount();
  flipped.outerAxis = Vec3f{0, -1, 0};
  GimbalMountConfig innerFlipped = pocMount();
  innerFlipped.innerAxis = Vec3f{1, 0, 0};
  for (const GimbalMountConfig& g : {pocMount(), flipped, innerFlipped, rotatedMount(r), rotatedMount(r)}) {
    double worst = 0;
    bool allReachable = true;
    for (int i = 0; i < 400; ++i) {
      const double a = r.uni(-44, 44), b = r.uni(-44, 44);
      const V3 d = vscale(qrot(truthCamToBody(g, a, b), v3(0, 0, 1)), r.uni(0.2, 5.0));  // any length
      const AimSolution s = solveAim(g, tof(d), 2);
      worst = std::max({worst, std::fabs(s.outerDeg - a), std::fabs(s.innerDeg - b), double(s.residualDeg)});
      allReachable = allReachable && s.reachable;
    }
    CHECK(worst < 0.02);
    CHECK(allReachable);
  }
}

static void testSolveClampsAtLimits() {
  const GimbalMountConfig g = pocMount();
  // Needs 60 deg on the outer axis: the outer stops at 45, the inner does its best, ~14.8 deg are left.
  // Rotated back by 45 the target is (sin15 cos10, -sin10, cos15 cos10); its best tilt leaves asin(sin15 cos10).
  AimSolution s = solveAim(g, tof(qrot(truthCamToBody(g, 60, 10), v3(0, 0, 1))), 2);
  CHECK(std::fabs(s.outerDeg - 45.0f) < 1e-3);
  CHECK(!s.reachable);
  CHECK(std::fabs(s.residualDeg - std::asin(std::sin(15 * D2R) * std::cos(10 * D2R)) * R2D) < 0.05);
  // Inner limit.
  s = solveAim(g, tof(qrot(truthCamToBody(g, 0, 70), v3(0, 0, 1))), 2);
  CHECK(std::fabs(s.innerDeg - 45.0f) < 1e-3 && std::fabs(s.outerDeg) < 0.02f);
  CHECK(std::fabs(s.residualDeg - 25.0f) < 0.05f && !s.reachable);
  // Narrow, asymmetric limits are honoured as configured.
  GimbalMountConfig n = g;
  n.outerMinDeg = -10;
  n.outerMaxDeg = 30;
  s = solveAim(n, tof(qrot(truthCamToBody(n, -25, 0), v3(0, 0, 1))), 2);
  CHECK(std::fabs(s.outerDeg + 10.0f) < 1e-3 && std::fabs(s.residualDeg - 15.0f) < 0.05f);
}

static void testSolveWithFewerAxes() {
  const GimbalMountConfig g = pocMount();
  // One axis (today's drum): a pure tilt is reached, a pure roll is not touched by the drum at all.
  AimSolution s = solveAim(g, tof(qrot(truthCamToBody(g, 0, 20), v3(0, 0, 1))), 1);
  CHECK(s.outerDeg == 0.0f && std::fabs(s.innerDeg - 20.0f) < 0.02f && s.residualDeg < 0.02f && s.reachable);
  s = solveAim(g, tof(qrot(truthCamToBody(g, 20, 0), v3(0, 0, 1))), 1);
  CHECK(s.outerDeg == 0.0f && std::fabs(s.innerDeg) < 0.02f);
  CHECK(std::fabs(s.residualDeg - 20.0f) < 0.02f && !s.reachable);
  // Fixed camera: residual is the plain angle to the optical axis.
  const V3 d = qrot(truthCamToBody(g, 10, 10), v3(0, 0, 1));
  s = solveAim(g, tof(d), 0);
  CHECK(s.outerDeg == 0.0f && s.innerDeg == 0.0f && !s.reachable);
  CHECK(std::fabs(s.residualDeg - angleDeg(d, v3(0, 0, 1))) < 0.02);
  s = solveAim(g, Vec3f{0, 0, 2}, 0);
  CHECK(s.reachable && s.residualDeg < 0.02f);
}

static void testSolveRejectsBadDirections() {
  const GimbalMountConfig g = pocMount();
  for (const Vec3f& d : {Vec3f{0, 0, 0}, Vec3f{NAN, 0, 1}, Vec3f{0, INFINITY, 1}}) {
    const AimSolution s = solveAim(g, d, 2);
    CHECK(s.outerDeg == 0.0f && s.innerDeg == 0.0f && !s.reachable && s.residualDeg == 180.0f);
  }
}

// ======================================================================================================
// Controller
// ======================================================================================================

static Qd tableReadPose() {  // forearm forward, palm up, lid (camera) looking down at a table
  return qFromCols(v3(0, 1, 0), v3(1, 0, 0), v3(0, 0, -1));
}

static void lockedRig(Rig& r, GimbalAim& aim, Qd q0) {
  r.biasDps = v3(1.5, -2.0, 0.7);
  r.start(q0);
  r.hold(2.0);  // gravity lock + gyro bias
  aim.setMount(pocMount());
  CHECK(aim.lock(r.f));
  CHECK(aim.locked());
}

// Moves the wrist from its current pose to qEnd over `seconds`, updating the controller each IMU sample, then
// holds for `settle` seconds.
static void moveWrist(Rig& r, GimbalAim& aim, Qd qEnd, double seconds, double settle) {
  const Qd q0 = r.q;
  const V3 rv = rotvec(qmul(qconj(q0), qEnd));
  const double ang = vnorm(rv) * R2D;
  const int n = std::max(1, int(seconds / r.dt + 0.5));
  for (int i = 1; i <= n; ++i) {
    const double u = double(i) / n, s = u * u * (3 - 2 * u);
    r.step(ang > 1e-9 ? qmul(q0, qaxis(rv, ang * s)) : q0);
    aim.update(r.f, float(r.dt));
  }
  for (int i = 0, m = int(settle / r.dt + 0.5); i < m; ++i) {
    r.step(r.q);
    aim.update(r.f, float(r.dt));
  }
}

static void testHoldsAgainstForearmRoll() {
  Rig r(21);
  GimbalAim aim;
  lockedRig(r, aim, tableReadPose());
  const V3 target = trueAxis(r, pocMount(), aim);
  moveWrist(r, aim, qmul(r.q, qy(12)), 0.5, 1.0);  // roll about the forearm (outer axis, chip +Y)
  CHECK(std::fabs(aim.outerDeg() + 12.0f) < 1.0f);
  CHECK(std::fabs(aim.innerDeg()) < 1.0f);
  CHECK(angleDeg(trueAxis(r, pocMount(), aim), target) < 1.0);
  CHECK(aim.reachable() && aim.errorDeg() < 1.0f);
}

static void testHoldsAgainstElbowTilt() {
  Rig r(22);
  GimbalAim aim;
  lockedRig(r, aim, tableReadPose());
  const V3 target = trueAxis(r, pocMount(), aim);
  moveWrist(r, aim, qmul(r.q, qaxis(v3(-1, 0, 0), 15)), 0.5, 1.0);  // about the drum axis (chip -X)
  CHECK(std::fabs(aim.innerDeg() + 15.0f) < 1.0f);
  CHECK(std::fabs(aim.outerDeg()) < 1.0f);
  CHECK(angleDeg(trueAxis(r, pocMount(), aim), target) < 1.0);
}

static void testHoldsAgainstCombinedMotion() {
  Rig r(23);
  GimbalAim aim;
  lockedRig(r, aim, tableReadPose());
  const V3 target = trueAxis(r, pocMount(), aim);
  moveWrist(r, aim, qmul(r.q, qmul(qy(-14), qmul(qx(9), qz(20)))), 0.8, 1.0);
  CHECK(angleDeg(trueAxis(r, pocMount(), aim), target) < 1.2);
  // The single drum axis cannot do the same.
  Rig r1(23);
  GimbalAim one;
  GimbalAim::Config c1;
  c1.axes = 1;
  one.setConfig(c1);
  lockedRig(r1, one, tableReadPose());
  moveWrist(r1, one, qmul(r1.q, qmul(qy(-14), qmul(qx(9), qz(20)))), 0.8, 1.0);
  CHECK(one.outerDeg() == 0.0f);
  CHECK(angleDeg(trueAxis(r1, pocMount(), one), target) > 8.0);
}

static void testSlewLimitAndSteady() {
  Rig r(24);
  GimbalAim aim;
  lockedRig(r, aim, tableReadPose());
  for (int i = 0; i < 10; ++i) {
    r.step(r.q);
    aim.update(r.f, float(r.dt));
  }
  CHECK(aim.steady());
  // The server says the text is at the right edge of the last frame: 27 deg to image right (hfov 54).
  const Mat3f tag = aim.cameraToWorld(r.f);
  CHECK(aim.lockOnImagePoint(tag, 1.0f, 0.5f));
  const float rate = aim.config().maxRateDps;
  float lastO = aim.outerDeg(), lastI = aim.innerDeg();
  int movingTicks = 0;
  bool sawUnsteady = false;
  for (int i = 0; i < 100; ++i) {
    r.step(r.q);
    aim.update(r.f, float(r.dt));
    const float dO = std::fabs(aim.outerDeg() - lastO), dI = std::fabs(aim.innerDeg() - lastI);
    CHECK(dO <= rate * float(r.dt) + 1e-3f && dI <= rate * float(r.dt) + 1e-3f);
    if (dO > 0.0f || dI > 0.0f) ++movingTicks;
    sawUnsteady = sawUnsteady || !aim.steady();
    lastO = aim.outerDeg();
    lastI = aim.innerDeg();
  }
  CHECK(sawUnsteady);
  CHECK(movingTicks * r.dt >= 27.0 / rate - r.dt);
  // Image right = chip -X; turning the optical axis toward it is a negative roll about chip +Y.
  CHECK(std::fabs(aim.outerDeg() + 27.0f) < 1.0f && std::fabs(aim.innerDeg()) < 1.0f);
  CHECK(aim.errorDeg() < 1.0f && aim.steady());
}

static void testImagePointUsesCapturePose() {
  Rng rng(31);
  GimbalAim aim;
  aim.setMount(pocMount());
  const float tx = std::tan(27.0f * float(D2R)), ty = std::tan(20.5f * float(D2R));
  for (int i = 0; i < 50; ++i) {
    const Mat3f tag = matOf(qrandom(rng));
    const float cx = float(rng.uni()), cy = float(rng.uni());
    CHECK(aim.lockOnImagePoint(tag, cx, cy));
    const V3 expect = vunit(tod(tag * Vec3f{(cx - 0.5f) * 2 * tx, (cy - 0.5f) * 2 * ty, 1.0f}));
    CHECK(angleDeg(tod(aim.targetWorld()), expect) < 0.01);
    CHECK(std::fabs(vnorm(tod(aim.targetWorld())) - 1.0) < 1e-4);
  }
  // Bad replies change nothing.
  const V3 kept = tod(aim.targetWorld());
  const Mat3f tag = Mat3f::identity();
  for (auto p : {std::pair<float, float>{NAN, 0.5f}, {0.5f, INFINITY}, {-0.01f, 0.5f}, {0.5f, 1.01f}})
    CHECK(!aim.lockOnImagePoint(tag, p.first, p.second));
  Mat3f bad = tag;
  bad.m[1][1] = NAN;
  CHECK(!aim.lockOnImagePoint(bad, 0.5f, 0.5f));
  CHECK(angleDeg(tod(aim.targetWorld()), kept) < 1e-6);
}

// The OV3660's driver default is mirrored left-right (measured on the bench board, 8 Dec 2026). The kinematics assume
// an unmirrored picture: with a mirrored one the servos turn away from the text, and every look makes it worse. This is
// why every sketch corrects the sensor right after esp_camera_init (tests/poc/camera_orientation_test.py checks that).
static void testMirroredPictureTurnsAway() {
  const GimbalMountConfig g = pocMount();
  Rig r(77);
  r.start(Qd{});
  r.hold(3.0);
  const V3 text = qrot(qmul(r.q, truthCamToBody(g, 8, 0)), v3(0, 0, 1));   // 8 deg off the axis, sideways
  for (const bool mirrored : {false, true}) {
    GimbalAim aim;
    aim.setMount(g);
    double err = 0;
    for (int look = 0; look < 3; ++look) {
      const Mat3f tag = aim.cameraToWorld(r.f);
      const V3 c = qrot(qconj(qmul(r.q, truthCamToBody(g, aim.outerDeg(), aim.innerDeg()))), text);
      const double cx = 0.5 + 0.5 * (c.x / c.z) / std::tan(0.5 * g.hfovDeg * D2R);
      const double cy = 0.5 + 0.5 * (c.y / c.z) / std::tan(0.5 * g.vfovDeg * D2R);
      if (cx < 0 || cx > 1 || cy < 0 || cy > 1) break;   // out of the picture: nothing left to aim at
      CHECK(aim.lockOnImagePoint(tag, float(mirrored ? 1.0 - cx : cx), float(cy)));
      for (int i = 0; i < 50; ++i) {
        r.hold(0.02);
        aim.update(r.f, 0.02f);
      }
      err = angleDeg(trueAxis(r, g, aim), text);
    }
    if (mirrored) CHECK(err > 15.0);
    else CHECK(err < 1.5);
  }
}

static void testNotReadyAndUnlock() {
  GimbalAim aim;
  aim.setMount(pocMount());
  AttitudeFilter fresh;
  CHECK(!aim.lock(fresh));
  CHECK(!aim.locked());
  for (int i = 0; i < 20; ++i) aim.update(fresh, 0.02f);
  CHECK(aim.outerDeg() == 0.0f && aim.innerDeg() == 0.0f);

  Rig r(25);
  lockedRig(r, aim, tableReadPose());
  moveWrist(r, aim, qmul(r.q, qy(20)), 0.4, 0.5);
  CHECK(std::fabs(aim.outerDeg() + 20.0f) < 1.0f);
  aim.unlock();
  CHECK(!aim.locked());
  for (int i = 0; i < 25; ++i) {  // 0.5 s: 20 deg at 300 deg/s needs ~0.07 s
    r.step(r.q);
    aim.update(r.f, float(r.dt));
  }
  CHECK(std::fabs(aim.outerDeg()) < 0.1f && std::fabs(aim.innerDeg()) < 0.1f);
}

static void testOutOfReachIsReported() {
  Rig r(26);
  GimbalAim aim;
  lockedRig(r, aim, tableReadPose());
  moveWrist(r, aim, qmul(r.q, qy(70)), 1.0, 1.0);
  CHECK(!aim.reachable());
  CHECK(std::fabs(aim.outerDeg() + 45.0f) < 0.01f);
  CHECK(aim.errorDeg() > 23.0f && aim.errorDeg() < 27.0f);
  moveWrist(r, aim, qmul(r.q, qy(-70)), 1.0, 1.0);  // back in reach
  CHECK(aim.reachable() && aim.errorDeg() < 1.2f);
}

// ======================================================================================================
// Simulation: a wrist reading a label
// ======================================================================================================
//
// The label is a flat text block facing the camera. When READ is pressed the camera points roughly at it: a
// blind user's aim puts the text centre up to aimErrDeg off the optical axis (uniform over a disc). Then the
// wrist keeps moving slowly (three sines per axis), trembles and translates (the IMU cannot see translation).
// Every mode gets the same wrist motion and aim error (paired comparison).
// "goruntu" (vision): the first frame is taken at the press, then one per second once steady(); ~1.2 s later
// the server's text centre comes back (of the visible part only, and only if at least a quarter of the block
// was in the frame) and is applied with that frame's pose tag (lockOnImagePoint). Fixed camera: no vision
// correction; the framing coach would ask the user to move, which is not modelled.

struct Scenario {
  const char* name;
  double distM, textWm, textHm;      // label distance and text block size
  double aimErrDeg;                  // initial aim error, uniform over a disc of this radius
  double pitchDeg, rollDeg, yawDeg;  // slow motion amplitude about the drum axis, the forearm, world vertical
  double tremorDeg;                  // 8-11 Hz tremor amplitude on each axis (assumed)
  double transCm;                    // wrist translation amplitude
  double hfovDeg = 0;                // lens; 0 = the stock OV2640 lens of the mount (54 x 41 deg)
};
struct ServoModel {
  double rateDps, deadbandDeg;  // plant
  float cmdDeadbandDeg;         // GimbalAim::Config::deadbandDeg used with it
};
static const ServoModel kSg90{450, 0.9, 0.7f};      // analogue micro servo (~0.1 s/60 deg, ~10 us deadband)
static const ServoModel kDigital{600, 0.2, 0.15f};  // a digital micro servo (assumed figures)
struct ModeCase {
  const char* name;
  uint8_t axes;
  bool vision;
  ServoModel servo;
};
static const ModeCase kModes[] = {
    {"sabit", 0, false, kSg90},          {"tambur", 1, false, kSg90},
    {"tambur+goruntu", 1, true, kSg90},  {"2 eksen", 2, false, kSg90},
    {"2 eksen+goruntu", 2, true, kSg90}, {"2e+goruntu dijital", 2, true, kDigital},
};
constexpr int kModeCount = int(sizeof(kModes) / sizeof(kModes[0]));
enum : int { kFixed = 0, kDrum = 1, kDrumVision = 2, kTwo = 3, kTwoVision = 4 };

struct PoseCase {
  const char* name;
  Qd q0;
};

struct Wave {
  double a[3], f[3], p[3], trA, trF, trP;
  double at(double t) const {
    double v = trA * std::sin(2 * kPi * trF * t + trP);
    for (int i = 0; i < 3; ++i) v += a[i] * std::sin(2 * kPi * f[i] * t + p[i]);
    return v;
  }
};
static Wave makeWave(Rng& r, double amp, double tremor) {
  Wave w{};
  const double share[3] = {0.6, 0.3, 0.1}, fl[3] = {0.15, 0.4, 0.9}, fh[3] = {0.4, 0.9, 1.6};
  for (int i = 0; i < 3; ++i) {
    w.a[i] = amp * share[i];
    w.f[i] = r.uni(fl[i], fh[i]);
    w.p[i] = r.uni(0, 2 * kPi);
  }
  w.trA = tremor;
  w.trF = r.uni(8, 11);
  w.trP = r.uni(0, 2 * kPi);
  return w;
}

struct Stats {
  double inFrame = 0, readable = 0, n = 0, offsetSum = 0;
  unsigned corrections = 0;
  std::vector<float> speed;  // image motion of the text centre, deg/s
};

static const double kBlurDps = 5.0;  // ~0.25 deg in a 50 ms exposure (~7 px at UXGA): still readable

struct Projection {
  bool ok;
  double u, v;  // 0..1, x right, y down
};
static Projection project(V3 p, V3 cam, V3 xc, V3 yc, V3 zc, double tanH, double tanV) {
  const V3 d = vsub(p, cam);
  const double z = vdot(d, zc);
  if (z < 1e-4) return Projection{false, 0, 0};
  return Projection{true, 0.5 + vdot(d, xc) / z / (2 * tanH), 0.5 + vdot(d, yc) / z / (2 * tanV)};
}

static void simulate(const Scenario& sc, Qd q0, const ModeCase& mode, uint64_t seed, Stats& st) {
  GimbalMountConfig g = pocMount();
  if (sc.hfovDeg > 0) {  // 4:3 sensor
    g.hfovDeg = float(sc.hfovDeg);
    g.vfovDeg = float(2 * std::atan(0.75 * std::tan(0.5 * sc.hfovDeg * D2R)) * R2D);
  }
  const double tanH = std::tan(0.5 * g.hfovDeg * D2R), tanV = std::tan(0.5 * g.vfovDeg * D2R);
  Rng motion(seed);
  const Wave wp = makeWave(motion, sc.pitchDeg, sc.tremorDeg), wr = makeWave(motion, sc.rollDeg, sc.tremorDeg),
             wy = makeWave(motion, sc.yawDeg, sc.tremorDeg);
  const Wave tx = makeWave(motion, sc.transCm * 0.01, 0), ty = makeWave(motion, sc.transCm * 0.01, 0),
             tz = makeWave(motion, sc.transCm * 0.005, 0);
  const double aimR = sc.aimErrDeg * std::sqrt(motion.uni()), aimPhi = motion.uni(0, 2 * kPi);
  Rng sensor(seed + 1000);
  Rig rig(seed + 2000);
  rig.biasDps = v3(sensor.uni(-3, 3), sensor.uni(-3, 3), sensor.uni(-3, 3));

  GimbalAim aim;
  aim.setMount(g);
  GimbalAim::Config cfg;
  cfg.axes = mode.axes;
  cfg.deadbandDeg = mode.servo.cmdDeadbandDeg;
  aim.setConfig(cfg);

  const double tLock = 2.0, tEnd = tLock + 20.0, dt = 0.005;
  const int imuEvery = 4;  // 50 Hz
  auto ramp = [&](double t) {
    const double u = std::min(1.0, std::max(0.0, t - tLock));
    return u * u * (3 - 2 * u);
  };
  auto poseAt = [&](double t) {
    const double k = ramp(t);
    return qmul(qz(k * wy.at(t)), qmul(q0, qmul(qy(k * wr.at(t)), qaxis(v3(-1, 0, 0), k * wp.at(t)))));
  };
  auto posAt = [&](double t) {
    const double k = ramp(t);
    return v3(k * tx.at(t), k * ty.at(t), k * tz.at(t));
  };

  rig.start(poseAt(0));
  double servoO = 0, servoI = 0, targetO = 0, targetI = 0, pendO = 0, pendI = 0;
  bool movO = false, movI = false, locked = false;
  V3 centre{}, corners[4]{};
  double prevAx = 0, prevAy = 0;
  bool havePrev = false;
  bool pending = false;
  Mat3f tag{};
  float capCx = 0, capCy = 0;
  double due = 0, lastCap = -1;

  auto servoStep = [&](double& pos, double tgt, bool& moving) {
    const double e = tgt - pos;
    if (!moving && std::fabs(e) > 0.5 * mode.servo.deadbandDeg) moving = true;
    if (!moving) return;
    const double stepMax = mode.servo.rateDps * dt;
    pos += std::fabs(e) <= stepMax ? e : (e > 0 ? stepMax : -stepMax);
    if (std::fabs(tgt - pos) < 0.05) moving = false;
  };

  const int steps = int(tEnd / dt + 0.5);
  for (int k = 1; k <= steps; ++k) {
    const double t = k * dt;
    const bool imuTick = k % imuEvery == 0;
    if (imuTick) {
      targetO = pendO;  // the servo pulse carries the previous command: one 20 ms period of latency
      targetI = pendI;
      const V3 p0 = posAt(t - 2 * rig.dt), p1 = posAt(t - rig.dt), p2 = posAt(t);
      rig.step(poseAt(t), vscale(vadd(vsub(p2, vscale(p1, 2)), p0), 1.0 / (rig.dt * rig.dt * 9.81)));
      if (!locked && t >= tLock) {
        locked = aim.lock(rig.f);
        CHECK(locked);
        const Qd qc = qmul(rig.q, truthCamToBody(g, servoO, servoI));
        const V3 xc = qrot(qc, v3(1, 0, 0)), yc = qrot(qc, v3(0, 1, 0)), zc = qrot(qc, v3(0, 0, 1));
        const double tr = std::tan(aimR * D2R);
        centre = vadd(posAt(t), vscale(vadd(zc, vadd(vscale(xc, tr * std::cos(aimPhi)), vscale(yc, tr * std::sin(aimPhi)))),
                                       sc.distM));
        for (int c = 0; c < 4; ++c)
          corners[c] = vadd(centre, vadd(vscale(xc, (c & 1 ? 0.5 : -0.5) * sc.textWm), vscale(yc, (c & 2 ? 0.5 : -0.5) * sc.textHm)));
      }
      if (locked) aim.update(rig.f, float(rig.dt));
      pendO = aim.outerDeg();
      pendI = aim.innerDeg();
    }
    servoStep(servoO, targetO, movO);
    servoStep(servoI, targetI, movI);
    if (!locked) continue;

    const Qd qc = qmul(poseAt(t), truthCamToBody(g, servoO, servoI));
    const V3 xc = qrot(qc, v3(1, 0, 0)), yc = qrot(qc, v3(0, 1, 0)), zc = qrot(qc, v3(0, 0, 1));
    const V3 cam = posAt(t);
    bool in = true, anyBehind = false;
    double minU = 1e9, maxU = -1e9, minV = 1e9, maxV = -1e9;
    for (const V3& p : corners) {
      const Projection pr = project(p, cam, xc, yc, zc, tanH, tanV);
      if (!pr.ok) {
        anyBehind = true;
        in = false;
        continue;
      }
      in = in && pr.u >= 0 && pr.u <= 1 && pr.v >= 0 && pr.v <= 1;
      minU = std::min(minU, pr.u);
      maxU = std::max(maxU, pr.u);
      minV = std::min(minV, pr.v);
      maxV = std::max(maxV, pr.v);
    }
    const V3 d = vsub(centre, cam);
    const double cz = vdot(d, zc);
    const double ax = cz > 1e-6 ? std::atan(vdot(d, xc) / cz) * R2D : 90, ay = cz > 1e-6 ? std::atan(vdot(d, yc) / cz) * R2D : 90;

    if (mode.vision && imuTick) {
      if (pending && t >= due) {
        if (aim.lockOnImagePoint(tag, capCx, capCy)) ++st.corrections;
        pending = false;
      }
      if (!pending && (lastCap < 0 || (aim.steady() && t - lastCap >= 1.0))) {
        lastCap = t;
        const double vu0 = std::max(0.0, minU), vu1 = std::min(1.0, maxU), vv0 = std::max(0.0, minV), vv1 = std::min(1.0, maxV);
        const double full = (maxU - minU) * (maxV - minV);
        if (!anyBehind && vu1 > vu0 && vv1 > vv0 && full > 0 && (vu1 - vu0) * (vv1 - vv0) >= 0.25 * full) {
          tag = aim.cameraToWorld(rig.f);
          capCx = float(std::min(1.0, std::max(0.0, 0.5 * (vu0 + vu1) + sensor.gauss() * 0.005)));
          capCy = float(std::min(1.0, std::max(0.0, 0.5 * (vv0 + vv1) + sensor.gauss() * 0.005)));
          due = t + 1.2;
          pending = true;
        }
      }
    }

    const double sp = havePrev ? std::hypot(ax - prevAx, ay - prevAy) / dt : 0.0;
    prevAx = ax;
    prevAy = ay;
    havePrev = true;
    st.n += 1;
    st.offsetSum += angleDeg(d, zc);
    if (in) st.inFrame += 1;
    if (in && sp < kBlurDps) st.readable += 1;
    if (cz > 1e-6) st.speed.push_back(float(sp));
  }
}

static double median(std::vector<float>& v) {
  if (v.empty()) return 0;
  std::nth_element(v.begin(), v.begin() + v.size() / 2, v.end());
  return v[v.size() / 2];
}

static void testSimulatedReading() {
  const Scenario scenarios[] = {
      {"uzak 25cm", 0.25, 0.06, 0.03, 8, 4, 6, 3, 0.03, 0.5},
      {"yakin sakin", 0.15, 0.08, 0.04, 12, 3, 4, 2, 0.03, 0.5},
      {"yakin arayis", 0.15, 0.08, 0.04, 15, 8, 12, 6, 0.05, 1.0},
      {"yakin kayma", 0.15, 0.08, 0.04, 12, 4, 6, 3, 0.03, 2.5},
  };
  const PoseCase poses[] = {
      {"masa", tableReadPose()},
      // Forearm across the body to the left, lid (camera) facing forward at a label held up or on a shelf.
      {"karsi", qFromCols(v3(0, 0, -1), v3(0, 1, 0), v3(1, 0, 0))},
  };
  const int runs = 6;
  std::printf("\nSimulated reading, %d x 20 s per cell. kadrajda = whole text block in the frame; okunur = in frame\n"
              "and image motion < %.0f deg/s; sapma = mean angle of the text centre from the image centre;\n"
              "duz. = server corrections applied. Model result (assumed wrist motion, modelled servos), not a measurement.\n",
              runs, kBlurDps);
  std::printf("%-13s %-6s %-19s %8s %7s %7s %8s %5s\n", "senaryo", "durus", "kip", "kadrajda", "okunur", "sapma",
              "med°/s", "duz.");
  for (const Scenario& sc : scenarios) {
    for (const PoseCase& pc : poses) {
      double inF[kModeCount] = {}, offset[kModeCount] = {};
      for (int mi = 0; mi < kModeCount; ++mi) {
        Stats st;
        for (int s = 0; s < runs; ++s) simulate(sc, pc.q0, kModes[mi], 100 + s, st);
        inF[mi] = 100.0 * st.inFrame / st.n;
        offset[mi] = st.offsetSum / st.n;
        std::printf("%-13s %-6s %-19s %7.1f%% %6.1f%% %6.1f° %8.1f %5u\n", sc.name, pc.name, kModes[mi].name,
                    inF[mi], 100.0 * st.readable / st.n, st.offsetSum / st.n, median(st.speed), st.corrections);
      }
      // First design goals (two axes keep the text in frame clearly more often than a fixed camera / the drum)
      // were falsified by this model with the stock 54 deg lens: a fixed camera already kept the block in frame
      // 98-100 % of the time (docs/architecture/COK_EKSENLI_KAMERA.md, "Sonuçlar"). What holds and is protected
      // here: stabilising never makes framing worse, and the server's text centre re-centres the text while the
      // wrist mostly rotates. It does not when the wrist slides: the IMU cannot see translation and one answer per
      // ~1-2 s with 1.2 s latency is too slow for a 0.15-1.6 Hz slide ("yakin kayma"; on-device detection would be).
      CHECK(inF[kDrum] >= inF[kFixed] - 1.0);
      CHECK(inF[kTwo] >= inF[kDrum] - 1.0);
      CHECK(inF[kTwoVision] >= inF[kFixed] - 1.0);
      if (sc.transCm <= 1.0) CHECK(offset[kTwoVision] <= 0.5 * offset[kFixed]);
      // Large rotations at close range: two axes clearly beat the drum alone (seen in this model: +11 / +16 points).
      if (sc.distM <= 0.15 && sc.rollDeg >= 12) {
        CHECK(inF[kTwo] >= inF[kDrum] + 5.0);
        CHECK(inF[kTwoVision] >= 95.0);
      }
    }
  }
}

// Where do two axes change whether the text is in the frame at all? Sweep the blind aim error, for the stock lens
// at 15 cm and a narrower 35 deg lens at 25 cm (about the same pixels per centimetre of text: ~105 vs ~101 px/cm at
// 1600 px wide), calm wrist. Hypothesis stated before the first run: at 30 deg aim error two axes with the text
// centre beat the fixed camera by at least 10 points with either lens.
static void testAimErrorSweep() {
  struct Lens {
    const char* name;
    double distM, hfovDeg;
  };
  const Lens lenses[] = {{"stok 54° @15cm", 0.15, 54}, {"dar 35° @25cm", 0.25, 35}};
  const int modes[] = {kFixed, kDrumVision, kTwoVision};
  const int runs = 6;
  std::printf("\nAim error sweep (calm wrist, text 8 x 4 cm, %d x 20 s): kadrajda %%\n", runs);
  std::printf("%-16s %6s %8s %15s %16s\n", "lens", "hata", "sabit", "tambur+goruntu", "2 eksen+goruntu");
  for (const Lens& L : lenses) {
    for (double err : {10.0, 20.0, 30.0}) {
      const Scenario sc{"tarama", L.distM, 0.08, 0.04, err, 3, 4, 2, 0.03, 0.5, L.hfovDeg};
      double inF[3] = {};
      for (int i = 0; i < 3; ++i) {
        Stats st;
        for (int s = 0; s < runs; ++s) simulate(sc, tableReadPose(), kModes[modes[i]], 300 + s, st);
        inF[i] = 100.0 * st.inFrame / st.n;
      }
      std::printf("%-16s %5.0f° %7.1f%% %14.1f%% %15.1f%%\n", L.name, err, inF[0], inF[1], inF[2]);
      CHECK(inF[2] >= inF[0] - 1.0);
      if (err >= 30) CHECK(inF[2] >= inF[0] + 10.0);
    }
  }
}

int main() {
  testInnerAxisMatchesCameraMount();
  testOuterAxisCarriesInnerAxis();
  testSolveRoundTrip();
  testSolveClampsAtLimits();
  testSolveWithFewerAxes();
  testSolveRejectsBadDirections();
  testHoldsAgainstForearmRoll();
  testHoldsAgainstElbowTilt();
  testHoldsAgainstCombinedMotion();
  testSlewLimitAndSteady();
  testImagePointUsesCapturePose();
  testMirroredPictureTurnsAway();
  testNotReadyAndUnlock();
  testOutOfReachIsReported();
  testSimulatedReading();
  testAimErrorSweep();
  std::printf("gimbal_aim_test: %u checks passed\n", checks);
  return 0;
}
