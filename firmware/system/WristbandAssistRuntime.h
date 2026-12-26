#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
#include "../haptics/AdaptiveHaptics.h"
#include "../haptics/HapticClock.h"
#include "../haptics/TactonHaptic.h"
#include "../health/FallDetector.h"
#include "../health/WearFitMonitor.h"
#include "../protocol/BleAssistProtocol.h"
#include "AnswerWait.h"
#include "BlindButtonUx.h"
#include "ChargeFeedback.h"
#include "ComfortGuard.h"
#include "FastReadPipeline.h"
#include "LowLightAssist.h"
#include "UserProfile.h"
// Unified zero-heap assistive wristband runtime (C++17, deterministic, wrap-safe).
//
// Wires together every v84 / all-ages assistive subsystem so target sketches and host
// integration tests exercise the real end-to-end interactions rather than isolated headers:
//   - UserProfile -> BlindButtonUx, AnswerWait, AdaptiveTactonOutput, FallDetector,
//     WearFitMonitor, HapticClock, AmbientLightFinder (presbycusis 500..2000 Hz, neuropathy
//     fallback, Senior tremor debounce & fragile-skin fit, Child volume cap & breakaway alert)
//   - Ultra-fast Q&A: touch-down / wrist-raise PreWarmCoordinator, <1 ms pre-flight glare/blur/
//     dark FastJpegGate, <50 ms LocalFastPath answers (clock, battery, light, comfort, repeat),
//     instant 0 ms STOP barge-in canceling active wait + fall pre-alarm + LED + pre-warm + haptics
//   - Stage-driven waiting UX: AnswerWait stages synced with low-light SoftLedRamp + StillnessGate
//   - BLE v1 extended protocol (opcodes 0..7 + 9..22, events 0..15) aligned with Android Protocol.java.
namespace rehber::system {

struct WristSensorFrame {
  float skinTempC = 34.0f;
  float ppgIrDc = 0.50f;
  float ppgAmbient = 0.01f;
  float ppgPiPct = 1.0f;
  float motionRmsG = 0.01f;
  uint16_t accelMagMg = 1000;
  int16_t wristPitchDeg = 0;
  int16_t wristRollDeg = 0;
  uint16_t batteryMv = 3950;
  bool vbusPresent = false;
  bool chargeDone = false;
  bool walking = false;
  bool privacyShutterClosed = false;
  bool ambientValid = false;
  uint8_t ambientLuma = 128;
  uint8_t hour24 = 0;
  uint8_t minute = 0;
  bool clockValid = false;
};

struct RuntimeStepOutput {
  UserAction buttonAction = UserAction::None;
  WaitCue waitCue = WaitCue::None;
  EarconSpec earcon{};
  PreWarmRequest preWarm{};
  ThermalBudget thermalBudget{};
  uint16_t ledPwmPermille = 0;
  bool beaconLit = false;
  bool lightFinderActive = false;
  LightFinderCue lightCue{};
  health::FallEvent fallEvent = health::FallEvent::None;
  ChargeEvent chargeEvent{};
  ComfortNotice comfortNotice = ComfortNotice::None;
  health::FitAdvice fitAdvice = health::FitAdvice::Unknown;
  bool childBreakawayAlert = false;
  LocalFastAnswer localAnswer{};
  const char* spokenPrompt = "";
};

class WristbandAssistRuntime {
 public:
  static constexpr size_t kBleEventQueueCap = 16;

  explicit WristbandAssistRuntime(haptics::TactonOutput& rawMotor)
      : adaptiveOut_(rawMotor), tactonPlayer_(adaptiveOut_), clockPlayer_(adaptiveOut_) {
    tactonPlayer_.begin(0);
    applyUserProfile(UserProfileKind::Standard);
  }

  void begin(uint32_t nowMs, UserProfileKind profile = UserProfileKind::Standard) {
    tactonPlayer_.begin(nowMs);
    clockPlayer_.stop();
    wait_.cancel(nowMs);
    preWarm_.cancel();
    ledRamp_.stop(nowMs);
    lightFinder_.reset();
    lightFinderActive_ = false;
    charge_.reset();
    bleHead_ = bleTail_ = bleCount_ = 0;
    bleSeq_ = 0;
    haveBleRxSeq_ = false;
    lastBleRxSeq_ = 0;
    lastReadSummary_[0] = '\0';
    fall_ = health::FallDetector{};   // a new profile keeps a fall that has begun; a new start does not
    ux_.reset();
    routeCue_ = haptics::TactonId::None;
    applyUserProfile(profile);
  }

