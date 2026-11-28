#pragma once
#include <cstdint>
#include "ModemPower.h"
#include "ControlExpander.h"
#include "BoardPins.h"
namespace rehber_v10 {
// Platform calls must be bounded. configureIdle() must configure UART0 115200
// 8N1, no RTS/CTS, TX idle HIGH, flush ROM/old RX bytes, and return only after
// UART TX is idle. It must not transmit AT commands. Single task owns drivers.
struct ModemUartSetup {
  virtual ~ModemUartSetup() = default;
  virtual bool configureIdle() = 0;
  virtual void stop() = 0;
};
enum class ModemState { Off, RailStart, RailSettle, KeyOn, BootWait, AtProbeAllowed, KeyOff, ShutdownWait, Fault };
enum class ModemFault { None, Control, Supply, Uart, PollLate, StartTimeout, StatusLost, ShutdownTimeout, Aborted };
class ModemLifecycle {
 public:
  ModemLifecycle(ModemPower &power,ControlExpander &control,ModemUartSetup &uart)
      : power_(power),control_(control),uart_(uart) {}
  bool begin(uint32_t now) {
    if (state_!=ModemState::Off && state_!=ModemState::Fault) return false;
    // Isolate before changing supplies or configuring UART0 (ROM log port).
    if (!out(pins::iox::MODEM_IO_EN,false) || !out(pins::iox::MODEM_KEY_CMD,false) ||
        !out(pins::iox::MODEM_RESET_CMD,false)) { fail(ModemFault::Control); return false; }
    power_.stop();uart_.stop();
    if (!uart_.configureIdle()) { fail(ModemFault::Uart); return false; }
    power_.begin(now);supplyFault_=PowerFault::None;state_=ModemState::RailStart;fault_=ModemFault::None;
    at_=last_=sampleAt_=now;good_=0;return true;
  }
  // Hardware PWRKEY normal shutdown; keep UART/status translation enabled
  // until STATUS has fallen. Caller must stop sending data before this call.
  bool shutdown(uint32_t now) {
    if (state_!=ModemState::AtProbeAllowed) return false;
    if (!out(pins::iox::MODEM_KEY_CMD,true)) { fail(ModemFault::Control); return false; }
    state_=ModemState::KeyOff;at_=now;return true;
  }
  // Explicit emergency abort; does NOT claim normal radio/storage shutdown.
  void abort() { fail(ModemFault::Aborted); }
  void poll(uint32_t now) {
    if (state_==ModemState::Off || state_==ModemState::Fault) return;
    if (uint32_t(now-last_)>100) { fail(ModemFault::PollLate); return; }
    last_=now;control_.poll(now);power_.poll(now);
    if (!control_.ready()) { fail(ModemFault::Control); return; }
    if (power_.state()==PowerState::Fault || power_.state()==PowerState::Off) { fail(ModemFault::Supply); return; }
    switch(state_) {
      case ModemState::RailStart:
        if (power_.ready()) {state_=ModemState::RailSettle;at_=now;}
        break;
      case ModemState::RailSettle:
        if (uint32_t(now-at_)>=30) {
          if (!out(pins::iox::MODEM_KEY_CMD,true)) {fail(ModemFault::Control);return;}
          state_=ModemState::KeyOn;at_=now;
        }
        break;
      case ModemState::KeyOn:
        if (uint32_t(now-at_)>=500) {
          if (!out(pins::iox::MODEM_KEY_CMD,false) || !out(pins::iox::MODEM_IO_EN,true)) {fail(ModemFault::Control);return;}
          state_=ModemState::BootWait;at_=sampleAt_=now;good_=0;
        }
        break;
      case ModemState::BootWait:
        // Fig12 shows UART active after ~10s. Wait at least10s AFTER release;
        // STATUS alone does not prove AT readiness, registration or internet.
        if (uint32_t(now-at_)>=30000) {fail(ModemFault::StartTimeout);return;}
        if (uint32_t(now-at_)>=10000 && uint32_t(now-sampleAt_)>=20) {
          sampleAt_=now;bool high=false;if (!status(high)) return;
          good_=high?uint8_t(good_+1):0;
          if (good_>=2) {state_=ModemState::AtProbeAllowed;sampleAt_=now;}
        }
        break;
      case ModemState::AtProbeAllowed:
        if (uint32_t(now-sampleAt_)>=50) {
          sampleAt_=now;bool high=false;if (!status(high)) return;
          if (!high) fail(ModemFault::StatusLost);
        }
        break;
      case ModemState::KeyOff:
        if (uint32_t(now-at_)>=650) {
          if (!out(pins::iox::MODEM_KEY_CMD,false)) {fail(ModemFault::Control);return;}
          state_=ModemState::ShutdownWait;at_=sampleAt_=now;good_=0;
        }
        break;
      case ModemState::ShutdownWait:
        if (uint32_t(now-at_)>=30000) {fail(ModemFault::ShutdownTimeout);return;}
        if (uint32_t(now-at_)>=2000 && uint32_t(now-sampleAt_)>=20) {
          sampleAt_=now;bool high=true;if (!status(high)) return;
          good_=high?0:uint8_t(good_+1);
          if (good_>=2) {
            if (!out(pins::iox::MODEM_IO_EN,false)) {fail(ModemFault::Control);return;}
            uart_.stop();power_.stop();state_=ModemState::Off;
          }
        }
        break;
      default:break;
    }
  }
  bool atProbeAllowed() const { return state_==ModemState::AtProbeAllowed; }
  ModemState state() const {return state_;}
  ModemFault fault() const {return fault_;}
  PowerFault supplyFault() const {return supplyFault_;}
 private:
  bool out(uint8_t bit,bool value) {return control_.setOutput(bit,value);}
  bool status(bool &high) {
    uint16_t inputs=0;
    if (!control_.readInputs(inputs)) {fail(ModemFault::Control);return false;}
    high=(inputs&(uint16_t(1)<<pins::iox::MODEM_STATUS_3V3))!=0;return true;
  }
  void fail(ModemFault why) {
    // Expander reset remains available when the shared I2C bus is stuck. It
    // also shuts down camera/GNSS/audio: application recovery must handle all.
    if(power_.state()==PowerState::Fault)supplyFault_=power_.fault();
    const bool isolated=out(pins::iox::MODEM_IO_EN,false);
    const bool keyReleased=out(pins::iox::MODEM_KEY_CMD,false);
    const bool resetReleased=out(pins::iox::MODEM_RESET_CMD,false);
    if (!isolated || !keyReleased || !resetReleased || why==ModemFault::Control) control_.stop();
    uart_.stop();power_.stop();state_=ModemState::Fault;fault_=why;
  }
  ModemPower &power_;ControlExpander &control_;ModemUartSetup &uart_;
  PowerFault supplyFault_=PowerFault::None;
  ModemState state_=ModemState::Off;ModemFault fault_=ModemFault::None;
  uint32_t at_=0,last_=0,sampleAt_=0;uint8_t good_=0;
};
}
