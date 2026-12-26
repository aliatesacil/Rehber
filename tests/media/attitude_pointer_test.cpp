// Attitude filter (gyro + accelerometer, no magnetometer), camera mount / floor projection and the
// haptic pointer for the glass-shard scan (docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md).
// Truth is simulated in double precision; the filter gets float samples at 50 Hz with gyro bias and
// noise from a deterministic RNG. Measured numbers are printed at the end.
#include "../../firmware/sensors/AttitudeFilter.h"
#include "../../firmware/sensors/CameraMount.h"
#include "../../firmware/haptics/HapticPointer.h"
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <initializer_list>

using namespace rehber::sensors;
using namespace rehber::haptics;

static unsigned checks = 0;
#define CHECK(v)                                                     \
  do {                                                               \
    ++checks;                                                        \
    if (!(v)) {                                                      \
      std::fprintf(stderr, "attitude_pointer_test line %d: %s\n", __LINE__, #v); \
      assert(v);                                                     \
    }                                                                \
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
static V3 vscale(V3 a, double s) { return v3(a.x * s, a.y * s, a.z * s); }
static double vdot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static double vnorm(V3 a) { return std::sqrt(vdot(a, a)); }
static V3 vunit(V3 a) { return vscale(a, 1.0 / vnorm(a)); }
static Vec3f tof(V3 a) { return Vec3f{float(a.x), float(a.y), float(a.z)}; }
static V3 tod(Vec3f a) { return v3(a.x, a.y, a.z); }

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
static double wrap(double d) {
  while (d > 180) d -= 360;
  while (d <= -180) d += 360;
  return d;
}
static double azOfWorld(V3 w) { return wrap(std::atan2(-w.y, w.x) * R2D); }
static double angleDeg(V3 a, V3 b) {
  double c = vdot(vunit(a), vunit(b));
  c = c > 1 ? 1 : (c < -1 ? -1 : c);
  return std::acos(c) * R2D;
}

// A wrist with an IMU: truth attitude q (body -> world) and the filter fed from it.
struct Rig {
  AttitudeFilter f;
  Qd q;
  V3 biasDps;
  double gyroNoiseDps = 0.08, accNoiseMg = 5.0, dt = 0.02;
  Rng rng;
  explicit Rig(uint64_t seed) : rng(seed) {}

  Vec3f accOf(Qd qn, V3 linG) {
    const V3 a = qrot(qconj(qn), v3(linG.x, linG.y, linG.z + 1.0));
    return Vec3f{float(a.x * 1000 + rng.gauss() * accNoiseMg), float(a.y * 1000 + rng.gauss() * accNoiseMg),
                 float(a.z * 1000 + rng.gauss() * accNoiseMg)};
  }
  // Moves the truth to qn over one sample period (rate held constant over the step) and feeds the filter.
  void step(Qd qn, V3 linG = V3{}) {
    const V3 w = vscale(rotvec(qmul(qconj(q), qn)), R2D / dt);
    const Vec3f g{float(w.x + biasDps.x + rng.gauss() * gyroNoiseDps),
                  float(w.y + biasDps.y + rng.gauss() * gyroNoiseDps),
                  float(w.z + biasDps.z + rng.gauss() * gyroNoiseDps)};
    f.update(accOf(qn, linG), g, float(dt));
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
  double tiltErrDeg() const {
    const V3 upTrue = qrot(qconj(q), v3(0, 0, 1));
    const V3 upEst = tod(f.bodyToWorld().transposed() * Vec3f{0, 0, 1});
    return angleDeg(upTrue, upEst);
  }
  double azTrue(V3 axisBody) const { return azOfWorld(qrot(q, axisBody)); }
  double elTrue(V3 axisBody) const { return std::asin(vunit(qrot(q, axisBody)).z) * R2D; }
};

// Minimum-jerk profile 0 -> 1 over u in [0, 1].
static double minJerk(double u) {
  u = u < 0 ? 0 : (u > 1 ? 1 : u);
  return u * u * u * (10 - 15 * u + 6 * u * u);
}

// ---------------------------------------------------------------- math basics
static void testMatrices() {
  const Mat3f i = Mat3f::identity();
  const Vec3f v{1, -2, 3};
  const Vec3f w = i * v;
  CHECK(w.x == 1 && w.y == -2 && w.z == 3);
  Mat3f a;
  float k = 1;
  for (auto& row : a.m)
    for (float& e : row) e = k++;
  const Mat3f t = a.transposed();
  CHECK(t.m[0][1] == a.m[1][0] && t.m[2][0] == a.m[0][2]);
  const Mat3f p = a * i;
  for (int r = 0; r < 3; ++r)
    for (int c = 0; c < 3; ++c) CHECK(p.m[r][c] == a.m[r][c]);
  const Mat3f aa = a * a;  // [[30,36,42],[66,81,96],[102,126,150]]
  CHECK(aa.m[0][0] == 30 && aa.m[1][1] == 81 && aa.m[2][2] == 150 && aa.m[2][0] == 102);
  const Vec3f av = a * v;  // (1-4+9, 4-10+18, 7-16+27)
  CHECK(av.x == 6 && av.y == 12 && av.z == 18);
}

// ---------------------------------------------------------------- tilt
static double gTiltStill = 0, gTiltJumpS = 0, gTiltDisturbedS = 0;

static void testTiltConvergence() {
  // (a) arbitrary orientations, locked from a noisy first sample, then 2 s still.
  Rng r(11);
  for (int n = 0; n < 300; ++n) {
    Rig g(100 + n);
    g.biasDps = v3(r.uni(-2, 2), r.uni(-2, 2), r.uni(-2, 2));
    g.start(qrandom(r));
    CHECK(g.f.ready());
    g.hold(2.0);
    const double e = g.tiltErrDeg();
    gTiltStill = std::fmax(gTiltStill, e);
    CHECK(e <= 0.5);
    for (V3 ax : {v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)})
      CHECK(std::fabs(g.f.elevationDeg(tof(ax)) - g.elTrue(ax)) <= 0.5);
  }
  // (b) locked at a wrong attitude (up vectors up to 170 deg apart), then still at the true one.
  for (int n = 0; n < 200; ++n) {
    Rig g(900 + n);
    Qd a = qrandom(r), b = qrandom(r);
    while (angleDeg(qrot(qconj(a), v3(0, 0, 1)), qrot(qconj(b), v3(0, 0, 1))) > 170) b = qrandom(r);
    g.q = a;
    g.f.update(g.accOf(a, V3{}), Vec3f{}, 0.02f);
    g.q = b;
    double t = 0;
    while (g.tiltErrDeg() > 1.0 && t < 20) {
      g.step(b);
      t += g.dt;
    }
    gTiltJumpS = std::fmax(gTiltJumpS, t);
    CHECK(t <= 10.0);
  }
  // (c) first sample taken while the arm accelerates (0.3 g sideways, ~17 deg of false tilt).
  for (int n = 0; n < 50; ++n) {
    Rig g(1300 + n);
    const Qd q0 = qmul(qz(r.uni(-180, 180)), qmul(qy(r.uni(-60, 60)), qx(r.uni(-90, 90))));
    const double th = r.uni(0, 2 * kPi);
    g.q = q0;
    g.f.update(g.accOf(q0, v3(0.3 * std::cos(th), 0.3 * std::sin(th), 0)), Vec3f{}, 0.02f);
    CHECK(g.tiltErrDeg() > 10);
    double t = 0;
    while (g.tiltErrDeg() > 1.0 && t < 20) {
      g.step(q0);
      t += g.dt;
    }
    gTiltDisturbedS = std::fmax(gTiltDisturbedS, t);
    CHECK(t <= 1.5);
  }
  // Not ready until a sample near 1 g arrives; non-finite samples are ignored.
  AttitudeFilter f;
  CHECK(!f.ready());
  f.update(Vec3f{0, 0, 2500}, Vec3f{}, 0.02f);
  CHECK(!f.ready());
  f.update(Vec3f{NAN, 0, 1000}, Vec3f{}, 0.02f);
  CHECK(!f.ready());
  f.update(Vec3f{0, 0, 1000}, Vec3f{}, 0.02f);
  CHECK(f.ready());
  f.update(Vec3f{0, 0, 1000}, Vec3f{INFINITY, 0, 0}, 0.02f);
  f.update(Vec3f{0, 0, 1000}, Vec3f{10, 0, 0}, NAN);
  f.update(Vec3f{0, 0, 1000}, Vec3f{10, 0, 0}, -1.0f);
  const Mat3f m = f.bodyToWorld();
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j) CHECK(std::isfinite(m.m[i][j]) && std::fabs(m.m[i][j] - (i == j)) < 1e-5f);
}

// ---------------------------------------------------------------- yaw
static double gYawErr = 0;

static void testYawTurn() {
  int runs = 0;
  for (double roll : {-90.0, -45.0, 0.0, 30.0, 90.0, 180.0})
    for (double pitch : {-60.0, -30.0, 0.0, 30.0, 60.0})
      for (double turn : {90.0, -90.0})
        for (double dur : {0.6, 1.5, 3.0}) {
          Rig g(uint64_t(7000 + runs++));
          g.biasDps = v3(0.8, -0.5, 1.2);
          const Qd q0 = qmul(qz(37), qmul(qy(pitch), qx(roll)));  // forearm = body x, pitch > 0 = down
          g.start(q0);
          g.hold(2.0);
          const V3 fore = v3(1, 0, 0);
          g.f.zeroHeading(tof(fore));
          CHECK(std::fabs(g.f.azimuthDeg(tof(fore))) < 1e-3);
          const int n = int(dur / g.dt + 0.5);
          for (int i = 1; i <= n; ++i) g.step(qmul(qz(-turn * minJerk(double(i) / n)), q0));  // -Z = clockwise
          g.hold(0.5);
          const double err = std::fabs(wrap(g.f.azimuthDeg(tof(fore)) - turn));
          gYawErr = std::fmax(gYawErr, err);
          CHECK(err <= 3.0);
          CHECK(std::fabs(g.f.elevationDeg(tof(fore)) - (-pitch)) <= 1.0);
        }
}

// ---------------------------------------------------------------- gyro bias
static double gDriftLearned = 0, gDriftUnlearned = 0, gBiasErr = 0, gZroErr = 0, gRelearnErr = 0;

// Slow scanning motion of the forearm (yaw sweeps, pitch toward the floor, wrist roll) for 20 s after
// 2 s still. The IMU sits on the forearm at an arbitrary mounting rotation. Returns max heading error.
static double biasRun(uint64_t seed, bool learn, double* biasErr) {
  Rng r(seed);
  Rig g(seed + 1);
  g.biasDps = v3(1.5, 1.5, 1.5);
  if (!learn) {
    AttitudeFilter::Config c;
    c.stillHoldS = 1e6f;  // never still: no bias learning (reference)
    g.f.setConfig(c);
  }
  const Qd mount = qrandom(r);                    // body -> forearm frame
  const V3 fore = qrot(qconj(mount), v3(1, 0, 0));  // forearm axis in body coordinates
  const double yaw0 = r.uni(-180, 180), ph1 = r.uni(0, 6), ph2 = r.uni(0, 6), ph3 = r.uni(0, 6);
  auto pose = [&](double t) {
    const double yaw = 50 * std::sin(2 * kPi * t / 6.0) + 20 * std::sin(2 * kPi * t / 2.3 + ph1);
    const double pitch = 30 + 15 * std::sin(2 * kPi * t / 4.1 + ph2);
    const double roll = 20 * std::sin(2 * kPi * t / 3.3 + ph3);
    return qmul(qmul(qz(yaw0 - yaw), qmul(qy(pitch), qx(roll))), mount);
  };
  g.start(pose(0));
  g.hold(2.0);
  if (learn) CHECK(g.f.still() && g.f.biasLearned());
  if (biasErr) *biasErr = vnorm(vadd(tod(g.f.gyroBiasDps()), vscale(g.biasDps, -1)));
  g.f.zeroHeading(tof(fore));
  const double az0 = g.azTrue(fore);
  double worst = 0;
  for (int i = 1; i <= int(20.0 / g.dt + 0.5); ++i) {
    const double t = i * g.dt;
    g.step(pose(t), v3(0.03 * std::sin(7.1 * t), 0.03 * std::sin(5.3 * t + 1), 0.02 * std::sin(3.7 * t)));
    if (learn) CHECK(!g.f.still() || t < 0.1);
    worst = std::fmax(worst, std::fabs(wrap(g.f.azimuthDeg(tof(fore)) - wrap(g.azTrue(fore) - az0))));
  }
  return worst;
}

static void testBiasLearning() {
  for (uint64_t s = 1; s <= 12; ++s) {
    double be = 0;
    const double d = biasRun(s * 31, true, &be);
    gDriftLearned = std::fmax(gDriftLearned, d);
    gBiasErr = std::fmax(gBiasErr, be);
    CHECK(d <= 4.0);
    CHECK(be <= 0.1);
    gDriftUnlearned = std::fmax(gDriftUnlearned, biasRun(s * 31, false, nullptr));
  }
  CHECK(gDriftUnlearned > 10.0);  // the test would catch an unlearned bias

  // A zero-rate offset larger than stillGyroDps (MPU6050: up to +-20 deg/s) is still learned.
  {
    Rig g(77);
    g.biasDps = v3(12, -8, 5);
    g.start(qmul(qy(20), qx(-30)));
    g.hold(0.3);
    CHECK(!g.f.still());  // not before stillHoldS
    g.hold(2.0);
    CHECK(g.f.still());
    gZroErr = vnorm(vadd(tod(g.f.gyroBiasDps()), vscale(g.biasDps, -1)));
    CHECK(gZroErr <= 0.1);
  }
  // Motion clears still(); a still period after motion sets it again only after stillHoldS.
  {
    Rig g(78);
    g.start(Qd{});
    g.hold(1.0);
    CHECK(g.f.still());
    for (int i = 1; i <= 25; ++i) g.step(qz(-i * 0.4));  // 20 deg/s
    CHECK(!g.f.still());
    g.hold(0.3);
    CHECK(!g.f.still());
    g.hold(0.2);
    CHECK(g.f.still());
    // Linear acceleration (|a| off 1 g by 60 mg) is not still either.
    g.step(g.q, v3(0, 0, 0.06));
    CHECK(!g.f.still());
  }
  // Self-healing: a first bias learned during a slow steady turn (8 deg/s about the vertical) is wrong
  // by 8 deg/s, so still() can never match it; 4 s steady on a table replaces it.
  {
    Rig g(80);
    g.biasDps = v3(1.0, -2.0, 0.5);
    const Qd q0 = qmul(qy(25), qx(10));
    g.start(q0);
    for (int i = 1; i <= 40; ++i) g.step(qmul(qz(-8.0 * g.dt * i), q0));
    CHECK(g.f.biasLearned());
    CHECK(vnorm(vadd(tod(g.f.gyroBiasDps()), vscale(g.biasDps, -1))) > 6.0);  // learned the turn
    g.hold(3.0);
    CHECK(!g.f.still());
    g.hold(1.2);
    CHECK(g.f.still());
    gRelearnErr = vnorm(vadd(tod(g.f.gyroBiasDps()), vscale(g.biasDps, -1)));
    CHECK(gRelearnErr <= 0.05);
    // ... but a slow sweep (10 deg/s with +-2 deg/s wobble) for 8 s is never taken as a bias.
    const Vec3f before = g.f.gyroBiasDps();
    const Qd q1 = g.q;
    double yaw = 0;
    for (int i = 1; i <= 400; ++i) {
      yaw += (10 + 2 * std::sin(2 * kPi * i * g.dt)) * g.dt;
      g.step(qmul(qz(-yaw), q1));
    }
    CHECK(!g.f.still());
    CHECK(vnorm(vadd(tod(g.f.gyroBiasDps()), vscale(tod(before), -1))) < 1e-6);
  }
  // reset() forgets the bias.
  {
    Rig g(79);
    g.biasDps = v3(1, 1, 1);
    g.start(Qd{});
    g.hold(1.0);
    CHECK(g.f.biasLearned());
    g.f.reset();
    CHECK(!g.f.biasLearned() && !g.f.ready() && g.f.gyroBiasDps().x == 0);
  }
}

// ---------------------------------------------------------------- walking
static double gWalkTilt = 0, gWalkRawTilt = 0;

static void testWalking() {
  for (uint64_t s = 1; s <= 6; ++s) {
    Rng r(s * 101);
    Rig g(s * 103);
    g.biasDps = v3(0.7, -1.1, 0.4);
    const double yaw0 = r.uni(-180, 180), roll0 = r.uni(-40, 40), pitch0 = r.uni(-10, 50);
    auto pose = [&](double t) {  // arm swing with the stride (1 Hz) on top of the held posture
      return qmul(qz(yaw0 + 5 * std::sin(2 * kPi * t)),
                  qmul(qy(pitch0 + 8 * std::sin(2 * kPi * t + 0.4)), qx(roll0 + 4 * std::sin(2 * kPi * t))));
    };
    g.start(pose(0));
    g.hold(2.0);
    const double h0 = yaw0;
    for (int i = 1; i <= int(20.0 / g.dt + 0.5); ++i) {
      const double t = i * g.dt;
      // World linear acceleration [g]: vertical bounce 0.3 g at the step rate (2 Hz), fore-aft 0.15 g,
      // sideways sway 0.08 g at the stride rate, heel-strike spikes every 0.5 s, plus jitter.
      const double hr = h0 * D2R;
      const double fwd = 0.15 * std::sin(4 * kPi * t + 0.7), side = 0.08 * std::sin(2 * kPi * t + 0.3);
      V3 lin = v3(fwd * std::cos(hr) - side * std::sin(hr), fwd * std::sin(hr) + side * std::cos(hr),
                  0.3 * std::sin(4 * kPi * t));
      if (i % 25 == 0) lin = vadd(lin, v3(r.uni(-0.3, 0.3), r.uni(-0.3, 0.3), 0.3));
      lin = vadd(lin, v3(r.gauss() * 0.03, r.gauss() * 0.03, r.gauss() * 0.03));
      const Qd qn = pose(t);
      g.step(qn, lin);
      gWalkTilt = std::fmax(gWalkTilt, g.tiltErrDeg());
      const V3 a = qrot(qconj(qn), v3(lin.x, lin.y, lin.z + 1));  // what an accelerometer-only tilt sees
      gWalkRawTilt = std::fmax(gWalkRawTilt, angleDeg(a, qrot(qconj(qn), v3(0, 0, 1))));
    }
  }
  CHECK(gWalkTilt <= 3.0);
}

// ---------------------------------------------------------------- azimuth / elevation / zeroHeading
static void testAxes() {
  // Level, then turn right (clockwise seen from above) by 30 deg.
  AttitudeFilter f;
  f.update(Vec3f{0, 0, 1000}, Vec3f{}, 0.02f);
  const Vec3f X{1, 0, 0}, Y{0, 1, 0}, Z{0, 0, 1};
  CHECK(std::fabs(f.azimuthDeg(X)) < 1e-4f && std::fabs(f.azimuthDeg(Y) + 90) < 1e-4f);
  CHECK(std::fabs(f.elevationDeg(Z) - 90) < 1e-3f && f.azimuthDeg(Z) == 0.0f);
  CHECK(std::fabs(f.elevationDeg(Vec3f{0, 0, -1}) + 90) < 1e-3f);
  for (int i = 0; i < 50; ++i) f.update(Vec3f{0, 0, 1000}, Vec3f{0, 0, -30}, 0.02f);
  CHECK(std::fabs(f.azimuthDeg(X) - 30) < 0.05f);
  CHECK(std::fabs(f.azimuthDeg(Y) + 60) < 0.05f);
  CHECK(std::fabs(f.azimuthDeg(Vec3f{-1, 0, 0}) + 150) < 0.05f);
  CHECK(std::fabs(f.elevationDeg(X)) < 0.05f);
  // Body x pointing back exactly: azimuth 180, never -180.
  for (int i = 0; i < 50; ++i) f.update(Vec3f{0, 0, 1000}, Vec3f{0, 0, -150}, 0.02f);
  const float back = f.azimuthDeg(X);
  CHECK(std::fabs(std::fabs(back) - 180) < 0.05f && back > -180.0f && back <= 180.0f);
  // Body x tilted 30 deg up: the accelerometer reads +sin(30) g on x (specific force points up).
  AttitudeFilter u;
  u.update(Vec3f{500, 0, 866.03f}, Vec3f{}, 0.02f);
  CHECK(std::fabs(u.elevationDeg(X) - 30) < 0.01f && std::fabs(u.azimuthDeg(X)) < 0.01f);
  // Arm hanging (body x straight down, reading -1 g): azimuth 0.
  AttitudeFilter h;
  h.update(Vec3f{-1000, 0, 0}, Vec3f{}, 0.02f);
  CHECK(std::fabs(h.elevationDeg(X) + 90) < 0.01f && h.azimuthDeg(X) == 0.0f);

  // zeroHeading at random attitudes: the chosen axis goes to 0, elevations stay, all azimuths shift alike.
  Rng r(5);
  for (int n = 0; n < 200; ++n) {
    Rig g(4000 + n);
    g.start(qrandom(r));
    g.hold(0.2);
    const Vec3f ax = tof(vunit(v3(r.gauss(), r.gauss(), r.gauss())));
    const Vec3f other = tof(vunit(v3(r.gauss(), r.gauss(), r.gauss())));
    if (std::fabs(g.f.elevationDeg(ax)) > 80 || std::fabs(g.f.elevationDeg(other)) > 80) continue;
    const float az = g.f.azimuthDeg(ax), azO = g.f.azimuthDeg(other);
    const float el = g.f.elevationDeg(ax), elO = g.f.elevationDeg(other);
    g.f.zeroHeading(ax);
    CHECK(std::fabs(g.f.azimuthDeg(ax)) < 0.01f);
    CHECK(std::fabs(g.f.elevationDeg(ax) - el) < 0.01f && std::fabs(g.f.elevationDeg(other) - elO) < 0.01f);
    CHECK(std::fabs(wrap(double(g.f.azimuthDeg(other)) - (azO - az))) < 0.02);
  }
  // A vertical axis leaves the heading alone.
  AttitudeFilter v;
  v.update(Vec3f{0, 0, 1000}, Vec3f{}, 0.02f);
  for (int i = 0; i < 10; ++i) v.update(Vec3f{0, 0, 1000}, Vec3f{0, 0, -100}, 0.02f);
  const float before = v.azimuthDeg(X);
  v.zeroHeading(Z);
  CHECK(std::fabs(v.azimuthDeg(X) - before) < 1e-4f);
}

// ---------------------------------------------------------------- camera mount
static bool orthonormal(const Mat3f& m, float tol) {
  const Mat3f p = m.transposed() * m;
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j)
      if (std::fabs(p.m[i][j] - (i == j ? 1.0f : 0.0f)) > tol) return false;
  const float det = m.m[0][0] * (m.m[1][1] * m.m[2][2] - m.m[1][2] * m.m[2][1]) -
                    m.m[0][1] * (m.m[1][0] * m.m[2][2] - m.m[1][2] * m.m[2][0]) +
                    m.m[0][2] * (m.m[1][0] * m.m[2][1] - m.m[1][1] * m.m[2][0]);
  return std::fabs(det - 1.0f) < tol;
}
static Vec3f col(const Mat3f& m, int j) { return Vec3f{m.m[0][j], m.m[1][j], m.m[2][j]}; }
static bool near3(Vec3f a, Vec3f b, float tol) {
  return std::fabs(a.x - b.x) <= tol && std::fabs(a.y - b.y) <= tol && std::fabs(a.z - b.z) <= tol;
}

