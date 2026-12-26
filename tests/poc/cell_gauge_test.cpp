// Host test for firmware/poc/CellGauge.h (g++ -std=c++17 -fsanitize=address,undefined -I.).
// The LiPo curve (monotonic, its anchor points, clamps), the median of resting readings (an odd reading cannot move
// it, readiness after three, the window of five), and readings that are not readings (USB 0 V, absurd values).
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include "firmware/poc/CellGauge.h"

using namespace rehber::poc;
static int checks = 0;
#define CHECK(c)                                                       \
  do {                                                                 \
    ++checks;                                                          \
    if (!(c)) {                                                        \
      std::fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #c); \
      std::exit(1);                                                    \
    }                                                                  \
  } while (0)

int main() {
  // ---- curve ----
  for (uint8_t i = 0; i < kLipoCurvePoints; ++i) CHECK(cellPercent(kLipoCurve[i].mv) == kLipoCurve[i].pct);
  for (uint8_t i = 1; i < kLipoCurvePoints; ++i) CHECK(kLipoCurve[i].mv < kLipoCurve[i - 1].mv && kLipoCurve[i].pct < kLipoCurve[i - 1].pct);
  uint8_t prev = 0;
  for (uint16_t mv = 2500; mv <= 4500; ++mv) {   // monotonic, 0..100
    const uint8_t p = cellPercent(mv);
    CHECK(p >= prev && p <= 100);
    prev = p;
  }
  CHECK(cellPercent(0) == 0 && cellPercent(3270) == 0 && cellPercent(3271) == 0 && cellPercent(4300) == 100);
  CHECK(cellPercent(3690) == 10 && cellPercent(3650) == 8 && cellPercent(3900) == 64 && cellPercent(3450) == 3);
  static_assert(cellPercent(3700) == 13, "constexpr");

  // ---- gauge ----
  CellGauge g;
  CHECK(!g.ready() && g.count() == 0 && g.medianMv() == 0 && g.percent() == 0);
  g.add(3900);
  g.add(3905);
  CHECK(!g.ready() && g.medianMv() == 3902);                 // two: their mean
  g.add(3500);                                               // one odd reading (a sag that slipped through)
  CHECK(g.ready() && g.medianMv() == 3900);
  g.add(3910);
  g.add(3895);
  CHECK(g.count() == 5 && g.medianMv() == 3900);
  // the window is 5: the cell really drops, the median follows after 3 new readings
  g.reset();
  for (int i = 0; i < 5; ++i) g.add(3900);
  g.add(3600);
  g.add(3600);
  CHECK(g.medianMv() == 3900);
  g.add(3600);
  CHECK(g.medianMv() == 3600 && g.percent() == 5);
  // not readings: USB (Pil_SW 0 V), a dropped conversion, nonsense
  const uint8_t n = g.count();
  g.add(0);
  g.add(1200);
  g.add(65535);
  g.add(4600);
  CHECK(g.count() == n && g.medianMv() == 3600);
  g.reset();
  CHECK(!g.ready() && g.medianMv() == 0);
  // ascending, descending and equal inputs
  for (uint16_t v : {3700, 3710, 3720, 3730, 3740}) g.add(v);
  CHECK(g.medianMv() == 3720);
  g.reset();
  for (uint16_t v : {3740, 3730, 3720, 3710, 3700, 3690}) g.add(v);
  CHECK(g.medianMv() == 3710);
  g.reset();
  for (int i = 0; i < 7; ++i) g.add(3800);
  CHECK(g.medianMv() == 3800 && g.percent() == 40);

  std::printf("cell_gauge_test: %d checks ok\n", checks);
  return 0;
}
