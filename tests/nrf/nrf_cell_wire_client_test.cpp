#include "NrfCellClient.h"
#include <cassert>
#include <string>
#include <vector>
#include <algorithm>
#include <cstdio>
using namespace rehber_v11;
unsigned checks;
#define CHECK(x) do{assert(x);++checks;}while(0)
struct Serial:NrfSerialIo {
 uint32_t now=0;int chunk=96;bool bad=false,holdOpen=false,badCRC=false,wrongSession=false,extra=false;std::vector<uint8_t> incoming,part;
 std::vector<rc_frame> requests;rc_frame held{};
 uint32_t nowMs()const override{return now;}
 bool clearRx()override{incoming.clear();return !bad;}
 void reply(rc_frame f){uint8_t b[RC_ENCODED];if(wrongSession)f.session++;size_t n=rc_pack(&f,b,sizeof(b));assert(n);if(badCRC)b[n-3]^=1;incoming.insert(incoming.end(),b,b+n);if(extra)incoming.push_back(1);}
 int transmit(const uint8_t*p,size_t n)override{
  if(bad){return -1;}n=std::min(n,size_t(chunk));
  for(size_t i=0;i<n;i++){
   if(p[i])part.push_back(p[i]);else if(!part.empty()){
    rc_frame f{};assert(rc_unpack(part.data(),part.size(),&f));requests.push_back(f);part.clear();
    f.length=0;if(f.op==RC_OPEN&&holdOpen){held=f;continue;}
    if(f.op==RC_ABORT&&held.id){held.status=RC_CANCELLED;reply(held);held={};}
    if(f.op==RC_RECV){f.length=3;f.data[0]=0;f.data[1]=255;f.data[2]=23;}
    reply(f);
   }
  }return int(n);
 }
 int receive(uint8_t*p,size_t n)override{
  if(bad){return -1;}n=std::min(n,incoming.size());std::copy_n(incoming.begin(),n,p);incoming.erase(incoming.begin(),incoming.begin()+n);return int(n);
 }
};
static void run(Serial&s,NrfCellClient&c,unsigned n=100){for(unsigned i=0;i<n;i++){++s.now;c.poll();}}
static void begin(Serial&s,NrfCellClient&c){CHECK(c.begin(1234567,"internet","ocr.example.com",1024,1791300000));run(s,c);CHECK(c.state()==CellClientState::Complete&&c.response()->status==RC_OK);}
int main(){
 CHECK(rc_crc((const uint8_t*)"123456789",9)==0xcbf43926);
 for(size_t size=0;size<=RC_PAYLOAD;size++){
  rc_frame a{},b{};a.session=0xabcde0123400ULL;a.id=0x80000001;a.op=RC_SEND;a.length=uint16_t(size);
  for(size_t i=0;i<size;i++){a.data[i]=uint8_t(i);}uint8_t encoded[RC_ENCODED];size_t n=rc_pack(&a,encoded,sizeof(encoded));
  CHECK(n>0&&n<=RC_ENCODED&&encoded[n-1]==0);CHECK(rc_unpack(encoded,n-1,&b)&&a.session==b.session&&a.id==b.id&&a.length==b.length&&!memcmp(a.data,b.data,size));
  if(size==RC_PAYLOAD)for(size_t i=0;i<n-1;i++){encoded[i]^=1;CHECK(!rc_unpack(encoded,n-1,&b));encoded[i]^=1;}
 }
 {rc_frame f{};uint8_t b[RC_ENCODED]{};CHECK(!rc_pack(&f,b,sizeof(b)));CHECK(!rc_unpack(b,sizeof(b),&f));f.session=1;f.id=1;f.op=RC_CONFIG;CHECK(!rc_pack(&f,b,RC_ENCODED-1));}
 for(const char*bad:{"","a","-ocr.example.com","ocr-.example.com","ocr..example.com","ocr.example.com\r\nX: evil","127.0.0.1","ocr/example.com"})CHECK(!cell_label(bad,strlen(bad),true));
 {char t[21];CHECK(cell_calendar(1709251199,t)&&std::string(t)=="24/02/29,23:59:59+00");CHECK(!cell_calendar(4102444800ULL,t));}
 for(int chunk:{1,3,96}){
  Serial s;s.chunk=chunk;NrfCellClient c(s);begin(s,c);uint8_t data[RC_PAYLOAD];for(size_t i=0;i<sizeof(data);i++)data[i]=uint8_t(i);
  CHECK(c.request(RC_SEND,data,sizeof(data)));run(s,c,1000);CHECK(c.response()&&c.response()->status==RC_OK&&s.requests.back().length==RC_PAYLOAD);
  CHECK(c.request(RC_RECV,nullptr,0));run(s,c);CHECK(c.response()&&c.response()->length==3&&c.response()->data[0]==0);
  CHECK(c.request(RC_CLOSE,nullptr,0));run(s,c);CHECK(c.response()&&!c.request(RC_SEND,data,1));c.resetAfterPowerOff();CHECK(c.state()==CellClientState::Idle);
 }
 for(int scenario=0;scenario<4;scenario++){
  Serial s;NrfCellClient c(s);CHECK(c.begin(1,"internet","ocr.example.com",512,1791300000));
  if(scenario==0){s.bad=true;}if(scenario==1)s.badCRC=true;if(scenario==2)s.wrongSession=true;if(scenario==3)s.extra=true;
  run(s,c);CHECK(c.state()==CellClientState::Fault&&!c.response()&&!c.active());
 }
 for(unsigned cut=0;cut<30;cut++){
  Serial s;s.chunk=3;s.holdOpen=true;NrfCellClient c(s);begin(s,c);CHECK(c.request(RC_OPEN,nullptr,0));run(s,c,cut);CHECK(c.abort());run(s,c,1000);
  CHECK(c.response()&&c.response()->op==RC_ABORT&&c.response()->status==RC_OK);CHECK(s.requests.size()==3);CHECK(!c.request(RC_RECV,nullptr,0));
 }
 {Serial s;NrfCellClient c(s);begin(s,c);CHECK(c.abort());run(s,c);CHECK(c.response()&&c.response()->op==RC_ABORT);}
 {Serial s;NrfCellClient c(s);CHECK(c.begin(1,"internet","ocr.example.com",512,1791300000));s.now=201;c.poll();CHECK(c.fault()==CellClientFault::ServiceGap);}
 {Serial s;s.now=UINT32_MAX-10;NrfCellClient c(s);begin(s,c);s.chunk=0;CHECK(c.request(RC_SEND,(const uint8_t*)"x",1));run(s,c,15001);CHECK(c.fault()==CellClientFault::Timeout);}
 {Serial s;s.chunk=0;NrfCellClient c(s);CHECK(c.begin(1,"internet","ocr.example.com",512,1791300000));CHECK(c.abort());run(s,c,10001);CHECK(c.fault()==CellClientFault::Timeout);}
 // Deterministic malformed stream corpus with arbitrary delimiter/code lengths.
 uint32_t rng=1;for(unsigned k=0;k<10000;k++){uint8_t b[RC_ENCODED];rng=rng*1664525+1013904223;size_t n=rng%sizeof(b);for(size_t i=0;i<n;i++){rng=rng*1664525+1013904223;b[i]=uint8_t(rng>>24);}rc_frame f{};CHECK(!rc_unpack(b,n,&f));}
 printf("PASS: %u C/C++ wire, CRC, range, client correlation, partial I/O, cancellation and malformed-stream assertions\n",checks);
}
