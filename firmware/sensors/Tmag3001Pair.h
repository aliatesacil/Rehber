#pragma once
#include <cstdint>
namespace rehber::sensor {
// Exclusive bus arbitration and bounded transactions belong to the adapter.
// A true return means the requested complete transaction succeeded.
struct TmagPairIo {
 virtual ~TmagPairIo()=default;
 virtual uint32_t now()const=0;
 virtual bool available()const=0;
 virtual bool read(uint8_t address,uint8_t reg,uint8_t* out,unsigned count)=0;
 virtual bool write(uint8_t address,uint8_t reg,uint8_t value)=0;
};
struct TmagRawSample {int16_t x=0,z=0;uint32_t triggerAt=0;uint8_t counter=0;};
struct TmagRawPair {
 TmagRawSample sensor[2]{};
 bool valid=false; // coherent raw acquisition only, never calibrated millimetres
 bool fresh(uint32_t now)const {
  return valid&&uint32_t(now-sensor[0].triggerAt)<=20&&uint32_t(now-sensor[1].triggerAt)<=20;
 }
};
// A1-only, standard I2C/CRC-off, XZ/AVG32/low-noise standby one-shot.
// Explicit request only; no auto retry or streaming. One I2C transaction per
// poll. On cancel/fault, both sensors get independent bounded sleep attempts.
class Tmag3001Pair {
 public:
 enum class State:uint8_t {Off,Wake,WakeWait,Identity,Framing,Configure,Verify,ClearPor,Baseline,Trigger,Wait,Copy,Audit,Diagnostic,Sleep,Done,Failed};
 enum class Error:uint8_t {None,Cancelled,Deadline,Io,Identity,Framing,Readback,Status,Counter,Overflow,Sleep};
 private:
 TmagPairIo& io_;State state_=State::Off;Error error_=Error::None;
 TmagRawPair value_{},pending_{};
 unsigned device_=0,config_=0;uint8_t baseline_[2]{},bytes_[7]{};
 uint8_t sleepAttempted_=0,sleepAcked_=0;
 uint32_t began_=0,wakeAt_=0,cleanupAt_=0;
 struct Register {uint8_t reg,value;};
 inline static constexpr Register configValues_[]={{1,0x10},{0,0x14},{2,0x50},{3,0},{7,0},{8,1},{9,0},{10,0},{11,0},{12,0}};
 uint8_t address()const{return device_==0?0x34:0x37;}
 uint8_t configValue()const{return configValues_[config_].reg==12?uint8_t((address()<<1)|1):configValues_[config_].value;}
 static bool statusGood(uint8_t v){return (v&0x1e)==0;}
 static int16_t signedWord(uint8_t hi,uint8_t lo){int32_t v=(uint32_t(hi)<<8)|lo;return int16_t(v>=32768?v-65536:v);}
 void cleanup(Error e){if(error_==Error::None)error_=e;value_.valid=false;pending_.valid=false;device_=0;cleanupAt_=io_.now();state_=State::Sleep;}
 void fault(Error e){cleanup(e);}
 bool acquisitionExpired()const{return uint32_t(io_.now()-pending_.sensor[0].triggerAt)>20;}
 public:
 explicit Tmag3001Pair(TmagPairIo& io):io_(io){}
 State state()const{return state_;}Error error()const{return error_;}
 bool terminal()const{return state_==State::Done||state_==State::Failed;}
 const TmagRawPair& value()const{return value_;}
 uint8_t sleepAttemptedMask()const{return sleepAttempted_;}
 uint8_t sleepAcknowledgedMask()const{return sleepAcked_;}
 bool begin(){
  if(state_!=State::Off&&!terminal())return false;
  value_={};pending_={};error_=Error::None;device_=config_=0;sleepAttempted_=sleepAcked_=0;
  baseline_[0]=baseline_[1]=0;began_=io_.now();state_=State::Wake;return true;
 }
 void cancel(){
  value_.valid=false;
  if(state_==State::Off||terminal())return;
  if(state_==State::Sleep){if(error_==Error::None)error_=Error::Cancelled;return;}
  cleanup(Error::Cancelled);
 }
 void poll(){
  if(state_==State::Off||terminal())return;
  if(state_==State::Sleep){
   // Do not prolong the cleanup budget on repeated cancellation or unavailable IO.
   if(uint32_t(io_.now()-cleanupAt_)>50){if(error_==Error::None)error_=Error::Deadline;state_=State::Failed;return;}
   if(!io_.available())return;
   uint8_t bit=uint8_t(1u<<device_);sleepAttempted_|=bit;
   if(io_.write(address(),1,0x11))sleepAcked_|=bit;
   else if(error_==Error::None)error_=Error::Sleep;
   if(++device_<2)return;
   if(uint32_t(io_.now()-cleanupAt_)>50||acquisitionExpired())if(error_==Error::None)error_=Error::Deadline;
   if(error_==Error::None&&sleepAcked_==3){pending_.valid=true;value_=pending_;state_=State::Done;}
   else {value_.valid=false;state_=State::Failed;}
   return;
  }
  if(uint32_t(io_.now()-began_)>250){fault(Error::Deadline);return;}
  if(state_>=State::Trigger&&state_<=State::Diagnostic&&!(state_==State::Trigger&&device_==0)&&acquisitionExpired()){fault(Error::Deadline);return;}
  if(state_==State::WakeWait){if(uint32_t(io_.now()-wakeAt_)>=1)state_=State::Identity;return;}
  if(!io_.available())return;
  uint8_t v=0,buf[3]{};const auto a=address();
  switch(state_){
   case State::Wake:io_.read(a,0x0d,buf,3);wakeAt_=io_.now();state_=State::WakeWait;break;
   case State::Identity:
    if(!io_.read(a,0x0d,buf,3)){fault(Error::Io);return;}
    if(buf[0]!=0||buf[1]!=0x49||buf[2]!=0x54){fault(Error::Identity);return;}state_=State::Framing;break;
   case State::Framing:
    if(!io_.read(a,0,&v,1)){fault(Error::Io);return;}
    if(v&0x83){fault(Error::Framing);return;}config_=0;state_=State::Configure;break;
   case State::Configure:
    if(!io_.write(a,configValues_[config_].reg,configValue())){fault(Error::Io);return;}state_=State::Verify;break;
   case State::Verify:
    if(!io_.read(a,configValues_[config_].reg,&v,1)){fault(Error::Io);return;}
    if(v!=configValue()){fault(Error::Readback);return;}
    if(++config_==sizeof(configValues_)/sizeof(configValues_[0]))state_=State::ClearPor;
    else state_=State::Configure;
    break;
   case State::ClearPor:
    if(!io_.write(a,0x18,0x10)){fault(Error::Io);return;}state_=State::Baseline;break;
   case State::Baseline:
    if(!io_.read(a,0x18,&v,1)){fault(Error::Io);return;}
    if(!statusGood(v)){fault(Error::Status);return;}baseline_[device_]=v>>5;
    if(++device_==2){device_=0;state_=State::Trigger;}else state_=State::Wake;break;
   case State::Trigger:{
    // Conservative sample age begins BEFORE the trigger transaction.
    uint32_t before=io_.now();
    if(device_==1&&uint32_t(before-pending_.sensor[0].triggerAt)>5){fault(Error::Deadline);return;}
    if(!io_.write(a,0x81,0x10)){fault(Error::Io);return;}
    pending_.sensor[device_].triggerAt=before;
    if(++device_==2){device_=0;state_=State::Wait;}break;
   }
   case State::Wait:
    if(uint32_t(io_.now()-pending_.sensor[device_].triggerAt)>10){fault(Error::Deadline);return;}
    if(!io_.read(a,0x18,&v,1)){fault(Error::Io);return;}
    if(!statusGood(v)){fault(Error::Status);return;}
    if((v>>5)==uint8_t((baseline_[device_]+1)&7)&&(v&1))state_=State::Copy;
    else if((v>>5)!=baseline_[device_]){fault(Error::Counter);return;}
    break;
   case State::Copy:
    if(!io_.read(a,0x12,bytes_,7)){fault(Error::Io);return;}state_=State::Audit;break;
   case State::Audit:
    if(!io_.read(a,0x18,&v,1)){fault(Error::Io);return;}
    if(v!=bytes_[6]||!statusGood(v)||!(v&1)||(v>>5)!=uint8_t((baseline_[device_]+1)&7)){fault(Error::Status);return;}
    pending_.sensor[device_].x=signedWord(bytes_[0],bytes_[1]);pending_.sensor[device_].z=signedWord(bytes_[4],bytes_[5]);pending_.sensor[device_].counter=v>>5;
    if(pending_.sensor[device_].x==INT16_MIN||pending_.sensor[device_].x==INT16_MAX||pending_.sensor[device_].z==INT16_MIN||pending_.sensor[device_].z==INT16_MAX){fault(Error::Overflow);return;}state_=State::Diagnostic;break;
   case State::Diagnostic:
    if(!io_.read(a,0x1c,&v,1)){fault(Error::Io);return;}
    if(v&0xee){fault(Error::Status);return;}
    if(++device_==2)cleanup(Error::None);else state_=State::Wait;break;
   default:break;
  }
 }
};
}
