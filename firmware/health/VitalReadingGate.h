#pragma once
#include <cstdint>
#include <cmath>
namespace rehber::health {
enum class Reason {Valid,Missing,Contact,Motion,Quality,Range,Stale,Unqualified};
struct Reading {float bpm=0,spo2=0;uint32_t at=0;bool contact=false,motion=false,quality=false;};
struct Result {Reason reason=Reason::Missing;float bpm=0,spo2=0;bool valid()const{return reason==Reason::Valid;}};
// Accepts vendor-algorithm output; does NOT estimate SpO2 from uncalibrated PPG.
// 2s lifetime is a project UI policy, not a clinical accuracy criterion.
class VitalReadingGate {
 Reading last_{};bool present_=false,qualified_=false;
 public:
 void qualify(bool verified){qualified_=verified;present_=false;}
 void publish(const Reading& value){last_=value;present_=true;}
 void invalidate(){present_=false;}
 Result read(uint32_t now,bool actuatorActive,bool charging,bool currentMotion,bool currentContact)const{
  Reason reason=Reason::Valid;
  if(!qualified_)reason=Reason::Unqualified;
  else if(!present_)reason=Reason::Missing;
  else if(!currentContact||!last_.contact)reason=Reason::Contact;
  else if(actuatorActive||charging||currentMotion||last_.motion)reason=Reason::Motion;
  else if(uint32_t(now-last_.at)>2000U)reason=Reason::Stale;
  else if(!last_.quality)reason=Reason::Quality;
  else if(!std::isfinite(last_.bpm)||!std::isfinite(last_.spo2)||last_.bpm<=0||last_.bpm>300||last_.spo2<=0||last_.spo2>100)reason=Reason::Range;
  // Never leak the last good numbers through invalid output.
  return reason==Reason::Valid?Result{reason,last_.bpm,last_.spo2}:Result{reason,0,0};
 }
};
}
