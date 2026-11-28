#ifndef REHBER_V11_COMPACT_TARGET_NRFBOARDCONTROLLER_H
#define REHBER_V11_COMPACT_TARGET_NRFBOARDCONTROLLER_H
#include <cstddef>
#include <cstdint>
#include "NrfBoardPins.h"

namespace rehber_v11 {
enum class NrfRail { System, BeforeSwitch, Main };
// One application task owns this interface. No backend may cut either main
// power control on error. All faults return to the controller for isolation.
struct NrfBoardHal {
  virtual ~NrfBoardHal() = default;
  virtual uint32_t nowMs() const = 0;
  virtual bool output(uint8_t pin, bool high) = 0;
  virtual bool input(uint8_t pin, bool& high) = 0;
  virtual bool writeRegister(uint8_t address,uint8_t reg,uint8_t value) = 0;
  virtual bool readRegister(uint8_t address,uint8_t reg,uint8_t& value) = 0;
  virtual bool millivolts(NrfRail rail,uint16_t& value) = 0;
  // Optional health adapter: acknowledged switch OFF, even after an uncertain ON.
  // Default false prevents health acquisition on all existing board adapters.
  virtual bool vitalsLedOff() { return false; }
  // Full GPIO isolation, not merely LED_OFF. Unknown adapters fail closed.
  virtual bool vitalsIsolate() { return false; }
  virtual void vitalsInvalidate() {}
  virtual bool uartLow() = 0;
  virtual bool uartBegin() = 0;
};

class NrfExpander {
 public:
  static constexpr uint16_t outputs=0x4fff, safeLatch=0x0008;
  explicit NrfExpander(NrfBoardHal& io):io_(io){}
  bool reset(bool asserted) {
    ready_=false;latch_=safeLatch;
    return io_.output(pins::IOX_RESET_N,!asserted);
  }
  bool configure() {
    ready_=false;
    // PCAL6416A Rev7.1, tables6/9..29. Confirm reset inputs before
    // changing any output. IRQ is polled/masked; external safety pulls remain.
    if (!expect(6,255)||!expect(7,255)||!expect(2,255)||!expect(3,255)||
        !expect(4,0)||!expect(5,0)||!auditAgile()) return hold();
    if (!writeVerify(2,uint8_t(latch_))||!writeVerify(3,uint8_t(latch_>>8))||
        !writeVerify(4,0)||!writeVerify(5,0)) return hold();
    // Output configuration (4Fh) must precede directions (06h/07h).
    // Explicitly write/verify static Agile controls even at their reset values.
    for (const auto& control:agile_)
      if (!writeVerify(control.reg,control.value)) return hold();
    if (!writeVerify(6,uint8_t(~outputs))||
        !writeVerify(7,uint8_t(uint16_t(~outputs)>>8))) return hold();
    ready_=true;return true;
  }
  bool set(uint8_t bit,bool high) {
    if (!ready_||bit>=16||!(outputs&(uint16_t(1)<<bit))||
        (high&&(pins::iox::UNUSED_OUTPUT_LOW_MASK&(uint16_t(1)<<bit)))) return false;
    if (!audit()) return false;
    const uint16_t mask=uint16_t(1)<<bit;
    const uint16_t next=high?uint16_t(latch_|mask):uint16_t(latch_&~mask);
    if (!writeVerify(bit<8?2:3,uint8_t(next>>(bit<8?0:8)))) return hold();
    latch_=next;return true;
  }
  bool inputs(uint16_t& value) {
    uint8_t lo=0,hi=0;
    if (!ready_||!audit()) return false;
    if (!io_.readRegister(pins::iox::ADDRESS,0,lo)||!io_.readRegister(pins::iox::ADDRESS,1,hi)) return hold();
    value=uint16_t(((uint16_t(hi)<<8)|lo)&uint16_t(~outputs));return true;
  }
  bool ready() const {return ready_;}
  uint16_t outputLatch() const {return latch_;}
 private:
  NrfBoardHal& io_;uint16_t latch_=safeLatch;bool ready_=false;
  bool hold() {ready_=false;io_.output(pins::IOX_RESET_N,false);return false;}
  bool expect(uint8_t reg,uint8_t value) {
    uint8_t got=0;return io_.readRegister(pins::iox::ADDRESS,reg,got)&&got==value;
  }
  bool writeVerify(uint8_t reg,uint8_t value) {
    return io_.writeRegister(pins::iox::ADDRESS,reg,value)&&expect(reg,value);
  }
  struct AgileControl {uint8_t reg,value;};
  inline static constexpr AgileControl agile_[]={
    {0x40,255},{0x41,255},{0x42,255},{0x43,255}, // drive: reset strength
    {0x44,0},{0x45,0}, // live inputs, no latch
    {0x46,0},{0x47,0}, // internal pulls disabled
    {0x48,255},{0x49,255}, // default pull selection (disabled)
    {0x4a,255},{0x4b,255}, // all IRQs masked; inputs polled
    {0x4f,0} // push-pull on both ports
  };
  bool auditAgile() {
    for (const auto& control:agile_) if (!expect(control.reg,control.value)) return false;
    return true;
  }
  bool audit() {
    if (expect(2,uint8_t(latch_))&&expect(3,uint8_t(latch_>>8))&&expect(4,0)&&expect(5,0)&&
        expect(6,uint8_t(~outputs))&&expect(7,uint8_t(uint16_t(~outputs)>>8))&&auditAgile()) return true;
    return hold();
  }
};

enum class NrfBoardState { Uninitialized, ResetWait, ReleaseWait, Disarming,
  Discharging, Off, BuckWait, PreRise, AuxiliaryReady, MainRise, MainDelay, GpioRise, Ready, Programming, Fault, Held };
enum class NrfStartMode { Serial, Programming };
enum class NrfBoardFault { None, Bus, Supply, Sense, UnexpectedGpio,
  StartupTimeout, GpioStuck, DischargeTimeout, Uart, ServiceGap };
struct NrfBoardSupply {uint16_t system=0,pre=0,main=0;bool mainPg=false,gpioPg=false;uint32_t sampledAt=0;};

// Real board bring-up policy. All phase times are taken AFTER acknowledged I/O.
// PG is a switch-gate indication, not proof that VDD_GPIO has discharged.
// Timing thresholds are prototype guards; external reset/brownout is unqualified.
class NrfBoardController {
 public:
  explicit NrfBoardController(NrfBoardHal& io):io_(io),iox_(io){}
  NrfBoardState state() const {return state_;}
  NrfBoardFault fault() const {return fault_;}
  bool ready() const {return state_==NrfBoardState::Ready;}
  bool programming() const {return state_==NrfBoardState::Programming;}
  const NrfBoardSupply& supply() const {return supply_;}
  static constexpr uint16_t peripheralMask=0x005f;
  bool peripheralsSafe() const {
    return iox_.ready()&&(iox_.outputLatch()&peripheralMask)==NrfExpander::safeLatch;
  }
  bool vitalsLeaseActive() const {return vitalsLease_;}
  bool vitalsPreReady() const {
    return vitalsLease_ && (state_==NrfBoardState::AuxiliaryReady||ready()) &&
      uint32_t(io_.nowMs()-supply_.sampledAt)<=25 && supply_.pre>=3650 && supply_.pre<=3950;
  }
  // PRE lease is not permission to emit optical pulses. Exact LED profile,
  // sensor driver, radio load/current budget and physical qualification remain required.
  bool vitalsAcquire() {
    if(vitalsLease_||cameraLease_||(!ready()&&state_!=NrfBoardState::Off)||!peripheralsSafe())return false;
    io_.vitalsInvalidate();
    if(!io_.vitalsIsolate())return false;
    if(ready()) {
      if(!sample(true)||!verifyBuck())return fail(NrfBoardFault::Sense);
      uint8_t status=0;
      if(!io_.readRegister(0x75,2,status))return fail(NrfBoardFault::Bus);
      if((status&3)||supply_.pre<3650||supply_.pre>3950||supply_.system<3300||
         supply_.main<3600||supply_.main>supply_.pre+100||!supply_.mainPg||!supply_.gpioPg)return fail(NrfBoardFault::Supply);
      vitalsLease_=true;return true;
    }
    if(!peripheralHealthy())return false;
    vitalsLease_=true;auxiliaryStart_=true;
    if(!io_.output(pins::NRF_MAIN_REQ,false)||!io_.output(pins::NRF_BUCK_EN,true))return fail(NrfBoardFault::Bus);
    phase(NrfBoardState::BuckWait);return true;
  }
  bool vitalsRelease() {
    if(!vitalsLease_)return false;
    const bool auxiliary=state_==NrfBoardState::AuxiliaryReady||auxiliaryStart_;
    if(!isolateVitals())return hold(NrfBoardFault::Bus);
    auxiliaryStart_=false;
    if(auxiliary)return disarm();
    return true; // Modem still owns PRE; its normal stop is separate.
  }
  bool cameraLeaseActive() const {return cameraLease_;}
  bool cameraAcquire() {
    if(state_!=NrfBoardState::Off||cameraLease_||vitalsLease_||!peripheralsSafe()||!peripheralHealthy())return false;
    cameraLease_=true;return true;
  }
  bool cameraRelease() {
    if(state_!=NrfBoardState::Off||!cameraLease_)return false;
    if(!peripheralHealthy()||!peripheralsSafe())return hold(NrfBoardFault::Bus);
    cameraLease_=false;return true;
  }
  bool peripheralHealthy() {
    if(state_!=NrfBoardState::Off)return false;
    if(!sample(false))return hold(NrfBoardFault::Sense);
    if(supply_.gpioPg||supply_.mainPg||supply_.main>300)return hold(NrfBoardFault::Supply);
    return true;
  }
  bool peripheralOutput(uint8_t bit,bool high) {
    if(bit>=16||!(peripheralMask&(uint16_t(1)<<bit))||state_!=NrfBoardState::Off)return false;
    if((bit<5&&!cameraLease_)||(bit==6&&high&&cameraLease_))return false;
    const uint16_t current=iox_.outputLatch();
    if((bit==6&&high&&(current&0x1f)!=8)||(bit<5&&(current&0x40)))return false;
    if(!peripheralHealthy())return false;
    if(!iox_.set(bit,high))return hold(NrfBoardFault::Bus);
    return true;
  }
  void peripheralFault(){hold(NrfBoardFault::Bus);}
  bool begin() {
    if (state_!=NrfBoardState::Uninitialized&&state_!=NrfBoardState::Fault&&state_!=NrfBoardState::Held) return false;
    if(!isolateVitals())return hold(NrfBoardFault::Bus);
    fault_=NrfBoardFault::None;cameraLease_=false;auxiliaryStart_=false;preRetained_=false;
    const bool reset=iox_.reset(true),uart=io_.uartLow();
    if (!(reset&&uart)) return hold(NrfBoardFault::Bus);
    phase(NrfBoardState::ResetWait);return true;
  }
  bool start(NrfStartMode mode=NrfStartMode::Serial) {
    if(state_==NrfBoardState::AuxiliaryReady) {
      if(mode==NrfStartMode::Programming)return false; // unqualified mixed programming/health load
      if(!vitalsLease_||!sample(true)||!verifyBuck())return fail(NrfBoardFault::Sense);
      if(supply_.pre<3650||supply_.pre>3950||supply_.system<3300||supply_.main>300||supply_.mainPg||supply_.gpioPg)return fail(NrfBoardFault::Supply);
      if(!io_.output(pins::NRF_MAIN_REQ,true))return fail(NrfBoardFault::Bus);
      auxiliaryStart_=false;mode_=mode;phase(NrfBoardState::MainRise);return true;
    }
    if (state_!=NrfBoardState::Off||cameraLease_||!peripheralsSafe()) return false;
    if (!sample(false)) return fail(NrfBoardFault::Sense);
    if (supply_.gpioPg||supply_.mainPg||supply_.main>300) return fail(NrfBoardFault::Supply);
    if (!io_.output(pins::NRF_MAIN_REQ,false)||!io_.output(pins::NRF_BUCK_EN,true)) return fail(NrfBoardFault::Bus);
    mode_=mode;auxiliaryStart_=false;
    phase(NrfBoardState::BuckWait);return true;
  }
  bool stop() {
    if(state_==NrfBoardState::Uninitialized||state_==NrfBoardState::Held)return false;
    if(vitalsLease_&&(state_==NrfBoardState::AuxiliaryReady||auxiliaryStart_))return true;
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
      if (!io_.output(pins::NRF_MAIN_REQ,false)||(!vitalsLease_&&!io_.output(pins::NRF_BUCK_EN,false))) {hold(NrfBoardFault::Bus);return;}
      preRetained_=vitalsLease_;phase(NrfBoardState::Discharging);return;
    }
    if (state_==NrfBoardState::Discharging) {
      // Last health release may arrive after the modem switch was cut.
      if(preRetained_&&!vitalsLease_) {
        if(!io_.output(pins::NRF_BUCK_EN,false)) {hold(NrfBoardFault::Bus);return;}
        preRetained_=false;
      }
      if (!sample(vitalsLease_)) {hold(NrfBoardFault::Sense);return;}
      if(vitalsLease_&&(!verifyBuck()||supply_.pre<3650||supply_.pre>3950||supply_.system<3300)) {hold(NrfBoardFault::Supply);return;}
      if (supply_.gpioPg) {hold(NrfBoardFault::UnexpectedGpio);return;}
      if (!supply_.mainPg&&supply_.main<=300) {
        phase(fault_!=NrfBoardFault::None?NrfBoardState::Fault:vitalsLease_?NrfBoardState::AuxiliaryReady:NrfBoardState::Off);return;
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
    } else if ((ready()||programming()||state_==NrfBoardState::AuxiliaryReady)&&uint32_t(now-lastSense_)<20) return;
    if (!sample(true)) {fail(NrfBoardFault::Sense);return;}
    lastSense_=io_.nowMs();
    if (supply_.system<3300||supply_.pre>3950||supply_.main>3950) {fail(NrfBoardFault::Supply);return;}
    if (state_!=NrfBoardState::GpioRise&&!ready()&&!programming()&&supply_.gpioPg) {fail(NrfBoardFault::UnexpectedGpio);return;}
    uint8_t status=0;
    if (!io_.readRegister(0x75,2,status)||!verifyBuck()) {fail(NrfBoardFault::Bus);return;}
    if (status&2) {fail(NrfBoardFault::Supply);return;}
    bool good=!(status&1)&&supply_.pre>=3650;
    if (state_!=NrfBoardState::PreRise&&state_!=NrfBoardState::AuxiliaryReady) good=good&&supply_.main>=3600&&supply_.main<=supply_.pre+100&&supply_.mainPg;
    if (state_==NrfBoardState::PreRise||state_==NrfBoardState::MainRise) {
      stable_=good?uint8_t(stable_+1):0;
      if (stable_<2) return;
      stable_=0;
      if (state_==NrfBoardState::PreRise) {
        if(auxiliaryStart_&&vitalsLease_) {auxiliaryStart_=false;phase(NrfBoardState::AuxiliaryReady);return;}
        if (!io_.output(pins::NRF_MAIN_REQ,true)) {fail(NrfBoardFault::Bus);return;}
        phase(NrfBoardState::MainRise);
      } else phase(NrfBoardState::MainDelay);
      return;
    }
    if (!good) {fail(NrfBoardFault::Supply);return;}
    if(state_==NrfBoardState::AuxiliaryReady) {
      if(!vitalsLease_||supply_.main>300||supply_.mainPg)fail(NrfBoardFault::Supply);
      return;
    }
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
  NrfBoardHal& io_;NrfExpander iox_;bool cameraLease_=false,vitalsLease_=false,auxiliaryStart_=false,preRetained_=false;
  NrfBoardState state_=NrfBoardState::Uninitialized;NrfBoardFault fault_=NrfBoardFault::None;
  NrfStartMode mode_=NrfStartMode::Serial;
  NrfBoardSupply supply_;uint32_t phaseAt_=0,lastPoll_=0,lastSense_=0;uint8_t stable_=0;
  uint32_t age() const {return io_.nowMs()-phaseAt_;}
  void phase(NrfBoardState s) {state_=s;phaseAt_=lastPoll_=io_.nowMs();}
  bool isolateVitals() {
    if(!vitalsLease_)return true;
    io_.vitalsInvalidate();
    if(!io_.vitalsIsolate())return false;
    vitalsLease_=false;auxiliaryStart_=false;return true;
  }
  bool hold(NrfBoardFault f) {
    isolateVitals(); // Best effort; if OFF is uncertain, keep lease and never cut PRE here.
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
    if(!isolateVitals())return hold(f);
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

#endif // REHBER_V11_COMPACT_TARGET_NRFBOARDCONTROLLER_H
