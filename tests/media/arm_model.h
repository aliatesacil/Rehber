#pragma once
// A simulated left arm with the watch on it: shoulder, elbow and forearm rotation -> what an MPU6050 on the wrist reads.
//
// Not recorded data. Sizes, speeds and how often each daily activity happens are our own assumptions (written next to
// each one), chosen to include what looks most like the two gestures of firmware/sensors/ArmGesture.h. Rates measured
// with it say which design is better and where it breaks; they do not say how often a real wrist would trigger.
//
// Trunk frame: X forward, Y left, Z up. Sensor frame (Config.h, REHBER_IMU_TOF_AXIS): Y towards the hand, Z out of the
// watch face. With the arm hanging the face looks left and the thumb forward.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

namespace arm {

constexpr double kPi = 3.14159265358979323846, kD2R = kPi / 180.0, kHz = 200.0, kDt = 1.0 / kHz;

struct Rng {
  uint64_t s;
  explicit Rng(uint64_t seed) : s(seed * 0x9E3779B97F4A7C15ull + 1) { for (int i = 0; i < 8; ++i) next(); }
  uint32_t next() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return uint32_t(s >> 32); }
  double uni() { return (next() + 0.5) / 4294967296.0; }
  double uni(double a, double b) { return a + (b - a) * uni(); }
  int pick(int a, int b) { return a + int(next() % uint32_t(b - a + 1)); }
  bool chance(double p) { return uni() < p; }
  double gauss() { return std::sqrt(-2.0 * std::log(uni())) * std::cos(2.0 * kPi * uni()); }
};

struct V { double x = 0, y = 0, z = 0; };
inline V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline V operator*(V a, double k) { return {a.x * k, a.y * k, a.z * k}; }
inline double dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
struct M { V c[3]; };   // columns: the sensor's axes in the world
inline V rotate(V v, V axis, double deg) {   // Rodrigues, unit axis
  const double c = std::cos(deg * kD2R), s = std::sin(deg * kD2R), d = dot(axis, v) * (1 - c);
  const V x{axis.y * v.z - axis.z * v.y, axis.z * v.x - axis.x * v.z, axis.x * v.y - axis.y * v.x};
  return v * c + x * s + axis * d;
}

// Degrees and metres. flex: upper arm forward; abd: away from the body; elbow: 0 straight; twist: forearm rotation,
// 0 = thumb forward with the arm down, + turns the palm down (pronation). head: trunk heading. bob/sway: trunk movement.
struct Pose { double flex = 0, abd = 6, elbow = 12, twist = 0, head = 0, bob = 0, sway = 0, jolt = 0; };
constexpr int kFields = 8;
inline double& at(Pose& p, int i) { return (&p.flex)[i]; }
inline double at(const Pose& p, int i) { return (&p.flex)[i]; }

inline double minJerk(double u) {
  u = u < 0 ? 0 : u > 1 ? 1 : u;
  return u * u * u * (10 - 15 * u + 6 * u * u);
}

class Track {
 public:
  std::vector<Pose> p;
  Rng& r;
  Pose now{};
  explicit Track(Rng& rng) : r(rng) {}
  double seconds() const { return double(p.size()) * kDt; }

  void go(Pose to, double s) {   // one smooth reach; the trunk's own movement ends with it
    const Pose from = now;
    const int n = std::max(1, int(s * kHz));
    for (int i = 1; i <= n; ++i) {
      const double u = minJerk(double(i) / n);
      Pose q;
      for (int k = 0; k < kFields; ++k) at(q, k) = at(from, k) + (at(to, k) - at(from, k)) * u;
      push(q);
    }
    now = to;
  }
  // Something repeated around the present pose: f(t, envelope, pose) adds to it.
  template <class F>
  void during(double s, F f) {
    const int n = std::max(1, int(s * kHz));
    for (int i = 1; i <= n; ++i) {
      const double t = i * kDt, e = minJerk(std::min(t, s - t) / std::min(0.5, s / 3));
      Pose q = now;
      f(t, e, q);
      push(q);
    }
  }
  void hold(double s, double tremorDeg = 0.25) {   // a held arm is never quite still: 1-2 Hz sway, ~9 Hz tremor
    const double a = r.uni(0, 6), b = r.uni(0, 6), f = r.uni(0.8, 1.8), g = r.uni(8, 11);
    during(s, [&](double t, double e, Pose& q) {
      q.elbow += e * tremorDeg * (2.0 * std::sin(2 * kPi * f * t + a) + 0.25 * std::sin(2 * kPi * g * t));
      q.twist += e * tremorDeg * (2.5 * std::sin(2 * kPi * f * 0.8 * t + b) + 0.3 * std::sin(2 * kPi * g * t + 1));
    });
  }

