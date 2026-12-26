// Host test for firmware/esp32/RehberKamera/PreFlightGate.h: what is decided before the LTE modem is woken
// (g++ -std=c++17 -fsanitize=address,undefined -I.).
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <vector>
#include "firmware/esp32/RehberKamera/PreFlightGate.h"

using rehber_kamera::WarmUp;
static int checks = 0;
#define CHECK(c)                                                    \
  do {                                                              \
    ++checks;                                                       \
    if (!(c)) {                                                     \
      std::fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #c); \
      std::exit(1);                                                 \
    }                                                               \
  } while (0)

// The sketch's loop: one frame every `periodMs`. Returns the time the sent frame was taken; `luma` gets its brightness.
static uint32_t run(uint32_t t0, uint32_t periodMs, const std::function<int(uint32_t)>& scene, int& luma) {
  WarmUp w;
  w.start(t0);
  for (uint32_t t = periodMs;; t += periodMs) {
    luma = scene(t);
    if (w.done(luma, t0 + t)) return t;
    CHECK(t < 5000);   // it must end
  }
}

int main() {
  int luma = 0;
  for (uint32_t t0 : std::vector<uint32_t>{0u, 70000u, 0xFFFFFFFFu - 200u}) {
    // The old sketch took the third frame (~300 ms). The exposure climbs until 900 ms here: that frame is still dark.
    const auto ramp = [](uint32_t t) { return t < 900 ? int(8 + t / 8) : 120; };
    const uint32_t t = run(t0, 100, ramp, luma);
    CHECK(t >= 1000 && t <= 1200 && luma == 120);
    CHECK(ramp(300) < 50);
    // Already steady: never before 300 ms, however fast the frames come, and soon after it.
    CHECK(run(t0, 40, [](uint32_t) { return 110; }, luma) == 320);
    CHECK(run(t0, 130, [](uint32_t) { return 110; }, luma) == 390);   // three frames are needed to call it steady
    // Hunting exposure, a white page that stays blown out, or a dark room: the limit decides, not the light.
    CHECK(run(t0, 100, [](uint32_t s) { return s / 100 % 2 ? 60 : 180; }, luma) == 1500);
    CHECK(run(t0, 100, [](uint32_t) { return 240; }, luma) == 1500);
    CHECK(run(t0, 100, [](uint32_t) { return 5; }, luma) == 1500 && luma == 5);
    // A slow start in a lit room: 3-4 grey levels per frame look steady while the picture is still nearly black. At
    // 300 ms this frame would have been refused as too dark.
    const auto slow = [](uint32_t t) { return t < 600 ? int(5 + t / 30) : t < 1000 ? int(25 + (t - 600) / 4) : 125; };
    CHECK(slow(300) < 18);
    CHECK(run(t0, 100, slow, luma) == 1200 && luma == 125);
    // Damaged frames (-1) never count as steady.
    CHECK(run(t0, 100, [](uint32_t s) { return s < 700 ? -1 : 90; }, luma) == 900 && luma == 90);
    // One torn frame just at the limit is skipped; when nothing can be measured the wait still ends.
    CHECK(run(t0, 100, [](uint32_t s) { return s == 1500 ? -1 : s / 100 % 2 ? 60 : 180; }, luma) == 1600 && luma == 180);
    CHECK(run(t0, 100, [](uint32_t) { return -1; }, luma) == 2000 && luma == -1);
  }
  // Exactly the server's limits (services/ocr/app.py should_fast_reject), so nothing readable is refused here.
  rehber::poc::frame::FrameStats s;
  const auto refused = [&s](uint8_t luma) {
    s.meanLuma = luma;
    return rehber_kamera::serverWouldRefuse(s);
  };
  s.sharpness = 1;
  CHECK(refused(0) && refused(17) && !refused(18) && !refused(120) && !refused(250) && refused(251));
  s.sharpness = 0;   // never measured: the server decides, as before
  CHECK(!refused(0) && !refused(255));
  std::printf("kamera_preflight_test: %d checks passed\n", checks);
  return 0;
}
