#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>
#include "../haptics/AdaptiveHaptics.h"
#include "../haptics/HapticClock.h"
#include "../haptics/TactonHaptic.h"
#include "../health/FallDetector.h"
#include "../protocol/BleAssistProtocol.h"
#include "../sensors/ObstacleRanger.h"
#include "../system/AnswerWait.h"
#include "../system/BlindButtonUx.h"
#include "../system/LoadArbiter.h"
#include "../system/LowLightAssist.h"
#include "../system/UserProfile.h"
#include "EspCamBoard.h"
#include "KeyChord.h"
// PoC (v82 case, AI-Thinker ESP32-CAM) runtime: everything the device decides, with no Arduino
// dependency, so the whole behaviour runs in a host test. RehberPoc.ino only moves bytes:
// it reads the ADS1115 / MPU6050 / VL53L1X, calls step() every ~10 ms, reports camera, network
// and audio results back, and carries out what PocIo asks for.
//
//   keys      ADS1115 AIN0 -> KeyChord (READ, STOP, READ+STOP) -> BlindButtonUx (profile timing):
//             READ = read, READ x2 = repeat, READ long = status, STOP = stop all, STOP long =
//             volume, READ+STOP 3 s = SOS, READ x3 = silent haptic clock (profiles that enable it)
//   read      AnswerWait Ack -> preview frame (mean luma) -> LowLightAssist::planCapture ->
//             StillnessGate if dim -> capture (LoadArbiter: no vibration, drum still) -> upload
//             (staged ticks / filler / timeout while waiting) -> play the answer MP3
//             No WiFi but a phone: READ goes to the phone (EVT_READ, the app reads with its own camera).
//   fall      MPU6050 |a| -> FallDetector -> pre-alarm (STOP cancels) -> FALL_* events
//   obstacle  VL53L1X (when found at boot) + IMU pitch / rate / walking -> ObstacleRanger
//   haptics   one ERM: safety tactons > urgent obstacle > other tactons > haptic clock >
//             near/far obstacle pulses; nothing but safety while the camera exposes
//   BLE       the v1 protocol (BleAssistProtocol.h): commands 0..7, 9..22; events with the
//             nRF52 flag byte (bit0 USB, bit1 low battery, bit2 armed, bit3 GPS, bit4 fix)
namespace rehber::poc {

// Everything the PoC can say. The PoC has no speech synthesiser: a prompt is a short MP3 clip
// (LittleFS "/p/<number>.mp3") when one has been loaded, otherwise its tone (promptTone).
enum class Prompt : uint8_t {
  None = 0,
  Ready,
  ObstacleOn,
  ObstacleNoSensor,
  ObstacleFault,
  ObstacleHead,
  ReadNoLink,
  ReadPhone,
  ReadFailed,
  ReadTimeout,
  WaitFiller,
  WaitStillWorking,
  WaitSlow,
  WaitHoldSteady,
  AskForLight,
  NothingToRepeat,
  BatteryFull,
  BatteryGood,
  BatteryHalf,
  BatteryLow,
  BatteryUsb,
  LinkWifi,
  LinkPhone,
  LinkNone,
  BatteryLowWarn,
  FallQuestion,
  FallCancelled,
  HelpCalling,
  SosSent,
  SosNoPhone,
  ClockUnknown,
  LightDark,
  LightDim,
  LightBright,
  LightVeryBright,
  Count
};

enum class PromptTone : uint8_t { Info = 0, Ok, Warn, Alarm };

inline const char* promptText(Prompt p) {
  using system::WaitCue;
  using system::WaitTask;
  switch (p) {
    case Prompt::Ready: return "Rehber hazır.";
    case Prompt::ObstacleOn: return "Engel uyarısı açık. Kolunu öne doğru tut.";
    case Prompt::ObstacleNoSensor: return "Engel sensörü takılı değil. Engel uyarısı kapalı.";
    case Prompt::ObstacleFault: return "Engel sensörü okunamıyor. Engel uyarısı durdu.";
    case Prompt::ObstacleHead: return "Baş hizasında engel.";
    case Prompt::ReadNoLink: return "Okumak için bağlantı yok. Kablosuz ağ ayarını kontrol et.";
    case Prompt::ReadPhone: return "Telefon kamerasıyla okunacak.";
    case Prompt::ReadFailed: return "Okunamadı. Tekrar denemek için okuma tuşuna bas.";
    case Prompt::ReadTimeout: return system::promptFor(WaitCue::Timeout, WaitTask::ReadText);
    case Prompt::WaitFiller: return system::promptFor(WaitCue::Filler, WaitTask::ReadText);
    case Prompt::WaitStillWorking: return system::promptFor(WaitCue::StillWorking, WaitTask::ReadText);
    case Prompt::WaitSlow: return system::promptFor(WaitCue::SlowHint, WaitTask::ReadText);
    case Prompt::WaitHoldSteady:
      return system::stagePromptFor(WaitCue::StageNotice, WaitTask::ReadText, system::WaitStage::HoldingSteady);
    case Prompt::AskForLight: return system::promptFor(system::CaptureAid::AskForLight);
    case Prompt::NothingToRepeat: return "Tekrarlanacak okuma yok.";
    case Prompt::BatteryFull: return "Pil dolu.";
    case Prompt::BatteryGood: return "Pil yarıdan fazla.";
    case Prompt::BatteryHalf: return "Pil yarıdan az.";
    case Prompt::BatteryLow: return "Pil az. Şarj et.";
    case Prompt::BatteryUsb: return "Kablodan çalışıyor.";
    case Prompt::LinkWifi: return "Kablosuz ağ bağlı.";
    case Prompt::LinkPhone: return "Telefon bağlı.";
    case Prompt::LinkNone: return "Bağlantı yok.";
    case Prompt::BatteryLowWarn: return "Pil azaldı. Şarj et.";
    case Prompt::FallQuestion: return health::promptFor(health::FallEvent::Suspected);
    case Prompt::FallCancelled: return health::promptFor(health::FallEvent::Cancelled);
    case Prompt::HelpCalling: return health::promptFor(health::FallEvent::Confirmed);
    case Prompt::SosSent: return "Acil yardım isteği telefona gönderildi.";
    case Prompt::SosNoPhone: return "Telefon bağlı değil. Yardım isteği gönderilemedi.";
    case Prompt::ClockUnknown: return "Saat henüz bilinmiyor.";
    case Prompt::LightDark: return system::roomLightTurkishPrompt(system::RoomLightLevel::Dark);
    case Prompt::LightDim: return system::roomLightTurkishPrompt(system::RoomLightLevel::Dim);
    case Prompt::LightBright: return system::roomLightTurkishPrompt(system::RoomLightLevel::Bright);
    case Prompt::LightVeryBright: return system::roomLightTurkishPrompt(system::RoomLightLevel::VeryBright);
    default: return "";
  }
}

constexpr PromptTone promptTone(Prompt p) {
  switch (p) {
    case Prompt::Ready:
    case Prompt::ObstacleOn:
    case Prompt::LinkWifi:
    case Prompt::LinkPhone:
    case Prompt::BatteryFull:
    case Prompt::BatteryGood:
    case Prompt::FallCancelled:
      return PromptTone::Ok;
    case Prompt::ObstacleHead:
    case Prompt::FallQuestion:
    case Prompt::HelpCalling:
    case Prompt::SosSent:
    case Prompt::SosNoPhone:
      return PromptTone::Alarm;
    case Prompt::ObstacleNoSensor:
    case Prompt::ObstacleFault:
    case Prompt::ReadNoLink:
    case Prompt::ReadFailed:
    case Prompt::ReadTimeout:
    case Prompt::AskForLight:
    case Prompt::BatteryLow:
    case Prompt::BatteryLowWarn:
    case Prompt::LinkNone:
    case Prompt::ClockUnknown:
    case Prompt::NothingToRepeat:
      return PromptTone::Warn;
    default:
      return PromptTone::Info;
  }
}

// Result codes in EVT_CAMERA_RESULT (0..9 as in RehberKamera.ino, then PoC additions).
enum class ReadResult : uint8_t {
  Ok = 0, Config = 1, Camera = 2, Network = 4, Http = 6, Memory = 7, Audio = 8, Cancelled = 9,
  Timeout = 10, Dark = 11, Phone = 12,
};

// What the sketch must do. Called from step() and the on*() reports, always on the loop task.
struct PocIo {
  virtual ~PocIo() = default;
  virtual void motor(uint16_t drivePermille) = 0;                    // every step: final ERM drive
  virtual void requestPreview() = 0;                                  // one frame -> onPreview(luma)
  virtual void requestCapture(const system::CapturePlan& plan) = 0;  // JPEG -> onCaptureDone, upload -> onAnswer
  virtual void cancelRead() = 0;                                      // abort capture / upload
  virtual void playAnswer(bool replay) = 0;                           // last answer MP3 -> onPlaybackDone
  virtual void stopAudio() = 0;
  virtual void prompt(Prompt p) = 0;                                  // queued behind the current prompt
  virtual void earcon(const system::EarconSpec& e) = 0;
  virtual void setVolume(system::VolumeLevel v) = 0;
  virtual void drumTo(float deg) = 0;
  virtual void drumStop() = 0;
  virtual void bleEvent(const uint8_t packet[8]) = 0;
};

enum class FallMode : uint8_t { Profile = 0, On, Off };

struct PocConfig {
  system::UserProfileKind profile = system::UserProfileKind::Standard;
  FallMode fallMode = FallMode::Profile;
  bool tofPresent = false;        // VL53L1X answered at boot
  bool obstacleWanted = true;
  bool hasCaptureLed = false;     // v82: the flash LED is disabled (R13 removed, GPIO4 = servo)
  bool gpsPresent = true;
  float readAngleDeg = 0.0f;      // drum angle for reading (0 = camera facing up out of the lid)
  float parkAngleDeg = 0.0f;
  uint8_t tofAxis = 1;            // IMU axis along the ToF beam (0 X, 1 Y, 2 Z) and its sign
  int8_t tofAxisSign = 1;
  uint16_t lowBatteryMv = 3450;   // TPS7333 3.3 V rail starts to sag below ~3.45 V
  uint16_t lowBatteryClearMv = 3600;
  uint16_t usbBelowMv = 2500;     // Pil_SW reads 0 V on USB power with the switch off
  uint32_t lowBatteryRepeatMs = 300000;
  uint32_t statusEveryMs = 10000;
  uint32_t previewTimeoutMs = 2500;
  uint32_t captureTimeoutMs = 4000;
  uint32_t tofFaultMs = 3000;
};

struct PocSensors {
  bool keyFresh = false;
  int16_t keyRaw = 26400;          // ADS1115 AIN0 count (26400 = 3.3 V, no key)
  bool imuFresh = false;
  int16_t axMg = 0, ayMg = 0, azMg = 1000;
  float gyroDps = 0.0f;            // |omega|
  bool tofFresh = false;
  sensors::TofSample tof{};
  bool cellFresh = false;
  uint16_t cellMv = 0;
  bool wifiReady = false;          // configured and associated: the device can upload
  bool phoneConnected = false;     // BLE link encrypted and notifications on
  bool gpsFix = false;
  bool clockValid = false;
  uint8_t hour24 = 0, minute = 0;
  bool drumMoving = false;
  bool audioBusy = false;
};

enum class ReadState : uint8_t { Idle = 0, Preview, WaitStill, CapturePending, Capturing, Uploading, Playing, LightCheck };

// PoC load budget (battery side, planning estimates): 400 mAh cell, ~2C pulses.
constexpr system::LoadBudget pocLoadBudget() {
  return {{160, 300, 150, 90, 350, 120}, 800};
}

// ERM drive -> LEDC duty in permille: the 3 V coin motor runs from Pil_SW (up to 4.2 V) through a
// BC337, so the mean voltage is capped at ratedMv and the duty never exceeds ERM_MAX_DUTY_PCT.
constexpr uint16_t ermDutyPermille(uint16_t drivePermille, uint16_t batteryMv, uint16_t ratedMv = 3000,
                                   uint8_t maxDutyPct = espcam::ERM_MAX_DUTY_PCT) {
  const uint32_t capPct = uint32_t(maxDutyPct) * 10u;
  const uint32_t capV = batteryMv > ratedMv ? uint32_t(ratedMv) * 1000u / batteryMv : 1000u;
  const uint32_t cap = capPct < capV ? capPct : capV;
  const uint32_t d = drivePermille > 1000u ? 1000u : drivePermille;
  return uint16_t(d * cap / 1000u);
}

// Walking / arm activity from |a|: smoothed mean absolute deviation from 1 g, with hysteresis.
// The on level is low on purpose: a forearm held forward while walking moves less than a
// swinging arm. A resting or seated wrist stays well under 25 mg. Starting values: tune on a wrist.
class MotionActivity {
 public:
  bool update(uint16_t magMg, uint32_t dtMs) {
    const float dev = std::fabs(float(magMg) - 1000.0f);
    const float a = float(dtMs) / (800.0f + float(dtMs));
    level_ += (dev - level_) * a;
    if (!active_ && level_ > 45.0f) active_ = true;
    else if (active_ && level_ < 25.0f) active_ = false;
    return active_;
  }
  bool active() const { return active_; }
  float levelMg() const { return level_; }

