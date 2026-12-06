#pragma once
#include <cstdint>
// Low-light help for a wearer who cannot see that it is dark.
//
// A sighted person notices dusk and switches a lamp on; a blind user finds out only when reading
// fails. Three small policies close that gap:
//
// 1. planCapture(): picks exposure and LED level from the measured scene brightness BEFORE the
//    picture is taken. Dim light needs a long exposure, and a long exposure on a wrist smears
//    the text, so dim and dark captures wait for the arm to be still (StillnessGate) instead of
//    asking the user to retry. The LED is only pulsed for the shot (battery, heat, bystanders)
//    and respects the skin-temperature light budget (ComfortGuard). With no usable light the
//    plan says so at once - "Ortam karanlık, ışığı aç" - rather than uploading a black frame.
//
// 2. StillnessGate: releases the shutter in the first steady moment, or after a timeout with a
//    "hold still" hint; never blocks forever.
//
// 3. VisibilityBeacon: when the wearer walks in the dark, a short outward LED blink once a
//    second makes them visible to drivers and cyclists - the reverse problem of seeing in the
//    dark. Opt-in, off when standing still, off on low battery, never on in private mode.
//
// 4. SoftLedRamp: smooth PWM ramp-up/down with glare backoff (glossy medicine boxes/foil packs)
//    and rolling thermal burst/cooldown cap so low-light illumination never startles low-vision
//    users or noticeably warms the wrist.
//
// 5. AmbientLightFinder: maps live ambient luma into room light on/off speech (3-frame stability)
//    plus presbycusis-safe pitch and haptic pulse cadence so blind users can check if lights are
//    off or sweep toward a bright doorway/window even in silent mode.
namespace rehber::system {

enum class CaptureAid : uint8_t {
  None = 0,      // enough light: shoot immediately
  HoldSteady,    // dim: long exposure, wait for a still moment
  LedPulse,      // dark: LED for the shot only, plus a still moment
  AskForLight,   // dark and no LED available: tell the user instead of shooting blind
};

struct CapturePlan {
  CaptureAid aid;
  uint16_t ledPermille;      // 0 = off
  uint16_t exposureMs;       // upper bound for auto exposure
  bool waitForStill;
  uint16_t stillTimeoutMs;
};

// meanLuma: 0..255 from a preview frame. lightBudgetPermille: ComfortGuard light allowance
// (0 when the shutter is closed, the LED is disabled by the user or the band is too warm).
constexpr CapturePlan planCapture(uint8_t meanLuma, uint16_t lightBudgetPermille) {
  if (meanLuma >= 95u) return {CaptureAid::None, 0, 10, false, 0};
  if (meanLuma >= 35u) {
    // Dim: a little fill light below luma 55 if allowed, and a steady hand.
    const uint16_t fill = meanLuma < 55u ? uint16_t(lightBudgetPermille < 400u ? lightBudgetPermille : 400u) : uint16_t(0);
    return {CaptureAid::HoldSteady, fill, 33, true, 1200};
  }
  if (lightBudgetPermille == 0u) return {CaptureAid::AskForLight, 0, 0, false, 0};
  return {CaptureAid::LedPulse, lightBudgetPermille, 33, true, 1500};
}

inline const char* promptFor(CaptureAid aid) {
  switch (aid) {
    case CaptureAid::HoldSteady: return "Işık az. Kolunu sabit tut.";
    case CaptureAid::AskForLight: return "Ortam karanlık. Işığı aç ya da ışığa dön, sonra tekrar dene.";
    default: return "";
  }
}

enum class StillResult : uint8_t { Waiting = 0, Steady, TimedOut };

// Feed accelerometer magnitude (milli-g) at >= 25 Hz after begin(). Steady = within 1 g +- band
// for holdMs. TimedOut = shoot anyway (best effort) and speak the hold-steady hint.
class StillnessGate {
 public:
  void begin(uint32_t nowMs, uint16_t timeoutMs, uint16_t holdMs = 150, uint16_t bandMg = 60) {
    startMs_ = stillSinceMs_ = nowMs;
    timeoutMs_ = timeoutMs;
    holdMs_ = holdMs;
    bandMg_ = bandMg;
    done_ = false;
  }

