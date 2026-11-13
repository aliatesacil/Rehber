#pragma once
#include "../../sensors/Tmag3001Pair.h"
#include "TransportHardware.h"
namespace rehber::sensor {
class Stm32InputRawIo final:public TmagPairIo {
 public:
 uint32_t now()const override{return Rehber_TransportNow();}
 bool available()const override{return Rehber_InputRawBusReady();}
 bool read(uint8_t a,uint8_t r,uint8_t* p,unsigned n)override{return Rehber_InputRawRead(a,r,p,n);}
 bool write(uint8_t a,uint8_t r,uint8_t v)override{return Rehber_InputRawWrite(a,r,v);}
};
class Stm32InputRawSession {
 Stm32InputRawIo io_;Tmag3001Pair core_{io_};bool owned_=false;
 uint8_t repair_=0,repairDevice_=0,repairAttempted_=0,repairAcked_=0;uint32_t repairAt_=0,wakeAt_=0;
 public:
 bool busy()const{return owned_;}
 bool begin(bool allowed){
  if(!allowed||owned_||!Rehber_InputRawAuthorize(true))return false;
  owned_=true;repair_=repairDevice_=repairAttempted_=repairAcked_=0;
  if(core_.begin())return true;
  core_.cancel();return false; // retain ownership until the regular cleanup poll
 }
 void cancel(){core_.cancel();}
 void poll(bool cancelled){
  if(!owned_)return;
  if(cancelled)core_.cancel();
  if(repair_){
   // A sleep write to a still-sleeping chip can wake it and NACK. After a
   // failed core cleanup, explicitly wake, wait, then sleep each device once.
   // This never retries acquisition or publishes the failed measurement.
   if(repair_!=4&&uint32_t(io_.now()-repairAt_)>50)repair_=4;
   if(repair_==2){if(uint32_t(io_.now()-wakeAt_)>=1)repair_=3;return;}
   if(repair_==1||repair_==3){
    if(!io_.available())return;
    uint8_t a=repairDevice_==0?0x34:0x37;
    if(repair_==1){uint8_t ignored[3]{};io_.read(a,13,ignored,3);wakeAt_=io_.now();repair_=2;return;}
    repairAttempted_|=uint8_t(1u<<repairDevice_);
    if(io_.write(a,1,0x11))repairAcked_|=uint8_t(1u<<repairDevice_);
    if(++repairDevice_<2){repair_=1;return;}
    repair_=4;
   }
  }else {
   core_.poll();
   if(!core_.terminal())return;
   if(core_.sleepAcknowledgedMask()!=3){repair_=1;repairAt_=io_.now();return;}
  }
  if(Rehber_InputRawAuthorize(false))owned_=false;
  else core_.cancel(); // no publication while a grant cannot be released

 }
 bool take(TmagRawPair& out)const{out={};if(owned_||!core_.value().fresh(io_.now()))return false;out=core_.value();return true;}
 uint8_t repairAttemptedMask()const{return repairAttempted_;}
 uint8_t repairAcknowledgedMask()const{return repairAcked_;}
 const Tmag3001Pair& core()const{return core_;}
};
}
