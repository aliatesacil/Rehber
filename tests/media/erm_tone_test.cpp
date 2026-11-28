// User haptic tones on the 307-105 ERM: frequency accuracy across battery voltage and motor
// tolerance, spin-up time, voltage limit, distinct tones, range/battery faults.
#include "../../firmware/haptics/ErmTone.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <initializer_list>
using namespace rehber::haptics;
static unsigned checks=0,cases=0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line%d %s\n",__LINE__,#v);assert(v);}}while(0)
// Plant: a real motor that differs from the firmware model (gain, offset, time constant).
struct Motor{float k,v0,tau,hz=0;void step(float v,float dt){float ss=v<=v0?0:k*(v-v0);hz+=(ss-hz)*(1-std::exp(-dt/tau));}};
struct Result{float steadyHz,riseMs,maxAvgV;};
// Rise = time to 85 % of the motor's own steady tone (accuracy is checked separately).
static Result play(float hz,uint16_t mv,Motor mot,uint32_t ms=400,ErmModel model={}){
 ErmTone t(model);CHECK(t.start(hz,ms,0));Result r{0,-1,0};float acc=0;int n=0;static float trace[2000];
 for(uint32_t now=1;now<=ms;now++){uint16_t d=t.poll(now,mv);float v=d*1e-3f*mv*1e-3f;r.maxAvgV=std::fmax(r.maxAvgV,v);mot.step(v,1);
  trace[now]=mot.hz;if(now>ms-100){acc+=mot.hz;n++;}}
 r.steadyHz=acc/n;
 for(uint32_t now=1;now<=ms;now++)if(trace[now]>=.85f*r.steadyHz){r.riseMs=float(now);break;}
 return r;}
// Accelerometer view of the motor: 1600 Hz samples of an unbalanced-mass sine with a 2nd
// harmonic, wrist noise and 12-bit quantisation; returns the estimated tone.
static float measure(Motor mot,float volts,uint32_t seed){
 for(int i=0;i<400;i++)mot.step(volts,1);           // settle
 static float x[800];float ph=0;uint32_t s=seed;
 for(int i=0;i<800;i++){ph+=2*float(M_PI)*mot.hz/1600;s=s*1664525u+1013904223u;float n=((s>>9)/8388608.f-1)*.15f;
  float v=std::sin(ph)+.25f*std::sin(2*ph+.7f)+n;x[i]=std::round(v*512)/512;}
 return VibFrequency::estimate(x,800,1600);}
static ErmModel calibrate(Motor mot,uint32_t seed){
 ErmModel m;float v1=1.8f,v2=2.8f,f1=measure(mot,v1,seed),f2=measure(mot,v2,seed+7);CHECK(ErmCalibrator::fit(v1,f1,v2,f2,m));return m;}
