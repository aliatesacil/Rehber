#pragma once
#include <cstdint>

namespace rehber_v10 {

// TI SLVSEK4C sections 8.3.6, 8.5.1 and 8.6; SLVSFT0A section 9.3.4.
// Platform adapters MUST bound I2C calls, return fresh calibrated rail voltages,
// initialize EN/CONNECT low before other GPIO setup, and initialize I2C with STOP.
// GPIO numbers and the ESP32 ADC adapter are not part of this portable driver.
enum class Rail { System, BeforeSwitch, Modem };
struct PowerIo {
  virtual ~PowerIo() = default;
  virtual void converterEnable(bool on) = 0;
  virtual void modemConnect(bool on) = 0;
  virtual bool writeRegister(uint8_t address, uint8_t reg, uint8_t value) = 0;
  virtual bool readRegister(uint8_t address, uint8_t reg, uint8_t &value) = 0;
  virtual bool railMillivolts(Rail rail, uint16_t &value) = 0;
  virtual bool switchPowerGood() = 0;
};

enum class PowerFault {
  None, Bus, RegisterMismatch, ChipIdentity, Thermal, LowSupply,
  VoltageHigh, Sense, StartupTimeout, PowerLost
};
enum class PowerState { Off, Isolating, InterfaceWait, RegulatorWait, SwitchWait, Ready, Fault };

class ModemPower {
 public:
  static constexpr uint8_t address = 0x75;
  static constexpr uint8_t controlReg = 0x01, statusReg = 0x02, idReg = 0x03;
  static constexpr uint8_t vout1Reg = 0x04, vout2Reg = 0x05;
  static constexpr uint8_t voltageCode = 0x50;  // 1.800V + 80*0.025V = 3.800V
  static constexpr uint8_t controlOn = 0x20;    // RANGE=0, ENABLE=1, power-save mode

  explicit ModemPower(PowerIo &io) : io_(io) {}

  // Explicit begin is required after a latched fault; poll never retries by itself.
  void begin(uint32_t now) {
    isolate();
    fault_ = PowerFault::None;
    state_ = PowerState::Isolating;
    phaseAt_ = lastPoll_ = now;
    stable_ = 0;
  }

  // Emergency power removal. A normal modem shutdown must first complete its AT
  // shutdown sequence in the application; no radio/storage shutdown is claimed here.
  void stop() {
    isolate();
    state_ = PowerState::Off;
    fault_ = PowerFault::None;
    stable_ = 0;
  }

  PowerState state() const { return state_; }
  PowerFault fault() const { return fault_; }
  bool ready() const { return state_ == PowerState::Ready; }