  StillResult update(uint32_t nowMs, uint16_t magnitudeMg) {
    if (done_) return result_;
    const uint16_t dev = magnitudeMg > 1000 ? uint16_t(magnitudeMg - 1000) : uint16_t(1000 - magnitudeMg);
    if (dev > bandMg_) stillSinceMs_ = nowMs;
    if (uint32_t(nowMs - stillSinceMs_) >= holdMs_) return finish(StillResult::Steady);
    if (uint32_t(nowMs - startMs_) >= timeoutMs_) return finish(StillResult::TimedOut);
    return StillResult::Waiting;
  }

 private:
  StillResult finish(StillResult r) {
    done_ = true;
    result_ = r;
    return r;
  }

  uint32_t startMs_ = 0;
  uint32_t stillSinceMs_ = 0;
  uint16_t timeoutMs_ = 0;
  uint16_t holdMs_ = 150;
  uint16_t bandMg_ = 60;
  bool done_ = true;
  StillResult result_ = StillResult::TimedOut;
};

struct BeaconConfig {
  uint32_t darkHoldMs = 20000;   // dark must persist this long (a tunnel of shade is not night)
  uint32_t idleOffMs = 60000;    // stop blinking this long after the wearer stops walking
  uint16_t periodMs = 1000;
  uint16_t onMs = 60;            // 6 % duty: visible, but a small load on battery and heat
  uint8_t minBatteryPercent = 20;
};

struct BeaconInput {
  bool enabledByUser;   // opt-in ("Karanlıkta görünürlük ışığı")
  bool dark;            // ambient is dark (light sensor / preview luma / night hours fallback)
  bool walking;         // step cadence detected
  bool worn;
  bool privateMode;     // privacy shutter closed or quiet mode: no light at all
  uint8_t batteryPercent;
};

class VisibilityBeacon {
 public:
  explicit VisibilityBeacon(BeaconConfig cfg = {}) : c_(cfg) {}

  // Returns true while the LED should be lit. Call every <= 50 ms.
  bool update(uint32_t nowMs, const BeaconInput& in) {
    if (!started_) {
      started_ = true;
      darkSinceMs_ = lastWalkMs_ = nowMs;
      everWalked_ = false;
    }
    if (!in.dark) {
      darkSinceMs_ = nowMs;
      darkSustained_ = false;
    } else if (!darkSustained_ && uint32_t(nowMs - darkSinceMs_) >= c_.darkHoldMs) {
      darkSustained_ = true;
    }
    if (in.walking) {
      lastWalkMs_ = nowMs;
      everWalked_ = true;
    } else if (everWalked_ && uint32_t(nowMs - lastWalkMs_) >= c_.idleOffMs) {
      everWalked_ = false;
    }
    const bool allowed = in.enabledByUser && in.worn && !in.privateMode &&
                         in.batteryPercent >= c_.minBatteryPercent && c_.periodMs > 0u;
    const bool moving = everWalked_;
    const bool want = allowed && darkSustained_ && moving;
    if (want && !active_) {
      active_ = true;
      phaseMs_ = nowMs;
      changed_ = true;
    } else if (!want && active_) {
      active_ = false;
      changed_ = true;
    }
    return active_ && (uint32_t(nowMs - phaseMs_) % c_.periodMs) < c_.onMs;
  }

  bool active() const { return active_; }

  // True once after each on/off transition, so it can be announced a single time
  // ("Görünürlük ışığı açıldı / kapandı").
  bool takeChange() {
    const bool c = changed_;
    changed_ = false;
    return c;
  }

 private:
  BeaconConfig c_;
  bool started_ = false;
  bool active_ = false;
  bool changed_ = false;
  bool everWalked_ = false;
  bool darkSustained_ = false;
  uint32_t darkSinceMs_ = 0;
  uint32_t lastWalkMs_ = 0;
  uint32_t phaseMs_ = 0;
};

// ---- 4. Adaptive Soft PWM LED Ramp (Anti-Glare + Thermal Duty-Cycle Cap) ----
struct SoftLedConfig {
  uint16_t rampUpMs = 280;            // gentle ramp avoids photophobia shock in low-vision users
  uint16_t rampDownMs = 140;
  uint32_t maxContinuousOnMs = 4000;  // hard cap per burst so skin temperature does not rise
  uint32_t cooldownMs = 6000;         // rest window after hitting max burst (<=40% duty cap)
  uint16_t glareBackoffPermille = 500;// cut target by 50% when specular glare is detected
  uint16_t minUsefulPermille = 120;
};

class SoftLedRamp {
 public:
  explicit SoftLedRamp(SoftLedConfig cfg = {}) : cfg_(cfg) {}

