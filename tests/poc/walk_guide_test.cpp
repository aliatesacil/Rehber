// WalkGuide.h: route packet, turn cues, wrong direction, lost position, and whole walks in a simulated town in which the
// walker knows nothing but what the watch vibrates. The town, the walker and the position error are invented numbers:
// this shows that the rules hang together, not that they work in a street.
//   g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/walk_guide_test.cpp -o /tmp/walk_guide_test && /tmp/walk_guide_test
#include "../../firmware/poc/WalkGuide.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <random>
#include <string>
#include <vector>
using namespace rehber::poc::walk;

namespace {
int failures = 0;
#define CHECK(c) do { if (!(c)) { ++failures; std::printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

constexpr double kLat0 = 41.0370, kLon0 = 28.9850;   // a public square
const double kCos = std::cos(kLat0 * M_PI / 180.0);
int32_t latOf(double y) { return int32_t(std::lround((kLat0 + y / 111194.926) * 1e7)); }
int32_t lonOf(double x) { return int32_t(std::lround((kLon0 + x / 111194.926 / kCos) * 1e7)); }

struct P { double x, y; uint8_t kind; };
void put32(std::vector<uint8_t>& b, uint32_t v) { for (int i = 0; i < 4; ++i) b.push_back(uint8_t(v >> (8 * i))); }
std::vector<uint8_t> pack(const std::vector<P>& pts) {
  std::vector<uint8_t> b{'R', 'B', 'N', '1', uint8_t(pts.size()), uint8_t(pts.size() >> 8), 0, 0};
  double len = 0;
  for (size_t i = 1; i < pts.size(); ++i) len += std::hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
  put32(b, uint32_t(std::lround(len)));
  for (const P& p : pts) {
    put32(b, uint32_t(latOf(p.y)));
    put32(b, uint32_t(lonOf(p.x)));
    b.push_back(p.kind);
  }
  put32(b, Route::crc32(b.data(), b.size()));
  return b;
}
Fix fixAt(double x, double y, float acc = 5, bool moving = false, float speed = 0, float course = 0) {
  Fix f;
  f.latE7 = latOf(y);
  f.lonE7 = lonOf(x);
  f.accM = acc;
  f.moving = moving;
  f.speedMps = speed;
  f.courseDeg = course;
  return f;
}
const char* name(Cue c) {
  static const char* n[] = {"-", "soonL", "soonR", "LEFT", "RIGHT", "onway", "off", "weak", "arrived"};
  return n[int(c)];
}

// Walks a drawn line at 1.2 m/s, one position a second, and writes down every cue with the place it came at.
struct Said { Cue cue; double x, y; uint32_t ms; };
std::vector<Said> walkLine(WalkGuide& g, const std::vector<P>& line, uint32_t& now, bool course = true, float acc = 5) {
  std::vector<Said> out;
  for (size_t i = 1; i < line.size(); ++i) {
    const double dx = line[i].x - line[i - 1].x, dy = line[i].y - line[i - 1].y, len = std::hypot(dx, dy);
    float c = float(std::atan2(dx, dy) * 180 / M_PI);
    if (c < 0) c += 360;
    for (double s = 0; s < len; s += 1.2) {
      const double x = line[i - 1].x + dx * s / len, y = line[i - 1].y + dy * s / len;
      now += 1000;
      g.fix(course ? fixAt(x, y, acc, true, 1.2f, c) : fixAt(x, y, acc), now);
      const Cue q = g.due(now);
      if (q != Cue::None) {
        out.push_back({q, x, y, now});
        g.taken(now);
      }
    }
  }
  return out;
}
int countOf(const std::vector<Said>& v, Cue c) { int n = 0; for (const Said& s : v) n += s.cue == c; return n; }
const Said* first(const std::vector<Said>& v, Cue c) { for (const Said& s : v) if (s.cue == c) return &s; return nullptr; }

void packets() {
  const std::vector<P> ok{{0, 0, 0}, {0, 100, 1}, {-80, 100, 2}, {-80, 200, 4}};
  std::vector<uint8_t> b = pack(ok);
  CHECK(b.size() == 16 + 9 * 4);
  CHECK(Route::valid(b.data(), b.size()));
  for (size_t i = 0; i < b.size(); ++i) {   // any broken byte is seen
    std::vector<uint8_t> c = b;
    c[i] ^= 0x20;
    CHECK(!Route::valid(c.data(), c.size()));
  }
  CHECK(!Route::valid(b.data(), b.size() - 1));
  CHECK(!Route::valid(nullptr, 40));
  auto bad = [](std::vector<P> p) { const auto q = pack(p); return !Route::valid(q.data(), q.size()); };
  CHECK(bad({{0, 0, 0}}));
  CHECK(bad({{0, 0, 0}, {0, 100, 1}}));                 // no end
  CHECK(bad({{0, 0, 1}, {0, 100, 4}}));                 // a turn at the start
  CHECK(bad({{0, 0, 0}, {0, 50, 4}, {0, 100, 4}}));     // two ends
  CHECK(bad({{0, 0, 0}, {0, 50, 3}, {0, 100, 4}}));     // a kind nobody knows
  CHECK(bad({{0, 0, 0}, {0, 0, 0}, {0, 100, 4}}));      // a point twice
  CHECK(bad({{0, 0, 0}, {0, 2500, 4}}));
  std::vector<P> many;
  for (int i = 0; i < 256; ++i) many.push_back({0, i * 10.0, uint8_t(i == 255 ? 4 : 0)});
  const auto big = pack(many);
  CHECK(big.size() == kMaxRouteBytes && Route::valid(big.data(), big.size()));
  many.push_back({0, 2570, 4});
  CHECK(bad(many));

  // A broken packet does not stop the walk.
  WalkGuide g;
  uint32_t now = 1000;
  CHECK(g.load(b.data(), b.size(), now));
  std::vector<uint8_t> c = b;
  c[20] ^= 1;
  CHECK(!g.load(c.data(), c.size(), now));
  CHECK(g.active() && g.remainingM() > 270 && g.remainingM() < 290);
}

void leftAndRight(bool course) {
  const std::vector<P> r{{0, 0, 0}, {0, 100, 1}, {-80, 100, 2}, {-80, 200, 4}};   // north, LEFT to the west, RIGHT to the north
  const auto b = pack(r);
  WalkGuide g;
  uint32_t now = 1000;
  g.load(b.data(), b.size(), now);
  const auto said = walkLine(g, r, now, course);
  CHECK(countOf(said, Cue::Left) == 1);
  CHECK(countOf(said, Cue::Right) == 1);
  CHECK(countOf(said, Cue::SoonLeft) == 1 && countOf(said, Cue::SoonRight) == 1);
  CHECK(countOf(said, Cue::Arrived) == 1 && g.arrived());
  CHECK(countOf(said, Cue::OffRoute) == 0 && countOf(said, Cue::Weak) == 0);
  CHECK(countOf(said, Cue::OnWay) == 3);   // after the start and after each turn
  const Said *l = first(said, Cue::Left), *rr = first(said, Cue::Right), *sl = first(said, Cue::SoonLeft);
  if (l && rr && sl) {
    CHECK(l->y > 88 && l->y < 100 && std::fabs(l->x) < 1);
    CHECK(rr->x < -68 && rr->x > -80);
    CHECK(sl->y > 70 && sl->y < 80);
    CHECK(l->ms - sl->ms > 8000);
  }
  if (failures) for (const Said& s : said) std::printf("  %-7s %.0f,%.0f\n", name(s.cue), s.x, s.y);
}

void mirrored() {   // the mirror image swaps the sides, nothing else
  for (int turn = 0; turn < 12; ++turn) {   // and north is nothing special
    const double a = turn * M_PI / 6;
    for (int m = -1; m <= 1; m += 2) {
      std::vector<P> r{{0, 0, 0}, {0, 100, uint8_t(m < 0 ? 1 : 2)}, {m * 80.0, 100, 4}};
      for (P& p : r) p = {p.x * std::cos(a) + p.y * std::sin(a), -p.x * std::sin(a) + p.y * std::cos(a), p.kind};
      const auto b = pack(r);
      WalkGuide g;
      uint32_t now = 1000;
      g.load(b.data(), b.size(), now);
      const auto said = walkLine(g, r, now);
      CHECK(countOf(said, Cue::Left) == (m < 0) && countOf(said, Cue::Right) == (m > 0));
      CHECK(countOf(said, Cue::Arrived) == 1);
    }
  }
}

void wrongStart() {   // sets off to the south, the route goes east: LEFT, until the direction is right
  const std::vector<P> r{{0, 0, 0}, {150, 0, 4}};
  const auto b = pack(r);
  WalkGuide g;
  uint32_t now = 1000;
  g.load(b.data(), b.size(), now);
  auto said = walkLine(g, {{0, 0, 0}, {0, -18, 0}}, now);
  CHECK(countOf(said, Cue::Left) >= 1 && countOf(said, Cue::Right) == 0);
  said = walkLine(g, {{0, -18, 0}, {150, 0, 0}}, now);
  CHECK(countOf(said, Cue::Left) == 0 && countOf(said, Cue::OnWay) == 1 && countOf(said, Cue::Arrived) == 1);
  // The other way round: always RIGHT, not to and fro.
  g.load(b.data(), b.size(), now);
  said = walkLine(g, {{0, 0, 0}, {-20, 1, 0}, {-40, -1, 0}}, now);
  CHECK(countOf(said, Cue::Right) >= 2 && countOf(said, Cue::Left) == 0);
}

void missedTurn() {   // walks straight on: LEFT again behind the corner, then "off the route"
  const std::vector<P> r{{0, 0, 0}, {0, 100, 1}, {-200, 100, 4}};
  const auto b = pack(r);
  WalkGuide g;
  uint32_t now = 1000;
  g.load(b.data(), b.size(), now);
  auto said = walkLine(g, {{0, 0, 0}, {0, 175, 0}}, now);
  CHECK(countOf(said, Cue::Left) >= 2 && countOf(said, Cue::Right) == 0);
  const Said* o = first(said, Cue::OffRoute);
  CHECK(o && o->y > 125 && o->y < 145 && g.offRoute());
  CHECK(countOf(said, Cue::OffRoute) <= 2);   // again only every half minute
  said = walkLine(g, {{0, 175, 0}, {-20, 100, 0}, {-200, 100, 0}}, now);   // back by himself
  CHECK(countOf(said, Cue::Arrived) == 1);
}

void lostPosition() {
  const std::vector<P> r{{0, 0, 0}, {0, 100, 1}, {-200, 100, 4}};
  const auto b = pack(r);
  WalkGuide g;
  uint32_t now = 1000;
  g.load(b.data(), b.size(), now);
  walkLine(g, {{0, 0, 0}, {0, 60, 0}}, now);
  int weak = 0, turns = 0;
  for (int i = 0; i < 40; ++i) {   // bad positions right across the corner: silence, and one sign that it is so
    now += 1000;
    g.fix(fixAt(0, 60 + i * 1.2, 60, true, 1.2f, 0), now);
    const Cue c = g.due(now);
    weak += c == Cue::Weak;
    turns += c == Cue::Left || c == Cue::Right;
    if (c != Cue::None) g.taken(now);
  }
  CHECK(weak == 1 && turns == 0 && g.weak());
  const auto said = walkLine(g, {{0, 100, 0}, {-200, 100, 0}}, now);
  CHECK(countOf(said, Cue::Weak) == 0 && countOf(said, Cue::OnWay) == 1 && countOf(said, Cue::Arrived) == 1);
  // No position at all from the beginning.
  g.load(b.data(), b.size(), now);
  CHECK(g.due(now + 9000) == Cue::None);
  CHECK(g.due(now + 10000) == Cue::Weak);
}

void oldCueGoes() {   // the motor was busy: a turn that cannot be told in time is not told from an old place
  const std::vector<P> r{{0, 0, 0}, {0, 100, 1}, {-200, 100, 4}};
  const auto b = pack(r);
  WalkGuide g;
  uint32_t now = 1000;
  g.load(b.data(), b.size(), now);
  for (double y = 0; y < 99; y += 1.2) {
    now += 1000;
    g.fix(fixAt(0, y, 5, true, 1.2f, 0), now);
    if (g.due(now) != Cue::Left && g.due(now) != Cue::None) g.taken(now);
  }
  CHECK(g.due(now) == Cue::Left);
  for (double x = 0; x > -30; x -= 1.2) {   // turned by himself
    now += 1000;
    g.fix(fixAt(x, 100, 5, true, 1.2f, 270), now);
  }
  CHECK(g.due(now) == Cue::OnWay);
}

void golden() {   // the packet the server's own code wrote (tests/service)
  std::ifstream f("tests/poc/fixtures/rota_ornek.rbn", std::ios::binary);
  if (!f) {
    std::printf("fixtures/rota_ornek.rbn yok: sunucu paketi denenmedi\n");
    ++failures;
    return;
  }
  const std::vector<uint8_t> b((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
  Route r;
  CHECK(r.load(b.data(), b.size()));
  if (!r.count()) return;
  std::vector<P> line;
  int turns = 0;
  for (uint16_t i = 0; i < r.count(); ++i) {
    line.push_back({r.at(i).x, r.at(i).y, r.kind(i)});
    turns += isTurn(r.kind(i));
    if (i && i + 1 < r.count() && isTurn(r.kind(i))) {   // the side agrees with the drawing
      const Xy a = r.at(uint16_t(i - 1)), c = r.at(i), d = r.at(uint16_t(i + 1));
      const float bend = wrapDeg(bearingDeg(d.x - c.x, d.y - c.y) - bearingDeg(c.x - a.x, c.y - a.y));
      if (std::fabs(bend) > 45 && r.kind(i) != uint8_t(Kind::Back)) CHECK((bend > 0) == (r.kind(i) == uint8_t(Kind::Right)));
    }
  }
  CHECK(turns >= 1);
  // The packet's own first point is the origin of xy(): shift it to the test's square.
  WalkGuide g;
  uint32_t now = 1000;
  CHECK(g.load(b.data(), b.size(), now));
  const int32_t lat0 = int32_t(uint32_t(b[12]) | uint32_t(b[13]) << 8 | uint32_t(b[14]) << 16 | uint32_t(b[15]) << 24);
  const int32_t lon0 = int32_t(uint32_t(b[16]) | uint32_t(b[17]) << 8 | uint32_t(b[18]) << 16 | uint32_t(b[19]) << 24);
  const double cosLat = std::cos(lat0 * 1e-7 * M_PI / 180);
  int told = 0;
  bool there = false;
  for (size_t i = 1; i < line.size(); ++i) {
    const double dx = line[i].x - line[i - 1].x, dy = line[i].y - line[i - 1].y, len = std::hypot(dx, dy);
    for (double s = 0; s < len; s += 1.2) {
      Fix f;
      f.latE7 = lat0 + int32_t((line[i - 1].y + dy * s / len) / 0.0111194926644559);
      f.lonE7 = lon0 + int32_t((line[i - 1].x + dx * s / len) / 0.0111194926644559 / cosLat);
      f.accM = 5;
      f.moving = true;
      f.speedMps = 1.2f;
      f.courseDeg = bearingDeg(float(dx), float(dy));
      now += 1000;
      g.fix(f, now);
      const Cue c = g.due(now);
      told += c == Cue::Left || c == Cue::Right;
      there |= c == Cue::Arrived;
      if (c != Cue::None) g.taken(now);
    }
  }
  std::printf("sunucunun yolu: %u nokta, %d donus, %d yon titresimi, vardi %d\n", unsigned(r.count()), turns, told, there);
  CHECK(there && told >= turns);
}

// ---------------- whole walks ----------------
// A town of blocks. The walker feels the cues and nothing else: "left" at a crossing is a left turn there, "left" in the
// middle of a street sends him round. Between crossings the street leads him, as a cane does along a kerb.
struct Town {
  int n = 9;
  std::vector<double> xs, ys;
  explicit Town(std::mt19937& rng) {
    std::uniform_real_distribution<double> block(45, 110);
    double x = 0, y = 0;
    for (int i = 0; i < n; ++i) {
      xs.push_back(x);
      ys.push_back(y);
      x += block(rng);
      y += block(rng);
    }
  }
};
struct Walk { bool there = false; int wrong = 0, off = 0, reroutes = 0; double metres = 0, best = 0; };

constexpr int DX[4] = {0, 1, 0, -1}, DY[4] = {1, 0, -1, 0};   // north, east, south, west

std::vector<P> plan(const Town& t, int i, int j, int gi, int gj, std::mt19937& rng) {   // a random shortest way
  std::vector<std::pair<int, int>> nodes{{i, j}};
  while (i != gi || j != gj) {
    const bool alongX = i != gi && (j == gj || rng() % 2);
    if (alongX) i += gi > i ? 1 : -1;
    else j += gj > j ? 1 : -1;
    nodes.push_back({i, j});
  }
  std::vector<P> out;
  for (size_t k = 0; k < nodes.size(); ++k) {
    uint8_t kind = k + 1 == nodes.size() ? 4 : 0;
    if (k && k + 1 < nodes.size()) {
      const int ax = nodes[k].first - nodes[k - 1].first, ay = nodes[k].second - nodes[k - 1].second;
      const int bx = nodes[k + 1].first - nodes[k].first, by = nodes[k + 1].second - nodes[k].second;
      const int cross = ax * by - ay * bx;
      kind = cross > 0 ? 1 : cross < 0 ? 2 : 0;
    }
    out.push_back({t.xs[size_t(nodes[k].first)], t.ys[size_t(nodes[k].second)], kind});
  }
  return out;
}

Walk oneWalk(uint32_t seed, double sigma, bool chipCourse, bool trace = false) {
  std::mt19937 rng(seed);
  Town t(rng);
  std::normal_distribution<double> gauss(0, 1);
  std::uniform_int_distribution<int> node(0, t.n - 1);
  int i = node(rng), j = node(rng), gi, gj;
  do { gi = node(rng); gj = node(rng); } while (std::abs(gi - i) + std::abs(gj - j) < 3);
  std::vector<P> r = plan(t, i, j, gi, gj, rng);
  Walk w;
  for (size_t k = 1; k < r.size(); ++k) w.best += std::hypot(r[k].x - r[k - 1].x, r[k].y - r[k - 1].y);
  WalkGuide g;
  uint32_t now = 1000;
  auto b = pack(r);
  g.load(b.data(), b.size(), now);
  int dir = int(rng() % 4);   // nobody knows which way he faces
  auto open = [&](int d) { const int a = i + DX[d], c = j + DY[d]; return a >= 0 && a < t.n && c >= 0 && c < t.n; };
  while (!open(dir)) dir = (dir + 1) % 4;
  double s = 0;               // metres from node (i, j) towards dir
  double ex = gauss(rng) * sigma, ey = gauss(rng) * sigma;
  int wish = 0;               // -1 left, +1 right at the next crossing
  double wishAge = 0;
  const double speed = 0.9 + 0.5 * double(rng() % 100) / 100;
  for (int sec = 0; sec < 5400; ++sec) {
    now += 1000;
    const double len = std::hypot(t.xs[size_t(i + DX[dir])] - t.xs[size_t(i)], t.ys[size_t(j + DY[dir])] - t.ys[size_t(j)]);
    s += speed;
    w.metres += speed;
    if (wish) wishAge += speed;
    if (s >= len) {
      i += DX[dir];
      j += DY[dir];
      s = 0;
      int d = wish ? (dir + wish + 4) % 4 : dir;
      wish = 0;
      if (!open(d)) d = open(dir) ? dir : open((dir + 1) % 4) ? (dir + 1) % 4 : (dir + 3) % 4;   // the end of the town
      dir = d;
    } else if (wish && wishAge > 16) {   // no crossing came: the watch meant "the other way"
      wish = 0;
      i += DX[dir];
      j += DY[dir];
      dir = (dir + 2) % 4;
      s = len - s;
    }
    const double x = t.xs[size_t(i)] + DX[dir] * s, y = t.ys[size_t(j)] + DY[dir] * s;
    const double keep = std::exp(-1.0 / 25);   // the error wanders over some 25 s, as it does between buildings
    ex = ex * keep + gauss(rng) * sigma * std::sqrt(1 - keep * keep);
    ey = ey * keep + gauss(rng) * sigma * std::sqrt(1 - keep * keep);
    const float acc = float(std::fmax(5.0, sigma * 1.5));
    float c = float(std::fmod(dir * 90.0 + gauss(rng) * 15 + 360, 360));
    g.fix(fixAt(x + ex, y + ey, acc, chipCourse, float(speed), c), now);
    const Cue q = g.due(now);
    if (q == Cue::None) continue;
    g.taken(now);
    if (trace) std::printf("  %4d s  %-7s at %.0f,%.0f dir %d off %.0f\n", sec, name(q), x, y, dir, double(g.offsetM()));
    if (q == Cue::Left || q == Cue::Right) {
      const bool again = wish == (q == Cue::Left ? -1 : 1);
      if (again && s > 16 && len - s > 16) {   // told twice and no crossing near: the other way
        i += DX[dir];
        j += DY[dir];
        dir = (dir + 2) % 4;
        s = len - s;
        wish = 0;
        continue;
      }
      wish = q == Cue::Left ? -1 : 1;
      wishAge = 0;
      if (s < 12 && sec > 3) {   // just past a crossing: he goes back the few steps to it
        // where would the turn lead?
        const int d = (dir + wish + 4) % 4;
        if (open(d)) { dir = d; s = 0; wish = 0; }
      }
    } else if (q == Cue::OffRoute) {
      ++w.off;
      const int a = s > 20 ? i + DX[dir] : i, c2 = s > 20 ? j + DY[dir] : j;   // the server draws a new one from here
      if (a != gi || c2 != gj) {
        std::vector<P> n = plan(t, a, c2, gi, gj, rng);
        if (s > 20) n.insert(n.begin(), P{x + ex, y + ey, 0});
        else n[0].x = x + ex, n[0].y = y + ey;
        if (std::hypot(n[1].x - n[0].x, n[1].y - n[0].y) < 1.0) n.erase(n.begin());
        n[0].kind = 0;
        for (size_t k = 1; k + 1 < n.size(); ++k) {
          const double cross = (n[k].x - n[k - 1].x) * (n[k + 1].y - n[k].y) - (n[k].y - n[k - 1].y) * (n[k + 1].x - n[k].x);
          const double dot = (n[k].x - n[k - 1].x) * (n[k + 1].x - n[k].x) + (n[k].y - n[k - 1].y) * (n[k + 1].y - n[k].y);
          const double ang = std::atan2(cross, dot) * 180 / M_PI;
          n[k].kind = ang > 30 ? 1 : ang < -30 ? 2 : 0;
        }
        const auto nb = pack(n);
        if (g.load(nb.data(), nb.size(), now)) ++w.reroutes;
      }
    } else if (q == Cue::Arrived) {
      w.there = std::hypot(x - t.xs[size_t(gi)], y - t.ys[size_t(gj)]) <= 15 + 3 * sigma;
      if (!w.there) ++w.wrong;
      return w;
    }
  }
  return w;
}

void town() {
  struct Row { double sigma; bool chip; double least; };
  // The least share that has to arrive is set below what was measured, so that a worse rule is noticed.
  for (const Row row : {Row{3, true, 0.97}, Row{3, false, 0.90}, Row{6, true, 0.93}, Row{6, false, 0.85}, Row{10, true, 0.80}}) {
    const int n = 300;
    int there = 0, wrong = 0, off = 0;
    double extra = 0;
    for (int k = 0; k < n; ++k) {
      const Walk w = oneWalk(uint32_t(1000 + k), row.sigma, row.chip);
      there += w.there;
      wrong += w.wrong;
      off += w.off;
      if (w.there) extra += w.metres / w.best;
    }
    std::printf("kasaba: konum hatasi %4.0f m, yon %s: %d/%d vardi, %d yanlis varis, yurunen/en kisa %.2f, yoldan cikma %.2f\n",
                row.sigma, row.chip ? "alicidan " : "konumdan", there, n, wrong, there ? extra / there : 0.0, double(off) / n);
    CHECK(there >= int(row.least * n));
    CHECK(wrong <= (row.sigma < 10 ? 0 : 3));
  }
}
}  // namespace

int main(int argc, char** argv) {
  if (argc == 4) {   // one walk, told step by step: seed sigma chipCourse
    const Walk w = oneWalk(uint32_t(std::atoi(argv[1])), std::atof(argv[2]), std::atoi(argv[3]) != 0, true);
    std::printf("vardi %d, %.0f m (en kisa %.0f), yoldan cikma %d\n", w.there, w.metres, w.best, w.off);
    return 0;
  }
  packets();
  leftAndRight(true);
  leftAndRight(false);
  mirrored();
  wrongStart();
  missedTurn();
  lostPosition();
  oldCueGoes();
  town();
  golden();
  std::printf(failures ? "walk_guide_test: %d HATA\n" : "walk_guide_test: tamam\n", failures);
  return failures ? 1 : 0;
}