 private:
  float level_ = 0.0f;
  bool active_ = false;
};

class PocRuntime {
 public:
  explicit PocRuntime(PocIo& io)
      : io_(io), tactonOut_(tactonLatch_), clockOut_(clockLatch_), player_(tactonOut_), clock_(clockOut_),
        load_(pocLoadBudget()) {}

  void begin(uint32_t nowMs, const PocConfig& cfg) {
    cfg_ = cfg;
    player_.begin(nowMs);
    clock_.stop();
    applyProfile(cfg.profile);
    io_.setVolume(prefs_.volume);
    io_.prompt(Prompt::Ready);
    if (cfg_.obstacleWanted) io_.prompt(cfg_.tofPresent ? Prompt::ObstacleOn : Prompt::ObstacleNoSensor);
    lastStepMs_ = nowMs;
    started_ = true;
  }

  void applyProfile(system::UserProfileKind kind) {
    cfg_.profile = kind;
    profile_ = system::settingsFor(kind);
    system::applyProfile(kind, prefs_);
    ux_.setConfig(profile_.ux);
    wait_.setTiming(profile_.wait);
    tactonOut_.setProfileScalePermille(profile_.hapticScalePermille);
    clockOut_.setProfileScalePermille(profile_.hapticScalePermille);
    fall_.setConfig(profile_.fall);
    fall_.setEnabled(cfg_.fallMode == FallMode::On || (cfg_.fallMode == FallMode::Profile && profile_.fallDetection));
    using system::UserProfileKind;
    ranger_.setConfig(kind == UserProfileKind::Child    ? sensors::ObstacleConfig::child()
                      : kind == UserProfileKind::Senior ? sensors::ObstacleConfig::senior()
                      : kind == UserProfileKind::Expert ? sensors::ObstacleConfig::expert()
                                                        : sensors::ObstacleConfig::standard());
  }

