// PoC (v68): servo drum adapter over the DrumMotion trajectory, and the one-pin READ/STOP ladder.
#include "../../firmware/poc/ServoDrum.h"
#include "../../firmware/poc/KeyLadder.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <initializer_list>
using namespace rehber::poc;
static unsigned checks=0,cases=0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line%d %s\n",__LINE__,#v);assert(v);}}while(0)
static float adcFor(float rKey,float rUp=10000){return rKey<0?4095.f:4095.f*rKey/(rKey+rUp);}   // rKey<0: open
int main(){
 // ---- servo drum ----
 float sweepS=0;
 {++cases;ServoDrum d;CHECK(d.pulseForDeg(0)==1500&&d.pulseForDeg(45)==2000&&d.pulseForDeg(-45)==1000);
  CHECK(d.frame(0)==0);                                                // idle: no pulses
  CHECK(d.moveTo(-45,0));uint16_t last=0;uint32_t t=0;bool done=false;
  for(t=20000;t<3000000;t+=20000){uint16_t p=d.frame(t);
   if(p){CHECK(p>=1000&&p<=1500);if(last)CHECK(p<=last);last=p;}       // monotone toward -45
   if(!d.motion().moving()&&!done){done=true;sweepS=t*1e-6f;}
   if(done&&p==0)break;}
  CHECK(last==1000&&done);
  CHECK(t*1e-6f-sweepS<=.25f+.021f);                                   // pulses stop after the settle time
  CHECK(d.moveTo(45,t));uint32_t t0=t;
  for(t+=20000;;t+=20000){d.frame(t);if(!d.motion().moving())break;}
  sweepS=(t-t0)*1e-6f;CHECK(sweepS<=.443f+.02f+1e-4f);                // v61 profile (0.443 s) + one 20 ms servo frame
  CHECK(std::fabs(d.motion().angleDeg()-45)<.05f);}
 {++cases;ServoDrum d;CHECK(!d.moveTo(60,0)&&d.motion().fault()==rehber::mechanics::DrumFault::Range);}
 {++cases;ServoDrum d;CHECK(d.moveTo(45,0));uint32_t t=0;for(;t<200000;t+=20000)d.frame(t);d.stop(t);
  float a=d.motion().angleDeg();for(;d.motion().moving();t+=20000)d.frame(t);CHECK(d.motion().angleDeg()<45&&d.motion().angleDeg()>=a);}   // STOP ends short of the target
 {++cases;for(uint32_t t0:{0u,0u-300000u,0u-400000u}){   // micros() starts over every 71.6 minutes: the same pulses
  ServoDrum d;CHECK(d.moveTo(45,t0));unsigned pulses=0;for(uint32_t k=0;k<1500000;k+=20000)pulses+=d.frame(t0+k)!=0;
  static unsigned want=0;if(!want)want=pulses;CHECK(pulses==want&&std::fabs(d.motion().angleDeg()-45)<.05f);}}
 {++cases;ServoMap m;m.sign=-1;m.centerUs=1480;ServoDrum d(m);CHECK(d.pulseForDeg(45)==980&&d.pulseForDeg(-45)==1980);   // reversed + trimmed
  m.usPerDeg=14;ServoDrum e(m);CHECK(e.pulseForDeg(-45)==2100&&e.pulseForDeg(45)==900);}                                   // clamped to the stops
 // ---- key ladder: +/-20 % resistors, +/-60 count ADC noise ----
 for(float tol:{.8f,1.f,1.2f})for(float up:{.8f,1.f,1.2f})for(int noise:{-60,0,60}){++cases;
  auto c=[&](float r){float a=adcFor(r<0?r:r*tol,10000*up)+noise;return KeyLadder::classify(uint16_t(a<0?0:a>4095?4095:a));};
  CHECK(c(-1)==Key::None);CHECK(c(10000)==Key::Read);CHECK(c(1000)==Key::Stop);CHECK(c(1/(1/10000.f+1/1000.f))==Key::Stop);}   // both = STOP
 {++cases;KeyLadder k;uint32_t t=0;Key ev=Key::None;
  for(;t<15;t++)CHECK(k.sample(2048,t)==Key::None);                    // READ held 15 ms: not yet
  for(;t<40&&ev==Key::None;t++)ev=k.sample(2048,t);
  CHECK(ev==Key::Read&&t<=22);
  for(;t<60;t++)CHECK(k.sample(2048,t)==Key::None);                    // held: one event only
  for(;t<100&&ev!=Key::Stop;t++)ev=k.sample(340,t);
  CHECK(ev==Key::Stop);   // STOP added while READ held
  for(int i=0;i<100;i++)CHECK(k.sample(i%2?4095:2048,t++)==Key::None);  // bounce never fires
  for(int i=0;i<30;i++)k.sample(4095,t++);
  CHECK(k.state()==Key::None);}
 std::printf("{\"servo_sweep_s\":%.3f,\"servo_us_at_pm45\":[1000,2000],\"ladder_levels_adc\":{\"none\":4095,\"read\":%.0f,\"stop\":%.0f,\"both\":%.0f},\"scenarios\":%u,\"assertions\":%u}\n",
  sweepS,adcFor(10000),adcFor(1000),adcFor(1/(1/10000.f+1/1000.f)),cases,checks);
}
