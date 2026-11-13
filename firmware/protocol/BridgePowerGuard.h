#pragma once
#include <cstdint>
namespace rehber::camera {
// Software policy for the WINDOW+MR proposal. NOT an independent hardware
// energy limiter, not a servo pinch stop. All budgets below are project choices.
struct PowerQualification {
 bool pins=false,analog=false,supplyProfile=false,scheduler=false,faultThermal=false;
 bool accepted()const{return pins&&analog&&supplyProfile&&scheduler&&faultThermal;}
};
struct BridgePowerSample {
 bool valid=false;uint32_t id=0,at=0;
 uint16_t hostMv=0,bridgeMv=0;
 bool ready=false,faultN=false,powerHigh=false,requestHigh=false,uartQuiet=false;
};
enum class PowerState:uint8_t { Dormant,Latched,Off,Rising,ReadyWait,Online };
enum class PowerFault:uint8_t { None,Initialized,Cancelled,Finished,Unqualified,Sample,Identity,Starved,Overvoltage,Pin,FaultPin,UnexpectedReady,Startup,ReadyLost,Voltage,Lifetime,Shutdown };
// IO contract, bounded and non-reentrant, foreground only:
// bool request(bool): actively drive supervisor MR, return write acknowledgement.
// bool quietUart(): abort/discard old TX/RX, disable UART TX and actively drive LOW.
// bool power(bool): drive TPS22950 ON; acknowledgement != observed voltage.
// void invalidateAcquisition(): cancel receiver and invalidate all source-owned
// staged/published references. A separately sealed immutable HOST-owned job
// must retain its own exclusive buffer lease; that owner is not implemented here.
// Driver must outlive this object. Samples describe coherent real pad+ADC reads,
// not output-latch register values. Qualification flags are caller assertions.
template<class IO> class BridgePowerGuard {
 IO& io_;PowerQualification qualification_{};PowerState state_=PowerState::Dormant;
 PowerFault fault_=PowerFault::None;BridgePowerSample last_{};
 bool have_=false,shutdownOK_=false,stable_=false,offStable_=false,seenPowerHigh_=false;
 uint32_t stableAt_=0,phaseAt_=0,onAt_=0,lastPoll_=0;unsigned stableCount_=0;
 static bool powered(PowerState s){return s==PowerState::Rising||s==PowerState::ReadyWait||s==PowerState::Online;}
 static bool fresh(const BridgePowerSample& s,uint32_t now){return s.valid&&uint32_t(now-s.at)<=5;}
 static bool hostGood(const BridgePowerSample& s){return s.hostMv>=3200&&s.hostMv<=3400;}
 static bool windowGood(const BridgePowerSample& s){return s.bridgeMv>=3210&&s.bridgeMv<=3400;}
 static bool offGood(const BridgePowerSample& s){return hostGood(s)&&s.bridgeMv<=50&&!s.powerHigh&&!s.requestHigh&&!s.ready&&s.faultN&&s.uartQuiet;}
 static bool same(const BridgePowerSample& a,const BridgePowerSample& b){
  return a.at==b.at&&a.valid==b.valid&&a.hostMv==b.hostMv&&a.bridgeMv==b.bridgeMv&&a.ready==b.ready&&a.faultN==b.faultN&&a.powerHigh==b.powerHigh&&a.requestHigh==b.requestHigh&&a.uartQuiet==b.uartQuiet;
 }
 void resetStable(){stable_=offStable_=false;stableCount_=0;}
 void down(){
  // Every action attempted even after an earlier callback failure. Never wait
  // for a remote ACK or complete UART packet before requesting OFF.
  bool mr=io_.request(false);bool quiet=io_.quietUart();bool p=io_.power(false);
  io_.invalidateAcquisition();shutdownOK_=mr&&quiet&&p;
 }
 void latch(PowerFault f){down();state_=PowerState::Latched;fault_=shutdownOK_?f:PowerFault::Shutdown;resetStable();}
 void offObserve(const BridgePowerSample& s,bool consecutive){
  if(!offGood(s)){resetStable();return;}
  if(!stable_||!consecutive){stable_=true;stableAt_=s.at;stableCount_=1;offStable_=false;return;}
  ++stableCount_;offStable_=stableCount_>=3&&uint32_t(s.at-stableAt_)>=20;
 }
 public:
 explicit BridgePowerGuard(IO& io):io_(io){}
 ~BridgePowerGuard(){if(state_!=PowerState::Dormant)down();}
 BridgePowerGuard(const BridgePowerGuard&)=delete;BridgePowerGuard& operator=(const BridgePowerGuard&)=delete;
 BridgePowerGuard(BridgePowerGuard&&)=delete;BridgePowerGuard& operator=(BridgePowerGuard&&)=delete;
 PowerState state()const{return state_;}PowerFault fault()const{return fault_;}
 bool shutdownAcknowledged()const{return shutdownOK_;}
 void qualify(const PowerQualification& q){qualification_=q;if(powered(state_)&&!q.accepted())latch(PowerFault::Unqualified);}
 void begin(uint32_t now){latch(PowerFault::Initialized);have_=false;lastPoll_=phaseAt_=now;}
 void cancel(){if(state_!=PowerState::Dormant)latch(PowerFault::Cancelled);}
 void finish(){if(state_!=PowerState::Dormant)latch(PowerFault::Finished);}
 void powerLost(){if(state_!=PowerState::Dormant)latch(PowerFault::Voltage);}
 void retryShutdown(){if(state_==PowerState::Latched){down();resetStable();if(!shutdownOK_)fault_=PowerFault::Shutdown;}}
 // Must be called regularly; a CPU stall is detected only when execution
 // returns. This cannot replace a watchdog or independent hardware latch.
 void tick(uint32_t now){checkTime(now,false);}
 private:
 void checkTime(uint32_t now,bool incomingFresh){
  if(!powered(state_))return;
  if(uint32_t(now-lastPoll_)>5||!have_||(!incomingFresh&&!fresh(last_,now))){latch(PowerFault::Starved);return;}
  if(uint32_t(now-onAt_)>=10000){latch(PowerFault::Lifetime);return;}
  if((state_==PowerState::Rising&&uint32_t(now-phaseAt_)>=100)||
     (state_==PowerState::ReadyWait&&uint32_t(now-phaseAt_)>=40))latch(PowerFault::Startup);
 }
 public:
 void poll(uint32_t now,const BridgePowerSample& s){
  if(state_==PowerState::Dormant)return;
  checkTime(now,fresh(s,now));lastPoll_=now;
  if(!fresh(s,now)){
   if(state_!=PowerState::Latched)latch(PowerFault::Sample);else resetStable();return;
  }
  if(have_&&s.id==last_.id){
   if(!same(s,last_)){if(state_!=PowerState::Latched)latch(PowerFault::Identity);else resetStable();}
   return; // duplicate never advances stability or a phase
  }
  bool consecutive=have_&&uint32_t(s.id-last_.id)>=1&&uint32_t(s.id-last_.id)<=16&&uint32_t(s.at-last_.at)<=5;
  if(have_&&powered(state_)&&!consecutive){latch(PowerFault::Identity);return;}
  last_=s;have_=true;
  if(state_==PowerState::Latched){offObserve(s,consecutive);return;}
  if(state_==PowerState::Off){
   if(!offGood(s)){latch(PowerFault::Voltage);return;}offObserve(s,consecutive);return;
  }
  if(!qualification_.accepted()){latch(PowerFault::Unqualified);return;}
  if(!hostGood(s)){latch(PowerFault::Voltage);return;}
  if(!s.faultN){latch(PowerFault::FaultPin);return;}
  if(s.bridgeMv>3500){latch(PowerFault::Overvoltage);return;}
  // A coherent ADC/GPIO snapshot can arrive up to5ms late. A pre-command
  // sample may not advance a new phase or be mistaken for failed readback.
  if(uint32_t(s.at-phaseAt_)>=0x80000000u)return;
  if(state_==PowerState::Rising){
   if(s.requestHigh||s.ready||!s.uartQuiet){latch(PowerFault::UnexpectedReady);return;}
   if(!s.powerHigh){if(seenPowerHigh_||uint32_t(s.at-onAt_)>=5)latch(PowerFault::Pin);else{stable_=false;stableCount_=0;}return;}
   seenPowerHigh_=true;
   if(!windowGood(s)){stable_=false;stableCount_=0;return;}
   if(!stable_){stable_=true;stableAt_=s.at;stableCount_=1;return;}
   ++stableCount_;
   if(stableCount_>=3&&uint32_t(s.at-stableAt_)>=5){
    if(!io_.request(true)){latch(PowerFault::Pin);return;}
    state_=PowerState::ReadyWait;phaseAt_=now;resetStable();
   }
   return;
  }
  if(!s.powerHigh){latch(PowerFault::Pin);return;}
  if(!windowGood(s)){latch(PowerFault::Voltage);return;}
  if(state_==PowerState::ReadyWait){
   if(!s.requestHigh){if(uint32_t(s.at-phaseAt_)>=5)latch(PowerFault::Pin);return;}
   if(s.ready){
    if(uint32_t(s.at-phaseAt_)<7){latch(PowerFault::UnexpectedReady);return;}
    state_=PowerState::Online;
   }
   return;
  }
  if(!s.requestHigh){latch(PowerFault::Pin);return;}
  if(!s.ready)latch(PowerFault::ReadyLost);
 }
 // Explicit rearm after a verified low rail; never an automatic retry. Does
 // not claim zero volts: project<=50mV with qualified ADC error<=10mV required.
 bool clearFault(uint32_t now){
  if(state_!=PowerState::Latched||!shutdownOK_||!offStable_||!have_||!fresh(last_,now)||!offGood(last_))return false;
  state_=PowerState::Off;fault_=PowerFault::None;return true;
 }
 bool requestOn(uint32_t now){
  if(state_!=PowerState::Off||!qualification_.accepted()||!shutdownOK_||!offStable_||!have_||!fresh(last_,now)||!offGood(last_))return false;
  // Repeat the MR-low and UART-quiet handshakes before every power-on.
  if(!io_.request(false)){latch(PowerFault::Pin);return false;}
  if(!io_.quietUart()){latch(PowerFault::Pin);return false;}
  io_.invalidateAcquisition();
  if(!io_.power(true)){latch(PowerFault::Pin);return false;}
  state_=PowerState::Rising;onAt_=phaseAt_=lastPoll_=now;seenPowerHigh_=false;resetStable();return true;
 }
 bool canAcquire(uint32_t now,bool qualifiedLidPose,bool exclusiveHostBufferLease){
  tick(now);return state_==PowerState::Online&&qualifiedLidPose&&exclusiveHostBufferLease&&qualification_.accepted()&&have_&&fresh(last_,now)&&hostGood(last_)&&windowGood(last_)&&last_.ready&&last_.faultN&&last_.powerHigh&&last_.requestHigh;
 }
};
}
