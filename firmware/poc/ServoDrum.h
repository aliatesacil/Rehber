#pragma once
#include <cstdint>
#include "../mechanics/DrumMotion.h"
// PoC (v68): the camera drum on a micro servo instead of the lead-screw stepper. The same
// minimum-jerk trajectory (DrumMotion) is sampled at the servo frame rate and turned into a pulse
// width. The servo is driven only while moving and for a short settle time, then its pulses stop,
// so an idle servo does not buzz (felt on the wrist) or draw holding current.
namespace rehber::poc {
struct ServoMap {
 float centerUs=1500,usPerDeg=500.f/45.f;   // +/-45 deg = 1000..2000 us (trim per servo)
 float minUs=900,maxUs=2100;                // never command past the servo's stops
 int8_t sign=1;                             // mounting direction
 uint32_t settleMs=250;                     // keep pulsing after the move so the servo arrives
};
class ServoDrum {
 rehber::mechanics::DrumMotion m_;ServoMap s_;uint32_t lastMoveUs_=0;bool active_=false;
 public:
 explicit ServoDrum(ServoMap s={}):s_(s){}
 const rehber::mechanics::DrumMotion& motion()const{return m_;}
 bool moveTo(float deg,uint32_t nowUs){if(!m_.moveTo(deg,nowUs))return false;active_=true;lastMoveUs_=nowUs;return true;}
 void stop(uint32_t nowUs){m_.stop(nowUs);}
 uint16_t pulseForDeg(float deg)const{float us=s_.centerUs+s_.sign*deg*s_.usPerDeg;
  if(us<s_.minUs)us=s_.minUs;
  if(us>s_.maxUs)us=s_.maxUs;
  return uint16_t(us+.5f);}
 // Call once per servo frame (20 ms at 50 Hz). Returns the pulse width, or 0 = no pulse (idle).
 uint16_t frame(uint32_t nowUs){
  m_.poll(nowUs);
  if(m_.moving()){lastMoveUs_=nowUs;active_=true;}
  else if(active_&&nowUs-lastMoveUs_>=s_.settleMs*1000u)active_=false;   // in us: right across the counter's overflow
  return active_?pulseForDeg(m_.angleDeg()):0;}
};
}
