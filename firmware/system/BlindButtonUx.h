#pragma once
#include <cstdint>
// Two-button (READ + STOP) accessibility interaction controller for blind users.
// Guarantees unconditional STOP safety while unlocking daily essentials (repeat last reading,
// spoken battery/time status, volume cycling, cancelable SOS chord, offline light classification,
// left/right wrist orientation, concise/guided prompts, and open-ear Bluetooth audio preference).
namespace rehber::system {

enum class UserAction : uint8_t {
  None = 0,
  StopAll,         // Unconditional immediate stop/silence (STOP short press)
  ReadOrCapture,   // READ single short press
  RepeatLastRead,  // READ double short press (<= doublePressWindowMs)
  SpeakStatus,     // READ long press (>= longPressMs): time + battery % + link + route
  CycleVolume,     // STOP long press (>= longPressMs): Low -> Medium -> High
  SosTrigger,      // READ + STOP held together (>= sosChordMs): cancelable SOS countdown
  PreWarmCamera,   // Speculative early wake on READ press/release to hide camera startup latency
  HapticClock,     // Silent haptic time readout (triple-tap READ when enabled, or BLE command)
  AskVoice,        // Push-to-talk Q&A trigger from the wrist
  CheckLight,      // Instant local ambient light status / doorway light finder
  ToggleQuietMode, // School / meeting / night silent mode toggle
};

enum class VolumeLevel : uint8_t { Low = 0, Medium = 1, High = 2 };
enum class PromptVerbosity : uint8_t { Guided = 0, Concise = 1 };
enum class WristSide : uint8_t { Left = 0, Right = 1 };
enum class AudioRoute : uint8_t { Speaker = 0, OpenEarBluetooth = 1 };
enum class AmbientLight : uint8_t { Dark = 0, Dim = 1, Bright = 2 };

struct BlindUxConfig {
  uint16_t doublePressWindowMs = 450;
  uint16_t longPressMs = 1500;
  uint16_t sosChordMs = 3000;
  uint16_t workingTickIntervalMs = 2000;
  bool emitPreWarm = false;        // Emit PreWarmCamera immediately on READ press
  bool instantSingleRead = false;  // Fire ReadOrCapture immediately on release (0 ms post-release wait)
  uint16_t minPressMs = 0;         // Tremor/accidental-brush filter for READ press (e.g. 70 ms Senior)
  uint16_t tremorBounceGuardMs = 0;// Post-release lockout preventing tremor bounce from firing Repeat
  bool tripleTapClock = false;     // Optional 3x short READ -> silent HapticClock
  bool accidentalShieldWhenOffWrist = false; // Ignore READ when not worn (STOP/SOS always active)
  // Push-to-talk (wristband with a microphone): READ held this long emits AskVoice instead of
  // waiting for the long-press SpeakStatus; the caller records until READ is released. 0 = off.
  uint16_t talkHoldMs = 0;

  // Low-latency preset: speculative camera pre-warm + snappy 280 ms double-tap window.
  static constexpr BlindUxConfig ultraFast(bool zeroReleaseDelay = false) {
    return {280, 1400, 3000, 1800, true, zeroReleaseDelay, 0, 0, true, false};
  }

  // Senior preset: wider double-press window + tremor micro-jab filter + post-release bounce guard.
  static constexpr BlindUxConfig senior() {
    return {650, 1500, 3000, 2000, true, false, 70, 90, true, true};
  }

  // Child preset: gentle accidental-brush guard + off-wrist pocket shield + silent school clock.
  static constexpr BlindUxConfig child() {
    return {450, 1500, 3000, 2000, true, false, 35, 50, true, true};
  }
};

struct BlindUserPreferences {
  VolumeLevel volume = VolumeLevel::Medium;
  PromptVerbosity verbosity = PromptVerbosity::Guided;
  WristSide wrist = WristSide::Left;
  AudioRoute audioRoute = AudioRoute::Speaker;
  uint16_t speechRateWpm = 165;
  bool wristGestureEnabled = false;
  bool quietMode = false;          // School / meeting / night silent mode (haptic-only except alarms)
  bool breakawayAlertEnabled = false;