 private:
  void push(const Pose& q) { p.push_back(q); }
};

struct Sample { float a[3]; float g[3]; };   // mg, deg/s

struct Wearing {   // how the watch sits; drawn once per wearer
  bool inner = false;
  double turn = 0, tiltX = 0, tiltZ = 0, scale = 1, bias[3] = {0, 0, 0};
  static Wearing draw(Rng& r) {
    Wearing w;
    w.inner = r.chance(0.3);                               // some wear it on the inner side
    w.turn = r.uni(-15, 15) + (w.inner ? 180 : 0);
    w.tiltX = r.uni(-8, 8);
    w.tiltZ = r.uni(-8, 8);
    w.scale = r.uni(0.97, 1.03);
    for (double& b : w.bias) b = r.uni(-3, 3);             // what is left after AttitudeFilter's bias
    return w;
  }
};

// Forward kinematics, twice differentiated, then the sensor's own noise, limits (+-8 g, +-500 deg/s) and 50 Hz.
inline std::vector<Sample> sense(std::vector<Pose> p, const Wearing& w, Rng& r) {
  for (int pass = 0; pass < 3; ++pass) {   // no corners where two activities meet
    std::vector<Pose> q = p;
    for (size_t i = 2; i + 2 < p.size(); ++i)
      for (int k = 0; k < kFields; ++k)
        at(q[i], k) = (at(p[i - 2], k) + at(p[i - 1], k) + at(p[i], k) + at(p[i + 1], k) + at(p[i + 2], k)) / 5;
    p.swap(q);
  }
  const size_t n = p.size();
  std::vector<V> pos(n);
  std::vector<M> rot(n);
  for (size_t i = 0; i < n; ++i) {
    const Pose& q = p[i];
    const V X{1, 0, 0}, Y{0, 1, 0}, Z{0, 0, 1};
    auto body = [&](V v) { return rotate(rotate(rotate(v, Y, -q.flex), X, q.abd), Z, q.head); };
    const V upper = body({0, 0, -1}), side = body(Y);
    const V fore = rotate(upper, side, -q.elbow);
    V face = rotate(side, fore, q.twist + w.turn);
    V hand = fore;
    const V thumb{hand.y * face.z - hand.z * face.y, hand.z * face.x - hand.x * face.z, hand.x * face.y - hand.y * face.x};
    M m{{thumb, hand, face}};
    for (V& c : m.c) c = rotate(rotate(c, thumb, w.tiltX), face, w.tiltZ);
    rot[i] = m;
    pos[i] = upper * 0.30 + fore * 0.23 + V{0, q.sway, q.bob};
  }
  std::vector<Sample> out;
  out.reserve(n / 4);
  for (size_t i = 4; i + 5 < n; i += 4) {
    V acc{}, gyr{};
    for (size_t j = i; j < i + 4; ++j) {
      const V a = (pos[j + 1] + pos[j - 1] - pos[j] * 2.0) * (1.0 / (kDt * kDt * 9.81)) + V{0, 0, 1.0 + p[j].jolt};
      const M &m = rot[j], &o = rot[j - 1], &k = rot[j + 1];
      acc = acc + V{dot(m.c[0], a), dot(m.c[1], a), dot(m.c[2], a)};
      const double h = 0.5 / (kDt * kD2R) / 2;
      gyr = gyr + V{dot(k.c[1] - o.c[1], m.c[2]) - dot(k.c[2] - o.c[2], m.c[1]),
                    dot(k.c[2] - o.c[2], m.c[0]) - dot(k.c[0] - o.c[0], m.c[2]),
                    dot(k.c[0] - o.c[0], m.c[1]) - dot(k.c[1] - o.c[1], m.c[0])} * h;
    }
    Sample s;
    const double A[3] = {acc.x, acc.y, acc.z}, G[3] = {gyr.x, gyr.y, gyr.z};
    for (int k = 0; k < 3; ++k) {
      s.a[k] = float(std::clamp(A[k] / 4 * 1000 + 8 * r.gauss(), -8000.0, 8000.0));
      s.g[k] = float(std::clamp(G[k] / 4 * w.scale + w.bias[k] + 0.3 * r.gauss(), -500.0, 500.0));
    }
    out.push_back(s);
  }
  return out;
}

