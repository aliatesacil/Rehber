#include "../../firmware/protocol/HostFrameStore.h"
#include "../../firmware/protocol/BridgePowerGuard.h"
#include <cassert>
#include <iostream>
#include <vector>
#include <algorithm>
using namespace rehber::camera;
unsigned cases=0;
std::vector<uint8_t> image(size_t n){std::vector<uint8_t> b(n);for(size_t i=0;i<n;++i)b[i]=uint8_t(i*73+19);b[0]=255;b[1]=216;b[n-2]=255;b[n-1]=217;return b;}
void publish(HostFrameStore& s,const std::vector<uint8_t>& b,uint32_t now=100,uint64_t epoch=3,uint32_t ticket=5){
 assert(s.reserve(epoch,ticket,now));assert(s.begin(b.size()));
 for(uint32_t at=0;at<b.size();){size_t n=std::min(size_t(chunkBytes),b.size()-at);assert(s.write(at,b.data()+at,n));at+=n;}
 assert(s.commit(epoch,ticket,b.size(),crc32(b.data(),b.size())));assert(s.owner()==FrameOwner::Published);
}
void readAll(HostFrameStore& s,const OcrJobInfo& job,const std::vector<uint8_t>& b,uint32_t now,size_t capacity=512){
 uint8_t out[512];size_t copied=999;uint32_t at=0;
 while(at<b.size()){
  assert(s.read(job.token,at,out,capacity,now,copied)==FrameRead::Data);
  assert(copied==std::min({size_t(512),capacity,b.size()-at}));assert(std::equal(out,out+copied,b.begin()+at));at+=copied;
 }
 assert(s.read(job.token,at,nullptr,0,now,copied)==FrameRead::End&&copied==0);
}
struct IO {
 std::vector<uint8_t> ram;HostFrameStore store;Receiver<HostFrameStore> rx;bool mr=false,powerOn=false;
 explicit IO(size_t n=4096):ram(n),store(ram.data(),ram.size()),rx(store){}
 bool request(bool b){mr=b;return true;}bool quietUart(){return true;}bool power(bool b){powerOn=b;return true;}
 void invalidateAcquisition(){rx.powerLost();}
};
using Guard=BridgePowerGuard<IO>;
struct Rig {
 IO io;Guard guard{io};uint32_t now=100,id=0;BridgePowerSample sample{};
 explicit Rig(size_t n=4096):io(n){sample.valid=true;sample.hostMv=3300;sample.faultN=sample.uartQuiet=true;guard.begin(now);}
 void send(){sample.id=++id;sample.at=now;guard.poll(now,sample);}
 void advance(){++now;send();}
 void online(){guard.qualify({true,true,true,true,true});sample.powerHigh=sample.requestHigh=sample.ready=false;sample.bridgeMv=0;send();for(unsigned i=0;i<20;++i)advance();assert(guard.clearFault(now));assert(guard.requestOn(now));sample.powerHigh=true;sample.bridgeMv=3300;for(unsigned i=0;i<6;++i)advance();assert(guard.state()==PowerState::ReadyWait);sample.requestHigh=true;for(unsigned i=0;i<6;++i)advance();sample.ready=true;advance();assert(guard.state()==PowerState::Online);}
 Packet packet{};std::vector<uint8_t> bytes;uint32_t seq=0;
 Result transmit(){uint8_t wire[packetBytes];auto n=encode(packet,wire,sizeof(wire));assert(n);return io.rx.accept(wire,n,now);}
 void begin(size_t n=513,bool pose=true){assert(beginHostCapture(io.store,io.rx,guard,3,5,now,pose));bytes=image(n);packet.total=n;packet.imageCrc=crc32(bytes.data(),n);packet.epoch=3;packet.ticket=5;assert(transmit()==Result::Ack);seq=1;}
 void complete(){for(uint32_t at=0;at<bytes.size();){packet.op=Op::Data;packet.offset=at;packet.sequence=seq++;packet.length=std::min(size_t(chunkBytes),bytes.size()-at);std::copy_n(bytes.data()+at,packet.length,packet.data);assert(transmit()==Result::Ack);at+=packet.length;}packet.op=Op::End;packet.offset=bytes.size();packet.sequence=seq;packet.length=0;assert(transmit()==Result::Ack);assert(io.rx.ready(now));}
};
int main(){
 // Full 512KiB byte-for-byte transport + bounded reads without a second image.
 for(size_t n:{4u,511u,512u,513u,4097u,524288u})for(size_t chunk:{1u,37u,512u}){
  auto b=image(n);std::vector<uint8_t> ram(n);HostFrameStore s(ram.data(),ram.size());publish(s,b);OcrJobInfo j;assert(s.seal(101,j));assert(j.bytes==n&&j.crc==crc32(b.data(),n)&&j.requestedAt==100);readAll(s,j,b,101,chunk);assert(s.release(j.token,102)&&s.available());++cases;
 }
 // Neither capture nor receiver owns an immutable OCR job; normal power-off
 // and later faults cannot discard it. User STOP can, including stale results.
 for(size_t n:{4u,513u,524288u})for(bool takeFinalAck:{false,true}){
  Rig r(n);r.online();r.begin(n);r.complete();if(takeFinalAck){Packet ack;assert(r.io.rx.takeAck(ack)&&ack.op==Op::Ack&&ack.sequence==r.seq);}
  auto before=r.io.ram;OcrJobInfo j;assert(sealCaptureForOcr(r.io.store,r.io.rx,r.guard,r.now,true,j));assert(!r.io.powerOn&&!r.io.mr&&r.guard.state()==PowerState::Latched);assert(!r.io.rx.ready(r.now));readAll(r.io.store,j,r.bytes,r.now);
  r.guard.powerLost();r.io.rx.transportFault();r.io.rx.cancel();assert(r.io.store.matches(j.token,r.now));
  assert(!beginHostCapture(r.io.store,r.io.rx,r.guard,4,1,r.now,true));
  assert(r.io.rx.arm(4,1,r.now));r.packet.op=Op::Begin;r.packet.epoch=4;r.packet.ticket=1;r.packet.sequence=r.packet.offset=r.packet.length=0;assert(r.transmit()==Result::Rejected);
  assert(!r.io.store.reserve(4,1,r.now)&&!r.io.store.begin(4)&&!r.io.store.write(0,r.bytes.data(),4)&&!r.io.store.commit(3,5,n,j.crc));assert(r.io.ram==before);readAll(r.io.store,j,r.bytes,r.now);
  r.io.store.cancelAll();assert(!r.io.store.matches(j.token,r.now));size_t copied=1;uint8_t out[4];assert(r.io.store.read(j.token,0,out,4,r.now,copied)==FrameRead::Invalid&&!copied);assert(r.io.store.available());++cases;
 }
 // Faults before handoff, missing pose, incomplete/expired receiver, and stale
 // physical power observations must never create a job grant.
 for(unsigned mode=0;mode<8;++mode){Rig r;r.online();r.begin();if(mode!=2)r.complete();
  if(mode==0)r.guard.powerLost();
  if(mode==1)r.io.rx.transportFault();
  if(mode==3)r.io.rx.cancel();
  if(mode==4)r.now+=30000;
  if(mode==5)r.now+=6;
  if(mode==7){r.sample.ready=false;r.advance();}
  OcrJobInfo j;j.bytes=123;assert(!sealCaptureForOcr(r.io.store,r.io.rx,r.guard,r.now,mode!=6,j));assert(j.bytes==0&&j.token.generation==0&&r.io.store.owner()!=FrameOwner::OcrJob);++cases;
 }
 for(bool pose:{false,true}){Rig r;if(!pose)r.online();assert(!beginHostCapture(r.io.store,r.io.rx,r.guard,3,5,r.now,pose));assert(r.io.store.owner()==FrameOwner::Free);++cases;}
 // Duplicate END is safe before handoff; after handoff it cannot modify a job.
 {Rig r;r.online();r.begin();r.complete();assert(r.transmit()==Result::Duplicate);OcrJobInfo j;assert(sealCaptureForOcr(r.io.store,r.io.rx,r.guard,r.now,true,j));assert(r.transmit()==Result::Rejected);readAll(r.io.store,j,r.bytes,r.now);++cases;}
 // Source lease ordering: Receiver.arm invalidates source, then reserve is
 // applied. Arming alone cannot grant a mutable slot while a sealed job exists.
 {Rig r;r.online();r.begin();assert(r.io.store.owner()==FrameOwner::Capture);r.guard.finish();assert(r.io.store.available());++cases;}
 // Ocr lifetime starts at original request, survives uint32 time wrap, and
 // repeated matches/reads never extend it. Source lifetime is shorter.
 for(uint32_t start:{100u,UINT32_MAX-100u}){
  for(unsigned stage=0;stage<3;++stage){uint8_t ram[4];HostFrameStore s(ram,4);auto b=image(4);if(stage==2)publish(s,b,start);else{assert(s.reserve(3,5,start));if(stage==1)assert(s.begin(4));}s.poll(start+29999);assert(!s.available());s.poll(start+30000);assert(s.available());++cases;}
  {uint8_t ram[4];HostFrameStore s(ram,4);publish(s,image(4),start);OcrJobInfo j;assert(s.seal(start+29999,j));for(uint32_t t:{30000u,59998u,59999u})assert(s.matches(j.token,start+t));assert(!s.matches(j.token,start+60000)&&s.available());++cases;}
  {uint8_t ram[4];HostFrameStore s(ram,4);publish(s,image(4),start);OcrJobInfo j;assert(!s.seal(start+30000,j)&&s.available());++cases;}
 }
 // Invalid destination never writes image RAM, returns no partial result.
 for(unsigned mode=0;mode<7;++mode){auto b=image(513);uint8_t ram[513],out[512];HostFrameStore s(ram,sizeof(ram));publish(s,b);OcrJobInfo j;assert(s.seal(100,j));size_t n=22;uint32_t offset=0;uint8_t* dst=out;size_t cap=512;
  switch(mode){case 0:dst=nullptr;break;case 1:cap=0;break;case 2:offset=514;break;case 3:offset=UINT32_MAX;break;case 4:dst=ram;break;case 5:dst=ram+512;cap=1;break;case 6:dst=reinterpret_cast<uint8_t*>(UINTPTR_MAX-1);cap=512;break;}
  assert(s.read(j.token,offset,dst,cap,100,n)==FrameRead::Invalid&&n==0);assert(std::equal(b.begin(),b.end(),ram)&&s.matches(j.token,100));++cases;
 }
 // Wrong identity/generation and old tokens cannot read/release another job.
 for(unsigned mode=0;mode<4;++mode){uint8_t ram[4],out[4];HostFrameStore s(ram,4);publish(s,image(4));OcrJobInfo j;assert(s.seal(100,j));auto token=j.token;if(mode==0)++token.epoch;if(mode==1)++token.ticket;if(mode==2)++token.generation;if(mode==3)token={};size_t n=1;assert(!s.matches(token,100)&&!s.release(token,100));assert(s.read(token,0,out,4,100,n)==FrameRead::Invalid&&!n);assert(s.matches(j.token,100));++cases;}
 {uint8_t ram[4];HostFrameStore s(ram,4);publish(s,image(4));OcrJobInfo first,second;assert(s.seal(100,first));assert(s.release(first.token,100));assert(!s.reserve(3,5,101)&&!s.reserve(2,9,101)&&!s.reserve(3,4,101));publish(s,image(4),101,3,6);assert(s.seal(101,second)&&second.token.generation==first.token.generation+1);assert(!s.matches(first.token,101)&&!s.release(first.token,101));assert(s.release(second.token,101));assert(s.reserve(4,1,102));s.cancelAll();assert(!s.reserve(4,1,103));++cases;}
 {uint8_t ram[4];HostFrameStore s(ram,4,UINT64_MAX-1);publish(s,image(4));OcrJobInfo j;assert(s.seal(100,j)&&j.token.generation==UINT64_MAX);assert(s.release(j.token,100));assert(!s.available()&&!s.reserve(4,1,101));++cases;}
 // Unallocated/invalid buffers, never dereferenced on failed reservation.
 for(unsigned mode=0;mode<5;++mode){uint8_t ram[4];uint8_t* p=ram;size_t cap=4;if(mode==0)p=nullptr;if(mode==1)cap=3;if(mode==2)cap=0;if(mode==3)cap=SIZE_MAX;if(mode==4)p=reinterpret_cast<uint8_t*>(UINTPTR_MAX-2);HostFrameStore s(p,cap);assert(!s.available()&&!s.reserve(1,1,0));++cases;}
 {uint8_t ram[4];HostFrameStore s(ram,4);assert(!s.reserve(0,1,0)&&!s.reserve(1,0,0));OcrJobInfo j;size_t n=1;assert(!s.seal(0,j)&&!s.begin(4)&&!s.write(0,ram,1)&&!s.commit(1,1,4,0));assert(s.read({},0,ram,4,0,n)==FrameRead::Invalid&&!n);++cases;}
 // Capture bounds/failure clears only capture data; no premature reads.
 for(unsigned mode=0;mode<10;++mode){uint8_t ram[513];auto b=image(513);HostFrameStore s(ram,sizeof(ram));assert(s.reserve(3,5,100));bool ok=false;
  if(mode<3){ok=s.begin(mode==0?3:mode==1?514:imageLimit+1);}
  else{assert(s.begin(513));size_t n=512;const uint8_t* p=b.data();uint32_t offset=0;switch(mode){case 3:p=nullptr;break;case 4:n=0;break;case 5:n=513;break;case 6:offset=1;break;case 7:p=ram;break;case 8:p=ram+512;n=1;break;case 9:offset=UINT32_MAX;break;}ok=s.write(offset,p,n);}
  assert(!ok&&s.available());++cases;
 }
 for(unsigned mode=0;mode<7;++mode){uint8_t ram[4],out[4];auto b=image(4);HostFrameStore s(ram,4);assert(s.reserve(3,5,100)&&s.begin(4));if(mode==5)b[0]=0;if(mode==6)b[3]=0;assert(s.write(0,b.data(),mode==4?3:4));size_t n=22;assert(s.read({},0,out,4,100,n)==FrameRead::Invalid&&!n);assert(!s.commit(mode==0?4:3,mode==1?6:5,mode==2?5:4,crc32(b.data(),4)^(mode==3?1:0)));assert(s.available());++cases;}
 // Invalidation before sealing discards bytes; publication cannot be read yet.
 {uint8_t ram[4],out[4];HostFrameStore s(ram,4);publish(s,image(4));size_t n=1;assert(s.read({},0,out,4,100,n)==FrameRead::Invalid&&!n);s.invalidate();OcrJobInfo j;assert(!s.seal(100,j)&&s.available());++cases;}
 std::cout<<"{\"synthetic_cases\":"<<cases<<",\"host_store_bytes\":"<<sizeof(HostFrameStore)<<",\"full_512KiB_joint_transfer\":true,\"physical_test\":false}\n";
}
