#include "../../firmware/esp32/RehberV10/Esp32OcrAudioStorage.h"
#include "../../firmware/esp32/RehberV10/OcrReplyExample.h"
#include <algorithm>
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
using namespace rehber_v10;
constexpr const char *id="01010101010101010101010101010101";
std::string header(std::string length="288") {
 return "HTTP/1.1 200 OK\r\nContent-Length: "+length+"\r\nContent-Type: audio/mpeg\r\nX-Audio-Format: mp3_16000_mono\r\nX-Request-Id: "+id+"\r\n\r\n";
}
std::string change(std::string s,const std::string &a,const std::string &b){const auto pos=s.find(a);assert(pos!=std::string::npos);s.replace(pos,a.size(),b);return s;}
std::vector<uint8_t> mp3(){std::vector<uint8_t>b(288);for(size_t i:{size_t(0),size_t(144)}){b[i]=255;b[i+1]=0xf3;b[i+2]=0x48;b[i+3]=0xc4;}return b;}
bool feed(OcrAudioResponse &r,const std::string &s,uint32_t now=0,size_t chunk=128){for(size_t i=0;i<s.size();i+=chunk)if(!r.feed(reinterpret_cast<const uint8_t*>(s.data()+i),std::min(chunk,s.size()-i),now))return false;return true;}
struct Io:AudioIo,AudioI2s {
 bool amp=false;int starts=0;size_t samples=0;
 bool amplifier(bool on)override{amp=on;return true;}
 void emergencyReset()override{amp=false;}
 bool start16kStereo16()override{++starts;return true;}
 bool write(const int16_t*,size_t n,size_t &accepted)override{accepted=n;samples+=n;return true;}
 void stopAndClear()override{assert(!amp);}
};
struct Decoder:SpeechMp3Decoder {
 bool open=false;bool begin()override{open=true;return true;}
 bool decode(const uint8_t*,size_t,int16_t *p,size_t &n)override{assert(open);n=576;std::fill(p,p+n,1000);return true;}
 void end()override{open=false;}
};