static void testCameraMount() {
  CameraMountConfig def;
  CameraMountConfig odd;
  odd.opticalAxis = Vec3f{0, -2, 0.4f};
  odd.imageRight = Vec3f{1, 0.3f, 0.1f};  // not perpendicular: Gram-Schmidt
  odd.drumAxis = Vec3f{0.3f, 1, 0};
  CameraMountConfig bad;
  bad.opticalAxis = Vec3f{0, 0, 0};
  bad.imageRight = Vec3f{0, 0, 5};  // parallel to the fallback optical axis
  bad.drumAxis = Vec3f{0, 0, 0};
  for (const CameraMountConfig* c : {&def, &odd, &bad})
    for (float drum = -180; drum <= 180; drum += 15) {
      const Mat3f m = cameraToBody(*c, drum);
      CHECK(orthonormal(m, 1e-5f));
    }
  // Drum 0: columns are the configured axes.
  const Mat3f m0 = cameraToBody(def, 0);
  CHECK(near3(col(m0, 0), Vec3f{1, 0, 0}, 1e-6f) && near3(col(m0, 1), Vec3f{0, 1, 0}, 1e-6f) &&
        near3(col(m0, 2), Vec3f{0, 0, 1}, 1e-6f));
  const Mat3f mo = cameraToBody(odd, 0);
  const Vec3f oz = tof(vunit(tod(odd.opticalAxis)));
  CHECK(near3(col(mo, 2), oz, 1e-5f));
  {
    const V3 zr = tod(oz), xr = tod(odd.imageRight);
    const V3 xe = vunit(vadd(xr, vscale(zr, -vdot(xr, zr))));  // imageRight made perpendicular
    CHECK(near3(col(mo, 0), tof(xe), 1e-5f));
  }
  // Drum sign: +90 deg about body +x turns the optical axis from +z to -y (right-hand rule).
  const Mat3f m90 = cameraToBody(def, 90);
  CHECK(near3(col(m90, 2), Vec3f{0, -1, 0}, 1e-6f) && near3(col(m90, 0), Vec3f{1, 0, 0}, 1e-6f));
  CHECK(near3(col(m90, 1), Vec3f{0, 0, 1}, 1e-6f));  // image down = body +z
  const Mat3f mm90 = cameraToBody(def, -90);
  CHECK(near3(col(mm90, 2), Vec3f{0, 1, 0}, 1e-6f));
  // Drum rotation about a general axis: the optical axis turns by the drum angle about that axis.
  for (float drum : {-60.0f, 25.0f, 110.0f}) {
    const Mat3f a = cameraToBody(odd, 0), b = cameraToBody(odd, drum);
    const V3 k = vunit(tod(odd.drumAxis));
    const V3 za = tod(col(a, 2)), zb = tod(col(b, 2));
    const V3 exp = qrot(qaxis(k, drum), za);
    CHECK(near3(tof(exp), tof(zb), 1e-5f));
  }
  // cameraToWorld = bodyToWorld * cameraToBody.
  AttitudeFilter f;
  f.update(Vec3f{-300, 400, 866}, Vec3f{}, 0.02f);
  for (int i = 0; i < 20; ++i) f.update(Vec3f{-300, 400, 866}, Vec3f{3, -10, 20}, 0.02f);
  const Mat3f cw = cameraToWorld(f, odd, 40), ref = f.bodyToWorld() * cameraToBody(odd, 40);
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j) CHECK(std::fabs(cw.m[i][j] - ref.m[i][j]) < 1e-6f);
  CHECK(orthonormal(cw, 1e-5f));
}

