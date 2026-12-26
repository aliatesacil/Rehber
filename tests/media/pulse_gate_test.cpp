// When may a pulse number be spoken? Synthetic signals only: nothing here was measured on a wrist.
#include "../../firmware/health/PulseGate.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <thread>
#include <vector>
using namespace rehber::health;
static unsigned checks=0,bad=0;
#define CHECK(v) do{++checks;if(!(v)){++bad;std::printf("FAIL line %d: %s\n",__LINE__,#v);}}while(0)
struct Rng{uint32_t s;float u(){s=s*1664525u+1013904223u;return(s>>8)/16777216.f;}float n(){float a=u()+1e-7f,b=u();return std::sqrt(-2*std::log(a))*std::cos(6.2831853f*b);}};
static float pulse(float ph){auto g=[](float x,float m,float s){return std::exp(-.5f*(x-m)*(x-m)/(s*s));};return g(ph,.18f,.07f)+.35f*g(ph,.45f,.08f);}
// one measurement of up to 30 s; the pulse vanishes at stopAt. Returns the spoken number (0 = none) and the second it came.
struct Run{uint16_t bpm=0;float at=0;};
static Run measure(float bpm,float pi,uint32_t seed,float stopAt=1e9f,float motionG=0){
 Rng r{seed};PpgVitals v;PulseGate g;float ph=r.u(),period=60/bpm;
 for(int i=0;i<3000;i++){float t=i*.01f;ph+=.01f/period;if(ph>=1){ph-=1;period=60/bpm*(1+.03f*r.n());}
  float p=t<stopAt?pi*pulse(ph):0;
  uint32_t ir=uint32_t(std::lround(120000*(1+.01f*std::sin(6.2831853f*.25f*t)-p+.0008f*r.n())))&0x3FFFF;
  if(uint16_t n=g.add(v.add(ir,ir,motionG),v.periodS(),v.periodicity()))return{n,t};}
 return{};}
struct Tally{int n=0,said=0,wrong=0;float worst=0,slowest=0;};
static Tally many(float pi,int seeds){
 const float bpms[]={45,55,65,75,90,110,130,150};Tally part[8];std::vector<std::thread> pool;
 for(int k=0;k<8;k++)pool.emplace_back([&,k]{for(int s=0;s<seeds;s++){Tally&T=part[k];T.n++;Run r=measure(bpms[k],pi,uint32_t(501+s*7919+bpms[k]*13));if(!r.bpm)continue;
   T.said++;float e=pi>0?std::fabs(r.bpm-bpms[k]):999;T.wrong+=e>5;T.worst=std::fmax(T.worst,e);T.slowest=std::fmax(T.slowest,r.at);}});
 for(auto&t:pool)t.join();
 Tally a;for(auto&p:part){a.n+=p.n;a.said+=p.said;a.wrong+=p.wrong;a.worst=std::fmax(a.worst,p.worst);a.slowest=std::fmax(a.slowest,p.slowest);}return a;}
int main(){
 Tally none=many(0,60);CHECK(none.said<=none.n/200);                       // no pulse (table, cloth): no number
 Tally strong=many(.012f,40);CHECK(strong.said==strong.n&&strong.wrong==0);
 Tally weak=many(.004f,40);CHECK(weak.wrong==0);                          // weak: silence is allowed, a wrong number is not
 std::printf("no pulse %d/%d, strong %d/%d (worst error %.1f, slowest %.0f s), weak %d/%d (wrong %d)\n",none.said,none.n,strong.said,strong.n,strong.worst,strong.slowest,weak.said,weak.n,weak.wrong);
 CHECK(measure(72,.012f,5,6).bpm==0);                                       // the pulse vanishes after 6 s: the old number is not spoken
 CHECK(measure(72,.012f,5,1e9f,.5f).bpm==0);                                // arm moving all the time
 {Rng r{3};PpgVitals v;VitalsOutput o;float ph=0;int lost=-1;              // PpgVitals itself forgets a pulse that has stopped
  for(int i=0;i<3000;i++){ph+=.012f;if(ph>=1)ph-=1;float p=i<1500?.012f*pulse(ph):0;uint32_t ir=uint32_t(std::lround(120000*(1-p+.0002f*r.n())));o=v.add(ir,ir);if(i==1499)CHECK(o.hrValid);if(i>1500&&lost<0&&!o.hrValid)lost=i-1500;}
  CHECK(lost>0&&lost<=600);}
 {PulseGate g;VitalsOutput o;o.contact=o.hrValid=true;o.bpm=72;int first=0;for(int i=1;i<=2000&&!first;i++)if(g.add(o,60/72.f,.95f))first=i;CHECK(first==1200);   // never before 12 s
  g.reset();o.bpm=205;for(int i=0;i<2000;i++)CHECK(!g.add(o,60/205.f,.95f));}   // out of the range the clips can say
 std::printf("pulse_gate_test: %u checks, %u failed\n",checks,bad);return bad!=0;}
