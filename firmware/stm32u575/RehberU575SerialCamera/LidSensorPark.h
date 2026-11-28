#pragma once
#include "LidHardware.h"
#include "TransportHardware.h"
// Boot-only parking: no actuator request, no camera/power GPIO ownership changes.
// If the sensor cannot be identified/parked, only lid services remain unavailable.
class LidSensorPark {
 public:enum class State:uint8_t {Off,Wake,Wait,Identify,Sleep,Ready,Failed};
 private:State state_=State::Off;uint32_t at_=0;
 void fail(){Rehber_LidTransportAuthorize(false);state_=State::Failed;}
 public:
 bool begin(){if(state_!=State::Off||!Rehber_LidTransportAuthorize(true))return false;at_=Rehber_TransportNow();state_=State::Wake;return true;}
 void poll(){
  if(state_==State::Off||state_==State::Ready||state_==State::Failed)return;
  uint32_t now=Rehber_TransportNow();if(uint32_t(now-at_)>100){fail();return;}
  if(state_==State::Wake){uint8_t ignored[3]{};Rehber_LidRegisterRead(0x0d,ignored,3);at_=Rehber_TransportNow();state_=State::Wait;}
  else if(state_==State::Wait){if(uint32_t(now-at_)>=1)state_=State::Identify;}
  else if(state_==State::Identify){uint8_t id[3]{};if(!Rehber_LidRegisterRead(0x0d,id,3)||(id[0]&3)!=1||id[1]!=0x49||id[2]!=0x54){fail();return;}state_=State::Sleep;}
  else if(state_==State::Sleep){bool ok=Rehber_LidRegisterWrite(1,1);bool released=Rehber_LidTransportAuthorize(false);state_=ok&&released?State::Ready:State::Failed;}
 }
 bool ready()const{return state_==State::Ready;}
 State state()const{return state_;}
};