// ---------------------------------------------------------------- floor projection
// Camera looking along azimuth az (deg, clockwise) and down by `down` deg, rolled by `roll` about the
// optical axis: columns x (image right), y (image down), z (optical axis) in world coordinates.
static Qd camQuat(double az, double down, double roll) {
  // Camera frame -> "level forward" frame: z -> world X, x -> world -Y, y -> world -Z.
  const Qd base = qmul(qz(-90), qx(-90));  // maps cam z(0,0,1) to (1,0,0) and cam x to (0,-1,0)
  return qmul(qz(-az), qmul(qy(down), qmul(base, qaxis(v3(0, 0, 1), roll))));
}
static Mat3f matOf(Qd q) {
  Mat3f m;
  for (int j = 0; j < 3; ++j) {
    const V3 c = qrot(q, v3(j == 0, j == 1, j == 2));
    m.m[0][j] = float(c.x);
    m.m[1][j] = float(c.y);
    m.m[2][j] = float(c.z);
  }
  return m;
}
static double gRoundAz = 0, gRoundDist = 0;
static int gRoundN = 0;

static void testFloorPoint() {
  const Qd base = qmul(qz(-90), qx(-90));
  CHECK(near3(tof(qrot(base, v3(0, 0, 1))), Vec3f{1, 0, 0}, 1e-6f));
  CHECK(near3(tof(qrot(base, v3(1, 0, 0))), Vec3f{0, -1, 0}, 1e-6f));
  CHECK(near3(tof(qrot(base, v3(0, 1, 0))), Vec3f{0, 0, -1}, 1e-6f));

  const float hf = 54, vf = 41;
  float az = -1, d = -1;
  // 100 cm high, 45 deg down, straight ahead: the image centre is 100 cm ahead at azimuth 0.
  const Mat3f r45 = matOf(camQuat(0, 45, 0));
  CHECK(floorPoint(r45, 0.5f, 0.5f, hf, vf, 100, &az, &d));
  CHECK(std::fabs(az) < 0.01f && std::fabs(d - 100) < 0.05f);
  // Image right -> positive azimuth (right of forward), left -> negative.
  CHECK(floorPoint(r45, 0.9f, 0.5f, hf, vf, 100, &az, &d));
  const double tx = std::tan(27 * D2R), c45 = std::cos(45 * D2R);
  CHECK(az > 0 && std::fabs(az - std::atan2(0.8 * tx, c45) * R2D) < 0.01);
  CHECK(std::fabs(d - 100.0 / c45 * std::hypot(c45, 0.8 * tx)) < 0.05);
  CHECK(floorPoint(r45, 0.1f, 0.5f, hf, vf, 100, &az, &d) && az < 0);
  // Image bottom is nearer, top is farther.
  CHECK(floorPoint(r45, 0.5f, 0.9f, hf, vf, 100, &az, &d) && d < 100 && std::fabs(az) < 0.01f);
  CHECK(floorPoint(r45, 0.5f, 0.1f, hf, vf, 100, &az, &d) && d > 100);
  // Looking at clock 3 (azimuth +90).
  CHECK(floorPoint(matOf(camQuat(90, 45, 0)), 0.5f, 0.5f, hf, vf, 100, &az, &d));
  CHECK(std::fabs(az - 90) < 0.01f && std::fabs(d - 100) < 0.05f);
  // Straight down: the point under the camera.
  CHECK(floorPoint(matOf(camQuat(0, 90, 0)), 0.5f, 0.5f, hf, vf, 100, &az, &d) && d < 0.01f);
  // At or above the horizon: false, distance 0, azimuth of the ray.
  CHECK(!floorPoint(matOf(camQuat(30, -10, 0)), 0.5f, 0.5f, hf, vf, 100, &az, &d));
  CHECK(d == 0 && std::fabs(az - 30) < 0.01f);
  CHECK(!floorPoint(matOf(camQuat(-120, 0, 0)), 0.5f, 0.5f, hf, vf, 100, &az, &d) && std::fabs(az + 120) < 0.01f);
  CHECK(!floorPoint(matOf(camQuat(0, std::asin(0.01) * R2D, 0)), 0.5f, 0.5f, hf, vf, 100, &az, &d));
  CHECK(floorPoint(matOf(camQuat(0, std::asin(0.03) * R2D, 0)), 0.5f, 0.5f, hf, vf, 100, &az, &d) && d > 3000);
  CHECK(!floorPoint(r45, 0.5f, 0.5f, hf, vf, 0, &az, &d) && d == 0);
  CHECK(floorPoint(r45, 0.5f, 0.5f, hf, vf, 100, nullptr, nullptr));

  // Round trip: floor points -> image (inverse model) -> floorPoint.
  Rng r(17);
  for (int pose = 0; pose < 300; ++pose) {
    const double camAz = r.uni(-180, 180);
    const Qd q = camQuat(camAz, r.uni(20, 85), r.uni(-25, 25));
    const Mat3f m = matOf(q);
    const double h = r.uni(50, 150);
    const double fovH = r.uni(50, 70), fovV = fovH * 0.76;
    for (int k = 0; k < 40; ++k) {  // floor points around the view direction (most land in the image)
      const double paz = wrap(camAz + r.uni(-60, 60)), pd = r.uni(5, 400);
      const V3 p = v3(pd * std::cos(paz * D2R), -pd * std::sin(paz * D2R), -h);  // relative to the camera
      const V3 c = qrot(qconj(q), p);
      if (c.z <= 0) continue;
      const double cx = 0.5 + c.x / c.z / (2 * std::tan(fovH / 2 * D2R));
      const double cy = 0.5 + c.y / c.z / (2 * std::tan(fovV / 2 * D2R));
      if (cx < 0 || cx > 1 || cy < 0 || cy > 1) continue;
      if (-h / c.z > -0.1) continue;  // grazing rays: kept out of the accuracy figure
      CHECK(floorPoint(m, float(cx), float(cy), float(fovH), float(fovV), float(h), &az, &d));
      const double ea = std::fabs(wrap(az - paz)), ed = std::fabs(d - pd) / pd;
      if (pd > 20) gRoundAz = std::fmax(gRoundAz, ea);
      gRoundDist = std::fmax(gRoundDist, ed);
      CHECK(pd <= 20 ? std::fabs(d - pd) < 0.1 : (ea < 0.05 && ed < 2e-3));
      ++gRoundN;
    }
  }
  CHECK(gRoundN > 2000);
}

