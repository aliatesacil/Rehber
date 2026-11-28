#pragma once
#include "Stm32CameraPowerProbe.h"
#include "Ov3660Config.h"
namespace rehber_v11 {
class Stm32SensorConfigIo final:public SensorConfigIo {
 public:
 uint32_t nowMs()const override{return Rehber_TransportNow();}
 bool authorized()const override{return Rehber_CameraControlAuthorized();}
 bool read(uint16_t reg,uint8_t& value)override{return Rehber_CameraRegisterRead16(reg,&value);}
 bool write(uint16_t reg,uint8_t value)override{return Rehber_CameraRegisterWrite16(reg,value);}
};
enum class CameraConfigProbeResult:uint8_t {Idle,Pending,RegistersVerified,Failed,Cancelled};
// Shared IOX operation lease remains held until power Off; no default start or capture.
template<class Owner> class Stm32CameraConfigProbe {
 Owner& owner_;Stm32CameraIo<Owner> io_;rehber_v10::CameraPower power_;
 Stm32SensorConfigIo bus_;Ov3660Config config_;
 bool busy_=false,started_=false,verified_=false,stopping_=false;uint32_t beganAt_=0;
 CameraConfigProbeResult result_=CameraConfigProbeResult::Idle;
 void shutdown(){config_.cancel();Rehber_CameraControlCancel();power_.stop(io_.nowMs());stopping_=true;}
 public:
 static constexpr uint32_t totalDeadlineMs=8000;
 explicit Stm32CameraConfigProbe(Owner& o):owner_(o),io_(o),power_(io_),config_(bus_){}
 bool busy()const{return busy_;}
 CameraConfigProbeResult result()const{return result_;}
 SensorConfigState configState()const{return config_.state();}
 SensorConfigFault configFault()const{return config_.fault();}
 rehber_v10::CameraPowerState powerState()const{return power_.state();}
 bool begin(){
  if(busy_||power_.state()==rehber_v10::CameraPowerState::Fault||!owner_.cameraPeripheralsSafe()||!owner_.cameraAcquire())return false;
  busy_=true;started_=verified_=stopping_=false;beganAt_=io_.nowMs();result_=CameraConfigProbeResult::Pending;
  if(!power_.begin(beganAt_)){result_=CameraConfigProbeResult::Failed;busy_=false;return false;}
  return true;
 }
 void stop(){if(busy_){result_=CameraConfigProbeResult::Cancelled;verified_=false;shutdown();}}
 void poll(bool cancel=false){
  if(!busy_)return;
  if(cancel)stop();
  else if(!stopping_&&uint32_t(io_.nowMs()-beganAt_)>=totalDeadlineMs){result_=CameraConfigProbeResult::Failed;verified_=false;shutdown();}
  power_.poll(io_.nowMs());
  if(power_.state()==rehber_v10::CameraPowerState::Fault){config_.cancel();result_=CameraConfigProbeResult::Failed;verified_=false;busy_=false;return;}
  if(!stopping_&&power_.interfaceReady()){
   if(!started_){
    uint16_t id=0;
    if(!Rehber_CameraControlArm(power_.interfaceReady())||!Rehber_CameraIdentify(&id)||id!=0x3660||!config_.begin()){
     result_=CameraConfigProbeResult::Failed;shutdown();
    }else started_=true;
   }else{
    config_.poll();
    if(config_.ready()){verified_=true;shutdown();}
    else if(config_.state()==SensorConfigState::Failed||config_.state()==SensorConfigState::Cancelled){result_=CameraConfigProbeResult::Failed;shutdown();}
   }
  }
  if(stopping_&&power_.state()==rehber_v10::CameraPowerState::Off){
   if(!owner_.cameraRelease()){owner_.cameraPeripheralFault();result_=CameraConfigProbeResult::Failed;verified_=false;}
   if(result_==CameraConfigProbeResult::Pending)result_=verified_?CameraConfigProbeResult::RegistersVerified:CameraConfigProbeResult::Failed;
   busy_=false;
  }
 }
};
}
