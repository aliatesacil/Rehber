// MAX30101 driver (mock I2C) and HR/SpO2 algorithm on synthetic but realistic PPG:
// systolic + dicrotic wave, heart-rate variability, respiration baseline, noise, 18-bit ADC.
#include "../../firmware/health/Max30101.h"
#include "../../firmware/health/PpgVitals.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <initializer_list>
#include <vector>
using namespace rehber::health;
static unsigned checks=0,cases=0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line%d %s\n",__LINE__,#v);assert(v);}}while(0)
struct Rng{uint32_t s;float u(){s=s*1664525u+1013904223u;return(s>>8)/16777216.f;}float n(){float a=u()+1e-7f,b=u();return std::sqrt(-2*std::log(a))*std::cos(6.2831853f*b);}};
// Pulse shape over one beat phase 0..1 (systolic Gaussian + dicrotic Gaussian), peak ~1.
static float pulse(float ph){auto g=[](float x,float m,float s){return std::exp(-.5f*(x-m)*(x-m)/(s*s));};return g(ph,.18f,.07f)+.35f*g(ph,.45f,.08f);}
struct Signal{std::vector<uint32_t> red,ir;std::vector<float> acc;};
static Signal make(float bpm,float spo2,float seconds,uint32_t seed,float pi=.012f,float noise=.0006f,float motionFrom=-1,float motionTo=-1){
 Signal s;Rng r{seed};float R=(110-spo2)/25,dcI=120000,dcR=90000,ph=0,t=0,dt=.01f,period=60/bpm;
 for(int i=0;i<int(seconds*100);i++,t+=dt){
  ph+=dt/period;if(ph>=1){ph-=1;period=60/bpm*(1+.03f*r.n());}           // HRV ~3 %
  float resp=.01f*std::sin(6.2831853f*.25f*t),p=pulse(ph);
  bool moving=t>=motionFrom&&t<motionTo;float art=moving?.05f*std::sin(6.2831853f*1.7f*t)+.03f*r.n():0;
  float ir=dcI*(1+resp-pi*p+noise*r.n()+art),red=dcR*(1+resp-pi*R*p+noise*r.n()+art);
  s.ir.push_back(uint32_t(std::lround(ir))&0x3FFFF);s.red.push_back(uint32_t(std::lround(red))&0x3FFFF);s.acc.push_back(moving?.4f:.01f);}
 return s;}
