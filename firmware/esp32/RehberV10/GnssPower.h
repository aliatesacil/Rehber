#pragma once
#include <cstdint>
#include "ControlExpander.h"
#include "BoardPins.h"
namespace rehber_v10 {
struct GnssPowerIo {
  virtual ~GnssPowerIo() = default;
  virtual bool interfaceEnable(bool on) = 0;
  virtual bool receiverEnable(bool on) = 0;
  virtual bool switchReady(bool &ready) = 0;
  // Must assert the expander RESET physically, without depending on I2C.
  // This shuts down ALL expander-controlled domains, not just GNSS.
  virtual void emergencyReset() = 0;
};
class ExpanderGnssIo final : public GnssPowerIo {
 public:
  explicit ExpanderGnssIo(ControlExpander &expander) : expander_(expander) {}
  bool interfaceEnable(bool on) override { return expander_.setOutput(pins::iox::GNSS_IO_EN,on); }
  bool receiverEnable(bool on) override { return expander_.setOutput(pins::iox::GNSS_EN,on); }
  bool switchReady(bool &ready) override {
    uint16_t inputs=0;
    if (!expander_.readInputs(inputs)) return false;
    ready=(inputs & (uint16_t(1u)<<pins::iox::GNSS_PG))!=0;
    return true;
  }
  void emergencyReset() override { expander_.stop(); }
 private:
  ControlExpander &expander_;
};
enum class GnssPowerState { Off, Isolating, Starting, InterfaceReady, Fault };
enum class GnssPowerFault { None, Bus, StartTimeout, GateLost };
class GnssPower {
 public:
  explicit GnssPower(GnssPowerIo &io) : io_(io) {}
  void begin(uint32_t now) {
    // Reinitialization also disconnects UART before changing the supply.
    if (!io_.interfaceEnable(false) || !io_.receiverEnable(false)) { fail(GnssPowerFault::Bus); return; }
    fault_=GnssPowerFault::None;state_=GnssPowerState::Isolating;at_=last_=now;stable_=0;
  }
  void stop() {
    if (!io_.interfaceEnable(false) || !io_.receiverEnable(false)) { fail(GnssPowerFault::Bus); return; }
    state_=GnssPowerState::Off;fault_=GnssPowerFault::None;
  }
  void poll(uint32_t now) {
    if (state_==GnssPowerState::Off || state_==GnssPowerState::Fault) return;
    if (state_==GnssPowerState::Isolating) {
      if (uint32_t(now-at_)<2) return;
      if (!io_.receiverEnable(true)) { fail(GnssPowerFault::Bus); return; }
      state_=GnssPowerState::Starting;at_=last_=now;return;
    }
    const bool running=state_==GnssPowerState::InterfaceReady;
    if (!running && uint32_t(now-at_)>=200) { fail(GnssPowerFault::StartTimeout); return; }
    if (!running && uint32_t(now-at_)<20) return;
    if (uint32_t(now-last_)<(running?50u:5u)) return;
    last_=now;bool good=false;
    if (!io_.switchReady(good)) { fail(GnssPowerFault::Bus); return; }
    if (running) { if (!good) fail(GnssPowerFault::GateLost); return; }
    if (!good) { stable_=0;return; }
    if (++stable_<2) return;
    if (!io_.interfaceEnable(true)) { fail(GnssPowerFault::Bus); return; }
    state_=GnssPowerState::InterfaceReady;
  }
  // Only permission to begin UART receiver configuration. It does NOT prove
  // rail voltage, valid position, antenna performance or navigation safety.
  bool interfaceReady() const { return state_==GnssPowerState::InterfaceReady; }
  GnssPowerState state() const { return state_; }
  GnssPowerFault fault() const { return fault_; }
 private:
  void fail(GnssPowerFault fault) {
    // Try ordered local shutdown; an I2C failure requires physical reset of the
    // whole expander. The application must then recover every affected domain.
    bool a=io_.interfaceEnable(false);
    bool b=io_.receiverEnable(false);
    if (!a || !b || fault==GnssPowerFault::Bus) io_.emergencyReset();
    state_=GnssPowerState::Fault;fault_=fault;
  }
  GnssPowerIo &io_;
  GnssPowerState state_=GnssPowerState::Off;
  GnssPowerFault fault_=GnssPowerFault::None;
  uint32_t at_=0,last_=0;
  uint8_t stable_=0;
};
}
