#pragma once
#include <cstdint>
#include "Max30101.h"   // Max30101Bus: the same register bus interface
// MAX30102 (the PoC's pulse module, v68-v82 case: it looks at the skin through the 8 x 6 mm window in the floor)
// used as a low-duty WEAR sensor (IR proximity) and as a skin-side thermometer (its die temperature sensor).
// No heart rate here: PpgVitals.h needs 100 Hz continuous samples and the PoC has no use for them yet.
//
// Register compatibility with Max30101.h: the MAX30102 reports the same PART_ID (0x15) and has the same FIFO,
// mode, SpO2 and LED1/LED2 amplitude registers at the same addresses; it has only two LEDs (LED1 = red,
// LED2 = IR, no green LED3), and "HR mode" (0x02) lights only the red LED, so IR needs SpO2 mode (0x03), whose
// FIFO samples are 6 bytes (red, IR). The die temperature registers 0x1F (TINT, signed degC), 0x20 (TFRAC,
// 1/16 degC in bits 3..0) and 0x21 (TEMP_EN, self-clearing; ~29 ms conversion) are common to both parts.
// FIFO data is left-justified to 18 bits whatever the pulse width, so 262143 is full scale at any resolution.
//
// Duty cycle: the part sleeps in SHDN (~0.7 uA) and wakes for one short burst every periodMs: FIFO pointers
// cleared, SHDN released, ~45 ms later the (averaged) IR sample(s) are read and SHDN set again. At 4 Hz that is
// ~20 % awake (datasheet ~600 uA active) plus 7.2 mA IR pulses of 118 us at 100 sps while awake: ~0.15 mA in all,
// against ~1 mA for the continuous 100 sps / 411 us SpO2 mode of Max30101.h. Not measured.
//
// Non-blocking: poll() is called every loop pass; it never waits (begin() waits up to 10 ms for the reset).
// A burst that fails (bus error, no sample by giveUpMs) counts as a failure; maxFailures in a row and the sensor
// is reported lost (ok() false) until begin() is called again, and the wearer gets today's "always worn"
// behaviour from the runtime.
namespace rehber::health {

struct Max30102WearConfig {
  uint8_t irPa = 0x24;           // LED2 (IR) 7.2 mA (0.2 mA per LSB), the Max30101.h default current
  uint8_t redPa = 0x00;          // LED1 (red) off: wear needs IR only
  uint8_t spo2Config = 0x25;     // ADC range 4096 nA (01), 100 sps (001), 118 us / 16 bit (01)
  uint8_t fifoConfig = 0x3F;     // SMP_AVE = 2 (001), FIFO rollover on, almost-full at 15 free
  uint32_t periodMs = 250;       // one IR burst every 250 ms (4 Hz)
  uint32_t settleMs = 45;        // wake -> read: two averaged samples (20 ms each at 100 sps) and a margin
  uint32_t giveUpMs = 150;       // no sample by then: a failed burst
  uint32_t tempEveryMs = 10000;  // die temperature with one burst in 40 (its 29 ms conversion fits the burst)
  uint8_t maxFailures = 8;       // failed bursts in a row -> sensor lost
};

class Max30102Wear {
 public:
  static constexpr uint8_t kAddress = 0x57, kPartId = 0x15;
  enum Reg : uint8_t {
    IntStatus1 = 0x00, IntStatus2 = 0x01, IntEnable1 = 0x02, IntEnable2 = 0x03, FifoWrPtr = 0x04, OvfCounter = 0x05,
    FifoRdPtr = 0x06, FifoData = 0x07, FifoConfig = 0x08, ModeConfig = 0x09, Spo2Config = 0x0A, Led1Pa = 0x0C,
    Led2Pa = 0x0D, TempInt = 0x1F, TempFrac = 0x20, TempConfig = 0x21, RevId = 0xFE, PartId = 0xFF
  };
  static constexpr uint8_t kModeSpo2 = 0x03, kReset = 0x40, kShutdown = 0x80;
  static constexpr uint32_t kFullScale = 262143;   // 18-bit, left-justified
  static constexpr uint8_t kMaxBurstSamples = 4;

  explicit Max30102Wear(Max30101Bus& bus, Max30102WearConfig cfg = {}) : bus_(bus), c_(cfg) {}

