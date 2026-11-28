#include "../../firmware/esp32/RehberV10/AudioSpeech.h"
#include <algorithm>
#include <cassert>
#include <climits>
#include <iostream>
#include <string>
#include <vector>
using namespace rehber_v10;
struct Fake final : AudioIo,AudioI2s {
  std::vector<std::string> trace;
  std::vector<int16_t> samples;
  bool amp=false,running=false,startFail=false,writeFail=false,overAccept=false;
  int ampCalls=0,failAmpCall=0,resets=0;
  size_t capacity=128;
  bool amplifier(bool enabled) override {
    trace.push_back(enabled?"on":"off");amp=enabled;
    return ++ampCalls!=failAmpCall; // Model applied command whose acknowledgement failed.
  }
  void emergencyReset() override { trace.push_back("reset");amp=false;++resets; }
  bool start16kStereo16() override { trace.push_back("start");running=true;return !startFail; }
  bool write(const int16_t *p,size_t n,size_t &accepted) override {
    trace.push_back("write");assert(running);accepted=overAccept?n+1:std::min(n,capacity);
    if (writeFail || overAccept) return !writeFail;
    samples.insert(samples.end(),p,p+accepted*2);return true;
  }
  void stopAndClear() override { trace.push_back("clear");running=false; }
};
int scenarios=0;
void count(){++scenarios;}
int main(){
  {Fake f;AudioSpeech a(f,f);int16_t p=100;assert(a.writeMono(&p,1,0)==0);assert(f.trace.empty());count();}
  {Fake f;AudioSpeech a(f,f);assert(a.start(0));assert((f.trace==std::vector<std::string>{"off","clear","start","on"}));
   int16_t p=32767;assert(a.writeMono(&p,1,9)==0);a.poll(10);assert(a.state()==AudioState::Ready);assert(a.writeMono(&p,1,10)==1);assert(f.samples[0]==f.samples[1]);assert(f.samples[0]<200);count();}
  // Every16-bit code at maximum user volume: no overflow, no polarity reversal,
  // identical stereo channels, hard amplitude ceiling even for arbitrary content.
  {Fake f;AudioSpeech a(f,f);a.setVolume(UINT_MAX);assert(a.start(0));uint32_t now=10;
   int16_t full[128];std::fill_n(full,128,INT16_MAX);a.writeMono(full,128,now++);a.writeMono(full,128,now++);f.samples.clear();
   for(int value=INT16_MIN;value<=INT16_MAX;++value){int16_t p=static_cast<int16_t>(value);assert(a.writeMono(&p,1,now++)==1);}
   assert(f.samples.size()==131072);
   for(int value=INT16_MIN;value<=INT16_MAX;++value){size_t i=size_t(value-INT16_MIN)*2;assert(f.samples[i]==value/2);assert(f.samples[i+1]==f.samples[i]);}
   count();}
  {Fake f;AudioSpeech a(f,f);a.start(0);int16_t p[128];std::fill_n(p,128,INT16_MIN);a.writeMono(p,128,10);a.writeMono(p,128,11);assert(f.samples.back()==-8192);count();}
  {Fake f;AudioSpeech a(f,f);a.setVolume(0);a.start(0);int16_t p[128];std::fill_n(p,128,INT16_MAX);a.writeMono(p,128,10);assert(std::all_of(f.samples.begin(),f.samples.end(),[](int16_t x){return x==0;}));count();}
  {Fake f;AudioSpeech a(f,f);a.setVolume(100);a.start(0);int16_t p[128];std::fill_n(p,128,INT16_MAX);a.writeMono(p,128,10);a.writeMono(p,128,11);a.setVolume(0);a.writeMono(p,128,12);a.writeMono(p,128,13);assert(f.samples.back()==0);count();}
  // Partial backpressure must produce exactly the same ramp as uninterrupted writes.
  {Fake f,g;AudioSpeech a(f,f),b(g,g);a.setVolume(100);b.setVolume(100);a.start(0);b.start(0);
   int16_t p[128];for(int i=0;i<128;++i)p[i]=int16_t(i*200);f.capacity=7;
   size_t at=0;while(at<128)at+=a.writeMono(p+at,128-at,10);assert(b.writeMono(p,128,10)==128);assert(f.samples==g.samples);count();}
  {Fake f;AudioSpeech a(f,f);a.start(0);f.capacity=0;int16_t p=1000;assert(a.writeMono(&p,1,10)==0);a.poll(100);assert(a.fault()==AudioFault::InputTimeout);assert(!f.amp&&!f.running);count();}
  {Fake f;AudioSpeech a(f,f);a.start(0);a.poll(100);assert(a.fault()==AudioFault::InputTimeout);count();}
  {Fake f;AudioSpeech a(f,f);a.start(0);int16_t p=1;a.writeMono(&p,1,99);a.poll(198);assert(a.state()==AudioState::Ready);a.poll(199);assert(a.fault()==AudioFault::InputTimeout);count();}
  {Fake f;AudioSpeech a(f,f);a.start(0);assert(a.writeMono(nullptr,1,10)==0);assert(a.fault()==AudioFault::InvalidBuffer);assert(!f.amp&&!f.running);count();}
  {Fake f;AudioSpeech a(f,f);a.start(0);assert(a.writeMono(nullptr,0,10)==0);assert(a.state()==AudioState::Ready);count();}
  for(int call:{1,2}){Fake f;AudioSpeech a(f,f);f.failAmpCall=call;assert(!a.start(0));assert(a.fault()==AudioFault::AmplifierBus);assert(f.resets==1&&!f.amp&&!f.running);count();}
  {Fake f;AudioSpeech a(f,f);f.startFail=true;assert(!a.start(0));assert(a.fault()==AudioFault::I2sStart);assert(!f.amp&&!f.running);count();}
  for(bool over:{false,true}){Fake f;AudioSpeech a(f,f);a.start(0);f.overAccept=over;f.writeFail=!over;int16_t p=100;assert(a.writeMono(&p,1,10)==0);assert(a.fault()==AudioFault::I2sWrite);assert(!f.amp&&!f.running);count();}
  {Fake f;AudioSpeech a(f,f);a.start(0);f.failAmpCall=3;assert(!a.stop());assert(a.fault()==AudioFault::AmplifierBus);assert(f.resets==1);assert((std::vector<std::string>(f.trace.end()-3,f.trace.end())==std::vector<std::string>{"off","reset","clear"}));count();}
  {Fake f;AudioSpeech a(f,f);a.start(0);assert(a.stop());assert(a.state()==AudioState::Off);assert((std::vector<std::string>(f.trace.end()-2,f.trace.end())==std::vector<std::string>{"off","clear"}));count();}
  {Fake f;AudioSpeech a(f,f);a.start(0);f.writeFail=true;f.failAmpCall=3;int16_t p=100;a.writeMono(&p,1,10);assert(f.resets==1&&!f.amp&&!f.running);count();}
  {Fake f;AudioSpeech a(f,f);a.start(UINT32_MAX-5);a.poll(3);assert(a.state()==AudioState::Warming);int16_t p=100;assert(a.writeMono(&p,1,4)==1);a.poll(103);assert(a.state()==AudioState::Ready);a.poll(104);assert(a.fault()==AudioFault::InputTimeout);count();}
  {Fake f;AudioSpeech a(f,f);a.start(0);a.poll(100);assert(a.start(101));assert(a.state()==AudioState::Warming);assert(a.fault()==AudioFault::None);count();}
  {Fake f;AudioSpeech a(f,f);a.start(0);int16_t p[200]{};assert(a.writeMono(p,200,10)==128);count();}
  std::cout<<"PASS "<<scenarios<<" audio scenarios; all65536 PCM16 codes checked; HOST ONLY, no target I2S/hardware proof\n";
}