  void applyUserProfile(UserProfileKind kind) {
    profileKind_ = kind;
    profile_ = settingsFor(kind);
    applyProfile(kind, prefs_);
    ux_.setConfig(profile_.ux);
    wait_.setTiming(profile_.wait);
    adaptiveOut_.setProfileScalePermille(profile_.hapticScalePermille);
    fall_.setConfig(profile_.fall);
    fall_.setEnabled(profile_.fallDetection);
    wear_.setConfig(profile_.wearFit);
  }

  void applyHapticCalibration(const haptics::PerceptionStaircase& staircase) {
    adaptiveOut_.applyCalibration(staircase);
    tactonPlayer_.setPulseWidthScaleX100(adaptiveOut_.recommendedPulseScaleX100());
  }

  void setQuietMode(bool on) {
    prefs_.quietMode = on;
    haptics::HapticContext ctx = adaptiveOut_.context();
    ctx.quiet = on;
    adaptiveOut_.setContext(ctx);
  }

  void setLastReadSummary(const char* text) {
    if (!text) {
      lastReadSummary_[0] = '\0';
      return;
    }
    std::snprintf(lastReadSummary_, sizeof(lastReadSummary_), "%s", text);
  }

  void setVisibilityBeaconEnabled(bool on) { beaconEnabled_ = on; }
  void setWristGestureEnabled(bool on) { prefs_.wristGestureEnabled = on; }

  // Handles an incoming 4-byte BLE v1 command packet (opcodes 0..7 and 9..22).
  bool onBleCommand(const uint8_t* pkt, size_t len, uint32_t nowMs) {
    using protocol::BleCommand;
    using protocol::BleEvent;
    if (!protocol::isValidBleCommandPacket(pkt, len)) return false;
    const BleCommand cmd = static_cast<BleCommand>(pkt[1]);
    const uint8_t seq = pkt[2];
    if (haveBleRxSeq_ && seq == lastBleRxSeq_ && cmd != BleCommand::StopAll) return false;  // duplicate; STOP_ALL always stops
    haveBleRxSeq_ = true;
    lastBleRxSeq_ = seq;

    switch (cmd) {
      case BleCommand::Heartbeat:
        enqueueEvent(BleEvent::Ack, seq, 0);
        return true;
      case BleCommand::Stop:   // the phone's route ended or its screen went dark: only its own direction cue ends (PROTOKOL.md)
        if (routeCue_ != haptics::TactonId::None && tactonPlayer_.busy() && tactonPlayer_.active() == routeCue_) {
          tactonPlayer_.stop(nowMs);
        }
        routeCue_ = haptics::TactonId::None;
        enqueueEvent(BleEvent::Ack, seq, 0);
        return true;
      case BleCommand::StopAll:
        triggerBargeInStop(nowMs);
        enqueueEvent(BleEvent::Ack, seq, 0);
        return true;
      case BleCommand::QuietOn:
        setQuietMode(true);
        enqueueEvent(BleEvent::Ack, seq, 0);
        return true;
      case BleCommand::QuietOff:
        setQuietMode(false);
        enqueueEvent(BleEvent::Ack, seq, 0);
        return true;
      case BleCommand::ProfileChild:
      case BleCommand::ProfileStandard:
      case BleCommand::ProfileSenior:
      case BleCommand::ProfileExpert: {
        UserProfileKind k = UserProfileKind::Standard;
        if (profileFromBleOpcode(pkt[1], k) && k != profileKind_) applyUserProfile(k);   // sent at every connection
        enqueueEvent(BleEvent::Ack, seq, 0);
        return true;
      }
      case BleCommand::HapticClock: {
        const auto ans = askLocal(LocalQueryKind::HapticTime, nowMs);
        enqueueEvent(BleEvent::Ack, seq, ans.useClockPattern ? 0u : 1u);
        return true;
      }
      case BleCommand::LightCheck: {
        lightFinderActive_ = true;
        lightFinder_.reset();
        const uint8_t code = lastSensors_.ambientValid
                                 ? static_cast<uint8_t>(classifyRoomLight(lastSensors_.ambientLuma))
                                 : 0u;
        enqueueEvent(BleEvent::LightState, ++bleSeq_, code);
        enqueueEvent(BleEvent::Ack, seq, 0);
        return true;
      }
      case BleCommand::WaitAck:
        playTacton(haptics::TactonId::ReadAccepted, nowMs);
        enqueueEvent(BleEvent::Ack, seq, 0);
        return true;
      case BleCommand::WaitTick:
        playTacton(haptics::TactonId::WorkingTick, nowMs);
        enqueueEvent(BleEvent::Ack, seq, 0);
        return true;
      default: {
        const haptics::TactonId tid = protocol::tactonForBleCommand(cmd);
        if (tid != haptics::TactonId::None) {
          if (protocol::isUrgentAlertCommand(cmd)) {
            clockPlayer_.stop();
            wait_.cancel(nowMs);
            lightFinderActive_ = false;
          }
          playTacton(tid, nowMs);
          routeCue_ = isRouteCue(cmd) ? tid : haptics::TactonId::None;
          enqueueEvent(BleEvent::Ack, seq, 0);
          return true;
        }
        enqueueEvent(BleEvent::Ack, seq, 1);
        return false;
      }
    }
  }

