#include "../../firmware/esp32/RehberV10/CellularOcrUpload.h"
#include "../../firmware/esp32/RehberV10/Esp32OcrAudioStorage.h"
#include <algorithm>
#include "modem_ca_fixture.h"
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
using namespace rehber_v10;
constexpr char id[]="0123456789abcdef0123456789abcdef";
constexpr char token[]="synthetic-test-token-0123456789abc";
const OcrEndpoint endpoint{"ocr.example.com",token,"UFS:rhbca.pem",testCaPem};
std::string response(){
 std::string body(288,'\0');for(int i:{0,144}){body[i]=char(255);body[i+1]=char(0xf3);body[i+2]=0x48;body[i+3]=char(0xc4);}
 // AT-looking bytes in a binary payload must not change modem state.
 body.replace(8,6,"\r\nOK\r\n");
 return std::string("HTTP/1.1 200 OK\r\nContent-Length: 288\r\nContent-Type: audio/mpeg\r\nX-Audio-Format: mp3_16000_mono\r\nX-Request-Id: ")+id+"\r\n\r\n"+body;
}
struct Audio:AudioIo,AudioI2s,SpeechMp3Decoder {
 bool amp=false;size_t samples=0;int starts=0;
 bool amplifier(bool on)override{amp=on;return true;}void emergencyReset()override{amp=false;}
 bool start16kStereo16()override{++starts;return true;}
 bool write(const int16_t*,size_t n,size_t &accepted)override{accepted=n;samples+=n;return true;}
 void stopAndClear()override{assert(!amp);}
 bool begin()override{return true;}
 bool decode(const uint8_t*,size_t,int16_t *p,size_t &n)override{n=576;std::fill(p,p+n,1);return true;}
 void end()override{}
};
struct Port:ModemDataIo {
 CaFileModel ca;
 std::string rx,wire,body=response(),receiveOverride;std::vector<std::string> commands;
 size_t chunk=128,txChunk=7,left=0;int emptyReads=2,failCommand=-1;std::string clockText="24/02/29,12:00:02+00",clockReadOverride,clockModeOverride;int mode=0;bool stickyMode=false;
 bool tlsFailure=false,closed=false,closeFailure=false,txFail=false,silent=false,sendFailure=false,earlyClose=false;
 bool discardInput()override{assert(false);return false;}bool sendAttention()override{return false;}
 bool sendCommand(const char *s,size_t n)override{
  assert(n<=96&&n>0&&s[n-1]=='\r');commands.emplace_back(s,n);const std::string c(s,n);
  if(silent)return true;
  if(int(commands.size())==failCommand){rx+="\r\nERROR\r\n";return true;}
  if(ca.command(c,rx))return true;
  if(c=="AT+CTZU?\r"){rx+=clockModeOverride.empty()?"\r\n+CTZU: "+std::to_string(mode)+"\r\nOK\r\n":clockModeOverride;}
  else if(c=="AT+CTZU=0\r"){if(!stickyMode)mode=0;rx+="\r\nOK\r\n";}
  else if(c.rfind("AT+CCLK=",0)==0){clockText=c.substr(9,20);rx+="\r\nOK\r\n";}
  else if(c=="AT+CCLK?\r"){rx+=clockReadOverride.empty()?"\r\n+CCLK: \""+clockText+"\"\r\nOK\r\n":clockReadOverride;}
  else if(c.rfind("AT+QSSLOPEN=",0)==0)rx+=tlsFailure?"\r\nOK\r\n+QSSLOPEN: 0,579\r\n":"\r\nOK\r\n+QSSLOPEN: 0,0\r\n";
  else if(c.rfind("AT+QSSLSEND=",0)==0){left=std::stoul(c.substr(c.find(',')+1));assert(left&&left<=512);rx+="\r\n> ";}
  else if(c=="AT+QSSLRECV=0,128\r"){
   if(!receiveOverride.empty()){rx+=receiveOverride;return true;}
   size_t take=emptyReads-->0?0:std::min(size_t(128),body.size());
   rx+="\r\n+QSSLRECV: "+std::to_string(take)+"\r\n"+body.substr(0,take)+"\r\nOK\r\n";body.erase(0,take);
   if(earlyClose)rx+="+QSSLURC: \"closed\",0\r\n";
  }else if(c=="AT+QSSLCLOSE=0,0\r"){closed=true;rx+=closeFailure?"\r\nERROR\r\n":"\r\nOK\r\n";}
  else rx+="\r\nOK\r\n";
  return true;
 }
 int writeData(const uint8_t *b,size_t n)override{
  if(ca.left)return ca.write(b,n,rx);
  assert(left&&n&&n<=96);if(txFail)return -1;
  size_t take=std::min({n,txChunk,left});wire.append(reinterpret_cast<const char*>(b),take);left-=take;
  if(!left)rx+=sendFailure?"\r\nSEND FAIL\r\n":"\r\nSEND OK\r\n";
  return int(take);
 }
 int read(uint8_t *b,size_t n)override{size_t take=std::min({n,chunk,rx.size()});memcpy(b,rx.data(),take);rx.erase(0,take);return int(take);}
};
struct Run {
 Audio a;AudioSpeech speech{a,a};Mp3Speech player{speech,a};Esp32OcrAudioStorage storage;
 OcrSpeechReply reply{storage,player};Port io;CellularOcrUpload upload{io,reply};std::vector<uint8_t> jpeg;uint32_t now;SessionUtcClock clock;
 explicit Run(uint32_t start=0):jpeg(1029,0x1a),now(start){assert(clock.capture({1709208002000LL,now,1000,false},now));jpeg[0]=255;jpeg[1]=216;jpeg[jpeg.size()-2]=255;jpeg.back()=217;}
 bool begin(){return upload.begin(endpoint,id,jpeg.data(),jpeg.size(),now,true,clock);}
 void tick(uint32_t delta=1,bool allowed=true){now+=delta;reply.poll(now,false);upload.poll(now,allowed);if(!io.closed)assert(a.starts==0);if(!io.wire.empty())assert(upload.clockVerified()&&upload.caVerified());}
 void until(UploadState state){for(int i=0;i<20000&&upload.active()&&upload.state()!=state;++i)tick();assert(upload.state()==state);}
 void finish(){for(int i=0;i<30000&&(upload.active()||reply.active());++i)tick();}
};
int main(){unsigned cases=0;
 for(size_t chunk=1;chunk<=128;++chunk){Run r;r.io.chunk=chunk;assert(r.begin());r.finish();assert(r.upload.state()==UploadState::Done&&r.reply.state()==OcrReplyState::Done&&r.a.samples==1152&&!r.upload.borrowsImage());
  const auto split=r.io.wire.find("\r\n\r\n");assert(split!=std::string::npos);
  assert(r.io.wire.substr(split+4)==std::string(reinterpret_cast<const char*>(r.jpeg.data()),r.jpeg.size()));
  assert(r.io.wire.find("Authorization: Bearer "+std::string(token)+"\r\n")!=std::string::npos);
  assert(r.io.wire.find("Content-Length: 1029\r\n")!=std::string::npos);
  assert(r.io.commands[10]=="AT+QSSLCFG=\"sslversion\",0,3\r"&&r.io.commands[11]=="AT+QSSLCFG=\"seclevel\",0,1\r");++cases;
 }
 for(const char *host:{"", "bad\rhost", "-bad.com", "bad-.com", "bad..com","https://ocr.example.com","singlelabel","127.0.0.1"}){Run r;auto e=endpoint;e.host=host;assert(!r.upload.begin(e,id,r.jpeg.data(),r.jpeg.size(),0,true,r.clock)&&r.io.commands.empty());++cases;}
 for(const char *bad:{"", "short", "0123456789012345678901234567890\nXX"}){auto e=endpoint;e.token=bad;assert(!CellularOcrUpload::configured(e));++cases;}
 for(const char *bad:{"", "UFS:", "UFS:a\r.pem", "../x.pem", "UFS:dir/root.pem"}){auto e=endpoint;e.caFile=bad;assert(!CellularOcrUpload::configured(e));++cases;}
 for(unsigned command=1;command<=24;++command){Run r;r.io.failCommand=int(command);assert(r.begin());r.finish();assert(r.upload.state()==UploadState::Fault&&r.io.wire.empty()&&!r.upload.borrowsImage()&&!r.storage.data());++cases;}
 {Run r;r.io.tlsFailure=true;assert(r.begin());r.finish();assert(r.upload.fault()==UploadFault::Tls&&r.io.wire.empty());++cases;}
 for(auto state:{UploadState::CaPrepare,UploadState::ClockMode,UploadState::ClockSet,UploadState::ClockRead,UploadState::Configure,UploadState::Open,UploadState::OpenWait,UploadState::Prompt,UploadState::Writing,UploadState::SendAck,UploadState::Read,UploadState::Payload,UploadState::ReadTail,UploadState::Close}){
  Run r;r.io.chunk=1;assert(r.begin());r.until(state);r.upload.cancel();assert(r.upload.fault()==UploadFault::Cancelled&&!r.upload.borrowsImage()&&!r.storage.data()&&!r.a.amp);++cases;
 }
 for(bool stop:{false,true}){Run r;assert(r.begin());r.until(UploadState::Writing);r.tick(stop?1:101,!stop);assert(r.upload.fault()==(stop?UploadFault::NotAllowed:UploadFault::PollLate)&&!r.upload.borrowsImage());++cases;}
 {Run r;assert(r.begin());r.until(UploadState::Prompt);r.io.rx="+QIURC: \"pdpdeact\",1\r\n";r.tick();assert(r.upload.fault()==UploadFault::PdpLost&&r.io.wire.empty());++cases;}
 for(bool txFailure:{false,true}){Run r;r.io.txFail=txFailure;r.io.sendFailure=!txFailure;assert(r.begin());r.finish();assert(r.upload.fault()==UploadFault::Transport&&!r.storage.data());++cases;}
 for(const char *bad:{"+QSSLRECV: 129\r\n", "+QSSLRECV: -1\r\n", "+QSSLRECV: 0000\r\n", "OK\r\n"}){Run r;r.io.receiveOverride=bad;assert(r.begin());r.finish();assert(r.upload.fault()==UploadFault::Protocol&&!r.a.starts);++cases;}
 {Run r;r.io.earlyClose=true;assert(r.begin());r.finish();assert(r.upload.state()==UploadState::Fault&&!r.a.starts);++cases;}
 {Run r;r.io.closeFailure=true;assert(r.begin());r.finish();assert(r.upload.state()==UploadState::Fault&&!r.a.starts&&!r.storage.data());++cases;}
 {Run r;r.io.body.replace(r.io.body.find(id),32,std::string(32,'a'));assert(r.begin());r.finish();assert(r.upload.fault()==UploadFault::Response&&!r.a.starts);++cases;}
 {Run r;r.io.silent=true;assert(r.begin());for(int i=0;i<3100&&r.upload.active();++i)r.tick();assert(r.upload.fault()==UploadFault::Timeout);++cases;}
 {Run r(0xffffff00);assert(r.begin());r.finish();assert(r.upload.state()==UploadState::Done);++cases;}
 {Run r;r.io.txChunk=0;assert(r.begin());r.finish();assert(r.upload.fault()==UploadFault::Timeout);++cases;}
 // Largest camera JPEG crosses more than a thousand modem sends; no second copy.
 {Run r;r.jpeg.resize(512u*1024u,0x1a);r.jpeg[r.jpeg.size()-2]=255;r.jpeg.back()=217;r.io.txChunk=96;assert(r.begin());r.finish();assert(r.upload.state()==UploadState::Done);const auto split=r.io.wire.find("\r\n\r\n");assert(r.io.wire.substr(split+4)==std::string(reinterpret_cast<const char*>(r.jpeg.data()),r.jpeg.size()));++cases;}
 for(size_t size:{size_t(3),size_t(512u*1024u+1)}){Run r;r.jpeg.resize(size);assert(!r.begin()&&r.upload.fault()==UploadFault::Image&&r.io.commands.empty());++cases;}
 // An empty modem receive never acts as EOF; the HTTP idle deadline ends it.
 {Run r;r.io.body.resize(r.io.body.size()-1);assert(r.begin());r.finish();assert(r.upload.fault()==UploadFault::Response&&!r.a.starts&&!r.storage.data());++cases;}
 {Run r;r.io.emptyReads=100000;assert(r.begin());for(int i=0;i<7000&&r.upload.active();++i)r.tick(10);assert(r.upload.fault()==UploadFault::Response&&!r.a.starts);++cases;}
 // Clock failures cannot even open TLS, much less send authorization/JPEG.
 for(const char *bad:{"OK\r\n", "+CCLK: \"24/02/29,12:00:50+00\"\r\nOK\r\n", "+CCLK: \"24/02/29,15:00:02+12\"\r\nOK\r\n", "+CCLK: \"23/02/29,12:00:02+00\"\r\nOK\r\n", "+CCLK: \"24/02/29,12:00:02+00\"\r\n+CCLK: \"24/02/29,12:00:02+00\"\r\nOK\r\n"}){
  Run r;r.io.clockReadOverride=bad;assert(r.begin());r.finish();assert(r.upload.fault()==UploadFault::Clock&&!r.upload.clockVerified()&&r.io.wire.empty());
  for(const auto &c:r.io.commands){assert(c.rfind("AT+QSSLOPEN",0)!=0);}++cases;
 }
 for(const char *bad:{"OK\r\n", "+CTZU: 2\r\nOK\r\n", "+CTZU: 0\r\n+CTZU: 0\r\nOK\r\n"}){Run r;r.io.clockModeOverride=bad;assert(r.begin());r.finish();assert(r.upload.fault()==UploadFault::Clock&&r.io.wire.empty());++cases;}
 for(int mode:{1,3}){Run r;r.io.mode=mode;r.io.chunk=1;assert(r.begin());r.finish();assert(r.upload.state()==UploadState::Done&&r.upload.clockVerified());assert(std::count(r.io.commands.begin(),r.io.commands.end(),"AT+CTZU=0\r")==1&&std::count(r.io.commands.begin(),r.io.commands.end(),"AT+CTZU?\r")==2);++cases;}
 {Run r;assert(r.begin());r.finish();assert(std::count(r.io.commands.begin(),r.io.commands.end(),"AT+CTZU=0\r")==0);++cases;}
 {Run r;r.io.mode=3;r.io.stickyMode=true;assert(r.begin());r.finish();assert(r.upload.fault()==UploadFault::Clock&&r.io.wire.empty());++cases;}
 {Run r;r.io.mode=1;assert(r.begin());r.until(UploadState::ClockDisable);r.upload.cancel();assert(r.upload.fault()==UploadFault::Cancelled&&r.io.wire.empty());++cases;}
 {Run r;r.clock.clear();assert(!r.begin()&&r.upload.fault()==UploadFault::Clock&&r.io.commands.empty());++cases;}
 {Run r;r.now=300000;assert(!r.begin()&&r.upload.fault()==UploadFault::Clock&&r.io.commands.empty());++cases;}
 {Run r;r.now=299999;assert(r.begin());r.finish();assert(r.upload.fault()==UploadFault::Clock&&r.io.wire.empty());++cases;}
 // CA provisioning failures cannot open TLS or send the bearer token/JPEG.
 for(const char *file:{"RAM:root.pem","UFS:root.pem","UFS:../root.pem"}){auto e=endpoint;e.caFile=file;assert(!CellularOcrUpload::configured(e));++cases;}
 {Run r;auto e=endpoint;e.caPem="";assert(!r.upload.begin(e,id,r.jpeg.data(),r.jpeg.size(),r.now,true,r.clock)&&r.io.commands.empty());++cases;}
 for(bool corrupt:{false,true}){Run r;r.io.ca.exists=false;r.io.ca.corrupt=corrupt;assert(r.begin());r.finish();assert(r.io.ca.writes==1);if(corrupt){assert(r.upload.fault()==UploadFault::Certificate&&!r.upload.caVerified()&&r.io.wire.empty());for(const auto &c:r.io.commands)assert(c.rfind("AT+QSSLOPEN",0)!=0);}else assert(r.upload.state()==UploadState::Done&&r.upload.caVerified());++cases;}
 {Run r;r.io.ca.overrides["AT+QFCLOSE=7\r"]="ERROR\r\n";assert(r.begin());r.finish();assert(r.upload.fault()==UploadFault::Certificate&&r.io.wire.empty());++cases;}
 assert(liveAllocations==0);std::cout<<cases<<" cellular OCR upload scenarios PASS; simulated AT/TLS, binary fragmentation and ownership; no live network\n";
}