  VolumeLevel cycleVolume() {
    volume = static_cast<VolumeLevel>((static_cast<uint8_t>(volume) + 1u) % 3u);
    return volume;
  }

  // Flip camera tilt sign when worn on opposite wrist so "tilt forward" matches hand direction.
  float mapDrumTiltDeg(float deg) const {
    return wrist == WristSide::Right ? -deg : deg;
  }
};

// Offline 0.1 s ambient light detector from camera frame mean luma (0..255).
inline AmbientLight classifyAmbientLight(uint8_t meanLuma) {
  if (meanLuma < 35u) return AmbientLight::Dark;
  if (meanLuma < 95u) return AmbientLight::Dim;
  return AmbientLight::Bright;
}

inline bool shouldEnableCaptureLed(uint8_t meanLuma) {
  return meanLuma < 55u;
}

class BlindButtonUx {
 public:
  explicit BlindButtonUx(BlindUxConfig cfg = {}) : cfg_(cfg) {}

  void reset() {
    prevRead_ = prevStop_ = false;
    readDownAt_ = stopDownAt_ = chordDownAt_ = 0;
    readHandled_ = stopHandled_ = chordHandled_ = false;
    pendingTaps_ = 0;
    lastTapUpAt_ = 0;
    lastReadReleaseAt_ = 0;
    hasReadRelease_ = false;
    busyActive_ = false;
    lastTickMs_ = 0;
  }

  // Only the times: a key or the SOS chord that is being held (the phone sends its profile at every connection) stays held.
  void setConfig(BlindUxConfig cfg) { cfg_ = cfg; }
  const BlindUxConfig& config() const { return cfg_; }