int main(){
 float worstErr=0,worstRise=0,maxV=0,worstCal=0,worstRiseCal=0;
 for(float hz:{90.f,100.f,150.f,210.f,230.f})for(uint16_t mv:{3400,3800,4350})for(float kf:{.9f,1.f,1.1f})for(float v0:{.65f,.8f,.95f})for(float tau:{25.f,32.f,45.f}){
  ++cases;Result r=play(hz,mv,Motor{105.9f*kf,v0,tau});float err=std::fabs(r.steadyHz-hz)/hz;
  worstErr=std::fmax(worstErr,err);worstRise=std::fmax(worstRise,r.riseMs);maxV=std::fmax(maxV,r.maxAvgV);
  ErmModel cal=calibrate(Motor{105.9f*kf,v0,tau},uint32_t(hz*31+mv+kf*1000+v0*100+tau));Result rc=play(hz,mv,Motor{105.9f*kf,v0,tau},400,cal);
  float errc=std::fabs(rc.steadyHz-hz)/hz;worstCal=std::fmax(worstCal,errc);
  CHECK(errc<=.05f);          // after the one-time accelerometer calibration (uncalibrated is reported)
  worstRiseCal=std::fmax(worstRiseCal,rc.riseMs);CHECK(rc.riseMs>0&&rc.riseMs<=90&&rc.maxAvgV<=3.6f+1e-3f);   // datasheet rise 62.5 ms; slow-tau motors up to 90 ms
  CHECK(r.riseMs>0&&r.riseMs<=90);
  CHECK(r.maxAvgV<=3.6f+1e-3f);}  // never above the motor's 3.6 V rating
 // With the nominal motor the tone is accurate.
 for(float hz:{100.f,150.f,210.f}){++cases;Result r=play(hz,3800,Motor{105.9f,.8f,32});CHECK(std::fabs(r.steadyHz-hz)/hz<=.02f);}
 // Low / mid / high stay distinguishable even at opposite tolerance corners.
 {++cases;Motor a{105.9f*1.1f,.65f,25},b{105.9f*.9f,.95f,45};ErmModel ca=calibrate(a,1),cb=calibrate(b,2);
  Result lo=play(ToneSet::low,3400,a,400,ca),mi=play(ToneSet::mid,4350,b,400,cb);
  Result mi2=play(ToneSet::mid,3400,a,400,ca),hi=play(ToneSet::high,4350,b,400,cb);
  CHECK(mi.steadyHz/lo.steadyHz>=1.2f&&hi.steadyHz/mi2.steadyHz>=1.2f);
  std::printf("{\"low_mid_ratio_worst\":%.2f,\"mid_high_ratio_worst\":%.2f,",mi.steadyHz/lo.steadyHz,hi.steadyHz/mi2.steadyHz);}
 // v62 prototype spec for a generic 3 V coin ERM: >= 11,000 rpm (183 Hz) at 3.0 V, time constant <= 50 ms.
 // After the one-time calibration every ToneSet tone stays within 5 %, under 3.6 V, and rises in <= 110 ms.
 float worstGeneric=0,worstGenericRise=0;
 for(float hz3:{183.f,200.f,217.f})for(float v0:{.6f,.8f,1.0f})for(float tau:{30.f,50.f})for(float hz:{ToneSet::low,ToneSet::mid,ToneSet::high})for(uint16_t mv:{3400,4350}){
  ++cases;Motor m{hz3/(3.f-v0),v0,tau};ErmModel cal=calibrate(m,uint32_t(hz3*7+v0*100+tau+hz));Result r=play(hz,mv,m,400,cal);
  float e=std::fabs(r.steadyHz-hz)/hz;worstGeneric=std::fmax(worstGeneric,e);worstGenericRise=std::fmax(worstGenericRise,r.riseMs);
  CHECK(e<=.05f&&r.riseMs>0&&r.riseMs<=110&&r.maxAvgV<=3.6f+1e-3f);}
 std::printf("\"generic_coin_worst_error_pct\":%.1f,\"generic_coin_worst_rise_ms\":%.0f,",worstGeneric*100,worstGenericRise);
 for(float hz:{90.f,120.f,233.f,290.f}){++cases;float x[800];float ph=0;for(int i=0;i<800;i++){ph+=2*float(M_PI)*hz/1600;x[i]=std::sin(ph)+.3f*std::sin(2*ph);}
  CHECK(std::fabs(VibFrequency::estimate(x,800,1600)-hz)/hz<=.01f);}
 {++cases;ErmModel m;CHECK(!ErmCalibrator::fit(2,100,1.5f,80,m));CHECK(!ErmCalibrator::fit(1.8f,10,3.2f,400,m));}
 {++cases;ErmTone t;CHECK(!t.start(60,100,0)&&t.fault()==ToneFault::Range);CHECK(!t.start(300,100,0));}
 {++cases;ErmTone t;CHECK(t.start(150,100,0));CHECK(t.poll(1,1700)==0&&t.fault()==ToneFault::Battery&&!t.active());}
 {++cases;ErmTone t;CHECK(t.start(150,50,0));for(uint32_t n=1;n<50;n++)t.poll(n,3800);CHECK(t.poll(50,3800)==0&&!t.active());}   // ends on time
 {++cases;ErmTone t;CHECK(t.start(150,500,0));t.poll(1,3800);t.stop();CHECK(t.poll(2,3800)==0);}
 std::printf("\"uncalibrated_worst_error_pct\":%.1f,\"calibrated_worst_error_pct\":%.1f,\"worst_rise_to_85pct_ms\":%.0f,\"calibrated_worst_rise_ms\":%.0f,\"max_avg_motor_V\":%.2f,\"scenarios\":%u,\"assertions\":%u}\n",worstErr*100,worstCal*100,worstRise,worstRiseCal,maxV,cases,checks);
}
