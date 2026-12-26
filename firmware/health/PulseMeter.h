#pragma once
#include <cstdint>
#include "Max30101.h"
#include "PulseGate.h"
// One pulse measurement on the v14 board's skin-side MAX30101: infrared only, 100 samples a second, the light set to the skin,
// the number held back until PulseGate lets it through. The caller sets the time limit (PocRuntime::startPulse).
// Values that come from data sheets and synthetic signals, not from a wrist: light limits, contact level.
namespace rehber::health {
class PulseMeter {
 public:
 static constexpr uint8_t kStartLight=0x24,kMaxLight=0xAA;   // 7.2 mA, 34 mA (0.2 mA a step)
 explicit PulseMeter(Max30101Bus& b):bus_(b),chip_(b){}
 bool begin(uint32_t nowMs){
  changes_=fails_=0;bpm_=0;lastMs_=nowMs;
  return chip_.begin()&&light(kStartLight);}
 void step(uint32_t nowMs,float motionG){
  if(bpm_||lost()||uint32_t(nowMs-lastMs_)<60)return;
  lastMs_=nowMs;
  PpgSample s[32];const size_t n=chip_.readFifo(s,32);
  if(!n){if(fails_<255)fails_++;return;}
  fails_=0;
  for(size_t i=0;i<n&&!bpm_;i++){
   const VitalsOutput& o=vitals_.add(s[i].ir,s[i].ir,motionG);
   contact_=o.contact;bpm_=gate_.add(o,vitals_.periodS(),vitals_.periodicity());
   sum_+=s[i].ir;
   if(++seen_==25){                                                   // every quarter second: is the light right?
    const float level=float(sum_)/25/262143;sum_=0;seen_=0;
    const float perStep=level/float(light_);
    if(changes_<8&&(level>.85f||(level<.30f&&light_<kMaxLight&&perStep*kStartLight>=.08f))){
     const float want=.55f/perStep;
     light(uint8_t(want<1?1:want>kMaxLight?kMaxLight:want));changes_++;return;}}}}
 uint16_t bpm()const{return bpm_;}
 bool contact()const{return contact_;}
 bool lost()const{return fails_>=8;}                                  // half a second without a sample
 void stop(){chip_.shutdown();}
 private:
 bool light(uint8_t pa){                                               // a new light is a new signal: start again
  light_=pa;sum_=0;seen_=0;contact_=false;
  PpgConfig c;c.contactIrMin=uint32_t(.08f*262143*pa/kStartLight);
  vitals_=PpgVitals(c);gate_.reset();
  const uint8_t zero=0;
  return chip_.setLedCurrents(0,pa)&&bus_.write(Max30101::FifoWrPtr,&zero,1)&&bus_.write(Max30101::OvfCounter,&zero,1)&&bus_.write(Max30101::FifoRdPtr,&zero,1);}
 Max30101Bus& bus_;Max30101 chip_;PpgVitals vitals_;PulseGate gate_;
 uint32_t lastMs_=0;uint64_t sum_=0;uint16_t bpm_=0;uint8_t light_=kStartLight,seen_=0,changes_=0,fails_=0;bool contact_=false;
};
}
