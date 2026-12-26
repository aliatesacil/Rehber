#include "PocHaptic.h"
#include "../../poc/EspCamBoard.h"
#include "PocBus.h"

namespace poc_haptic {
namespace {
namespace drv = rehber::haptics::drv2605l;
using rehber::haptics::Tap;

constexpr uint8_t kAddr = rehber::poc::espcam::voice::HAPTIC_ADDR;
constexpr bool kLra = REHBER_POC_HAPTIC_LRA != 0;
#if REHBER_POC_HAPTIC_LRA
constexpr drv::Setup kSetup = drv::setupFor(drv::kPocLra);
#else
constexpr drv::Setup kSetup = drv::setupFor(drv::kPocErm);
#endif
static_assert(kLra ? kSetup.library == 6 : kSetup.library != 6, "library matches the actuator");
constexpr uint32_t kCalTimeoutMs = 2000;  // AUTO_CAL_TIME 3: 1.0-1.2 s
// The chip's reset values of A_CAL_COMP / A_CAL_BEMF (SLOS854D Table 4) with our FEEDBACK inputs.
constexpr Cal kDefaultCal{0x0C, 0x6C, kSetup.feedback, false};

bool ok_ = false;
bool tapping_ = false;    // internal-trigger mode, a ROM effect may still be playing
uint32_t tapAtMs_ = 0;
int16_t last_ = -1;       // RTP code last written (-1: unknown)
uint8_t want_ = 0;        // RTP code last asked for (written or not)
Cal cal_{};

bool w(uint8_t reg, uint8_t v) { return poc_hw::writeReg8(kAddr, reg, v); }
bool r(uint8_t reg, uint8_t* v) { return poc_hw::readReg8(kAddr, reg, v, 1); }

// GO = 0 cancels a sequence still playing; RTP_INPUT is written before MODE so RTP starts at that level.
bool enterRtp(uint8_t code) {
  tapping_ = false;
  const bool good = w(drv::kRegGo, 0) && w(drv::kRegRtp, code) && w(drv::kRegMode, drv::kModeRtp);
  last_ = good ? code : -1;
  return good;
}

bool writeSetup() {
  return w(drv::kRegFeedback, kSetup.feedback) &&   // N_ERM_LRA first: it selects how the rest is read
         w(drv::kRegRatedVoltage, kSetup.ratedVoltage) && w(drv::kRegOdClamp, kSetup.odClamp) &&
         w(drv::kRegControl1, kSetup.control1) && w(drv::kRegControl2, kSetup.control2) &&
         w(drv::kRegControl3, kSetup.control3) && w(drv::kRegControl4, kSetup.control4) &&
         w(drv::kRegLibrary, kSetup.library);
}

bool writeCal(const Cal& c) {
  return w(drv::kRegAutoCalComp, c.compensation) && w(drv::kRegAutoCalBemf, c.backEmf) &&
         w(drv::kRegFeedback, c.feedback);
}

// SLOS854D §8.5.6: MODE 7, inputs already written (writeSetup), GO, wait for GO to clear, DIAG_RESULT.
bool runCalibration(Cal* out) {
  Cal c;
  uint8_t st = 0, go = 1;
  tapping_ = false;
  if (!(w(drv::kRegGo, 0) && w(drv::kRegMode, drv::kModeAutoCalibration) &&
        r(drv::kRegStatus, &st) &&   // the read clears DIAG_RESULT
        w(drv::kRegGo, 1))) {
    if (out) *out = c;
    return false;
  }
  const uint32_t t0 = millis();
  while (millis() - t0 < kCalTimeoutMs) {
    delay(10);
    if (r(drv::kRegGo, &go) && !(go & 1)) break;
  }
  if (go & 1) w(drv::kRegGo, 0);  // timed out: cancel
  c.ok = !(go & 1) && r(drv::kRegStatus, &st) && !(st & drv::kStatusDiagResult) &&
         r(drv::kRegAutoCalComp, &c.compensation) && r(drv::kRegAutoCalBemf, &c.backEmf) &&
         r(drv::kRegFeedback, &c.feedback) && drv::calibrationFits(c.feedback, kLra);
  if (!c.ok) writeCal(cal_.ok ? cal_ : kDefaultCal);   // a failed run may leave partial results behind
  if (out) *out = c;
  return c.ok;
}
}  // namespace

bool begin(const Cal* stored) {
  ok_ = false;
  tapping_ = false;
  last_ = -1;
  want_ = 0;
  cal_ = Cal{};
  uint8_t st = 0;
  if (!r(drv::kRegStatus, &st)) return false;
  const uint8_t id = st >> 5;   // 7 = DRV2605L, 3 = DRV2605 (same registers, ROM libraries and RTP)
  if (id != drv::kIdDrv2605L && id != drv::kIdDrv2605) return false;
  if (!w(drv::kRegMode, drv::kModeDevReset)) return false;   // known state after an ESP32-only reset
  for (int i = 0; i < 10; ++i) {
    delay(1);
    uint8_t m = drv::kModeDevReset;
    if (r(drv::kRegMode, &m) && !(m & drv::kModeDevReset)) break;
  }
  if (!(w(drv::kRegMode, drv::kModeInternalTrigger) && writeSetup())) return false;   // out of standby
  if (kLra) {
    if (!(stored && applyCal(*stored))) {
      Cal c;
      runCalibration(&c);   // ~1.2 s of vibration; on failure the chip's default calibration stays
      if (c.ok) cal_ = c;
    }
  }
  ok_ = enterRtp(0);
  return ok_;
}

void setDrive(uint16_t permille) {
  if (!ok_) return;
  const uint8_t code = drv::rtpFromPermille(permille);
  want_ = code;
  if (tapping_) {
    if (code == 0) {
      uint8_t go = 1;
      const bool ended = millis() - tapAtMs_ >= kTapTimeoutMs || (r(drv::kRegGo, &go) && !(go & 1));
      if (!ended) return;   // the tap is still playing: leave it alone
    }
    enterRtp(code);         // ended, or a level drive wins over the tap
    return;
  }
  if (int16_t(code) == last_) return;
  if (w(drv::kRegRtp, code)) last_ = code;
  else last_ = -1;
}

bool playTap(Tap t, uint16_t levelPermille) {
  if (!ok_) return false;
  const uint8_t effect = rehber::haptics::drv2605lEffectAt(t, kLra, levelPermille);
  if (effect == 0) return false;
  // Out of RTP (the RTP drive stops), queue the effect and an end marker, fire.
  const bool good = w(drv::kRegGo, 0) && w(drv::kRegMode, drv::kModeInternalTrigger) &&
                    w(drv::kRegWaveSeq1, effect) && w(drv::kRegWaveSeq2, 0) && w(drv::kRegGo, 1);
  if (!good) {
    enterRtp(0);
    return false;
  }
  tapping_ = true;
  tapAtMs_ = millis();
  last_ = -1;
  return true;
}

bool ok() { return ok_; }

bool active() { return ok_ && (tapping_ || want_ > 0); }

bool lra() { return kLra; }

bool calibrate(Cal* out) {
  if (!kLra) {
    if (out) *out = Cal{};
    return false;
  }
  if (!ok_) {
    if (out) *out = Cal{};
    return false;
  }
  Cal c;
  const bool good = runCalibration(&c);   // on failure the previous (or default) values are restored
  if (good) cal_ = c;
  enterRtp(0);
  if (out) *out = c;
  return good;
}

bool applyCal(const Cal& c) {
  if (!c.ok || !drv::calibrationFits(c.feedback, kLra)) return false;
  if (!writeCal(c)) return false;
  cal_ = c;
  return true;
}

const Cal& cal() { return cal_; }

}  // namespace poc_haptic
