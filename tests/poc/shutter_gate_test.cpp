// Host test for firmware/poc/ShutterGate.h (g++ -std=c++17 -fsanitize=address,undefined -I.).
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include "firmware/poc/ShutterGate.h"

using rehber::poc::ShutterGate;
static int checks = 0;
#define CHECK(c)                                                    \
  do {                                                              \
    ++checks;                                                       \
    if (!(c)) {                                                     \
      std::fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #c); \
      std::exit(1);                                                 \
    }                                                               \
  } while (0)

// Feeds 50 Hz samples of rate(t) and returns how long a capture asked for at `askMs` waits.
template <typename Rate>
static uint32_t waited(Rate rate, uint32_t t0, uint32_t askMs, uint32_t maxMs, uint32_t lastSampleMs = 100000) {
  ShutterGate g;
  for (uint32_t t = 0; t < 20000; ++t) {
    if (t % 20 == 0 && t <= lastSampleMs) g.sample(rate(t), t0 + t);
    if (t >= askMs && g.open(t0 + t, t0 + askMs, maxMs)) return t - askMs;
  }
  return 99999;
}

int main() {
  constexpr uint32_t kMax = 400;
  // The clock's start must not matter, including across the millis() wrap.
  for (uint32_t t0 : {0u, 5000u, 0xFFFFFFFFu - 1000u}) {
    // A wrist that is already still costs nothing.
    CHECK(waited([](uint32_t) { return 1.0f; }, t0, 1000, kMax) == 0);
    // A wrist that keeps turning gets its frame at the limit, never later.
    CHECK(waited([](uint32_t) { return 40.0f; }, t0, 1000, kMax) == kMax);
    // It settles 200 ms after the request: the frame comes one hold time later, well before the limit.
    const uint32_t w = waited([](uint32_t t) { return t < 1200 ? 30.0f : 2.0f; }, t0, 1000, kMax);
    CHECK(w >= 200 + ShutterGate::kHoldMs - 20 && w <= 200 + ShutterGate::kHoldMs + 20);
    // Shaking back and forth: the rate passes through zero at each turning point, which is not stillness.
    CHECK(waited([](uint32_t t) { return std::fabs(30.0f * std::sin(float(t) * 0.0314f)); }, t0, 1000, kMax) == kMax);
    // No limit: no wait at all (Config.h REHBER_POC_STILL_WAIT_MS 0).
    CHECK(waited([](uint32_t) { return 40.0f; }, t0, 1000, 0) == 0);
    // The IMU died while the wrist was turning: after kStaleMs the gate opens.
    CHECK(waited([](uint32_t) { return 40.0f; }, t0, 1000, kMax, 1000) == ShutterGate::kStaleMs);
    // A broken reading is not stillness.
    CHECK(waited([](uint32_t) { return NAN; }, t0, 1000, kMax) == kMax);
  }
  // Weeks without motion do not turn "still" into "moving" when the 32-bit age wraps.
  ShutterGate idle;
  uint32_t t = 0;
  for (int i = 0; i < 4000; ++i, t += 1000000u) idle.sample(0.5f, t);
  CHECK(idle.open(t - 1000000u, t - 1000000u, kMax));
  // No IMU at all.
  ShutterGate none;
  CHECK(none.open(1000, 1000, kMax));
  // A sample stamped just after the camera task read its clock: moving stays moving, still stays still.
  ShutterGate g;
  g.sample(40.0f, 1001);
  CHECK(!g.open(1000, 990, kMax));
  ShutterGate h;
  h.sample(40.0f, 900);
  for (uint32_t s = 920; s <= 1001; s += 20) h.sample(1.0f, s);
  h.sample(1.0f, 1001);
  CHECK(h.open(1000, 990, kMax));
  std::printf("shutter_gate_test: %d checks passed\n", checks);
  return 0;
}
