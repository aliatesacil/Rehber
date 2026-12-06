#include "../../firmware/system/ChargeFeedback.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <initializer_list>

using namespace rehber::system;
using namespace rehber::haptics;

namespace {
struct MockOut final : TactonOutput {
  uint16_t drive = 0;
  bool setDrive(uint16_t p) override {
    drive = p;
    return true;
  }
};
}  // namespace

int main() {
  // 1. Clean dock -> debounced Started -> Full -> Clean undock
  {
    ChargeFeedback cf;
    assert(cf.poll(false, false, 42, false, 0).notice == ChargeNotice::None);
    // Micro-bounce while sliding into funnel (<150 ms) should not fire falsely
    assert(cf.poll(true, false, 42, false, 100).notice == ChargeNotice::None);
    assert(cf.poll(false, false, 42, false, 160).notice == ChargeNotice::None);
    assert(!cf.isDocked());

    // Settled firmly into magnetic funnel dock
    assert(cf.poll(true, false, 42, false, 200).notice == ChargeNotice::None);
    auto ev = cf.poll(true, false, 42, false, 350);
    assert(ev.notice == ChargeNotice::Started);
    assert(ev.tacton == TactonId::ChargeStarted);
    assert(ev.batteryPct == 42);
    assert(std::strstr(chargeNoticeText(ev.notice), "başladı") != nullptr);
    assert(cf.isDocked());

    // Reaches 100% in daytime -> ChargeFull chime once
    auto full = cf.poll(true, true, 100, false, 50000);
    assert(full.notice == ChargeNotice::Full && full.tacton == TactonId::ChargeFull);
    assert(cf.poll(true, true, 100, false, 51000).notice == ChargeNotice::None);

    // Lifted off dock cleanly (>2 s after docking) -> Removed confirmation
    assert(cf.poll(false, false, 100, false, 60000).notice == ChargeNotice::None);
    auto off = cf.poll(false, false, 100, false, 60150);
    assert(off.notice == ChargeNotice::Removed && off.tacton == TactonId::ChargeDisconnected);
    assert(!cf.isDocked());
  }

  // 2. Poor contact / unstable dock drop inside 2 s triggers unmistakable warning
  {
    ChargeFeedback cf;
    cf.poll(false, false, 30, false, 0);
    cf.poll(true, false, 30, false, 100);
    assert(cf.poll(true, false, 30, false, 250).notice == ChargeNotice::Started);
    // Drops 800 ms later (loose seating!)
    cf.poll(false, false, 30, false, 1050);
    auto poor = cf.poll(false, false, 30, false, 1200);
    assert(poor.notice == ChargeNotice::PoorContact);
    assert(poor.tacton == TactonId::ChargePoorContact);
    assert(std::strstr(chargeNoticeText(poor.notice), "zayıf") != nullptr);
  }

  // 3. Quiet night mode suppresses 3 AM full-charge chime
  {
    ChargeFeedback cf;
    cf.poll(false, false, 80, true, 0);
    cf.poll(true, false, 80, true, 100);
    assert(cf.poll(true, false, 80, true, 260).notice == ChargeNotice::Started);
    assert(cf.poll(true, true, 100, true, 90000).notice == ChargeNotice::None);
  }

  // 4. All 4 new charging tactons play cleanly through TactonPlayer
  {
    MockOut out;
    TactonPlayer player(out);
    player.begin(0);
    for (TactonId id : {TactonId::ChargeStarted, TactonId::ChargeDisconnected,
                        TactonId::ChargePoorContact, TactonId::ChargeFull}) {
      assert(player.play(id, 0));
      assert(out.drive > 0);
      uint32_t t = 0;
      while (player.busy() && t < 1000) {
        t += 10;
        player.poll(t);
      }
      assert(!player.busy() && out.drive == 0);
    }
  }

  // 5. 32-bit millis rollover safety
  {
    ChargeFeedback cf;
    const uint32_t base = UINT32_MAX - 100u;
    cf.poll(false, false, 50, false, base);
    cf.poll(true, false, 50, false, base + 50u);
    auto ev = cf.poll(true, false, 50, false, base + 210u);
    assert(ev.notice == ChargeNotice::Started);
  }

  std::printf("charge_feedback_test: PASS\n");
  return 0;
}
