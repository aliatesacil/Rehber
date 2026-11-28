#ifndef REHBER_V11_COMPACT_TARGET_NRFSYSTEMCONTROLLER_H
#define REHBER_V11_COMPACT_TARGET_NRFSYSTEMCONTROLLER_H
#include "NrfBoardController.h"
namespace rehber_v11 {
// Derived from the frozen radio controller; delta checked by the validation script.
class NrfSystemController {
 public:
  explicit NrfSystemController(NrfBoardHal& io):io_(io),iox_(io){}
  NrfBoardState state() const {return state_;}
  NrfBoardFault fault() const {return fault_;}
  bool ready() const {return state_==NrfBoardState::Ready;}
  bool programming() const {return state_==NrfBoardState::Programming;}
  const NrfBoardSupply& supply() const {return supply_;}
  // Single expander owner: camera bits0..4, audio bit6; no radio/unused writes.
  static constexpr uint16_t peripheralMask=0x005f;
  bool peripheralsSafe() const {return peripheralLatch_==NrfExpander::safeLatch;}
  bool peripheralHealthy() {
    if (state_!=NrfBoardState::Off) return false;
    if (!sample(false)) return hold(NrfBoardFault::Sense);
    if (supply_.gpioPg || supply_.mainPg || supply_.main>300) return hold(NrfBoardFault::Supply);
    return true;
  }
  bool peripheralOutput(uint8_t bit,bool high) {
    if (bit>=16 || !(peripheralMask&(uint16_t(1)<<bit)) || state_!=NrfBoardState::Off) return false;
    // Camera and amplifier may not overlap, even through an erroneous caller.
    if ((bit==6 && high && (peripheralLatch_&0x1f)!=8) ||
        (bit<5 && (peripheralLatch_&0x40))) return false;
    if (!peripheralHealthy()) return false;
    if (!iox_.set(bit,high)) return hold(NrfBoardFault::Bus);
    const uint16_t mask=uint16_t(1)<<bit;
    peripheralLatch_=high?uint16_t(peripheralLatch_|mask):uint16_t(peripheralLatch_&~mask);
    return true;
  }
  void peripheralFault() {hold(NrfBoardFault::Bus);}
  bool begin() {
    if (state_!=NrfBoardState::Uninitialized&&state_!=NrfBoardState::Fault&&state_!=NrfBoardState::Held) return false;
    fault_=NrfBoardFault::None;
    const bool reset=iox_.reset(true),uart=io_.uartLow();
    if (!(reset&&uart)) return hold(NrfBoardFault::Bus);
    peripheralLatch_=NrfExpander::safeLatch;
    phase(NrfBoardState::ResetWait);return true;
  }
  bool start(NrfStartMode mode=NrfStartMode::Serial) {
    if (state_!=NrfBoardState::Off || !peripheralsSafe()) return false;
    if (!sample(false)) return fail(NrfBoardFault::Sense);
    if (supply_.gpioPg||supply_.mainPg||supply_.main>300) return fail(NrfBoardFault::Supply);
    if (!io_.output(pins::NRF_MAIN_REQ,false)||!io_.output(pins::NRF_BUCK_EN,true)) return fail(NrfBoardFault::Bus);
    mode_=mode;
    phase(NrfBoardState::BuckWait);return true;
  }
  bool stop() {
    if (state_==NrfBoardState::Off||state_==NrfBoardState::Fault) return true;
    if (state_==NrfBoardState::Uninitialized||state_==NrfBoardState::Held) return false;
    if (state_==NrfBoardState::Disarming||state_==NrfBoardState::Discharging) return true;
    return disarm();
  }
  void poll() {
    if (state_==NrfBoardState::Uninitialized||state_==NrfBoardState::Off||state_==NrfBoardState::Fault||state_==NrfBoardState::Held) return;
    uint32_t now=io_.nowMs();
    if (uint32_t(now-lastPoll_)>250) {fail(NrfBoardFault::ServiceGap);return;}
    lastPoll_=now;
    if (state_==NrfBoardState::ResetWait) {
      if (age()<2) return;
      if (!iox_.reset(false)) {hold(NrfBoardFault::Bus);return;}
      phase(NrfBoardState::ReleaseWait);return;
    }
    if (state_==NrfBoardState::ReleaseWait) {
      if (age()<2) return;
      if (!iox_.configure()) {hold(NrfBoardFault::Bus);return;}
      disarm();return;
    }
    if (state_==NrfBoardState::Disarming) {
      uint16_t in=0;
      if (!iox_.inputs(in)) {hold(NrfBoardFault::Bus);return;}
      // Fresh register read must be taken after all off writes + settle guard.
      if (in&(1u<<pins::iox::NRF_GPIO_PG)) {
        if (age()>=120) hold(NrfBoardFault::GpioStuck);
        return;
      }
      if (uint32_t(now-phaseAt_)<10) return;
      // Once GPIO isolation is acknowledged, remove main switch, then buck.
      if (!io_.output(pins::NRF_MAIN_REQ,false)||!io_.output(pins::NRF_BUCK_EN,false)) {hold(NrfBoardFault::Bus);return;}
      phase(NrfBoardState::Discharging);return;
    }
    if (state_==NrfBoardState::Discharging) {
      if (!sample(false)) {hold(NrfBoardFault::Sense);return;}
      if (supply_.gpioPg) {hold(NrfBoardFault::UnexpectedGpio);return;}
      if (!supply_.mainPg&&supply_.main<=300) {
        phase(fault_==NrfBoardFault::None?NrfBoardState::Off:NrfBoardState::Fault);return;
      }
      if (age()>=500) hold(NrfBoardFault::DischargeTimeout);
      return;
    }
    if (state_==NrfBoardState::BuckWait) {
      if (age()<2) return;
      if (!configureBuck()) {fail(NrfBoardFault::Bus);return;}
      stable_=0;phase(NrfBoardState::PreRise);return;
    }
    if (state_==NrfBoardState::PreRise||state_==NrfBoardState::MainRise) {
      if (age()>=150) {fail(NrfBoardFault::StartupTimeout);return;}
      if (age()<20||uint32_t(now-lastSense_)<5) return;
    } else if ((ready()||programming())&&uint32_t(now-lastSense_)<20) return;
    if (!sample(true)) {fail(NrfBoardFault::Sense);return;}
    lastSense_=io_.nowMs();
    if (supply_.system<3300||supply_.pre>3950||supply_.main>3950) {fail(NrfBoardFault::Supply);return;}
    if (state_!=NrfBoardState::GpioRise&&!ready()&&!programming()&&supply_.gpioPg) {fail(NrfBoardFault::UnexpectedGpio);return;}
    uint8_t status=0;
    if (!io_.readRegister(0x75,2,status)||!verifyBuck()) {fail(NrfBoardFault::Bus);return;}
    if (status&2) {fail(NrfBoardFault::Supply);return;}
    bool good=!(status&1)&&supply_.pre>=3650;
    if (state_!=NrfBoardState::PreRise) good=good&&supply_.main>=3600&&supply_.main<=supply_.pre+100&&supply_.mainPg;
    if (state_==NrfBoardState::PreRise||state_==NrfBoardState::MainRise) {
      stable_=good?uint8_t(stable_+1):0;
      if (stable_<2) return;
      stable_=0;
      if (state_==NrfBoardState::PreRise) {
        if (!io_.output(pins::NRF_MAIN_REQ,true)) {fail(NrfBoardFault::Bus);return;}
        phase(NrfBoardState::MainRise);
      } else phase(NrfBoardState::MainDelay);
      return;
    }
    if (!good) {fail(NrfBoardFault::Supply);return;}
    if (state_==NrfBoardState::MainDelay) {
      if (age()<6) return;
      if (!iox_.set(pins::iox::NRF_GPIO_REQ,true)) {fail(NrfBoardFault::Bus);return;}
      phase(NrfBoardState::GpioRise);return;
    }
    if (state_==NrfBoardState::GpioRise) {
      if (supply_.gpioPg&&age()>=12) {
        // SWD power only: UART/flow translators stay isolated and host outputs
        // stay LOW. No modem response is needed to hold power for programming.
        if (mode_==NrfStartMode::Programming) {phase(NrfBoardState::Programming);return;}
        if (!io_.uartBegin()) {fail(NrfBoardFault::Uart);return;}
        if (!iox_.set(pins::iox::NRF_UART_OE,true)||!iox_.set(pins::iox::NRF_FLOW_OE,true)) {fail(NrfBoardFault::Bus);return;}
        phase(NrfBoardState::Ready);return;
      }
      if (age()>=120) fail(NrfBoardFault::StartupTimeout);
      return;
    }
    if ((ready()||programming())&&!supply_.gpioPg) fail(NrfBoardFault::Supply);
  }
 private:
  uint16_t peripheralLatch_=NrfExpander::safeLatch;
  NrfBoardHal& io_;NrfExpander iox_;
  NrfBoardState state_=NrfBoardState::Uninitialized;NrfBoardFault fault_=NrfBoardFault::None;
  NrfStartMode mode_=NrfStartMode::Serial;
  NrfBoardSupply supply_;uint32_t phaseAt_=0,lastPoll_=0,lastSense_=0;uint8_t stable_=0;
  uint32_t age() const {return io_.nowMs()-phaseAt_;}
  void phase(NrfBoardState s) {state_=s;phaseAt_=lastPoll_=io_.nowMs();}
  bool hold(NrfBoardFault f) {
    if (fault_==NrfBoardFault::None) fault_=f;
    // Always attempt both. Main controls are deliberately untouched here.
    io_.uartLow();iox_.reset(true);phase(NrfBoardState::Held);return false;
  }
  bool disarm() {
    const bool host=io_.uartLow();
    const bool uart=iox_.set(pins::iox::NRF_UART_OE,false);
    const bool flow=iox_.set(pins::iox::NRF_FLOW_OE,false);
    const bool gpio=iox_.set(pins::iox::NRF_GPIO_REQ,false);
    if (!(host&&uart&&flow&&gpio)) return hold(NrfBoardFault::Bus);
    phase(NrfBoardState::Disarming);return true;
  }
  bool fail(NrfBoardFault f) {
    if (fault_==NrfBoardFault::None) fault_=f;
    if (state_==NrfBoardState::ResetWait||state_==NrfBoardState::ReleaseWait||
        state_==NrfBoardState::Discharging||state_==NrfBoardState::Disarming) return hold(f);
    disarm();return false;
  }
  bool sample(bool all) {
    const uint32_t begin=io_.nowMs();NrfBoardSupply s;uint16_t in=0;
    if (!iox_.inputs(in)||!io_.millivolts(NrfRail::Main,s.main)||!io_.input(pins::NRF_MAIN_PG,s.mainPg)) return false;
    if (all&&(!io_.millivolts(NrfRail::System,s.system)||!io_.millivolts(NrfRail::BeforeSwitch,s.pre))) return false;
    s.gpioPg=(in&(1u<<pins::iox::NRF_GPIO_PG))!=0;s.sampledAt=io_.nowMs();
    if (uint32_t(s.sampledAt-begin)>25) return false; // prototype acquisition deadline
    supply_=s;return true;
  }
  bool expect(uint8_t r,uint8_t v) {uint8_t got=0;return io_.readRegister(0x75,r,got)&&got==v;}
  bool writeVerify(uint8_t r,uint8_t v) {return io_.writeRegister(0x75,r,v)&&expect(r,v);}
  bool configureBuck() {
    uint8_t id=0;
    return writeVerify(1,0)&&io_.readRegister(0x75,3,id)&&(id&0xfc)==4&&
           writeVerify(4,0x50)&&writeVerify(5,0x50)&&writeVerify(1,0x20);
  }
  bool verifyBuck() {return expect(1,0x20)&&expect(4,0x50)&&expect(5,0x50);}
};
} // namespace rehber_v11

#endif // REHBER_V11_COMPACT_TARGET_NRFSYSTEMCONTROLLER_H