  // ---- main tick (every 5..20 ms) ----
  void step(uint32_t nowMs, const PocSensors& s) {
    lastStepMs_ = nowMs;
    s_ = s;

    power(nowMs);
    link(nowMs);
    if (s.drumMoving != drumLoad_) {   // the servo draws ~350 mA from the cell while it moves
      drumLoad_ = s.drumMoving;
      if (drumLoad_) load_.request(system::Load::Drum);
      else load_.release(system::Load::Drum);
    }

    // IMU: fall detector, activity, pitch
    if (s.imuFresh) {
      const float m = std::sqrt(float(s.axMg) * s.axMg + float(s.ayMg) * s.ayMg + float(s.azMg) * s.azMg);
      magMg_ = uint16_t(m > 65535.0f ? 65535.0f : m);
      const uint32_t imuDt = haveImu_ ? uint32_t(nowMs - lastImuMs_) : 20u;
      haveImu_ = true;
      lastImuMs_ = nowMs;
      activity_.update(magMg_, imuDt);
      pitch_.update(sensors::axisElevationDeg(s.axMg, s.ayMg, s.azMg, cfg_.tofAxis, cfg_.tofAxisSign), imuDt);
      fallStep(nowMs);
      if (read_ == ReadState::WaitStill) {
        const system::StillResult r = still_.update(nowMs, magMg_);
        if (r != system::StillResult::Waiting) read_ = ReadState::CapturePending;
      }
    }
    haptics::HapticContext ctx{};
    ctx.worn = true;
    ctx.quiet = prefs_.quietMode;
    ctx.motionRmsG = activity_.levelMg() * 1e-3f;
    tactonOut_.setContext(ctx);
    clockOut_.setContext(ctx);

    // Keys
    if (s.keyFresh) keys_ = chord_.sample(s.keyRaw, nowMs);
    const bool busy = read_ != ReadState::Idle || fall_.state() == health::FallState::PreAlarm ||
                      clock_.active() || s.audioBusy;
    lastAction_ = ux_.poll(keys_.read, keys_.stop, nowMs, busy, true);
    onAction(lastAction_, nowMs);

    readStep(nowMs);
    obstacleStep(nowMs);

    player_.poll(nowMs);
    clock_.poll(nowMs);
    io_.motor(mux(nowMs));
  }

