#pragma once
#include "Stm32CameraConfigProbe.h"
#include "LidCaptureSession.h"
extern "C" bool Rehber_LidImageAllowed(void);
extern "C" bool Rehber_LidCapturePoseCheck(void);
namespace rehber_v11 {
template<class Owner> class Stm32LidCaptureIo final:public LidCaptureIo {
 Owner& owner_;Stm32CameraIo<Owner> io_;rehber_v10::CameraPower power_;
 Stm32SensorConfigIo bus_;Ov3660Config config_;
 public:
 explicit Stm32LidCaptureIo(Owner& owner):owner_(owner),io_(owner),power_(io_),config_(bus_){}
 uint32_t now()const override{return Rehber_TransportNow();}
 bool poseAllowed()const override{return Rehber_LidCapturePoseCheck();}
 bool acquire()override{return owner_.cameraPeripheralsSafe()&&Rehber_CameraQuiescent()&&owner_.cameraAcquire();}
 bool poweredBegin()override{return power_.begin(now());}
 void poweredPoll()override{power_.poll(now());}
 bool interfaceReady()const override{return power_.interfaceReady();}
 bool powerOff()const override{return power_.state()==rehber_v10::CameraPowerState::Off;}
 bool powerFault()const override{return power_.state()==rehber_v10::CameraPowerState::Fault;}
 bool configBegin()override{uint16_t id=0;return Rehber_CameraControlArm(power_.interfaceReady())&&Rehber_CameraIdentify(&id)&&id==0x3660&&config_.begin();}
 void configPoll()override{config_.poll();}
 bool configReady()const override{return config_.ready();}
 bool configFailed()const override{return config_.state()==SensorConfigState::Failed||config_.state()==SensorConfigState::Cancelled;}
 bool dmaRequest()override{return config_.ready()&&Rehber_CameraRequest(now(),power_.interfaceReady()&&Rehber_CameraClockReady());}
 void dmaPoll()override{Rehber_CameraPoll(now());}
 void dmaCancel()override{Rehber_CameraCancel();}
 bool dmaStatus(CameraDmaPhase& p,CameraDmaResult& r,bool& quiet,size_t& n)const override{
  RehberCameraDmaStatus s{};if(!Rehber_CameraStatus(&s))return false;
  p=CameraDmaPhase(s.phase);r=CameraDmaResult(s.result);quiet=s.quiescent;n=s.bytes;return true;
 }
 const uint8_t* dmaData(size_t& n)const override{return Rehber_CameraData(&n);}
 bool dmaRelease()override{return Rehber_CameraRelease();}
 void poweredStop()override{config_.cancel();Rehber_CameraControlCancel();power_.stop(now());}
 bool release()override{if(owner_.cameraRelease())return true;owner_.cameraPeripheralFault();return false;}
};
}
