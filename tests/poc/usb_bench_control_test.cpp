#include <cstdio>
#include <cstdlib>
#include "firmware/poc/UsbBenchControl.h"

namespace {
int checks = 0;
void check(bool ok, const char* msg) {
  ++checks;
  if (!ok) {
    std::fprintf(stderr, "FAIL: %s\n", msg);
    std::exit(1);
  }
}

void testFlashThermalAndBeacon() {
  using namespace rehber::poc::bench;
  FlashGuard g;
  bool timedOut = false;

  // Idle off
  check(g.pollIdle(0, &timedOut) == 0 && !timedOut, "idle starts off");

  // High-duty torch (>160) shuts off after 5 s and enters 6 s cooldown; a torch never exceeds the glare soft cap
  g.setTorch(200, 1000);
  check(g.torchOn() && g.torchDuty() == kFlashSoftCap, "high torch on, clamped to the soft cap");
  check(g.pollIdle(5999, &timedOut) == kFlashSoftCap && !timedOut, "high torch still on before 5 s");
  check(g.pollIdle(6000, &timedOut) == 0 && timedOut, "high torch thermal cutoff at 5 s");
  check(!g.torchOn() && g.coolingDown(6000), "cooldown active after cutoff");

  // Requests during cooldown are refused
  g.setTorch(100, 8000);
  check(!g.torchOn() && g.shotDuty(120, 8000) == 0, "cooldown blocks torch and shot flash");

  // After 6 s cooldown, torch and shot work again
  check(g.pollIdle(12000, &timedOut) == 0 && !g.coolingDown(12000), "cooldown cleared at +6 s");
  check(g.shotDuty(120, 12000) == 120, "shot duty allowed after cooldown");

  // Medium torch (100) lasts 15 s
  g.setTorch(100, 12000);
  check(g.pollIdle(26999, &timedOut) == 100 && !timedOut, "medium torch on before 15 s");
  check(g.pollIdle(27000, &timedOut) == 0 && timedOut, "medium torch cutoff at 15 s");

  // Clear cooldown, test visibility beacon: 60 ms on per 1000 ms period
  check(g.pollIdle(33000) == 0, "cooldown cleared for beacon");
  g.setBeacon(true, 33000);
  check(g.pollIdle(33000) == kBeaconDuty, "beacon on at 0 ms");
  check(g.pollIdle(33059) == kBeaconDuty, "beacon on at 59 ms");
  check(g.pollIdle(33060) == 0, "beacon off at 60 ms");
  check(g.pollIdle(33999) == 0, "beacon off at 999 ms");
  check(g.pollIdle(34000) == kBeaconDuty, "beacon on next period");
  g.setBeacon(false, 34010);
  check(g.pollIdle(34010) == 0, "beacon off when disabled");

  // Uint32 wrap-around safety
  const uint32_t nearWrap = 0xFFFFF000u;
  g.setTorch(200, nearWrap);
  check(g.pollIdle(nearWrap + 4999u, &timedOut) == kFlashSoftCap && !timedOut, "wrap-around before limit");
  check(g.pollIdle(nearWrap + 5000u, &timedOut) == 0 && timedOut, "wrap-around cutoff");
}

void testBenchButton() {
  using namespace rehber::poc::bench;
  BenchButton b;

  // Bounce shorter than 35 ms is ignored
  check(b.update(true, 100) == BenchBtnEvent::None, "bounce start");
  check(b.update(false, 120) == BenchBtnEvent::None, "bounce release ignored");
  check(b.update(false, 600) == BenchBtnEvent::None, "no event after bounce");

  // Single short tap -> Read after double-tap gap (360 ms)
  check(b.update(true, 1000) == BenchBtnEvent::None, "tap down");
  check(b.update(true, 1040) == BenchBtnEvent::None, "tap stable");
  check(b.update(false, 1150) == BenchBtnEvent::None, "tap up raw");
  check(b.update(false, 1190) == BenchBtnEvent::None, "tap up stable, waiting double gap");
  check(b.update(false, 1549) == BenchBtnEvent::None, "not yet before 360 ms");
  check(b.update(false, 1550) == BenchBtnEvent::Read, "single tap emits Read");
  check(b.update(false, 2000) == BenchBtnEvent::None, "no duplicate Read");

  // Double tap -> Light immediately on second release (no Read)
  check(b.update(true, 3000) == BenchBtnEvent::None, "dtap1 down");
  check(b.update(true, 3040) == BenchBtnEvent::None, "dtap1 stable");
  check(b.update(false, 3100) == BenchBtnEvent::None, "dtap1 up");
  check(b.update(false, 3140) == BenchBtnEvent::None, "dtap1 up stable");
  check(b.update(true, 3220) == BenchBtnEvent::None, "dtap2 down");
  check(b.update(true, 3260) == BenchBtnEvent::None, "dtap2 stable");
  check(b.update(false, 3320) == BenchBtnEvent::None, "dtap2 up");
  check(b.update(false, 3360) == BenchBtnEvent::Light, "double tap emits Light");
  check(b.update(false, 4000) == BenchBtnEvent::None, "no trailing Read after Light");

  // Long hold >= 700 ms -> Stop immediately while still held
  check(b.update(true, 5000) == BenchBtnEvent::None, "long down");
  check(b.update(true, 5040) == BenchBtnEvent::None, "long stable");
  check(b.update(true, 5739) == BenchBtnEvent::None, "long not yet at 699 ms");
  check(b.update(true, 5740) == BenchBtnEvent::Stop, "long emits Stop at 700 ms");
  check(b.update(true, 6200) == BenchBtnEvent::None, "long does not re-fire");
  check(b.update(false, 6300) == BenchBtnEvent::None, "long release");
  check(b.update(false, 6400) == BenchBtnEvent::None, "long release stable");
  check(b.update(false, 7000) == BenchBtnEvent::None, "no Read after long release");
}
// Capture flashes fill a leaky heat bucket (FlashGuard::noteShot): a fast auto-read loop at full duty ends in the
// normal cooldown, a slow one never does, and a torch that is on when the bucket overflows is cut and reported.
void testShotHeatBucket() {
  using namespace rehber::poc::bench;
  {
    FlashGuard g;
    g.setTorch(255, 0);
    check(g.torchDuty() == kFlashSoftCap, "FLASH 255 torch is clamped to the soft cap");
    g.setTorch(0, 1);
    check(!g.torchOn(), "torch off");
  }
  {
    // 400 ms full-duty shots every 1000 ms: +400, -250 per cycle -> overflow after a few dozen shots.
    FlashGuard g;
    uint32_t t = 10000;
    int shots = 0;
    bool cooled = false;
    for (; shots < 200 && !cooled; ++shots, t += 1000) {
      const uint8_t d = g.shotDuty(255, t);
      check(d == 255, "shot allowed before the budget is spent");
      g.noteShot(d, 400, t + 400);
      cooled = g.coolingDown(t + 400);
    }
    check(cooled, "fast full-duty shots reach the cooldown");
    check(shots > 10 && shots < 60, "cooldown after a plausible number of fast shots");
    check(g.shotDuty(255, t) == 0, "shot refused while cooling down");
    check(g.shotHeatMs() == 0, "bucket emptied when the cooldown starts");
    check(g.shotDuty(255, t + FlashGuard::kCooldownMs + 10) == 255, "shots allowed again after the cooldown");
  }
  {
    // 400 ms full-duty shots every 2000 ms (20 %, under the 25 % drain): never cools down.
    FlashGuard g;
    for (uint32_t i = 0, t = 5000; i < 500; ++i, t += 2000) {
      g.noteShot(g.shotDuty(255, t), 400, t + 400);
      check(!g.coolingDown(t + 400), "slow shots never cool down");
    }
    // Gentle duty counts a ninth: 400 ms at duty 50 adds 45 ms.
    FlashGuard h;
    h.noteShot(50, 400, 100000);
    check(h.shotHeatMs() == 45, "low-duty shot weighted 1/9");
    h.noteShot(100, 300, 100000);
    check(h.shotHeatMs() == 145, "medium-duty shot weighted 1/3");
    // Draining in 5 ms polls loses nothing: 4000 ms drains 1000 ms of heat however it is polled.
    h.noteShot(255, 2000, 100000);
    for (uint32_t t = 100005; t <= 104000; t += 5) h.pollIdle(t);
    check(h.shotHeatMs() == 2145 - 1000, "drain keeps the remainder between polls");
  }
  {
    // A torch that is on when the shot bucket overflows is cut, and pollIdle reports it exactly once.
    FlashGuard g;
    g.setTorch(40, 0);   // gentle torch, 45 s limit
    g.noteShot(255, 5000, 100);
    bool timedOut = false;
    check(g.pollIdle(101, &timedOut) == 0 && timedOut && !g.torchOn(), "torch cut by the shot bucket, reported");
    check(g.pollIdle(102, &timedOut) == 0 && !timedOut, "reported only once");
  }
}
// FlashSettle with luma series recorded from the board's live preview after the LED came on (10 Dec 2026).
void testFlashSettle() {
  using namespace rehber::poc::bench;
  auto run = [](const int* l, int n, uint32_t stepMs, int* at, bool* timedOut) {
    FlashSettle s;
    s.start(1000);
    for (int i = 0; i < n; ++i) {
      if (s.settled(l[i], 1000 + uint32_t(i + 1) * stepMs)) {
        *at = i;
        *timedOut = s.timedOut();
        return true;
      }
    }
    return false;
  };
  int at = -1;
  bool to = false;
  // Overshoot, a one-step pause (182, 181) while the AEC still moves, then a steady 145: three frames must agree.
  const int quick[] = {138, 190, 198, 182, 181, 155, 145, 143, 143};
  check(run(quick, 9, 70, &at, &to) && at == 8 && !to, "settles once three frames agree, not on a one-step pause");
  // Steady but blown out (243, 244): never accepted early.
  const int blown[] = {146, 250, 252, 244, 243, 242, 219, 221, 200, 170, 155, 120, 97, 110, 106, 121, 135, 127, 112,
                       95, 96, 98, 108};
  check(run(blown, 23, 60, &at, &to) && blown[at] <= FlashSettle::kMaxLuma && at == 21 && !to,
        "a steady white run (244, 243, 242) is skipped, the AEC's later steady frame is sent");
  // Two near-equal frames from before the LED (GRAB_LATEST) cannot settle on their own: kMinFrames.
  const int stale[] = {120, 121, 240, 230, 180, 150, 148, 147};
  check(run(stale, 8, 70, &at, &to) && at == 7, "stale pre-flash frames are not taken as settled");
  // A LED that does not reach the scene changes nothing: three equal frames are the right answer.
  const int far[] = {120, 120, 121};
  check(run(far, 3, 70, &at, &to) && at == 2 && !to, "an unaffected scene settles at once");
  // Never steady: the latest frame goes at kMaxMs.
  const int hunt[] = {250, 200, 250, 200, 250, 200, 250, 200, 250, 200, 250, 200, 250, 200, 250, 200, 250, 200};
  check(run(hunt, 18, 100, &at, &to) && to && uint32_t(at + 1) * 100 >= FlashSettle::kMaxMs, "times out at kMaxMs");
  // An unmeasurable frame (-1) never counts as steady.
  const int bad[] = {-1, -1, -1, 140, 141, 142};
  check(run(bad, 6, 70, &at, &to) && at == 5, "unmeasured frames do not settle");
}
}  // namespace

int main() {
  testFlashSettle();
  testFlashThermalAndBeacon();
  testShotHeatBucket();
  testBenchButton();
  std::printf("usb_bench_control_test: %d checks OK\n", checks);
  return 0;
}
