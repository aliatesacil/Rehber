#pragma once
#include "ErmTone.h"
#include "../stm32u575/RehberU575UsbCdc/HapticCues.h"
// v61: one user motor inside the body (307-105, bonded to the host PCB, rigid to the case)
// replaces the two strap-root motors. The existing HapticCues rhythms stay; the side becomes
// a tone: left = low (100 Hz), right = high (210 Hz), so Straight is low-high, ReadFailed high x3.
// The camera drum has its own stepper on isolators; this is the only motor meant to be felt.
namespace rehber::haptics {
struct ErmPwm {
 virtual ~ErmPwm()=default;
 virtual bool setDuty(uint16_t permille)=0;   // >= 20 kHz PWM into the motor driver
 virtual uint16_t batteryMv()=0;
};
class SingleErmHaptic final:public rehber_v10::HapticIo {
 ErmPwm& pwm_;ErmTone tone_;ErmModel model_;uint32_t now_=0;bool ok_=true;
 public:
 static constexpr float leftHz=ToneSet::low,rightHz=ToneSet::high;
 explicit SingleErmHaptic(ErmPwm& p,ErmModel m={}):pwm_(p),tone_(m),model_(m){}
 bool healthy()const{return ok_;}
 float activeHz()const{return tone_.active()?tone_.estimatedHz():0;}
 void allOff()override{tone_.stop();if(!pwm_.setDuty(0))ok_=false;}
 bool drive(rehber_v10::HapticSide side)override{
  allOff();if(!ok_)return false;
  if(pwm_.batteryMv()*1e-3f<model_.startV+.3f)return false;          // would stall: report, not buzz weakly
  // HapticCues ends every pulse with allOff(); the 1 s limit only bounds a stalled scheduler.
  return tone_.start(side==rehber_v10::HapticSide::Left?leftHz:rightHz,1000,now_);}
 // Call every 1..5 ms after HapticCues::poll().
 bool poll(uint32_t nowMs){now_=nowMs;uint16_t d=tone_.poll(nowMs,pwm_.batteryMv());
  if(!pwm_.setDuty(d)){ok_=false;tone_.stop();return false;}return true;}
};
}