  // Starts a tracked Q&A / OCR wait (returns immediate 0-ms Ack + presbycusis-clamped earcon).
  WaitCue startQuestionWait(WaitTask task, uint32_t nowMs,
                            WaitStage initialStage = WaitStage::Capturing) {
    waitTask_ = task;
    const WaitCue cue = wait_.start(nowMs, initialStage);
    playTacton(tactonFor(cue), nowMs);
    return cue;
  }

  // Advances live pipeline stage (Capturing -> BoostingLowLight -> HoldingSteady -> Analyzing -> Speaking).
  WaitCue updateWaitStage(WaitStage stage, uint32_t nowMs) {
    const WaitCue cue = wait_.setStage(stage, nowMs);
    if (cue != WaitCue::None) {
      playTacton(tactonFor(cue), nowMs);
    }
    if (stage == WaitStage::Speaking) {
      ledRamp_.stop(nowMs);
      preWarm_.cancel();
    }
    return cue;
  }

  // Evaluates a local camera frame BEFORE wasting BLE/LTE airtime.
  // Drives glare LED backoff, low-light LED ramp, and WaitStage transitions automatically.
  GateVerdict evaluatePreFlightFrame(const FrameCandidate& frame, uint32_t nowMs,
                                     FastJpegGateConfig cfg = {}) {
    const GateVerdict verdict = evaluateFrame(frame, cfg);
    if (verdict == GateVerdict::GlareDetected || verdict == GateVerdict::Overexposed) {
      ledRamp_.onGlareDetected(nowMs);
      enqueueEvent(protocol::BleEvent::LightState, ++bleSeq_,
                   static_cast<uint8_t>(RoomLightLevel::VeryBright));
      return verdict;
    }
    if (verdict == GateVerdict::TooDark) {
      const CapturePlan plan = planCapture(frame.meanLuma, lastBudget_.lightMaxPermille);
      if (plan.aid == CaptureAid::LedPulse && plan.ledPermille > 0u) {
        ledRamp_.beginShot(plan.ledPermille, lastBudget_.lightMaxPermille, nowMs);
        if (ledRamp_.lit()) {
          updateWaitStage(WaitStage::BoostingLowLight, nowMs);
        } else {
          wait_.cancel(nowMs);
          playTacton(haptics::TactonId::ReadFailed, nowMs);
        }
      } else {
        wait_.cancel(nowMs);
        playTacton(haptics::TactonId::ReadFailed, nowMs);
      }
      enqueueEvent(protocol::BleEvent::LightState, ++bleSeq_,
                   static_cast<uint8_t>(RoomLightLevel::Dark));
      return verdict;
    }
    if (verdict == GateVerdict::Ok) {
      ledRamp_.stop(nowMs);
      updateWaitStage(WaitStage::Analyzing, nowMs);
    } else {
      playTacton(haptics::TactonId::ReadFailed, nowMs);
    }
    return verdict;
  }