struct Mock:Max30101Bus{
 uint8_t reg[256]{};std::vector<uint8_t> fifo;size_t fifoPos=0;int resetPolls=2;bool fail=false;std::vector<std::pair<uint8_t,uint8_t>> writes;
 bool write(uint8_t r,const uint8_t* d,size_t n)override{if(fail)return false;for(size_t i=0;i<n;i++){reg[r]=d[i];writes.push_back({r,d[i]});}if(r==0x09&&(d[0]&0x40))reg[0x09]=0x40;return true;}
 bool read(uint8_t r,uint8_t* d,size_t n)override{if(fail)return false;
  if(r==0x07){for(size_t i=0;i<n;i++)d[i]=fifo[fifoPos++];return true;}
  if(r==0x09&&reg[0x09]&0x40&&--resetPolls<=0)reg[0x09]=0;
  std::memcpy(d,reg+r,n);return true;}
 void delayMs(uint32_t)override{}
};
int main(){
 // ---- driver ----
 {++cases;Mock m;m.reg[0xFF]=0x15;Max30101 s(m);CHECK(s.begin());
  auto has=[&](uint8_t r,uint8_t v){for(auto&w:m.writes)if(w.first==r&&w.second==v)return true;return false;};
  CHECK(has(0x08,0x1F)&&has(0x0A,0x27)&&has(0x0C,0x24)&&has(0x0D,0x24));CHECK(m.writes.back().first==0x09&&m.writes.back().second==0x03);}
 {++cases;Mock m;m.reg[0xFF]=0x11;Max30101 s(m);CHECK(!s.begin()&&s.fault()==Max30101Fault::Identity);}
 {++cases;Mock m;m.reg[0xFF]=0x15;m.resetPolls=100;Max30101 s(m);CHECK(!s.begin()&&s.fault()==Max30101Fault::ResetTimeout);}
 {++cases;Mock m;m.fail=true;Max30101 s(m);CHECK(!s.begin()&&s.fault()==Max30101Fault::Bus);}
 {++cases;Mock m;Max30101 s(m);m.reg[0x04]=2;m.reg[0x06]=30;               // write pointer wrapped: 4 samples
  for(int k=0;k<4;k++){uint32_t red=0x12345+k,ir=0x3FFFF-k;uint8_t b[6]={uint8_t(0xC0|(red>>16)),uint8_t(red>>8),uint8_t(red),uint8_t(ir>>16),uint8_t(ir>>8),uint8_t(ir)};m.fifo.insert(m.fifo.end(),b,b+6);}
  PpgSample out[32];CHECK(s.readFifo(out,32)==4);CHECK(out[0].red==0x12345&&out[3].ir==0x3FFFC);}   // upper bits masked
 {++cases;Mock m;Max30101 s(m);m.reg[0x05]=3;m.reg[0x04]=m.reg[0x06]=5;m.fifo.assign(32*6,0);PpgSample out[32];CHECK(s.readFifo(out,32)==32&&s.fault()==Max30101Fault::Overflow&&s.lostSamples()==3);}
 // ---- algorithm ----
 float worstHr=0,worstSpo2=0;
 for(float bpm:{40.f,60.f,75.f,100.f,140.f,180.f})for(float spo2:{99.f,95.f,90.f,85.f}){
  ++cases;Signal s=make(bpm,spo2,20,uint32_t(bpm*7+spo2));PpgVitals v;VitalsOutput o;
  for(size_t i=0;i<s.ir.size();i++)o=v.add(s.red[i],s.ir[i],s.acc[i]);
  CHECK(o.contact&&!o.motion&&o.hrValid&&o.spo2Valid);
  float eh=std::fabs(o.bpm-bpm),es=std::fabs(o.spo2-spo2);worstHr=std::fmax(worstHr,eh);worstSpo2=std::fmax(worstSpo2,es);
  CHECK(eh<=3);CHECK(es<=2);}
 // Low perfusion (cold wrist) and higher noise still give a heart rate.
 {++cases;Signal s=make(72,97,20,11,.004f,.0008f);PpgVitals v;VitalsOutput o;for(size_t i=0;i<s.ir.size();i++)o=v.add(s.red[i],s.ir[i],s.acc[i]);
  CHECK(o.hrValid&&std::fabs(o.bpm-72)<=3);}
 // No skin contact: no numbers.
 {++cases;PpgVitals v;VitalsOutput o;for(int i=0;i<2000;i++)o=v.add(2000,3000+(i%7));CHECK(!o.contact&&!o.hrValid&&!o.spo2Valid);}
 // Motion: invalid while moving (and 2 s after), valid again after recovery.
 {++cases;Signal s=make(80,96,30,5,.012f,.0006f,8,14);PpgVitals v;bool sawInvalid=false;VitalsOutput o;
  for(size_t i=0;i<s.ir.size();i++){o=v.add(s.red[i],s.ir[i],s.acc[i]);if(i==1100){CHECK(o.motion&&!o.hrValid);sawInvalid=true;}}
  CHECK(sawInvalid&&o.hrValid&&std::fabs(o.bpm-80)<=3&&!o.motion);}
 // Calibration hook changes the SpO2 mapping.
 {++cases;Signal s=make(70,95,20,9);PpgVitals v;v.setCalibration(104,17);VitalsOutput o;for(size_t i=0;i<s.ir.size();i++)o=v.add(s.red[i],s.ir[i],s.acc[i]);
  CHECK(o.spo2Valid&&std::fabs(o.spo2-(104-17*o.ratio))<1e-3f);}
 std::printf("{\"hr_range_bpm\":[40,180],\"spo2_range_pct\":[85,99],\"worst_hr_error_bpm\":%.2f,\"worst_spo2_error_pct\":%.2f,\"scenarios\":%u,\"assertions\":%u}\n",worstHr,worstSpo2,cases,checks);
}