  // ---- reports from the sketch ----
  void onPreview(uint8_t meanLuma, uint32_t nowMs) {
    const system::RoomLightLevel level = system::classifyRoomLight(meanLuma);
    if (read_ == ReadState::LightCheck) {
      read_ = ReadState::Idle;
      event(protocol::BleEvent::LightState, uint8_t(level));
      if (!prefs_.quietMode) io_.prompt(lightPrompt(level));
      playTacton(haptics::TactonId::LightFinderPing, nowMs);
      return;
    }
    if (read_ != ReadState::Preview) return;
    plan_ = system::planCapture(meanLuma, cfg_.hasCaptureLed ? uint16_t(600) : uint16_t(0));
    switch (plan_.aid) {
      case system::CaptureAid::AskForLight:
        event(protocol::BleEvent::LightState, uint8_t(system::RoomLightLevel::Dark));
        failRead(ReadResult::Dark, Prompt::AskForLight, nowMs);
        return;
      case system::CaptureAid::HoldSteady:
        handleWaitCue(wait_.setStage(system::WaitStage::HoldingSteady, nowMs), nowMs);
        still_.begin(nowMs, plan_.stillTimeoutMs, 150, profile_.stillnessBandMg);
        read_ = ReadState::WaitStill;
        return;
      default:
        read_ = ReadState::CapturePending;
        return;
    }
  }

  void onCaptureDone(bool ok, uint32_t nowMs) {
    if (read_ != ReadState::Capturing) return;
    endCamera();
    if (!ok) {
      failRead(ReadResult::Camera, Prompt::ReadFailed, nowMs);
      return;
    }
    read_ = ReadState::Uploading;
    load_.modemBurst(true);
    handleWaitCue(wait_.setStage(system::WaitStage::Analyzing, nowMs), nowMs);
  }

  // Upload finished: Ok means an answer MP3 is ready to play (also a spoken "no text" hint).
  void onAnswer(ReadResult r, uint32_t nowMs) {
    if (read_ != ReadState::Uploading) return;
    load_.modemBurst(false);
    if (r != ReadResult::Ok) {
      failRead(r, r == ReadResult::Config ? Prompt::ReadNoLink : Prompt::ReadFailed, nowMs);
      return;
    }
    wait_.setStage(system::WaitStage::Speaking, nowMs);
    haveAnswer_ = true;
    lastReadViaPhone_ = false;
    event(protocol::BleEvent::CameraResult, uint8_t(ReadResult::Ok));
    read_ = ReadState::Playing;
    load_.request(system::Load::Speech);
    io_.stopAudio();   // a queued "still reading" must not delay the answer
    io_.playAnswer(false);
  }

  void onPlaybackDone(uint32_t) {
    if (read_ == ReadState::Playing) {
      read_ = ReadState::Idle;
      io_.drumTo(prefs_.mapDrumTiltDeg(cfg_.parkAngleDeg));   // park after the WiFi burst, not during it
    }
    load_.release(system::Load::Speech);
  }

