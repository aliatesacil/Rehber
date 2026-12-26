#pragma once
#include <cstdint>
#include <cmath>
#include "PpgVitals.h"
// Decides when a pulse number may be spoken. PpgVitals alone finds "beats" in plain noise: on synthetic signals without a pulse
// it called a number valid in 193-200 of 200 runs. A number passes only when, over the last 5 seconds, it moved by at most
// 5 bpm, agreed with the period of the wave within 10 %, and the wave repeated itself (corrected autocorrelation >= 0.8).
// The limits come from synthetic signals (tests/media/pulse_gate_test.cpp); they must be checked again on wrists.
// Not a medical device: no judgement ("normal", "high") is ever made from the number, and it never starts or stops an SOS.
namespace rehber::health {
struct PulseGateConfig {
 float fs=100;
 float spreadBpm=5,periodAgree=.10f,minPeriodicity=.8f;
 uint32_t minSamples=1200;          // the filters and the 4 s history must settle first
 float minBpm=30,maxBpm=199;        // what the number clips can say
};
class PulseGate {
 static constexpr uint8_t kSeconds=5;
 PulseGateConfig c_;float bpm_[kSeconds]{};uint8_t good_=0;uint32_t n_=0;
 public:
 explicit PulseGate(PulseGateConfig c={}):c_(c){}
 void reset(){good_=0;n_=0;}
 // Every sample; returns the number once it may be spoken, else 0.
 uint16_t add(const VitalsOutput& o,float periodS,float periodicity){
  n_++;
  if(!o.contact||o.motion){good_=0;return 0;}
  if(n_%uint32_t(c_.fs))return 0;                                   // once a second
  const bool fits=o.hrValid&&periodS>0&&periodicity>=c_.minPeriodicity&&o.bpm>=c_.minBpm&&o.bpm<=c_.maxBpm&&
                  std::fabs(60/periodS-o.bpm)<=c_.periodAgree*o.bpm;
  if(!fits){good_=0;return 0;}
  for(uint8_t i=kSeconds-1;i>0;i--)bpm_[i]=bpm_[i-1];
  bpm_[0]=o.bpm;if(good_<kSeconds)good_++;
  if(good_<kSeconds||n_<c_.minSamples)return 0;
  float lo=bpm_[0],hi=bpm_[0];for(float b:bpm_){lo=std::fmin(lo,b);hi=std::fmax(hi,b);}
  return hi-lo<=c_.spreadBpm?uint16_t(std::lround(o.bpm)):0;
 }
};
}
