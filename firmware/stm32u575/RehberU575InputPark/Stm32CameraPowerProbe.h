#pragma once
#include "CameraPower.h"
#include "CameraControlHardware.h"
#include "CameraDmaHardware.h"
#include "TransportHardware.h"
namespace rehber_v11 {
static_assert(rehber_v10::CameraBoardProfile::ov3660,"Power port requires populated OV3660/1.5V profile");
// Uses the application's sole IOX owner; no second expander or latch copy.
template<class Owner> class Stm32CameraIo final:public rehber_v10::CameraPowerIo {
 Owner& owner_;
 public:
 explicit Stm32CameraIo(Owner& o):owner_(o){}
 bool rail(rehber_v10::CameraRail rail,bool on)override {
  switch(rail){case rehber_v10::CameraRail::Io:return owner_.cameraPeripheralOutput(0,on);
   case rehber_v10::CameraRail::Analog:return owner_.cameraPeripheralOutput(1,on);
   case rehber_v10::CameraRail::Core:return owner_.cameraPeripheralOutput(2,on);}
  return false;
 }
 bool resetAsserted(bool v)override{return owner_.cameraPeripheralOutput(4,!v);}
 bool powerDown(bool v)override{return owner_.cameraPeripheralOutput(3,v);}
 bool healthy()override{return owner_.cameraPeripheralHealthy();}
 void emergencyReset()override{owner_.cameraPeripheralFault();}
 bool quiesce()override {
  Rehber_CameraControlCancel();Rehber_CameraCancel();
  // Cancel is a request. Complete its foreground DMA stop before checking quiet
  // or stopping XCLK/rails. Failed cleanup remains poisoned and holds ownership.
  Rehber_CameraPoll(Rehber_TransportNow());
  // Poisoned DMA retains ownership; don't start/take over XCLK on failed cleanup.
  if(!Rehber_CameraQuiescent())return false;
  return Rehber_CameraClockStop();
 }
 bool startClock(uint32_t hz)override{return Rehber_CameraClockStart(hz);}
 uint32_t nowMs()const override{return Rehber_TransportNow();}
};
enum class CameraProbeResult:uint8_t {Idle,Pending,Identified,Failed,Cancelled};
// Manual prototype probe only: full power sequence, identity, then reverse off.
// It never configures JPEG or requests DMA capture. No default camera start.
template<class Owner> class Stm32CameraPowerProbe {
 Owner& owner_;Stm32CameraIo<Owner> io_;rehber_v10::CameraPower power_;
 bool busy_=false,tried_=false,matched_=false;uint16_t pendingId_=0;
 uint32_t beganAt_=0;CameraProbeResult result_=CameraProbeResult::Idle;
 public:
 // Staged reset/rail actions and separate audits now consume extra polls.
 static constexpr uint32_t requestDeadlineMs=3000;
 explicit Stm32CameraPowerProbe(Owner& o):owner_(o),io_(o),power_(io_){}
 bool busy()const{return busy_;}
 CameraProbeResult result()const{return result_;}
 uint16_t productId()const{return result_==CameraProbeResult::Identified?pendingId_:0;}
 rehber_v10::CameraPowerState state()const{return power_.state();}
 rehber_v10::CameraPowerFault fault()const{return power_.fault();}
 bool begin(){
  if(busy_||power_.state()==rehber_v10::CameraPowerState::Fault||
     !owner_.cameraPeripheralsSafe()||!owner_.cameraAcquire())return false;
  result_=CameraProbeResult::Pending;pendingId_=0;tried_=matched_=false;beganAt_=io_.nowMs();busy_=true;
  if(!power_.begin(beganAt_)){result_=CameraProbeResult::Failed;busy_=false;return false;}
  return true;
 }
 void stop(){
  if(!busy_)return;
  result_=CameraProbeResult::Cancelled;matched_=false;pendingId_=0;
  Rehber_CameraControlCancel();power_.stop(io_.nowMs());
 }
 void poll(bool cancel=false){
  if(!busy_)return;
  uint32_t now=io_.nowMs();
  if(cancel)stop();
  else if(result_==CameraProbeResult::Pending&&uint32_t(now-beganAt_)>=requestDeadlineMs){
   result_=CameraProbeResult::Failed;matched_=false;pendingId_=0;
   Rehber_CameraControlCancel();power_.stop(io_.nowMs());
  }
  power_.poll(io_.nowMs());
  if(power_.interfaceReady()&&!tried_&&result_==CameraProbeResult::Pending){
   tried_=true;
   matched_=Rehber_CameraControlArm(power_.interfaceReady())&&Rehber_CameraIdentify(&pendingId_);
   if(!matched_){result_=CameraProbeResult::Failed;pendingId_=0;}
   Rehber_CameraControlCancel();power_.stop(io_.nowMs());
  }
  if(power_.state()==rehber_v10::CameraPowerState::Fault){
   result_=CameraProbeResult::Failed;matched_=false;pendingId_=0;busy_=false;
  }else if(power_.state()==rehber_v10::CameraPowerState::Off){
   if(!owner_.cameraRelease()){owner_.cameraPeripheralFault();result_=CameraProbeResult::Failed;matched_=false;pendingId_=0;}
   if(result_==CameraProbeResult::Pending)result_=matched_?CameraProbeResult::Identified:CameraProbeResult::Cancelled;
   busy_=false;
  }
 }
};
}
