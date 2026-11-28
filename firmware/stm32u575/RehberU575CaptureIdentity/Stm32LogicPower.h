#pragma once
#include "LogicEnableHardware.h"
#include "VitalsHardware.h"
#include "Stm32HealthRailIo.h"
namespace rehber::health {
template<class Owner> class Stm32LogicPowerIo final:public LogicPowerIo,public RehberLogicEnableGrant {
 Owner& owner_;HealthRailMonitor& monitor_;const LogicPowerSequence* core_=nullptr;
 LogicPowerProfile profile_{};HealthRailSnapshot pending_{};bool pendingValid_=false,scanFailed_=false,hostValid_=false;
 uint16_t hostVdda_=0;uint32_t hostAt_=0;
 public:
 Stm32LogicPowerIo(Owner& owner,HealthRailMonitor& monitor):owner_(owner),monitor_(monitor){}
 void bind(const LogicPowerSequence& core){core_=&core;}
 void profile(const LogicPowerProfile& p){profile_=p;hostValid_=false;}
 void clearHostProof(){hostValid_=false;}
 uint32_t nowMs()const override{return Rehber_TransportNow();}
 bool leaseActive()const override{return owner_.vitalsLeaseActive();}
 // Host VDDA proof has its OWN age. Health GPIO epoch changes do not change the
 // host supply by definition; fresh post-change rail scans are ALSO mandatory.
 bool preReady()const override{return profile_.measuredHardware&&!scanFailed_&&hostValid_&&uint32_t(nowMs()-hostAt_)<=75&&hostVdda_>=2700+profile_.vddaErrorMv&&uint32_t(hostVdda_)+profile_.vddaErrorMv<=3600&&owner_.vitalsPreReady()&&Rehber_HealthAdcAvailable();}
 uint32_t epoch()const override{return Rehber_VitalsMotionEpoch();}
 bool acquire()override{return owner_.vitalsAcquire();}
 bool release()override{return owner_.vitalsRelease();}
 void invalidate()override{Rehber_VitalsInvalidate();}
 bool isolate()override{return Rehber_VitalsIsolate();}
 bool pinsMatch(LogicPinState s)const override{return Rehber_LogicPinsMatch(s);}
 bool logicOn()override{return Rehber_LogicEnable(*this);}
 bool interfaceOn()override{return Rehber_InterfaceEnable(*this);}
 bool allowed(LogicPinState target)const override{return core_&&profile_.measuredHardware&&leaseActive()&&preReady()&&((target==LogicPinState::LogicOnly&&core_->state()==LogicPowerState::LogicOn)||(target==LogicPinState::Interface&&core_->state()==LogicPowerState::InterfaceOn));}
 void discardScans()override{pending_={};pendingValid_=false;scanFailed_=false;monitor_.cancel();}
 ScanResult nextScan(HealthRailSnapshot& out)override{
  out={};if(scanFailed_)return ScanResult::Fault;
  if(!pendingValid_)return ScanResult::Pending;
  out=pending_;pending_={};pendingValid_=false;return ScanResult::Sample;
 }
 // Sole monitor consumer while power sequencing. Warming refreshes host proof
 // even if PRE is still ramping, without blocking behind an unused cached frame.
 void service(bool warming){
  if(scanFailed_)return;
  if(warming){pending_={};pendingValid_=false;}
  if(pendingValid_)return;
  if(!monitor_.busy()&&!monitor_.pending()&&!monitor_.failed()&&!monitor_.begin()){scanFailed_=true;hostValid_=false;return;}
  monitor_.poll();
  if(monitor_.failed()){scanFailed_=true;hostValid_=false;return;}
  if(monitor_.pending()){
   HealthRailSnapshot s{};if(!monitor_.take(s)){scanFailed_=true;hostValid_=false;return;}
   pending_=s;pendingValid_=true;hostVdda_=s.nominalVddaMv;hostAt_=s.scanStartedAtMs;hostValid_=true;
  }
 }
};
template<class Owner> class Stm32LogicPower {
 Stm32LogicPowerIo<Owner> io_;LogicPowerSequence core_;HealthRailMonitor& monitor_;bool cancelled_=false;
 public:
 Stm32LogicPower(Owner& owner,HealthRailMonitor& monitor):io_(owner,monitor),core_(io_),monitor_(monitor){io_.bind(core_);}
 bool claimsAdc()const{return core_.state()!=LogicPowerState::Off||core_.holdsLease();}
 bool ownsLease()const{return core_.holdsLease();}
 bool configure(const LogicPowerProfile& p){
  if(claimsAdc()||monitor_.busy()||monitor_.pending())return false;
  const bool ok=core_.configure(p);io_.profile(ok?p:LogicPowerProfile{});return ok;
 }
 bool begin(){
  if(claimsAdc()||monitor_.busy()||monitor_.pending()||monitor_.failed())return false;
  io_.clearHostProof();return core_.begin();
 }
 void stop(){core_.stop();}
 void poll(bool cancel){
  if(cancel&&!cancelled_){core_.stop();}cancelled_=cancel;
  core_.poll();
  if(claimsAdc()&&core_.state()!=LogicPowerState::Held)io_.service(core_.state()==LogicPowerState::WaitPre);
 }
 bool ready()const{return core_.ready();}
 // MotionIo owner shape: the measured power grant is mandatory now.
 bool vitalsPreReady()const{return ready();}
 LogicPowerState state()const{return core_.state();}
 LogicPowerFault fault()const{return core_.fault();}
 bool stoppedVerified()const{return core_.stoppedVerified();}
};
}