  // Identity, reset, configuration, then shutdown until the first burst. False: absent or not a MAX3010x
  // (e.g. an AT24C32 EEPROM also answers at 0x57 on some RTC boards).
  bool begin() {
    ok_ = false;
    consecutive_ = 0;
    phase_ = Phase::Idle;
    started_ = false;
    uint8_t id = 0;
    if (!rd(PartId, id) || id != kPartId) return false;
    if (!w(ModeConfig, kReset)) return false;
    bool ready = false;
    for (int i = 0; i < 10 && !ready; ++i) {
      bus_.delayMs(1);
      uint8_t m = 0;
      if (!rd(ModeConfig, m)) return false;
      ready = (m & kReset) == 0;
    }
    if (!ready) return false;
    ok_ = w(IntEnable1, 0) && w(IntEnable2, 0) && w(FifoConfig, c_.fifoConfig) && w(Spo2Config, c_.spo2Config) &&
          w(Led1Pa, c_.redPa) && w(Led2Pa, c_.irPa) && w(ModeConfig, uint8_t(kShutdown | kModeSpo2));
    return ok_;
  }

  // Every loop pass. True when a new IR reading is ready (ir(); maybe a new temperature too).
  bool poll(uint32_t nowMs) {
    if (!ok_) return false;
    if (phase_ == Phase::Idle) {
      if (started_ && int32_t(nowMs - nextMs_) < 0) return false;
      started_ = true;
      nextMs_ = nowMs + c_.periodMs;
      tempAsked_ = !tempValid_ || uint32_t(nowMs - tempMs_) >= c_.tempEveryMs;
      const bool woke = w(FifoWrPtr, 0) && w(OvfCounter, 0) && w(FifoRdPtr, 0) && (!tempAsked_ || w(TempConfig, 1)) &&
                        w(ModeConfig, kModeSpo2);
      if (!woke) {
        fail();
        return false;
      }
      wakeMs_ = nowMs;
      phase_ = Phase::Awake;
      return false;
    }
    const uint32_t awake = uint32_t(nowMs - wakeMs_);
    if (awake < c_.settleMs) return false;
    uint8_t wr = 0, rp = 0;
    if (!rd(FifoWrPtr, wr) || !rd(FifoRdPtr, rp)) {
      fail();
      return false;
    }
    uint8_t n = uint8_t((wr - rp) & 0x1F);
    if (n == 0) {
      if (awake >= c_.giveUpMs) fail();
      return false;
    }
    if (n > kMaxBurstSamples) n = kMaxBurstSamples;
    uint32_t sum = 0;
    for (uint8_t i = 0; i < n; ++i) {
      uint8_t b[6];
      if (!bus_.read(FifoData, b, 6)) {
        fail();
        return false;
      }
      sum += ((uint32_t(b[3]) << 16) | (uint32_t(b[4]) << 8) | b[5]) & 0x3FFFFu;   // LED2 = IR
    }
    if (tempAsked_) {
      uint8_t en = 0, ti = 0, tf = 0;
      // TEMP_EN clears itself when the conversion is done; a late one is simply asked again next burst.
      if (rd(TempConfig, en) && (en & 1u) == 0 && rd(TempInt, ti) && rd(TempFrac, tf)) {
        tempX16_ = int16_t(int16_t(int8_t(ti)) * 16 + (tf & 0x0F));
        tempValid_ = true;
        tempMs_ = nowMs;
      }
    }
    if (!w(ModeConfig, uint8_t(kShutdown | kModeSpo2))) {
      fail();
      return false;
    }
    ir_ = sum / n;
    phase_ = Phase::Idle;
    consecutive_ = 0;
    ++bursts_;
    return true;
  }

  void stop() {
    if (ok_) w(ModeConfig, uint8_t(kShutdown | kModeSpo2));
    phase_ = Phase::Idle;
  }

  bool ok() const { return ok_; }
  uint32_t ir() const { return ir_; }
  float irFraction() const { return float(ir_) / float(kFullScale); }
  bool tempValid() const { return tempValid_; }
  float tempC() const { return float(tempX16_) / 16.0f; }
  uint32_t tempMs() const { return tempMs_; }
  uint32_t bursts() const { return bursts_; }
  uint32_t failures() const { return failures_; }

 private:
  enum class Phase : uint8_t { Idle = 0, Awake };

  bool w(uint8_t r, uint8_t v) { return bus_.write(r, &v, 1); }
  bool rd(uint8_t r, uint8_t& v) { return bus_.read(r, &v, 1); }

  void fail() {
    ++failures_;
    if (++consecutive_ >= c_.maxFailures) ok_ = false;
    uint8_t v = uint8_t(kShutdown | kModeSpo2);
    bus_.write(ModeConfig, &v, 1);   // best effort: do not leave the LED pulsing
    phase_ = Phase::Idle;
  }

  Max30101Bus& bus_;
  Max30102WearConfig c_;
  Phase phase_ = Phase::Idle;
  bool ok_ = false, started_ = false, tempAsked_ = false, tempValid_ = false;
  uint8_t consecutive_ = 0;
  int16_t tempX16_ = 0;
  uint32_t ir_ = 0, nextMs_ = 0, wakeMs_ = 0, tempMs_ = 0, bursts_ = 0, failures_ = 0;
};

}  // namespace rehber::health
