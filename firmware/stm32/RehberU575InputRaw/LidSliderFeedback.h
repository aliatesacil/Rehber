#pragma once
#include <cmath>
#include <stdint.h>
namespace rehber::lid {
// Independent physical input-slider observation, NOT a value synthesized from
// PWM, Hall angle, elapsed time, or the last command. Position0/9mm must match
// the measured PWM endpoint calibration. No sensor is bound in this candidate.
struct SliderValue {float mm=0;uint32_t at=0;bool valid=false;};
struct SliderProfile {
 bool verified=false; // physical calibration incl. error, timing, lost samples
 uint16_t maxAgeMs=20,maxSkewMs=10;
 // Project controller thresholds, not human force limits.
 float maxCouplingDeltaMm=.15f,maxStartDriftMm=.05f;
};
inline bool sliderQualified(const SliderProfile& p){
 return p.verified&&p.maxAgeMs>0&&p.maxAgeMs<=20&&p.maxSkewMs<=10&&
  std::isfinite(p.maxCouplingDeltaMm)&&p.maxCouplingDeltaMm>=.02f&&p.maxCouplingDeltaMm<=.2f&&
  std::isfinite(p.maxStartDriftMm)&&p.maxStartDriftMm>0&&p.maxStartDriftMm<=.05f;
}
inline bool sliderFresh(const SliderProfile& p,const SliderValue& v,uint32_t hallAt,uint32_t now){
 uint32_t ab=uint32_t(v.at-hallAt),ba=uint32_t(hallAt-v.at);
 return sliderQualified(p)&&v.valid&&std::isfinite(v.mm)&&v.mm>=0&&v.mm<=9&&
  uint32_t(now-v.at)<=p.maxAgeMs&&(ab<ba?ab:ba)<=p.maxSkewMs;
}
inline float lidTravelMm(float degrees){return 3.f*degrees*.017453292519943295f;}
}
