// Host ASan/UBSan test for blind-user 2-button UX, rhythmic LRA tactons, and v83 privacy park.
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>
#include "../../firmware/haptics/TactonHaptic.h"
#include "../../firmware/mechanics/DrumMotion.h"
#include "../../firmware/system/BlindButtonUx.h"

namespace {
struct FakeOut final : rehber::haptics::TactonOutput {
  std::vector<uint16_t> writes;
  uint16_t current = 0;
  bool failNext = false;
  bool setDrive(uint16_t permille) override {
    if (failNext) return false;
    current = permille;
    writes.push_back(permille);
    return true;
  }
};

void testTactons() {
  using namespace rehber::haptics;
  FakeOut out;
  TactonPlayer p(out);
  p.begin(0);
  assert(p.state() == TactonState::Idle && out.current == 0);

  // Left = 2 short taps (65ms on, 90ms gap, 65ms on)
  assert(p.play(TactonId::Left, 10));
  assert(out.current == 900 && p.busy());
  for (uint32_t t = 20; t <= 300; t += 10) p.poll(t);
  assert(!p.busy() && out.current == 0);
  // Expect: 0(begin), 900(pulse1), 0(gap), 900(pulse2), 0(end)
  assert(out.writes.size() == 5);
  assert(out.writes[1] == 900 && out.writes[2] == 0 && out.writes[3] == 900 && out.writes[4] == 0);

  // OffRoute (non-interruptible) blocks WorkingTick and Straight, but Stopped MUST preempt!
  assert(p.play(TactonId::OffRoute, 400));
  assert(!p.play(TactonId::WorkingTick, 410));
  assert(!p.play(TactonId::Straight, 415));
  assert(p.play(TactonId::Stopped, 420));
  assert(p.active() == TactonId::Stopped && out.current == 950);
  p.stop(430);
  assert(!p.busy() && out.current == 0);

  // Late poll watchdog (> 100 ms stall) must shut off output and enter Fault.
  assert(p.play(TactonId::Right, 500));
  p.poll(650);
  assert(p.state() == TactonState::Fault && out.current == 0);
  assert(!p.play(TactonId::Left, 660));
}

void testBlindButtonUx() {
  using namespace rehber::system;
  BlindButtonUx ux;

  // 1. Single short READ -> fires after double-press window (450 ms)
  assert(ux.poll(true, false, 100) == UserAction::None);
  assert(ux.poll(false, false, 200) == UserAction::None);
  assert(ux.poll(false, false, 600) == UserAction::None);
  assert(ux.poll(false, false, 651) == UserAction::ReadOrCapture);

  // 2. Double short READ (within 450 ms) -> RepeatLastRead immediately on 2nd release
  assert(ux.poll(true, false, 1000) == UserAction::None);
  assert(ux.poll(false, false, 1080) == UserAction::None);
  assert(ux.poll(true, false, 1250) == UserAction::None);
  assert(ux.poll(false, false, 1330) == UserAction::RepeatLastRead);
  assert(ux.poll(false, false, 2000) == UserAction::None);

  // 3. Long READ (>= 1500 ms) -> SpeakStatus
  assert(ux.poll(true, false, 3000) == UserAction::None);
  assert(ux.poll(true, false, 4499) == UserAction::None);
  assert(ux.poll(true, false, 4500) == UserAction::SpeakStatus);
  assert(ux.poll(false, false, 4600) == UserAction::None);

  // 4. Short STOP -> unconditional StopAll (even if READ was pending)
  assert(ux.poll(true, false, 5000) == UserAction::None);
  assert(ux.poll(false, false, 5050) == UserAction::None);
  assert(ux.poll(false, true, 5100) == UserAction::None);
  assert(ux.poll(false, false, 5180) == UserAction::StopAll);
  assert(ux.poll(false, false, 6000) == UserAction::None);

  // 5. Long STOP (>= 1500 ms) -> CycleVolume
  assert(ux.poll(false, true, 7000) == UserAction::None);
  assert(ux.poll(false, true, 8500) == UserAction::CycleVolume);
  assert(ux.poll(false, false, 8600) == UserAction::None);

  // 6. Both buttons held >= 3000 ms -> SosTrigger (and release does not trigger stray Stop/Read)
  assert(ux.poll(true, true, 10000) == UserAction::None);
  assert(ux.poll(true, true, 12999) == UserAction::None);
  assert(ux.poll(true, true, 13000) == UserAction::SosTrigger);
  assert(ux.poll(false, false, 13100) == UserAction::None);

  // 7. Working progress tick every 2000 ms while busy
  assert(!ux.pollWorkingTick(false, 0));
  assert(!ux.pollWorkingTick(true, 100));
  assert(!ux.pollWorkingTick(true, 2099));
  assert(ux.pollWorkingTick(true, 2100));
  assert(!ux.pollWorkingTick(true, 4099));
  assert(ux.pollWorkingTick(true, 4100));

  // 8. Offline ambient light classification & LED trigger + wrist flip
  assert(classifyAmbientLight(15) == AmbientLight::Dark);
  assert(classifyAmbientLight(60) == AmbientLight::Dim);
  assert(classifyAmbientLight(180) == AmbientLight::Bright);
  assert(shouldEnableCaptureLed(40) && !shouldEnableCaptureLed(120));

  BlindUserPreferences prefs;
  assert(prefs.cycleVolume() == VolumeLevel::High);
  assert(prefs.cycleVolume() == VolumeLevel::Low);
  assert(prefs.mapDrumTiltDeg(30.f) == 30.f);
  prefs.wrist = WristSide::Right;
  assert(prefs.mapDrumTiltDeg(30.f) == -30.f);
}

void testErgonomicDrumPark() {
  using namespace rehber::mechanics;
  DrumMotion dm(DrumGeometry::ergonomicV83(), DrumLimits::ergonomicV83());
  assert(!dm.isParked());
  assert(dm.park(0));
  for (uint32_t t = 1000; t <= 2000000; t += 1000) dm.poll(t);
  assert(dm.isParked());
  assert(std::fabs(dm.angleDeg() - (-110.f)) < 0.2f);
  // Out-of-range check
  assert(!dm.moveTo(-120.f, 2100000));
  assert(dm.fault() == DrumFault::Range);
}
}  // namespace

int main() {
  testTactons();
  testBlindButtonUx();
  testErgonomicDrumPark();
  std::puts("blind_ux_and_tacton_test: PASS");
  return 0;
}
