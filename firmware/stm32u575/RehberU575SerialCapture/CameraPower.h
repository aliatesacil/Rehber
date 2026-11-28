#pragma once
#include <cstdint>
#include "CameraBoardProfile.h"

namespace rehber_v10 {
enum class CameraRail { Io, Core, Analog };
// Calls are synchronous, bounded and serialized with SCCB/capture ownership.
// quiesce() cancels capture/DMA, detaches XCLK and drives its MCU pin LOW.
// It must leave DVP pins as inputs and must be safe before clock initialization.
struct CameraSignals {
  virtual ~CameraSignals() = default;
  virtual bool quiesce() = 0;
  virtual bool startClock(uint32_t hz) = 0;
  // Same monotonic millisecond clock as begin/stop/poll arguments.
  virtual uint32_t nowMs() const = 0;
};
struct CameraPowerIo : CameraSignals {
  virtual bool rail(CameraRail which, bool on) = 0;
  virtual bool resetAsserted(bool asserted) = 0;
  virtual bool powerDown(bool asserted) = 0;
  // Checks expander state/registers, NOT camera rail voltage or sensor health.
  virtual bool healthy() = 0;
  // Physical expander reset, independent of I2C. Affects every shared domain.
  virtual void emergencyReset() = 0;
};
enum class CameraPowerState {
  Off, StopAnalog, StopCore, StopIo, StartIo, StartCore, StartAnalog,
  ClockSettling, PowerDownReleased, ResetReleased, InterfaceReady, Fault,
  ShutdownReset, ShutdownPowerDown, ShutdownFirstRail
};
enum class CameraPowerFault { None, Control, Signals, ServiceGap };
class CameraPower {
 public:
  // Board-specific provisional dwell values, not measured rail settling times.
  static constexpr uint32_t railWaitMs=5, coreDischargeMs=250, offWaitMs=250;
  static constexpr uint32_t clockWaitMs=10, resetWaitMs=CameraBoardProfile::resetWaitMs, clockHz=20000000;
  static constexpr uint32_t auditMs=20, maximumServiceGapMs=100;
  explicit CameraPower(CameraPowerIo &io) : io_(io) {}