  // Instant (<50 ms) local on-wrist answer path (zero network / zero camera).
  LocalFastAnswer askLocal(LocalQueryKind query, uint32_t nowMs) {
    LocalDeviceSnapshot snap{};
    snap.hour24 = lastSensors_.hour24;
    snap.minute = lastSensors_.minute;
    snap.clockValid = lastSensors_.clockValid;
    snap.batteryPercent = lipoPercentFromMv(lastSensors_.batteryMv);
    snap.charging = lastSensors_.vbusPresent && lastBudget_.chargeAllowed;
    snap.ambientLuma = lastSensors_.ambientLuma;
    snap.ambientValid = lastSensors_.ambientValid;
    snap.fit = wear_.fit();
    snap.thermal = comfort_.level();
    snap.quietMode = prefs_.quietMode;
    snap.clockTiming = profile_.clockTiming;
    snap.lastReadSummary = lastReadSummary_;

    if (query == LocalQueryKind::SilentModeToggle) {
      const LocalFastAnswer ans = resolveLocalFastPath(query, snap);
      setQuietMode(!prefs_.quietMode);
      playTacton(ans.tacton, nowMs);
      return ans;
    }

    const LocalFastAnswer ans = resolveLocalFastPath(query, snap);
    if (ans.useClockPattern) {
      tactonPlayer_.stop(nowMs);
      haptics::playAdaptiveClock(clockPlayer_, adaptiveOut_, ans.clockPattern, nowMs);
    } else if (ans.tacton != haptics::TactonId::None) {
      playTacton(ans.tacton, nowMs);
    }
    return ans;
  }

  // Unconditional 0-ms single-press STOP barge-in: silences wait, speech, fall pre-alarm, LED,
  // light finder, pre-warm, and haptic clock immediately.
  void triggerBargeInStop(uint32_t nowMs) {
    const auto fe = fall_.cancel();
    if (fe == health::FallEvent::Cancelled) {
      enqueueEvent(protocol::BleEvent::FallCancelled, ++bleSeq_, 0);
    }
    wait_.cancel(nowMs);
    preWarm_.cancel();
    ledRamp_.stop(nowMs);
    lightFinderActive_ = false;
    clockPlayer_.stop();
    playTacton(haptics::TactonId::Stopped, nowMs);
    enqueueEvent(protocol::BleEvent::Stopped, ++bleSeq_, 0);
  }

