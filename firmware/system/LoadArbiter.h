#pragma once
#include <cstdint>
// v63: who may draw current when. One 270 mAh cell feeds the modem, ESP32-S3, camera, drum stepper,
// user ERM and speech amplifier; two rules keep them from fighting:
//  1. Image: while the camera exposes a frame, the drum must be still and the ERM off (both blur
//     the picture); a capture waits until both have stopped.
//  2. Current: the sum of estimated peak currents stays within the cell's pulse limit. The modem's
//     LTE bursts cannot be delayed, so when one starts, in this order until the sum fits: speech drops
//     to half power, the drum pauses (DrumMotion::stop() ramps it down), speech pauses. Bursts are
//     short; the caller resumes paused loads by requesting them again.
// Peak currents are planning estimates from the battery side, to be replaced by measurements.
namespace rehber::system {
enum class Load:uint8_t {Base,Modem,Speech,Haptic,Drum,Camera,Count};
enum class Decision:uint8_t {Grant,GrantReduced,Defer};
struct LoadBudget {
 uint16_t peakMa[uint8_t(Load::Count)]={90,350,250,90,130,140};  // base = ESP32-S3 + sensors awake
 uint16_t limitMa=600;                                            // ~2C pulses on a 270 mAh cell
};
struct Throttle{bool speechReduced=false,drumPaused=false,speechPaused=false;};
class LoadArbiter {
 LoadBudget b_;bool on_[uint8_t(Load::Count)]{};bool reduced_=false;
 uint16_t peak(Load l)const{return b_.peakMa[uint8_t(l)];}
 uint16_t speechMa()const{return reduced_?uint16_t(peak(Load::Speech)/2):peak(Load::Speech);}
 public:
 explicit LoadArbiter(LoadBudget b={}):b_(b){on_[uint8_t(Load::Base)]=true;}
 bool active(Load l)const{return on_[uint8_t(l)];}
 bool speechReduced()const{return reduced_;}
 uint16_t drawMa()const{uint16_t s=0;for(uint8_t i=0;i<uint8_t(Load::Count);i++)if(on_[i])s+=Load(i)==Load::Speech?speechMa():b_.peakMa[i];return s;}
 Decision request(Load l){
  if(l==Load::Base||l==Load::Modem||on_[uint8_t(l)])return Decision::Grant;
  // rule 1: image
  if((l==Load::Drum||l==Load::Haptic)&&active(Load::Camera))return Decision::Defer;
  if(l==Load::Camera&&(active(Load::Drum)||active(Load::Haptic)))return Decision::Defer;
  // rule 2: current
  uint16_t now=drawMa();
  if(now+peak(l)<=b_.limitMa){on_[uint8_t(l)]=true;if(l==Load::Speech)reduced_=false;return Decision::Grant;}
  if(l==Load::Speech&&now+peak(l)/2<=b_.limitMa){on_[uint8_t(l)]=true;reduced_=true;return Decision::GrantReduced;}
  return Decision::Defer;}
 void release(Load l){if(l!=Load::Base){on_[uint8_t(l)]=false;if(l==Load::Speech)reduced_=false;}}
 // The modem reports its bursts; they are admitted unconditionally and others make room.
 Throttle modemBurst(bool on){
  Throttle t;on_[uint8_t(Load::Modem)]=on;
  if(!on){if(active(Load::Speech)&&drawMa()-speechMa()+peak(Load::Speech)<=b_.limitMa)reduced_=false;return t;}
  if(drawMa()>b_.limitMa&&active(Load::Speech)&&!reduced_){reduced_=true;t.speechReduced=true;}
  if(drawMa()>b_.limitMa&&active(Load::Drum)){on_[uint8_t(Load::Drum)]=false;t.drumPaused=true;}
  if(drawMa()>b_.limitMa&&active(Load::Speech)){on_[uint8_t(Load::Speech)]=false;reduced_=false;t.speechPaused=true;}
  t.speechReduced=t.speechReduced||reduced_;return t;}   // without speech/drum the worst case is base+modem+camera = 580 mA
};
}