  // Repeated start during operation/shutdown is rejected without side effects.
  // An accepted request first removes possibly retained power in reverse order.
  // After Fault, the application must recover the expander before calling begin.
  bool begin(uint32_t now) {
    if (state_!=CameraPowerState::Off && state_!=CameraPowerState::Fault) return false;
    restart_=true; fault_=CameraPowerFault::None;
    return startShutdown(now);
  }
  // Normal stop is asynchronous. Continue poll() until Off or Fault; Off at
  // construction alone does not establish physical rail state.
  void stop(uint32_t now) {
    restart_=false;
    if (state_==CameraPowerState::Fault || stopping() ||
        (state_==CameraPowerState::Off && shutdownComplete_)) return;
    startShutdown(now);
  }
  void poll(uint32_t now) {
    if (state_==CameraPowerState::Off || state_==CameraPowerState::Fault) return;
    if (uint32_t(now-lastPoll_)>maximumServiceGapMs) { fail(CameraPowerFault::ServiceGap); return; }
    lastPoll_=now;
    if (uint32_t(now-lastAudit_)>=auditMs&&!audited_) {
      if (!io_.healthy()) { fail(CameraPowerFault::Control); return; }
      now=io_.nowMs();
      lastAudit_=now;audited_=true;return;
    }
    audited_=false;
    const uint32_t elapsed=uint32_t(now-at_);
    switch (state_) {
      case CameraPowerState::ShutdownReset:
        if (!control(io_.resetAsserted(true))) return;
        transition(CameraPowerState::ShutdownPowerDown);return;
      case CameraPowerState::ShutdownPowerDown:
        if (!control(io_.powerDown(true))) return;
        transition(CameraPowerState::ShutdownFirstRail);return;
      case CameraPowerState::ShutdownFirstRail:
        if (!control(io_.rail(CameraBoardProfile::ov3660?CameraRail::Core:CameraRail::Analog,false))) return;
        transition(CameraBoardProfile::ov3660?CameraPowerState::StopCore:CameraPowerState::StopAnalog);return;
      case CameraPowerState::StopAnalog:
        if (elapsed<railWaitMs) return;
        if constexpr(CameraBoardProfile::ov3660) {
          if (!control(io_.rail(CameraRail::Io,false))) return;
          transition(CameraPowerState::StopIo);
        } else {
          if (!control(io_.rail(CameraRail::Core,false))) return;
          transition(CameraPowerState::StopCore);
        } return;
      case CameraPowerState::StopCore:
        if (elapsed<coreDischargeMs) return;
        if constexpr(CameraBoardProfile::ov3660) {
          if (!control(io_.rail(CameraRail::Analog,false))) return;
          transition(CameraPowerState::StopAnalog);
        } else {
          if (!control(io_.rail(CameraRail::Io,false))) return;
          transition(CameraPowerState::StopIo);
        } return;
      case CameraPowerState::StopIo:
        if (elapsed<offWaitMs) return;
        if (!restart_) { shutdownComplete_=true; transition(CameraPowerState::Off); return; }
        if (!control(io_.rail(CameraRail::Io,true))) return;
        transition(CameraPowerState::StartIo); return;
      case CameraPowerState::StartIo:
        if (elapsed<railWaitMs) return;
        if constexpr(CameraBoardProfile::ov3660) {
          if (!control(io_.rail(CameraRail::Analog,true))) return;
          transition(CameraPowerState::StartAnalog);
        } else {
          if (!control(io_.rail(CameraRail::Core,true))) return;
          transition(CameraPowerState::StartCore);
        } return;
      case CameraPowerState::StartCore:
        if (elapsed<railWaitMs) return;
        if constexpr(CameraBoardProfile::ov3660) {
          if (!io_.startClock(clockHz)) { fail(CameraPowerFault::Signals); return; }
          transition(CameraPowerState::ClockSettling);
        } else {
          if (!control(io_.rail(CameraRail::Analog,true))) return;
          transition(CameraPowerState::StartAnalog);
        } return;
      case CameraPowerState::StartAnalog:
        if (elapsed<railWaitMs) return;
        if constexpr(CameraBoardProfile::ov3660) {
          if (!control(io_.rail(CameraRail::Core,true))) return;
          transition(CameraPowerState::StartCore);
        } else {
          if (!io_.startClock(clockHz)) { fail(CameraPowerFault::Signals); return; }
          transition(CameraPowerState::ClockSettling);
        } return;
      case CameraPowerState::ClockSettling:
        if (elapsed<clockWaitMs) return;
        if (!control(io_.powerDown(false))) return;
        if constexpr(CameraBoardProfile::ov3660) {
          transition(CameraPowerState::PowerDownReleased); return;
        }
        if (!control(io_.resetAsserted(false))) return;
        transition(CameraPowerState::ResetReleased); return;
      case CameraPowerState::PowerDownReleased:
        if (elapsed<1) return;
        if (!control(io_.resetAsserted(false))) return;
        transition(CameraPowerState::ResetReleased); return;
      case CameraPowerState::ResetReleased:
        if (elapsed<resetWaitMs) return;
        transition(CameraPowerState::InterfaceReady); return;
      default: return;
    }
  }
  // Permission to identify/configure the sensor, NOT capture/OCR readiness.
  bool interfaceReady() const { return state_==CameraPowerState::InterfaceReady; }
  CameraPowerState state() const { return state_; }
  CameraPowerFault fault() const { return fault_; }
 private:
  bool stopping() const {
    return state_==CameraPowerState::StopAnalog || state_==CameraPowerState::StopCore || state_==CameraPowerState::StopIo || state_==CameraPowerState::ShutdownReset || state_==CameraPowerState::ShutdownPowerDown || state_==CameraPowerState::ShutdownFirstRail;
  }
  bool startShutdown(uint32_t now) {
    // Invalidate SCCB/capture permission before any physical action.
    shutdownComplete_=false;
    state_=CameraPowerState::ShutdownReset;lastPoll_=lastAudit_=now;audited_=false;
    if (!io_.quiesce()) { fail(CameraPowerFault::Signals); return false; }
    // Interface permission is already gone. Spread reverse shutdown across
    // polls: at most one acknowledged rail/reset action or audit per poll.
    at_=lastPoll_=lastAudit_=io_.nowMs();
    return true;
  }
  bool control(bool ok) { if (!ok) fail(CameraPowerFault::Control); return ok; }
  void transition(CameraPowerState state) { state_=state;at_=io_.nowMs(); }
  void fail(CameraPowerFault why) {
    state_=CameraPowerState::Fault;fault_=why;restart_=false;
    // Best effort clock/DMA stop, then hardware bias cuts all rails together.
    // No further I2C writes: the failure may be a stuck shared SCCB bus.
    io_.quiesce();io_.emergencyReset();
  }
  CameraPowerIo &io_;
  CameraPowerState state_=CameraPowerState::Off;
  CameraPowerFault fault_=CameraPowerFault::None;
  uint32_t at_=0,lastPoll_=0,lastAudit_=0;
  bool restart_=false;
  bool shutdownComplete_=false;
  bool audited_=false;
};
}