// ---------------------------------------------------------------- haptic pointer
struct Ev {
  uint32_t t;
  float az;
  Tap tap;
  int8_t target;
};
struct Rec {
  Ev ev[8192];
  int n = 0;
  int count(Tap t) const {
    int c = 0;
    for (int i = 0; i < n; ++i) c += ev[i].tap == t;
    return c;
  }
  int taps() const {
    int c = 0;
    for (int i = 0; i < n; ++i) c += ev[i].tap != Tap::None;
    return c;
  }
};
static uint32_t gWorstGap = 0xFFFFFFFFu;

// Every pair of consecutive taps respects minGap (minGap + 60 ms after a DoubleClick).
static void checkGaps(const Rec& r, const HapticPointer::Config& c) {
  int last = -1;
  for (int i = 0; i < r.n; ++i) {
    if (r.ev[i].tap == Tap::None) continue;
    if (last >= 0) {
      const uint32_t gap = r.ev[i].t - r.ev[last].t;
      const uint32_t need = c.minGapMs + (r.ev[last].tap == Tap::DoubleClick ? HapticPointer::kDoubleSpanMs : 0);
      CHECK(gap >= need);
      if (gap < gWorstGap) gWorstGap = gap;
    }
    last = i;
  }
}

template <typename F>
static void drive(HapticPointer& p, Rec& rec, uint32_t& now, uint32_t ms, uint32_t stepMs, F azAt) {
  const uint32_t t0 = now;
  for (uint32_t e = 0; e < ms; e += stepMs) {
    now = t0 + e;
    const float az = float(azAt(double(e) / 1000.0));
    const PointerCue c = p.update(az, now);
    if (rec.n < 8192) rec.ev[rec.n++] = Ev{now, az, c.tap, c.target};
  }
  now = t0 + ms;
}
// Constant-rate sweep from a to b (degrees, may run past 180).
static void sweep(HapticPointer& p, Rec& rec, uint32_t& now, double a, double b, double dps, uint32_t stepMs) {
  const double ms = std::fabs(b - a) / dps * 1000.0;
  drive(p, rec, now, uint32_t(ms) + stepMs, stepMs, [&](double t) {
    const double u = std::fmin(t * 1000.0 / ms, 1.0);
    return wrap(a + (b - a) * u);
  });
}

