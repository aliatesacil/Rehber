#pragma once
#include <stdint.h>
namespace rehber::lid {
struct InputHallParkIo {
 virtual ~InputHallParkIo()=default;virtual uint32_t now()const=0;
 virtual bool available()const=0;
 virtual bool read(uint8_t address,uint8_t reg,uint8_t* out,unsigned count)=0;
 virtual bool write(uint8_t address,uint8_t reg,uint8_t value)=0;
};
// One bounded transaction per poll. Each device is attempted independently.
// Done/ACK proves only that a SLEEP write was acknowledged: never read it back,
// because an I2C transaction wakes the sleeping device. It is NOT a measured
// current or retained-state guarantee, nor an actuator/calibration permission.
class InputHallPark {
 public:
 enum class State:uint8_t {Off,Wake,Wait,Identity,Framing,Standby,Normalize,Audit,Mask,AuditMask,Address,AuditAddress,Sleep,Done};
 enum class Error:uint8_t {None,Deadline,Identity,Framing,Io,Readback};
 private:
 InputHallParkIo& io_;State state_=State::Off;unsigned index_=0;uint8_t attempted_=0,acked_=0;
 uint32_t began_=0,wakeAt_=0,sleepAt_[2]{};Error errors_[2]{Error::None,Error::None};
 uint8_t address()const{return index_==0?0x34:0x37;}
 void finish(Error error){
  errors_[index_]=error;attempted_|=uint8_t(1U<<index_);
  if(error==Error::None){acked_|=uint8_t(1U<<index_);sleepAt_[index_]=io_.now();}
  if(++index_==2)state_=State::Done;
  else {began_=io_.now();state_=State::Wake;}
 }
 public:
 explicit InputHallPark(InputHallParkIo& io):io_(io){}
 bool begin(){if(state_!=State::Off)return false;began_=io_.now();state_=State::Wake;return true;}
 void poll(){
  if(state_==State::Off||state_==State::Done)return;
  if(uint32_t(io_.now()-began_)>250){finish(Error::Deadline);return;}
  if(state_==State::Wait){if(uint32_t(io_.now()-wakeAt_)>=1)state_=State::Identity;return;}
  if(!io_.available())return;
  uint8_t bytes[3]{};const uint8_t a=address(),latched=uint8_t((a<<1)|1);
  switch(state_){
   case State::Wake:
    // First access may NACK as the chip wakes. No bytes from it are trusted.
    io_.read(a,0x0d,bytes,3);wakeAt_=io_.now();state_=State::Wait;break;
   case State::Identity:
    if(!io_.read(a,0x0d,bytes,3)){finish(Error::Io);return;}
    // TMAG3001A1 Version[3:2]=0, reserved bits0. A2/5273 are not accepted.
    if(bytes[0]!=0||bytes[1]!=0x49||bytes[2]!=0x54){finish(Error::Identity);return;}
    state_=State::Framing;break;
   case State::Framing:
    if(!io_.read(a,0,bytes,1)){finish(Error::Io);return;}
    // This boot path supports only standard, CRC-off framing. It does not
    // guess how to recover an externally reconfigured device after MCU reset.
    if(bytes[0]&0x83){finish(Error::Framing);return;}state_=State::Standby;break;
   case State::Standby:
    if(!io_.write(a,1,0)){finish(Error::Io);return;}state_=State::Normalize;break;
   case State::Normalize:
    if(!io_.write(a,0,0)){finish(Error::Io);return;}state_=State::Audit;break;
   case State::Audit:
    if(!io_.read(a,0,bytes,2)){finish(Error::Io);return;}
    if(bytes[0]||bytes[1]){finish(Error::Readback);return;}state_=State::Mask;break;
   case State::Mask:
    if(!io_.write(a,8,1)){finish(Error::Io);return;}state_=State::AuditMask;break;
   case State::AuditMask:
    if(!io_.read(a,8,bytes,1)){finish(Error::Io);return;}
    if(bytes[0]!=1){finish(Error::Readback);return;}state_=State::Address;break;
   case State::Address:
    if(!io_.write(a,12,latched)){finish(Error::Io);return;}state_=State::AuditAddress;break;
   case State::AuditAddress:
    if(!io_.read(a,12,bytes,1)){finish(Error::Io);return;}
    if(bytes[0]!=latched){finish(Error::Readback);return;}state_=State::Sleep;break;
   case State::Sleep:
    if(!io_.write(a,1,1)){finish(Error::Io);return;}finish(Error::None);break;
   default:break;
  }
 }
 State state()const{return state_;}bool done()const{return state_==State::Done;}
 bool allCommandsAcked()const{return done()&&acked_==3;}
 uint8_t attemptedMask()const{return attempted_;}uint8_t sleepCommandMask()const{return acked_;}
 Error error(unsigned index)const{return index<2?errors_[index]:Error::Io;}
 uint32_t sleepCommandAt(unsigned index)const{return index<2?sleepAt_[index]:0;}
};
}
