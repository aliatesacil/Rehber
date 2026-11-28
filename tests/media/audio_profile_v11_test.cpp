#include "../../firmware/esp32/RehberV10/AudioSpeech.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <climits>
#include <iostream>
#include <vector>
using namespace rehber_v10;
struct Sink final : AudioIo, AudioI2s {
  bool amp=false,running=false; size_t capacity=128;
  std::vector<int16_t> samples;
  bool amplifier(bool enabled) override {amp=enabled;return true;}
  void emergencyReset() override {amp=false;}
  bool start16kStereo16() override {running=true;return true;}
  void stopAndClear() override {running=false;}
  bool write(const int16_t *p,size_t n,size_t &accepted) override {
    assert(running);accepted=std::min(n,capacity);
    samples.insert(samples.end(),p,p+accepted*2);return true;
  }
};
int main(){
  unsigned cases=0;
  const double hardware=std::pow(10.0,REHBER_AUDIO_GAIN_DB/20.0);
  const double reference=std::pow(10.0,3.0/20.0);
  // All16-bit codes exercise signed endpoints and the independently calculated
  // analogue amplitude ratio; fixed point must never exceed the old ceiling.
  for(int x=INT16_MIN;x<=INT16_MAX;++x){
    const auto y=audio_profile::compensate(static_cast<int16_t>(x));
    assert(std::abs(double(y))*hardware<=std::abs(double(x))*reference+1e-9);
    assert(std::abs(double(y)-x*reference/hardware)<2.0);
    if(REHBER_AUDIO_GAIN_DB==3)assert(y==x);
  } ++cases;
  for(unsigned volume:{0u,1u,25u,50u,99u,100u,UINT_MAX}){
    Sink f;AudioSpeech a(f,f);a.setVolume(volume);assert(a.start(0));
    int16_t zeros[128]{};for(uint32_t now=10;now<14;++now)assert(a.writeMono(zeros,128,now)==128);
    f.samples.clear();uint32_t now=14;int16_t input[128];
    for(int first=INT16_MIN;first<=INT16_MAX;first+=128){
      for(int i=0;i<128;++i)input[i]=static_cast<int16_t>(first+i);
      assert(a.writeMono(input,128,now++)==128);
    }
    const int32_t gain=int32_t(16384u*std::min(volume,100u)/100u);
    for(int x=INT16_MIN;x<=INT16_MAX;++x){
      const size_t i=size_t(x-INT16_MIN)*2;
      const int32_t base=(x*gain)/32768;
      assert(f.samples[i]==f.samples[i+1]);
      const double effective=double(f.samples[i])*hardware;
      assert(std::abs(effective)<=std::abs(double(base))*reference+1e-9);
      assert(std::abs(double(f.samples[i])-base*reference/hardware)<2.0);
      if(REHBER_AUDIO_GAIN_DB==3)assert(f.samples[i]==base);
    }
    assert(a.stop());assert(!f.amp&&!f.running);++cases;
  }
  // Backpressure must leave the ramp at the last accepted frame, including
  // a zero-capacity write, so changing sink chunk sizes never changes audio.
  std::vector<int16_t> pcm(700);for(size_t i=0;i<pcm.size();++i)pcm[i]=int16_t((i*7919u)%65536u-32768);
  auto stream=[&](bool partial){
    Sink f;AudioSpeech a(f,f);a.setVolume(100);assert(a.start(0));size_t done=0;uint32_t now=10;
    while(done<pcm.size()){
      f.capacity=partial?(now%7==0?0:17):128;
      done+=a.writeMono(pcm.data()+done,pcm.size()-done,now++);
    }
    assert(a.stop());assert(a.writeMono(pcm.data(),128,now)==0);return f.samples;
  };
  assert(stream(false)==stream(true));++cases;
  std::cout<<cases<<" audio profile scenarios PASS; hardware="<<REHBER_AUDIO_GAIN_DB
           <<"dB; exhaustive PCM16/7volumes, nominal amplitude ceiling, backpressure, STOP; no acoustic test\n";
}