  // Main bounded periodic tick (call every 10-20 ms).
  RuntimeStepOutput step(uint32_t nowMs, bool readPressed, bool stopPressed,
                         const WristSensorFrame& s) {
    RuntimeStepOutput out{};
    lastSensors_ = s;
    const uint8_t batPct = lipoPercentFromMv(s.batteryMv);

    // 1. Wear/fit & child breakaway safety
    health::WearSample ws{};
    ws.nowMs = nowMs;
    ws.irDc = s.ppgIrDc;
    ws.ambient = s.ppgAmbient;
    ws.piPct = s.ppgPiPct;
    ws.motionRmsG = s.motionRmsG;
    wear_.update(ws);
    if (wear_.takeBreakawayAlert()) {
      out.childBreakawayAlert = true;
      clockPlayer_.stop();
      playTacton(haptics::TactonId::BreakawayAlert, nowMs);
      enqueueEvent(protocol::BleEvent::SosTriggered, ++bleSeq_,
                   profile_.notifyGuardianOnSos ? 1u : 0u);
    }
    health::FitAdvice fa = health::FitAdvice::Unknown;
    if (wear_.takeAdvice(fa, nowMs)) {
      out.fitAdvice = fa;
      enqueueEvent(protocol::BleEvent::FitAdvice, ++bleSeq_, static_cast<uint8_t>(fa));
    }

    // 2. Thermal comfort governor
    lastBudget_ = comfort_.update(nowMs, s.skinTempC, wear_.worn(), s.vbusPresent);
    out.thermalBudget = lastBudget_;
    out.comfortNotice = comfort_.takeNotice();
    if (out.comfortNotice != ComfortNotice::None) {
      enqueueEvent(protocol::BleEvent::ThermalState, ++bleSeq_, comfort_.bleThermalCode());
    }

    // 3. Adaptive haptics context sync
    haptics::HapticContext hctx{};
    hctx.worn = wear_.worn();
    hctx.quiet = prefs_.quietMode;
    hctx.motionRmsG = s.motionRmsG;
    adaptiveOut_.setContext(hctx);

    // 4. Charging dock feedback
    out.chargeEvent = charge_.poll(s.vbusPresent, s.chargeDone, batPct, prefs_.quietMode, nowMs);
    if (out.chargeEvent.tacton != haptics::TactonId::None) {
      playTacton(out.chargeEvent.tacton, nowMs);
    }

    // 5. Fall detector
    out.fallEvent = fall_.update(nowMs, s.accelMagMg, wear_.worn());
    if (out.fallEvent == health::FallEvent::Suspected) {
      clockPlayer_.stop();
      playTacton(haptics::TactonId::FallWarning, nowMs);
      const uint32_t left = fall_.secondsLeft(nowMs);
      enqueueEvent(protocol::BleEvent::FallSuspected, ++bleSeq_,
                   uint8_t(left > 255u ? 255u : left));
      out.spokenPrompt = health::promptFor(out.fallEvent);
    } else if (out.fallEvent == health::FallEvent::CountdownTick) {
      playTacton(haptics::TactonId::SosCountdown, nowMs);
    } else if (out.fallEvent == health::FallEvent::Confirmed) {
      playTacton(haptics::TactonId::SosSent, nowMs);
      enqueueEvent(protocol::BleEvent::FallConfirmed, ++bleSeq_,
                   profile_.notifyGuardianOnSos ? 1u : 0u);
      out.spokenPrompt = health::promptFor(out.fallEvent);
    }

    // 6. Speculative wrist-raise pre-warm + timeout poll
    preWarm_.onWristPose(s.wristPitchDeg, s.wristRollDeg, wear_.worn(),
                         prefs_.wristGestureEnabled, nowMs, lastBudget_.cameraAllowed, batPct,
                         s.privacyShutterClosed);

    // 7. Physical buttons (STOP barge-in active whenever waiting, fall pre-alarm, light finder, or clock)
    const bool busyForBargeIn =
        wait_.active() || fall_.state() == health::FallState::PreAlarm || lightFinderActive_ ||
        clockPlayer_.active();
    out.buttonAction = ux_.poll(readPressed, stopPressed, nowMs, busyForBargeIn, wear_.worn());
    switch (out.buttonAction) {
      case UserAction::StopAll:
        triggerBargeInStop(nowMs);
        break;
      case UserAction::PreWarmCamera:
        preWarm_.onTouchDown(nowMs, lastBudget_.cameraAllowed, batPct, s.privacyShutterClosed);
        playTacton(haptics::TactonId::KeyClick, nowMs);
        break;
      case UserAction::ReadOrCapture: {
        const auto pw = preWarm_.current();
        const uint8_t hint = uint8_t((pw.camera ? 1u : 0u) | (pw.mic ? 2u : 0u));
        enqueueEvent(protocol::BleEvent::Read, ++bleSeq_, hint);
        out.waitCue = startQuestionWait(WaitTask::ReadText, nowMs, WaitStage::Capturing);
        if (!prefs_.quietMode) {
          out.earcon = earconFor(out.waitCue, profile_.earconMinHz, profile_.earconMaxHz);
        }
        break;
      }
      case UserAction::RepeatLastRead:
        out.localAnswer = askLocal(LocalQueryKind::RepeatLast, nowMs);
        out.spokenPrompt = out.localAnswer.spoken;
        enqueueEvent(protocol::BleEvent::Repeat, ++bleSeq_, 0);
        break;
      case UserAction::HapticClock:
        out.localAnswer = askLocal(LocalQueryKind::HapticTime, nowMs);
        out.spokenPrompt = out.localAnswer.spoken;
        break;
      case UserAction::SpeakStatus:
        out.localAnswer = askLocal(LocalQueryKind::BatteryStatus, nowMs);
        out.spokenPrompt = out.localAnswer.spoken;
        break;
      case UserAction::CycleVolume:
        cycleVolumeCapped(prefs_, profile_.maxVolume);
        playTacton(haptics::TactonId::KeyClick, nowMs);
        break;
      case UserAction::SosTrigger:
        clockPlayer_.stop();
        playTacton(haptics::TactonId::SosSent, nowMs);
        enqueueEvent(protocol::BleEvent::SosTriggered, ++bleSeq_,
                     profile_.notifyGuardianOnSos ? 1u : 0u);
        break;
      case UserAction::AskVoice: {
        const auto pw = preWarm_.onTouchDown(nowMs, lastBudget_.cameraAllowed, batPct,
                                             s.privacyShutterClosed);
        const uint8_t hint = uint8_t((pw.camera ? 1u : 0u) | (pw.mic ? 2u : 0u));
        enqueueEvent(protocol::BleEvent::AskVoice, ++bleSeq_, hint);
        out.waitCue = startQuestionWait(WaitTask::Answer, nowMs, WaitStage::Analyzing);
        if (!prefs_.quietMode) {
          out.earcon = earconFor(out.waitCue, profile_.earconMinHz, profile_.earconMaxHz);
        }
        break;
      }
      case UserAction::CheckLight:
        out.localAnswer = askLocal(LocalQueryKind::RoomLightStatus, nowMs);
        out.spokenPrompt = out.localAnswer.spoken;
        break;
      case UserAction::ToggleQuietMode:
        out.localAnswer = askLocal(LocalQueryKind::SilentModeToggle, nowMs);
        out.spokenPrompt = out.localAnswer.spoken;
        break;
      case UserAction::None:
        break;
    }

    // 8. Staged answer wait polling
    if (out.waitCue == WaitCue::None && wait_.active()) {
      out.waitCue = wait_.poll(nowMs);
      if (out.waitCue != WaitCue::None) {
        const haptics::TactonId tid = tactonFor(out.waitCue);
        if (tid != haptics::TactonId::None) playTacton(tid, nowMs);
        if (!prefs_.quietMode) {
          out.earcon = earconFor(out.waitCue, profile_.earconMinHz, profile_.earconMaxHz);
          if (isSpoken(out.waitCue)) {
            out.spokenPrompt = stagePromptFor(out.waitCue, waitTask_, wait_.stage());
          }
        }
      }
    }

    // 9. Ambient light finder live sweep
    out.lightFinderActive = lightFinderActive_;
    if (lightFinderActive_ && s.ambientValid) {
      out.lightCue = lightFinder_.update(s.ambientLuma, nowMs, profile_.earconMinHz,
                                         profile_.earconMaxHz);
      if (prefs_.quietMode) {
        out.lightCue.toneHz = 0u;  // strictly silent (tactile-only pings) in quiet mode
      }
      if (out.lightCue.emitPulse) {
        playTacton(haptics::TactonId::LightFinderPing, nowMs);
      }
      if (out.lightCue.levelChanged) {
        enqueueEvent(protocol::BleEvent::LightState, ++bleSeq_,
                     static_cast<uint8_t>(out.lightCue.stableLevel));
        if (!prefs_.quietMode) {
          out.spokenPrompt = roomLightTurkishPrompt(out.lightCue.stableLevel);
        }
      }
    }

    // 10. Pre-warm poll, soft LED PWM ramp, visibility beacon, haptic players
    out.preWarm = preWarm_.poll(nowMs, lastBudget_.cameraAllowed);
    out.ledPwmPermille = ledRamp_.poll(nowMs, lastBudget_.lightMaxPermille);

    BeaconInput bi{};
    bi.enabledByUser = beaconEnabled_;
    bi.dark = s.ambientValid && classifyRoomLight(s.ambientLuma) == RoomLightLevel::Dark;
    bi.walking = s.walking;
    bi.worn = wear_.worn();
    bi.privateMode = s.privacyShutterClosed || prefs_.quietMode;
    bi.batteryPercent = batPct;
    out.beaconLit = beacon_.update(nowMs, bi);

    tactonPlayer_.poll(nowMs);
    clockPlayer_.poll(nowMs);
    return out;
  }