static void testPointerDetents() {
  const HapticPointer::Config cfg;
  // -90 -> +90 at 60 deg/s, 20 ms updates: edges -75, -45, -15, 15, 45, 75; one Tick each, 3 deg past it.
  for (int dir : {1, -1})
    for (uint32_t stepMs : {10u, 20u}) {
      HapticPointer p;
      Rec rec;
      uint32_t now = 5000;
      p.begin(nullptr, 0, now, 20000);
      sweep(p, rec, now, -90.0 * dir, 90.0 * dir, 60, stepMs);
      CHECK(rec.count(Tap::Tick) == 6 && rec.taps() == 6);
      int k = 0;
      for (int i = 0; i < rec.n; ++i) {
        CHECK(rec.ev[i].target == -1);
        if (rec.ev[i].tap != Tap::Tick) continue;
        const float edge = float(-75 + 30 * k) * float(dir);
        const float past = (rec.ev[i].az - edge) * float(dir);
        CHECK(past >= 3.0f - 1e-3f && past <= 3.0f + 60.0f * float(stepMs) / 1000.0f + 1e-3f);
        ++k;
      }
      checkGaps(rec, cfg);
    }
  // Jitter of +-2 deg at an edge never ticks; reaching past the hysteresis ticks exactly once.
  for (double hold : {15.0, 16.0, 14.0, -45.0, 18.0, -48.0}) {
    HapticPointer p;
    Rec rec;
    Rng r(uint64_t(hold * 10 + 1000));
    uint32_t now = 0;
    const double from = hold > 0 ? 0.0 : -30.0;
    p.begin(nullptr, 0, now, 20000);
    sweep(p, rec, now, from, hold, 40, 20);
    drive(p, rec, now, 4000, 20, [&](double) { return hold + r.uni(-2, 2); });
    CHECK(rec.count(Tap::Tick) == (std::fabs(hold) >= 18.0 && hold != -45.0 ? 1 : 0));
  }
  {  // Past the edge, then jitter back around it: still just the one Tick.
    HapticPointer p;
    Rec rec;
    Rng r(9);
    uint32_t now = 0;
    p.begin(nullptr, 0, now, 20000);
    sweep(p, rec, now, 0, 20, 40, 20);
    CHECK(rec.count(Tap::Tick) == 1);
    drive(p, rec, now, 4000, 20, [&](double) { return 15 + r.uni(-2, 2); });
    drive(p, rec, now, 4000, 20, [&](double) { return 18 + r.uni(-2, 2); });
    CHECK(rec.count(Tap::Tick) == 1);
  }
}

