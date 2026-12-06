// Wrist ToF "haptic sonar" (firmware/sensors/ObstacleRanger.h) measured in a seeded simulation.
//
// Measured, on a final seed that was not used while writing or checking the simulation or the code:
//   detection    approach trials with the forearm raised forward (the stated usage): wall, pole,
//                open cabinet door (chest / head height), hanging sign. A trial is a success when
//                the first urgent cue caused by the obstacle comes while the wrist is still at
//                least deadline_m (horizontally) from it. The deadline is fixed per profile at the
//                previous design's urgentMm - 0.2 m (0.60 / 0.80 / 0.80 / 0.40 m), so every design
//                and operating point is scored against the same requirement. Wilson 95 % CI.
//                Also: how many trials gave the sensor at least two valid obstacle returns before
//                the deadline (no filter that confirms with two readings can do better).
//   false alarm  10-minute walking sessions in corridors, halls and outdoors (arm raised or
//                hanging, natural swing, quick wrist moves, floor / ceiling / side walls, people
//                kept beyond 2.5 m, sensor noise): urgent alarms per 10 min, one-sided Poisson 95 %
//                upper bound.
//   known misses strong sunlight (VL53L1X long mode 0.73 m), overcast, frameless glass and poles
//                in the body's path but outside the aimed line - reported separately.
//   nuisance     a pillar passed with 0.30..0.60 m clearance: share of passes with an urgent cue.
//   diagnostics  walls with an ideal sensor and a steady arm; operating points for the standard
//                profile on the same trials (reported, not shipped).
//   previous     every set is also run with the previous ObstacleRanger (distance-only urgency,
//                150..170 deg/s swing gate), frozen in tests/media/obstacle_ranger_prev.h, on the
//                same trials and sessions.
//
// The real code runs unchanged: ObstacleRanger::update, TiltFilter (250 ms) fed with
// axisElevationDeg of a simulated accelerometer, and MotionActivity (PocRuntime.h), at the PoC
// rates: ToF every 50 ms (33 ms budget, long mode), IMU every 20 ms, control tick every 5 ms.
// A copy of the ranger's 3-sample window, with the true source of each reading, attributes every
// cue to the obstacle or to floor / ceiling / wall / person / spurious; the ranger reports what it
// did with each sample and which slot its median picked, and the run fails if the copy ever
// disagrees with it or with ObstacleCue::filteredMm.
//
// Models (simulation, not field data):
//   ToF     27 deg cone sampled with ~250 jittered rays and a Gaussian beam profile; each ray
//           returns rho*cos(incidence)/r^2 from the nearest surface. Returns go into a 5 cm
//           histogram; the nearest peak whose signal passes the threshold (soft, logistic) is
//           reported at its centroid. Threshold: an 88 % white target filling the cone is seen 90 %
//           of the time at 3.6 m in the dark and at 0.73 m in strong sunlight (ST DS12385).
//           Noise sigma 1..3 % (larger near the threshold), sigma-fail status near the threshold,
//           random junk statuses, spurious status-0 ranges, lost samples and short outages.
//           Glass returns nothing; the scene behind it is seen through it.
//   Wearer  0.8..1.4 m/s, stride-coupled beam pitch oscillation +-10..25 deg plus a step harmonic,
//           small yaw and roll, body bob / surge / sway, heel strikes, quick wrist moves; hanging
//           arm as a pendulum; raise / lower transitions (some slower than 150 deg/s).
//           Accelerometer = second derivative of the wrist position + g (+ heel strike, noise,
//           axis misalignment); gyro = |omega| + bias + noise.
//
// Build and run (writes release/reports/obstacle-sim-benchmark.json; ~2 min on 16 threads):
//   g++ -std=c++17 -O2 -Wall -Wextra -Werror -I. tests/media/obstacle_sim_benchmark.cpp -o /tmp/obstacle_sim
//   /tmp/obstacle_sim
// Options: --seed N | --dev, --trials N (main detection trials per profile), --side N (per side
//          condition), --hours H (false-alarm walking per profile), --threads N, --json PATH,
//          --no-json, --no-prev (skip the previous design), --no-variants (skip operating points)
#include "../../firmware/poc/PocRuntime.h"
#include "obstacle_ranger_prev.h"
#include <algorithm>
#include <atomic>
#include <cstdarg>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <memory>
#include <string>
#include <thread>
#include <vector>

using rehber::poc::MotionActivity;
using namespace rehber::sensors;