  // One 4-byte BLE v1 command from the phone.
  bool onBleCommand(const uint8_t* pkt, size_t len, uint32_t nowMs) {
    using protocol::BleCommand;
    using protocol::BleEvent;
    if (!protocol::isValidBleCommandPacket(pkt, len)) return false;
    const uint8_t seq = pkt[2];
    if (haveRxSeq_ && seq == lastRxSeq_) return false;   // duplicate
    haveRxSeq_ = true;
    lastRxSeq_ = seq;
    const BleCommand cmd = static_cast<BleCommand>(pkt[1]);
    uint8_t result = 0;
    switch (cmd) {
      case BleCommand::Heartbeat: break;
      case BleCommand::Stop:
      case BleCommand::StopAll: stopAll(nowMs); break;
      case BleCommand::QuietOn: prefs_.quietMode = true; break;
      case BleCommand::QuietOff: prefs_.quietMode = false; break;
      case BleCommand::ProfileChild:
      case BleCommand::ProfileStandard:
      case BleCommand::ProfileSenior:
      case BleCommand::ProfileExpert: {
        system::UserProfileKind k = system::UserProfileKind::Standard;
        if (system::profileFromBleOpcode(pkt[1], k)) applyProfile(k);
        io_.setVolume(prefs_.volume);
        break;
      }
      case BleCommand::HapticClock: result = hapticClock(nowMs) ? 0u : 1u; break;
      case BleCommand::LightCheck:
        if (read_ == ReadState::Idle) {
          read_ = ReadState::LightCheck;
          previewAskedMs_ = nowMs;
          io_.requestPreview();
        } else {
          result = 1;
        }
        break;
      default: {
        const haptics::TactonId t = protocol::tactonForBleCommand(cmd);
        if (t == haptics::TactonId::None || !playTacton(t, nowMs)) result = 1;
        break;
      }
    }
    event(BleEvent::Ack, result, seq);
    return result == 0;
  }

  // ---- read-only state for the sketch's log and the tests ----
  ReadState readState() const { return read_; }
  system::UserProfileKind profileKind() const { return cfg_.profile; }
  system::UserAction lastAction() const { return lastAction_; }
  const sensors::ObstacleCue& obstacle() const { return obstacleCue_; }
  bool obstacleActive() const { return ranger_.enabled(); }
  bool lowBattery() const { return low_; }
  bool usbPowered() const { return usb_; }
  float pitchDeg() const { return pitch_.deg(); }
  bool walking() const { return activity_.active(); }
  const health::FallDetector& fall() const { return fall_; }
  const system::BlindUserPreferences& preferences() const { return prefs_; }
  const system::UserProfileSettings& profile() const { return profile_; }
  const system::LoadArbiter& load() const { return load_; }
  const haptics::TactonPlayer& tactons() const { return player_; }
  bool clockActive() const { return clock_.active(); }
  bool cameraActive() const { return camera_; }
  uint8_t flags() const {
    return uint8_t((usb_ ? 1u : 0u) | (low_ ? 2u : 0u) | (!usb_ && !low_ ? 4u : 0u) |
                   (cfg_.gpsPresent ? 8u : 0u) | (s_.gpsFix ? 16u : 0u));
  }

 private:
  struct DriveLatch final : haptics::TactonOutput {
    uint16_t drive = 0;
    bool setDrive(uint16_t p) override {
      drive = p;
      return true;
    }
  };

  // ---------------- haptics ----------------
  bool playTacton(haptics::TactonId id, uint32_t nowMs) {
    if (id == haptics::TactonId::None) return false;
    if (haptics::isSafetyAlarmTacton(id)) clock_.stop();
    if (clock_.active()) return false;   // the clock finishes first (< 7.5 s) unless safety
    return haptics::playAdaptive(player_, tactonOut_, id, nowMs);
  }

  uint16_t mux(uint32_t nowMs) {
    const bool tacBusy = player_.busy();
    const bool safety = tacBusy && haptics::isSafetyAlarmTacton(player_.active());
    const bool obs = obstacleDrive_ > 0 && int32_t(nowMs - obstacleUntil_) < 0;
    uint16_t d = 0;
    if (safety) d = tactonLatch_.drive;
    else if (obs && obstacleUrgent_) d = obstacleDrive_;
    else if (tacBusy) d = tactonLatch_.drive;
    else if (clock_.active()) d = clockLatch_.drive;
    else if (obs) d = obstacleDrive_;
    if (!obs) obstacleDrive_ = 0;
    // Image rule (LoadArbiter): the motor shakes the picture; only safety cues may run.
    if (camera_ && !safety) d = 0;
    if (d > 0) {
      if (!hapticLoad_ && load_.request(system::Load::Haptic) != system::Decision::Defer) hapticLoad_ = true;
      if (!hapticLoad_ && !safety) d = 0;
    } else if (hapticLoad_) {
      load_.release(system::Load::Haptic);
      hapticLoad_ = false;
    }
    return d;
  }

  bool hapticClock(uint32_t nowMs) {
    if (!s_.clockValid) {
      io_.prompt(Prompt::ClockUnknown);
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      return false;
    }
    if (player_.busy() && haptics::isSafetyAlarmTacton(player_.active())) return false;
    player_.stop(nowMs);
    const haptics::ClockPattern p = haptics::encodeTime(s_.hour24, s_.minute, profile_.clockTiming);
    return haptics::playAdaptiveClock(clock_, clockOut_, p, nowMs);
  }

