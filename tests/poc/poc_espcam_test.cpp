// PoC v72: ESP32-CAM pin map, ADS1115 key ladder / cell voltage, PWM audio mapping.
#include "../../firmware/poc/EspCamBoard.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <initializer_list>
using namespace rehber::poc;
using namespace rehber::poc::espcam;
static unsigned checks=0,cases=0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line%d %s\n",__LINE__,#v);assert(v);}}while(0)
// ADS1115 count for a node voltage, with an ADS gain error (ratio) and offset in counts
static int16_t adsFor(float volts,float gain=1.f,float offset=0.f){
 float c=volts/125e-6f*gain+offset;if(c>32767.f)c=32767.f;if(c<0.f)c=0.f;return int16_t(std::lround(c));}
static float nodeV(float rKey,float rUp,float vdd){return rKey<0?vdd:vdd*rKey/(rKey+rUp);}   // rKey<0: open
int main(){
 // ---- pins ----
 {++cases;CHECK(allFreeAndDistinct());
  for(uint8_t p:{0,5,16,1,3,25,32})CHECK(!pinFree(p));                  // camera XCLK, data, PSRAM CS, UART0
  for(uint8_t p:{2,4,12,13,14,15})CHECK(pinFree(p));}                    // the SD-card pins we use
 // ---- ADS1115 -> 12-bit scale ----
 {++cases;CHECK(adsToAdc12(0)==0&&adsToAdc12(-5)==0);
  CHECK(adsToAdc12(26400)==4095);                                        // 3.300 V
  CHECK(adsToAdc12(32767)==4095);                                        // above 3.3 V clips
  CHECK(adsToAdc12(13200)==2048);                                        // 1.650 V
  uint16_t prev=0;for(int r=0;r<=26400;r+=37){uint16_t a=adsToAdc12(int16_t(r));CHECK(a>=prev);prev=a;}}   // monotone
 // ---- key ladder through the ADS: +/-20 % resistors, +/-1 % ADS gain, +/-40 count offset, 3.2..3.4 V rail ----
 {unsigned n=0;
  for(float tol:{.8f,1.f,1.2f})for(float tolUp:{.8f,1.f,1.2f})for(float g:{.99f,1.f,1.01f})for(float off:{-40.f,0.f,40.f})for(float vdd:{3.2f,3.3f,3.4f}){
   ++n;float up=10000*tolUp;
   CHECK(classifyAds(adsFor(nodeV(-1,up,vdd),g,off))==Key::None);
   CHECK(classifyAds(adsFor(nodeV(10000*tol,up,vdd),g,off))==Key::Read);
   CHECK(classifyAds(adsFor(nodeV(1000*tol,up,vdd),g,off))==Key::Stop);
   float both=1.f/(1.f/(10000*tol)+1.f/(1000*tol));
   CHECK(classifyAds(adsFor(nodeV(both,up,vdd),g,off))==Key::Stop);}  // both pressed: STOP wins
  cases+=n;}
 // debounced press through the ADS path, sampled every 5 ms
 {++cases;KeyLadder k;uint32_t t=0;Key got=Key::None;
  for(;t<15;t+=5)CHECK(k.sample(adsToAdc12(adsFor(3.3f)),t)==Key::None);
  for(;t<60;t+=5){Key e=k.sample(adsToAdc12(adsFor(1.65f)),t);if(e!=Key::None)got=e;}
  CHECK(got==Key::Read);}
 // ---- the converter goes silent (a loose wire, a supply dip, a part that holds the bus) ----
 {++cases;AdcWatch w;unsigned asks=0,frees=0;
  for(int i=0;i<1000;++i){w.answered();CHECK(w.step(uint32_t(i)*10)==AdcStep::Fine&&!w.lost());}      // answers: nothing extra on the bus
  w.answered();
  for(int i=1;i<=6000;++i){const AdcStep s=w.step(uint32_t(i)*10);asks+=s!=AdcStep::Fine;frees+=s==AdcStep::FreeBus;
   if(i<10)CHECK(s==AdcStep::Fine);                                                     // a conversion or two may be missed
   if(i==10)CHECK(asks==1);
   if(i==49)CHECK(!w.lost()&&frees==0);
   if(i==50)CHECK(w.lost()&&frees==1);}                                                 // half a second: keys go, bus is freed
  CHECK(w.lost()&&asks>=280&&asks<=320&&frees>=11&&frees<=13);                          // a minute: 5 tries/s, bus every 5 s
  for(uint32_t i=0;i<200000;++i){w.step(60010+i*10);CHECK(w.lost());}                             // the counter does not wrap to "fine"
  w.answered();CHECK(!w.lost()&&w.step(3000000)==AdcStep::Fine);
  // a bus that hangs slows the loop itself (up to 20 ms for each transfer): a key held then must still go after half a second
  for(const uint32_t stepMs:{10u,20u,50u,120u})for(const uint32_t from:{1000u,0xffffff00u}){++cases;AdcWatch h;h.answered();uint32_t t=from,lostMs=0;unsigned freed=0;
   for(int i=0;i<200&&!lostMs;++i){freed+=h.step(t)==AdcStep::FreeBus;if(h.lost())lostMs=t-from;t+=stepMs;}
   CHECK(freed==1&&lostMs>=490&&lostMs<=(stepMs>50?1200u:550u));}
  {AdcWatch h;h.answered();for(int i=0;i<9;++i)h.step(uint32_t(i)*10);h.step(5000);CHECK(h.lost());                       // ten silent steps and the time are over
   AdcWatch g;g.answered();for(int i=0;i<4;++i)g.step(uint32_t(i)*10);g.step(5000);CHECK(!g.lost());}}                    // a loop held up by something else
 // ---- cell voltage ----
 {++cases;CHECK(cellMilliVolts(adsFor(2.1f))==4200);CHECK(cellMilliVolts(adsFor(1.75f))==3500);CHECK(cellMilliVolts(-3)==0);
  CHECK(std::abs(int(cellMilliVolts(adsFor(1.85f,1.01f)))-3700)<=40);}                 // 1 % gain error -> < 40 mV
 // ---- PWM audio ----
 {++cases;CHECK(audioDuty(0)==512);CHECK(audioDuty(32767)==1023);CHECK(audioDuty(-32768)==0);
  CHECK(audioDuty(16384,512)==1023);CHECK(audioDuty(-16384,512)==0);                   // 2x gain clips cleanly
  CHECK(audioDuty(8192,128)==512+64);                                                   // 0.5x gain
  uint16_t prev=0;for(int s=-32768;s<=32767;s+=97){uint16_t d=audioDuty(int16_t(s));CHECK(d>=prev&&d<=1023);prev=d;}}
 std::printf("poc_espcam_test: %u scenarios, %u checks passed\n",cases,checks);
}
