// Host test for firmware/poc/SensorGain.h (g++ -std=c++17 -fsanitize=address,undefined -I.).
// Guards the 10 Dec 2026 bug: GAINCEILING_* enum values written to an OV3660, whose driver takes the raw 10-bit
// gain ceiling, starved the auto exposure (3 = 3/16x for "night", 1 = 1/16x for "normal").
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include "firmware/poc/SensorGain.h"

namespace g = rehber::poc::camgain;
static int checks = 0;
#define CHECK(c)                                                    \
  do {                                                              \
    ++checks;                                                       \
    if (!(c)) {                                                     \
      std::fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #c); \
      std::exit(1);                                                 \
    }                                                               \
  } while (0)

int main() {
  // Raw sensors: whatever the boot read-back says, every value we write is at least 1x and fits 10 bits.
  for (uint16_t pid : {g::kOv3660Pid, g::kOv5640Pid}) {
    CHECK(g::takesRawCeiling(pid));
    for (int boot : {-1, 0, 1, 3, 4, 0x0F, 0x10, 0x40, 0xF8, 0x1F0, 0x2FF, 0x3FF, 0x400, 5000}) {
      const int n = g::normalCeiling(pid, boot), b = g::boostCeiling(pid, boot);
      CHECK(n >= g::kRawUnity && n <= g::kRawMax);
      CHECK(b >= g::kRawUnity && b <= g::kRawMax);
      CHECK(b >= n);   // night never lowers the ceiling
    }
    // A sane boot value is restored as is; the driver default gets a real boost.
    CHECK(g::normalCeiling(pid, 0xF8) == 0xF8);
    CHECK(g::boostCeiling(pid, 0xF8) == 0x1F0);
    CHECK(g::normalCeiling(pid, 0x80) == 0x80);
    // The old enum values are rejected as boot values (they would mean 1/16x .. 6/16x).
    for (int e = 0; e <= 6; ++e) CHECK(g::normalCeiling(pid, e) == g::kRawDriverDefault);
  }
  // OV2640: enum, boost 16x over the 8x default, never above 128x (6).
  CHECK(!g::takesRawCeiling(g::kOv2640Pid));
  for (int boot : {0, 1, 2, 3, 6}) {
    const int n = g::normalCeiling(g::kOv2640Pid, boot), b = g::boostCeiling(g::kOv2640Pid, boot);
    CHECK(n == 2);
    CHECK(b == 3);
    CHECK(b >= n && b <= 6);
  }
  CHECK(g::kSettleFrames >= 1 && g::kSettleFrames <= 5);
  std::printf("sensor_gain_test: %d checks OK\n", checks);
  return 0;
}
