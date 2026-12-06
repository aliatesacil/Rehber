#pragma once
#include <cstdint>
#include <cmath>
// Skin-contact thermal comfort governor for an all-day wrist device.
//
// A wearable that is "not felt" must never become a warm spot. IEC 62368-1 lists 43 degC as the
// lower bound for parts worn in direct skin contact for more than 8 hours; comfort studies put the
// noticeable-warmth line nearer 40 degC. This governor therefore derates loads well before 43 degC:
//   Normal   < 40.0 degC : everything allowed
//   Warm     >= 40.0     : reading light and LTE duty halved, charge current halved
//   Hot      >= 41.0     : camera bursts off, LTE only for SOS/urgent, charging paused
//   Critical >= 42.0     : safety functions only (STOP, SOS, haptics); spoken "cooling" notice
// Each level clears 0.6 degC below its entry threshold (hysteresis), so loads do not chatter.
// A missing, stale, out-of-range or physically impossible sample is treated as Hot (fail safe).
// Charging while the band is worn is not allowed by default (thermal tests on the wrist pending).
namespace rehber::system {

enum class ThermalLevel : uint8_t { Normal = 0, Warm, Hot, Critical };

enum class ComfortNotice : uint8_t {
  None = 0,
  Cooling,       // entered Hot/Critical: "Bileklik ısındı, kısa süre dinleniyor."
  Recovered,     // back to Normal after Hot/Critical
  SensorFault,   // temperature sensor missing/stale: loads held at the Hot budget
};

inline const char* comfortNoticeText(ComfortNotice n) {
  switch (n) {
    case ComfortNotice::Cooling:
      return "Bileklik ısındı. Kamera ve şarj kısa süre dinleniyor.";
    case ComfortNotice::Recovered:
      return "Bileklik soğudu. Tüm işlevler hazır.";
    case ComfortNotice::SensorFault:
      return "Sıcaklık ölçülemiyor. Güvenlik için yük azaltıldı.";
    default:
      return "";
  }
}

struct ComfortThermalConfig {
  float warmC = 40.0f;
  float hotC = 41.0f;
  float criticalC = 42.0f;
  float hysteresisC = 0.6f;
  float minValidC = 5.0f;        // below this the sensor is not touching skin or is broken
  float maxValidC = 70.0f;
  float maxSlewCPerS = 4.0f;     // skin cannot change faster; larger jumps are glitches
  uint32_t staleMs = 5000;
  bool allowChargeOnWrist = false;
};

struct ThermalBudget {
  bool cameraAllowed = true;
  uint16_t lightMaxPermille = 1000;     // reading illumination LED
  uint16_t lteDutyMaxPermille = 1000;   // fraction of time the modem may transmit
  bool lteSosOnly = false;
  bool chargeAllowed = true;
  uint16_t chargeCurrentMaxPermille = 1000;
  bool hapticsAllowed = true;           // haptics are always allowed (safety cues)
};

class ComfortGuard {
 public:
  using Budget = ThermalBudget;
  explicit ComfortGuard(ComfortThermalConfig cfg = {}) : cfg_(cfg) {}

  // skinC: skin-side temperature (NTC under the floor or the PPG die sensor). NaN = no reading.
  // Returns the thermal load budget that holds until the next update.
  ThermalBudget update(uint32_t nowMs, float skinC, bool worn, bool charging) {
    // Expire stale sample before slew check so a 49.7-day rollover never masks a dead sensor
    // and recovery from a sensor outage never rejects a real hot reading against stale lastC_.
    if (haveSample_ && uint32_t(nowMs - lastSampleMs_) > cfg_.staleMs) {
      haveSample_ = false;
    }
    const bool inRange = std::isfinite(skinC) && skinC >= cfg_.minValidC && skinC <= cfg_.maxValidC;
    bool accept = inRange;
    if (inRange && haveSample_) {
      const uint32_t dtMs = uint32_t(nowMs - lastSampleMs_);
      const float jumpC = std::fabs(skinC - lastC_);
      if (dtMs == 0u) {
        if (jumpC > 0.5f) accept = false;  // same-ms spike glitch
      } else {
        const float dt = float(dtMs) / 1000.0f;
        if (jumpC / dt > cfg_.maxSlewCPerS) accept = false;  // physically impossible slew glitch
      }
    }
    if (accept) {
      lastC_ = skinC;
      lastSampleMs_ = nowMs;
      haveSample_ = true;
    }
    const bool fault = !haveSample_ || uint32_t(nowMs - lastSampleMs_) > cfg_.staleMs;
    if (fault && !sensorFault_) pending_ = ComfortNotice::SensorFault;
    sensorFault_ = fault;

    ThermalLevel next = haveSample_ ? levelFor(lastC_, level_) : ThermalLevel::Normal;
    if (fault) {
      const ThermalLevel faultFloor =
          (level_ == ThermalLevel::Critical) ? ThermalLevel::Critical : ThermalLevel::Hot;
      if (next < faultFloor) next = faultFloor;  // fail safe (never loosen Critical)
    }
    if (next >= ThermalLevel::Hot && level_ < ThermalLevel::Hot) {
      if (!fault) pending_ = ComfortNotice::Cooling;
      cooling_ = true;
    }
    if (next == ThermalLevel::Normal && cooling_) {
      pending_ = ComfortNotice::Recovered;
      cooling_ = false;
    }
    level_ = next;

    if (ticking_ && level_ >= ThermalLevel::Warm) {
      const uint32_t dt = uint32_t(nowMs - lastTickMs_);
      if (dt < 60000u) {
        warmMs_ = (UINT32_MAX - warmMs_ < dt) ? UINT32_MAX : (warmMs_ + dt);
      }
    }
    ticking_ = true;
    lastTickMs_ = nowMs;
    return budget(worn, charging);
  }

