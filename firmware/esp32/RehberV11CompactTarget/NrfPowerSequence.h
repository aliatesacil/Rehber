#ifndef REHBER_V11_COMPACT_TARGET_NRFPOWERSEQUENCE_H
#define REHBER_V11_COMPACT_TARGET_NRFPOWERSEQUENCE_H
#include <cstdint>

// EXPERIMENTAL adapter-independent policy for nrf9151-sequenced-review.
// NOT connected to the ESP32 application or Nordic firmware. PG reports gate
// state, not measured GPIO voltage. Timing and brownout behavior need bench
// qualification; this policy cannot impose order on an external power failure.
namespace rehber_v11 {

struct NrfSupplySample {
  uint32_t sampledAt = 0;
  uint16_t mainMillivolts = 0;
  bool mainPowerGood = false;
  bool gpioPowerGood = false;
};

struct NrfPowerIo {
  virtual ~NrfPowerIo() = default;
  // Calls must be bounded, acknowledged/read back, and idempotent. Return false
  // for uncertain writes. mainPower(false) must NEVER be called autonomously by
  // an existing ModemPower adapter: that bypasses this shutdown sequence.
  virtual bool hostTxRtsLow() = 0;
  virtual bool uartOutputEnable(bool) = 0;  // U905 OE
  virtual bool flowOutputEnable(bool) = 0;  // U906 OE
  virtual bool gpioRequest(bool) = 0;       // U902 MR
  virtual bool mainPower(bool) = 0;         // external3.8V supply+switch
  virtual bool readSupply(NrfSupplySample&) = 0;
  virtual bool prepareHostUart() = 0;       // configure while translators OFF
  // Direct MCU GPIO, independent of I2C. Resets shared IOX: camera/audio and
  // other IOX functions also stop. Fault recovery is an application decision.
  virtual void holdIoExpanderReset() = 0;
};

enum class NrfPowerState { Uninitialized, Off, MainRise, MainDelay, GpioRise,
                           Ready, Disarming, Fault, FaultHeld };
enum class NrfPowerFault { None, Bus, Sense, MainRail, EarlyGpio,
                           StartupTimeout, GpioStuckOn, MainOffUnconfirmed };

class NrfPowerSequence {
 public:
  explicit NrfPowerSequence(NrfPowerIo& io): io_(io) {}
  NrfPowerState state() const { return state_; }
  NrfPowerFault fault() const { return fault_; }
  bool ready() const { return state_ == NrfPowerState::Ready; }
  static constexpr uint32_t mainDelayMs = 6, minSupervisorMs = 12;
  // Prototype guard, NOT a datasheet maximum switch-off time guarantee.
  static constexpr uint32_t offGuardMs = 10, timeoutMs = 120, sampleAgeMs = 10;