  bool popBleEvent(uint8_t outPacket[8]) {
    if (bleCount_ == 0u || !outPacket) return false;
    std::memcpy(outPacket, bleQueue_[bleHead_], 8u);
    bleHead_ = (bleHead_ + 1u) % kBleEventQueueCap;
    --bleCount_;
    return true;
  }

  size_t pendingBleEvents() const { return bleCount_; }
  UserProfileKind profileKind() const { return profileKind_; }
  const UserProfileSettings& profile() const { return profile_; }
  const BlindUserPreferences& preferences() const { return prefs_; }
  const AnswerWait& answerWait() const { return wait_; }
  const SoftLedRamp& ledRamp() const { return ledRamp_; }
  const ComfortGuard& comfortGuard() const { return comfort_; }
  const health::WearFitMonitor& wearMonitor() const { return wear_; }
  const health::FallDetector& fallDetector() const { return fall_; }
  const haptics::AdaptiveTactonOutput& adaptiveHaptics() const { return adaptiveOut_; }
  bool lightFinderActive() const { return lightFinderActive_; }
  const haptics::TactonPlayer& tactons() const { return tactonPlayer_; }

 private:
  static constexpr bool isRouteCue(protocol::BleCommand c) {
    using protocol::BleCommand;
    return c == BleCommand::Left || c == BleCommand::Right || c == BleCommand::Straight || c == BleCommand::Arrived;
  }

