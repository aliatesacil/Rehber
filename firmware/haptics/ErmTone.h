#pragma once
#include <cstdint>
#include <cmath>
// User haptic motor (307-105 ERM, separate from the camera drive) at a chosen vibration
// frequency. An ERM vibrates at its rotation speed, so the frequency is set by the average
// motor voltage = PWM duty x battery voltage, with a full-power kick to spin up quickly.
// Datasheet (Precision Microdrives 307-105): 14,000 rpm (233 Hz) at 3.0 V, start 1.55 V,
// max 3.6 V, rise 62.5 ms. The PWM carrier (>= 20 kHz) is far above the felt tone.
namespace rehber::haptics {
struct ErmModel {
 float hzPerVolt=105.9f;    // (233 Hz) / (3.0 V - 0.8 V): linear speed model above V0
 float v0=.8f;              // back-EMF/friction offset of the speed line
 float startV=1.55f,maxV=3.6f;
 float tauMs=32;            // first-order speed time constant (rise 62.5 ms to ~86 %)
 float hzAt(float v)const{return v<=v0?0:hzPerVolt*(v-v0);}
 float voltsFor(float hz)const{return hz/hzPerVolt+v0;}
};
enum class ToneFault:uint8_t {None,Range,Battery};
class ErmTone {
 ErmModel m_;float target_=0,est_=0;uint32_t until_=0,last_=0;bool on_=false;ToneFault fault_=ToneFault::None;
 public:
 static constexpr float minHz=90,maxHz=230;   // usable band inside 1.55..3.6 V
 explicit ErmTone(ErmModel m={}):m_(m){}
 ToneFault fault()const{return fault_;}
 bool active()const{return on_;}
 float estimatedHz()const{return est_;}
 bool start(float hz,uint32_t durationMs,uint32_t nowMs){
  if(hz<minHz||hz>maxHz||durationMs==0){fault_=ToneFault::Range;return false;}
  target_=hz;until_=nowMs+durationMs;last_=nowMs;on_=true;fault_=ToneFault::None;return true;}
 void stop(){on_=false;target_=0;}
 // Returns PWM duty in permille for this control tick (call every 1..5 ms).
 uint16_t poll(uint32_t nowMs,uint16_t batteryMv){
  float dt=float(nowMs-last_);last_=nowMs;float vb=batteryMv*1e-3f;
  float vapplied=0;uint16_t duty=0;
  if(on_&&int32_t(nowMs-until_)>=0)on_=false;
  if(on_){
   if(vb<m_.startV+.3f){fault_=ToneFault::Battery;on_=false;}
   else{
    float vss=m_.voltsFor(target_);if(vss>m_.maxV)vss=m_.maxV;
    // Kick: full (but <= maxV) drive while the estimated speed is below 90 % of target.
    float v=est_<.9f*target_?m_.maxV:vss;if(v>vb)v=vb;
    float d=v/vb;if(d>1)d=1;duty=uint16_t(std::floor(d*1000));vapplied=duty*1e-3f*vb;}   // floor: never above maxV
  }
  // Speed observer (same first-order model as the plant) for the kick decision.
  float hzSS=m_.hzAt(vapplied);est_+=(hzSS-est_)*(1-std::exp(-dt/m_.tauMs));
  return duty;}
};
// Vibration frequency from the wrist accelerometer (LIS2DW12 at 1600 Hz): normalised
// autocorrelation peak with parabolic refinement. Used to calibrate each motor once.
class VibFrequency {
 public:
 static float estimate(const float* x,int n,float fs,float fmin=60,float fmax=400){
  if(n<64)return 0;
  float mean=0;for(int i=0;i<n;i++)mean+=x[i];
  mean/=n;
  int lagMin=int(fs/fmax),lagMax=int(fs/fmin)+1;if(lagMax>=n/2)lagMax=n/2-1;
  auto r=[&](int L){double s=0,e0=0,e1=0;for(int i=0;i+L<n;i++){double a=x[i]-mean,b=x[i+L]-mean;s+=a*b;e0+=a*a;e1+=b*b;}return float(s/std::sqrt(e0*e1+1e-30));};
  int best=-1;float bv=-2;
  for(int L=lagMin;L<=lagMax;L++){float v=r(L);if(v>bv){bv=v;best=L;}}
  // prefer the first lag close to the global peak (avoid locking on 2x the period)
  for(int L=lagMin;L<best;L++){float v=r(L);if(v>.75f*bv&&v>=r(L-1)&&v>=r(L+1)){best=L;bv=v;break;}}
  if(best<=lagMin||best>=lagMax||bv<.3f)return 0;
  float a=r(best-1),b=bv,c=r(best+1),den=a-2*b+c,off=den!=0?.5f*(a-c)/den:0;
  return fs/(best+off);}
};
// Two-point calibration of hzPerVolt and v0 from measured tones at two average voltages.
struct ErmCalibrator {
 static bool fit(float v1,float hz1,float v2,float hz2,ErmModel& m){
  if(v2<=v1||hz2<=hz1||hz1<=0)return false;
  float k=(hz2-hz1)/(v2-v1),v0=v1-hz1/k;
  if(k<60||k>160||v0<.3f||v0>1.4f)return false;   // reject implausible fits
  m.hzPerVolt=k;m.v0=v0;return true;}
};
// Tone set for the user: distinct by >= 30 % (vibrotactile frequency JND is ~20-30 %).
struct ToneSet{static constexpr float low=100,mid=150,high=210;};
}
