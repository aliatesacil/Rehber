#include "../../firmware/protocol/CameraTransfer.h"
#include <cassert>
#include <iostream>
#include <vector>
#include <algorithm>
using namespace rehber::camera;
struct Sink {
 std::vector<uint8_t> staging,published;
 bool beginOk=true,writeOk=true,commitOk=true;unsigned begins=0,writes=0,commits=0,invalidations=0;
 void invalidate(){staging.clear();published.clear();++invalidations;}
 bool begin(uint32_t n){++begins;staging.assign(n,0);return beginOk;}
 bool write(uint32_t at,const uint8_t* p,size_t n){++writes;if(!writeOk)return false;assert(at+n<=staging.size());std::copy(p,p+n,staging.begin()+at);return true;}
 bool commit(uint64_t,uint32_t,uint32_t n,uint32_t){++commits;if(!commitOk)return false;assert(n==staging.size());published=staging;return true;}
};
struct Rig {
 Sink sink;Receiver<Sink> rx{sink};Stream<Sink> stream{rx};uint32_t now=100;
 std::vector<uint8_t> image;uint32_t seq=0,offset=0;
 explicit Rig(size_t n=1027){image.resize(n);for(size_t i=0;i<n;++i)image[i]=uint8_t(i*13);image[0]=0xff;image[1]=0xd8;image[n-2]=0xff;image[n-1]=0xd9;assert(rx.arm(0x123456789abcdef0ULL,23,now));}
 Packet packet(Op op){Packet p;p.op=op;p.epoch=0x123456789abcdef0ULL;p.ticket=23;p.sequence=seq;p.offset=offset;p.total=uint32_t(image.size());p.imageCrc=crc32(image.data(),image.size());return p;}
 static std::vector<uint8_t> wire(const Packet& p){std::vector<uint8_t> w(packetBytes);auto n=encode(p,w.data(),w.size());assert(n);w.resize(n);return w;}
 Result send(const Packet& p){auto w=wire(p);return rx.accept(w.data(),w.size(),now);}
 Result bytes(const std::vector<uint8_t>& w){Result result=Result::None;for(auto b:w){result=stream.feed(b,now);}return result;}
 void begin(){assert(send(packet(Op::Begin))==Result::Ack);seq=1;assert(sink.published.empty());}
 Packet chunk(size_t n=chunkBytes){auto p=packet(Op::Data);p.length=uint16_t(std::min(n,image.size()-offset));std::copy_n(image.data()+offset,p.length,p.data);return p;}
 void data(size_t n=chunkBytes){auto p=chunk(n);assert(send(p)==Result::Ack);offset+=p.length;++seq;assert(sink.published.empty());}
 void finish(){while(offset<image.size())data();assert(send(packet(Op::End))==Result::Ack);assert(rx.ready(now));assert(sink.published==image);}
 void failed(){assert(rx.state()==State::Failed);assert(!rx.ready(now));assert(sink.published.empty());assert(sink.staging.empty());Packet a;assert(!rx.takeAck(a));}
};
static unsigned cases=0;
int main(){
 const uint8_t known[]={'1','2','3','4','5','6','7','8','9'};assert(crc32(known,9)==0xcbf43926u);++cases;
 // Success at tiny, chunk and maximum boundaries; actual receiver CRC over all bytes.
 for(size_t n:{4u,5u,511u,512u,513u,1024u,1027u,imageLimit}){
  Rig r(n);r.begin();r.finish();assert(r.sink.commits==1);++cases;
 }
 {Rig r(4);r.begin();for(unsigned i=0;i<4;++i)r.data(1);r.finish();++cases;}
 // Every accepted packet may repeat after ACK loss, including END after commit.
 {Rig r;r.begin();auto begin=Rig::wire(r.packet(Op::Begin));(void)begin;
  Packet a;assert(r.rx.takeAck(a)&&a.op==Op::Ack&&a.sequence==0&&a.offset==0);
  auto p=r.chunk();assert(r.send(p)==Result::Ack);auto writes=r.sink.writes;
  assert(r.rx.takeAck(a));assert(r.send(p)==Result::Duplicate);assert(r.sink.writes==writes);
  assert(r.rx.takeAck(a)&&a.sequence==1&&a.offset==512);r.offset+=p.length;++r.seq;r.finish();
  auto end=r.packet(Op::End);assert(r.rx.takeAck(a));assert(r.send(end)==Result::Duplicate);assert(r.sink.commits==1);assert(r.rx.takeAck(a));++cases;}
 {Rig r;auto b=r.packet(Op::Begin);assert(r.send(b)==Result::Ack);assert(r.send(b)==Result::Duplicate);assert(r.sink.begins==1);++cases;}
 // Payload CRC detects every single flipped bit, including CRC/header corruption.
 {Rig base;base.begin();auto original=Rig::wire(base.chunk());
  for(size_t bit=0;bit<original.size()*8;++bit){Rig r;r.begin();auto w=original;w[bit/8]^=uint8_t(1u<<(bit%8));assert(r.rx.accept(w.data(),w.size(),r.now)==Result::Rejected);r.failed();++cases;}}
 // Metadata attacks with recomputed valid CRC must fail independently of CRC.
 for(unsigned variant=0;variant<12;++variant){Rig r;r.begin();auto p=r.chunk();
  switch(variant){case 0:p.epoch++;break;case 1:p.ticket++;break;case 2:p.sequence++;break;case 3:p.offset++;break;
   case 4:p.total++;break;case 5:p.imageCrc++;break;case 6:p.length=0;break;case 7:p.op=Op::Begin;break;
   case 8:p.op=Op::Ack;break;case 9:p.op=Op::Abort;break;case 10:p.sequence=UINT32_MAX;break;case 11:p.offset=UINT32_MAX;break;}
  assert(r.send(p)==Result::Rejected);r.failed();++cases;
 }
 for(unsigned variant=0;variant<7;++variant){Rig r;auto p=r.packet(Op::Begin);
  switch(variant){case 0:p.total=0;break;case 1:p.total=3;break;case 2:p.total=imageLimit+1;break;case 3:p.sequence=1;break;
   case 4:p.offset=1;break;case 5:p.length=1;break;case 6:p.op=Op::Data;break;}
  assert(r.send(p)==Result::Rejected);r.failed();++cases;
 }
 for(unsigned variant=0;variant<6;++variant){Rig r;r.begin();
  if(variant==0){auto p=r.packet(Op::End);assert(r.send(p)==Result::Rejected);}
  else if(variant==1){r.data();auto p=r.chunk();p.length=512;assert(r.send(p)==Result::Ack);r.offset+=512;++r.seq;p=r.chunk();p.length=4;assert(r.send(p)==Result::Rejected);}
  else {while(r.offset<r.image.size())r.data();auto p=r.packet(Op::End);
   if(variant==2)p.length=1;
   if(variant==3)p.sequence++;
   if(variant==4)p.offset--;
   if(variant==5)p.total--;
   assert(r.send(p)==Result::Rejected);}
  r.failed();++cases;
 }
 for(unsigned variant=0;variant<3;++variant){Rig r;
  if(variant==0)r.image[0]=0;
  if(variant==1)r.image.back()=0;
  if(variant==2){auto p=r.packet(Op::Begin);p.imageCrc^=1;assert(r.send(p)==Result::Ack);r.seq=1;while(r.offset<r.image.size()){auto d=r.chunk();d.imageCrc^=1;assert(r.send(d)==Result::Ack);r.offset+=d.length;++r.seq;}auto e=r.packet(Op::End);e.imageCrc^=1;assert(r.send(e)==Result::Rejected);}
  else {r.begin();while(r.offset<r.image.size())r.data();assert(r.send(r.packet(Op::End))==Result::Rejected);}
  r.failed();++cases;
 }
 // Sink failures never expose partial or previously published data.
 for(unsigned variant=0;variant<3;++variant){Rig r;
  if(variant==0){r.sink.beginOk=false;assert(r.send(r.packet(Op::Begin))==Result::Rejected);}
  if(variant==1){r.begin();r.sink.writeOk=false;assert(r.send(r.chunk())==Result::Rejected);}
  if(variant==2){r.begin();while(r.offset<r.image.size())r.data();r.sink.commitOk=false;assert(r.send(r.packet(Op::End))==Result::Rejected);}
  r.failed();++cases;
 }
 // Explicit cancellation/power loss at each state, including published image.
 for(unsigned stage=0;stage<4;++stage)for(unsigned power=0;power<2;++power){Rig r;
  if(stage>=1)r.begin();
  if(stage==2)r.data();
  if(stage==3)r.finish();
  if(power)r.rx.powerLost();else r.rx.cancel();assert(r.rx.state()==State::Idle);assert(!r.rx.ready(r.now));assert(r.sink.published.empty());
  assert(r.send(r.packet(Op::Begin))==Result::Rejected);++cases;
 }
 // Timing boundaries, uint32 wrap, duplicates cannot keep a transfer alive.
 for(uint32_t start:{100u,UINT32_MAX-50u}){
  {Rig r;r.now=start;r.rx.arm(5,7,start);assert(!r.rx.tick(start+idleLimitMs-1));assert(r.rx.tick(start+idleLimitMs));r.failed();++cases;}
  {Rig r;r.now=start;r.rx.arm(0x123456789abcdef0ULL,23,start);auto b=r.packet(Op::Begin);assert(r.send(b)==Result::Ack);r.now=start+1499;assert(r.send(b)==Result::Duplicate);r.now=start+1500;assert(r.send(b)==Result::Rejected);r.failed();++cases;}
  {Rig r(4);r.now=start;r.rx.arm(0x123456789abcdef0ULL,23,start);r.begin();r.finish();assert(r.rx.ready(start+lifetimeMs-1));assert(!r.rx.ready(start+lifetimeMs));r.failed();++cases;}
  {Rig r(1000);r.now=start;r.rx.arm(0x123456789abcdef0ULL,23,start);r.begin();for(unsigned i=1;i<30;++i){r.now=start+i*1000;r.data(1);}r.now=start+30000;assert(r.send(r.chunk(1))==Result::Rejected);r.failed();++cases;}
 }
 // New arm invalidates an old published image; old-session data cannot reappear.
 {Rig r;r.begin();r.finish();assert(r.rx.arm(42,24,r.now));assert(r.sink.published.empty());assert(r.send(r.packet(Op::End))==Result::Rejected);r.failed();++cases;}
 for(unsigned zero=0;zero<2;++zero){Rig r;assert(!r.rx.arm(zero?1:0,zero?0:1,1));r.failed();++cases;}
 {Rig r;r.begin();auto old=r.packet(Op::Begin);old.sequence=0;old.offset=0;r.data();assert(r.send(old)==Result::Rejected);r.failed();++cases;}
 // Stream byte fragmentation, concatenated messages and complete stop-and-wait.
 {Rig r;auto b=r.packet(Op::Begin);assert(r.bytes(Rig::wire(b))==Result::Ack);r.seq=1;
  while(r.offset<r.image.size()){auto d=r.chunk();assert(r.bytes(Rig::wire(d))==Result::Ack);r.offset+=d.length;++r.seq;}
  assert(r.bytes(Rig::wire(r.packet(Op::End)))==Result::Ack);assert(r.rx.ready(r.now));++cases;
 }
 // Every possible truncated DATA prefix times out rather than publishing.
 {Rig base; base.begin();auto w=Rig::wire(base.chunk());for(size_t n=1;n<w.size();++n){Rig r;r.begin();for(size_t i=0;i<n;++i)assert(r.stream.feed(w[i],r.now)==Result::None);r.stream.tick(r.now+1500);r.failed();++cases;}}
 {Rig r;assert(r.stream.feed('X',r.now)==Result::Rejected);r.failed();++cases;}
 {Rig r;auto w=Rig::wire(r.packet(Op::Begin));p16(w.data()+6,513);assert(r.bytes(w)==Result::Rejected);r.failed();++cases;}
 {Rig r;r.begin();r.stream.fault();r.failed();++cases;}
 {Rig r;r.begin();r.finish();r.rx.transportFault();r.failed();++cases;}
 // Decode truncation/length/null/capacity handling and outputs zeroed on failure.
 {Rig r;auto w=Rig::wire(r.packet(Op::Begin));for(size_t n=0;n<w.size();++n){Packet p;p.ticket=999;assert(!decode(w.data(),n,p));assert(p.ticket==0);++cases;}
  Packet p;assert(!decode(nullptr,40,p));assert(!encode(p,w.data(),w.size()));p=r.packet(Op::Begin);assert(!encode(p,nullptr,100));assert(!encode(p,w.data(),39));p.length=513;assert(!encode(p,w.data(),w.size()));++cases;}
 // Deterministic noise fuzz exercises strict stream bounds and fail-closed reset.
 uint32_t rng=0x1cdacafe;
 for(unsigned run=0;run<2000;++run){Rig r;for(unsigned i=0;i<700;++i){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;r.stream.feed(uint8_t(rng),r.now);}assert(!r.rx.ready(r.now));assert(r.sink.published.empty());++cases;}
 std::cout<<"{\"synthetic_cases\":"<<cases<<",\"max_image_bytes\":"<<imageLimit<<",\"Receiver_bytes\":"<<sizeof(Receiver<Sink>)<<",\"Stream_bytes\":"<<sizeof(Stream<Sink>)<<",\"physical_test\":false}"<<std::endl;
}