  // Call periodically with debounced physical button states (true = pressed).
  // activeWaitOrSpeech: when true, pressing STOP triggers instant 0-ms barge-in StopAll on press.
  // worn: when false and accidentalShieldWhenOffWrist is set, ignores accidental READ presses
  // (STOP and SOS remain unconditionally active).
  // chordLateMs: both keys were down this long before the caller could tell (KeyChord.h); the SOS hold counts from the press.
  UserAction poll(bool readPressed, bool stopPressed, uint32_t nowMs,
                  bool activeWaitOrSpeech = false, bool worn = true, uint32_t chordLateMs = 0) {
    UserAction action = UserAction::None;

    // Expire bounce guard timestamp cleanly across 49.7-day uint32 rollover.
    if (hasReadRelease_ && uint32_t(nowMs - lastReadReleaseAt_) > cfg_.tremorBounceGuardMs) {
      hasReadRelease_ = false;
    }

    // 1. Both buttons held together -> SOS chord (suppresses individual long/short actions).
    if (readPressed && stopPressed) {
      pendingTaps_ = 0;
      if (!(prevRead_ && prevStop_)) {
        chordDownAt_ = nowMs - chordLateMs;
        chordHandled_ = false;
      }
      readHandled_ = true;
      stopHandled_ = true;
      if (!chordHandled_ && uint32_t(nowMs - chordDownAt_) >= cfg_.sosChordMs) {
        chordHandled_ = true;
        action = UserAction::SosTrigger;
      }
      prevRead_ = readPressed;
      prevStop_ = stopPressed;
      return action;
    }

    // 2. STOP edge & hold handling (safety first: unconditional instant barge-in while busy/speaking,
    //    short release triggers StopAll when idle, long hold cycles volume).
    if (stopPressed && !prevStop_) {
      stopDownAt_ = nowMs;
      pendingTaps_ = 0;
      if (activeWaitOrSpeech) {
        stopHandled_ = true;
        action = UserAction::StopAll;
      } else {
        stopHandled_ = false;
      }
    } else if (stopPressed && !stopHandled_ && uint32_t(nowMs - stopDownAt_) >= cfg_.longPressMs) {
      stopHandled_ = true;
      action = UserAction::CycleVolume;
    } else if (!stopPressed && prevStop_) {
      if (!stopHandled_) action = UserAction::StopAll;
      stopHandled_ = false;
    }

    // 3. READ edge, hold & multi-tap handling (only when STOP did not already fire).
    const bool readAllowed = worn || !cfg_.accidentalShieldWhenOffWrist;
    if (action == UserAction::None) {
      if (!readAllowed) {
        pendingTaps_ = 0;
        readHandled_ = readPressed;
      } else if (readPressed && !prevRead_) {
        // Post-release tremor bounce guard: ignore rapid involuntary bounce right after release.
        if (cfg_.tremorBounceGuardMs > 0u && hasReadRelease_ &&
            uint32_t(nowMs - lastReadReleaseAt_) < cfg_.tremorBounceGuardMs) {
          readHandled_ = true;
        } else {
          readDownAt_ = nowMs;
          readHandled_ = false;
          if (cfg_.emitPreWarm && pendingTaps_ == 0u) action = UserAction::PreWarmCamera;
        }
      } else if (readPressed && !readHandled_ && cfg_.talkHoldMs > 0u &&
                 uint32_t(nowMs - readDownAt_) >= cfg_.talkHoldMs) {
        readHandled_ = true;
        pendingTaps_ = 0;
        action = UserAction::AskVoice;
      } else if (readPressed && !readHandled_ && uint32_t(nowMs - readDownAt_) >= cfg_.longPressMs) {
        readHandled_ = true;
        pendingTaps_ = 0;
        action = UserAction::SpeakStatus;
      } else if (!readPressed && prevRead_) {
        if (!readHandled_) {
          const uint32_t heldMs = uint32_t(nowMs - readDownAt_);
          if (heldMs >= cfg_.minPressMs) {
            lastReadReleaseAt_ = nowMs;
            hasReadRelease_ = true;
            if (cfg_.instantSingleRead) {
              pendingTaps_ = 0;
              action = UserAction::ReadOrCapture;
            } else if (pendingTaps_ > 0u &&
                       uint32_t(nowMs - lastTapUpAt_) <= cfg_.doublePressWindowMs) {
              ++pendingTaps_;
              lastTapUpAt_ = nowMs;
              if (cfg_.tripleTapClock && pendingTaps_ >= 3u) {
                pendingTaps_ = 0;
                action = UserAction::HapticClock;
              } else if (!cfg_.tripleTapClock && pendingTaps_ >= 2u) {
                pendingTaps_ = 0;
                action = UserAction::RepeatLastRead;
              }
            } else {
              pendingTaps_ = 1u;
              lastTapUpAt_ = nowMs;
            }
          }
        }
        readHandled_ = false;
      } else if (pendingTaps_ > 0u && !readPressed &&
                 uint32_t(nowMs - lastTapUpAt_) > cfg_.doublePressWindowMs) {
        const uint8_t taps = pendingTaps_;
        pendingTaps_ = 0;
        action = (taps >= 2u) ? UserAction::RepeatLastRead : UserAction::ReadOrCapture;
      }
    }

    prevRead_ = readPressed;
    prevStop_ = stopPressed;
    return action;
  }

  // Emits true every workingTickIntervalMs while a long OCR/network task is running.
  bool pollWorkingTick(bool busy, uint32_t nowMs) {
    if (!busy) {
      busyActive_ = false;
      return false;
    }
    if (!busyActive_) {
      busyActive_ = true;
      lastTickMs_ = nowMs;
      return false;
    }
    if (uint32_t(nowMs - lastTickMs_) >= cfg_.workingTickIntervalMs) {
      lastTickMs_ = nowMs;
      return true;
    }
    return false;
  }

 private:
  BlindUxConfig cfg_;
  bool prevRead_ = false;
  bool prevStop_ = false;
  uint32_t readDownAt_ = 0;
  uint32_t stopDownAt_ = 0;
  uint32_t chordDownAt_ = 0;
  bool readHandled_ = false;
  bool stopHandled_ = false;
  bool chordHandled_ = false;
  uint8_t pendingTaps_ = 0;
  uint32_t lastTapUpAt_ = 0;
  uint32_t lastReadReleaseAt_ = 0;
  bool hasReadRelease_ = false;
  bool busyActive_ = false;
  uint32_t lastTickMs_ = 0;
};

}  // namespace rehber::system
