// Comprehensive host ASan/UBSan test suite covering:
//  1) Coexistence of ALL shared firmware headers (LoadArbiter + ComfortGuard + WristbandAssistRuntime)
//  2) Safety tacton preemption (life-safety alarms over nav/charge cues) & neuropathy fallback
//  3) Thermal ComfortGuard same-ms glitch & pre-charge guard + WearFitMonitor sleep-gap/fragile-skin/breakaway
//  4) 32-bit millis rollover safety across FallDetector, VisibilityBeacon, AudioFrontEnd, SoundAlertDetector, SoftLedRamp
//  5) All-ages UserProfiles (Child/Standard/Senior/Expert): presbycusis 500..2000 Hz earcons,
//     Senior tremor debounce/bounce guard/wider clock, Child volume cap/pocket shield/breakaway, 0 ms STOP barge-in
//  6) Ultra-fast Q&A: PreWarmCoordinator (touch + wrist-raise), FastJpegGate glare/blur rejection,
//     RehberKamera PreFlightGate, <50 ms LocalFastPath, MultimodalRuntime local answers + barge-in
//  7) Stage-driven AnswerWait + LowLightAssist SoftLedRamp (glare backoff + thermal duty cap) + AmbientLightFinder
//  8) BLE v1 extended protocol (opcodes 0..7 + 9..24, events 0..15, WAIT_FIX=8 rejected; nRF52 up to 22) & unified WristbandAssistRuntime
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>

#include "../../firmware/esp32/RehberKamera/PreFlightGate.h"
#include "../../firmware/haptics/AdaptiveHaptics.h"
#include "../../firmware/haptics/HapticClock.h"
#include "../../firmware/haptics/TactonHaptic.h"
#include "../../firmware/health/FallDetector.h"
#include "../../firmware/health/WearFitMonitor.h"
#include "../../firmware/mechanics/DrumMotion.h"
#include "../../firmware/nrf52/RehberBileklik/Protocol.h"
#include "../../firmware/protocol/BleAssistProtocol.h"
#include "../../firmware/sensors/AudioFrontEnd.h"
#include "../../firmware/sensors/MemsMicProfile.h"
#include "../../firmware/sensors/SoundAlertDetector.h"
#include "../../firmware/system/AnswerWait.h"
#include "../../firmware/system/BlindButtonUx.h"
#include "../../firmware/system/ChargeFeedback.h"
#include "../../firmware/system/ComfortGuard.h"
#include "../../firmware/system/FastReadPipeline.h"
#include "../../firmware/system/LoadArbiter.h"
#include "../../firmware/system/LowLightAssist.h"
#include "../../firmware/system/MultimodalRuntime.h"
#include "../../firmware/system/UserProfile.h"
#include "../../firmware/system/WristbandAssistRuntime.h"