  // Caller must first prepare IOX outputs LOW. Refuse initialization while live
  // or when isolation failed; caller must explicitly recover held IOX first.
  bool initialize(uint32_t now) {
    if (state_ != NrfPowerState::Uninitialized && state_ != NrfPowerState::Off &&
        state_ != NrfPowerState::Fault) return false;
    fault_ = NrfPowerFault::None;
    return disarm(now);
  }
  bool start(uint32_t now) {
    if (state_ != NrfPowerState::Off) return false;
    NrfSupplySample s;
    if (!sample(now,s)) return fail(NrfPowerFault::Sense,now);
    // Detect stale-high PG or still powered rail before requesting a new cycle.
    if (s.gpioPowerGood || s.mainPowerGood || s.mainMillivolts > 300)
      return fail(NrfPowerFault::MainOffUnconfirmed,now);
    if (!io_.mainPower(true)) return fail(NrfPowerFault::Bus,now);
    state_ = NrfPowerState::MainRise; phaseAt_ = now; return true;
  }
  bool stop(uint32_t now) {
    if (state_ == NrfPowerState::Off || state_ == NrfPowerState::Fault) return true;
    if (state_ == NrfPowerState::Disarming) return true;
    // Can be retried explicitly after a held fault and bus recovery.
    return disarm(now);
  }
  void poll(uint32_t now) {
    if (state_ == NrfPowerState::Uninitialized || state_ == NrfPowerState::Off ||
        state_ == NrfPowerState::Fault || state_ == NrfPowerState::FaultHeld) return;
    NrfSupplySample s;
    if (!sample(now,s)) {
      if (state_ == NrfPowerState::Disarming) { held(NrfPowerFault::Sense); return; }
      fail(NrfPowerFault::Sense,now); return;
    }
    if (state_ == NrfPowerState::Disarming) {
      if (s.gpioPowerGood) {
        if (elapsed(now,phaseAt_) >= timeoutMs) held(NrfPowerFault::GpioStuckOn);
        return; // Never cut main VDD while GPIO PG is still high.
      }
      if (elapsed(now,phaseAt_) < offGuardMs) return;
      // A cached LOW from before the isolation/settling interval is not an
      // acknowledgement of this shutdown, even when generally recent enough.
      if (elapsed(now,s.sampledAt) > elapsed(now,phaseAt_)-offGuardMs) return;
      if (!io_.mainPower(false)) { held(NrfPowerFault::Bus); return; }
      state_ = fault_ == NrfPowerFault::None ? NrfPowerState::Off : NrfPowerState::Fault;
      return;
    }
    if (state_ == NrfPowerState::MainRise) {
      if (s.gpioPowerGood) { fail(NrfPowerFault::EarlyGpio,now); return; }
      if (s.mainMillivolts > 3950) { fail(NrfPowerFault::MainRail,now); return; }
      if (mainGood(s)) { state_=NrfPowerState::MainDelay; phaseAt_=now; return; }
      if (elapsed(now,phaseAt_) >= timeoutMs) fail(NrfPowerFault::StartupTimeout,now);
      return;
    }
    if (!mainGood(s)) { fail(NrfPowerFault::MainRail,now); return; }
    if (state_ == NrfPowerState::MainDelay) {
      if (s.gpioPowerGood) { fail(NrfPowerFault::EarlyGpio,now); return; }
      if (elapsed(now,phaseAt_) < mainDelayMs) return;
      if (!io_.gpioRequest(true)) { fail(NrfPowerFault::Bus,now); return; }
      phaseAt_=now; state_=NrfPowerState::GpioRise; return;
    }
    if (state_ == NrfPowerState::GpioRise) {
      if (s.gpioPowerGood && elapsed(now,phaseAt_) < minSupervisorMs) {
        fail(NrfPowerFault::EarlyGpio,now); return;
      }
      if (s.gpioPowerGood) {
        if (!io_.prepareHostUart() || !io_.uartOutputEnable(true) || !io_.flowOutputEnable(true)) {
          fail(NrfPowerFault::Bus,now); return;
        }
        state_=NrfPowerState::Ready; return;
      }
      if (elapsed(now,phaseAt_) >= timeoutMs) fail(NrfPowerFault::StartupTimeout,now);
      return;
    }
    if (state_ == NrfPowerState::Ready && !s.gpioPowerGood) fail(NrfPowerFault::MainRail,now);
  }

 private:
  NrfPowerIo& io_;
  NrfPowerState state_ = NrfPowerState::Uninitialized;
  NrfPowerFault fault_ = NrfPowerFault::None;
  uint32_t phaseAt_ = 0;
  static uint32_t elapsed(uint32_t now,uint32_t then) { return now-then; }
  static bool mainGood(const NrfSupplySample& s) {
    return s.mainPowerGood && s.mainMillivolts >= 3600 && s.mainMillivolts <= 3950;
  }
  bool sample(uint32_t now,NrfSupplySample& s) {
    return io_.readSupply(s) && elapsed(now,s.sampledAt) <= sampleAgeMs;
  }
  void held(NrfPowerFault f) {
    if (fault_ == NrfPowerFault::None) fault_=f;
    io_.holdIoExpanderReset();
    state_=NrfPowerState::FaultHeld; // Keep commanded main supply state unchanged.
  }
  bool disarm(uint32_t now) {
    // Attempt ALL isolation commands even if an earlier I2C operation fails.
    const bool host=io_.hostTxRtsLow();
    const bool uart=io_.uartOutputEnable(false);
    const bool flow=io_.flowOutputEnable(false);
    const bool gpio=io_.gpioRequest(false);
    if (!(host && uart && flow && gpio)) { held(NrfPowerFault::Bus); return false; }
    state_=NrfPowerState::Disarming; phaseAt_=now; return true;
  }
  bool fail(NrfPowerFault f,uint32_t now) {
    if (fault_ == NrfPowerFault::None) fault_=f;
    disarm(now); return false;
  }
};
} // namespace rehber_v11

#endif // REHBER_V11_COMPACT_TARGET_NRFPOWERSEQUENCE_H
