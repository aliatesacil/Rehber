#include "NrfOcrTransfer.h"
#include <cassert>
#include <string>
#include <vector>
#include <algorithm>
extern "C" {
#include "../../firmware/nrf91/RehberNrf91Cell/src/cell.h"
void mock_reset();void mock_advance(unsigned);uint32_t mock_time();
void mock_http(const uint8_t*,size_t,size_t,unsigned);size_t mock_sent_size();const uint8_t*mock_sent_data();
void mock_fail_close();void mock_fail_network();int mock_closed();
}
using namespace rehber_v11;
static unsigned checks;
#define CHECK(x) do{assert(x);++checks;}while(0)
struct Serial: NrfSerialIo {
 std::vector<uint8_t> tx,rx;size_t chunk=19;unsigned commands=0;bool bad_crc=false;
 bool clearRx()override{rx.clear();return true;}
 uint32_t nowMs()const override{return mock_time();}
 int receive(uint8_t*p,size_t n)override{n=std::min({n,rx.size(),chunk});std::copy_n(rx.begin(),n,p);rx.erase(rx.begin(),rx.begin()+n);return int(n);}
 int transmit(const uint8_t*p,size_t n)override{
  n=std::min(n,chunk);
  for(size_t i=0;i<n;i++){
   if(p[i]){tx.push_back(p[i]);continue;}if(tx.empty())continue;
   rc_frame request{},response{};assert(rc_unpack(tx.data(),tx.size(),&request));tx.clear();commands++;
   if(request.op==RC_ABORT)cell_cancel(); // Same immediate cancel as Nordic main.
   cell_execute(&request,&response);uint8_t encoded[RC_ENCODED];size_t bytes=rc_pack(&response,encoded,sizeof(encoded));assert(bytes);
   if(bad_crc&&bytes>4)encoded[3]^=1;
   rx.insert(rx.end(),encoded,encoded+bytes);
  }
  return int(n);
 }
};
struct Storage:rehber_v10::OcrAudioStorage {
 std::vector<uint8_t> bytes;size_t cap=0;bool fail=false;
 bool reserve(size_t n)override{cap=n;return !fail;}
 bool append(const uint8_t*p,size_t n)override{if(fail||bytes.size()+n>cap)return false;bytes.insert(bytes.end(),p,p+n);return true;}
 const uint8_t*data()const override{return bytes.data();}size_t size()const override{return bytes.size();}
 void clear()override{std::fill(bytes.begin(),bytes.end(),0);bytes.clear();cap=0;}
};
static const char*id="0123456789abcdef0123456789abcdef";
static const std::string pem="-----BEGIN CERTIFICATE-----\n"+std::string(2000,'A')+"\n-----END CERTIFICATE-----\n";
static const NrfOcrEndpoint endpoint={"internet","ocr.example.com","0123456789abcdef0123456789abcdef",pem.c_str()};
static std::vector<uint8_t> jpeg(2048,42);
static std::string http(std::string length="288",std::string req=id){return "HTTP/1.1 200 OK\r\nContent-Length: "+length+"\r\nContent-Type: audio/mpeg\r\nX-Audio-Format: mp3_16000_mono\r\nX-Request-Id: "+req+"\r\n\r\n"+std::string(288,'m');}
static void run(NrfOcrTransfer&t,unsigned limit=100000){for(unsigned i=0;i<limit&&t.active();i++){mock_advance(1);t.poll(mock_time());}CHECK(!t.active());}
struct Fixture{
 Serial io;NrfCellClient client{io};Storage storage;NrfOcrTransfer transfer{client,storage};std::string reply=http();
 Fixture(){mock_reset();mock_http(reinterpret_cast<const uint8_t*>(reply.data()),reply.size(),RC_PAYLOAD,0);}
 bool begin(){return transfer.begin(endpoint,1234,1791300000,id,jpeg.data(),jpeg.size(),mock_time());}
};
int main(){
 jpeg[0]=255;jpeg[1]=216;jpeg[jpeg.size()-2]=255;jpeg.back()=217;
 for(size_t chunk: {size_t(1),size_t(19),size_t(96),size_t(768)}){
  Fixture f;f.io.chunk=chunk;mock_http(reinterpret_cast<const uint8_t*>(f.reply.data()),f.reply.size(),chunk,2);
  CHECK(f.begin());CHECK(f.transfer.borrowsInputs()&&!f.transfer.audio());run(f.transfer);
  CHECK(f.transfer.state()==NrfOcrState::Done&&f.transfer.audioBytes()==288&&mock_closed());
  CHECK(!f.transfer.borrowsInputs());std::string sent(reinterpret_cast<const char*>(mock_sent_data()),mock_sent_size());
  CHECK(sent.find("POST /v1/read HTTP/1.1\r\nHost: ocr.example.com\r\n")==0);
  CHECK(sent.find("Content-Length: 2048\r\n")!=std::string::npos&&sent.find(std::string("X-Request-Id: ")+id+"\r\n")!=std::string::npos);
  CHECK(sent.substr(sent.size()-jpeg.size())==std::string(reinterpret_cast<const char*>(jpeg.data()),jpeg.size()));
  CHECK(f.storage.bytes==std::vector<uint8_t>(288,'m'));f.transfer.resetAfterPowerOff();CHECK(f.storage.size()==0&&f.client.state()==CellClientState::Idle);
 }
 for(int variant=0;variant<7;variant++){
  Fixture f;
  if(variant==0)f.reply=http("288","11111111111111111111111111111111");
  if(variant==1)f.reply=http("289");
  if(variant==2)f.reply=http("287");
  if(variant==3)f.reply.replace(9,3,"401");
  if(variant==4)f.reply.replace(f.reply.find("audio/mpeg"),10,"text/plain");
  if(variant==5)f.reply.insert(f.reply.find("\r\n\r\n"),"\r\nTransfer-Encoding: chunked");
  if(variant==6)f.storage.fail=true;
  mock_http(reinterpret_cast<const uint8_t*>(f.reply.data()),f.reply.size(),768,0);CHECK(f.begin());run(f.transfer);
  CHECK(f.transfer.state()==NrfOcrState::Fault&&!f.transfer.audio()&&!f.storage.size()&&!f.transfer.borrowsInputs());CHECK(mock_closed());
 }
 {Fixture f;mock_fail_close();CHECK(f.begin());run(f.transfer);CHECK(f.transfer.state()==NrfOcrState::Fault&&!f.transfer.audio());}
 {Fixture f;CHECK(f.begin());f.io.bad_crc=true;run(f.transfer);CHECK(f.transfer.state()==NrfOcrState::Fault&&!f.transfer.audio());}
 {Fixture f;CHECK(f.begin());mock_advance(201);f.transfer.poll(mock_time());run(f.transfer);CHECK(f.transfer.fault()==NrfOcrFault::Timeout&&!f.transfer.borrowsInputs());}
 // Stop during each pipeline phase, including partially transmitted binary frames.
 for(unsigned tick=0;tick<600;tick+=7){
  Fixture f;CHECK(f.begin());for(unsigned i=0;i<tick&&f.transfer.active();i++){mock_advance(1);f.transfer.poll(mock_time());}
  f.transfer.cancel();run(f.transfer);CHECK(f.transfer.state()==NrfOcrState::Fault&&!f.transfer.audio()&&!f.transfer.borrowsInputs());
 }
 {Fixture f;auto e=endpoint;e.token="injected\r\nHeader: x";CHECK(!f.transfer.begin(e,1,1791300000,id,jpeg.data(),jpeg.size(),mock_time()));CHECK(f.io.commands==0);}
 {Fixture f;auto e=endpoint;e.caPem=nullptr;CHECK(!f.transfer.begin(e,1,1791300000,id,jpeg.data(),jpeg.size(),mock_time()));}
 {Fixture f;auto e=endpoint;e.host=nullptr;CHECK(!f.transfer.begin(e,1,1791300000,id,jpeg.data(),jpeg.size(),mock_time()));}
 {Fixture f;CHECK(!f.transfer.begin(endpoint,1,0,id,jpeg.data(),jpeg.size(),mock_time()));CHECK(f.io.commands==0);}
 {Fixture f;std::vector<uint8_t> largest(512*1024,42);largest[0]=255;largest[1]=216;largest[largest.size()-2]=255;largest.back()=217;
  f.reply=http("256000");f.reply.resize(f.reply.size()-288);f.reply+=std::string(256000,'m');f.io.chunk=96;
  mock_http(reinterpret_cast<const uint8_t*>(f.reply.data()),f.reply.size(),768,0);
  CHECK(f.transfer.begin(endpoint,42,1791300000,id,largest.data(),largest.size(),mock_time()));run(f.transfer,200000);
  CHECK(f.transfer.state()==NrfOcrState::Done&&f.transfer.audioBytes()==256000&&mock_sent_size()>largest.size());
 }
 {Fixture f;std::vector<uint8_t> tooLarge(512*1024+1,42);CHECK(!f.transfer.begin(endpoint,1,1791300000,id,tooLarge.data(),tooLarge.size(),mock_time()));CHECK(!f.io.commands);}
 printf("PASS: %u coupled ESP32 client/OCR HTTP parser/actual Nordic backend assertions; SDK network mocked; no real TLS or OCR service execution\n",checks);
}
