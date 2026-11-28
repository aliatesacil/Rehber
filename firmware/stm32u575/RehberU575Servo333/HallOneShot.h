#pragma once
#include <cmath>
#include <cstdint>
namespace rehber::lid {
struct HallIo {virtual ~HallIo()=default;virtual uint32_t now()const=0;virtual bool read(uint8_t,uint8_t*,unsigned)=0;virtual bool write(uint8_t,uint8_t)=0;};
struct HallCalibration {bool verified=false;float zeroDeg=0,scale=1;int8_t direction=1;uint16_t minimumField=1000,maximumField=30000;};
struct HallValue {float angle=0;uint32_t at=0;uint8_t counter=0;bool valid=false;};
// Standby one-shot avoids the vendor's documented result-update/read race.
// Exactly one bounded I2C operation per poll. No continuous conversions run while copying.
class HallOneShot {
 enum class State {Off,Wake,WakeWait,Identity,Configure,Verify,ClearPor,AuditPor,Baseline,Trigger,Wait,Copy,Audit,Pause,Failed};
 HallIo& io_;State state_=State::Off;HallCalibration calibration_{};HallValue value_{};
 uint8_t index_=0,baseline_=0;uint32_t began_=0,triggerAt_=0;uint8_t bytes_[7]{};
 struct Register {uint8_t address,value;};
 inline static constexpr Register config_[]={{1,0},{0,0x08},{2,0xa0},{3,0x08},{8,1},{9,0},{10,0},{11,0}};
 bool fail(){state_=State::Failed;value_.valid=false;return false;}
 public:
 explicit HallOneShot(HallIo& io):io_(io){}
 bool begin(const HallCalibration& c){
  if(state_!=State::Off||!c.verified||!std::isfinite(c.zeroDeg)||c.zeroDeg<0||c.zeroDeg>=360||!std::isfinite(c.scale)||c.scale<.2f||c.scale>5||
   (c.direction!=1&&c.direction!=-1)||c.minimumField<100||c.maximumField<=c.minimumField||c.maximumField>32000)return false;
  calibration_=c;index_=0;value_={};began_=io_.now();state_=State::Wake;return true;
 }
 bool failed()const{return state_==State::Failed;}
 const HallValue& value()const{return value_;}
 bool stop(){value_.valid=false;bool ok=io_.write(1,1);state_=ok?State::Off:State::Failed;return ok;}
 void poll(){
  if(state_==State::Off||state_==State::Failed)return;
  uint32_t now=io_.now();uint8_t v=0;
  if(!value_.valid&&uint32_t(now-began_)>500){fail();return;}
  switch(state_){
   case State::Wake:{uint8_t ignored[3]{};io_.read(0x0d,ignored,3);state_=State::WakeWait;triggerAt_=io_.now();break;}
   case State::WakeWait:if(uint32_t(now-triggerAt_)>=1)state_=State::Identity;break;
   case State::Identity:{uint8_t id[3]{};if(!io_.read(0x0d,id,3)||(id[0]&3)!=1||id[1]!=0x49||id[2]!=0x54){fail();return;}state_=State::Configure;break;}
   case State::Configure:if(!io_.write(config_[index_].address,config_[index_].value)){fail();return;}state_=State::Verify;break;
   case State::Verify:if(!io_.read(config_[index_].address,&v,1)||v!=config_[index_].value){fail();return;}state_=++index_==8?State::ClearPor:State::Configure;break;
   case State::ClearPor:if(!io_.write(0x18,0x10)){fail();return;}state_=State::AuditPor;break;
   case State::AuditPor:if(!io_.read(0x18,&v,1)||(v&0x12)){fail();return;}state_=State::Baseline;break;
   case State::Baseline:if(!io_.read(0x18,&v,1)||(v&0x12)){fail();return;}baseline_=v>>5;state_=State::Trigger;break;
   case State::Trigger:if(!io_.write(0x81,0)){fail();return;}triggerAt_=io_.now();state_=State::Wait;break;
   case State::Wait:
    if(uint32_t(now-triggerAt_)>10){fail();return;}
    if(!io_.read(0x18,&v,1)||(v&0x12)){fail();return;}
    if((v&1)&&(v>>5)==uint8_t((baseline_+1)&7))state_=State::Copy;
    else if((v>>5)!=baseline_){fail();return;}
    break;
   case State::Copy:if(!io_.read(0x14,bytes_,7)){fail();return;}state_=State::Audit;break;
   case State::Audit:{
    if(!io_.read(0x18,&v,1)||v!=bytes_[4]||(v&0x12)||!(v&1)||(v>>5)!=uint8_t((baseline_+1)&7)||uint32_t(now-triggerAt_)>20){fail();return;}
    int32_t y=int16_t(uint16_t(bytes_[0])<<8|bytes_[1]),z=int16_t(uint16_t(bytes_[2])<<8|bytes_[3]);
    uint64_t magnitude=uint64_t(int64_t(y)*y+int64_t(z)*z);
    if(magnitude<uint64_t(calibration_.minimumField)*calibration_.minimumField||magnitude>uint64_t(calibration_.maximumField)*calibration_.maximumField||y==-32768||z==-32768){fail();return;}
    uint16_t raw=uint16_t(bytes_[5])<<8|bytes_[6];if(raw>5760){fail();return;}
    float delta=float(raw)/16.f-calibration_.zeroDeg;while(delta>180)delta-=360;while(delta< -180)delta+=360;
    float angle=delta*calibration_.direction*calibration_.scale;if(angle<-.5f||angle>45.5f){fail();return;}
    value_={angle,triggerAt_,uint8_t(v>>5),true};state_=State::Pause;break;
   }
   case State::Pause:if(uint32_t(now-triggerAt_)>=20)state_=State::Baseline;break;
   default:break;
  }
 }
};
}