static void testPointerTargets() {
  const HapticPointer::Config cfg;
  {  // Far target at clock 1-2 (40 deg): Click on entry, Click every 400 ms while on it, silent exit.
    HapticPointer p;
    Rec rec;
    Rng r(3);
    const PointerTarget t[1] = {{40, 300, false}};
    uint32_t now = 0;
    p.begin(t, 1, now, 20000);
    sweep(p, rec, now, 0, 40, 40, 20);
    drive(p, rec, now, 2000, 20, [&](double) { return 40 + r.uni(-1, 1); });
    sweep(p, rec, now, 40, 80, 40, 20);
    int clicks = 0, first = -1;
    uint32_t lastClick = 0;
    for (int i = 0; i < rec.n; ++i) {
      const Ev& e = rec.ev[i];
      CHECK(e.tap != Tap::StrongClick && e.tap != Tap::DoubleClick);
      if (e.tap == Tap::Click) {
        CHECK(e.target == 0);
        if (first < 0) {
          first = i;
          CHECK(e.az >= 28.0f && e.az <= 29.0f);  // cone edge 40 - 12
        } else {
          CHECK(e.t - lastClick >= 400 && e.t - lastClick <= 420);
        }
        lastClick = e.t;
        ++clicks;
      }
      if (e.az > 55.5f) CHECK(e.target == -1 && e.tap != Tap::Click);  // left at 40 + 12 + 3
      if (e.az >= 41 && e.az < 55 && i > first && rec.ev[i - 1].az < e.az) CHECK(e.target == 0);
    }
    CHECK(clicks >= 7 && clicks <= 9);
    CHECK(rec.count(Tap::Tick) == 3);  // edges 15, 45, 75
    checkGaps(rec, cfg);
  }
  {  // Near target (80 cm): StrongClick on entry, DoubleClick every 250 ms.
    HapticPointer p;
    Rec rec;
    const PointerTarget t[1] = {{-100, 80, false}};
    uint32_t now = 0;
    p.begin(t, 1, now, 20000);
    sweep(p, rec, now, -60, -100, 40, 10);
    drive(p, rec, now, 2000, 10, [](double) { return -100.0; });
    CHECK(rec.count(Tap::StrongClick) == 1 && rec.count(Tap::Click) == 0);
    uint32_t last = 0;
    int dbl = 0;
    for (int i = 0; i < rec.n; ++i) {
      if (rec.ev[i].tap == Tap::StrongClick) last = rec.ev[i].t;
      if (rec.ev[i].tap != Tap::DoubleClick) continue;
      CHECK(rec.ev[i].t - last >= 250 && rec.ev[i].t - last <= 260);
      last = rec.ev[i].t;
      ++dbl;
    }
    CHECK(dbl >= 8);
    checkGaps(rec, cfg);
  }
  {  // Unknown distance (0) is not near.
    HapticPointer p;
    Rec rec;
    const PointerTarget t[1] = {{0, 0, false}};
    uint32_t now = 0;
    p.begin(t, 1, now, 20000);
    drive(p, rec, now, 1000, 20, [](double) { return 2.0; });
    CHECK(rec.ev[0].tap == Tap::Click && rec.ev[0].target == 0);  // starts on the target
    CHECK(rec.count(Tap::DoubleClick) == 0 && rec.count(Tap::StrongClick) == 0 && rec.count(Tap::Click) == 3);
  }
  {  // Cone widths: near targets and clusters are wider, capped.
    HapticPointer p;
    CHECK(std::fabs(p.halfWidthOf(PointerTarget{0, 300, false}) - 12) < 1e-4f);
    CHECK(std::fabs(p.halfWidthOf(PointerTarget{0, 300, true}) - 17) < 1e-4f);
    CHECK(std::fabs(p.halfWidthOf(PointerTarget{0, 30, false}) - 26.565f) < 0.01f);
    CHECK(p.halfWidthOf(PointerTarget{0, 5, true}) == 30.0f);
    CHECK(p.halfWidthOf(PointerTarget{0, 0, false}) == 12.0f);
  }
  {  // Overlap: far target at 30, near target at 40. The nearer one wins where both cones cover.
    HapticPointer p;
    Rec rec;
    const PointerTarget t[2] = {{30, 300, false}, {40, 80, false}};
    uint32_t now = 0;
    p.begin(t, 2, now, 20000);
    sweep(p, rec, now, 0, 35, 40, 20);
    drive(p, rec, now, 1000, 20, [](double) { return 35.0; });
    sweep(p, rec, now, 35, 60, 40, 20);
    sweep(p, rec, now, 60, 20, 40, 20);
    int seq[16], m = 0;
    for (int i = 0; i < rec.n && m < 16; ++i)
      if (rec.ev[i].tap == Tap::Click || rec.ev[i].tap == Tap::StrongClick) seq[m++] = i;
    CHECK(m == 4);
    CHECK(rec.ev[seq[0]].tap == Tap::Click && rec.ev[seq[0]].target == 0 && rec.ev[seq[0]].az <= 19.2f);
    CHECK(rec.ev[seq[1]].tap == Tap::StrongClick && rec.ev[seq[1]].target == 1 && rec.ev[seq[1]].az >= 28.0f &&
          rec.ev[seq[1]].az <= 29.5f);
    CHECK(rec.ev[seq[2]].tap == Tap::StrongClick && rec.ev[seq[2]].target == 1 && rec.ev[seq[2]].az <= 52.0f);
    CHECK(rec.ev[seq[3]].tap == Tap::Click && rec.ev[seq[3]].target == 0 && rec.ev[seq[3]].az < 25.0f);
    for (int i = 0; i < rec.n; ++i)
      if (rec.ev[i].az > 33 && rec.ev[i].az < 47) CHECK(rec.ev[i].target == 1);
    CHECK(rec.count(Tap::DoubleClick) >= 3);
    checkGaps(rec, cfg);
  }
  {  // Equal distance: the smaller angular error wins.
    HapticPointer p;
    const PointerTarget t[2] = {{-10, 200, false}, {10, 200, false}};
    p.begin(t, 2, 0, 20000);
    CHECK(p.update(-2, 0).target == 0);
    HapticPointer q;
    q.begin(t, 2, 0, 20000);
    CHECK(q.update(1, 0).target == 1);
  }
}

