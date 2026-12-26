#pragma once
#include <cstdint>
#include <cmath>
// Heart rate and SpO2 from MAX30101 red/IR samples at 100 Hz, running on the host MCU
// (replaces the MAX32664 hub). Wellness estimate only: the SpO2 curve (a - b*R) must be
// calibrated against a reference oximeter before any number is shown as SpO2.
namespace rehber::health {
struct Biquad {
 float b0=1,b1=0,b2=0,a1=0,a2=0,z1=0,z2=0;
 float step(float x){float y=b0*x+z1;z1=b1*x-a1*y+z2;z2=b2*x-a2*y;return y;}
 static Biquad lowpass(float fc,float fs){float k=std::tan(3.14159265f*fc/fs),q=.7071f,n=1/(1+k/q+k*k);Biquad f;f.b0=k*k*n;f.b1=2*f.b0;f.b2=f.b0;f.a1=2*(k*k-1)*n;f.a2=(1-k/q+k*k)*n;return f;}
 static Biquad highpass(float fc,float fs){float k=std::tan(3.14159265f*fc/fs),q=.7071f,n=1/(1+k/q+k*k);Biquad f;f.b0=n;f.b1=-2*n;f.b2=n;f.a1=2*(k*k-1)*n;f.a2=(1-k/q+k*k)*n;return f;}
};
struct VitalsOutput {
 bool contact=false,motion=false,hrValid=false,spo2Valid=false;
 float bpm=0,spo2=0,perfusionIndex=0,ratio=0;uint8_t beats=0;
};
struct PpgConfig {
 float fs=100;
 uint32_t contactIrMin=30000;     // IR DC counts (18-bit) with skin contact at the default LED current
 float spo2A=110,spo2B=25;        // SpO2 = A - B*R (uncalibrated default; set from calibration)
 float motionG=.15f;              // accelerometer AC magnitude (g) that invalidates the window
 float minPi=.0008f;              // minimum perfusion index for a usable pulse
 float staleS=4;                  // no accepted beat for this long: the pulse is lost, the old number is not kept
};
class PpgVitals {
 PpgConfig c_;Biquad hpI_,hpI2_,lpI_,hpR_,hpR2_,lpR_,hpB_,lpB_;float dcI_=0,dcR_=0,ampEnv_=0,prev_=0,prev2_=0,lastB_=0;
 uint32_t n_=0,motionUntil_=0;float lastBeat_=0;uint32_t lastGood_=0;bool primed_=false;
 // 4 s history of the beat signal; its autocorrelation gives the dominant period, which sets
 // the refractory time (rejects dicrotic upstrokes at slow rates, keeps every beat at fast ones).
 static constexpr int hist=400;float h_[hist]{};int hn_=0;float period_=0,periodic_=0;
 void updatePeriod(){
  if(hn_<hist)return;
  int start=hn_%hist;float m=0;for(int i=0;i<hist;i++)m+=h_[i];
  m/=hist;
  auto x=[&](int i){return h_[(start+i)%hist]-m;};
  int lo=int(.25f*c_.fs),hi=int(2.1f*c_.fs);float best=-1;float r[256];
  periodic_=0;float e=0;for(int i=0;i<hist;i++)e+=x(i)*x(i);if(e<=0)return;
  for(int L=lo;L<=hi&&L<256;L++){float sum=0;for(int i=0;i+L<hist;i++)sum+=x(i)*x(i+L);r[L]=sum/e;if(r[L]>best)best=r[L];}
  if(best<.2f)return;
  for(int L=lo+1;L<hi&&L<255;L++)if(r[L]>=.8f*best&&r[L]>=r[L-1]&&r[L]>=r[L+1]){period_=L/c_.fs;periodic_=r[L]/(1-float(L)/hist);return;}}
 float rr_[8]{};uint8_t nrr_=0,beats_=0;
 // per-beat AC accumulation for SpO2: RMS of each channel (less noise bias than peak-to-peak)
 float minI_=1e9,maxI_=-1e9;float sI_=0,sR_=0,sIR_=0;float ratios_[8]{};uint8_t nrat_=0;
 VitalsOutput out_{};
 static float median(const float* v,uint8_t n){float t[8];for(uint8_t i=0;i<n;i++)t[i]=v[i];
  for(uint8_t i=1;i<n;i++)for(uint8_t j=i;j>0&&t[j]<t[j-1];j--){float x=t[j];t[j]=t[j-1];t[j-1]=x;}
  return n%2?t[n/2]:.5f*(t[n/2-1]+t[n/2]);}
 void push(float* buf,uint8_t& n,float v){if(n<8)buf[n++]=v;else{for(int i=0;i<7;i++)buf[i]=buf[i+1];buf[7]=v;}}
 void reset(){nrr_=nrat_=beats_=0;ampEnv_=0;out_.hrValid=out_.spo2Valid=false;}
 public:
 // Ratio path: 4th-order 0.5 Hz high-pass suppresses respiration, which modulates both channels
 // equally and would pull the red/IR ratio towards 1. Beat path: 2nd-order 0.3 Hz keeps the
 // 0.5-0.7 Hz fundamental of slow heart rates, so the 2nd harmonic cannot double the count.
 explicit PpgVitals(PpgConfig c={}):c_(c),hpI_(Biquad::highpass(.5f,c.fs)),hpI2_(Biquad::highpass(.5f,c.fs)),lpI_(Biquad::lowpass(4,c.fs)),
  hpR_(Biquad::highpass(.5f,c.fs)),hpR2_(Biquad::highpass(.5f,c.fs)),lpR_(Biquad::lowpass(4,c.fs)),
  hpB_(Biquad::highpass(.3f,c.fs)),lpB_(Biquad::lowpass(3,c.fs)){}
 const VitalsOutput& output()const{return out_;}
 float periodS()const{return period_;}
 float periodicity()const{return periodic_;}                        // how well the last 4 s repeat themselves at periodS (1 = exactly; corrected for the shorter overlap)
 void setCalibration(float a,float b){c_.spo2A=a;c_.spo2B=b;}
 // One sample (red, IR counts) plus the accelerometer AC magnitude in g for the same instant.
 const VitalsOutput& add(uint32_t red,uint32_t ir,float accelAcG=0){
  n_++;float fi=float(ir),fr=float(red);
  if(!primed_){dcI_=fi;dcR_=fr;primed_=true;}
  float a=1-std::exp(-1/(1.5f*c_.fs));dcI_+=(fi-dcI_)*a;dcR_+=(fr-dcR_)*a;
  float acI=-lpI_.step(hpI2_.step(hpI_.step(fi))),acR=-lpR_.step(hpR2_.step(hpR_.step(fr)));   // inverted: pulse peaks up
  // Beat signal: slope of the inverted, band-limited IR. The systolic upstroke is the one sharp
  // rise per beat; slow respiration drift is suppressed by the derivative (gain ~ frequency).
  float y=-lpB_.step(hpB_.step(fi)),b=(y-lastB_)*c_.fs;lastB_=y;
  out_.contact=dcI_>=c_.contactIrMin;
  if(accelAcG>c_.motionG)motionUntil_=n_+uint32_t(c_.fs*2);          // hold 2 s after motion
  out_.motion=int32_t(motionUntil_-n_)>0;
  if(!out_.contact||out_.motion){reset();hn_=0;period_=periodic_=0;prev2_=prev_=b;out_.beats=0;return out_;}
  h_[hn_%hist]=b;hn_++;if(hn_%int(c_.fs)==0)updatePeriod();
  if(n_<uint32_t(c_.fs*2)){prev2_=prev_;prev_=b;return out_;}        // filter settling
  minI_=std::fmin(minI_,acI);maxI_=std::fmax(maxI_,acI);sI_+=acI*acI;sR_+=acR*acR;sIR_+=acI*acR;
  ampEnv_*=std::exp(-1/(3.f*c_.fs));if(b>ampEnv_)ampEnv_=b;
  // beat = local maximum of the beat slope above 60 % of the envelope; refractory period
  // max(250 ms, 0.7 x autocorrelation period) rejects the dicrotic wave even at slow heart rates
  if(period_<=0){prev2_=prev_;prev_=b;return out_;}                // wait for the period estimate
  float refr=std::fmax(.25f,.7f*period_);
  bool peak=prev_>prev2_&&prev_>=b&&prev_>.6f*ampEnv_&&(float(n_-1)-lastBeat_)>=refr*c_.fs;
  if(peak){
   // sub-sample peak time by parabolic interpolation (10 ms samples are 3 % of a 180 bpm beat)
   float den=prev2_-2*prev_+b,off=den!=0?.5f*(prev2_-b)/den:0;if(off>.5f)off=.5f;if(off<-.5f)off=-.5f;
   float at=float(n_-1)+off,rr=(at-lastBeat_)/c_.fs;
   // accept only intervals consistent with the autocorrelation period (missed/extra beats rejected)
   if(lastBeat_>0&&rr>=.3f&&rr<=2.0f&&std::fabs(rr-period_)<=.3f*period_){push(rr_,nrr_,rr);beats_++;lastGood_=n_;
    float pi=(maxI_-minI_)/dcI_;
    // regression slope of red on IR AC (cov/var): uncorrelated channel noise does not inflate it
    if(pi>=c_.minPi&&sI_>0){float R=sIR_/sI_*dcI_/dcR_;push(ratios_,nrat_,R);out_.perfusionIndex=pi;}}
   lastBeat_=at;minI_=1e9;maxI_=-1e9;sI_=sR_=sIR_=0;}
  if(nrr_&&float(n_-lastGood_)>c_.staleS*c_.fs)reset();
  if(nrr_>=4){out_.bpm=60/median(rr_,nrr_);out_.hrValid=true;}
  if(nrat_>=4){out_.ratio=median(ratios_,nrat_);float s=c_.spo2A-c_.spo2B*out_.ratio;out_.spo2=s>100?100:s;out_.spo2Valid=s>=70;}
  out_.beats=beats_;prev2_=prev_;prev_=b;return out_;}
};
}
