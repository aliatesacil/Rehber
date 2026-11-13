#pragma once
#include <cstdint>

namespace rehber_v10 {
// TI TCA9539 SCPS202C sections 6.7, 8.3.2, 8.6. A0=A1=0 -> 0x74.
// All bus calls must be bounded. resetAsserted(true) must work without I2C.
// This is a low-level driver, NOT a camera/modem power-sequence implementation.
struct ExpanderIo {
  virtual ~ExpanderIo() = default;
  virtual void resetAsserted(bool asserted) = 0;
  virtual bool writeRegister(uint8_t address, uint8_t reg, uint8_t value) = 0;
  virtual bool readRegister(uint8_t address, uint8_t reg, uint8_t &value) = 0;
};
enum class ExpanderState { Off, ResetWait, ReleaseWait, Ready, Fault };
enum class ExpanderFault { None, Bus, RegisterMismatch, InvalidOutput };

class ControlExpander {
 public:
  static constexpr uint8_t address = 0x74;
  static constexpr uint16_t outputs = 0x0bff, safeLatch = 0x0008;
  explicit ControlExpander(ExpanderIo &io) : io_(io) {}

  void begin(uint32_t now) {
    io_.resetAsserted(true);
    state_ = ExpanderState::ResetWait;
    fault_ = ExpanderFault::None;
    latch_ = safeLatch;
    at_ = now;
  }
  void stop() {
    io_.resetAsserted(true);
    state_ = ExpanderState::Off;
    fault_ = ExpanderFault::None;
  }
  void poll(uint32_t now) {
    if (state_ == ExpanderState::ResetWait && uint32_t(now-at_) >= 2) {
      io_.resetAsserted(false);
      state_ = ExpanderState::ReleaseWait;
      at_ = now;
    } else if (state_ == ExpanderState::ReleaseWait && uint32_t(now-at_) >= 2) {
      // Check reset state before changing anything. Inputs stay inputs until
      // both output latches and both polarity registers are written/verified.
      if (!expect(6, 0xff) || !expect(7, 0xff)) return;
      if (!writeVerify(2, uint8_t(latch_)) || !writeVerify(3, uint8_t(latch_ >> 8)) ||
          !writeVerify(4, 0) || !writeVerify(5, 0) ||
          !writeVerify(6, uint8_t(~outputs)) ||
          !writeVerify(7, uint8_t(uint16_t(~outputs) >> 8))) return;
      state_ = ExpanderState::Ready;
      lastAudit_ = now;
    } else if (ready() && uint32_t(now-lastAudit_) >= 50) {
      lastAudit_ = now;
      audit();
    }
  }
  // bit indices are P00..P07=0..7 and P10..P17=8..15.
  bool setOutput(uint8_t bit, bool high) {
    if (!ready()) return false;
    if (bit >= 16 || !(outputs & (uint16_t(1u) << bit))) {
      fail(ExpanderFault::InvalidOutput); return false;
    }
    if (!audit()) return false;
    const uint16_t mask = uint16_t(1u) << bit;
    const uint16_t next = high ? uint16_t(latch_ | mask) : uint16_t(latch_ & ~mask);
    const uint8_t reg = bit < 8 ? 2 : 3;
    if (!writeVerify(reg, uint8_t(next >> (bit < 8 ? 0 : 8)))) return false;
    latch_ = next;
    return true;
  }
  // Returns only the five input bits. No cached/stale success after a bus fault.
  bool readInputs(uint16_t &value) {
    if (!ready() || !audit()) return false;
    uint8_t lo = 0, hi = 0;
    if (!read(0, lo) || !read(1, hi)) return false;
    value = uint16_t((uint16_t(hi) << 8 | lo) & uint16_t(~outputs));
    return true;
  }
  bool ready() const { return state_ == ExpanderState::Ready; }
  ExpanderState state() const { return state_; }
  ExpanderFault fault() const { return fault_; }

 private:
  bool read(uint8_t reg, uint8_t &value) {
    if (!io_.readRegister(address, reg, value)) { fail(ExpanderFault::Bus); return false; }
    return true;
  }
  bool expect(uint8_t reg, uint8_t wanted) {
    uint8_t value = 0;
    if (!read(reg, value)) return false;
    if (value != wanted) { fail(ExpanderFault::RegisterMismatch); return false; }
    return true;
  }
  bool writeVerify(uint8_t reg, uint8_t value) {
    if (!io_.writeRegister(address, reg, value)) { fail(ExpanderFault::Bus); return false; }
    return expect(reg, value);
  }
  bool audit() {
    return expect(2, uint8_t(latch_)) && expect(3, uint8_t(latch_ >> 8)) &&
           expect(4, 0) && expect(5, 0) &&
           expect(6, uint8_t(~outputs)) && expect(7, uint8_t(uint16_t(~outputs) >> 8));
  }
  void fail(ExpanderFault fault) {
    io_.resetAsserted(true);  // Reset works even if the shared I2C bus is stuck.
    state_ = ExpanderState::Fault;
    fault_ = fault;
  }
  ExpanderIo &io_;
  ExpanderState state_ = ExpanderState::Off;
  ExpanderFault fault_ = ExpanderFault::None;
  uint16_t latch_ = safeLatch;
  uint32_t at_ = 0, lastAudit_ = 0;
};
}