// ---------------------------------------------------------------- poses
inline Pose armDown(Rng& r) { return {r.uni(-3, 8), r.uni(3, 10), r.uni(5, 25), r.uni(-20, 25)}; }
// Watch face towards a sign, a door or the light across the road: forearm up, back of the hand forward (worn on the
// inner side of the wrist: palm forward).
inline Pose showFront(Rng& r, bool inner) { return {r.uni(25, 60), r.uni(5, 25), r.uni(75, 110), (inner ? 90 : -90) + r.uni(-18, 18)}; }
// Watch face down over a menu on the table: palm up (inner side: palm down).
inline Pose showTable(Rng& r, bool inner) { return {r.uni(10, 40), r.uni(5, 20), r.uni(65, 85), (inner ? 90 : -90) + r.uni(-12, 12)}; }

// ---------------------------------------------------------------- the two gestures
// Twice out and back. half: one turn in seconds; size: degrees. Real hands drift: the second pair is smaller or larger,
// the elbow and shoulder join in, and the hand does not come back to exactly where it was.
inline void doubleTwist(Track& t, double size, double half) {
  Rng& r = t.r;
  const double sign = r.chance(0.5) ? 1 : -1, couple = r.uni(-0.18, 0.18), shoulder = r.uni(-0.10, 0.10);
  Pose base = t.now;
  for (int k = 0; k < 4; ++k) {
    Pose q = base;
    const double a = k % 2 ? r.uni(-0.12, 0.12) * size : size * r.uni(0.85, 1.15);
    q.twist += sign * a;
    q.elbow += couple * a;
    q.flex += shoulder * a;
    t.go(q, half * r.uni(0.85, 1.15));
    if (r.chance(0.5)) t.hold(r.uni(0.02, 0.12), 0.1);
  }
}
struct Style { double lo, hi, fast, slow; };
constexpr Style kAdult{60, 110, 0.18, 0.34}, kOlder{45, 80, 0.30, 0.48};
inline void doubleTwist(Track& t, const Style& s) { doubleTwist(t, t.r.uni(s.lo, s.hi), t.r.uni(s.fast, s.slow)); }

// ---------------------------------------------------------------- walking and daily life
inline void walk(Track& t, double s, double swing, double hz, double bob, bool strike = true) {
  Rng& r = t.r;
  const double ph = r.uni(0, 6), tw = r.uni(3, 14), el = r.uni(3, 14), lag = r.uni(0.2, 0.9), hit = strike ? r.uni(0.1, 0.5) : 0;
  const double drift = r.uni(0.05, 0.15), d2 = r.uni(0, 6);
  t.during(s, [&](double x, double e, Pose& q) {   // the arm swings once per two steps; hz is the step rate
    const double w = 2 * kPi * hz * x, m = e * (1 + 0.25 * std::sin(2 * kPi * drift * x + d2));
    q.flex += m * swing * std::sin(w / 2 + ph);
    q.elbow += m * el * (1 + std::sin(w / 2 + ph - lag));
    q.twist += m * tw * std::sin(w / 2 + ph + lag);
    q.bob += e * bob * std::cos(w);
    q.sway += e * bob * 0.7 * std::sin(w / 2);
    const double c = std::fmod(w / (2 * kPi), 1.0) / hz;       // seconds since the heel touched
    q.jolt += e * hit * std::exp(-c / 0.03) * std::cos(2 * kPi * 14 * c);
  });
}

struct Activity { const char* name; double perHour; void (*play)(Track&); };   // perHour: how often in a busy hour