static void testPointerSpacing() {
  const HapticPointer::Config cfg;
  {  // Detent edge and cone entry in the same update: the target Click wins, the Tick is dropped.
    HapticPointer p;
    Rec rec;
    const PointerTarget t[1] = {{30, 300, false}};
    uint32_t now = 0;
    p.begin(t, 1, now, 20000);
    sweep(p, rec, now, 0.5, 25, 60, 20);  // samples 17.3 (outside both), 18.5 (past 15 + 3 and inside 30 - 12)
    CHECK(rec.count(Tap::Click) == 1 && rec.count(Tap::Tick) == 0);
    checkGaps(rec, cfg);
  }
  {  // Tick just before the cone: the entry Click waits for minGap (and plays as soon as it may).
    HapticPointer p;
    Rec rec;
    const PointerTarget t[1] = {{32, 300, false}};
    uint32_t now = 0;
    p.begin(t, 1, now, 20000);
    sweep(p, rec, now, 0.3, 30, 60, 10);  // Tick at 18.3 (t = 300), cone from 20.1 (t = 330)
    uint32_t tick = 0, click = 0;
    for (int i = 0; i < rec.n; ++i) {
      if (rec.ev[i].tap == Tap::Tick) tick = rec.ev[i].t;
      if (rec.ev[i].tap == Tap::Click) click = rec.ev[i].t;
    }
    CHECK(tick > 0 && click - tick == 60);
    checkGaps(rec, cfg);
  }
  for (double dps : {600.0, 1500.0}) {  // Fast flick across 6 edges: taps stay >= 60 ms apart; ticks held
    HapticPointer p;                    // back play late (<= kTickStaleMs) or are dropped.
    Rec rec;
    uint32_t now = 0;
    p.begin(nullptr, 0, now, 20000);
    sweep(p, rec, now, -80, 80, dps, 10);
    drive(p, rec, now, 500, 10, [](double) { return 80.0; });
    const int ticks = rec.count(Tap::Tick);
    CHECK(dps < 1000 ? ticks == 6 : (ticks >= 3 && ticks < 6));
    uint32_t lastTick = 0;
    for (int i = 0; i < rec.n; ++i)
      if (rec.ev[i].tap == Tap::Tick) lastTick = rec.ev[i].t;
    CHECK(lastTick <= uint32_t(160.0 / dps * 1000.0) + HapticPointer::kTickStaleMs);
    checkGaps(rec, cfg);
  }
  {  // A Tick waiting behind a DoubleClick waits minGap + 60 ms.
    HapticPointer p;
    Rec rec;
    const PointerTarget t[1] = {{0, 60, false}};  // cone +-14 deg (near widening)
    uint32_t now = 0;
    p.begin(t, 1, now, 20000);
    drive(p, rec, now, 760, 10, [](double) { return 0.0; });  // StrongClick 0, DoubleClick 250/500/750
    sweep(p, rec, now, 0, 40, 200, 10);                      // edge 15 passed at 20 deg, t = 860
    CHECK(rec.count(Tap::DoubleClick) == 3 && rec.count(Tap::Tick) == 1);
    for (int i = 0; i < rec.n; ++i)
      if (rec.ev[i].tap == Tap::Tick) CHECK(rec.ev[i].t == 870);
    checkGaps(rec, cfg);
  }
  {  // Random walk with several targets: global spacing invariant.
    HapticPointer p;
    Rec rec;
    Rng r(44);
    const PointerTarget t[5] = {{-170, 120, false}, {-20, 60, true}, {5, 0, false}, {95, 250, false}, {150, 40, false}};
    uint32_t now = 1000;
    p.begin(t, 5, now, 60000);
    double a = 0, v = 0;
    drive(p, rec, now, 60000, 10, [&](double) {
      v += r.gauss() * 40;
      v *= 0.97;
      a = wrap(a + v * 0.01);
      return a;
    });
    for (int i = 0; i < rec.n; ++i) CHECK(rec.ev[i].target < 4);  // only the first kMaxTargets are used
    CHECK(rec.count(Tap::Tick) > 50 && rec.taps() > 100);
    checkGaps(rec, cfg);
  }
}

