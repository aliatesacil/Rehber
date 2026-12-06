#pragma once
#include <cstdint>
#include <cmath>
// v61 camera drum drive: lead-screw micro stepper -> helical cam -> drum (-45..+45 deg).
// Minimum-jerk (quintic) moves: position, velocity and acceleration are continuous, so the
// drive never jolts the wrist. STOP decelerates on a short quintic instead of halting.
// The lead screw is not back-drivable: the drum holds its angle with the coils off.
namespace rehber::mechanics {
struct DrumGeometry {
 float leadMm=.4f;           // M2 x 0.4 screw
 uint16_t fullStepsPerRev=20;
 uint16_t microsteps=16;
 float camMmPer45Deg=2.0f;   // helical cam: 4.0 mm stroke for -45..+45
 float minDeg=-45,maxDeg=45;
 float parkDeg=0;
 float microstepsPerDeg()const{return camMmPer45Deg/45.f/leadMm*fullStepsPerRev*microsteps;}
 // v83 ergonomic normal-case profile: -110 deg mechanical privacy park behind solid cup wall.
 static constexpr DrumGeometry ergonomicV83(){return {.4f,20,16,1.20f,-110.f,45.f,-110.f};}
};
struct DrumLimits {
 float maxFullStepsPerS=850;    // micro stepper pull-out margin at 3.3 V; 90 deg still <= 0.45 s
 float maxFullStepsPerS2=12000; // acceleration limit for planned moves
 float maxStopFullStepsPerS2=24000; // STOP may brake harder (0.25 g moving mass: no felt reaction)
 float minStopMs=20;            // STOP: shortest blend; longer at speed so decel stays in limits
 float hallToleranceDeg=3;      // after a move, Hall angle must agree
 // v83 ergonomic profile: higher pull-out torque margin (420 pps) for rigid low-drag drum seal.
 static constexpr DrumLimits ergonomicV83(){return {420.f,6000.f,16000.f,20.f,3.f};}
};
enum class DrumFault:uint8_t {None,Range,MissedSteps};
class DrumMotion {
 DrumGeometry g_;DrumLimits l_;
 int32_t pos_=0,from_=0,to_=0;   // microsteps, 0 = drum facing up
 uint32_t t0_=0;float T_=0;bool moving_=false,stopping_=false;DrumFault fault_=DrumFault::None;
 // stop segment: quintic from current state to rest
 float s0_=0,v0_=0,a0_=0,dist_=0;
 static float mj(float u){return u*u*u*(10+u*(-15+6*u));}            // minimum-jerk shape
 static float mjv(float u){return 30*u*u*(1+u*(-2+u));}
 static float mja(float u){return u*(60+u*(-180+120*u));}
 float fs(float micro)const{return micro/g_.microsteps;}
 public:
 DrumMotion(DrumGeometry g={},DrumLimits l={}):g_(g),l_(l){}
 int32_t position()const{return pos_;}
 float angleDeg()const{return pos_/g_.microstepsPerDeg();}
 bool moving()const{return moving_;}
 DrumFault fault()const{return fault_;}
 // Shortest quintic duration that respects the speed and acceleration limits.
 float durationFor(int32_t micro)const{
  float d=std::fabs(fs(float(micro)));if(d<=0)return 0;
  float tv=1.875f*d/l_.maxFullStepsPerS,ta=std::sqrt(5.7735f*d/l_.maxFullStepsPerS2);
  return tv>ta?tv:ta;}
 bool moveTo(float deg,uint32_t nowUs){
  if(moving_||deg<g_.minDeg||deg>g_.maxDeg){if(deg<g_.minDeg||deg>g_.maxDeg)fault_=DrumFault::Range;return false;}
  from_=pos_;to_=int32_t(std::lround(deg*g_.microstepsPerDeg()));t0_=nowUs;T_=durationFor(to_-from_);
  stopping_=false;moving_=to_!=from_;return true;}
 bool park(uint32_t nowUs){return moveTo(g_.parkDeg,nowUs);}
 bool isParked()const{return !moving_&&std::fabs(angleDeg()-g_.parkDeg)<=l_.hallToleranceDeg;}
 // Returns the target microstep position for now; the driver emits the difference.
 int32_t poll(uint32_t nowUs){
  if(!moving_)return pos_;
  float t=(nowUs-t0_)*1e-6f;
  if(!stopping_){
   float u=T_>0?t/T_:1;if(u>=1){pos_=to_;moving_=false;return pos_;}
   pos_=from_+int32_t(std::lround((to_-from_)*mj(u)));return pos_;}
  // stop segment: s(t)=s0+v0 t+a0 t^2/2 blended to rest with a quintic in the remaining distance
  float u=t/T_;if(u>=1){pos_=int32_t(std::lround(s0_+dist_));to_=pos_;moving_=stopping_=false;return pos_;}
  float b=u*u*u*(10+u*(-15+6*u)),c=u*(1+u*u*(-6+u*(8-3*u))),d=.5f*u*u*(1+u*(-3+u*(3-u)));
  pos_=int32_t(std::lround(s0_+dist_*b+v0_*T_*c+a0_*T_*T_*d));return pos_;}
 // Smooth stop: rest within stopMs with continuous velocity and acceleration.
 void stop(uint32_t nowUs){
  if(!moving_||stopping_)return;
  float t=(nowUs-t0_)*1e-6f,u=T_>0?t/T_:1;if(u>=1){poll(nowUs);return;}
  float span=float(to_-from_);
  s0_=from_+span*mj(u);v0_=span*mjv(u)/T_;a0_=span*mja(u)/(T_*T_);
  // Stop time scales with speed: the blend's peak deceleration stays within maxFullStepsPerS2.
  // +20 ms lets an accelerating drum unwind its acceleration.
  float vfs=std::fabs(v0_)/g_.microsteps,Ts=1.875f*vfs/l_.maxStopFullStepsPerS2+.02f;
  if(Ts<l_.minStopMs*1e-3f)Ts=l_.minStopMs*1e-3f;
  float d=v0_*Ts*.5f+a0_*Ts*Ts/12;   // blend distance with v,a -> 0
  // If the planned move ends sooner than the blend would, finishing it is the gentler stop
  // and keeps the drum inside its range.
  if(std::fabs(d)>=std::fabs(to_-s0_))return;
  T_=Ts;dist_=d;t0_=nowUs;stopping_=true;}
 // Called after a move with the Hall-derived drum angle; a mismatch means missed steps.
 bool verify(float hallDeg){
  if(moving_)return true;
  if(std::fabs(hallDeg-angleDeg())>l_.hallToleranceDeg){fault_=DrumFault::MissedSteps;return false;}
  return true;}
 void rehome(float hallDeg){pos_=int32_t(std::lround(hallDeg*g_.microstepsPerDeg()));fault_=DrumFault::None;}
};
}