  ThermalLevel level() const { return level_; }
  bool sensorFault() const { return sensorFault_; }
  float lastSkinC() const { return lastC_; }
  uint32_t warmMs() const { return warmMs_; }

  // BLE v1 THERMAL_STATE result encoding: 0=Normal, 1=Warm, 2=Hot, 3=Critical, 4=Fault.
  uint8_t bleThermalCode() const {
    return sensorFault_ ? 4u : static_cast<uint8_t>(level_);
  }

  // One notice per change; the caller speaks/vibrates it once.
  ComfortNotice takeNotice() {
    const ComfortNotice n = pending_;
    pending_ = ComfortNotice::None;
    return n;
  }

 private:
  ThermalLevel levelFor(float c, ThermalLevel cur) const {
    const float h = cfg_.hysteresisC;
    // Rising: enter a level at its threshold. Falling: leave only below threshold - hysteresis.
    if (c >= cfg_.criticalC || (cur == ThermalLevel::Critical && c > cfg_.criticalC - h)) return ThermalLevel::Critical;
    if (c >= cfg_.hotC || (cur >= ThermalLevel::Hot && c > cfg_.hotC - h)) return ThermalLevel::Hot;
    if (c >= cfg_.warmC || (cur >= ThermalLevel::Warm && c > cfg_.warmC - h)) return ThermalLevel::Warm;
    return ThermalLevel::Normal;
  }

  ThermalBudget budget(bool worn, bool charging) const {
    (void)charging;
    ThermalBudget b;
    switch (level_) {
      case ThermalLevel::Normal:
        break;
      case ThermalLevel::Warm:
        b.lightMaxPermille = 500;
        b.lteDutyMaxPermille = 500;
        b.chargeCurrentMaxPermille = 500;
        break;
      case ThermalLevel::Hot:
        b.cameraAllowed = false;
        b.lightMaxPermille = 0;
        b.lteDutyMaxPermille = 100;
        b.lteSosOnly = true;
        b.chargeAllowed = false;
        b.chargeCurrentMaxPermille = 0;
        break;
      case ThermalLevel::Critical:
        b.cameraAllowed = false;
        b.lightMaxPermille = 0;
        b.lteDutyMaxPermille = 50;
        b.lteSosOnly = true;
        b.chargeAllowed = false;
        b.chargeCurrentMaxPermille = 0;
        break;
    }
    // Never permit starting or continuing charge while worn on the wrist unless explicitly enabled.
    if (worn && !cfg_.allowChargeOnWrist) {
      b.chargeAllowed = false;
      b.chargeCurrentMaxPermille = 0;
    }
    return b;
  }

  ComfortThermalConfig cfg_;
  ThermalLevel level_ = ThermalLevel::Normal;
  ComfortNotice pending_ = ComfortNotice::None;
  bool haveSample_ = false;
  bool sensorFault_ = false;
  bool cooling_ = false;
  bool ticking_ = false;
  float lastC_ = NAN;
  uint32_t lastSampleMs_ = 0;
  uint32_t lastTickMs_ = 0;
  uint32_t warmMs_ = 0;
};

}  // namespace rehber::system