namespace {

constexpr double kPi = 3.14159265358979323846;
constexpr double kDeg = kPi / 180.0;
constexpr double kG = 9.80665;
// Development (writing the model, the time-to-contact redesign, every threshold) used kDevSeed
// only. The reported numbers come from kFinalSeed, run once after the model and the code were
// frozen. kOldFinalSeed was the final seed of the previous design's report; it had been seen, so
// it is only a comparison now.
constexpr uint64_t kDevSeed = 20261205u;
constexpr uint64_t kFinalSeed = 90210417u;
constexpr uint64_t kOldFinalSeed = 7340561u;

// ---------------- random numbers: xoshiro256** (same stream on every platform) ----------------
uint64_t splitmix(uint64_t& x) {
  uint64_t z = (x += 0x9E3779B97F4A7C15ull);
  z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
  z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
  return z ^ (z >> 31);
}

struct Rng {
  uint64_t s[4];
  explicit Rng(uint64_t seed) {
    uint64_t x = seed;
    for (uint64_t& v : s) v = splitmix(x);
  }
  static uint64_t rotl(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
  uint64_t next() {
    const uint64_t r = rotl(s[1] * 5, 7) * 9, t = s[1] << 17;
    s[2] ^= s[0];
    s[3] ^= s[1];
    s[1] ^= s[2];
    s[0] ^= s[3];
    s[2] ^= t;
    s[3] = rotl(s[3], 45);
    return r;
  }
  double uni() { return double(next() >> 11) * (1.0 / 9007199254740992.0); }
  double uni(double a, double b) { return a + (b - a) * uni(); }
  double logUni(double a, double b) { return a * std::exp(std::log(b / a) * uni()); }
  double normal() {
    const double u1 = std::max(uni(), 1e-300);
    return std::sqrt(-2.0 * std::log(u1)) * std::cos(2.0 * kPi * uni());
  }
  bool chance(double p) { return uni() < p; }
  double expo(double rate) { return -std::log(1.0 - uni()) / rate; }
  double sign() { return chance(0.5) ? 1.0 : -1.0; }
};

uint64_t streamSeed(uint64_t seed, uint64_t a, uint64_t b, uint64_t c) {
  uint64_t x = seed ^ 0x6A09E667F3BCC909ull, h = splitmix(x);
  for (uint64_t v : {a, b, c}) {
    x = h ^ (v * 0x9E3779B97F4A7C15ull + 0x632BE59BD9B4E019ull);
    h = splitmix(x);
  }
  return h;
}

// ---------------- vectors ----------------
struct V3 {
  double x = 0, y = 0, z = 0;
};
V3 operator+(V3 a, V3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
V3 operator-(V3 a, V3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
V3 operator*(V3 a, double k) { return {a.x * k, a.y * k, a.z * k}; }
double dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
double norm(V3 a) { return std::sqrt(dot(a, a)); }
V3 unit(V3 a) { return a * (1.0 / norm(a)); }

// ---------------- scene: floor, ceiling, boxes, vertical cylinders ----------------
enum class Src : uint8_t { None = 0, Floor, Ceiling, Wall, Obstacle, Person, Spurious };
constexpr int kSrcCount = 7;
const char* srcName(int s) {
  static const char* n[kSrcCount] = {"none", "floor", "ceiling", "wall", "obstacle", "person", "spurious"};
  return s >= 0 && s < kSrcCount ? n[s] : "?";
}

struct Surface {
  enum class Kind : uint8_t { Floor, Ceiling, Box, Cylinder } kind = Kind::Box;
  Src src = Src::Wall;
  double rho = 0.5;
  bool glass = false;
  V3 c{};                     // box centre; cylinder axis (x, y); plane height in c.z
  double cosY = 1, sinY = 0;  // box yaw
  V3 half{};                  // box half extents (local x, y, z)
  double r = 0, z0 = 0, z1 = 0;
};

Surface makeFloor(double rho) {
  Surface f;
  f.kind = Surface::Kind::Floor;
  f.src = Src::Floor;
  f.rho = rho;
  return f;
}
Surface makeCeiling(double z, double rho) {
  Surface f;
  f.kind = Surface::Kind::Ceiling;
  f.src = Src::Ceiling;
  f.rho = rho;
  f.c.z = z;
  return f;
}
Surface makeBox(Src src, double rho, V3 c, double yaw, V3 half, bool glass = false) {
  Surface f;
  f.kind = Surface::Kind::Box;
  f.src = src;
  f.rho = rho;
  f.c = c;
  f.cosY = std::cos(yaw);
  f.sinY = std::sin(yaw);
  f.half = half;
  f.glass = glass;
  return f;
}
Surface makeCylinder(Src src, double rho, double x, double y, double r, double z0, double z1) {
  Surface f;
  f.kind = Surface::Kind::Cylinder;
  f.src = src;
  f.rho = rho;
  f.c = {x, y, 0};
  f.r = r;
  f.z0 = z0;
  f.z1 = z1;
  return f;
}

bool intersect(const Surface& f, const V3& o, const V3& d, double& t, double& cosInc) {
  constexpr double eps = 1e-6;
  switch (f.kind) {
    case Surface::Kind::Floor:
      if (d.z >= -1e-9) return false;
      t = (f.c.z - o.z) / d.z;
      cosInc = -d.z;
      return t > eps;
    case Surface::Kind::Ceiling:
      if (d.z <= 1e-9) return false;
      t = (f.c.z - o.z) / d.z;
      cosInc = d.z;
      return t > eps;
    case Surface::Kind::Box: {
      const double px = o.x - f.c.x, py = o.y - f.c.y, pz = o.z - f.c.z;
      const double lo[3] = {f.cosY * px + f.sinY * py, -f.sinY * px + f.cosY * py, pz};
      const double ld[3] = {f.cosY * d.x + f.sinY * d.y, -f.sinY * d.x + f.cosY * d.y, d.z};
      const double h[3] = {f.half.x, f.half.y, f.half.z};
      double tn = -1e18, tf = 1e18;
      int axis = -1;
      for (int i = 0; i < 3; ++i) {
        if (std::fabs(ld[i]) < 1e-12) {
          if (lo[i] < -h[i] || lo[i] > h[i]) return false;
          continue;
        }
        double t1 = (-h[i] - lo[i]) / ld[i], t2 = (h[i] - lo[i]) / ld[i];
        if (t1 > t2) std::swap(t1, t2);
        if (t1 > tn) {
          tn = t1;
          axis = i;
        }
        if (t2 < tf) tf = t2;
        if (tn > tf) return false;
      }
      if (axis < 0 || tn <= eps) return false;
      t = tn;
      cosInc = std::fabs(ld[axis]);
      return true;
    }
    case Surface::Kind::Cylinder: {
      const double a = d.x * d.x + d.y * d.y;
      if (a < 1e-12) return false;
      const double ox = o.x - f.c.x, oy = o.y - f.c.y;
      const double b = 2.0 * (ox * d.x + oy * d.y), c = ox * ox + oy * oy - f.r * f.r;
      const double disc = b * b - 4.0 * a * c;
      if (disc < 0 || c < 0) return false;
      t = (-b - std::sqrt(disc)) / (2.0 * a);
      if (t <= eps) return false;
      const double z = o.z + t * d.z;
      if (z < f.z0 || z > f.z1) return false;
      cosInc = std::fabs(((ox + t * d.x) * d.x + (oy + t * d.y) * d.y) / f.r);
      return true;
    }
  }
  return false;
}

struct Hit {
  double t = 0, cosInc = 0, rho = 0, trans = 1;
  Src src = Src::None;
};

struct Scene {
  std::vector<Surface> s;
  // Nearest opaque surface; glass panes in front of it only attenuate (IR passes through glass).
  Hit trace(const V3& o, const V3& d, double tMax) const {
    Hit h;
    double best = tMax, bc = 0, t = 0, c = 0;
    int bi = -1;
    for (size_t i = 0; i < s.size(); ++i)
      if (!s[i].glass && intersect(s[i], o, d, t, c) && t < best) {
        best = t;
        bc = c;
        bi = int(i);
      }
    if (bi < 0) return h;
    for (const Surface& g : s)
      if (g.glass && intersect(g, o, d, t, c) && t < best) h.trans *= 0.85;
    h.t = best;
    h.cosInc = bc;
    h.rho = s[size_t(bi)].rho;
    h.src = s[size_t(bi)].src;
    return h;
  }
};

// ---------------- VL53L1X model ----------------
// Rays on a tangent-plane grid (1.5 deg pitch), shifted by a random sub-cell offset per
// measurement so thin objects get their true average coverage. Gaussian beam profile (sigma 8 deg)
// truncated at the 13.5 deg half-angle (27 deg FoV).
struct RayGrid {
  std::vector<double> px, py;
  double step = 0, rMax2 = 0, sigma2 = 0, norm = 0;
  RayGrid() {
    step = std::tan(1.5 * kDeg);
    const double rMax = std::tan(13.5 * kDeg), sg = std::tan(8.0 * kDeg);
    rMax2 = rMax * rMax;
    sigma2 = 2.0 * sg * sg;
    for (int i = -11; i <= 11; ++i)
      for (int j = -11; j <= 11; ++j) {
        px.push_back(i * step);
        py.push_back(j * step);
      }
    // Expected weight sum of a randomly shifted grid = integral over the disc / cell area.
    const int n = 800;
    const double fine = 2.0 * rMax / n;
    double acc = 0;
    for (int i = 0; i < n; ++i)
      for (int j = 0; j < n; ++j) {
        const double x = -rMax + (i + 0.5) * fine, y = -rMax + (j + 0.5) * fine, r2 = x * x + y * y;
        if (r2 <= rMax2) acc += weight(r2);
      }
    norm = acc * fine * fine / (step * step);
  }
  // beam profile times the solid angle of a tangent-plane cell
  double weight(double r2) const { return std::exp(-r2 / sigma2) / std::pow(1.0 + r2, 1.5); }
};

// An 88 % white target filling the FoV gives 0.88 / r^2. The datasheet ranges (3.6 m dark, 0.73 m
// strong ambient light, long mode) are taken as 90 % detection points of the logistic below:
// p = 1 / (1 + q^-6) is 0.9 at q = 1.44.
constexpr double kS0 = 0.88 / (3.6 * 3.6) / 1.44;
constexpr double kSunAmbient = (3.6 / 0.73) * (3.6 / 0.73) - 1.0;   // threshold x24.3: 0.73 m white
constexpr double kBin = 0.05;
constexpr int kBins = 160;

struct Env {
  double ambient = 0;       // detection threshold = kS0 * (1 + ambient)
  double pInvalid = 0.01;   // junk statuses: sigma fail, wrap-around, min range, hardware
  double pSpurious = 0.001; // a status-0 reading at a random distance
  double pMiss = 0;         // sample lost on the bus
  double outagePerS = 0;    // bursts with no samples
};

struct TofResult {
  TofSample s{};
  Src src = Src::None;
  double q = 0;   // signal / threshold of the reported peak
};

TofResult measureTof(const Scene& sc, const RayGrid& g, V3 o, V3 axis, const Env& env, Rng& rng) {
  V3 e1 = cross(axis, V3{0, 0, 1});
  if (norm(e1) < 1e-6) e1 = V3{0, 1, 0};
  e1 = unit(e1);
  const V3 e2 = cross(e1, axis);
  const double jx = rng.uni(-0.5, 0.5) * g.step, jy = rng.uni(-0.5, 0.5) * g.step;
  double sig[kBins] = {}, sigT[kBins] = {}, bySrc[kBins][kSrcCount] = {};
  for (size_t k = 0; k < g.px.size(); ++k) {
    const double x = g.px[k] + jx, y = g.py[k] + jy, r2 = x * x + y * y;
    if (r2 > g.rMax2) continue;
    const V3 d = unit(axis + e1 * x + e2 * y);
    const Hit h = sc.trace(o, d, kBins * kBin - 0.01);
    if (h.src == Src::None) continue;
    const double c = g.weight(r2) / g.norm * h.rho * h.cosInc * h.trans / (h.t * h.t);
    const int b = int(h.t / kBin);
    sig[b] += c;
    sigT[b] += c * h.t;
    bySrc[b][int(h.src)] += c;
  }
  const double thr = kS0 * (1.0 + env.ambient);
  double w[kBins];
  for (int i = 0; i < kBins; ++i) {
    double a = 0;
    for (int j = std::max(0, i - 2); j <= std::min(kBins - 1, i + 2); ++j) a += sig[j];
    w[i] = a;
  }
  int chosen = -1;
  double q = 0;
  for (int i = 0; i < kBins; ++i) {
    if (w[i] < 0.5 * thr) continue;
    if ((i > 0 && w[i - 1] > w[i]) || (i + 1 < kBins && w[i + 1] > w[i])) continue;
    const double qi = w[i] / thr;
    if (rng.uni() < 1.0 / (1.0 + std::pow(qi, -6.0))) {
      chosen = i;
      q = qi;
      break;
    }
    i += 2;   // the next candidate must be a separate peak
  }
  TofResult out;
  if (chosen < 0) {
    out.s = TofSample{0, uint8_t(rng.chance(0.9) ? 2 : 4)};   // signal fail / out of bounds
  } else {
    double ss = 0, st = 0, src[kSrcCount] = {};
    for (int j = std::max(0, chosen - 2); j <= std::min(kBins - 1, chosen + 2); ++j) {
      ss += sig[j];
      st += sigT[j];
      for (int k = 0; k < kSrcCount; ++k) src[k] += bySrc[j][k];
    }
    double dist = st / ss;
    dist += rng.normal() * (dist * (0.01 + 0.02 / std::max(q, 1.0)) + 0.003);
    int best = 0;
    for (int k = 1; k < kSrcCount; ++k)
      if (src[k] > src[best]) best = k;
    out.src = Src(best);
    out.q = q;
    const uint8_t status = rng.chance(std::min(0.5, 0.25 * std::pow(q, -3.0))) ? 1 : 0;   // sigma fail
    out.s = TofSample{uint16_t(std::clamp(std::lround(dist * 1000.0), 1L, 65535L)), status};
  }
  if (rng.chance(env.pInvalid)) {
    const double u = rng.uni();
    out.s.status = u < 0.6 ? 1 : u < 0.85 ? 7 : u < 0.95 ? 3 : 5;
    out.s.mm = uint16_t(rng.uni(20, 4000));
  } else if (rng.chance(env.pSpurious)) {
    out.s = TofSample{uint16_t(rng.uni(30, 4000)), 0};
    out.src = Src::Spurious;
  }
  return out;
}

// ---------------- wearer ----------------
struct QuickMove {
  double t0, rise, hold, amp;   // beam pitch offset (deg): raised-cosine rise, hold, fall
};
struct ArmChange {
  double t0, dur;
  bool toRaised;
};

double rcos(double u) { return 0.5 - 0.5 * std::cos(kPi * u); }

struct Wearer {
  double v = 1.0, fStride = 0.9;               // m/s; stride frequency = cadence / 2 (Hz)
  double hRaised = 1.0, forearm = 0.27, hShoulder = 1.33, armLen = 0.55;
  double th0 = 5, a1 = 15, a2 = 3, p1 = 0, p2 = 0;           // raised beam pitch (deg)
  double ps0 = 0, b1 = 5, p3 = 0, rollAmp = 5, p4 = 0;       // yaw and roll (deg)
  double wA[2] = {0, 0}, wF[2] = {0.05, 0.1}, wP[2] = {0, 0}; // slow pitch / yaw wander
  double phi0 = 10, phiAmp = 25, p5 = 0;                     // hanging arm swing (deg from down)
  double bob = 0.02, p6 = 0, surge = 0.015, p7 = 0, sway = 0.02, p8 = 0;
  double heelAmp = 2.0, pHeel = 0;
  bool startRaised = true;
  std::vector<QuickMove> moves;
  std::vector<ArmChange> changes;

  double raisedFrac(double t) const {
    double s = startRaised ? 1.0 : 0.0;
    for (const ArmChange& c : changes) {
      if (t < c.t0) return s;
      if (t < c.t0 + c.dur) {
        const double u = rcos((t - c.t0) / c.dur);
        return c.toRaised ? u : 1.0 - u;
      }
      s = c.toRaised ? 1.0 : 0.0;
    }
    return s;
  }
  double quick(double t) const {
    double a = 0;
    for (const QuickMove& m : moves) {
      double u = t - m.t0;
      if (u < 0) break;
      if (u < m.rise) { a += m.amp * rcos(u / m.rise); continue; }
      u -= m.rise;
      if (u < m.hold) { a += m.amp; continue; }
      u -= m.hold;
      if (u < m.rise) a += m.amp * (1.0 - rcos(u / m.rise));
    }
    return a;
  }
  double pitchDeg(double t) const {
    const double w = 2 * kPi * fStride;
    return th0 + a1 * std::sin(w * t + p1) + a2 * std::sin(2 * w * t + p2) +
           wA[0] * std::sin(2 * kPi * wF[0] * t + wP[0]) + quick(t);
  }
  double yawDeg(double t) const {
    const double w = 2 * kPi * fStride;
    return ps0 + b1 * std::sin(w * t + p3) + wA[1] * std::sin(2 * kPi * wF[1] * t + wP[1]);
  }
  double rollRateDps(double t) const {
    const double w = 2 * kPi * fStride;
    return rollAmp * w * std::cos(w * t + p4);
  }
  double heel(double t) const {   // m/s^2, vertical, at every step
    const double fs = 2 * fStride, k = std::floor(t * fs - pHeel + 0.5), u = (t - (k + pHeel) / fs) / 0.015;
    return heelAmp * std::exp(-u * u);
  }
  void pose(double t, V3& pos, V3& axis) const {
    const double w = 2 * kPi * fStride;
    const double bx = v * t + surge * std::sin(2 * w * t + p7);
    const double by = sway * std::sin(w * t + p8);
    const double bz = bob * std::sin(2 * w * t + p6);
    const double s = raisedFrac(t);
    V3 pr{}, ar{}, ph{}, ah{};
    if (s > 0) {
      const double th = pitchDeg(t) * kDeg, ps = yawDeg(t) * kDeg;
      ar = V3{std::cos(th) * std::cos(ps), std::cos(th) * std::sin(ps), std::sin(th)};
      const V3 elbow{bx, by, hRaised - forearm * std::sin(th0 * kDeg) + bz};
      pr = elbow + ar * forearm;
    }
    if (s < 1) {
      const double phi = (phi0 + phiAmp * std::sin(w * t + p5)) * kDeg;
      ah = unit(V3{std::sin(phi), 0.08, -std::cos(phi)});
      const V3 shoulder{bx - forearm, by, hShoulder + bz};
      ph = shoulder + ah * armLen;
    }
    pos = ph * (1.0 - s) + pr * s;
    axis = unit(ah * (1.0 - s) + ar * s);
  }
};

Wearer makeWearer(Rng& r, double scale) {
  Wearer w;
  w.v = r.uni(0.8, 1.4);
  w.fStride = (1.45 + 0.35 * w.v + r.uni(-0.08, 0.08)) / 2.0;   // cadence 1.7..1.95 steps/s
  w.hRaised = scale * r.uni(0.9, 1.1);
  w.forearm = 0.27 * scale;
  w.hShoulder = w.hRaised + 0.33 * scale;
  w.armLen = w.hShoulder - 0.78 * w.hRaised;
  w.th0 = r.uni(-5, 15);
  w.a1 = r.uni(10, 25);
  w.a2 = w.a1 * r.uni(0.1, 0.3);
  w.ps0 = r.normal() * 4.0;
  w.b1 = r.uni(2, 8);
  w.rollAmp = r.uni(2, 6);
  for (int i = 0; i < 2; ++i) {
    w.wA[i] = r.uni(0, 3);
    w.wF[i] = r.uni(0.03, 0.15);
    w.wP[i] = r.uni(0, 2 * kPi);
  }
  w.phi0 = r.uni(5, 20);
  w.phiAmp = r.uni(15, 35);
  w.bob = r.uni(0.015, 0.03);
  w.surge = r.uni(0.01, 0.025);
  w.sway = r.uni(0.01, 0.03);
  w.heelAmp = r.uni(1.0, 3.0);
  w.p1 = r.uni(0, 2 * kPi); w.p2 = r.uni(0, 2 * kPi); w.p3 = r.uni(0, 2 * kPi); w.p4 = r.uni(0, 2 * kPi);
  w.p5 = r.uni(0, 2 * kPi); w.p6 = r.uni(0, 2 * kPi); w.p7 = r.uni(0, 2 * kPi); w.p8 = r.uni(0, 2 * kPi);
  w.pHeel = r.uni(0, 1);
  return w;
}

// Quick wrist moves (feeling the watch, gesturing): mostly down, some fast enough for the swing
// gate (150 deg/s), some not.
void addQuickMoves(Wearer& w, Rng& r, double t0, double t1, double ratePerS) {
  for (double t = t0 + r.expo(ratePerS); t < t1; t += r.expo(ratePerS)) {
    QuickMove m{};
    m.t0 = t;
    m.amp = r.chance(0.7) ? -r.uni(30, 70) : r.uni(20, 50);
    m.rise = r.uni(0.2, 0.6);
    m.hold = r.uni(0.0, 1.5);
    w.moves.push_back(m);
    t += 2 * m.rise + m.hold;
  }
}

// ---------------- the code under test, or the frozen previous design ----------------
struct Design {
  bool previous = false;
  ObstacleConfig cur = ObstacleConfig::standard();
  prev::ObstacleConfig old = prev::ObstacleConfig::standard();
  uint16_t sensorHeightMm() const { return previous ? old.sensorHeightMm : cur.sensorHeightMm; }
  uint16_t urgentMm() const { return previous ? old.urgentMm : cur.urgentMm; }
};

struct AnyRanger {
  virtual ~AnyRanger() = default;
  virtual ObstacleCue update(uint32_t nowMs, const ImuPose& pose, const TofSample* s) = 0;
  virtual SampleFate fate() const = 0;
  virtual uint8_t count() const = 0;
  virtual uint8_t slot() const = 0;
};
template <class R, class C>
struct RangerBox : AnyRanger {
  R r;
  explicit RangerBox(const C& c) : r(c) {}
  ObstacleCue update(uint32_t nowMs, const ImuPose& pose, const TofSample* s) override { return r.update(nowMs, pose, s); }
  SampleFate fate() const override { return r.lastSampleFate(); }
  uint8_t count() const override { return r.windowCount(); }
  uint8_t slot() const override { return r.filteredSlot(); }
};
std::unique_ptr<AnyRanger> makeRanger(const Design& d) {
  if (d.previous) return std::make_unique<RangerBox<prev::ObstacleRanger, prev::ObstacleConfig>>(d.old);
  return std::make_unique<RangerBox<ObstacleRanger, ObstacleConfig>>(d.cur);
}

// ---------------- one simulated device ----------------
struct Mirror {   // the ranger's 3-sample window, with the true source of each sample
  uint16_t v[3]{};
  Src s[3]{};
  uint8_t n = 0;
  void push(uint16_t val, Src src) {
    v[2] = v[1]; v[1] = v[0]; v[0] = val;
    s[2] = s[1]; s[1] = s[0]; s[0] = src;
    if (n < 3) ++n;
  }
  int pick() const {   // same selection as ObstacleRanger::filtered()
    if (n == 2) return v[0] > v[1] ? 0 : 1;
    const uint16_t a = v[0], b = v[1], c = v[2];
    if ((a >= b && a <= c) || (a <= b && a >= c)) return 0;
    if ((b >= a && b <= c) || (b <= a && b >= c)) return 1;
    return 2;
  }
};

enum class Push : uint8_t { NoSample, Gated, Dropped, Clear, Rejected, Target };

struct Tick {
  ObstacleCue cue{};
  bool sample = false;
  TofResult tof{};
  Push push = Push::NoSample;
  bool urgentCue = false;   // urgent event or a pulse in the urgent zone
  Src filtSrc = Src::None;  // true source of the sample the median picked
};

class Sim {
 public:
  Sim(const Design& design, const Wearer& w, Scene* sc, const Env& env, const RayGrid& g,
      uint64_t seed, double t0)
      : env(env), scene(sc), w_(w), g_(g), rng_(seed), ranger_(makeRanger(design)), t_(t0) {
    nextImu_ = t0 + rng_.uni(0, 0.02);
    nextTof_ = t0 + rng_.uni(0, 0.05);
    baseMs_ = 100000u + uint32_t(rng_.uni(0, 1e6));
    pitchBias_ = rng_.normal() * 2.0;   // IMU axis vs beam misalignment (deg)
    gyroBias_ = V3{rng_.normal(), rng_.normal(), rng_.normal()} * 1.0;
    nextOutage_ = env.outagePerS > 0 ? t0 + rng_.expo(env.outagePerS) : 1e18;
    w_.pose(t_, pos_, axis_);
  }

  Env env;
  Scene* scene;
  std::function<void(double)> beforeTof;   // moves people
  uint64_t mismatches = 0;

  double t() const { return t_; }
  const V3& pos() const { return pos_; }
  const Wearer& wearer() const { return w_; }
  Wearer& wearerMut() { return w_; }

  Tick step() {
    t_ += 0.005;
    while (nextImu_ <= t_ + 1e-9) {
      imu(nextImu_);
      nextImu_ += 0.020;
    }
    Tick out;
    if (nextTof_ <= t_ + 1e-9) {
      const double tm = nextTof_ - 0.0165;   // middle of the 33 ms budget
      nextTof_ += 0.050;
      if (tm >= nextOutage_) {
        outageUntil_ = tm + rng_.uni(0.1, 0.8);
        nextOutage_ = outageUntil_ + rng_.expo(env.outagePerS);
      }
      if (tm >= outageUntil_ && !rng_.chance(env.pMiss)) {
        if (beforeTof) beforeTof(tm);
        V3 p, a;
        w_.pose(tm, p, a);
        out.tof = measureTof(*scene, g_, p, a, env, rng_);
        out.sample = true;
      }
    }
    const ImuPose pose{tilt_.deg(), gyroDps_, act_.active()};
    const uint32_t nowMs = baseMs_ + uint32_t(std::lround((t_ + 10.0) * 1000.0));
    out.cue = ranger_->update(nowMs, pose, out.sample ? &out.tof.s : nullptr);
    mirror(out);
    out.urgentCue = out.cue.urgentEvent || (out.cue.pulse && out.cue.zone == ObstacleZone::Urgent);
    w_.pose(t_, pos_, axis_);
    return out;
  }

 private:
  void imu(double t) {
    const double h = 0.004;
    V3 p0, p1, p2, a0, a1, a2;
    w_.pose(t - h, p0, a0);
    w_.pose(t, p1, a1);
    w_.pose(t + h, p2, a2);
    V3 f = (p2 - p1 * 2.0 + p0) * (1.0 / (h * h));
    f.z += kG + w_.heel(t);
    f = f + V3{rng_.normal(), rng_.normal(), rng_.normal()} * 0.08;
    V3 e1 = cross(a1, V3{0, 0, 1});
    if (norm(e1) < 1e-6) e1 = V3{0, 1, 0};
    e1 = unit(e1);
    const V3 e2 = cross(e1, a1);
    const float fx = float(std::lround(dot(f, a1) / kG * 1000.0));
    const float fy = float(std::lround(dot(f, e1) / kG * 1000.0));
    const float fz = float(std::lround(dot(f, e2) / kG * 1000.0));
    const float m = std::sqrt(fx * fx + fy * fy + fz * fz);
    act_.update(uint16_t(m > 65535.0f ? 65535.0f : m), 20);
    tilt_.update(axisElevationDeg(fx, fy, fz, 0, 1) + float(pitchBias_), 20);
    V3 om = cross(a1, (a2 - a0) * (1.0 / (2 * h))) + a1 * (w_.rollRateDps(t) * kDeg);
    om = om * (180.0 / kPi) + gyroBias_ + V3{rng_.normal(), rng_.normal(), rng_.normal()} * 0.3;
    gyroDps_ = float(norm(om));
  }

  // The ranger says what it did with the sample (target / clear / rejected / dropped / gated) and
  // how full its window is; the copy keeps the true source next to each value, recomputes the
  // median pick and checks it against the ranger's slot and filteredMm.
  void mirror(Tick& out) {
    switch (ranger_->fate()) {
      case SampleFate::Target: win_.push(out.tof.s.mm, out.tof.src); out.push = Push::Target; break;
      case SampleFate::Clear: win_.push(ObstacleRanger::kNoTarget, Src::None); out.push = Push::Clear; break;
      case SampleFate::Rejected: win_.push(ObstacleRanger::kNoTarget, Src::None); out.push = Push::Rejected; break;
      case SampleFate::Dropped: out.push = Push::Dropped; break;
      case SampleFate::Gated: out.push = Push::Gated; break;
      default: break;
    }
    if (ranger_->count() < win_.n) win_.n = ranger_->count();
    if (win_.n != ranger_->count()) ++mismatches;
    if (out.cue.zone == ObstacleZone::Unknown) return;
    if (win_.n < 2) {
      ++mismatches;
      return;
    }
    const int i = win_.pick();
    out.filtSrc = win_.s[i];
    const uint16_t expect = win_.v[i] == ObstacleRanger::kNoTarget ? 0 : win_.v[i];
    if (expect != out.cue.filteredMm || i != int(ranger_->slot())) ++mismatches;
  }

  Wearer w_;
  const RayGrid& g_;
  Rng rng_;
  std::unique_ptr<AnyRanger> ranger_;
  TiltFilter tilt_{250.0f};
  MotionActivity act_{};
  Mirror win_{};
  double t_, nextImu_ = 0, nextTof_ = 0, nextOutage_ = 1e18, outageUntil_ = -1e18;
  uint32_t baseMs_ = 0;
  double pitchBias_ = 0;
  V3 gyroBias_{};
  float gyroDps_ = 0;
  V3 pos_{}, axis_{};
};

// ---------------- detection trials ----------------
enum class Obs : uint8_t { Wall = 0, Pole, DoorChest, DoorHead, Sign, Glass };
constexpr int kObsCount = 6;
const char* obsName(int o) {
  static const char* n[kObsCount] = {"wall", "pole", "door_chest", "door_head", "sign_head", "glass"};
  return n[o];
}
enum class Cond : uint8_t { Indoor = 0, Overcast, Sun, Glass, BodyPath, PassBy };

struct Approach {
  Scene scene;
  int obstacle = -1;
  double zRef = 1.0, bandLo = -0.12, bandHi = 0.12, rho = 0.5;
  bool head = false;
};

Approach buildApproach(Obs cls, Cond cond, double scale, double hRaised, Rng& r) {
  Approach a;
  Scene& sc = a.scene;
  const bool outdoor = cond == Cond::Overcast || cond == Cond::Sun;
  sc.s.push_back(makeFloor(outdoor ? r.uni(0.08, 0.3) : r.uni(0.15, 0.6)));
  if (!outdoor) {
    const double hc = r.uni(2.4, 3.2), rc = r.uni(0.6, 0.9);
    sc.s.push_back(makeCeiling(hc, rc));
  }
  a.zRef = hRaised;
  bool sideWalls = !outdoor && r.chance(0.5), endWall = !outdoor || r.chance(0.5);
  switch (cls) {
    case Obs::Wall: {
      const double g = r.uni(-30, 30) * kDeg;
      a.rho = r.uni(0.3, 0.9);
      sc.s.push_back(makeBox(Src::Obstacle, a.rho, V3{0.1 * std::cos(g), 0.1 * std::sin(g), 1.6}, g, V3{0.1, 8, 1.6}));
      endWall = false;
      break;
    }
    case Obs::Pole: {
      double rp = r.logUni(0.025, 0.15);
      double yc = cond == Cond::BodyPath ? r.uni(-0.40 - rp, 0.10 + rp) : r.uni(-0.12 - rp, 0.12 + rp);
      a.rho = r.logUni(0.06, 0.8);
      if (cond == Cond::PassBy) {   // a pillar beside the path, surface 0.30..0.60 m clear of the body (y -0.40..+0.10)
        rp = r.uni(0.10, 0.25);
        a.rho = r.uni(0.3, 0.9);
        const double gap = r.uni(0.30, 0.60);
        yc = r.chance(0.5) ? 0.10 + gap + rp : -0.40 - gap - rp;
        a.bandLo = yc - rp;
        a.bandHi = yc + rp;
      }
      sc.s.push_back(makeCylinder(Src::Obstacle, a.rho, rp, yc, rp, 0.0, 3.0));
      if (cond == Cond::BodyPath) {
        a.bandLo = -0.40;
        a.bandHi = 0.10;
      }
      break;
    }
    case Obs::DoorChest:
    case Obs::DoorHead: {
      const bool head = cls == Obs::DoorHead;
      double wd = 0, al = 0, reach = 0;
      do {
        wd = head ? r.uni(0.30, 0.50) : r.uni(0.40, 0.60);
        al = r.uni(30, 90) * kDeg;
        reach = wd * std::sin(al);
      } while (reach < 0.30);
      const double e = r.uni(0.05, std::min(0.25, reach - 0.20));   // edge beyond the wrist line
      const double side = r.sign(), s = r.sign(), yw = reach - e;  // hinge |y|
      const V3 hinge{0, side * yw, 0};
      const V3 dir{s * std::cos(al), -side * std::sin(al), 0};
      const double z0 = head ? scale * r.uni(1.35, 1.60) : 0.10, z1 = head ? z0 + 0.70 * scale : 2.0 * scale;
      a.rho = r.uni(0.15, 0.85);
      const V3 c = hinge + dir * (wd / 2);
      sc.s.push_back(makeBox(Src::Obstacle, a.rho, V3{c.x, c.y, (z0 + z1) / 2}, std::atan2(dir.y, dir.x),
                             V3{wd / 2, 0.009, (z1 - z0) / 2}));
      // cabinet row starting at the door opening, and the room wall behind it
      const double depth = head ? 0.32 : 0.60, xs = std::min(0.0, s * wd);
      const double cr = r.uni(0.2, 0.85);
      sc.s.push_back(makeBox(Src::Wall, cr, V3{xs + 2.0, side * (yw + depth / 2), (z0 + z1) / 2}, 0,
                             V3{2.0, depth / 2, (z1 - z0) / 2}));
      sc.s.push_back(makeBox(Src::Wall, r.uni(0.4, 0.9), V3{0, side * (yw + depth + 0.1), 1.6}, 0, V3{40, 0.1, 1.6}));
      sideWalls = false;
      if (head) a.zRef = z0 + 0.03;
      a.head = head;
      break;
    }
    case Obs::Sign: {
      const double wdt = r.uni(0.4, 1.0), ht = r.uni(0.25, 0.6), z0 = scale * r.uni(1.35, 1.80);
      const double g = r.uni(-20, 20) * kDeg, yc = r.uni(-(wdt / 2 - 0.12), wdt / 2 - 0.12);
      a.rho = r.logUni(0.06, 0.9);
      sc.s.push_back(makeBox(Src::Obstacle, a.rho, V3{0.005, yc, z0 + ht / 2}, g, V3{0.005, wdt / 2, ht / 2}));
      a.zRef = z0 + 0.03;
      a.head = true;
      break;
    }
    case Obs::Glass: {
      const double g = r.uni(-20, 20) * kDeg;
      a.rho = 0;
      sc.s.push_back(makeBox(Src::Obstacle, 0.0, V3{0.005, r.uni(-0.3, 0.3), 1.1}, g, V3{0.005, 1.2, 1.1}, true));
      endWall = true;
      break;
    }
  }
  a.obstacle = int(sc.s.size()) - 1;
  if (cls == Obs::DoorChest || cls == Obs::DoorHead) a.obstacle = int(sc.s.size()) - 3;
  if (endWall) {
    const double xe = outdoor ? r.uni(3.0, 10.0) : r.uni(1.5, 5.0);
    sc.s.push_back(makeBox(Src::Wall, r.uni(0.3, 0.9), V3{xe + 0.1, 0, 1.6}, 0, V3{0.1, 8, 1.6}));
  }
  if (sideWalls) {
    const double wdt = r.uni(1.8, 3.5), yc = -0.15 + r.uni(-0.2, 0.2), rho = r.uni(0.4, 0.9);
    sc.s.push_back(makeBox(Src::Wall, rho, V3{0, yc + wdt / 2 + 0.1, 1.6}, 0, V3{40, 0.1, 1.6}));
    sc.s.push_back(makeBox(Src::Wall, rho, V3{0, yc - wdt / 2 - 0.1, 1.6}, 0, V3{40, 0.1, 1.6}));
  }
  return a;
}

// Front of the obstacle along the walking direction, over the lateral band it must be in.
double obstacleFront(const Approach& a) {
  const Surface& f = a.scene.s[size_t(a.obstacle)];
  double best = 1e9, t = 0, c = 0;
  for (double y = a.bandLo; y <= a.bandHi + 1e-9; y += 0.01)
    if (intersect(f, V3{-30, y, a.zRef}, V3{1, 0, 0}, t, c)) best = std::min(best, -30 + t);
  return best;
}

void shiftX(Scene& sc, double dx) {
  for (Surface& f : sc.s)
    if (f.kind == Surface::Kind::Box || f.kind == Surface::Kind::Cylinder) f.c.x += dx;
}

Env envFor(Cond cond, Rng& r) {
  Env e;
  e.pInvalid = r.uni(0.005, 0.05);
  e.pMiss = r.uni(0.0, 0.02);
  e.outagePerS = 1.0 / 60.0;
  switch (cond) {
    case Cond::Overcast: e.ambient = r.uni(4.0, 8.0); e.pSpurious = 0.003; break;
    case Cond::Sun: e.ambient = kSunAmbient; e.pSpurious = 0.005; break;
    default: e.ambient = r.uni(0.0, 0.6); e.pSpurious = 0.001; break;
  }
  return e;
}

// Why a trial missed, in this order: the obstacle gave fewer than two valid returns before the
// deadline (no filter that confirms with two readings can succeed: the physical ceiling); its
// readings were taken for floor / ceiling; neither a closing-speed fit nor a reading below the hard
// floor came in time (edge_late); the fast-move gate, the pointing-down gate or stale data blanked
// the window near the end; only one usable reading below the hard floor; other.
enum Reason : uint8_t { kOk = 0, kNoReturn, kEdgeLate, kRejected, kSwing, kDown, kStale, kOneSample, kLate, kReasonCount };
const char* reasonName(int r) {
  static const char* n[kReasonCount] = {"ok", "lt2_returns_before_deadline", "no_ttc_fit_and_edge_late", "floor_ceiling_rejected",
                                        "fast_move_gate", "pointing_down", "stale", "one_sample", "late_other"};
  return n[r];
}

struct TrialResult {
  int cls = 0;
  bool head = false, success = false, headSuccess = false, anyCue = false, detectable = false, firstByTtc = false;
  bool anyObstacleUrgent = false;
  double v = 0, rho = 0, amp = 0, firstUrgentDh = -1, firstCueDh = -1, firstEdgeDh = -1;
  int spuriousUrgent = 0;
  uint8_t reason = kOk;
  uint64_t mismatches = 0;
};

// ideal: diagnostic only - no sensor noise, junk, lost samples or ambient light, and a steady arm
// (pitch swing +-10 deg, no step harmonic, yaw, roll or quick moves). What is left is geometry,
// the 20 Hz sampling and the ranger's own filter.
// deadlineMm: the wrist must still be this far (horizontally) from the obstacle at the first urgent
// cue. Fixed per profile (the previous design's urgentMm - 0.2 m), whatever the config under test.
TrialResult runApproachTrial(const Design& cfg, const RayGrid& g, Obs cls, Cond cond, uint64_t seed,
                             bool ideal, int deadlineMm) {
  Rng r(seed);
  const double scale = cfg.sensorHeightMm() / 1000.0;
  Wearer w = makeWearer(r, scale);
  const double quickRate = r.uni(1.0 / 60.0, 1.0 / 15.0);
  if (ideal) {
    w.a1 = 10;
    w.a2 = w.b1 = w.rollAmp = w.wA[0] = w.wA[1] = 0;
  } else {
    addQuickMoves(w, r, -3.0, 20.0, quickRate);
  }
  Approach a = buildApproach(cls, cond, scale, w.hRaised, r);
  V3 p0, ax0;
  w.pose(0.0, p0, ax0);
  const double d0 = r.uni(5.0, 6.5);
  shiftX(a.scene, p0.x + d0 - obstacleFront(a));
  const double front = obstacleFront(a);
  Env env = envFor(cond, r);
  if (ideal) env = Env{0, 0, 0, 0, 0};
  Sim sim(cfg, w, &a.scene, env, g, r.next(), -3.0);

  TrialResult tr;
  tr.cls = int(cls);
  tr.head = a.head;
  tr.v = w.v;
  tr.rho = a.rho;
  tr.amp = w.a1;
  const double urgent = cfg.urgentMm() / 1000.0, deadline = deadlineMm / 1000.0;
  const double headDeadline = deadline - 0.35 * scale;
  const double tEnd = d0 / w.v + 2.0;
  int visNear = 0, visAny = 0, accepted = 0, rejected = 0, swing = 0, down = 0, stale = 0, returns = 0;
  while (sim.t() < tEnd) {
    const Tick k = sim.step();
    const double dh = front - sim.pos().x;
    if (dh <= 0) break;
    if (sim.t() < 0) continue;
    if (k.urgentCue) {
      if (k.filtSrc == Src::Obstacle) {
        tr.anyObstacleUrgent = true;
        if (tr.firstUrgentDh < 0) {
          tr.firstUrgentDh = dh;
          tr.firstByTtc = k.cue.urgentByTtc;
        }
      } else {
        ++tr.spuriousUrgent;
      }
    }
    if (k.cue.pulse && k.filtSrc == Src::Obstacle && tr.firstCueDh < 0) tr.firstCueDh = dh;
    if (k.sample && k.tof.src == Src::Obstacle && k.tof.s.status == 0 && k.tof.s.mm < cfg.urgentMm() && tr.firstEdgeDh < 0)
      tr.firstEdgeDh = dh;
    if (dh >= deadline) {
      if (k.sample && k.tof.src == Src::Obstacle && k.tof.s.status == 0) ++returns;
      if (k.sample && k.tof.src == Src::Obstacle && k.tof.s.status == 0 && dh <= urgent + 1.0) ++visAny;
      if (k.sample && k.tof.src == Src::Obstacle && k.tof.s.status == 0 && k.tof.s.mm < cfg.urgentMm()) {
        ++visNear;
        if (k.push == Push::Target) ++accepted;
        if (k.push == Push::Rejected) ++rejected;
      }
      if (dh <= urgent + 0.3) {
        swing += k.cue.suppressed == ObstacleSuppress::Swinging;
        down += k.cue.suppressed == ObstacleSuppress::PointingDown;
        stale += k.cue.suppressed == ObstacleSuppress::Stale;
      }
    }
  }
  tr.success = tr.firstUrgentDh >= deadline;
  tr.headSuccess = tr.firstUrgentDh >= headDeadline;
  tr.anyCue = tr.firstCueDh >= deadline;
  tr.mismatches = sim.mismatches;
  tr.detectable = returns >= 2;
  (void)visAny;
  if (!tr.success) {
    tr.reason = returns < 2                     ? kNoReturn
                : visNear == 0                  ? kEdgeLate
                : accepted == 0 && rejected > 0 ? kRejected
                : swing > 0                     ? kSwing
                : down > 0                      ? kDown
                : stale > 0                     ? kStale
                : accepted <= 1                 ? kOneSample
                                                : kLate;
  }
  return tr;
}

// ---------------- false-alarm sessions ----------------
struct Person {
  double x0, y0, vx, vy, t0, t1, r, h, rho;
};

struct FaResult {
  double seconds = 0;
  int alarms = 0, alarmsTtc = 0, events = 0, nearOnsets = 0;
  int byCause[kSrcCount] = {};
  double supSwing = 0, supDown = 0, supStale = 0;
  uint64_t mismatches = 0;
};

FaResult runFaSession(const Design& cfg, const RayGrid& g, uint64_t seed, double duration) {
  Rng r(seed);
  const double scale = cfg.sensorHeightMm() / 1000.0;
  Wearer w = makeWearer(r, scale);
  // arm: raised (scanning) or hanging, with transitions; some lowerings are slow (< 150 deg/s)
  w.startRaised = r.chance(0.6);
  bool raised = w.startRaised;
  for (double t = r.uni(2.0, 30.0); t < duration;) {
    const double dur = r.uni(0.4, 1.2);
    raised = !raised;
    w.changes.push_back(ArmChange{t, dur, raised});
    t += dur + r.uni(4.0, 40.0);
  }
  addQuickMoves(w, r, -3.0, duration, r.uni(1.0 / 60.0, 1.0 / 15.0));

  Scene scene;
  std::vector<Person> people;
  size_t baseCount = 0;
  Env env = envFor(Cond::Indoor, r);
  Sim sim(cfg, w, &scene, env, g, r.next(), -3.0);
  sim.beforeTof = [&](double tm) {
    scene.s.resize(baseCount);
    for (const Person& p : people)
      if (tm >= p.t0 && tm <= p.t1)
        scene.s.push_back(makeCylinder(Src::Person, p.rho, p.x0 + p.vx * (tm - p.t0), p.y0 + p.vy * (tm - p.t0), p.r, 0, p.h));
  };
  auto sensorX = [&](double t) {
    V3 p, a;
    sim.wearer().pose(t, p, a);
    return p.x;
  };
  auto newSegment = [&](double t0, double t1) {
    scene.s.clear();
    people.clear();
    const double x = sensorX(t0), u = r.uni();
    Env e = envFor(Cond::Indoor, r);
    const double kMargin = 2.5 + 0.3;   // people's surface stays beyond 2.5 m (+0.3 m arm reach)
    if (u < 0.45) {   // corridor
      const double wdt = r.uni(1.8, 3.2), yc = r.uni(-(wdt / 2 - 0.7), wdt / 2 - 0.7), rho = r.uni(0.4, 0.9);
      scene.s.push_back(makeFloor(r.uni(0.15, 0.6)));
      const double hc = r.uni(2.4, 3.0), rc = r.uni(0.6, 0.9);
      scene.s.push_back(makeCeiling(hc, rc));
      scene.s.push_back(makeBox(Src::Wall, rho, V3{x + 400, yc + wdt / 2 + 0.1, 1.6}, 0, V3{420, 0.1, 1.6}));
      scene.s.push_back(makeBox(Src::Wall, rho, V3{x + 400, yc - wdt / 2 - 0.1, 1.6}, 0, V3{420, 0.1, 1.6}));
      if (r.chance(0.4)) {   // someone walking ahead at the same pace, 2.8..4 m away
        const double pr = r.uni(0.18, 0.25);
        people.push_back(Person{x + r.uni(kMargin, 4.0) + pr, yc + r.uni(-0.3, 0.3), sim.wearer().v, 0, t0, t1, pr,
                                r.uni(1.55, 1.9), r.uni(0.1, 0.7)});
      }
    } else {          // hall or outdoors
      const bool hall = u < 0.7;
      scene.s.push_back(makeFloor(hall ? r.uni(0.15, 0.6) : r.uni(0.08, 0.3)));
      if (hall) {
        const double hc = r.uni(3.0, 6.0), rc = r.uni(0.5, 0.9);
        scene.s.push_back(makeCeiling(hc, rc));
      }
      if (!hall && r.chance(0.5)) {
        e.ambient = r.uni(4.0, 8.0);
        e.pSpurious = 0.003;
      }
      const double vw = sim.wearer().v;
      for (double t = t0 + r.expo(1.0 / r.uni(5, 20)); t < t1; t += r.expo(1.0 / 12.0)) {
        const double pr = r.uni(0.18, 0.25), ph = r.uni(1.55, 1.9), prho = r.uni(0.1, 0.7), kind = r.uni();
        if (kind < 0.6) {   // walking past, same or opposite way, laterally beyond the margin
          const double y = r.sign() * (kMargin + pr + r.uni(0, 3));
          const double vx = r.chance(0.5) ? vw * r.uni(0.7, 1.3) : -r.uni(1.0, 1.5);
          people.push_back(Person{sensorX(t) + (vx > 0 ? r.uni(-5, 10) : r.uni(6, 12)), y, vx, 0, t, t + 20, pr, ph, prho});
        } else {            // crossing far enough ahead that the closest approach stays > margin
          const double up = r.uni(1.0, 1.5), tc = t + r.uni(3, 6);
          const double dd = (kMargin + pr) * std::sqrt(vw * vw + up * up) / up + r.uni(0, 2);
          const double sgn = r.sign();
          people.push_back(Person{sensorX(tc) + dd, -sgn * up * 8.0, 0, sgn * up, tc - 8.0, tc + 8.0, pr, ph, prho});
        }
      }
    }
    baseCount = scene.s.size();
    e.pInvalid = sim.env.pInvalid;
    e.pMiss = sim.env.pMiss;
    sim.env = e;
  };

  FaResult fr;
  double segEnd = -3.0, lastUrgentCue = -1e9;
  ObstacleZone prev = ObstacleZone::Unknown;
  while (sim.t() < duration) {
    if (sim.t() >= segEnd) {
      const double t1 = std::min(duration, sim.t() + r.uni(60, 240));
      newSegment(sim.t(), t1);
      segEnd = t1;
    }
    const Tick k = sim.step();
    if (sim.t() < 0) {
      prev = k.cue.zone;
      continue;
    }
    fr.seconds += 0.005;
    if (k.urgentCue) {
      if (sim.t() - lastUrgentCue > 1.0) {   // a new urgent alarm the wearer feels
        ++fr.alarms;
        fr.alarmsTtc += k.cue.urgentByTtc;
        ++fr.byCause[int(k.filtSrc)];
      }
      lastUrgentCue = sim.t();
    }
    fr.events += k.cue.urgentEvent;
    if (k.cue.zoneChanged && k.cue.zone == ObstacleZone::Near && prev != ObstacleZone::Urgent) ++fr.nearOnsets;
    fr.supSwing += k.cue.suppressed == ObstacleSuppress::Swinging ? 0.005 : 0;
    fr.supDown += k.cue.suppressed == ObstacleSuppress::PointingDown ? 0.005 : 0;
    fr.supStale += k.cue.suppressed == ObstacleSuppress::Stale ? 0.005 : 0;
    prev = k.cue.zone;
  }
  fr.mismatches = sim.mismatches;
  return fr;
}

// ---------------- statistics ----------------
struct Ci {
  double p, lo, hi;
};
Ci wilson(int k, int n) {
  if (n == 0) return {0, 0, 1};
  const double z = 1.959963984540054, p = double(k) / n, z2 = z * z;
  const double den = 1 + z2 / n, c = (p + z2 / (2.0 * n)) / den;
  const double h = z * std::sqrt(p * (1 - p) / n + z2 / (4.0 * n * n)) / den;
  return {p, std::max(0.0, c - h), std::min(1.0, c + h)};
}
// One-sided 95 % upper bound of a Poisson mean given k events: P(X <= k | lambda) = 0.05.
double poissonUpper95(int k) {
  auto cdf = [k](double lam) {
    double term = std::exp(-lam), sum = term;
    for (int i = 1; i <= k; ++i) {
      term *= lam / i;
      sum += term;
    }
    return sum;
  };
  double lo = 0, hi = k + 10.0 + 10.0 * std::sqrt(k + 1.0);
  for (int i = 0; i < 200; ++i) {
    const double mid = (lo + hi) / 2;
    (cdf(mid) > 0.05 ? lo : hi) = mid;
  }
  return hi;
}
double pct(std::vector<double> v, double q) {
  if (v.empty()) return -1;
  std::sort(v.begin(), v.end());
  const size_t i = size_t(std::min<double>(double(v.size() - 1), std::floor(q * double(v.size() - 1) + 0.5)));
  return v[i];
}

template <class F>
void parallelFor(int n, int threads, F f) {
  std::atomic<int> next{0};
  std::vector<std::thread> ts;
  for (int k = 0; k < threads; ++k)
    ts.emplace_back([&] {
      for (int i; (i = next.fetch_add(1)) < n;) f(i);
    });
  for (std::thread& t : ts) t.join();
}

struct Prop {
  int k = 0, n = 0;
  void add(bool s) {
    ++n;
    k += s ? 1 : 0;
  }
};

struct DetAgg {
  Prop all, any, headBased, byCls[kObsCount], anyByCls[kObsCount], chest, head, byRho[3], bySpeed[3], byAmp[3];
  Prop detectable, detectableByCls[kObsCount], obstacleUrgent, givenDetectable;
  int reasons[kReasonCount] = {};
  int reasonsByCls[kObsCount][kReasonCount] = {};
  int spurious = 0, byTtc = 0;
  uint64_t mismatches = 0;
  std::vector<double> dh, ttc, edgeDh, edgeToCue;
};

DetAgg aggregate(const std::vector<TrialResult>& v) {
  DetAgg a;
  for (const TrialResult& t : v) {
    a.all.add(t.success);
    a.any.add(t.anyCue || t.success);
    a.byCls[t.cls].add(t.success);
    a.anyByCls[t.cls].add(t.anyCue || t.success);
    a.detectable.add(t.detectable);
    if (t.detectable) a.givenDetectable.add(t.success);
    a.detectableByCls[t.cls].add(t.detectable);
    a.obstacleUrgent.add(t.anyObstacleUrgent);
    (t.head ? a.head : a.chest).add(t.success);
    if (t.head) a.headBased.add(t.headSuccess);
    a.byRho[t.rho < 0.15 ? 0 : t.rho < 0.5 ? 1 : 2].add(t.success);
    a.bySpeed[t.v < 1.0 ? 0 : t.v < 1.2 ? 1 : 2].add(t.success);
    a.byAmp[t.amp < 15 ? 0 : t.amp < 20 ? 1 : 2].add(t.success);
    ++a.reasons[t.reason];
    ++a.reasonsByCls[t.cls][t.reason];
    if (t.firstEdgeDh >= 0) a.edgeDh.push_back(t.firstEdgeDh);
    if (t.firstEdgeDh >= 0 && t.firstUrgentDh >= 0) a.edgeToCue.push_back(t.firstEdgeDh - t.firstUrgentDh);
    a.spurious += t.spuriousUrgent > 0 ? 1 : 0;
    a.byTtc += t.success && t.firstByTtc ? 1 : 0;
    a.mismatches += t.mismatches;
    if (t.firstUrgentDh >= 0) {
      a.dh.push_back(t.firstUrgentDh);
      a.ttc.push_back(t.firstUrgentDh / t.v);
    }
  }
  return a;
}

// ---------------- report ----------------
// The deadline is the previous design's urgentMm - 0.2 m, kept fixed so both designs (and every
// operating point) are scored against the same requirement.
struct Profile {
  const char* name;
  ObstacleConfig cfg;        // the code under test (time-to-contact design)
  prev::ObstacleConfig old;  // the previous design (tests/media/obstacle_ranger_prev.h)
  int deadlineMm;
  Design current() const { return Design{false, cfg, old}; }
  Design previous() const { return Design{true, cfg, old}; }
};

struct DesignReport {
  DetAgg main, overcast, sun, glass, bodyPath, passBy, idealWall;
  FaResult fa;
};

struct ProfileReport {
  Profile p;
  DesignReport cur, prev;
  int faSessions = 0;
};

struct Variant {   // operating point for the standard profile (same trials and sessions)
  std::string name;
  Design cfg;
  DetAgg main, passBy;
  FaResult fa;
};

DetAgg runDetSet(const Design& cfg, const RayGrid& grid, uint64_t seed, int profile, Cond cond, int n, int setId,
                 int threads, int deadlineMm, bool ideal = false) {
  std::vector<TrialResult> res(size_t(std::max(0, n)));
  parallelFor(n, threads, [&](int i) {
    static const Obs mix[8] = {Obs::Wall, Obs::Wall, Obs::Pole, Obs::Pole, Obs::DoorChest, Obs::DoorHead, Obs::Sign, Obs::Sign};
    const Obs cls = ideal                    ? Obs::Wall
                    : cond == Cond::Glass    ? Obs::Glass
                    : cond == Cond::BodyPath ? Obs::Pole
                    : cond == Cond::PassBy   ? Obs::Pole
                                             : mix[i % 8];
    res[size_t(i)] = runApproachTrial(cfg, grid, cls, cond, streamSeed(seed, uint64_t(profile), uint64_t(setId), uint64_t(i)), ideal,
                                      deadlineMm);
  });
  return aggregate(res);
}

FaResult runFaSet(const Design& cfg, const RayGrid& grid, uint64_t seed, int profile, int sessions, int threads) {
  std::vector<FaResult> fa(static_cast<size_t>(sessions));
  parallelFor(sessions, threads, [&](int i) {
    fa[size_t(i)] = runFaSession(cfg, grid, streamSeed(seed, uint64_t(profile), 99, uint64_t(i)), 600.0);
  });
  FaResult sum;
  for (const FaResult& f : fa) {
    sum.seconds += f.seconds;
    sum.alarms += f.alarms;
    sum.alarmsTtc += f.alarmsTtc;
    sum.events += f.events;
    sum.nearOnsets += f.nearOnsets;
    for (int k = 0; k < kSrcCount; ++k) sum.byCause[k] += f.byCause[k];
    sum.supSwing += f.supSwing;
    sum.supDown += f.supDown;
    sum.supStale += f.supStale;
    sum.mismatches += f.mismatches;
  }
  return sum;
}

DesignReport runDesign(const Design& cfg, const RayGrid& grid, uint64_t seed, int pi, int deadlineMm, int trials, int side,
                       int sessions, int threads) {
  DesignReport d;
  d.main = runDetSet(cfg, grid, seed, pi, Cond::Indoor, trials, 0, threads, deadlineMm);
  d.overcast = runDetSet(cfg, grid, seed, pi, Cond::Overcast, side, 1, threads, deadlineMm);
  d.sun = runDetSet(cfg, grid, seed, pi, Cond::Sun, side, 2, threads, deadlineMm);
  d.glass = runDetSet(cfg, grid, seed, pi, Cond::Glass, side / 2, 3, threads, deadlineMm);
  d.bodyPath = runDetSet(cfg, grid, seed, pi, Cond::BodyPath, side, 4, threads, deadlineMm);
  d.idealWall = runDetSet(cfg, grid, seed, pi, Cond::Indoor, side, 5, threads, deadlineMm, true);
  d.passBy = runDetSet(cfg, grid, seed, pi, Cond::PassBy, side, 6, threads, deadlineMm);
  d.fa = runFaSet(cfg, grid, seed, pi, sessions, threads);
  return d;
}

uint64_t mismatchesOf(const DesignReport& d) {
  return d.main.mismatches + d.overcast.mismatches + d.sun.mismatches + d.glass.mismatches + d.bodyPath.mismatches +
         d.passBy.mismatches + d.idealWall.mismatches + d.fa.mismatches;
}

std::string fmt(const char* f, ...) __attribute__((format(printf, 1, 2)));
std::string fmt(const char* f, ...) {
  char buf[1024];
  va_list ap;
  va_start(ap, f);
  std::vsnprintf(buf, sizeof buf, f, ap);
  va_end(ap);
  return buf;
}

std::string propJson(const Prop& p) {
  const Ci c = wilson(p.k, p.n);
  return fmt("{\"k\": %d, \"n\": %d, \"rate\": %.4f, \"ci95\": [%.4f, %.4f]}", p.k, p.n, c.p, c.lo, c.hi);
}

std::string detJson(const DetAgg& a, bool full) {
  std::string s = "{\"urgent_before_deadline\": " + propJson(a.all) +
                  ", \"any_obstacle_cue_before_deadline\": " + propJson(a.any) +
                  ", \"obstacle_gave_2_returns_before_deadline\": " + propJson(a.detectable) +
                  ", \"urgent_before_deadline_given_2_returns\": " + propJson(a.givenDetectable) +
                  ", \"any_obstacle_urgent_cue\": " + propJson(a.obstacleUrgent);
  s += fmt(", \"trials_with_non_obstacle_urgent_cue\": %d", a.spurious);
  if (full) {
    s += fmt(", \"successes_first_cue_by_ttc\": %d", a.byTtc);
    s += ", \"by_class\": {";
    for (int i = 0; i < kObsCount - 1; ++i) s += fmt("%s\"%s\": ", i ? ", " : "", obsName(i)) + propJson(a.byCls[i]);
    s += "}, \"any_cue_by_class\": {";
    for (int i = 0; i < kObsCount - 1; ++i) s += fmt("%s\"%s\": ", i ? ", " : "", obsName(i)) + propJson(a.anyByCls[i]);
    s += "}, \"two_returns_before_deadline_by_class\": {";
    for (int i = 0; i < kObsCount - 1; ++i) s += fmt("%s\"%s\": ", i ? ", " : "", obsName(i)) + propJson(a.detectableByCls[i]);
    s += "}, \"chest_height\": " + propJson(a.chest) + ", \"head_height\": " + propJson(a.head);
    s += ", \"head_height_head_deadline\": " + propJson(a.headBased);
    s += ", \"by_reflectivity\": {\"lt_0.15\": " + propJson(a.byRho[0]) + ", \"0.15_0.5\": " + propJson(a.byRho[1]) +
         ", \"ge_0.5\": " + propJson(a.byRho[2]) + "}";
    s += ", \"by_speed_mps\": {\"0.8_1.0\": " + propJson(a.bySpeed[0]) + ", \"1.0_1.2\": " + propJson(a.bySpeed[1]) +
         ", \"1.2_1.4\": " + propJson(a.bySpeed[2]) + "}";
    s += ", \"by_pitch_swing_deg\": {\"10_15\": " + propJson(a.byAmp[0]) + ", \"15_20\": " + propJson(a.byAmp[1]) +
         ", \"20_25\": " + propJson(a.byAmp[2]) + "}";
    s += ", \"miss_reasons\": {";
    for (int i = 1; i < kReasonCount; ++i) s += fmt("%s\"%s\": %d", i > 1 ? ", " : "", reasonName(i), a.reasons[i]);
    s += "}";
    s += ", \"miss_reasons_by_class\": {";
    for (int c = 0; c < kObsCount - 1; ++c) {
      s += fmt("%s\"%s\": {", c ? ", " : "", obsName(c));
      for (int i = 1; i < kReasonCount; ++i) s += fmt("%s\"%s\": %d", i > 1 ? ", " : "", reasonName(i), a.reasonsByCls[c][i]);
      s += "}";
    }
    s += "}";
    s += fmt(", \"first_urgent_cue_horizontal_m\": {\"p5\": %.3f, \"median\": %.3f, \"p95\": %.3f}", pct(a.dh, 0.05),
             pct(a.dh, 0.5), pct(a.dh, 0.95));
    s += fmt(", \"first_urgent_cue_time_to_contact_s\": {\"p5\": %.3f, \"median\": %.3f, \"p95\": %.3f}", pct(a.ttc, 0.05),
             pct(a.ttc, 0.5), pct(a.ttc, 0.95));
  }
  return s + "}";
}

std::string faJson(const FaResult& f, int sessions) {
  const double tenMin = f.seconds / 600.0, ub = poissonUpper95(f.alarms) / tenMin;
  std::string s = fmt("{\"hours\": %.2f, \"sessions\": %d, \"urgent_alarms\": %d, \"urgent_alarms_by_ttc\": %d, \"urgent_events\": %d, "
                      "\"per_10min\": %.4f, \"per_10min_upper95\": %.4f, \"target_met\": %s, \"causes\": {",
                      f.seconds / 3600.0, sessions, f.alarms, f.alarmsTtc, f.events, f.alarms / tenMin, ub, ub <= 1.0 ? "true" : "false");
  bool first = true;
  for (int k = 0; k < kSrcCount; ++k)
    if (f.byCause[k]) {
      s += fmt("%s\"%s\": %d", first ? "" : ", ", srcName(k), f.byCause[k]);
      first = false;
    }
  s += fmt("}, \"near_onsets_per_10min\": %.2f, \"suppressed_fraction\": {\"fast_move\": %.4f, \"pointing_down\": %.4f, \"stale\": %.4f}}",
           f.nearOnsets / tenMin, f.supSwing / f.seconds, f.supDown / f.seconds, f.supStale / f.seconds);
  return s;
}

void printDet(const char* label, const DetAgg& a) {
  const Ci c = wilson(a.all.k, a.all.n), ca = wilson(a.any.k, a.any.n);
  std::printf("  %-34s n=%5d  urgent in time %5.1f%% [%5.1f, %5.1f]   any cue %5.1f%% [%5.1f, %5.1f]\n", label, a.all.n,
              100 * c.p, 100 * c.lo, 100 * c.hi, 100 * ca.p, 100 * ca.lo, 100 * ca.hi);
}

void printFa(const char* label, const FaResult& f) {
  const double tenMin = f.seconds / 600.0, rate = f.alarms / tenMin, ub = poissonUpper95(f.alarms) / tenMin;
  std::printf("  %s false alarms target <=1/10 min: %s  %.1f h, %d urgent alarms (%d by TTC, %d events) = %.3f / 10 min, 95%% upper %.3f\n",
              label, ub <= 1.0 ? "MET" : rate > 1.0 ? "NOT MET" : "UNDECIDED", f.seconds / 3600.0, f.alarms, f.alarmsTtc, f.events,
              rate, ub);
  std::printf("    causes:");
  for (int k = 0; k < kSrcCount; ++k)
    if (f.byCause[k]) std::printf(" %s %d", srcName(k), f.byCause[k]);
  std::printf(";  near-zone onsets %.1f / 10 min; suppressed: fast move %.1f%%, pointing down %.1f%%, stale %.1f%%\n",
              f.nearOnsets / tenMin, 100 * f.supSwing / f.seconds, 100 * f.supDown / f.seconds, 100 * f.supStale / f.seconds);
}

void printClasses(const DetAgg& a) {
  for (int i = 0; i < kObsCount - 1; ++i) {
    const Ci ci = wilson(a.byCls[i].k, a.byCls[i].n);
    std::printf("    %-12s n=%4d %5.1f%% [%5.1f, %5.1f]   any cue %5.1f%%   >=2 returns before deadline %5.1f%%\n", obsName(i),
                a.byCls[i].n, 100 * ci.p, 100 * ci.lo, 100 * ci.hi, 100 * wilson(a.anyByCls[i].k, a.anyByCls[i].n).p,
                100 * wilson(a.detectableByCls[i].k, a.detectableByCls[i].n).p);
  }
}

void printPassBy(const DetAgg& a) {
  const Ci c = wilson(a.obstacleUrgent.k, a.obstacleUrgent.n);
  const Ci an = wilson(a.any.k, a.any.n), dt = wilson(a.detectable.k, a.detectable.n);
  std::printf("  %-34s n=%5d  urgent cue for it %5.1f%% [%5.1f, %5.1f] (nuisance); any cue %.1f%%, seen %.1f%%\n",
              "pillar passed 0.30-0.60 m clear", a.obstacleUrgent.n, 100 * c.p, 100 * c.lo, 100 * c.hi, 100 * an.p, 100 * dt.p);
}

}  // namespace

int main(int argc, char** argv) {
  uint64_t seed = kFinalSeed;
  int trials = 2500, side = 1000, threads = int(std::max(1u, std::thread::hardware_concurrency()));
  double hours = 12.0;
  bool withPrev = true, withVariants = true;
  std::string json = "release/reports/obstacle-sim-benchmark.json";
  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    auto val = [&]() -> const char* {
      if (i + 1 >= argc) {
        std::fprintf(stderr, "missing value for %s\n", a.c_str());
        std::exit(2);
      }
      return argv[++i];
    };
    if (a == "--seed") seed = std::strtoull(val(), nullptr, 0);
    else if (a == "--dev") seed = kDevSeed;
    else if (a == "--trials") trials = std::atoi(val());
    else if (a == "--side") side = std::atoi(val());
    else if (a == "--hours") hours = std::atof(val());
    else if (a == "--threads") threads = std::max(1, std::atoi(val()));
    else if (a == "--json") json = val();
    else if (a == "--no-json") json.clear();
    else if (a == "--no-prev") withPrev = false;
    else if (a == "--no-variants") withVariants = false;
    else {
      std::fprintf(stderr, "unknown option %s\n", a.c_str());
      return 2;
    }
  }

  const RayGrid grid;
  const Profile profiles[] = {
      {"standard", ObstacleConfig::standard(), prev::ObstacleConfig::standard(), 600},
      {"child", ObstacleConfig::child(), prev::ObstacleConfig::child(), 800},
      {"senior", ObstacleConfig::senior(), prev::ObstacleConfig::senior(), 800},
      {"expert", ObstacleConfig::expert(), prev::ObstacleConfig::expert(), 400}};
  const int sessions = std::max(1, int(std::lround(hours * 6.0)));
  std::vector<ProfileReport> reports;
  for (int pi = 0; pi < 4; ++pi) {
    ProfileReport rep;
    rep.p = profiles[pi];
    rep.cur = runDesign(rep.p.current(), grid, seed, pi, rep.p.deadlineMm, trials, side, sessions, threads);
    if (withPrev) rep.prev = runDesign(rep.p.previous(), grid, seed, pi, rep.p.deadlineMm, trials, side, sessions, threads);
    rep.faSessions = sessions;
    reports.push_back(rep);
  }
  // Operating points (standard profile, same trials and sessions, deadline 0.60 m), reported, not
  // shipped: the horizon (earlier warnings vs nuisance) and stableDps (how much of the swing feeds
  // the closing-speed fit vs rotation artefacts). Shipped: ttcHorizonMs 1500, stableDps 150.
  std::vector<Variant> variants;
  if (withVariants) {
    for (uint16_t h : {1000, 2000}) {
      Design d = profiles[0].current();
      d.cur.ttcHorizonMs = h;
      variants.push_back(Variant{fmt("ttcHorizonMs %u", unsigned(h)), d, {}, {}, {}});
    }
    for (uint16_t sd : {100, 250}) {
      Design d = profiles[0].current();
      d.cur.stableDps = sd;
      variants.push_back(Variant{fmt("stableDps %u", unsigned(sd)), d, {}, {}, {}});
    }
    for (Variant& v : variants) {
      v.main = runDetSet(v.cfg, grid, seed, 0, Cond::Indoor, trials, 0, threads, profiles[0].deadlineMm);
      v.passBy = runDetSet(v.cfg, grid, seed, 0, Cond::PassBy, side, 6, threads, profiles[0].deadlineMm);
      v.fa = runFaSet(v.cfg, grid, seed, 0, sessions, threads);
    }
  }

  // ---- table ----
  std::printf("obstacle_sim_benchmark: seed %llu%s, %d main + %d per side condition trials per profile, %.1f h walking per profile\n",
              (unsigned long long)seed,
              seed == kFinalSeed ? " (final)" : seed == kOldFinalSeed ? " (old final, seen)" : seed == kDevSeed ? " (dev)" : "", trials,
              side, hours);
  uint64_t mism = 0;
  for (const ProfileReport& r : reports) {
    const ObstacleConfig& c = r.p.cfg;
    const DetAgg& a = r.cur.main;
    std::printf("\n== %s: time to contact <= %.1f s or closer than %.2f m; deadline %.2f m (wrist, horizontal) ==\n", r.p.name,
                c.ttcHorizonMs / 1000.0, c.urgentMm / 1000.0, r.p.deadlineMm / 1000.0);
    const Ci m = wilson(a.all.k, a.all.n);
    std::printf("  detection target >=95%%: %s (%.1f%%, 95%% CI %.1f..%.1f)\n", m.lo >= 0.95 ? "MET" : m.hi < 0.95 ? "NOT MET" : "UNDECIDED",
                100 * m.p, 100 * m.lo, 100 * m.hi);
    printDet("indoor, arm forward (target set)", a);
    printClasses(a);
    const Ci ch = wilson(a.chest.k, a.chest.n), hd = wilson(a.head.k, a.head.n), hb = wilson(a.headBased.k, a.headBased.n),
             dt = wilson(a.detectable.k, a.detectable.n);
    std::printf("    chest-height %5.1f%% [%5.1f, %5.1f]   head-height %5.1f%% [%5.1f, %5.1f] (deadline at the head: %5.1f%%)\n",
                100 * ch.p, 100 * ch.lo, 100 * ch.hi, 100 * hd.p, 100 * hd.lo, 100 * hd.hi, 100 * hb.p);
    const Ci gd = wilson(a.givenDetectable.k, a.givenDetectable.n);
    std::printf("    ceiling: obstacle gave >=2 valid returns before the deadline in %.1f%% [%.1f, %.1f]; detection among those %.1f%% [%.1f, %.1f]\n",
                100 * dt.p, 100 * dt.lo, 100 * dt.hi, 100 * gd.p, 100 * gd.lo, 100 * gd.hi);
    std::printf("    reflectivity <0.15 / 0.15-0.5 / >=0.5: %.1f / %.1f / %.1f %%;  speed 0.8-1.0 / 1.0-1.2 / 1.2-1.4: %.1f / %.1f / %.1f %%\n",
                100 * wilson(a.byRho[0].k, a.byRho[0].n).p, 100 * wilson(a.byRho[1].k, a.byRho[1].n).p,
                100 * wilson(a.byRho[2].k, a.byRho[2].n).p, 100 * wilson(a.bySpeed[0].k, a.bySpeed[0].n).p,
                100 * wilson(a.bySpeed[1].k, a.bySpeed[1].n).p, 100 * wilson(a.bySpeed[2].k, a.bySpeed[2].n).p);
    std::printf("    pitch swing 10-15 / 15-20 / 20-25 deg: %.1f / %.1f / %.1f %%\n", 100 * wilson(a.byAmp[0].k, a.byAmp[0].n).p,
                100 * wilson(a.byAmp[1].k, a.byAmp[1].n).p, 100 * wilson(a.byAmp[2].k, a.byAmp[2].n).p);
    std::printf("    first urgent cue: wrist %.2f / %.2f / %.2f m (p5 / median / p95) from it, %.2f / %.2f / %.2f s to contact; %d of %d successes by TTC\n",
                pct(a.dh, 0.05), pct(a.dh, 0.5), pct(a.dh, 0.95), pct(a.ttc, 0.05), pct(a.ttc, 0.5), pct(a.ttc, 0.95), a.byTtc, a.all.k);
    std::printf("    misses:");
    for (int i = 1; i < kReasonCount; ++i) std::printf(" %s %d", reasonName(i), a.reasons[i]);
    std::printf(";  trials with a non-obstacle urgent cue: %d\n", a.spurious);
    for (int cl = 0; cl < kObsCount - 1; ++cl) {
      std::printf("      %-10s misses:", obsName(cl));
      for (int i = 1; i < kReasonCount; ++i)
        if (a.reasonsByCls[cl][i]) std::printf(" %s %d", reasonName(i), a.reasonsByCls[cl][i]);
      std::printf("\n");
    }
    printDet("overcast outdoors (separate)", r.cur.overcast);
    printDet("strong sunlight (known miss)", r.cur.sun);
    printDet("frameless glass (known miss)", r.cur.glass);
    printDet("pole in body path, not aimed", r.cur.bodyPath);
    printPassBy(r.cur.passBy);
    printDet("diagnostic: wall, ideal sensor", r.cur.idealWall);
    printFa("", r.cur.fa);
    mism += mismatchesOf(r.cur);
    if (withPrev) {
      const DetAgg& b = r.prev.main;
      const Ci pm = wilson(b.all.k, b.all.n);
      std::printf("  -- previous design (distance only, %u deg/s swing gate), same trials --\n", unsigned(r.p.old.swingDps));
      const Ci pg = wilson(b.givenDetectable.k, b.givenDetectable.n);
      std::printf("  detection %.1f%% [%.1f, %.1f]; among trials with >=2 returns %.1f%% [%.1f, %.1f]\n", 100 * pm.p, 100 * pm.lo, 100 * pm.hi,
                  100 * pg.p, 100 * pg.lo, 100 * pg.hi);
      printClasses(b);
      printDet("overcast outdoors (separate)", r.prev.overcast);
      printDet("strong sunlight (known miss)", r.prev.sun);
      printDet("frameless glass (known miss)", r.prev.glass);
      printDet("pole in body path, not aimed", r.prev.bodyPath);
      printPassBy(r.prev.passBy);
      printFa("", r.prev.fa);
      mism += mismatchesOf(r.prev);
    }
  }
  if (withVariants) {
    std::printf("\n== operating points, standard profile, same trials, deadline 0.60 m (shipped: ttcHorizonMs 1500, stableDps 150) ==\n");
    for (const Variant& v : variants) {
      const Ci m = wilson(v.main.all.k, v.main.all.n), pb = wilson(v.passBy.obstacleUrgent.k, v.passBy.obstacleUrgent.n);
      const double tenMin = v.fa.seconds / 600.0;
      std::printf("  %-20s detection %5.1f%% [%4.1f, %4.1f], wall %5.1f%%, first cue median %.2f s to contact;  pass-by urgent %4.1f%%;  "
                  "false alarms %.3f / 10 min (95%% upper %.3f)\n",
                  v.name.c_str(), 100 * m.p, 100 * m.lo, 100 * m.hi, 100 * wilson(v.main.byCls[0].k, v.main.byCls[0].n).p,
                  pct(v.main.ttc, 0.5), 100 * pb.p, v.fa.alarms / tenMin, poissonUpper95(v.fa.alarms) / tenMin);
      mism += v.main.mismatches + v.passBy.mismatches + v.fa.mismatches;
    }
  }
  std::printf("\nmirror check (simulation's copy of the median window vs ObstacleRanger): %llu mismatches\n", (unsigned long long)mism);

  if (!json.empty()) {
    std::string s = "{\n  \"benchmark\": \"obstacle_sim_benchmark\",\n  \"source\": \"tests/media/obstacle_sim_benchmark.cpp\",\n";
    s += "  \"code_under_test\": \"firmware/sensors/ObstacleRanger.h\",\n";
    s += fmt("  \"seed\": %llu,\n  \"seed_role\": \"%s\",\n  \"dev_seed\": %llu,\n", (unsigned long long)seed,
             seed == kFinalSeed ? "final" : seed == kOldFinalSeed ? "old_final_seen" : seed == kDevSeed ? "dev" : "other",
             (unsigned long long)kDevSeed);
    s += fmt("  \"trials_main_per_profile\": %d,\n  \"trials_side_per_profile\": %d,\n  \"false_alarm_hours_per_profile\": %.2f,\n",
             trials, side, hours);
    s += "  \"note\": \"Simulation, not field data. Success = first obstacle-caused urgent cue (urgentEvent or a pulse in the urgent zone) while the wrist is still >= deadline_m from the obstacle horizontally (deadline = previous design's urgentMm - 0.2 m, fixed). CI: Wilson 95 %. False-alarm bound: one-sided Poisson 95 %. 'previous' = the frozen previous ObstacleRanger (tests/media/obstacle_ranger_prev.h) on the same trials.\",\n";
    s += "  \"model\": {\"tof_rate_hz\": 20, \"tof_budget_ms\": 33, \"imu_rate_hz\": 50, \"tick_ms\": 5, \"fov_deg\": 27, "
         "\"rays\": \"~250 jittered, gaussian beam sigma 8 deg\", \"range_white_dark_m\": 3.6, \"range_white_sun_m\": 0.73, "
         "\"range_sigma\": \"1..3 %\", \"walking_mps\": [0.8, 1.4], \"raised_pitch_swing_deg\": [10, 25], \"tilt_filter_ms\": 250},\n";
    s += "  \"profiles\": {\n";
    for (size_t i = 0; i < reports.size(); ++i) {
      const ProfileReport& r = reports[i];
      const ObstacleConfig& c = r.p.cfg;
      s += fmt("    \"%s\": {\n      \"ttc_horizon_ms\": %u, \"hard_floor_mm\": %u, \"deadline_m\": %.2f,\n", r.p.name, unsigned(c.ttcHorizonMs),
               unsigned(c.urgentMm), r.p.deadlineMm / 1000.0);
      const Ci m = wilson(r.cur.main.all.k, r.cur.main.all.n);
      s += fmt("      \"detection_target_met\": %s,\n", m.lo >= 0.95 ? "true" : "false");
      s += "      \"detection_indoor_arm_forward\": " + detJson(r.cur.main, true) + ",\n";
      s += "      \"overcast\": " + detJson(r.cur.overcast, false) + ",\n";
      s += "      \"sunlight\": " + detJson(r.cur.sun, false) + ",\n";
      s += "      \"glass\": " + detJson(r.cur.glass, false) + ",\n";
      s += "      \"pole_body_path_not_aimed\": " + detJson(r.cur.bodyPath, false) + ",\n";
      s += "      \"pillar_passed_nuisance\": " + detJson(r.cur.passBy, false) + ",\n";
      s += "      \"diagnostic_wall_ideal_sensor_steady_arm\": " + detJson(r.cur.idealWall, false) + ",\n";
      s += "      \"false_alarms\": " + faJson(r.cur.fa, r.faSessions);
      if (withPrev) {
        s += ",\n      \"previous\": {\"detection_indoor_arm_forward\": " + detJson(r.prev.main, true) +
             ",\n        \"overcast\": " + detJson(r.prev.overcast, false) + ", \"sunlight\": " + detJson(r.prev.sun, false) +
             ", \"glass\": " + detJson(r.prev.glass, false) + ",\n        \"pole_body_path_not_aimed\": " + detJson(r.prev.bodyPath, false) +
             ", \"pillar_passed_nuisance\": " + detJson(r.prev.passBy, false) + ",\n        \"false_alarms\": " +
             faJson(r.prev.fa, r.faSessions) + "}";
      }
      s += i + 1 < reports.size() ? "\n    },\n" : "\n    }\n";
    }
    s += "  },\n  \"operating_points_standard\": [\n";
    for (size_t i = 0; i < variants.size(); ++i) {
      const Variant& v = variants[i];
      const double tenMin = v.fa.seconds / 600.0;
      s += fmt("    {\"variant\": \"%s\", \"detection\": ", v.name.c_str()) + propJson(v.main.all) + ", \"wall\": " + propJson(v.main.byCls[0]) +
           ", \"pass_by_urgent\": " + propJson(v.passBy.obstacleUrgent) +
           fmt(", \"first_cue_ttc_median_s\": %.3f, \"false_alarms_per_10min\": %.4f, \"false_alarms_per_10min_upper95\": %.4f, \"urgent_alarms\": %d}%s\n",
               pct(v.main.ttc, 0.5), v.fa.alarms / tenMin, poissonUpper95(v.fa.alarms) / tenMin, v.fa.alarms, i + 1 < variants.size() ? "," : "");
    }
    s += fmt("  ],\n  \"mirror_mismatches\": %llu\n}\n", (unsigned long long)mism);
    FILE* f = std::fopen(json.c_str(), "w");
    if (!f) {
      std::fprintf(stderr, "cannot write %s\n", json.c_str());
      return 1;
    }
    std::fputs(s.c_str(), f);
    std::fclose(f);
    std::printf("wrote %s\n", json.c_str());
  }
  return mism == 0 ? 0 : 1;
}