inline const std::vector<Activity>& activities() {
  static const std::vector<Activity> list = {
      {"yürüme", 12, [](Track& t) { t.go(armDown(t.r), t.r.uni(0.5, 1.0)); walk(t, t.r.uni(30, 120), t.r.uni(6, 25), t.r.uni(1.2, 2.0), t.r.uni(0.012, 0.03)); }},
      {"hızlı yürüme", 2, [](Track& t) { t.go(armDown(t.r), 0.6); walk(t, t.r.uni(15, 40), t.r.uni(20, 40), t.r.uni(2.0, 2.7), t.r.uni(0.025, 0.05)); }},
      {"merdiven, tırabzan", 2, [](Track& t) { t.go({t.r.uni(20, 45), 12, t.r.uni(40, 70), t.r.uni(10, 60)}, 0.8); walk(t, t.r.uni(10, 30), 6, t.r.uni(1.0, 1.6), 0.035); }},
      {"rehberin kolunu tutma", 2, [](Track& t) { t.go({t.r.uni(0, 20), 10, t.r.uni(75, 100), t.r.uni(30, 90)}, 0.9); t.hold(t.r.uni(1, 4)); walk(t, t.r.uni(20, 80), 3, t.r.uni(1.3, 1.9), 0.02); }},
      {"poşet taşıma", 2, [](Track& t) { t.go({0, 8, 4, t.r.uni(-10, 10)}, 0.8); walk(t, t.r.uni(20, 60), t.r.uni(2, 8), t.r.uni(1.3, 1.9), 0.02); }},
      {"telefon kulakta", 2, [](Track& t) { t.go({t.r.uni(20, 45), t.r.uni(15, 40), t.r.uni(130, 145), t.r.uni(-40, 30)}, t.r.uni(0.6, 1.2)); if (t.r.chance(0.5)) t.hold(t.r.uni(20, 90)); else walk(t, t.r.uni(20, 60), 2, 1.6, 0.02); }},
      {"otobüste tutunma", 1, [](Track& t) { t.go({t.r.uni(110, 150), t.r.uni(5, 30), t.r.uni(20, 60), t.r.uni(-20, 90)}, t.r.uni(0.8, 1.4)); t.hold(t.r.uni(10, 60), 0.5); }},
      {"eli masaya koyma", 10, [](Track& t) { t.go({t.r.uni(15, 35), 10, t.r.uni(60, 85), t.r.uni(60, 100)}, t.r.uni(0.6, 1.2)); t.hold(t.r.uni(5, 40), 0.05); }},
      {"yüze, saça dokunma", 12, [](Track& t) { t.go({t.r.uni(30, 70), 20, t.r.uni(125, 145), t.r.uni(-60, 60)}, t.r.uni(0.4, 0.9)); t.hold(t.r.uni(0.3, 6), 0.8); }},
      {"kaşınma", 4, [](Track& t) { t.go({t.r.uni(10, 60), 15, t.r.uni(60, 140), t.r.uni(-80, 80)}, 0.6); const double f = t.r.uni(2.5, 5), a = t.r.uni(4, 12), b = t.r.uni(0, 12); t.during(t.r.uni(1, 4), [&](double x, double e, Pose& q) { q.elbow += e * a * std::sin(2 * kPi * f * x); q.twist += e * b * std::sin(2 * kPi * f * x + 1); }); }},
      {"yemek, içecek", 8, [](Track& t) { for (int k = t.r.pick(3, 10); k > 0; --k) { t.go({t.r.uni(20, 40), 12, t.r.uni(60, 80), t.r.uni(50, 90)}, t.r.uni(0.5, 1.0)); t.hold(t.r.uni(0.3, 2)); t.go({t.r.uni(35, 60), 20, t.r.uni(115, 135), t.r.uni(-60, 20)}, t.r.uni(0.5, 1.0)); t.hold(t.r.uni(0.3, 1.5)); } }},
      {"konuşurken el hareketi", 12, [](Track& t) { Pose b{t.r.uni(10, 40), 12, t.r.uni(70, 100), t.r.uni(-20, 70)}; t.go(b, 0.6); for (int k = t.r.pick(1, 6); k > 0; --k) { Pose q = b; q.twist += t.r.uni(-90, 90); q.elbow += t.r.uni(-30, 30); q.flex += t.r.uni(-15, 15); t.go(q, t.r.uni(0.2, 0.6)); if (t.r.chance(0.6)) t.hold(t.r.uni(0.05, 0.8)); } }},
      {"anahtar, kapı kolu", 4, [](Track& t) { t.go({t.r.uni(30, 50), 8, t.r.uni(60, 90), t.r.uni(-10, 60)}, 0.8); t.hold(t.r.uni(0.5, 2)); const Pose b = t.now; for (int k = t.r.pick(1, 3); k > 0; --k) { Pose q = b; q.twist -= t.r.uni(50, 110); t.go(q, t.r.uni(0.3, 0.8)); t.hold(t.r.uni(0.05, 0.4)); t.go(b, t.r.uni(0.3, 0.8)); if (t.r.chance(0.7)) t.hold(t.r.uni(0.05, 0.5)); } t.hold(t.r.uni(0.1, 2)); }},
      {"kapak, kavanoz açma", 2, [](Track& t) { t.go({t.r.uni(20, 40), 12, t.r.uni(75, 95), t.r.uni(0, 60)}, 0.8); const Pose b = t.now; const double h = t.r.uni(0.22, 0.5); for (int k = t.r.pick(1, 6); k > 0; --k) { Pose q = b; q.twist -= t.r.uni(50, 90); t.go(q, h * t.r.uni(0.8, 1.2)); t.go(b, h * t.r.uni(0.8, 1.2)); if (t.r.chance(0.3)) t.hold(t.r.uni(0.1, 0.5)); } t.hold(t.r.uni(0.1, 2)); }},
      {"el yıkama", 2, [](Track& t) { t.go({30, 8, t.r.uni(70, 90), 40}, 0.8); const double f = t.r.uni(1.5, 3), a = t.r.uni(10, 30), b = t.r.uni(10, 40); t.during(t.r.uni(8, 25), [&](double x, double e, Pose& q) { q.twist += e * b * std::sin(2 * kPi * f * x); q.elbow += e * a * 0.4 * std::sin(2 * kPi * f * x + 1); }); }},
      {"eldeki suyu silkme", 2, [](Track& t) { t.go({30, 10, t.r.uni(60, 80), t.r.uni(0, 90)}, 0.6); const int n = t.r.pick(2, 5); const double f = t.r.uni(2.5, 4), a = t.r.uni(15, 35), b = t.r.uni(0, 35); t.during(n / f, [&](double x, double e, Pose& q) { q.elbow += e * a * std::sin(2 * kPi * f * x); q.twist += e * b * std::sin(2 * kPi * f * x + 0.5); }); t.hold(0.6); }},
      {"diş fırçalama", 0.3, [](Track& t) { t.go({45, 30, 130, 0}, 0.8); const double f = t.r.uni(2.5, 4.5), b = t.r.uni(5, 25); t.during(t.r.uni(60, 120), [&](double x, double e, Pose& q) { q.elbow += e * 6 * std::sin(2 * kPi * f * x); q.twist += e * b * std::sin(2 * kPi * f * x + 1); }); }},
      {"el sallama", 1, [](Track& t) { t.go({t.r.uni(60, 90), 25, t.r.uni(100, 125), t.r.uni(-20, 40)}, 0.7); const double f = t.r.uni(1.5, 3), a = t.r.uni(10, 25), b = t.r.uni(0, 30); t.during(t.r.uni(1, 3), [&](double x, double e, Pose& q) { q.abd += e * a * std::sin(2 * kPi * f * x); q.twist += e * b * std::sin(2 * kPi * f * x); }); }},
      {"alkış, kapı çalma", 1, [](Track& t) { t.go({45, 5, 90, 30}, 0.6); const double f = t.r.uni(2.5, 4); t.during(t.r.uni(1, 5), [&](double x, double e, Pose& q) { const double s = std::sin(2 * kPi * f * x); q.elbow += e * 12 * s; q.jolt += e * (s > 0.97 ? 1.5 : 0); }); }},
      {"baston tutan kol", 3, [](Track& t) { t.go({t.r.uni(15, 35), 0, t.r.uni(35, 60), t.r.uni(0, 60)}, 0.8); const double hz = t.r.uni(1.2, 1.9), a = t.r.uni(6, 18), b = t.r.uni(5, 25); t.during(t.r.uni(20, 60), [&](double x, double e, Pose& q) { const double w = kPi * hz * x; q.abd += e * a * 0.5 * std::sin(w); q.twist += e * b * std::sin(w + 0.4); q.bob += e * 0.02 * std::cos(2 * w); const double c = std::fmod(x * hz, 1.0) / hz; q.jolt += e * 0.4 * std::exp(-c / 0.02); }); }},
      {"otururken dinlenme", 12, [](Track& t) { t.go({t.r.uni(0, 25), 10, t.r.uni(50, 90), t.r.uni(-100, 90)}, t.r.uni(0.6, 1.5)); t.hold(t.r.uni(20, 120), 0.05); }},
      {"giyinme, uzanma", 6, [](Track& t) { for (int k = t.r.pick(2, 6); k > 0; --k) { t.go({t.r.uni(-10, 120), t.r.uni(0, 60), t.r.uni(5, 130), t.r.uni(-90, 90)}, t.r.uni(0.35, 1.0)); if (t.r.chance(0.5)) t.hold(t.r.uni(0.1, 1.5)); } }},
  };
  return list;
}

}  // namespace arm
