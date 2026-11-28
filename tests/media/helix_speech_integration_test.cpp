#include "../../firmware/esp32/RehberV10/HelixSpeechDecoder.h"
#include "../../firmware/esp32/RehberV10/OcrSpeechReply.h"
#include "../../firmware/esp32/RehberV10/Esp32OcrAudioStorage.h"
#include <algorithm>
#include <cassert>
#include <fstream>
#include <iostream>
#include <iterator>
#include <vector>
using namespace rehber_v10;
struct Sink:AudioIo,AudioI2s {
 bool amp=false,running=false;size_t budget=512;std::vector<int16_t> samples;
 bool amplifier(bool on)override{amp=on;return true;}
 void emergencyReset()override{amp=false;}
 bool start16kStereo16()override{running=true;return true;}
 bool write(const int16_t *p,size_t frames,size_t &got)override{assert(running);got=std::min(frames,budget);budget-=got;samples.insert(samples.end(),p,p+got*2);return true;}
 void stopAndClear()override{assert(!amp);running=false;}
};
int main(int argc,char **argv){assert(argc==4);std::ifstream input(argv[1],std::ios::binary);assert(input);std::vector<uint8_t> data((std::istreambuf_iterator<char>(input)),{});
 HelixSpeechDecoder decoder;assert(decoder.begin());int16_t pcm[2304];size_t offset=0,count=0,frameCount=0;std::ofstream decoded(argv[2],std::ios::binary);
 while(offset<data.size()){
  const size_t n=speechMp3FrameBytes(data.data()+offset,data.size()-offset);assert(n);
  assert(decoder.decode(data.data()+offset,n,pcm,count)&&count==576);decoded.write(reinterpret_cast<char*>(pcm),count*2);offset+=n;++frameCount;
 }
 decoder.end();decoded.close();
 assert(!decoder.decode(data.data(),144,pcm,count)&&count==0);
 assert(decoder.begin());assert(!decoder.decode(nullptr,0,pcm,count));assert(!decoder.decode(data.data(),143,pcm,count));decoder.end();
 Sink sink;AudioSpeech speech(sink,sink);Mp3Speech player(speech,decoder);assert(player.start(data.data(),data.size(),0));
 uint32_t elapsed=0;
 for(;elapsed<10000&&player.active();++elapsed){sink.budget=std::min(size_t(512),sink.budget+16);player.poll(elapsed,false);}
 if(player.state()!=Mp3SpeechState::Done)std::cerr<<"state="<<int(player.state())<<" fault="<<int(player.fault())<<"\n";
 assert(player.state()==Mp3SpeechState::Done&&!sink.amp&&!sink.running);
 assert(sink.samples.size()==frameCount*576*2);
 assert(std::any_of(sink.samples.begin(),sink.samples.end(),[](int16_t s){return s!=0;}));
 for(size_t i=0;i<sink.samples.size();i+=2){assert(sink.samples[i]==sink.samples[i+1]);assert(sink.samples[i]>=-8192&&sink.samples[i]<=8192);}
 assert(player.start(data.data(),data.size(),elapsed));player.stop();assert(!player.active());
 // Same real decoder and sink through App-produced HTTP headers + response ownership.
 std::ifstream httpInput(argv[3],std::ios::binary);assert(httpInput);
 std::vector<uint8_t> wire((std::istreambuf_iterator<char>(httpInput)),{});
 Sink httpSink;AudioSpeech httpSpeech(httpSink,httpSink);HelixSpeechDecoder httpDecoder;
 Mp3Speech httpPlayer(httpSpeech,httpDecoder);Esp32OcrAudioStorage storage;OcrSpeechReply reply(storage,httpPlayer);
 assert(reply.begin("01010101010101010101010101010101",0));
 for(size_t pos=0;pos<wire.size();pos+=37){assert(reply.feed(wire.data()+pos,std::min(size_t(37),wire.size()-pos),0));assert(!httpSink.amp);}
 assert(reply.finish(1));assert(!httpSink.amp);
 for(uint32_t now=1;now<10000&&reply.active();++now){httpSink.budget=std::min(size_t(512),httpSink.budget+16);reply.poll(now,false);}
 assert(reply.state()==OcrReplyState::Done&&!storage.data()&&!httpSink.amp);
 assert(httpSink.samples==sink.samples&&liveAllocations==0);
 std::cout<<frameCount<<" real Helix MP3 frames / "<<frameCount*576<<" mono samples decoded; bounded playback, cancellation and App HTTP response handoff PASS; host C arithmetic port, not Xtensa execution\n";
}
