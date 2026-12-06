#pragma once
#include <cstdint>
#include "../haptics/HapticClock.h"
#include "../health/FallDetector.h"
#include "../health/WearFitMonitor.h"
#include "AnswerWait.h"
#include "BlindButtonUx.h"
// One-step usage profiles so the same bracelet suits a child, an adult and an older wearer.
//
// Only things that change with age or experience are set here; taste (voice, wrist side, audio
// route) stays in BlindUserPreferences and every value can still be changed one by one.
//
//   Child     short guided prompts, slower speech, volume capped (hearing safety), lighter taps
//             on a small wrist, fall alarm off (play would trigger it), SOS goes to a guardian.
//   Standard  the defaults.
//   Senior    slower and louder speech, guided prompts, a wider double-press window (a second
//             press takes longer with stiff fingers), stronger taps (vibration sensitivity
//             falls with age), sensitive fall detection on, longer patience while waiting.
//   Expert    fastest timings, concise prompts, ticks instead of spoken fillers.
namespace rehber::system {

enum class UserProfileKind : uint8_t { Child = 0, Standard, Senior, Expert };

struct UserProfileSettings {
  BlindUxConfig ux;
  PromptVerbosity verbosity;
  uint16_t speechRateWpm;
  VolumeLevel defaultVolume;
  VolumeLevel maxVolume;
  uint16_t hapticScalePermille;  // multiplies authored tacton intensity before the per-user map
  WaitTiming wait;
  bool fallDetection;
  health::FallConfig fall;
  bool notifyGuardianOnSos;
  uint16_t earconMinHz;          // presbycusis-safe floor (500 Hz for Senior)
  uint16_t earconMaxHz;          // presbycusis-safe ceiling (2000 Hz for Senior)
  haptics::ClockTiming clockTiming;
  health::WearFitConfig wearFit;
  uint16_t stillnessBandMg;      // tremor-tolerant stillness window for low-light capture
  bool breakawayAlert;           // child safety: alert if strap is suddenly pulled off
};

constexpr UserProfileSettings settingsFor(UserProfileKind kind) {
  switch (kind) {
    case UserProfileKind::Child:
      return {BlindUxConfig::child(), PromptVerbosity::Guided, 150, VolumeLevel::Low,
              VolumeLevel::Medium, 850, WaitTiming::child(), false, health::FallConfig::standard(),
              true, 440, 2200, haptics::ClockTiming::child(), health::WearFitConfig::childSafety(),
              70, true};
    case UserProfileKind::Senior:
      return {BlindUxConfig::senior(), PromptVerbosity::Guided, 140,
              VolumeLevel::High, VolumeLevel::High, 1250, WaitTiming::senior(), true,
              health::FallConfig::sensitive(), true, 500, 2000, haptics::ClockTiming::senior(),
              health::WearFitConfig::fragileSkin(), 110, false};
    case UserProfileKind::Expert:
      return {BlindUxConfig::ultraFast(), PromptVerbosity::Concise, 220, VolumeLevel::Medium,
              VolumeLevel::High, 1000, WaitTiming::concise(), false, health::FallConfig::standard(),
              false, 350, 2400, haptics::ClockTiming::fast(), health::WearFitConfig::standard(),
              60, false};
    case UserProfileKind::Standard:
    default:
      return {BlindUxConfig{}, PromptVerbosity::Guided, 165, VolumeLevel::Medium, VolumeLevel::High,
              1000, WaitTiming::standard(), false, health::FallConfig::standard(), false, 350, 2400,
              haptics::ClockTiming::standard(), health::WearFitConfig::standard(), 60, false};
  }
}

// Canonical API code shared with OCR backend and Android app (UserProfile.apiCode).
constexpr const char* profileApiCode(UserProfileKind kind) {
  switch (kind) {
    case UserProfileKind::Child: return "cocuk";
    case UserProfileKind::Senior: return "yasli";
    case UserProfileKind::Expert: return "uzman";
    case UserProfileKind::Standard:
    default: return "yetiskin";
  }
}

// BLE v1 command opcode alignment: PROFILE_CHILD=18..PROFILE_EXPERT=21.
constexpr uint8_t profileBleOpcode(UserProfileKind kind) {
  return uint8_t(18u + static_cast<uint8_t>(kind));
}

constexpr bool profileFromBleOpcode(uint8_t opcode, UserProfileKind& out) {
  if (opcode < 18u || opcode > 21u) return false;
  out = static_cast<UserProfileKind>(opcode - 18u);
  return true;
}

// Applies the profile to stored preferences without touching wrist side or audio route.
inline void applyProfile(UserProfileKind kind, BlindUserPreferences& prefs) {
  const UserProfileSettings s = settingsFor(kind);
  prefs.verbosity = s.verbosity;
  prefs.speechRateWpm = s.speechRateWpm;
  prefs.volume = s.defaultVolume;
  prefs.breakawayAlertEnabled = s.breakawayAlert;
}

// Volume cycling that respects the profile cap (a child cannot be switched to the loudest step
// by a long press).
inline VolumeLevel cycleVolumeCapped(BlindUserPreferences& prefs, VolumeLevel maxVolume) {
  const uint8_t steps = uint8_t(static_cast<uint8_t>(maxVolume) + 1u);
  prefs.volume = static_cast<VolumeLevel>((static_cast<uint8_t>(prefs.volume) + 1u) % steps);
  return prefs.volume;
}

constexpr uint16_t scaleHaptic(uint16_t authoredPermille, uint16_t scalePermille) {
  const uint32_t v = uint32_t(authoredPermille) * scalePermille / 1000u;
  return uint16_t(v > 1000u ? 1000u : v);
}

}  // namespace rehber::system
