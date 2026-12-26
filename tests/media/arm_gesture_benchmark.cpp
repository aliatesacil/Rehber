// How often does the double turn of the wrist work, and how often do walking and daily life set it off? Simulated arms
// (arm_model.h), not recorded people. Limits written before the first measurement (23 Dec 2026):
//   at least 95 % of the intended gestures seen, at most 1 false alarm in 10 hours.
// RaiseHold is the first idea, "raise the arm and hold it for a second", kept here only to show why it was dropped.
//
//   g++ -std=c++17 -O2 -I. tests/media/arm_gesture_benchmark.cpp -o /tmp/ag && /tmp/ag SEED [HOURS] [PEOPLE]
#include "../../firmware/sensors/ArmGesture.h"
#include "arm_model.h"
#include <cstdlib>
#include <map>

using namespace rehber::sensors;

// What the watch would do when nothing is running: listen (arm down), read (arm up, then still), raise (dropped).
struct Hits { int twist = 0, listen = 0, read = 0, raise = 0; };

struct RaiseHold {
  bool hung = false, still = false;
  uint32_t hungMs = 0, since = 0;
  bool update(uint32_t ms, const ArmGesture& g, const arm::Sample& s) {
    const float rate = std::sqrt(s.g[0] * s.g[0] + s.g[1] * s.g[1] + s.g[2] * s.g[2]);
    const float mag = std::sqrt(s.a[0] * s.a[0] + s.a[1] * s.a[1] + s.a[2] * s.a[2]);
    if (g.elevationDeg() <= -50) { hung = true; hungMs = ms; still = false; return false; }
    if (!hung || !g.raised() || rate > 25 || std::fabs(mag - 1000) > 120) { still = false; return false; }
    if (!still) { still = true; since = ms; if (ms - hungMs > 2500) hung = false; }
    if (ms - since < 1000) return false;
    hung = still = false;
    return true;
  }
};

struct Watch {
  ArmGesture g;
  RaiseHold old;
  uint32_t ms = 0;
  Hits step(const arm::Sample& s) {
    const ArmEvent e = g.update(ms += 20, Vec3f{s.a[0], s.a[1], s.a[2]}, Vec3f{s.g[0], s.g[1], s.g[2]});
    Hits h;
    h.twist = e == ArmEvent::DoubleTwist;
    h.listen = h.twist && !g.raised();
    h.read = e == ArmEvent::Shown;
    h.raise = old.update(ms, g, s);
    return h;
  }
  Hits run(const std::vector<arm::Sample>& in) {
    Hits n;
    for (const auto& s : in) add(n, step(s));
    return n;
  }
  static void add(Hits& a, const Hits& b) { a.twist += b.twist; a.listen += b.listen; a.read += b.read; a.raise += b.raise; }
};

