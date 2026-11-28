#pragma once
#include "../../health/Lis2dw12Fifo.h"
#include "MotionHardware.h"
#include "VitalsHardware.h"
#include "TransportHardware.h"
namespace rehber::health {
// Owner is the existing NrfHostApplication, whose PRE lease must remain fresh.
// Pin readback is necessary, not proof of1.8V stability/physical qualification.
template<class Owner> class Stm32MotionIo final:public MotionIo,public MotionGrant {
 Owner& owner_;uint32_t epoch_=0;
 public:
 explicit Stm32MotionIo(Owner& owner):owner_(owner){}
 uint32_t nowMs()const override{return Rehber_TransportNow();}
 bool arm(){
  epoch_=0;
  if(!owner_.vitalsPreReady()||!Rehber_VitalsMotionPinsReady())return false;
  const uint32_t epoch=Rehber_VitalsMotionEpoch();
  if(!epoch||epoch==UINT32_MAX)return false;
  epoch_=epoch;return true;
 }
 bool motionGranted()const override{return epoch_&&epoch_==Rehber_VitalsMotionEpoch()&&owner_.vitalsPreReady()&&Rehber_VitalsMotionPinsReady();}
 bool authorized()const override{
  const bool live=motionGranted();if(!live)Rehber_VitalsInvalidateReading();return live;
 }
 bool read(uint8_t address,uint8_t reg,uint8_t* bytes,size_t size)override{
  if(address==0x19&&Rehber_MotionRegisterRead(*this,reg,bytes,size))return true;
  if(bytes&&size<=6)for(size_t i=0;i<size;++i)bytes[i]=0;
  Rehber_VitalsInvalidateReading();return false;
 }
 bool write(uint8_t address,uint8_t reg,uint8_t value)override{
  if(address==0x19&&Rehber_MotionRegisterWrite(*this,reg,value))return true;
  Rehber_VitalsInvalidateReading();return false;
 }
};
}