  void beginShot(uint16_t requestedPermille, uint16_t thermalBudgetPermille, uint32_t nowMs) {
    if (coolingDown_ && uint32_t(nowMs - cooldownStartMs_) >= cfg_.cooldownMs) {
      coolingDown_ = false;
    }
    uint16_t cap = requestedPermille < thermalBudgetPermille ? requestedPermille : thermalBudgetPermille;
    if (cap > 1000u) cap = 1000u;
    if (coolingDown_ || cap == 0u) {
      stop(nowMs);
      return;
    }
    if (!lit_) {
      burstStartMs_ = nowMs;
      glareBackedOff_ = false;
    }
    lit_ = true;
    rampingDown_ = false;
    rampStartPermille_ = currentPermille_;
    targetPermille_ = cap;
    rampStartMs_ = nowMs;
  }

  // Glossy medicine box / foil blister pack specular reflection: step LED down immediately.
  void onGlareDetected(uint32_t nowMs) {
    if (!lit_ || rampingDown_) return;
    glareBackedOff_ = true;
    uint16_t reduced = uint16_t((uint32_t(targetPermille_) * cfg_.glareBackoffPermille) / 1000u);
    if (reduced < cfg_.minUsefulPermille) reduced = 0u;
    rampStartPermille_ = currentPermille_;
    targetPermille_ = reduced;
    rampStartMs_ = nowMs;
    if (reduced == 0u) rampingDown_ = true;
  }

  void stop(uint32_t nowMs) {
    if (currentPermille_ == 0u) {
      lit_ = false;
      rampingDown_ = false;
      targetPermille_ = 0u;
      return;
    }
    rampingDown_ = true;
    rampStartPermille_ = currentPermille_;
    targetPermille_ = 0u;
    rampStartMs_ = nowMs;
  }

  // Call every 10-50 ms; returns current PWM duty in 0..1000 permille (never exceeds thermalBudget).
  uint16_t poll(uint32_t nowMs, uint16_t thermalBudgetPermille) {
    if (coolingDown_ && uint32_t(nowMs - cooldownStartMs_) >= cfg_.cooldownMs) {
      coolingDown_ = false;
    }
    if (!lit_) {
      currentPermille_ = 0u;
      return 0u;
    }
    if (thermalBudgetPermille == 0u) {
      currentPermille_ = 0u;
      targetPermille_ = 0u;
      lit_ = false;
      rampingDown_ = false;
      return 0u;
    }
    if (!rampingDown_ && uint32_t(nowMs - burstStartMs_) >= cfg_.maxContinuousOnMs) {
      coolingDown_ = true;
      cooldownStartMs_ = nowMs;
      stop(nowMs);
    }
    if (targetPermille_ > thermalBudgetPermille) targetPermille_ = thermalBudgetPermille;

    const uint16_t dur = rampingDown_ ? cfg_.rampDownMs : cfg_.rampUpMs;
    const uint32_t elapsed = uint32_t(nowMs - rampStartMs_);
    if (dur == 0u || elapsed >= dur) {
      currentPermille_ = targetPermille_;
      if (currentPermille_ == 0u) {
        lit_ = false;
        rampingDown_ = false;
      }
    } else {
      const int32_t delta = int32_t(targetPermille_) - int32_t(rampStartPermille_);
      const int32_t val = int32_t(rampStartPermille_) + (delta * int32_t(elapsed)) / int32_t(dur);
      currentPermille_ = val <= 0 ? 0u : (val > 1000 ? 1000u : uint16_t(val));
    }
    if (currentPermille_ > thermalBudgetPermille) currentPermille_ = thermalBudgetPermille;
    return currentPermille_;
  }

  uint16_t currentPermille() const { return currentPermille_; }
  uint16_t targetPermille() const { return targetPermille_; }
  bool lit() const { return lit_; }
  bool coolingDown() const { return coolingDown_; }
  bool glareBackedOff() const { return glareBackedOff_; }