  // ---------------- buttons ----------------
  void onAction(system::UserAction a, uint32_t nowMs) {
    using system::UserAction;
    switch (a) {
      case UserAction::StopAll: stopAll(nowMs); break;
      case UserAction::PreWarmCamera: playTacton(haptics::TactonId::KeyClick, nowMs); break;
      case UserAction::ReadOrCapture: startRead(nowMs); break;
      case UserAction::RepeatLastRead: repeat(nowMs); break;
      case UserAction::SpeakStatus: status(nowMs); break;
      case UserAction::CycleVolume:
        io_.setVolume(system::cycleVolumeCapped(prefs_, profile_.maxVolume));
        playTacton(haptics::TactonId::KeyClick, nowMs);
        io_.earcon(system::earconFor(system::WaitCue::Ack, profile_.earconMinHz, profile_.earconMaxHz));
        break;
      case UserAction::SosTrigger:
        playTacton(haptics::TactonId::SosSent, nowMs);
        event(protocol::BleEvent::SosTriggered, profile_.notifyGuardianOnSos ? 1u : 0u);
        io_.prompt(s_.phoneConnected ? Prompt::SosSent : Prompt::SosNoPhone);
        break;
      case UserAction::HapticClock: hapticClock(nowMs); break;
      default: break;
    }
  }

  void stopAll(uint32_t nowMs) {
    io_.stopAudio();   // silence first, so the prompts below are not cut by it
    if (fall_.cancel() == health::FallEvent::Cancelled) {
      event(protocol::BleEvent::FallCancelled, 0);
      io_.prompt(Prompt::FallCancelled);
    }
    if (read_ != ReadState::Idle) {
      const bool reading = read_ != ReadState::Playing && read_ != ReadState::LightCheck;
      wait_.cancel(nowMs);
      if (read_ != ReadState::Playing) io_.cancelRead();
      endCamera();
      load_.modemBurst(false);
      if (reading) event(protocol::BleEvent::CameraResult, uint8_t(ReadResult::Cancelled));
      read_ = ReadState::Idle;
    }
    load_.release(system::Load::Speech);
    io_.drumStop();
    clock_.stop();
    obstacleDrive_ = 0;
    player_.stop(nowMs);
    playTacton(haptics::TactonId::Stopped, nowMs);
    event(protocol::BleEvent::Stopped, 0);
  }

  void repeat(uint32_t nowMs) {
    if (read_ != ReadState::Idle) return;
    if (lastReadViaPhone_ && s_.phoneConnected) {
      event(protocol::BleEvent::Repeat, 0);
      return;
    }
    if (!haveAnswer_) {
      io_.prompt(Prompt::NothingToRepeat);
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      return;
    }
    playTacton(haptics::TactonId::ReadAccepted, nowMs);
    read_ = ReadState::Playing;
    load_.request(system::Load::Speech);
    io_.playAnswer(true);
  }

  void status(uint32_t nowMs) {
    const uint16_t mv = s_.cellMv;
    io_.prompt(usb_ ? Prompt::BatteryUsb
               : low_ || mv < 3600 ? Prompt::BatteryLow
               : mv < 3750 ? Prompt::BatteryHalf
               : mv < 3950 ? Prompt::BatteryGood
                           : Prompt::BatteryFull);
    io_.prompt(s_.wifiReady ? Prompt::LinkWifi : s_.phoneConnected ? Prompt::LinkPhone : Prompt::LinkNone);
    if (cfg_.obstacleWanted)
      io_.prompt(!cfg_.tofPresent ? Prompt::ObstacleNoSensor : tofFault_ ? Prompt::ObstacleFault : Prompt::ObstacleOn);
    if (s_.clockValid) hapticClock(nowMs);   // the time, silently, while the status is spoken
  }

  // ---------------- read flow ----------------
  void startRead(uint32_t nowMs) {
    if (read_ != ReadState::Idle) return;
    if (!s_.wifiReady) {
      if (s_.phoneConnected) {
        lastReadViaPhone_ = true;
        event(protocol::BleEvent::Read, 0);
        io_.prompt(Prompt::ReadPhone);
        playTacton(haptics::TactonId::ReadAccepted, nowMs);
      } else {
        io_.prompt(Prompt::ReadNoLink);
        playTacton(haptics::TactonId::ReadFailed, nowMs);
        event(protocol::BleEvent::CameraResult, uint8_t(ReadResult::Config));
      }
      return;
    }
    handleWaitCue(wait_.start(nowMs, system::WaitStage::Capturing), nowMs);
    read_ = ReadState::Preview;
    previewAskedMs_ = nowMs;
    const float target = prefs_.mapDrumTiltDeg(cfg_.readAngleDeg);
    io_.drumTo(target);
    io_.requestPreview();
  }

