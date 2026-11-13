#pragma once
#include <cstddef>
#include <cstdint>
namespace rehber::health {
// Caller supplies the existing foreground bus owner and a live power/OE grant.
// authorized() is a caller contract, not measured rail or physiological proof.
struct MotionIo {
 virtual ~MotionIo()=default;
 virtual uint32_t nowMs()const=0;
 virtual bool authorized()const=0;
 virtual bool read(uint8_t address,uint8_t reg,uint8_t* bytes,size_t size)=0;
 virtual bool write(uint8_t address,uint8_t reg,uint8_t value)=0;
};
struct MotionSample {
 int16_t rawX=0,rawY=0,rawZ=0; // Sensor's left-aligned signed14-bit words.
 uint32_t sequence=0,readAtMs=0; // readAtMs is NOT the physical sampling time.
 int32_t xMicroG()const{return int32_t(rawX)*61;}
 int32_t yMicroG()const{return int32_t(rawY)*61;}
 int32_t zMicroG()const{return int32_t(rawZ)*61;}
};
struct MotionBatch {
 MotionSample samples[8]{};uint8_t count=0;uint32_t session=0,scanStartedAtMs=0,publishedAtMs=0;
};
enum class MotionFault:uint8_t {None,Unauthorized,Transfer,SlowTransfer,Identity,ResetTimeout,Configuration,Overrun,Malformed,ServiceGap,ScanTimeout,Stalled,Unconsumed,Sequence};
class Lis2dw12Fifo {
 enum class State:uint8_t {Off,Identity,Reset,ResetWait,Configure,Verify,Settle,FifoStart,FifoVerify,Ready,PreAudit,Copy,PostStatus,PostAudit,StopOdr,StopOdrVerify,StopFifo,StopFifoVerify,Fault};
 struct Setting {uint8_t reg,value;};
 // DS11811 Rev9: 100Hz low-power4/14bit, +/-2g, BDU+auto-increment,
 // no interrupts/selftest/highpass, FIFO continuous. No reserved-register writes.
 inline static constexpr Setting config_[]={{0x21,0x0c},{0x22,0},{0x23,0},{0x24,0},{0x25,0},{0x2e,0},{0x20,0x53}};
 inline static constexpr Setting audit_[]={{0x21,0x0c},{0x22,0},{0x23,0},{0x24,0},{0x25,0},{0x2e,0xc0},{0x20,0x53}};
 MotionIo& io_;State state_=State::Off;MotionFault fault_=MotionFault::None;
 MotionBatch staging_{},pending_{};bool pendingValid_=false,discardFirst_=true,stopVerified_=false;
 uint8_t index_=0,left_=0;uint32_t session_=0,sequence_=0,began_=0,resetAt_=0,settleAt_=0,lastPoll_=0,lastProgress_=0,scanAt_=0;
 bool fail(MotionFault reason){fault_=reason;state_=State::Fault;staging_={};pending_={};pendingValid_=false;stopVerified_=false;return false;}
 bool live(){return io_.authorized()||fail(MotionFault::Unauthorized);}
 bool read(uint8_t reg,uint8_t* b,size_t n){
  if(!live())return false;
  const uint32_t at=io_.nowMs();const bool ok=io_.read(0x19,reg,b,n);
  if(!live())return false;
  if(uint32_t(io_.nowMs()-at)>5)return fail(MotionFault::SlowTransfer);
  if(scanning()&&uint32_t(io_.nowMs()-scanAt_)>100)return fail(MotionFault::ScanTimeout);
  if(starting()&&uint32_t(io_.nowMs()-began_)>500)return fail(MotionFault::ResetTimeout);
  return ok||fail(MotionFault::Transfer);
 }
 bool write(uint8_t reg,uint8_t value){
  if(!live())return false;
  const uint32_t at=io_.nowMs();const bool ok=io_.write(0x19,reg,value);
  if(!live())return false;
  if(uint32_t(io_.nowMs()-at)>5)return fail(MotionFault::SlowTransfer);
  if(scanning()&&uint32_t(io_.nowMs()-scanAt_)>100)return fail(MotionFault::ScanTimeout);
  if(starting()&&uint32_t(io_.nowMs()-began_)>500)return fail(MotionFault::ResetTimeout);
  return ok||fail(MotionFault::Transfer);
 }
 bool starting()const{return state_>=State::Identity&&state_<=State::FifoVerify;}
 bool scanning()const{return state_>=State::PreAudit&&state_<=State::PostAudit;}
 static int16_t decode(const uint8_t* b){const uint16_t v=uint16_t(b[0])|uint16_t(b[1])<<8;return int16_t(v<0x8000?int32_t(v):int32_t(v)-65536);}
 bool status(uint8_t& level){
  uint8_t value=0;if(!read(0x2f,&value,1))return false;
  if(value&0x40)return fail(MotionFault::Overrun);
  level=value&0x3f;return level<=32||fail(MotionFault::Malformed);
 }
 public:
 explicit Lis2dw12Fifo(MotionIo& io):io_(io){}
 bool begin(){
  if(state_!=State::Off||!io_.authorized()||session_==UINT32_MAX)return false;
  ++session_;sequence_=0;index_=0;staging_={};pending_={};pendingValid_=false;discardFirst_=true;stopVerified_=false;fault_=MotionFault::None;
  began_=lastPoll_=io_.nowMs();state_=State::Identity;return true;
 }
 bool failed()const{return state_==State::Fault;}
 MotionFault fault()const{return fault_;}
 bool running()const{return state_>=State::Ready&&state_<=State::PostAudit;}
 bool stoppedVerified()const{return state_==State::Off&&stopVerified_;}
 bool hasBatch()const{return pendingValid_;} // take() rechecks grant and age.
 // Fault does not prove ODR/rails off. Explicit stop is possible once grant returns.
 void requestStop(){staging_={};pending_={};pendingValid_=false;stopVerified_=false;state_=State::StopOdr;lastPoll_=io_.nowMs();}
 bool take(MotionBatch& out){
  out={};if(!pendingValid_)return false;
  if(!live())return false;
  if(uint32_t(io_.nowMs()-lastPoll_)>50)return fail(MotionFault::ServiceGap);
  if(uint32_t(io_.nowMs()-pending_.publishedAtMs)>100)return fail(MotionFault::Unconsumed);
  out=pending_;pending_={};pendingValid_=false;return true;
 }
 void poll(){
  if(state_==State::Off||state_==State::Fault)return;
  if(!live())return;
  const uint32_t now=io_.nowMs();
  if(starting()&&uint32_t(now-began_)>500){fail(MotionFault::ResetTimeout);return;}
  if(!starting()&&uint32_t(now-lastPoll_)>50){fail(MotionFault::ServiceGap);return;}
  lastPoll_=now;
  if(scanning()&&uint32_t(now-scanAt_)>100){fail(MotionFault::ScanTimeout);return;}
  if(pendingValid_){if(uint32_t(now-pending_.publishedAtMs)>100)fail(MotionFault::Unconsumed);return;}
  uint8_t v=0;
  switch(state_){
   case State::Identity:if(read(0x0f,&v,1)){if(v!=0x44)fail(MotionFault::Identity);else state_=State::Reset;}break;
   case State::Reset:if(write(0x21,0x40)){resetAt_=io_.nowMs();state_=State::ResetWait;}break;
   case State::ResetWait:
    if(uint32_t(now-resetAt_)>200){fail(MotionFault::ResetTimeout);break;}
    if(read(0x21,&v,1)&&!(v&0x40)){index_=0;state_=State::Configure;}break;
   case State::Configure:if(write(config_[index_].reg,config_[index_].value))state_=State::Verify;break;
   case State::Verify:
    if(read(config_[index_].reg,&v,1)){
     if(v!=config_[index_].value){fail(MotionFault::Configuration);break;}
     if(++index_==sizeof(config_)/sizeof(config_[0])){settleAt_=io_.nowMs();state_=State::Settle;}else state_=State::Configure;
    }break;
   case State::Settle:if(uint32_t(now-settleAt_)>=100)state_=State::FifoStart;break;
   case State::FifoStart:if(write(0x2e,0xc0))state_=State::FifoVerify;break;
   case State::FifoVerify:if(read(0x2e,&v,1)){if(v!=0xc0)fail(MotionFault::Configuration);else{lastProgress_=io_.nowMs();state_=State::Ready;}}break;
   case State::Ready:
    if(uint32_t(now-lastProgress_)>200){fail(MotionFault::Stalled);break;}
    if(status(v)&&v){left_=v<8?v:8;index_=0;staging_={};scanAt_=io_.nowMs();staging_.scanStartedAtMs=scanAt_;state_=State::PreAudit;}break;
   case State::PreAudit:case State::PostAudit:{
    const bool post=state_==State::PostAudit;
    if(!read(audit_[index_].reg,&v,1))break;
    if(v!=audit_[index_].value){fail(MotionFault::Configuration);break;}
    if(++index_==sizeof(audit_)/sizeof(audit_[0])){
     if(post){
      lastProgress_=io_.nowMs();state_=State::Ready;
      if(staging_.count){staging_.session=session_;staging_.publishedAtMs=lastProgress_;pending_=staging_;pendingValid_=true;}staging_={};
     }else state_=State::Copy;
    }break;
   }
   case State::Copy:{
    uint8_t bytes[6]{};if(!read(0x28,bytes,6))break;
    if((bytes[0]|bytes[2]|bytes[4])&3){fail(MotionFault::Malformed);break;}
    if(discardFirst_)discardFirst_=false;
    else{
     if(sequence_==UINT32_MAX){fail(MotionFault::Sequence);break;}
     staging_.samples[staging_.count++]={decode(bytes),decode(bytes+2),decode(bytes+4),++sequence_,io_.nowMs()};
    }
    if(!--left_)state_=State::PostStatus;
    break;
   }
   case State::PostStatus:if(status(v)){index_=0;state_=State::PostAudit;}break;
   case State::StopOdr:if(write(0x20,0))state_=State::StopOdrVerify;break;
   case State::StopOdrVerify:if(read(0x20,&v,1)){if(v)fail(MotionFault::Configuration);else state_=State::StopFifo;}break;
   case State::StopFifo:if(write(0x2e,0))state_=State::StopFifoVerify;break;
   case State::StopFifoVerify:if(read(0x2e,&v,1)){if(v)fail(MotionFault::Configuration);else{state_=State::Off;fault_=MotionFault::None;stopVerified_=true;}}break;
   default:break;
  }
 }
};
}