 private:
  SoftLedConfig cfg_;
  bool lit_ = false;
  bool rampingDown_ = false;
  bool coolingDown_ = false;
  bool glareBackedOff_ = false;
  uint16_t currentPermille_ = 0;
  uint16_t rampStartPermille_ = 0;
  uint16_t targetPermille_ = 0;
  uint32_t rampStartMs_ = 0;
  uint32_t burstStartMs_ = 0;
  uint32_t cooldownStartMs_ = 0;
};

// ---- 5. Ambient Light Finder (Room Light On/Off & Doorway/Window Sweep) ----
// Encoding matches BLE LIGHT_STATE result: 0=Dark, 1=Dim, 2=Bright, 3=VeryBright/Overexposed.
enum class RoomLightLevel : uint8_t { Dark = 0, Dim = 1, Bright = 2, VeryBright = 3 };

constexpr RoomLightLevel classifyRoomLight(uint8_t meanLuma) {
  if (meanLuma < 35u) return RoomLightLevel::Dark;
  if (meanLuma < 95u) return RoomLightLevel::Dim;
  if (meanLuma < 225u) return RoomLightLevel::Bright;
  return RoomLightLevel::VeryBright;
}

inline const char* roomLightTurkishPrompt(RoomLightLevel level) {
  switch (level) {
    case RoomLightLevel::Dark: return "Karanlık. Işık kapalı görünüyor.";
    case RoomLightLevel::Dim: return "Loş ışık.";
    case RoomLightLevel::Bright: return "Aydınlık. Oda ışığı açık.";
    case RoomLightLevel::VeryBright: return "Çok parlak. Işık kaynağı bu yönde.";
    default: return "";
  }
}

struct LightFinderCue {
  RoomLightLevel stableLevel = RoomLightLevel::Dark;
  bool levelChanged = false;
  bool emitPulse = false;
  uint16_t toneHz = 500;          // presbycusis-safe audio pitch
  uint16_t pulsePeriodMs = 900;   // faster pulse cadence as wrist aims toward light
  uint16_t hapticPermille = 300;  // silent-mode tactile ping drive
};

class AmbientLightFinder {
 public:
  void reset() {
    hasStable_ = false;
    stable_ = RoomLightLevel::Dark;
    pending_ = RoomLightLevel::Dark;
    pendingCount_ = 0;
    hasPulse_ = false;
    lastPulseMs_ = 0;
  }

  // Feed ambient luma (0..255). minHz/maxHz come from UserProfile (500..1800 Hz for Senior).
  LightFinderCue update(uint8_t luma, uint32_t nowMs, uint16_t minHz = 500u, uint16_t maxHz = 1800u) {
    if (minHz > maxHz) {
      const uint16_t tmp = minHz;
      minHz = maxHz;
      maxHz = tmp;
    }
    const RoomLightLevel raw = classifyRoomLight(luma);
    LightFinderCue cue{};

    if (!hasStable_) {
      hasStable_ = true;
      stable_ = raw;
      pending_ = raw;
      pendingCount_ = 0;
      cue.levelChanged = true;
    } else if (raw == stable_) {
      pending_ = raw;
      pendingCount_ = 0;
    } else if (raw == pending_) {
      if (++pendingCount_ >= 3u) {
        stable_ = raw;
        pendingCount_ = 0;
        cue.levelChanged = true;
      }
    } else {
      pending_ = raw;
      pendingCount_ = 1u;
    }

    cue.stableLevel = stable_;
    // Monotonic pitch mapping inside [minHz, maxHz] and pulse cadence 900 ms (dark) -> 135 ms (bright).
    cue.toneHz = uint16_t(minHz + (uint32_t(maxHz - minHz) * luma) / 255u);
    cue.pulsePeriodMs = uint16_t(900u - (uint32_t(765u) * luma) / 255u);
    cue.hapticPermille = uint16_t(260u + (uint32_t(490u) * luma) / 255u);

    if (!hasPulse_ || uint32_t(nowMs - lastPulseMs_) >= cue.pulsePeriodMs) {
      hasPulse_ = true;
      lastPulseMs_ = nowMs;
      cue.emitPulse = true;
    }
    return cue;
  }

  RoomLightLevel stableLevel() const { return stable_; }

 private:
  bool hasStable_ = false;
  RoomLightLevel stable_ = RoomLightLevel::Dark;
  RoomLightLevel pending_ = RoomLightLevel::Dark;
  uint8_t pendingCount_ = 0;
  bool hasPulse_ = false;
  uint32_t lastPulseMs_ = 0;
};

}  // namespace rehber::system
