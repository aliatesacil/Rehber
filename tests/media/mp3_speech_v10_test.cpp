#include "../../firmware/esp32/RehberV10/Mp3Speech.h"
#include <algorithm>
#include <cassert>
#include <iostream>
#include <vector>
using namespace rehber_v10;
struct Io:AudioIo,AudioI2s {
 bool amp=false,running=false,writeOk=true,startOk=true,ampOk=true;size_t capacity=128;int starts=0,resets=0;
 std::vector<int16_t> out;
 bool amplifier(bool on)override{amp=on;return ampOk;}
 void emergencyReset()override{amp=false;++resets;}
 bool start16kStereo16()override{++starts;running=startOk;return startOk;}
 bool write(const int16_t *p,size_t n,size_t &accepted)override{assert(running);accepted=std::min(n,capacity);if(writeOk)out.insert(out.end(),p,p+accepted*2);return writeOk;}
 void stopAndClear()override{assert(!amp);running=false;}
};
struct Decoder:SpeechMp3Decoder {
 bool beginOk=true,decodeOk=true,wrongCount=false,opened=false;int opens=0,decoded=0;
 bool begin()override{++opens;opened=beginOk;return beginOk;}
 bool decode(const uint8_t *data,size_t bytes,int16_t *p,size_t &count)override{
  assert(opened&&speechMp3FrameBytes(data,bytes)==bytes);++decoded;count=wrongCount?2305:576;
  if(!wrongCount)for(size_t i=0;i<count;++i)p[i]=int16_t((i%2?1:-1)*(1000+decoded));
  return decodeOk;
 }
 void end()override{opened=false;}
};
std::vector<uint8_t> file(unsigned frames){std::vector<uint8_t>d(frames*144);for(size_t i=0;i<d.size();i+=144){d[i]=255;d[i+1]=0xf3;d[i+2]=0x48;d[i+3]=0xc4;}return d;}
int main(){int cases=0;auto data=file(2);
 {Io io;Decoder dec;AudioSpeech a(io,io);Mp3Speech s(a,dec);s.stop();s.poll(0,false);assert(io.starts==0&&dec.opens==0);++cases;
  for(size_t n:{size_t(0),size_t(143),size_t(256001)}){assert(!s.start(data.data(),n,0)&&s.fault()==Mp3SpeechFault::Input);++cases;}
  assert(!s.start(nullptr,144,0));++cases;}
 for(size_t i=0;i<4;++i){auto bad=data;bad[i]=0;Io io;Decoder dec;AudioSpeech a(io,io);Mp3Speech s(a,dec);s.start(bad.data(),bad.size(),0);s.poll(1,false);assert(s.fault()==Mp3SpeechFault::Format&&io.starts==0&&dec.opens==0);++cases;}
 for(size_t length=144;length<288;++length){Io io;Decoder dec;AudioSpeech a(io,io);Mp3Speech s(a,dec);assert(s.start(data.data(),length,0));s.poll(1,false);s.poll(2,false);
  if(length==144)assert(s.state()==Mp3SpeechState::Playing);else assert(s.fault()==Mp3SpeechFault::Format&&io.starts==0);
  s.stop();}++cases;
 {auto tooLong=file(1695);Io io;Decoder dec;AudioSpeech a(io,io);Mp3Speech s(a,dec);s.start(tooLong.data(),tooLong.size(),0);
  for(uint32_t now=0;now<1700&&s.active();++now){s.poll(now,false);}assert(s.fault()==Mp3SpeechFault::Duration&&io.starts==0);++cases;}
 std::vector<int16_t> reference;
 for(size_t cap:{size_t(128),size_t(7)}){Io io;io.capacity=cap;Decoder dec;AudioSpeech a(io,io);Mp3Speech s(a,dec);assert(s.start(data.data(),data.size(),0));assert(!s.start(data.data(),data.size(),1));
  for(uint32_t now=0;now<500&&s.active();++now)s.poll(now,false);
  assert(s.state()==Mp3SpeechState::Done&&dec.decoded==2&&io.out.size()==2304&&!io.amp&&!dec.opened);
  if(reference.empty())reference=io.out;else assert(reference==io.out);++cases;}
 for(int when:{0,5,15,40}){Io io;Decoder dec;AudioSpeech a(io,io);Mp3Speech s(a,dec);s.start(data.data(),data.size(),0);
  for(int now=0;now<when;++now){s.poll(uint32_t(now),false);}s.poll(uint32_t(when),true);
  assert(s.fault()==Mp3SpeechFault::Cancelled&&!io.amp&&!io.running&&!dec.opened);++cases;}
 {Io io;Decoder dec;dec.beginOk=false;AudioSpeech a(io,io);Mp3Speech s(a,dec);s.start(data.data(),data.size(),0);s.poll(0,false);s.poll(1,false);assert(s.fault()==Mp3SpeechFault::Decoder&&!io.amp);++cases;}
 for(bool badCount:{false,true}){Io io;Decoder dec;dec.decodeOk=badCount;dec.wrongCount=badCount;AudioSpeech a(io,io);Mp3Speech s(a,dec);s.start(data.data(),data.size(),0);
  for(uint32_t now=0;now<30&&s.active();++now){s.poll(now,false);}assert(s.fault()==Mp3SpeechFault::Decoder&&!io.amp&&!dec.opened&&io.out.empty());++cases;}
 for(bool startFail:{false,true}){Io io;io.startOk=!startFail;io.writeOk=startFail;Decoder dec;AudioSpeech a(io,io);Mp3Speech s(a,dec);s.start(data.data(),data.size(),0);
  for(uint32_t now=0;now<30&&s.active();++now){s.poll(now,false);}assert(s.fault()==Mp3SpeechFault::Audio&&!io.amp&&!dec.opened);++cases;}
 {Io io;io.capacity=0;Decoder dec;AudioSpeech a(io,io);Mp3Speech s(a,dec);s.start(data.data(),data.size(),0);
  for(uint32_t now=0;now<150&&s.active();++now){s.poll(now,false);}assert(s.fault()==Mp3SpeechFault::Audio&&a.fault()==AudioFault::InputTimeout&&!io.amp);++cases;}
 {Io io;Decoder dec;AudioSpeech a(io,io);Mp3Speech s(a,dec);s.start(data.data(),data.size(),0);s.poll(3000,false);assert(s.fault()==Mp3SpeechFault::Timeout&&io.starts==0);++cases;}
 {Io io;Decoder dec;AudioSpeech a(io,io);Mp3Speech s(a,dec);const uint32_t base=UINT32_MAX-4;s.start(data.data(),data.size(),base);
  for(uint32_t age=0;age<100&&s.active();++age){s.poll(base+age,false);}assert(s.state()==Mp3SpeechState::Done&&io.out==reference);++cases;}
 // Cancelled ownership can be reused; an already released input is never read.
 {Io io;Decoder dec;AudioSpeech a(io,io);Mp3Speech s(a,dec);s.start(data.data(),data.size(),0);s.stop();assert(s.start(data.data(),data.size(),2));s.stop();s.poll(100,false);assert(!s.active());++cases;}
 std::cout<<cases<<" MP3 speech state scenarios PASS; includes every truncation of two-frame input; mocked decoder\n";
}