  void readStep(uint32_t nowMs) {
    if ((read_ == ReadState::Preview || read_ == ReadState::LightCheck) &&
        uint32_t(nowMs - previewAskedMs_) >= cfg_.previewTimeoutMs) {
      if (read_ == ReadState::LightCheck) {
        read_ = ReadState::Idle;
        io_.cancelRead();
      } else {
        io_.cancelRead();
        failRead(ReadResult::Camera, Prompt::ReadFailed, nowMs);
      }
      return;
    }
    if (read_ == ReadState::CapturePending && !s_.drumMoving) {
      if (load_.request(system::Load::Camera) != system::Decision::Defer) {
        camera_ = true;
        read_ = ReadState::Capturing;
        captureAskedMs_ = nowMs;
        io_.requestCapture(plan_);
      }
    }
    if (read_ == ReadState::Capturing && uint32_t(nowMs - captureAskedMs_) >= cfg_.captureTimeoutMs) {
      io_.cancelRead();
      endCamera();
      failRead(ReadResult::Camera, Prompt::ReadFailed, nowMs);
      return;
    }
    if (wait_.active()) handleWaitCue(wait_.poll(nowMs), nowMs);
  }

  void handleWaitCue(system::WaitCue cue, uint32_t nowMs) {
    using system::WaitCue;
    if (cue == WaitCue::None) return;
    if (cue == WaitCue::Timeout) {
      io_.cancelRead();
      endCamera();
      load_.modemBurst(false);
      failRead(ReadResult::Timeout, Prompt::ReadTimeout, nowMs);
      return;
    }
    playTacton(system::tactonFor(cue), nowMs);
    if (prefs_.quietMode) return;
    const system::EarconSpec e = system::earconFor(cue, profile_.earconMinHz, profile_.earconMaxHz);
    if (e.durationMs > 0) io_.earcon(e);
    switch (cue) {
      case WaitCue::Filler: io_.prompt(Prompt::WaitFiller); break;
      case WaitCue::StillWorking: io_.prompt(Prompt::WaitStillWorking); break;
      case WaitCue::SlowHint: io_.prompt(Prompt::WaitSlow); break;
      case WaitCue::StageNotice: io_.prompt(Prompt::WaitHoldSteady); break;
      default: break;
    }
  }

  void failRead(ReadResult r, Prompt p, uint32_t nowMs) {
    wait_.cancel(nowMs);
    read_ = ReadState::Idle;
    playTacton(haptics::TactonId::ReadFailed, nowMs);
    if (!prefs_.quietMode) {
      io_.earcon(system::earconFor(system::WaitCue::Timeout, profile_.earconMinHz, profile_.earconMaxHz));
      io_.prompt(p);
    }
    event(protocol::BleEvent::CameraResult, uint8_t(r));
    io_.drumTo(prefs_.mapDrumTiltDeg(cfg_.parkAngleDeg));
  }

  void endCamera() {
    if (!camera_) return;
    camera_ = false;
    load_.release(system::Load::Camera);
  }

  // ---------------- fall ----------------
  void fallStep(uint32_t nowMs) {
    const health::FallEvent e = fall_.update(nowMs, magMg_, true);
    switch (e) {
      case health::FallEvent::Suspected: {
        const uint32_t left = fall_.secondsLeft(nowMs);
        playTacton(haptics::TactonId::FallWarning, nowMs);
        event(protocol::BleEvent::FallSuspected, uint8_t(left > 255u ? 255u : left));
        io_.prompt(Prompt::FallQuestion);
        break;
      }
      case health::FallEvent::CountdownTick: playTacton(haptics::TactonId::SosCountdown, nowMs); break;
      case health::FallEvent::Confirmed:
        playTacton(haptics::TactonId::SosSent, nowMs);
        event(protocol::BleEvent::FallConfirmed, profile_.notifyGuardianOnSos ? 1u : 0u);
        io_.prompt(s_.phoneConnected ? Prompt::HelpCalling : Prompt::SosNoPhone);
        break;
      default: break;
    }
  }

  // ---------------- obstacle ----------------
  void obstacleStep(uint32_t nowMs) {
    // Off during a read and its answer: the page held in front of the wrist is not an obstacle.
    const bool want = cfg_.tofPresent && cfg_.obstacleWanted && read_ == ReadState::Idle;
    ranger_.setEnabled(want);
    sensors::ImuPose pose{pitch_.deg(), s_.gyroDps, activity_.active()};
    obstacleCue_ = ranger_.update(nowMs, pose, s_.tofFresh ? &s_.tof : nullptr);
    // A sensor that stops answering is announced once; it comes back silently with "on".
    if (want && obstacleCue_.suppressed == sensors::ObstacleSuppress::Stale) {
      if (!stale_) {
        stale_ = true;
        staleSince_ = nowMs;
      }
      if (!tofFault_ && uint32_t(nowMs - staleSince_) >= cfg_.tofFaultMs) {
        tofFault_ = true;
        io_.prompt(Prompt::ObstacleFault);
      }
    } else if (obstacleCue_.suppressed != sensors::ObstacleSuppress::Stale) {
      stale_ = false;
      if (tofFault_ && obstacleCue_.zone != sensors::ObstacleZone::Unknown) {
        tofFault_ = false;
        io_.prompt(Prompt::ObstacleOn);
      }
    }
    if (obstacleCue_.urgentEvent) {
      // Preempt lower-priority vibration (navigation, waiting ticks, clock); never safety cues.
      if (!(player_.busy() && haptics::isSafetyAlarmTacton(player_.active()))) player_.stop(nowMs);
      clock_.stop();
      if (obstacleCue_.headHeight && !prefs_.quietMode) io_.prompt(Prompt::ObstacleHead);
    }
    if (obstacleCue_.pulse) {
      const bool urgent = obstacleCue_.zone == sensors::ObstacleZone::Urgent;
      obstacleUrgent_ = urgent;
      obstacleDrive_ = tactonOut_.map(obstacleCue_.intensityPermille,
                                      urgent ? haptics::CueClass::Urgent : haptics::CueClass::Normal);
      obstacleUntil_ = nowMs + obstacleCue_.pulseMs;
    }
  }