static void testPointerLifecycle() {
  {  // Duration end: None after it, also on a target.
    HapticPointer p;
    const PointerTarget t[1] = {{0, 300, false}};
    p.begin(t, 1, 1000, 20000);
    CHECK(p.active(1000) && p.active(20999) && !p.active(21000));
    int clicks = 0;
    for (uint32_t now = 1000; now < 21000; now += 20) clicks += p.update(1.0f, now).tap == Tap::Click;
    CHECK(clicks == 50);
    const PointerCue c = p.update(1.0f, 21000);
    CHECK(c.tap == Tap::None && c.target == -1 && !p.active(21000));
    CHECK(p.update(1.0f, 21400).tap == Tap::None);
  }
  {  // stop(); durationMs 0 is inactive; non-finite azimuth is ignored.
    HapticPointer p;
    const PointerTarget t[1] = {{0, 300, false}};
    p.begin(t, 1, 0, 20000);
    CHECK(p.update(0, 0).tap == Tap::Click);
    CHECK(p.update(NAN, 500).tap == Tap::None);
    p.stop();
    CHECK(!p.active(600) && p.update(0, 600).tap == Tap::None && p.update(30, 700).tap == Tap::None);
    p.begin(t, 1, 1000, 0);
    CHECK(!p.active(1000) && p.update(0, 1000).tap == Tap::None);
  }
  {  // millis() wrap during a session.
    HapticPointer p;
    p.begin(nullptr, 0, 0xFFFFF000u, 20000);
    CHECK(p.active(0xFFFFFFF0u) && p.active(10000u) && !p.active(0xFFFFF000u + 20000u));
    Rec rec;
    uint32_t now = 0xFFFFF000u;
    sweep(p, rec, now, -90, 90, 60, 20);
    CHECK(rec.count(Tap::Tick) == 6);
  }
  {  // Wrap at 180: target at 175, sweep 150 -> 210 (= -150) and back.
    HapticPointer p;
    Rec rec;
    const PointerTarget t[1] = {{175, 300, false}};
    uint32_t now = 0;
    p.begin(t, 1, now, 20000);
    sweep(p, rec, now, 150, 210, 30, 20);  // crosses edges 165 and 195 (-165)
    CHECK(rec.count(Tap::Tick) == 2);
    int entries = 0;
    for (int i = 0; i < rec.n; ++i) {
      if (rec.ev[i].tap == Tap::Click && (i == 0 || rec.ev[i - 1].target != 0)) {
        ++entries;
        CHECK(rec.ev[i].az >= 163.0f && rec.ev[i].az <= 164.0f);
      }
      const double err = std::fabs(wrap(double(rec.ev[i].az) - 175));
      if (err <= 12) CHECK(rec.ev[i].target == 0);
      if (err > 15.01) CHECK(rec.ev[i].target == -1);
    }
    CHECK(entries == 1 && rec.count(Tap::Click) == 3);  // entry 163.2 deg, repeats until 190 deg
    sweep(p, rec, now, 210, 150, 30, 20);
    CHECK(rec.count(Tap::Tick) == 4);
    // Target at -178 is 3 deg from +179.
    HapticPointer q;
    const PointerTarget u[1] = {{-178, 300, false}};
    q.begin(u, 1, 0, 1000);
    const PointerCue c = q.update(179.0f, 0);
    CHECK(c.target == 0 && c.tap == Tap::Click);
    // Target azimuths outside (-180, 180] are wrapped.
    HapticPointer w;
    const PointerTarget v[1] = {{270, 300, false}};
    w.begin(v, 1, 0, 1000);
    CHECK(w.update(-90.0f, 0).target == 0);
  }
  {  // Count 0: only detents, never a target.
    HapticPointer p;
    Rec rec;
    const PointerTarget t[1] = {{0, 50, false}};
    uint32_t now = 0;
    p.begin(t, 0, now, 20000);
    sweep(p, rec, now, -180, 180, 90, 20);
    CHECK(rec.count(Tap::Tick) == 12 && rec.taps() == 12);
    for (int i = 0; i < rec.n; ++i) CHECK(rec.ev[i].target == -1);
  }
  {  // setConfig: wider detents and cones; hysteresis clamped to a quarter detent.
    HapticPointer p;
    HapticPointer::Config c;
    c.detentDeg = 45;
    c.hysteresisDeg = 40;
    c.halfWidthDeg = 20;
    p.setConfig(c);
    CHECK(p.config().hysteresisDeg == 11);
    Rec rec;
    uint32_t now = 0;
    p.begin(nullptr, 0, now, 20000);
    sweep(p, rec, now, -90, 90, 60, 20);
    CHECK(rec.count(Tap::Tick) == 4);
  }
}

int main() {
  testMatrices();
  testTiltConvergence();
  testYawTurn();
  testBiasLearning();
  testWalking();
  testAxes();
  testCameraMount();
  testFloorPoint();
  testPointerDetents();
  testPointerTargets();
  testPointerSpacing();
  testPointerLifecycle();
  std::printf("attitude_pointer_test: %u checks passed\n", checks);
  std::printf("  tilt after 2 s still (300 random attitudes): max %.3f deg\n", gTiltStill);
  std::printf("  tilt recovery to < 1 deg: wrong lock (<=170 deg) %.2f s, 0.3 g first sample %.2f s\n", gTiltJumpS,
              gTiltDisturbedS);
  std::printf("  yaw error, 90 deg turns (6 rolls x 5 pitches x 2 dirs x 0.6/1.5/3 s): max %.3f deg\n", gYawErr);
  std::printf("  heading drift, 1.5 deg/s bias, 2 s still + 20 s motion: max %.3f deg (unlearned: %.1f deg)\n",
              gDriftLearned, gDriftUnlearned);
  std::printf("  bias estimate error after 2 s still: %.4f deg/s (12/-8/5 deg/s offset: %.4f)\n", gBiasErr, gZroErr);
  std::printf("  bias relearned after a wrong first bias (8 deg/s turn), 4.2 s on a table: error %.4f deg/s\n",
              gRelearnErr);
  std::printf("  walking +-0.3 g: max tilt error %.2f deg (accelerometer alone: %.1f deg)\n", gWalkTilt,
              gWalkRawTilt);
  std::printf("  floor round trip (%d points): az %.2e deg, distance %.2e rel\n", gRoundN, gRoundAz, gRoundDist);
  std::printf("  pointer: smallest gap between taps %u ms\n", gWorstGap);
  return 0;
}
