#ifndef REHBER_U575_NAV_HAPTIC_H
#define REHBER_U575_NAV_HAPTIC_H
#include "HapticCues.h"
#include "MotorHardware.h"
namespace rehber_v11 {
struct NavigationMotorIo:rehber_v10::HapticIo {virtual bool healthy()const=0;};
class Stm32NavHaptic final:public NavigationMotorIo {
 bool good_=false;
 public:
 bool begin(){good_=Rehber_MotorBegin();if(good_)allOff();return good_;}
 bool healthy()const override{return good_;}
 void allOff()override{const bool ok=Rehber_MotorsAllOff();good_=good_&&ok;}
 bool drive(rehber_v10::HapticSide side)override{
  allOff();if(!good_)return false;
  if(side!=rehber_v10::HapticSide::Left&&side!=rehber_v10::HapticSide::Right){good_=false;return false;}
  good_=Rehber_MotorDrive(side==rehber_v10::HapticSide::Left?0:1);
  if(!good_)allOff();
  return good_;
 }
};
}
#endif