  // ---------------- power and link ----------------
  void power(uint32_t nowMs) {
    if (!s_.cellFresh) return;
    usb_ = s_.cellMv < cfg_.usbBelowMv;
    if (usb_) {
      lowCount_ = 0;
      low_ = false;
      return;
    }
    if (!low_) {
      lowCount_ = s_.cellMv < cfg_.lowBatteryMv ? uint8_t(lowCount_ + 1u) : uint8_t(0);
      if (lowCount_ >= 3u) {   // three readings in a row: a WiFi burst sag is not a flat cell
        low_ = true;
        lastLowWarnMs_ = nowMs;
        event(protocol::BleEvent::LowBattery, 0);
        io_.prompt(Prompt::BatteryLowWarn);
      }
    } else if (s_.cellMv > cfg_.lowBatteryClearMv) {
      low_ = false;
      lowCount_ = 0;
    } else if (uint32_t(nowMs - lastLowWarnMs_) >= cfg_.lowBatteryRepeatMs) {
      lastLowWarnMs_ = nowMs;
      event(protocol::BleEvent::LowBattery, 0);
      io_.prompt(Prompt::BatteryLowWarn);
    }
  }

  void link(uint32_t nowMs) {
    if (s_.phoneConnected && !phoneWas_) {
      phoneWas_ = true;
      haveRxSeq_ = false;
      lastStatusMs_ = nowMs;
      event(protocol::BleEvent::Status, 0);
    } else if (!s_.phoneConnected) {
      phoneWas_ = false;
    } else if (uint32_t(nowMs - lastStatusMs_) >= cfg_.statusEveryMs) {
      lastStatusMs_ = nowMs;
      event(protocol::BleEvent::Status, 0);
    }
  }

  void event(protocol::BleEvent e, uint8_t result, int16_t seq = -1) {
    uint8_t p[8];
    protocol::packBleEvent(e, seq >= 0 ? uint8_t(seq) : ++txSeq_, usb_ ? 0u : s_.cellMv, flags(), result, p);
    io_.bleEvent(p);
  }

  static Prompt lightPrompt(system::RoomLightLevel l) {
    switch (l) {
      case system::RoomLightLevel::Dark: return Prompt::LightDark;
      case system::RoomLightLevel::Dim: return Prompt::LightDim;
      case system::RoomLightLevel::Bright: return Prompt::LightBright;
      default: return Prompt::LightVeryBright;
    }
  }

  PocIo& io_;
  PocConfig cfg_{};
  PocSensors s_{};
  system::UserProfileSettings profile_ = system::settingsFor(system::UserProfileKind::Standard);
  system::BlindUserPreferences prefs_{};
  KeyChord chord_{};
  KeyPair keys_{};
  system::BlindButtonUx ux_{};
  system::UserAction lastAction_ = system::UserAction::None;
  system::AnswerWait wait_{};
  system::StillnessGate still_{};
  system::CapturePlan plan_{};
  health::FallDetector fall_{};
  sensors::ObstacleRanger ranger_{};
  sensors::ObstacleCue obstacleCue_{};
  sensors::TiltFilter pitch_{};
  MotionActivity activity_{};
  DriveLatch tactonLatch_, clockLatch_;
  haptics::AdaptiveTactonOutput tactonOut_, clockOut_;
  haptics::TactonPlayer player_;
  haptics::StepSequencePlayer clock_;
  system::LoadArbiter load_;
  ReadState read_ = ReadState::Idle;
  bool started_ = false, haveImu_ = false, camera_ = false, hapticLoad_ = false, drumLoad_ = false;
  bool haveAnswer_ = false, lastReadViaPhone_ = false;
  bool usb_ = false, low_ = false, phoneWas_ = false, tofFault_ = false;
  bool haveRxSeq_ = false, obstacleUrgent_ = false, stale_ = false;
  uint8_t lastRxSeq_ = 0, txSeq_ = 0, lowCount_ = 0;
  uint16_t magMg_ = 1000, obstacleDrive_ = 0;
  uint32_t lastStepMs_ = 0, lastImuMs_ = 0, previewAskedMs_ = 0, captureAskedMs_ = 0;
  uint32_t obstacleUntil_ = 0, staleSince_ = 0, lastLowWarnMs_ = 0, lastStatusMs_ = 0;
};

}  // namespace rehber::poc