  void playTacton(haptics::TactonId id, uint32_t nowMs) {
    if (id == haptics::TactonId::None) return;
    if (haptics::isSafetyAlarmTacton(id)) clockPlayer_.stop();
    if (!clockPlayer_.active()) {
      haptics::playAdaptive(tactonPlayer_, adaptiveOut_, id, nowMs);
    }
  }

  void enqueueEvent(protocol::BleEvent evt, uint8_t seq, uint8_t result) {
    if (bleCount_ == kBleEventQueueCap) {
      bleHead_ = (bleHead_ + 1u) % kBleEventQueueCap;
      --bleCount_;
    }
    const uint8_t batPct = lipoPercentFromMv(lastSensors_.batteryMv);
    // Ortak düzen (protocol::kFlag*). Eskiden bit 2 "takılı", bit 3 "sessiz kip" idi;
    // uygulama bit 2'yi "titreşim hazır", bit 3'ü "GPS açık" okuduğu için takılı ama hazır
    // olmayan bileklik yön komutu alabiliyordu. Takılı olmak burada "hazır" demektir (bu
    // çalışma zamanında ayrı bir kurma adımı yok); sessiz kip telefonda tutulduğu için gönderilmez.
    const uint8_t flags = uint8_t((lastSensors_.vbusPresent ? protocol::kFlagUsbPower : uint8_t(0)) |
                                  (batPct <= 15u ? protocol::kFlagLowBattery : uint8_t(0)) |
                                  (wear_.worn() ? protocol::kFlagArmed : uint8_t(0)));
    protocol::packBleEvent(evt, seq, lastSensors_.batteryMv, flags, result, bleQueue_[bleTail_]);
    bleTail_ = (bleTail_ + 1u) % kBleEventQueueCap;
    ++bleCount_;
  }

  UserProfileKind profileKind_ = UserProfileKind::Standard;
  UserProfileSettings profile_ = settingsFor(UserProfileKind::Standard);
  BlindUserPreferences prefs_{};
  haptics::TactonId routeCue_ = haptics::TactonId::None;   // the last direction the phone asked for
  BlindButtonUx ux_{};
  AnswerWait wait_{};
  WaitTask waitTask_ = WaitTask::Answer;
  PreWarmCoordinator preWarm_{};
  SoftLedRamp ledRamp_{};
  AmbientLightFinder lightFinder_{};
  bool lightFinderActive_ = false;
  VisibilityBeacon beacon_{};
  bool beaconEnabled_ = false;
  ComfortGuard comfort_{};
  ThermalBudget lastBudget_{};
  health::WearFitMonitor wear_{};
  health::FallDetector fall_{};
  ChargeFeedback charge_{};
  haptics::AdaptiveTactonOutput adaptiveOut_;
  haptics::TactonPlayer tactonPlayer_;
  haptics::StepSequencePlayer clockPlayer_;
  WristSensorFrame lastSensors_{};
  char lastReadSummary_[128]{};
  uint8_t bleQueue_[kBleEventQueueCap][8]{};
  size_t bleHead_ = 0, bleTail_ = 0, bleCount_ = 0;
  uint8_t bleSeq_ = 0;
  bool haveBleRxSeq_ = false;
  uint8_t lastBleRxSeq_ = 0;
};

}  // namespace rehber::system
