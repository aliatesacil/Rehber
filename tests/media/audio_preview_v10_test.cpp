#include "../../firmware/esp32/RehberV10/AudioPreview.h"
#include <algorithm>
#include <cassert>
#include <climits>
#include <iostream>
#include <vector>
using namespace rehber_v10;
struct AudioFake:AudioIo,AudioI2s{
 bool amp=false,enabled=false,startOk=true,writeOk=true,ampOk=true;size_t capacity=128;int stops=0,resets=0;
 std::vector<int16_t> samples;
 bool amplifier(bool on)override{amp=on;return ampOk;}
 void emergencyReset()override{++resets;amp=false;}
 bool start16kStereo16()override{enabled=startOk;return startOk;}
 bool write(const int16_t *s,size_t n,size_t &got)override{assert(enabled);got=std::min(n,capacity);if(writeOk)samples.insert(samples.end(),s,s+got*2);return writeOk;}
 void stopAndClear()override{assert(!amp);enabled=false;++stops;}
};
int main(){int cases=0;
 {AudioFake f;AudioSpeech s(f,f);AudioPreview a(s);a.stop();a.poll(0,false);assert(f.stops==0);++cases;}
 // Partial writes must preserve sample phase, envelope and ordering.
 std::vector<int16_t> reference;
 for(size_t cap:{size_t(128),size_t(7)}){AudioFake f;f.capacity=cap;AudioSpeech s(f,f);AudioPreview a(s);assert(a.start(0));assert(!a.start(1));
  for(uint32_t now=0;now<900&&a.active();++now)a.poll(now,false);
  assert(!a.active()&&!f.amp&&!f.enabled&&s.state()==AudioState::Off&&f.samples.size()==6400);
  assert(f.samples.back()==0);for(auto sample:f.samples)assert(sample>=-512&&sample<=512);
  if(reference.empty())reference=f.samples;else assert(reference==f.samples);++cases;}
 {AudioFake f;AudioSpeech s(f,f);AudioPreview a(s);a.start(0);a.poll(9,false);assert(f.samples.empty());a.poll(10,false);assert(!f.samples.empty());a.poll(11,true);assert(!a.active()&&!f.amp&&!f.enabled);++cases;}
 {AudioFake f;AudioSpeech s(f,f);AudioPreview a(s);a.start(0);uint32_t now=10;for(int i=0;i<25;++i)a.poll(now++,false);
  assert(a.active());a.poll(73,false);assert(a.active());a.poll(74,false);assert(!a.active());++cases;}
 {AudioFake f;f.capacity=0;AudioSpeech s(f,f);AudioPreview a(s);a.start(0);a.poll(100,false);assert(!a.active()&&s.fault()==AudioFault::InputTimeout&&!f.amp);++cases;}
 {AudioFake f;f.writeOk=false;AudioSpeech s(f,f);AudioPreview a(s);a.start(0);a.poll(10,false);assert(!a.active()&&s.fault()==AudioFault::I2sWrite&&!f.amp);++cases;}
 {AudioFake f;f.startOk=false;AudioSpeech s(f,f);AudioPreview a(s);assert(!a.start(0)&&!a.active()&&!f.amp);++cases;}
 {AudioFake f;AudioSpeech s(f,f);AudioPreview a(s);a.start(0);f.ampOk=false;a.stop();assert(!a.active()&&f.resets==1&&!f.amp&&!f.enabled);++cases;}
 {AudioFake f;f.capacity=1;AudioSpeech s(f,f);AudioPreview a(s);a.start(0);for(uint32_t now=10;now<=1000;++now)a.poll(now,false);assert(!a.active()&&!f.amp);++cases;}
 {AudioFake f;AudioSpeech s(f,f);AudioPreview a(s);const uint32_t base=UINT32_MAX-15;assert(a.start(base));for(uint32_t age=0;age<200&&a.active();++age)a.poll(base+age,false);assert(!a.active()&&f.samples==reference);++cases;}
 std::cout<<cases<<" audio preview scenarios PASS; synthetic samples only\n";
}
