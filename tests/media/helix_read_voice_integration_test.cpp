#include "../../firmware/esp32/RehberV10/HelixSpeechDecoder.h"
#include "../../firmware/esp32/RehberV10/ReadNoticeAudio.h"
#include <algorithm>
#include <cassert>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
using namespace rehber_v10;
struct Sink:AudioIo,AudioI2s {
 bool amp=false,running=false;size_t budget=512;std::vector<int16_t> samples;
 bool amplifier(bool on)override{amp=on;return true;}
 void emergencyReset()override{amp=false;}
 bool start16kStereo16()override{running=true;return true;}
 bool write(const int16_t *p,size_t n,size_t &got)override{assert(running);got=std::min(n,budget);budget-=got;samples.insert(samples.end(),p,p+got*2);return true;}
 void stopAndClear()override{assert(!amp);running=false;}
};
int main(int argc,char **argv){assert(argc==2);size_t frames=0;unsigned clips=0;
 for(int notice=int(ReadNotice::Unavailable);notice<int(ReadNotice::Count);++notice){
  const ReadClip clip=readNoticeClip(ReadNotice(notice));assert(clip.data&&clip.bytes<=32000);
  HelixSpeechDecoder decoder;assert(decoder.begin());int16_t pcm[2304];size_t offset=0,count=0,clipFrames=0;
  std::ofstream decoded(std::string(argv[1])+"/"+std::to_string(notice)+".pcm",std::ios::binary);assert(decoded);
  while(offset<clip.bytes){size_t n=speechMp3FrameBytes(clip.data+offset,clip.bytes-offset);assert(n);assert(decoder.decode(clip.data+offset,n,pcm,count)&&count==576);decoded.write(reinterpret_cast<char*>(pcm),count*2);offset+=n;++clipFrames;}
  decoder.end();decoded.close();assert(clipFrames*576<=8*16000);
  Sink sink;AudioSpeech speech(sink,sink);Mp3Speech player(speech,decoder);ReadVoice voice(player,readNoticeClip);
  assert(voice.request(ReadNotice(notice),0));
  for(uint32_t now=1;now<12000&&voice.busy();++now){sink.budget=std::min(size_t(512),sink.budget+16);voice.poll(now,true,false);}
  assert(voice.state()==ReadVoiceState::Done&&!sink.amp&&!sink.running&&sink.samples.size()==clipFrames*576*2);
  assert(std::any_of(sink.samples.begin(),sink.samples.end(),[](int16_t v){return v!=0;}));
  for(size_t i=0;i<sink.samples.size();i+=2){assert(sink.samples[i]==sink.samples[i+1]&&sink.samples[i]>=-8192&&sink.samples[i]<=8192);}
  assert(voice.request(ReadNotice(notice),13000));for(uint32_t now=13001;now<13300;++now){sink.budget=std::min(size_t(512),sink.budget+16);voice.poll(now,true,false);}
  assert(sink.amp);voice.poll(13300,true,true);assert(!sink.amp&&!sink.running&&!player.active());
  frames+=clipFrames;++clips;
 }
 std::cout<<clips<<" offline Turkish notices / "<<frames<<" real Helix frames: playback, capped stereo output and STOP PASS; host arithmetic port, not physical audio\n";
}
