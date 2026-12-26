#pragma once
#include <cstdint>
// v84 Rev A (hardware/v12-hissedilmez): the software half of the supply-voltage budget, host-tested.
// NOT run on hardware: no Rev A board exists and every number below is calculated, not measured.
//  1. While the Wi-Fi radio is on, only one of camera (with its LED), speaker and vibration runs.
//     "On" means enabled, not "sending now": an associated station may transmit at any moment.
//  2. Reading and the radio need a resting cell of kReadMv. Under that the wristband does not go
//     silent: with the radio off, speech or vibration alone still works down to kLocalMv, so the user
//     hears why it will not read.
//  3. SOS is the exception: it stops the other loads and goes out on any cell. Under kSosMv the
//     processor may reset while sending, so the caller stores the SOS first and resends it after boot (PocRuntime.h keepSos / resumeSos do this).
// LoadArbiter.h keeps the same job for the v63 cell and modem; its limits do not hold here.
namespace rehber::system::reva {

constexpr uint16_t kReadMv = 3660;    // same value as RULES['pil_v'] in v84_electronics_budget.py (a test compares them)
constexpr uint16_t kSosMv = 3550;     // radio alone: 3.0 V at the processor with a 0.50 ohm cell needs 3.543 V (L100 included)
constexpr uint16_t kLocalMv = 3400;   // speaker alone, radio off, 250 mA assumed for the processor: 3.365 V with a cold 0.60 ohm cell
constexpr uint32_t kReadingValidMs = 60000;   // assumption: a minute of heavy use can lower the cell by more than the margin

enum class Load : uint8_t { Radio, Camera, Speech, Haptic };
enum class Answer : uint8_t { Grant, Busy, BatteryLow, BatteryUnknown };   // Busy: ask again when the other load stops
struct SosStart { bool stopCamera, stopSpeech, stopHaptic, mayReset; };    // stop these before the radio transmits

class PowerGate {
  bool on_[4]{};
  bool sos_ = false, radioBefore_ = false, known_ = false;
  uint16_t mv_ = 0;
  uint32_t at_ = 0;
  bool &on(Load l) { return on_[uint8_t(l)]; }
  bool idle() const { return !(on_[0] || on_[1] || on_[2] || on_[3]); }

 public:
  bool active(Load l) const { return on_[uint8_t(l)]; }
  bool sos() const { return sos_; }

  // Cell voltage from the charger's ADC with every load off; under load it reads low and is refused.
  // A failed or impossible reading also drops the previous one.
  bool restingCell(uint16_t mv, uint32_t nowMs) {
    if (!idle()) return false;
    known_ = mv >= 2500 && mv <= 4300;
    mv_ = mv; at_ = nowMs;
    return known_;
  }

  Answer request(Load l, uint32_t nowMs) {
    if (active(l)) return Answer::Grant;
    const bool fresh = known_ && uint32_t(nowMs - at_) <= kReadingValidMs;
    if (!fresh || mv_ < kReadMv) {
      if (fresh && mv_ < kLocalMv) return Answer::BatteryLow;
      if (l == Load::Radio || l == Load::Camera) return fresh ? Answer::BatteryLow : Answer::BatteryUnknown;
      if (!idle()) return Answer::Busy;
    }
    const int others = active(Load::Camera) + active(Load::Speech) + active(Load::Haptic);
    if (l == Load::Radio ? others > 1 : active(Load::Radio) && others) return Answer::Busy;
    if ((l == Load::Camera && active(Load::Haptic)) || (l == Load::Haptic && active(Load::Camera))) return Answer::Busy;  // blur
    on(l) = true;
    return Answer::Grant;
  }
  // The SOS owns the radio until endSos().
  void release(Load l) {
    if (l == Load::Radio && sos_) radioBefore_ = false;
    else on(l) = false;
  }

  SosStart startSos() {
    const SosStart s{active(Load::Camera), active(Load::Speech), active(Load::Haptic), !known_ || mv_ < kSosMv};
    if (!sos_) radioBefore_ = active(Load::Radio);
    sos_ = on(Load::Radio) = true;
    on(Load::Camera) = on(Load::Speech) = on(Load::Haptic) = false;
    return s;
  }
  void endSos() {
    if (!sos_) return;
    sos_ = false;
    on(Load::Radio) = radioBefore_;
  }
};

// OV3660 power order on Rev A. The board itself brings up 2.8 V, then 1.5 V, then RESET; the processor
// owes the waits below (OV3660 data sheet 2.4.2 and the board's RC values; see the hardware README).
constexpr uint32_t kCamDownMs = 2, kCamUpMs = 15, kCamSccbMs = 110, kCamOffMs = 220;

struct CameraPins {
  virtual ~CameraPins() = default;
  virtual void setPower(bool on) = 0;       // CAM_PWR_EN
  virtual void setPowerDown(bool on) = 0;   // CAM_PWDN
  virtual void setClock(bool on) = 0;       // XCLK
  virtual void releaseSignals() = 0;        // every pin toward the camera low or high-impedance, CAM_PWDN included
};

class CameraSequence {
  enum class Step : uint8_t { Off, Discharge, Powered, Down, Clocked, Ready };
  CameraPins &pins_;
  Step step_ = Step::Off;
  uint32_t offAt_ = 0, powerAt_ = 0, clockAt_ = 0;
  bool offKnown_ = false;   // after a processor reset nobody knows how long the camera has been off

 public:
  explicit CameraSequence(CameraPins &pins) : pins_(pins) {}
  bool ready() const { return step_ == Step::Ready; }   // true: SCCB may start
  void begin(uint32_t now) {
    if (step_ != Step::Off) return;
    if (!offKnown_) stop(now);
    step_ = Step::Discharge;
  }
  void stop(uint32_t now) {
    if (step_ == Step::Off && offKnown_) return;
    const bool powered = step_ >= Step::Powered || !offKnown_;
    pins_.setClock(false);
    pins_.releaseSignals();
    pins_.setPower(false);
    if (powered) offAt_ = now;
    offKnown_ = true;
    step_ = Step::Off;
  }
  // One step per call at most, so a late call can only lengthen a wait.
  void poll(uint32_t now) {
    switch (step_) {
      case Step::Discharge:
        if (uint32_t(now - offAt_) < kCamOffMs) return;
        pins_.setPower(true); powerAt_ = now; step_ = Step::Powered; return;
      case Step::Powered:
        if (uint32_t(now - powerAt_) < kCamDownMs) return;
        pins_.setPowerDown(true); step_ = Step::Down; return;
      case Step::Down:
        if (uint32_t(now - powerAt_) < kCamUpMs) return;
        pins_.setPowerDown(false); pins_.setClock(true); clockAt_ = now; step_ = Step::Clocked; return;
      case Step::Clocked:
        if (uint32_t(now - clockAt_) >= kCamSccbMs) step_ = Step::Ready;
        return;
      default: return;
    }
  }
};
}
