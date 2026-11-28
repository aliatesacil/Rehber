#pragma once
#include "LidMotion.h"
#include "TransportHardware.h"
namespace rehber::lid {
class Stm32HallBus final:public HallIo {
 public:uint32_t now()const override{return Rehber_TransportNow();}
 bool read(uint8_t r,uint8_t* v,unsigned n)override{return Rehber_LidRegisterRead(r,v,n);}
 bool write(uint8_t r,uint8_t v)override{return Rehber_LidRegisterWrite(r,v);}
};
template<class Owner>class Stm32LidIo final:public MotionIo {
 Owner& owner_;bool lease_=false;Stm32HallBus bus_;HallOneShot hall_;
 public:explicit Stm32LidIo(Owner& owner):owner_(owner),hall_(bus_){}
 uint32_t now()const override{return Rehber_TransportNow();}
 bool acquire()override{
  if(lease_||!owner_.cameraAcquire())return false;
  lease_=true;
  if(Rehber_LidTransportAuthorize(true)&&Rehber_LidHardwareQuiet())return true;
  if(owner_.cameraRelease())lease_=false;else owner_.cameraPeripheralFault();return false;
 }
 bool release()override{if(!lease_||!Rehber_LidHardwareQuiet()||!owner_.cameraRelease())return false;lease_=false;return true;}
 bool output(RehberLidOutput o,bool h)override{return Rehber_LidHardwareOutput(o,h);}
 bool pwmStart(const RehberLidPwmProfile& p,uint16_t v)override{return Rehber_LidPwmBegin(&p,v);}
 bool pwmPulse(uint16_t v)override{return Rehber_LidPwmPulse(v);}
 bool pwmHealthy()const override{return Rehber_LidPwmHealthy();}
 bool cut()override{return Rehber_LidHardwareCut();}
 bool quiet()const override{return Rehber_LidHardwareQuiet();}
 bool sensorBegin(const HallCalibration& c)override{return Rehber_LidTransportAuthorize(true)&&hall_.begin(c);}
 void sensorPoll()override{hall_.poll();}
 bool sensorFailed()const override{return hall_.failed();}
 bool sensorStop()override{bool ok=hall_.stop();return Rehber_LidTransportAuthorize(false)&&ok;}
 bool sample(MotionSample& s,bool electrical)override{
  s={};s.hall=hall_.value();
  if(lease_&&(!owner_.cameraLeaseActive()||!owner_.cameraPeripheralsSafe()))return false;
  s.slider.valid=Rehber_LidSliderRead(&s.slider.mm,&s.slider.at);
  if(!Rehber_LidHardwareInput(LID_EDGE,&s.edge)||!Rehber_LidHardwareInput(LID_STOP_RELEASED,&s.stopReleased)||
     !Rehber_LidHardwareInput(LID_HEALTH,&s.healthy)||!Rehber_LidHardwareInput(LID_Q,&s.q))return false;
  if(electrical&&!Rehber_LidElectricalRead(&s.electrical))return false;
  s.valid=true;return true;
 }
};
}