int main(int argc, char** argv) {
  const uint64_t seed = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 1;
  const double hours = argc > 2 ? std::atof(argv[2]) : 100;
  const int people = argc > 3 ? std::atoi(argv[3]) : 400;

  std::printf("Tohum %llu. Tanıma (%d kişi, kişi başına bir deneme):\n", (unsigned long long)seed, people);
  const char* where[] = {"dururken, kol aşağıda", "yürürken, kol aşağıda", "kol kaldırılmış", "saat konuşurken, masada"};
  int all = 0, seen = 0;
  for (const auto* style : {&arm::kAdult, &arm::kOlder})
    for (int place = 0; place < 4; ++place) {
      int ok = 0, twice = 0, right = 0;
      for (int k = 0; k < people; ++k) {
        arm::Rng r(seed * 1000003 + uint64_t(k) * 8 + uint64_t(place) * 2 + (style == &arm::kOlder));
        arm::Track t(r);
        const arm::Wearing w = arm::Wearing::draw(r);
        t.now = arm::armDown(r);
        if (place == 1) arm::walk(t, 3, r.uni(6, 25), r.uni(1.2, 2.0), r.uni(0.012, 0.03));
        else t.hold(1);
        if (place == 2) { t.go(r.chance(0.5) ? arm::showFront(r, w.inner) : arm::showTable(r, w.inner), r.uni(0.5, 1.0)); t.hold(r.uni(0.4, 1.0)); }
        if (place == 3) { t.go({r.uni(15, 35), 10, r.uni(60, 85), r.uni(40, 80)}, 0.8); t.hold(1); }
        arm::doubleTwist(t, *style);
        t.hold(1.8);
        const Hits n = Watch{}.run(arm::sense(t.p, w, r));
        ok += n.twist == 1;
        twice += n.twist > 1;
        right += place < 2 ? n.listen == 1 && n.read == 0 : place == 2 ? n.read == 1 && n.listen == 0 : n.twist == 1;
      }
      std::printf("  çift çevirme, %-9s %-26s %%%.1f  → doğru iş %%%.1f  (iki kez %d)\n",
                  style == &arm::kOlder ? "ağır el," : "yetişkin,", where[place], 100.0 * ok / people, 100.0 * right / people, twice);
      all += people;
      seen += right;
    }
  std::printf("  doğru iş, toplam %%%.1f\n", 100.0 * seen / all);
  int up = 0;
  for (int k = 0; k < people; ++k) {
    arm::Rng r(seed * 7000003 + uint64_t(k));
    arm::Track t(r);
    const arm::Wearing w = arm::Wearing::draw(r);
    t.now = arm::armDown(r);
    t.hold(1.5);
    t.go(r.chance(0.5) ? arm::showFront(r, w.inner) : arm::showTable(r, w.inner), r.uni(0.5, 1.2));
    t.hold(2.5);
    up += Watch{}.run(arm::sense(t.p, w, r)).raise == 1;
  }
  std::printf("  (bırakılan fikir: kaldırıp sabit tutma %%%.1f)\n", 100.0 * up / people);

  // A day of mixed activities, each wearer one hour; an alarm is booked on the activity it happened in.
  double total = 0, weight = 0;
  Hits sum;
  struct Row { double s = 0; int n = 0; Hits h; };
  std::map<std::string, Row> rows;
  for (const auto& a : arm::activities()) weight += a.perHour;
  for (int h = 0; total < hours * 3600; ++h) {
    arm::Rng r(seed * 9000011 + uint64_t(h));
    const arm::Wearing w = arm::Wearing::draw(r);
    Watch watch;
    arm::Track t(r);
    std::vector<std::pair<size_t, const char*>> marks;
    t.now = arm::armDown(r);
    while (t.seconds() < 3600) {
      double u = r.uni(0, weight);
      const arm::Activity* a = nullptr;
      for (const auto& x : arm::activities()) { a = &x; if ((u -= x.perHour) < 0) break; }
      if (r.chance(0.7)) t.go(arm::armDown(r), r.uni(0.5, 1.2));   // the arm usually drops in between
      const size_t from = t.p.size();
      a->play(t);
      rows[a->name].s += double(t.p.size() - from) * arm::kDt;
      ++rows[a->name].n;
      marks.push_back({t.p.size() / 4, a->name});
    }
    const auto in = arm::sense(t.p, w, r);
    size_t m = 0;
    for (size_t i = 0; i < in.size(); ++i) {
      while (m + 1 < marks.size() && i > marks[m].first + 60) ++m;   // 1.2 s: the answer comes after the movement
      const Hits h1 = watch.step(in[i]);
      Watch::add(rows[marks[m].second].h, h1);
      Watch::add(sum, h1);
    }
    total += double(in.size()) * 0.02;
  }
  std::printf("Yanlış algılama, %.0f saat karışık gün:\n  %-26s %6s %6s %8s %7s %7s | %9s\n", total / 3600, "iş", "saat", "kez",
              "çevirme", "dinler", "okur", "kaldırma");
  for (const auto& [name, x] : rows)
    if (x.h.twist || x.h.raise)
      std::printf("  %-26s %6.1f %6d %8d %7d %7d | %9d\n", name.c_str(), x.s / 3600, x.n, x.h.twist, x.h.listen, x.h.read, x.h.raise);
  const double per = 36000 / total;
  std::printf("  10 SAATTE: boşuna dinleme %.2f, boşuna okuma %.2f, ikisi %.2f | konuşurken boşuna susma en çok %.2f | "
              "bırakılan kaldırma %.0f\n", sum.listen * per, sum.read * per, (sum.listen + sum.read) * per, sum.twist * per, sum.raise * per);
}
