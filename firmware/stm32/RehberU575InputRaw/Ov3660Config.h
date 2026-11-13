#pragma once
#include "Ov3660Program.h"
namespace rehber_v11 {
struct SensorCheck {uint16_t reg;uint8_t value,mask;};
inline constexpr SensorCheck ov3660Checks[]={
 {0x300a,0x36,0xff},{0x300b,0x60,0xff},{0x3008,0x00,0xc0},
 {0x3808,0x06,0x0f},{0x3809,0x40,0xff},{0x380a,0x04,0x0f},{0x380b,0xb0,0xff},
 {0x501f,0x00,0x07},{0x4300,0x30,0xff},{0x3820,0x40,0x47},{0x3821,0x20,0x27},
 {0x5001,0x20,0x20},{0x4407,12,0x3f},{0x303a,0x00,0x80},{0x303b,30,0x1f},
 {0x303c,0x11,0x1f},{0x303d,0x30,0x73},{0x3824,10,0x1f},{0x460c,0x22,0xff},
 {0x4740,0x21,0x2f}
};
struct SensorConfigIo {
 virtual ~SensorConfigIo()=default;
 virtual uint32_t nowMs()const=0;
 virtual bool authorized()const=0;
 virtual bool read(uint16_t reg,uint8_t& value)=0;
 virtual bool write(uint16_t reg,uint8_t value)=0;
};
enum class SensorConfigState:uint8_t {Idle,Running,Waiting,MaskWrite,Verifying,Ready,Failed,Cancelled};
enum class SensorConfigFault:uint8_t {None,Lease,Bus,Readback,Deadline,ServiceGap};
// One acknowledged SCCB read OR write per poll; source delays never block loop.
class Ov3660Config {
 SensorConfigIo& io_;SensorConfigState state_=SensorConfigState::Idle;SensorConfigFault fault_=SensorConfigFault::None;
 size_t index_=0,check_=0;uint8_t pending_=0;uint32_t at_=0,lastPoll_=0,lastAck_=0;
 void fail(SensorConfigFault f){fault_=f;pending_=0;state_=SensorConfigState::Failed;}
 public:
 static constexpr uint32_t deadlineMs=5000,maximumServiceGapMs=100;
 explicit Ov3660Config(SensorConfigIo& io):io_(io){}
 SensorConfigState state()const{return state_;}
 SensorConfigFault fault()const{return fault_;}
 size_t cursor()const{return index_;}
 bool busy()const{return state_==SensorConfigState::Running||state_==SensorConfigState::Waiting||state_==SensorConfigState::MaskWrite||state_==SensorConfigState::Verifying;}
 bool ready()const{return state_==SensorConfigState::Ready&&io_.authorized();}
 bool begin(){
  if(busy()||!io_.authorized())return false;
  index_=check_=0;pending_=0;fault_=SensorConfigFault::None;
  at_=lastPoll_=lastAck_=io_.nowMs();state_=SensorConfigState::Running;return true;
 }
 void cancel(){pending_=0;state_=SensorConfigState::Cancelled;}
 void poll(){
  if(state_==SensorConfigState::Ready){if(!io_.authorized())fail(SensorConfigFault::Lease);return;}
  if(!busy())return;
  const uint32_t now=io_.nowMs();
  if(!io_.authorized()){fail(SensorConfigFault::Lease);return;}
  if(uint32_t(now-at_)>=deadlineMs){fail(SensorConfigFault::Deadline);return;}
  if(uint32_t(now-lastPoll_)>maximumServiceGapMs){fail(SensorConfigFault::ServiceGap);return;}
  lastPoll_=now;
  if(state_==SensorConfigState::Verifying){
   const auto& q=ov3660Checks[check_];uint8_t value=0;
   if(!io_.read(q.reg,value)){fail(SensorConfigFault::Bus);return;}
   if(!io_.authorized()){fail(SensorConfigFault::Lease);return;}
   if((value&q.mask)!=(q.value&q.mask)){fail(SensorConfigFault::Readback);return;}
   lastAck_=io_.nowMs();
   if(++check_==sizeof(ov3660Checks)/sizeof(SensorCheck))state_=SensorConfigState::Ready;
   return;
  }
  if(index_==ov3660ProgramSize){state_=SensorConfigState::Verifying;return;}
  const auto& q=ov3660UxgaJpegProgram[index_];
  if(q.kind==SensorOpKind::Delay){
   state_=SensorConfigState::Waiting;
   if(uint32_t(now-lastAck_)>=q.value){++index_;state_=SensorConfigState::Running;}
   return;
  }
  if(q.kind==SensorOpKind::Mask&&state_!=SensorConfigState::MaskWrite){
   uint8_t v=0;
   if(!io_.read(q.reg,v)){fail(SensorConfigFault::Bus);return;}
   if(!io_.authorized()){fail(SensorConfigFault::Lease);return;}
   pending_=uint8_t((v&uint8_t(~q.mask))|(q.value&q.mask));
   lastAck_=io_.nowMs();state_=SensorConfigState::MaskWrite;return;
  }
  const uint8_t value=q.kind==SensorOpKind::Mask?pending_:uint8_t(q.value);
  if(!io_.write(q.reg,value)){fail(SensorConfigFault::Bus);return;}
  pending_=0;
  if(!io_.authorized()){fail(SensorConfigFault::Lease);return;}
  lastAck_=io_.nowMs();++index_;state_=SensorConfigState::Running;
 }
};
}