  // Non-blocking waits: call regularly from the application loop. Each I/O call
  // must have a platform timeout. Unsigned subtraction handles millis() wrap.
  void poll(uint32_t now) {
    if (state_ == PowerState::Off || state_ == PowerState::Fault) return;
    if (state_ == PowerState::Isolating) {
      if (elapsed(now, phaseAt_) < 2) return;
      io_.converterEnable(true);  // EN=0 disables the programming interface too.
      state_ = PowerState::InterfaceWait;
      phaseAt_ = now;
      return;
    }
    if (state_ == PowerState::InterfaceWait) {
      if (elapsed(now, phaseAt_) < 2) return;
      // ENABLE and VOUT registers survive EN-low while VIN remains >2.1V.
      // U3 stays OFF, so even an old/incorrect setting cannot power the modem.
      if (!configure()) return;
      state_ = PowerState::RegulatorWait;
      phaseAt_ = lastPoll_ = now;
      return;
    }
    const bool running = state_ == PowerState::Ready;
    if (!running && elapsed(now, phaseAt_) >= 100) {
      fail(PowerFault::StartupTimeout);
      return;
    }
    // 100nF / (47k || 47k) ADC filter needs settling after either rail ramp.
    if (!running && elapsed(now, phaseAt_) < 20) return;
    if (elapsed(now, lastPoll_) < (running ? 50u : 5u)) return;
    lastPoll_ = now;

    uint16_t sys = 0, pre = 0, post = 0;
    if (!sense(Rail::System, sys) || !sense(Rail::BeforeSwitch, pre)) return;
    if (sys < 3300) { fail(PowerFault::LowSupply); return; }
    if (pre > 3950) { fail(PowerFault::VoltageHigh); return; }
    uint8_t status = 0;
    if (!read(statusReg, status)) return;
    if (status & 0x02) { fail(PowerFault::Thermal); return; }
    // STATUS power-not-good is latched. During startup, read again on a later
    // poll; two consecutive good samples are required, not a single cleared bit.
    bool good = !(status & 0x01) && pre >= 3650;
    if (state_ != PowerState::RegulatorWait) {
      if (!sense(Rail::Modem, post)) return;
      if (post > 3950) { fail(PowerFault::VoltageHigh); return; }
      good = good && post >= 3600 && post <= pre + 100 && io_.switchPowerGood();
    }
    if (running) {
      if (!good) { fail(PowerFault::PowerLost); return; }
      verifyConfiguration();
      return;
    }
    stable_ = good ? static_cast<uint8_t>(stable_ + 1) : 0;
    if (stable_ < 2) return;
    if (!verifyConfiguration()) return;
    stable_ = 0;
    if (state_ == PowerState::RegulatorWait) {
      io_.modemConnect(true);
      state_ = PowerState::SwitchWait;
      phaseAt_ = lastPoll_ = now;
    } else {
      state_ = PowerState::Ready;
      lastPoll_ = now;
    }
  }

 private:
  PowerIo &io_;
  PowerState state_ = PowerState::Off;
  PowerFault fault_ = PowerFault::None;
  uint32_t phaseAt_ = 0, lastPoll_ = 0;
  uint8_t stable_ = 0;
  static uint32_t elapsed(uint32_t now, uint32_t then) { return now - then; }
  void isolate() {
    io_.modemConnect(false);   // Must precede regulator shutdown, even on bus errors.
    io_.converterEnable(false);
  }
  bool fail(PowerFault fault) {
    isolate();
    fault_ = fault;
    state_ = PowerState::Fault;
    stable_ = 0;
    return false;
  }
  bool read(uint8_t reg, uint8_t &value) {
    return io_.readRegister(address, reg, value) || fail(PowerFault::Bus);
  }
  bool write(uint8_t reg, uint8_t value) {
    return io_.writeRegister(address, reg, value) || fail(PowerFault::Bus);
  }
  bool expect(uint8_t reg, uint8_t expected) {
    uint8_t actual = 0;
    if (!read(reg, actual)) return false;
    return actual == expected || fail(PowerFault::RegisterMismatch);
  }
  bool sense(Rail rail, uint16_t &value) {
    return io_.railMillivolts(rail, value) || fail(PowerFault::Sense);
  }
  bool configure() {
    if (!write(controlReg, 0) || !expect(controlReg, 0)) return false;
    uint8_t id = 0;
    if (!read(idReg, id)) return false;
    // Qualify B silicon (minor revisions allowed); ID alone does not distinguish
    // TPS63810/11. The BOM specifically requires TPS63811YFFR.
    if ((id & 0xfc) != 0x04) return fail(PowerFault::ChipIdentity);
    if (!write(vout1Reg, voltageCode) || !write(vout2Reg, voltageCode) ||
        !expect(vout1Reg, voltageCode) || !expect(vout2Reg, voltageCode)) return false;
    return write(controlReg, controlOn) && expect(controlReg, controlOn);
  }
  bool verifyConfiguration() {
    return expect(controlReg, controlOn) && expect(vout1Reg, voltageCode) && expect(vout2Reg, voltageCode);
  }
};

}  // namespace rehber_v10