namespace {
using namespace rehber;

struct RecordingMotor final : haptics::TactonOutput {
  std::vector<uint16_t> writes;
  uint16_t current = 0;
  bool setDrive(uint16_t permille) override {
    current = permille;
    writes.push_back(permille);
    return true;
  }
};

std::vector<uint8_t> makeJpeg(size_t bytes) {
  std::vector<uint8_t> buf(bytes, 0x44);
  if (bytes >= 4) {
    buf[0] = 0xFF;
    buf[1] = 0xD8;
    buf[bytes - 2] = 0xFF;
    buf[bytes - 1] = 0xD9;
  }
  return buf;
}

void testHeaderCoexistence() {
  // Proves LoadArbiter's LoadBudget and ComfortGuard's ThermalBudget coexist cleanly.
  system::LoadBudget powerBudget{};
  system::LoadArbiter arbiter(powerBudget);
  system::ComfortGuard guard;
  system::ThermalBudget thermal = guard.update(100, 34.0f, true, false);
  assert(arbiter.active(system::Load::Base));
  assert(thermal.cameraAllowed && !thermal.chargeAllowed);  // worn -> never allow charge start
}

void testSafetyPreemptionAndNeuropathy() {
  using namespace haptics;
  RecordingMotor motor;
  TactonPlayer player(motor);
  player.begin(0);

  // WorkingTick must be ultra-soft (<= 250 permille) and never preempt an active cue.
  const TactonPattern wt = patternFor(TactonId::WorkingTick);
  assert(wt.count == 1 && wt.steps[0].intensityPermille <= 250u);

  // Critical fix: life-safety alarms MUST preempt non-interruptible Arrived / OffRoute / ChargePoorContact!
  assert(player.play(TactonId::Arrived, 10));
  assert(!player.play(TactonId::WorkingTick, 20));
  assert(!player.play(TactonId::WaitStageStep, 20));
  assert(!player.play(TactonId::Left, 20));
  assert(player.play(TactonId::AlarmSmoke, 30));
  assert(player.active() == TactonId::AlarmSmoke);
  // Stopped unconditionally preempts even AlarmSmoke.
  assert(player.play(TactonId::Stopped, 40));
  assert(player.active() == TactonId::Stopped);
  player.stop(50);

  // CarHorn / Siren / FallWarning / BreakawayAlert all preempt ChargePoorContact.
  for (TactonId alarm : {TactonId::AlertHorn, TactonId::AlertSiren, TactonId::FallWarning,
                         TactonId::BreakawayAlert}) {
    assert(player.play(TactonId::ChargePoorContact, 100));
    assert(player.play(alarm, 110));
    assert(player.active() == alarm);
    player.stop(120);
  }

  // AdaptiveHaptics safety guards: walkFullRmsG <= walkStartRmsG & walkingBoostX100 < 100.
  AdaptiveHapticConfig badCfg{};
  badCfg.walkStartRmsG = 0.30f;
  badCfg.walkFullRmsG = 0.20f;  // inverted span
  badCfg.walkingBoostX100 = 80; // below 100 (would underflow without guard)
  AdaptiveTactonOutput safeOut(motor, badCfg);
  HapticContext walkCtx{};
  walkCtx.motionRmsG = 0.50f;
  safeOut.setContext(walkCtx);
  const uint16_t mapped = safeOut.map(500, CueClass::Normal);
  assert(mapped >= safeOut.floorPermille() && mapped <= 1000u);

  // Neuropathy fallback: PerceptionStaircase ceilingHit -> 1.5x pulse width stretch + audio cue flag.
  StaircaseConfig weirdSc{};
  weirdSc.startPermille = 5000;
  weirdSc.minStep = 0;
  PerceptionStaircase sc(weirdSc);
  assert(sc.level() <= 1000u);
  int guardIter = 0;
  while (!sc.done() && guardIter++ < 50) sc.answer(false);
  assert(sc.done() && sc.ceilingHit());

  AdaptiveTactonOutput neuroOut(motor);
  neuroOut.applyCalibration(sc);
  assert(neuroOut.neuropathyFallback());
  assert(neuroOut.recommendedPulseScaleX100() == 150u);
  assert(neuroOut.requiresAudioReinforcement());

  TactonPlayer neuroPlayer(neuroOut);
  neuroPlayer.begin(0);
  // KeyClick is 15 ms -> with 1.5x neuropathy stretch becomes ~23 ms.
  assert(playAdaptive(neuroPlayer, neuroOut, TactonId::KeyClick, 0));
  neuroPlayer.poll(18);
  assert(neuroPlayer.busy());  // still on past 15 ms!
  neuroPlayer.poll(25);
  assert(!neuroPlayer.busy() && motor.current == 0);

  // Adaptive HapticClock respects off-wrist suppression & quiet mode floor.
  StepSequencePlayer clk(neuroOut);
  const ClockPattern pat = encodeTime(9, 15, ClockTiming::senior());
  HapticContext offCtx{};
  offCtx.worn = false;
  neuroOut.setContext(offCtx);
  assert(!playAdaptiveClock(clk, neuroOut, pat, 100));
  HapticContext quietCtx{};
  quietCtx.worn = true;
  quietCtx.quiet = true;
  neuroOut.setContext(quietCtx);
  assert(playAdaptiveClock(clk, neuroOut, pat, 100));
  assert(clk.active() && motor.current == neuroOut.floorPermille());
  clk.stop();
}

void testComfortThermalAndWearFitBugs() {
  using namespace system;
  using namespace health;

  // 1. ComfortGuard rejects same-ms (dt == 0) thermal spike glitch & blocks pre-charge on wrist.
  ComfortGuard g;
  ThermalBudget b = g.update(1000, 35.0f, true, false);
  assert(g.level() == ThermalLevel::Normal && !b.chargeAllowed);
  assert(g.bleThermalCode() == 0u);
  // Same millisecond 20 degC jump MUST be rejected as glitch!
  b = g.update(1000, 55.0f, true, false);
  assert(g.level() == ThermalLevel::Normal && std::fabs(g.lastSkinC() - 35.0f) < 0.01f);
  // Off-wrist allows charging.
  b = g.update(2000, 35.0f, false, false);
  assert(b.chargeAllowed && b.chargeCurrentMaxPermille == 1000u);

  // Stale sensor 49.7-day rollover & hot-recovery regression:
  // Once stale (>5000 ms), haveSample_ clears so (a) dead NaN sensor across wrap back to
  // lastSampleMs_ NEVER clears sensorFault_, and (b) recovery directly to a hot 42.5 C reading
  // from an old 20 C sample is accepted immediately (never rejected against stale lastC_).
  ComfortGuard gStale;
  gStale.update(1000u, 20.0f, true, false);
  gStale.update(7000u, NAN, true, false);  // stale -> haveSample_ cleared
  assert(gStale.sensorFault() && gStale.level() == ThermalLevel::Hot);
  // 49.7-day rollover lands right back at t=1100 (within 5000 ms of original 1000!): still fault!
  gStale.update(1100u, NAN, true, false);
  assert(gStale.sensorFault() && gStale.level() == ThermalLevel::Hot);
  // Sensor recovers directly to 42.5 C hot reading -> MUST accept immediately as Critical!
  ThermalBudget hotRec = gStale.update(1200u, 42.5f, true, false);
  assert(!gStale.sensorFault() && gStale.level() == ThermalLevel::Critical && !hotRec.cameraAllowed);

  // 2. WearFitMonitor rejects huge sleep-gap dt so 1 noisy sample cannot bypass debounce.
  WearFitMonitor wm;
  wm.update({1000, 0.01f, 0.3f, 0.0f, 0.0f});  // OffWrist
  assert(!wm.worn());
  // 20-second deep-sleep wake with 1 noisy high-IR sample must NOT flip to OnWrist!
  wm.update({21000, 0.60f, 0.01f, 1.0f, 0.01f});
  assert(!wm.worn());
  // Normal 1 s samples meet 1.5 s debounce properly.
  wm.update({22000, 0.60f, 0.01f, 1.0f, 0.01f});
  wm.update({23000, 0.60f, 0.01f, 1.0f, 0.01f});
  assert(wm.worn());

  // 3. Senior fragileSkin() detects tightness earlier (1.0 N target) than standard().
  WearFitMonitor stdM(WearFitConfig::standard());
  WearFitMonitor senM(WearFitConfig::fragileSkin());
  uint32_t t = 0;
  for (int i = 0; i < 30; ++i) {
    t += 1000;
    // Moderate compression: irDc=0.80, pi=0.18 -> Tight for fragileSkin, not yet Tight for standard.
    stdM.update({t, 0.80f, 0.01f, 0.18f, 0.01f});
    senM.update({t, 0.80f, 0.01f, 0.18f, 0.01f});
  }
  assert(senM.fit() == FitAdvice::Tight && stdM.fit() != FitAdvice::Tight);
  assert(senM.bleFitCode() == 3u);

  // 4. Child breakaway strap pull-off alert vs calm voluntary removal.
  WearFitMonitor childM(WearFitConfig::childSafety());
  t = 0;
  for (int i = 0; i < 4; ++i) { t += 1000; childM.update({t, 0.55f, 0.01f, 1.0f, 0.02f}); }
  assert(childM.worn());
  // Calm removal (no jerk) -> NO breakaway alert.
  for (int i = 0; i < 6; ++i) { t += 1000; childM.update({t, 0.02f, 0.25f, 0.0f, 0.05f}); }
  assert(!childM.worn() && !childM.takeBreakawayAlert());
  // Put back on, then sudden 1.6 g yank + off-wrist within 5 s -> BREAKAWAY ALERT!
  for (int i = 0; i < 4; ++i) { t += 1000; childM.update({t, 0.55f, 0.01f, 1.0f, 0.02f}); }
  assert(childM.worn());
  t += 1000;
  childM.update({t, 0.45f, 0.02f, 0.8f, 1.60f});  // high-jerk snag/yank
  for (int i = 0; i < 5; ++i) { t += 1000; childM.update({t, 0.01f, 0.30f, 0.0f, 0.10f}); }
  assert(!childM.worn() && childM.takeBreakawayAlert() && !childM.takeBreakawayAlert());
}

void testMillisWraparoundEverywhere() {
  // 1. FallDetector stale free-fall expiration across 49.7-day wraparound.
  {
    health::FallDetector fd;
    fd.update(1000u, 300u, true);  // brief free fall at t=1000
    // Normal samples advance past lookback so stale free-fall expires.
    fd.update(3000u, 1000u, true);
    // Simulate 49.7-day wrap landing right back at t=1200 with a sudden clap (no free fall!).
    assert(fd.update(1200u, 3500u, true) == health::FallEvent::None);
    assert(fd.state() == health::FallState::Idle);

    // countdownTickMs == 0 guard.
    health::FallConfig zeroTick = health::FallConfig::sensitive();
    zeroTick.countdownTickMs = 0;
    health::FallDetector fd0(zeroTick);
    fd0.update(0, 3000, true);
    fd0.update(1600, 1000, true);
    assert(fd0.update(4700, 1000, true) == health::FallEvent::Suspected);
    assert(fd0.update(5000, 1000, true) == health::FallEvent::None);  // no spam
  }

  // 2. VisibilityBeacon: periodMs==0 guard & 49.7-day rollover safety.
  {
    system::BeaconConfig zc{};
    zc.periodMs = 0;
    system::VisibilityBeacon zb(zc);
    system::BeaconInput in{true, true, true, true, false, 90};
    assert(!zb.update(0, in) && !zb.update(30000, in));

    system::VisibilityBeacon b;
    const uint32_t base = UINT32_MAX - 10000u;
    for (uint32_t dt = 0; dt <= 25000u; dt += 500u) b.update(base + dt, in);
    assert(b.active());
    // Stop walking -> turns off after idleOffMs and clears everWalked_ cleanly.
    in.walking = false;
    for (uint32_t dt = 25500u; dt <= 90000u; dt += 500u) b.update(base + dt, in);
    assert(!b.active());
  }

  // 3. AudioFrontEnd & SoundAlertDetector echo mute across UINT32_MAX - 159 wrap (target == 0!).
  {
    sensors::AudioFrontEnd afe;
    sensors::SoundAlertDetector det;
    std::vector<int16_t> loud(320, 0);
    for (size_t i = 0; i < 320; ++i) {
      loud[i] = int16_t(6000.0f * std::sin(2.0f * 3.14159265f * 3150.0f * float(i) / 16000.0f));
    }
    int16_t clean[160]{};
    // Exact wrap point where old `nowMs + 160u` equaled 0!
    const uint32_t tWrapAfe = UINT32_MAX - 159u;
    afe.processMonoFrame(loud.data(), clean, 160, tWrapAfe, true);
    for (uint32_t dt = 10; dt < 150; dt += 10) {
      const auto st = afe.processMonoFrame(loud.data(), clean, 160, tWrapAfe + dt, false);
      assert(!st.speechActive && !st.speechStarted);  // echo mute MUST still hold across wrap=0!
    }
    const uint32_t tWrapDet = UINT32_MAX - 199u;
    det.processFrame(loud.data(), 320, tWrapDet, true);
    for (uint32_t dt = 20; dt < 180; dt += 20) {
      const auto r = det.processFrame(loud.data(), 320, tWrapDet + dt, false);
      assert(r.alert == sensors::SoundAlert::None && r.rms == 0);  // early muted return!
    }
  }

  // 4. SoftLedRamp across UINT32_MAX rollover.
  {
    system::SoftLedRamp ramp;
    const uint32_t base = UINT32_MAX - 100u;
    ramp.beginShot(800, 1000, base);
    const uint16_t mid = ramp.poll(base + 140u, 1000);
    assert(mid > 300u && mid < 500u);
    const uint16_t full = ramp.poll(base + 300u, 1000);
    assert(full == 800u);
  }
}

void testAllAgesProfilesAndErgonomics() {
  using namespace system;
  // Canonical API codes & BLE opcodes aligned with Android/OCR.
  assert(std::strcmp(profileApiCode(UserProfileKind::Child), "cocuk") == 0);
  assert(std::strcmp(profileApiCode(UserProfileKind::Standard), "yetiskin") == 0);
  assert(std::strcmp(profileApiCode(UserProfileKind::Senior), "yasli") == 0);
  assert(std::strcmp(profileApiCode(UserProfileKind::Expert), "uzman") == 0);
  for (int i = 0; i < 4; ++i) {
    const auto k = static_cast<UserProfileKind>(i);
    UserProfileKind decoded = UserProfileKind::Standard;
    assert(profileFromBleOpcode(profileBleOpcode(k), decoded) && decoded == k);
  }
  UserProfileKind dummy = UserProfileKind::Standard;
  assert(!profileFromBleOpcode(17, dummy) && !profileFromBleOpcode(22, dummy));

  // Senior presbycusis 500..2000 Hz clamping on ALL wait earcons.
  constexpr UserProfileSettings senior = settingsFor(UserProfileKind::Senior);
  static_assert(senior.earconMinHz == 500u && senior.earconMaxHz == 2000u);
  static_assert(senior.stillnessBandMg >= 100u);
  for (WaitCue c : {WaitCue::Ack, WaitCue::Tick, WaitCue::StageNotice, WaitCue::Timeout}) {
    const EarconSpec e = earconFor(c, senior.earconMinHz, senior.earconMaxHz);
    assert(e.pulses >= 1u);
    assert(e.freqHz >= 500u && e.freqHz <= 2000u);
    assert(e.freqEndHz >= 500u && e.freqEndHz <= 2000u);
  }

  // Senior tremor debounce (rejects 40 ms micro-jab) + post-release bounce guard (rejects 50 ms bounce).
  {
    BlindButtonUx ux(senior.ux);
    // 40 ms micro-jab (< 70 ms minPressMs) -> ignored!
    assert(ux.poll(true, false, 100) == UserAction::PreWarmCamera);
    assert(ux.poll(false, false, 140) == UserAction::None);
    assert(ux.poll(false, false, 1000) == UserAction::None);  // never became ReadOrCapture!

    // Deliberate 120 ms press followed by involuntary 40 ms tremor bounce 30 ms later -> single Read, NOT Repeat!
    assert(ux.poll(true, false, 2000) == UserAction::PreWarmCamera);
    assert(ux.poll(false, false, 2120) == UserAction::None);
    // Tremor bounce inside 90 ms guard window (2150..2230): ignored!
    assert(ux.poll(true, false, 2150) == UserAction::None);
    assert(ux.poll(false, false, 2230) == UserAction::None);
    assert(ux.poll(false, false, 2800) == UserAction::ReadOrCapture);
  }

  // Child off-wrist accidental press shield: READ ignored when off-wrist, STOP/SOS still work!
  {
    constexpr UserProfileSettings child = settingsFor(UserProfileKind::Child);
    static_assert(child.breakawayAlert && child.ux.accidentalShieldWhenOffWrist);
    BlindButtonUx ux(child.ux);
    assert(ux.poll(true, false, 100, false, false) == UserAction::None);
    assert(ux.poll(false, false, 250, false, false) == UserAction::None);
    assert(ux.poll(false, false, 900, false, false) == UserAction::None);
    // SOS chord still works even if off-wrist flag flickered!
    assert(ux.poll(true, true, 1000, false, false) == UserAction::None);
    assert(ux.poll(true, true, 4000, false, false) == UserAction::SosTrigger);
  }

  // Triple-tap silent HapticClock & instant 0 ms STOP barge-in when busy!
  {
    BlindButtonUx ux(BlindUxConfig::ultraFast(false));
    assert(ux.poll(true, false, 100) == UserAction::PreWarmCamera);
    assert(ux.poll(false, false, 140) == UserAction::None);
    assert(ux.poll(true, false, 220) == UserAction::None);
    assert(ux.poll(false, false, 260) == UserAction::None);
    assert(ux.poll(true, false, 340) == UserAction::None);
    assert(ux.poll(false, false, 380) == UserAction::HapticClock);

    // While activeWaitOrSpeech==true, STOP fires StopAll immediately on press edge (0 ms)!
    assert(ux.poll(false, true, 500, true) == UserAction::StopAll);
    // Release does NOT double-fire!
    assert(ux.poll(false, false, 580, false) == UserAction::None);
  }

  // All 4 ClockTiming presets decode all 1440 minutes unambiguously.
  for (haptics::ClockTiming ct : {haptics::ClockTiming::standard(), haptics::ClockTiming::senior(),
                                  haptics::ClockTiming::child(), haptics::ClockTiming::fast()}) {
    uint32_t maxDur = 0;
    for (int h = 0; h < 24; ++h) {
      for (int m = 0; m < 60; m += 5) {
        const auto p = haptics::encodeTime(uint8_t(h), uint8_t(m), ct);
        const auto r = haptics::decodeTime(p, ct);
        const auto want = haptics::roundedReading(uint8_t(h), uint8_t(m));
        assert(r.hour12 == want.hour12 && r.minute == want.minute);
        const uint32_t d = haptics::durationMs(p);
        if (d > maxDur) maxDur = d;
      }
    }
    assert(maxDur < 8000u);
  }
  assert(haptics::durationMs(haptics::encodeTime(9, 55, haptics::ClockTiming::fast())) < 4500u);
}

void testFastQaLocalFastPathAndPreFlightGate() {
  using namespace system;
  // 1. FastLinkProfile zero-guard.
  FastLinkProfile zeroProf{0, 0, 0, 0, false, 0};
  assert(zeroProf.estimateTransferMs(1000, 1000) == UINT32_MAX);

  // 2. Pre-flight glare & blur rejection BEFORE BLE/LTE upload.
  auto jpeg = makeJpeg(42000);
  FrameCandidate glare{jpeg.data(), jpeg.size(), 145, 1280, 960, 220, 90};
  assert(evaluateFrame(glare) == GateVerdict::GlareDetected);
  assert(std::strstr(gateCoachingTurkish(GateVerdict::GlareDetected), "Parlama") != nullptr);

  FrameCandidate blurry{jpeg.data(), jpeg.size(), 135, 1280, 960, 20, 18};
  assert(evaluateFrame(blurry) == GateVerdict::TooBlurry);
  assert(std::strstr(gateCoachingTurkish(GateVerdict::TooBlurry), "Bulanık") != nullptr);

  // Strict JPEG byte-density blur check.
  auto lowEntropy = makeJpeg(8000);
  FastJpegGateConfig strictCfg{};
  strictCfg.minBytesPerKilopixel = 12;
  FrameCandidate soft{lowEntropy.data(), lowEntropy.size(), 130, 1280, 960, 0, 0};
  assert(evaluateFrame(soft, strictCfg) == GateVerdict::TooBlurry);

  // RehberKamera PreFlightGate wrapper check.
  auto tiny = makeJpeg(1200);
  assert(!rehber_kamera::acceptPreFlightJpeg(tiny.data(), tiny.size(), 512 * 1024));
  assert(rehber_kamera::acceptPreFlightJpeg(jpeg.data(), jpeg.size(), 512 * 1024));
  jpeg[0] = 0x00;
  assert(!rehber_kamera::acceptPreFlightJpeg(jpeg.data(), jpeg.size(), 512 * 1024));

  // 3. <50 ms LocalFastPath answers.
  LocalDeviceSnapshot snap{};
  snap.hour24 = 14;
  snap.minute = 40;
  snap.clockValid = true;
  snap.batteryPercent = lipoPercentFromMv(3950);
  snap.ambientLuma = 15;
  snap.ambientValid = true;
  snap.fit = health::FitAdvice::Good;
  snap.thermal = ThermalLevel::Normal;
  snap.lastReadSummary = "Parol 500 mg, son kullanma tarihi 09 2027.";

  const auto timeSpoken = resolveLocalFastPath(LocalQueryKind::HapticTime, snap);
  assert(timeSpoken.handled && timeSpoken.useClockPattern &&
         std::strstr(timeSpoken.spoken, "14:40") != nullptr);
  snap.quietMode = true;
  const auto timeQuiet = resolveLocalFastPath(LocalQueryKind::HapticTime, snap);
  assert(timeQuiet.handled && timeQuiet.useClockPattern && timeQuiet.silentHapticOnly &&
         timeQuiet.spoken[0] == '\0');
  snap.quietMode = false;

  const auto bat = resolveLocalFastPath(LocalQueryKind::BatteryStatus, snap);
  assert(bat.handled && std::strstr(bat.spoken, "Pil") != nullptr);
  const auto light = resolveLocalFastPath(LocalQueryKind::RoomLightStatus, snap);
  assert(light.handled && std::strstr(light.spoken, "Karanlık") != nullptr);
  const auto fit = resolveLocalFastPath(LocalQueryKind::WearComfortStatus, snap);
  assert(fit.handled && std::strstr(fit.spoken, "oturuşu iyi") != nullptr);
  const auto rep = resolveLocalFastPath(LocalQueryKind::RepeatLast, snap);
  assert(rep.handled && std::strstr(rep.spoken, "Parol") != nullptr);

  // 4. PreWarmCoordinator: touch-down + wrist-raise + privacy/thermal/battery gates + auto-release.
  PreWarmCoordinator pw;
  auto r = pw.onTouchDown(100, true, 80, false);
  assert(r.camera && r.mic && r.bleHighPriority && pw.active());
  r = pw.poll(3700, true);
  assert(!pw.active() && !r.camera && !r.mic);
  // Privacy shutter closed -> mic & BLE warm, camera stays OFF!
  r = pw.onWristPose(45, 10, true, true, 4000, true, 80, true);
  assert(!r.camera && r.mic && r.bleHighPriority);
  // Low battery (<15%) -> skips speculative pre-warm.
  r = pw.onTouchDown(5000, true, 10, false);
  assert(!r.camera && !r.mic && !pw.active());
  // INT16_MIN roll (-32768 deg) must NOT narrow-wrap into <= wristRaiseMaxRollDeg!
  r = pw.onWristPose(45, INT16_MIN, true, true, 6000, true, 80, false);
  assert(!r.camera && !r.mic && !pw.active());

  // 5. MultimodalRuntime local fast answers + instant bargeInCancel.
  MultimodalRuntime mm;
  assert(mm.onVoiceIntent(VoiceIntent::HapticClock, 100));
  assert(mm.onVoiceIntent(VoiceIntent::BatteryStatus, 110));
  assert(mm.onVoiceIntent(VoiceIntent::AskQuestion, 120));
  assert(mm.visionBusy());
  mm.setSpeakerActive(true);
  mm.bargeInCancel(130);
  assert(!mm.visionBusy() && !mm.speakerActive());
  int localCount = 0;
  bool sawBargeIn = false;
  MultimodalEvent ev{};
  while (mm.popEvent(ev)) {
    if (ev.kind == MultimodalEventKind::LocalInstantAnswer) ++localCount;
    if (ev.kind == MultimodalEventKind::BargeInCancel && ev.tacton == haptics::TactonId::Stopped) {
      sawBargeIn = true;
    }
  }
  assert(localCount == 2 && sawBargeIn);
}

void testWaitingStagesAndLowLightAssist() {
  using namespace system;
  static_assert(WaitTiming::child().valid() && WaitTiming::senior().valid());
  // 1. Stage-driven AnswerWait.
  AnswerWait w(WaitTiming::senior());
  assert(w.start(0, WaitStage::Capturing) == WaitCue::Ack);
  assert(w.stage() == WaitStage::Capturing);
  // Low-light boost emits StageNotice once with stage-specific Turkish phrase & soft tacton.
  assert(w.setStage(WaitStage::BoostingLowLight, 400) == WaitCue::StageNotice);
  assert(tactonFor(WaitCue::StageNotice) == haptics::TactonId::WaitStageStep);
  assert(std::strstr(stagePromptFor(WaitCue::StageNotice, WaitTask::ReadText,
                                    WaitStage::BoostingLowLight),
                     "ışığı ayarlıyorum") != nullptr);
  // Duplicate stage does not re-announce.
  assert(w.setStage(WaitStage::BoostingLowLight, 500) == WaitCue::None);
  // Speech hold suppresses ticks right after StageNotice.
  assert(w.poll(1200) == WaitCue::None);
  // Speaking immediately cuts wait with zero trailing ticks.
  assert(w.setStage(WaitStage::Speaking, 1600) == WaitCue::None);
  assert(!w.active() && w.poll(5000) == WaitCue::None);

  // 2. SoftLedRamp: smooth ramp, glare backoff, thermal budget clamp, max-burst cooldown.
  SoftLedRamp led;
  led.beginShot(900, 1000, 0);
  assert(led.poll(0, 1000) == 0u);
  const uint16_t half = led.poll(140, 1000);
  assert(half >= 400u && half <= 500u);
  assert(led.poll(280, 1000) == 900u);
  // Specular glare detected -> immediate 50% step-down to 450 permille.
  led.onGlareDetected(300);
  assert(led.glareBackedOff() && led.targetPermille() == 450u);
  assert(led.poll(600, 1000) == 450u);
  // Thermal Warm budget (500 -> 300 clamp).
  assert(led.poll(700, 300) <= 300u);
  // Continuous burst exceeds 4000 ms -> enters thermal cooldown & ramps off.
  led.poll(4100, 1000);
  assert(led.coolingDown());
  assert(led.poll(4300, 1000) == 0u && !led.lit());
  // Cannot re-trigger during cooldown.
  led.beginShot(800, 1000, 5000);
  assert(!led.lit());
  // Allowed again after 6000 ms cooldown.
  led.beginShot(800, 1000, 10200);
  assert(led.lit());

  // 3. AmbientLightFinder: 3-frame stability + presbycusis Senior pitch range + faster pulse rate.
  AmbientLightFinder lf;
  auto cDark = lf.update(10, 0, 500, 1800);
  assert(cDark.stableLevel == RoomLightLevel::Dark && cDark.levelChanged && cDark.emitPulse);
  assert(cDark.toneHz >= 500u && cDark.toneHz <= 600u);
  // 2 bright frames are NOT enough to flip (prevents flicker chatter).
  assert(!lf.update(240, 50, 500, 1800).levelChanged);
  assert(!lf.update(240, 100, 500, 1800).levelChanged);
  auto cBright = lf.update(240, 200, 500, 1800);
  assert(cBright.levelChanged && cBright.stableLevel == RoomLightLevel::VeryBright);
  assert(cBright.toneHz > cDark.toneHz && cBright.toneHz <= 1800u);
  assert(cBright.pulsePeriodMs < cDark.pulsePeriodMs);
}

void testBleProtocolAndUnifiedRuntime() {
  using namespace protocol;
  using namespace system;

  // 1. BLE v1 extended packet validation (0..7 & 9..24 valid; local WAIT_FIX=8 REJECTED!). The nRF52 stops at 22.
  uint8_t pkt[4]{};
  for (uint8_t op = 0; op <= 25; ++op) {
    pkt[0] = kBleVersion;
    pkt[1] = op;
    pkt[2] = op;
    pkt[3] = bleChecksum(pkt, 3);
    const bool expectValid = (op != kBleLocalWaitFix) && op <= 24;
    assert(isValidBleCommandPacket(pkt, 4) == expectValid);
    assert(rehber::valid(pkt, 4) == (expectValid && op <= 22));
  }

  // 2. nRF52 Controller extended commands: urgent alerts bypass 2 s nav rate limit, mask never == 3.
  rehber::Controller nrf;
  nrf.connect(0);
  packBleCommand(BleCommand::Left, 1, pkt);
  assert(nrf.accept(pkt, 4, 100));
  // 100 ms later: normal nav cue RIGHT is rate-limited, but ALERT_HORN bypasses rate limit!
  packBleCommand(BleCommand::Right, 2, pkt);
  assert(!nrf.accept(pkt, 4, 200));
  packBleCommand(BleCommand::AlertHorn, 3, pkt);
  assert(nrf.accept(pkt, 4, 210));
  for (uint32_t t = 210; t <= 700; t += 10) {
    nrf.tick(t);
    assert(nrf.haptic.mask != 3u);
  }
  assert(nrf.haptic.mask == 0u);
  // Profile + Quiet + Clock + LightCheck commands update controller state cleanly.
  packBleCommand(BleCommand::ProfileSenior, 4, pkt);
  assert(nrf.accept(pkt, 4, 800) && nrf.profileCode == 2u);
  packBleCommand(BleCommand::QuietOn, 5, pkt);
  assert(nrf.accept(pkt, 4, 810) && nrf.quietMode);
  packBleCommand(BleCommand::HapticClock, 6, pkt);
  assert(nrf.accept(pkt, 4, 820) && nrf.clockRequested);
  packBleCommand(BleCommand::LightCheck, 7, pkt);
  assert(nrf.accept(pkt, 4, 830) && nrf.lightCheckRequested);
  // SOS_SENT / SOS_FAILED (23 / 24): the nRF52 has no SOS and does not know them. Refused, and nothing moves; the next
  // command, also with the same number, is taken as if they had never come.
  for (const BleCommand op : {BleCommand::SosSent, BleCommand::SosFailed}) {
    packBleCommand(op, 40, pkt);
    assert(!nrf.accept(pkt, 4, 840) && nrf.haptic.mask == 0u && nrf.quietMode && nrf.profileCode == 2u);
  }
  packBleCommand(BleCommand::Heartbeat, 40, pkt);
  assert(nrf.accept(pkt, 4, 850));

  // nRF52 preemption protection: non-urgent cues MUST NOT cut off an active life-safety alarm,
  // and WAIT_TICK must never preempt an active haptic cue.
  packBleCommand(BleCommand::QuietOff, 8, pkt);
  assert(nrf.accept(pkt, 4, 900));
  packBleCommand(BleCommand::AlertSmoke, 9, pkt);
  assert(nrf.accept(pkt, 4, 1000) && nrf.haptic.isUrgentActive());
  packBleCommand(BleCommand::WaitTick, 10, pkt);
  assert(!nrf.accept(pkt, 4, 1050) && nrf.haptic.currentCommand() == rehber::ALERT_SMOKE);
  packBleCommand(BleCommand::WaitAck, 11, pkt);
  assert(!nrf.accept(pkt, 4, 1060) && nrf.haptic.currentCommand() == rehber::ALERT_SMOKE);
  packBleCommand(BleCommand::AlertDoorbell, 12, pkt);
  assert(!nrf.accept(pkt, 4, 1070) && nrf.haptic.currentCommand() == rehber::ALERT_SMOKE);
  packBleCommand(BleCommand::Left, 13, pkt);
  assert(!nrf.accept(pkt, 4, 1080) && nrf.haptic.currentCommand() == rehber::ALERT_SMOKE);
  packBleCommand(BleCommand::AlertHorn, 14, pkt);
  assert(!nrf.accept(pkt, 4, 1090) && nrf.haptic.currentCommand() == rehber::ALERT_SMOKE);
  // STOP unconditionally cuts off ALERT_SMOKE.
  packBleCommand(BleCommand::Stop, 15, pkt);
  assert(nrf.accept(pkt, 4, 1100) && !nrf.haptic.isActive());
  // WAIT_TICK also must not preempt an active LEFT nav cue.
  packBleCommand(BleCommand::Left, 16, pkt);
  assert(nrf.accept(pkt, 4, 4000) && nrf.haptic.isActive());
  packBleCommand(BleCommand::WaitTick, 17, pkt);
  assert(!nrf.accept(pkt, 4, 4050) && nrf.haptic.currentCommand() == rehber::LEFT);
  // 49.7-day rollover cooldown expiration: after cooldown expires in tick(), wrapping back near
  // old lastCue/lastWaitCue accepts fresh cues cleanly.
  nrf.tick(7000);  // expires haveCue (4000 + 2000) and finishes LEFT
  nrf.lastPacket = 4100;  // keep link alive across simulated 49.7-day wrap to t=4100
  packBleCommand(BleCommand::Right, 18, pkt);
  assert(nrf.accept(pkt, 4, 4100));  // previously rejected because (4100 - 4000) < 2000!
  nrf.tick(6200);  // finish RIGHT & expire haveCue
  packBleCommand(BleCommand::WaitTick, 19, pkt);
  assert(nrf.accept(pkt, 4, 6300));
  nrf.tick(7200);  // expire haveWaitCue (6300 + 800)
  nrf.lastPacket = 6400;
  packBleCommand(BleCommand::WaitTick, 20, pkt);
  assert(nrf.accept(pkt, 4, 6400));  // previously rejected across 49.7-day wrap!

  // 3. Unified WristbandAssistRuntime end-to-end: Senior profile + Fall + STOP barge-in + PreFlight!
  RecordingMotor motor;
  WristbandAssistRuntime rt(motor);
  rt.begin(0, UserProfileKind::Standard);
  rt.setLastReadSummary("Son kullanma tarihi 10 2027.");

  // Switch to Senior via BLE command.
  packBleCommand(BleCommand::ProfileSenior, 10, pkt);
  assert(rt.onBleCommand(pkt, 4, 100));
  assert(rt.profileKind() == UserProfileKind::Senior && rt.fallDetector().enabled());

  WristSensorFrame sf{};
  sf.hour24 = 15;
  sf.minute = 25;
  sf.clockValid = true;
  sf.ambientValid = true;
  sf.ambientLuma = 12;  // dark room

  // Establish OnWrist.
  uint32_t now = 1000;
  for (int i = 0; i < 4; ++i) {
    now += 1000;
    rt.step(now, false, false, sf);
  }
  assert(rt.wearMonitor().worn());

  // Press READ (touch-down pre-warms -> release -> wait Ack -> dark frame triggers SoftLedRamp + BoostingLowLight).
  auto st = rt.step(now + 20, true, false, sf);
  assert(st.buttonAction == UserAction::PreWarmCamera && st.preWarm.camera && st.preWarm.mic);
  rt.step(now + 120, false, false, sf);
  st = rt.step(now + 820, false, false, sf);  // past 650 ms Senior double-press window
  assert(st.buttonAction == UserAction::ReadOrCapture && st.waitCue == WaitCue::Ack);
  assert(st.earcon.freqHz >= 500u && st.earcon.freqHz <= 2000u);
  assert(rt.answerWait().active());

  // Dark pre-flight frame -> SoftLedRamp ramps up + stage transitions to BoostingLowLight.
  auto darkJpeg = makeJpeg(30000);
  FrameCandidate darkFrame{darkJpeg.data(), darkJpeg.size(), 12, 1280, 960, 0, 80};
  assert(rt.evaluatePreFlightFrame(darkFrame, now + 840) == GateVerdict::TooDark);
  assert(rt.answerWait().stage() == WaitStage::BoostingLowLight);
  st = rt.step(now + 980, false, false, sf);
  assert(st.ledPwmPermille > 0u);

  // Glare frame -> SoftLedRamp backs off 50% immediately!
  FrameCandidate glareFrame{darkJpeg.data(), darkJpeg.size(), 150, 1280, 960, 240, 80};
  assert(rt.evaluatePreFlightFrame(glareFrame, now + 1000) == GateVerdict::GlareDetected);
  assert(rt.ledRamp().glareBackedOff());

  // Sharp clean frame -> LED stops + Analyzing -> Speaking cuts wait completely.
  FrameCandidate goodFrame{darkJpeg.data(), darkJpeg.size(), 140, 1280, 960, 10, 95};
  assert(rt.evaluatePreFlightFrame(goodFrame, now + 1050) == GateVerdict::Ok);
  assert(rt.answerWait().stage() == WaitStage::Analyzing);
  rt.updateWaitStage(WaitStage::Speaking, now + 1400);
  assert(!rt.answerWait().active());

  // BLE QUIET_ON + HAPTIC_CLOCK -> silent haptic time readout!
  packBleCommand(BleCommand::QuietOn, 11, pkt);
  assert(rt.onBleCommand(pkt, 4, now + 1500) && rt.preferences().quietMode);
  packBleCommand(BleCommand::HapticClock, 12, pkt);
  assert(rt.onBleCommand(pkt, 4, now + 1520));

  // Verify BLE event queue produces valid checksummed 8-byte packets.
  uint8_t evPkt[8]{};
  int evCount = 0;
  bool sawRead = false, sawLight = false;
  while (rt.popBleEvent(evPkt)) {
    assert(isValidBleEventPacket(evPkt, 8));
    // Ortak bayrak düzeni: sessiz kip açıkken bile bit 3 ("GPS açık") ya da başka bir GPS/rota
    // biti yazılmamalı; uygulama bunları nRF52 anlamıyla okur.
    assert((evPkt[5] & (kFlagGpsPowered | kFlagGpsFix | kFlagStandalone | kFlagRouteStored | kFlagHolding)) == 0);
    ++evCount;
    if (evPkt[1] == static_cast<uint8_t>(BleEvent::Read)) sawRead = true;
    if (evPkt[1] == static_cast<uint8_t>(BleEvent::LightState)) sawLight = true;
  }
  assert(evCount >= 4 && sawRead && sawLight);

  // BLE LIGHT_CHECK -> activates AmbientLightFinder; while quietMode is ON, toneHz MUST be 0!
  packBleCommand(BleCommand::LightCheck, 13, pkt);
  assert(rt.onBleCommand(pkt, 4, now + 1600) && rt.lightFinderActive());
  // Duplicate seq replay is rejected!
  assert(!rt.onBleCommand(pkt, 4, now + 1605));
  st = rt.step(now + 1610, false, false, sf);
  assert(st.lightFinderActive && st.lightCue.toneHz == 0u && st.spokenPrompt[0] == '\0');
  st = rt.step(now + 1620, false, true, sf);  // STOP pressed while lightFinderActive -> 0 ms barge-in!
  assert(st.buttonAction == UserAction::StopAll && !rt.lightFinderActive());

  // Quiet mode must also suppress ALL audible wait earcons (ReadOrCapture Ack + wait poll Tick/Filler).
  rt.step(now + 1650, false, false, sf);
  rt.step(now + 1680, true, false, sf);
  rt.step(now + 1780, false, false, sf);
  auto qAck = rt.step(now + 2480, false, false, sf);
  assert(qAck.buttonAction == UserAction::ReadOrCapture && qAck.waitCue == WaitCue::Ack);
  assert(qAck.earcon.pulses == 0u && qAck.earcon.volumePermille == 0u && qAck.spokenPrompt[0] == '\0');
  for (uint32_t dt = 100; dt <= 2200; dt += 100) {
    auto qw = rt.step(now + 2480 + dt, false, false, sf);
    assert(qw.earcon.pulses == 0u && qw.earcon.volumePermille == 0u && qw.spokenPrompt[0] == '\0');
  }
  rt.triggerBargeInStop(now + 4700);
  packBleCommand(BleCommand::QuietOff, 14, pkt);
  assert(rt.onBleCommand(pkt, 4, now + 4720) && !rt.preferences().quietMode);

  // Senior soft fall -> FallSuspected BLE event -> single STOP barge-in -> FallCancelled BLE event!
  uint32_t ft = now + 5000;
  sf.accelMagMg = 2600;  // Senior sensitive impact (>= 2300 mg)
  rt.step(ft, false, false, sf);
  sf.accelMagMg = 1000;  // still after impact (1.5 s settle + 3.0 s still = 4.5 s)
  rt.triggerBargeInStop(ft + 5);  // the key, hit by the falling wrist: not asked yet, so nothing is cancelled
  assert(rt.fallDetector().state() == health::FallState::Settling);
  bool sawFallSuspected = false;
  for (uint32_t dt = 20; dt <= 5000; dt += 20) {
    auto fs = rt.step(ft + dt, false, false, sf);
    if (fs.fallEvent == health::FallEvent::Suspected) {
      sawFallSuspected = true;
      ft = ft + dt;
      break;
    }
  }
  assert(sawFallSuspected && rt.fallDetector().state() == health::FallState::PreAlarm);
  // The phone's route STOP (5) is not the wearer's word: it must never cancel a fall countdown.
  packBleCommand(BleCommand::Stop, 15, pkt);
  assert(rt.onBleCommand(pkt, 4, ft + 10));
  assert(rt.fallDetector().state() == health::FallState::PreAlarm);
  // Nor does its profile, which it sends at every connection, also one without fall detection.
  for (const BleCommand op : {BleCommand::ProfileSenior, BleCommand::ProfileStandard, BleCommand::ProfileSenior}) {
    packBleCommand(op, uint8_t(pkt[2] + 1), pkt);
    assert(rt.onBleCommand(pkt, 4, ft + 15));
    assert(rt.fallDetector().state() == health::FallState::PreAlarm);
  }
  // Single STOP press immediately cancels fall pre-alarm!
  rt.step(ft + 20, false, true, sf);
  assert(rt.fallDetector().state() == health::FallState::Idle);
  bool sawFallSuspEvt = false, sawFallCancelEvt = false;
  while (rt.popBleEvent(evPkt)) {
    assert(isValidBleEventPacket(evPkt, 8));
    if (evPkt[1] == static_cast<uint8_t>(BleEvent::FallSuspected) && evPkt[6] > 0) sawFallSuspEvt = true;
    if (evPkt[1] == static_cast<uint8_t>(BleEvent::FallCancelled)) sawFallCancelEvt = true;
  }
  assert(sawFallSuspEvt && sawFallCancelEvt);

  // 4. STOP (5) takes back the phone's own direction cue and nothing else; STOP_ALL (7) stops everything, whatever its sequence
  // number (docs/architecture/PROTOKOL.md).
  RecordingMotor motor2;
  WristbandAssistRuntime w(motor2);
  w.begin(0, UserProfileKind::Senior);
  uint32_t at = 0;
  uint8_t n = 60;
  auto idle = [&](uint32_t ms) { for (const uint32_t end = at + ms; at < end; at += 20) w.step(at, false, false, sf); };
  auto phone = [&](BleCommand op) { packBleCommand(op, ++n, pkt); return w.onBleCommand(pkt, 4, at); };
  auto stoppedEvents = [&] {
    int k = 0;
    while (w.popBleEvent(evPkt)) k += evPkt[1] == static_cast<uint8_t>(BleEvent::Stopped);
    return k;
  };
  idle(4000);
  assert(w.wearMonitor().worn());
  w.startQuestionWait(WaitTask::Answer, at);
  assert(phone(BleCommand::LightCheck) && w.lightFinderActive());
  assert(phone(BleCommand::Stop));
  assert(w.answerWait().active() && w.lightFinderActive() && stoppedEvents() == 0);
  assert(phone(BleCommand::StopAll));
  assert(!w.answerWait().active() && !w.lightFinderActive() && stoppedEvents() == 1);
  w.startQuestionWait(WaitTask::Answer, at);
  assert(w.onBleCommand(pkt, 4, at) && !w.answerWait().active() && stoppedEvents() == 1);   // the same packet again
  idle(4000);
  for (const BleCommand cue : {BleCommand::Left, BleCommand::Right, BleCommand::Straight, BleCommand::Arrived}) {
    assert(phone(cue) && w.tactons().busy());
    idle(40);
    assert(phone(BleCommand::Stop) && !w.tactons().busy() && motor2.current == 0);
    idle(4000);
  }
  for (const BleCommand other : {BleCommand::AlertSmoke, BleCommand::AlertHorn, BleCommand::Find}) {
    assert(phone(other));
    idle(20);
    const auto playing = w.tactons().active();
    assert(w.tactons().busy() && phone(BleCommand::Stop));
    assert(w.tactons().busy() && w.tactons().active() == playing);
    idle(8000);
  }
  assert(stoppedEvents() == 0);
  // The two-button SOS chord held while the phone connects and sends its profile is still one press.
  bool sos = false;
  for (int i = 0; i < 160; ++i, at += 20) {
    if (i == 100) assert(phone(BleCommand::ProfileStandard));
    sos |= w.step(at, true, true, sf).buttonAction == UserAction::SosTrigger;
  }
  assert(sos);
}

}  // namespace

int main() {
  testHeaderCoexistence();
  testSafetyPreemptionAndNeuropathy();
  testComfortThermalAndWearFitBugs();
  testMillisWraparoundEverywhere();
  testAllAgesProfilesAndErgonomics();
  testFastQaLocalFastPathAndPreFlightGate();
  testWaitingStagesAndLowLightAssist();
  testBleProtocolAndUnifiedRuntime();
  std::puts("all_ages_assist_integration_test: PASS");
  return 0;
}