struct AppendFailure:OcrAudioStorage {
 Esp32OcrAudioStorage storage;
 bool reserve(size_t n)override{return storage.reserve(n);}
 bool append(const uint8_t*,size_t)override{return false;}
 const uint8_t *data()const override{return storage.data();}
 size_t size()const override{return storage.size();}
 void clear()override{storage.clear();}
};
int main(){int cases=0;const auto body=mp3();const std::string bytes(reinterpret_cast<const char*>(body.data()),body.size());
 // Every feed granularity exercises CR/LF, header and body boundary splits.
 for(size_t chunk=1;chunk<=128;++chunk){Esp32OcrAudioStorage s;OcrAudioResponse r(s);assert(r.begin(id,0));assert(feed(r,header()+bytes,0,chunk));assert(!r.audio());assert(r.finish(1));assert(r.audioBytes()==288&&!std::memcmp(r.audio(),body.data(),288));r.cancel();assert(!s.data());}++cases;
 {Esp32OcrAudioStorage s;OcrAudioResponse r(s);assert(r.begin(id,0));auto h=change(header(),"Content-Type: audio/mpeg","content-TYPE:\tAuDiO/MpEg \t");h=change(h,"HTTP/1.1","HTTP/1.0");assert(feed(r,h+bytes)&&r.finish(1));++cases;}
 auto reject=[&](const std::string &h,OcrResponseFault why){Esp32OcrAudioStorage s;OcrAudioResponse r(s);assert(r.begin(id,0));assert(!feed(r,h));assert(r.fault()==why&&!s.data());++cases;};
 for(const auto &field:std::vector<std::string>{"Content-Length: 288\r\n","Content-Type: audio/mpeg\r\n","X-Audio-Format: mp3_16000_mono\r\n",std::string("X-Request-Id: ")+id+"\r\n"}){
  reject(change(header(),field,""),OcrResponseFault::Headers);
  reject(change(header(),field,field+field),OcrResponseFault::Headers);
 }
 reject(change(header(),id,"02020202020202020202020202020202"),OcrResponseFault::Mismatch);
 reject(change(header(),"200 OK","503 Unavailable"),OcrResponseFault::Status);
 reject(change(header(),"audio/mpeg","text/html"),OcrResponseFault::Format);
 reject(change(header(),"mp3_16000_mono","mp3_44100_stereo"),OcrResponseFault::Format);
 for(const char *v:{"0","143","256001","9999999999999999999999999999","-1","+288","288, 288","","2 88"})reject(header(v),OcrResponseFault::Length);
 for(const char *v:{"Transfer-Encoding: chunked\r\n","Content-Encoding: gzip\r\n"})reject(change(header(),"\r\n\r\n",std::string("\r\n")+v+"\r\n"),OcrResponseFault::Format);
 reject(change(header(),"Content-Type:","Content-Type :"),OcrResponseFault::Syntax);
 reject(change(header(),"Content-Type:"," Content-Type:"),OcrResponseFault::Headers);
 reject(change(header(),"\r\n","\n"),OcrResponseFault::Syntax);
 reject(change(header(),"\r\n","\rX"),OcrResponseFault::Syntax);
 reject(change(header(),"audio/mpeg",std::string("audio\0mpeg",10)),OcrResponseFault::Syntax);
 reject(change(header(),"\r\n\r\n","\r\nX: "+std::string(512,'x')+"\r\n\r\n"),OcrResponseFault::Syntax);
 std::string fields;for(int i=0;i<29;++i)fields+="X: a\r\n";
 reject(change(header(),"\r\n\r\n","\r\n"+fields+"\r\n"),OcrResponseFault::Headers);
 fields.clear();for(int i=0;i<20;++i)fields+="X: "+std::string(450,'x')+"\r\n";
 reject(change(header(),"\r\n\r\n","\r\n"+fields+"\r\n"),OcrResponseFault::Headers);
 for(size_t n:{size_t(0),size_t(20),header().size(),header().size()+143}){Esp32OcrAudioStorage s;OcrAudioResponse r(s);r.begin(id,0);assert(feed(r,(header()+bytes).substr(0,n)));assert(!r.finish(1)&&r.fault()==OcrResponseFault::Truncated&&!s.data());++cases;}
 for(size_t chunk:{size_t(1),size_t(128)}){Esp32OcrAudioStorage s;OcrAudioResponse r(s);r.begin(id,0);assert(!feed(r,header()+bytes+"x",0,chunk)&&r.fault()==OcrResponseFault::Excess&&!s.data());++cases;}
 for(const char *bad:{"", "abcd", "0101010101010101010101010101010A", "010101010101010101010101010101011"}){Esp32OcrAudioStorage s;OcrAudioResponse r(s);assert(!r.begin(bad,0)&&r.fault()==OcrResponseFault::RequestId);++cases;}
 for(bool nullData:{false,true}){Esp32OcrAudioStorage s;OcrAudioResponse r(s);r.begin(id,0);assert(!r.feed(nullData?nullptr:body.data(),nullData?1:129,0));assert(r.fault()==OcrResponseFault::Input);++cases;}
 for(uint32_t base:{uint32_t(0),UINT32_MAX-100}){Esp32OcrAudioStorage s;OcrAudioResponse r(s);r.begin(id,base);r.poll(base+59999);assert(r.receiving());r.poll(base+60000);assert(r.fault()==OcrResponseFault::Timeout);++cases;}
 {Esp32OcrAudioStorage s;OcrAudioResponse r(s);r.begin(id,0);assert(feed(r,"H",50000));r.poll(59999);assert(r.receiving());r.poll(60000);assert(r.fault()==OcrResponseFault::Timeout);++cases;}
 {Esp32OcrAudioStorage s;OcrAudioResponse r(s);r.begin(id,0);assert(feed(r,"H",0));r.poll(10000);assert(r.fault()==OcrResponseFault::Timeout);++cases;}
 for(bool complete:{false,true}){Esp32OcrAudioStorage s;OcrAudioResponse r(s);r.begin(id,0);assert(feed(r,header()+(complete?bytes:std::string()),55000));r.poll(69999);assert(r.receiving());r.poll(70000);assert(r.fault()==OcrResponseFault::Timeout&&!s.data());++cases;}
 {Esp32OcrAudioStorage s;OcrAudioResponse r(s);r.begin(id,0);assert(feed(r,header(),59000));for(uint32_t now=60000;now<120000;now+=10000)assert(feed(r,"a",now));r.poll(120000);assert(r.fault()==OcrResponseFault::Timeout);++cases;}
 {Esp32OcrAudioStorage s;OcrAudioResponse r(s);r.begin(id,0);allocationFails=true;assert(!feed(r,header())&&r.fault()==OcrResponseFault::Storage);allocationFails=false;assert(!s.data());++cases;}
 {Esp32OcrAudioStorage s;assert(!s.reserve(143)&&!s.reserve(256001));assert(s.reserve(144));assert(!s.append(nullptr,1));assert(!s.append(body.data(),145));assert(s.append(body.data(),144));assert(!s.append(body.data(),1));s.clear();assert(s.size()==0&&!s.data());++cases;}
 // Real storage + coordinator: no amp until EOF and MP3 preflight; STOP at each phase.
 for(int cancelAt:{0,3,9,20,1000}){Io io;Decoder d;AudioSpeech a(io,io);Mp3Speech p(a,d);Esp32OcrAudioStorage s;OcrSpeechReply r(s,p);OcrReplyExample example(r,body.data(),body.size());assert(example.start(0));assert(!example.start(0));
  for(uint32_t now=0;now<1000&&r.active();++now){r.poll(now,int(now)==cancelAt);example.poll(now);if(r.receiving())assert(!io.amp&&io.starts==0);}
  if(cancelAt==1000)assert(r.state()==OcrReplyState::Done&&io.samples==1152);else assert(r.fault()==OcrReplyFault::Cancelled);
  assert(!io.amp&&!d.open&&!s.data());assert(example.start(2000));r.stop();example.poll(2001);assert(!r.active());++cases;
 }
 {Io io;Decoder d;AudioSpeech a(io,io);Mp3Speech p(a,d);Esp32OcrAudioStorage s;{OcrSpeechReply r(s,p);OcrReplyExample e(r,body.data(),body.size());e.start(0);for(uint32_t now=0;now<20;++now){r.poll(now,false);e.poll(now);}assert(s.data());}assert(!s.data()&&!p.active()&&!io.amp);++cases;}
 {AppendFailure s;OcrAudioResponse r(s);r.begin(id,0);assert(feed(r,header()));assert(!feed(r,bytes)&&r.fault()==OcrResponseFault::Storage&&!s.data());++cases;}
 {Esp32OcrAudioStorage s;OcrAudioResponse r(s);r.begin(id,0);assert(feed(r,header("256000")+std::string(256000,'x'))&&r.finish(1)&&r.audioBytes()==256000);r.cancel();++cases;}
 for(bool mismatch:{false,true}){Io io;Decoder d;AudioSpeech a(io,io);Mp3Speech p(a,d);Esp32OcrAudioStorage s;OcrSpeechReply r(s,p);assert(r.begin(id,0));
  auto wire=(mismatch?change(header(),id,"02020202020202020202020202020202"):header())+std::string(288,'x');
  for(size_t i=0;i<wire.size()&&r.receiving();i+=64)r.feed(reinterpret_cast<const uint8_t*>(wire.data()+i),std::min(size_t(64),wire.size()-i),0);
  if(!mismatch){assert(r.finish(1));r.poll(2,false);}
  assert(r.fault()==(mismatch?OcrReplyFault::Response:OcrReplyFault::Playback)&&io.starts==0&&!s.data());++cases;
 }
 assert(liveAllocations==0);std::cout<<cases<<" OCR response/storage/ownership scenarios PASS; 128 chunk sizes; ASan/UBSan; no live TLS/OCR\n";
}
