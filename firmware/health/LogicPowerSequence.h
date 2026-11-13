#pragma once
#include <cstdint>
#include "HealthRailMonitor.h"
namespace rehber::health {
enum class LogicPinState:uint8_t {Isolated,LogicOnly,Interface};
enum class ScanResult:uint8_t {Pending,Sample,Fault};
struct LogicPowerIo {
 virtual ~LogicPowerIo()=default;
 virtual uint32_t nowMs()const=0;
 virtual bool leaseActive()const=0;
 // Fresh shared-PRE grant AND qualified host3.3V stability. Not just a lease bit.
 virtual bool preReady()const=0;
 virtual uint32_t epoch()const=0;
 virtual bool acquire()=0;
 virtual bool release()=0;
 virtual void invalidate()=0;
 // Actual GPIO OFF request/readback (LED/OE/reset/MFIO/logic). May change epoch.
 virtual bool isolate()=0;
 // Positive operations must leave LED OFF, hub reset asserted, MFIO released.
 // May change epoch; return true only with mode/latch/pad checks.
 virtual bool logicOn()=0;
 virtual bool interfaceOn()=0;
 virtual bool pinsMatch(LogicPinState)const=0;
 // Discard old/in-flight scans before a phase change. Persistent sequence count.
 virtual void discardScans()=0;
 // Nonblocking: at most one bounded ADC sample operation, no hidden retry loop.
 virtual ScanResult nextScan(HealthRailSnapshot&)=0;
};
// Supplied by the trusted hardware owner. These fields assert measured evidence;
// numeric validation cannot authenticate a report or establish physical accuracy.
struct LogicPowerProfile {
 bool measuredHardware=false;uint32_t reportId=0;
 uint16_t logicErrorMv=0,ledErrorMv=0,dischargedMaxMv=0,vddaErrorMv=0;
};
enum class LogicPowerState:uint8_t {Off,Acquire,WaitPre,Baseline,LogicOn,VerifyLogic,InterfaceOn,VerifyInterface,Ready,StopIsolate,Discharge,Release,Held};
enum class LogicPowerFault:uint8_t {None,Profile,Busy,Acquire,Lease,Pre,Epoch,Pins,Isolate,Scan,Slow,Timeout,ServiceGap,Packet,Overvoltage,UnexpectedLed,Range,Release};
class LogicPowerSequence {
 LogicPowerIo& io_;LogicPowerProfile profile_{};bool configured_=false,owned_=false,verifiedStop_=false,lastScanValid_=false,isolationAck_=false;
 LogicPowerState state_=LogicPowerState::Off;LogicPowerFault fault_=LogicPowerFault::None;
 uint32_t phaseAt_=0,lastPoll_=0,epoch_=0,lastSequence_=0,lastScanAt_=0,lastGoodScanAt_=0,stableAt_=0;uint8_t stable_=0;
 // Project1.8V window, deliberately below AFE2.0V max; not a manufacturer
 // guaranteed accuracy/discharge threshold. Qualification stays caller-owned.
 static constexpr uint16_t logicMin_=1710,logicMax_=1900;
 void phase(LogicPowerState s){state_=s;phaseAt_=io_.nowMs();stable_=0;lastScanValid_=false;io_.discardScans();}
 bool fail(LogicPowerFault f){
  fault_=f;verifiedStop_=false;state_=LogicPowerState::Held;io_.invalidate();
  // Never release PRE on a failed/uncertain transaction. Don't alter another
  // owner's pre-existing lease when acquisition was never attempted.
  isolationAck_=owned_&&io_.isolate();io_.discardScans();return false;
 }
 bool captureEpoch(){epoch_=io_.epoch();return(epoch_&&epoch_!=UINT32_MAX)||fail(LogicPowerFault::Epoch);}
 uint32_t deadline()const{return state_==LogicPowerState::Baseline||state_==LogicPowerState::Discharge?1000:500;}
 bool timeOk(){return state_==LogicPowerState::Ready||uint32_t(io_.nowMs()-phaseAt_)<=deadline()||fail(LogicPowerFault::Timeout);}
 bool gpio(bool(LogicPowerIo::*fn)()){
  const uint32_t at=io_.nowMs();const bool ok=(io_.*fn)();
  if(uint32_t(io_.nowMs()-at)>5)return fail(LogicPowerFault::Slow);
  if(!ok)return fail(LogicPowerFault::Pins);
  return timeOk();
 }
 bool stable(bool good,uint32_t scanAt){
  if(!good){stable_=0;return false;}
  if(!stable_)stableAt_=scanAt;
  if(stable_<3)++stable_;
  return stable_==3&&uint32_t(scanAt-stableAt_)>=40; // project stability window
 }
 bool off(const HealthRailSnapshot& s)const{return uint32_t(s.nominalLogicMv)+profile_.logicErrorMv<=profile_.dischargedMaxMv&&uint32_t(s.nominalLedMv)+profile_.ledErrorMv<=profile_.dischargedMaxMv;}
 bool ledOff(const HealthRailSnapshot& s)const{return uint32_t(s.nominalLedMv)+profile_.ledErrorMv<=profile_.dischargedMaxMv;}
 bool logicGood(const HealthRailSnapshot& s)const{return s.nominalLogicMv>=logicMin_+profile_.logicErrorMv&&uint32_t(s.nominalLogicMv)+profile_.logicErrorMv<=logicMax_;}
 bool packet(const HealthRailSnapshot& s){
  const uint32_t now=io_.nowMs();
  if(s.epoch!=epoch_||!s.sequence||s.sequence<=lastSequence_||uint32_t(s.publishedAtMs-s.scanStartedAtMs)>50||uint32_t(now-s.publishedAtMs)>25||uint32_t(now-s.scanStartedAtMs)>75||uint32_t(s.scanStartedAtMs-phaseAt_)>=0x80000000U||
   (lastScanValid_&&(s.scanStartedAtMs==lastScanAt_||uint32_t(s.scanStartedAtMs-lastScanAt_)>=0x80000000U)))return fail(LogicPowerFault::Packet);
  if(s.nominalVddaMv<2700+profile_.vddaErrorMv||uint32_t(s.nominalVddaMv)+profile_.vddaErrorMv>3600||s.nominalLogicMv>6600||s.nominalLedMv>6600)return fail(LogicPowerFault::Packet);
  lastSequence_=s.sequence;lastScanAt_=s.scanStartedAtMs;lastScanValid_=true;return true;
 }
 void scan(){
  HealthRailSnapshot s{};const uint32_t at=io_.nowMs();const auto result=io_.nextScan(s);
  if(uint32_t(io_.nowMs()-at)>5){fail(LogicPowerFault::Slow);return;}
  if(io_.epoch()!=epoch_){fail(LogicPowerFault::Epoch);return;}
  if(!timeOk())return;
  if(result==ScanResult::Fault){fail(LogicPowerFault::Scan);return;}
  if(result==ScanResult::Pending)return;
  if(result!=ScanResult::Sample){fail(LogicPowerFault::Scan);return;}
  if(!packet(s))return;
  if(state_==LogicPowerState::Baseline||state_==LogicPowerState::Discharge){
   const bool settled=stable(off(s),s.scanStartedAtMs);
   if(stable_)lastGoodScanAt_=s.scanStartedAtMs;
   if(settled)phase(state_==LogicPowerState::Baseline?LogicPowerState::LogicOn:LogicPowerState::Release);
   return;
  }
  if(!ledOff(s)){fail(LogicPowerFault::UnexpectedLed);return;}
  if(uint32_t(s.nominalLogicMv)+profile_.logicErrorMv>logicMax_){fail(LogicPowerFault::Overvoltage);return;}
  if(state_==LogicPowerState::Ready){
   if(!logicGood(s)){fail(LogicPowerFault::Range);return;}
   lastGoodScanAt_=s.scanStartedAtMs;return;
  }
  if(stable(logicGood(s),s.scanStartedAtMs)){
   if(state_==LogicPowerState::VerifyLogic)phase(LogicPowerState::InterfaceOn);
   else{lastGoodScanAt_=s.scanStartedAtMs;phase(LogicPowerState::Ready);}
  }
 }
 public:
 explicit LogicPowerSequence(LogicPowerIo& io):io_(io){}
 bool configure(const LogicPowerProfile& p){
  if(state_!=LogicPowerState::Off||owned_)return false;
  configured_=false;profile_={};
  if(!p.measuredHardware||!p.reportId||!p.logicErrorMv||p.logicErrorMv>80||!p.ledErrorMv||p.ledErrorMv>80||p.dischargedMaxMv<100||p.dischargedMaxMv>200||!p.vddaErrorMv||p.vddaErrorMv>100)return false;
  profile_=p;configured_=true;return true;
 }
 bool begin(){
  if(!configured_||state_!=LogicPowerState::Off||owned_||io_.leaseActive())return false;
  fault_=LogicPowerFault::None;verifiedStop_=false;isolationAck_=false;lastSequence_=0;io_.invalidate();phase(LogicPowerState::Acquire);lastPoll_=io_.nowMs();return true;
 }
 void stop(){
  if(state_==LogicPowerState::Off)return;
  io_.invalidate();verifiedStop_=false;
  if(!owned_){state_=LogicPowerState::Off;io_.discardScans();return;}
  phase(LogicPowerState::StopIsolate);lastPoll_=io_.nowMs();
 }
 LogicPowerState state()const{return state_;}
 LogicPowerFault fault()const{return fault_;}
 bool holdsLease()const{return owned_;} // Bookkeeping, not proof PRE still exists.
 bool stoppedVerified()const{return state_==LogicPowerState::Off&&verifiedStop_;}
 bool lastIsolationAcknowledged()const{return isolationAck_;}
 bool ready()const{return state_==LogicPowerState::Ready&&owned_&&io_.leaseActive()&&io_.preReady()&&io_.epoch()==epoch_&&io_.pinsMatch(LogicPinState::Interface)&&uint32_t(io_.nowMs()-lastGoodScanAt_)<=75;}
 void poll(){
  if(state_==LogicPowerState::Off||state_==LogicPowerState::Held)return;
  struct Exit{LogicPowerSequence& s;~Exit(){s.lastPoll_=s.io_.nowMs();}}exit{*this};
  if(uint32_t(io_.nowMs()-lastPoll_)>10){fail(LogicPowerFault::ServiceGap);return;}
  if(!timeOk())return;
  if(state_==LogicPowerState::Acquire){
   if(io_.leaseActive()){fail(LogicPowerFault::Busy);return;}
   const uint32_t at=io_.nowMs();const bool acquired=io_.acquire();owned_=io_.leaseActive();
   if(!acquired||!owned_){fail(LogicPowerFault::Acquire);return;}
   if(uint32_t(io_.nowMs()-at)>50){fail(LogicPowerFault::Slow);return;}
   if(timeOk()){phase(LogicPowerState::WaitPre);}return;
  }
  // Shutdown must work after loss of PRE. Such a loss never yields readiness.
  const bool shutting=state_==LogicPowerState::StopIsolate||state_==LogicPowerState::Discharge||state_==LogicPowerState::Release;
  if(!shutting&&(!io_.leaseActive())){fail(LogicPowerFault::Lease);return;}
  if(state_==LogicPowerState::WaitPre){
   if(!io_.preReady())return;
   if(!gpio(&LogicPowerIo::isolate))return;
   isolationAck_=true;if(captureEpoch())phase(LogicPowerState::Baseline);return;
  }
  if(state_==LogicPowerState::StopIsolate){
   if(!gpio(&LogicPowerIo::isolate))return;
   isolationAck_=true;if(captureEpoch())phase(LogicPowerState::Discharge);return;
  }
  if(state_==LogicPowerState::Release){
   if(!io_.pinsMatch(LogicPinState::Isolated)){fail(LogicPowerFault::Pins);return;}
   if(uint32_t(io_.nowMs()-lastGoodScanAt_)>75){fail(LogicPowerFault::Packet);return;}
   if(io_.leaseActive()){
    const uint32_t at=io_.nowMs();const bool released=io_.release();
    if(!released||io_.leaseActive()){fail(LogicPowerFault::Release);return;}
    if(uint32_t(io_.nowMs()-at)>50){fail(LogicPowerFault::Slow);return;}
   }
   if(!io_.pinsMatch(LogicPinState::Isolated)){fail(LogicPowerFault::Pins);return;}
   owned_=false;verifiedStop_=true;phase(LogicPowerState::Off);return;
  }
  if(io_.epoch()!=epoch_){fail(LogicPowerFault::Epoch);return;}
  if(!shutting&&!io_.preReady()){fail(LogicPowerFault::Pre);return;}
  const auto wanted=state_==LogicPowerState::Baseline||state_==LogicPowerState::Discharge||state_==LogicPowerState::LogicOn?LogicPinState::Isolated:state_==LogicPowerState::VerifyLogic||state_==LogicPowerState::InterfaceOn?LogicPinState::LogicOnly:LogicPinState::Interface;
  if(!io_.pinsMatch(wanted)){fail(LogicPowerFault::Pins);return;}
  if(state_==LogicPowerState::LogicOn){if(gpio(&LogicPowerIo::logicOn)&&captureEpoch())phase(LogicPowerState::VerifyLogic);return;}
  if(state_==LogicPowerState::InterfaceOn){if(gpio(&LogicPowerIo::interfaceOn)&&captureEpoch())phase(LogicPowerState::VerifyInterface);return;}
  if(state_==LogicPowerState::Ready&&uint32_t(io_.nowMs()-lastGoodScanAt_)>75){fail(LogicPowerFault::Scan);return;}
  scan();
 }
};
}
