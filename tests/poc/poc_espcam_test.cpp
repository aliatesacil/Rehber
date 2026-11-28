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
