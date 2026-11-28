#include "../../firmware/protocol/CameraSender.h"
#include <cassert>
#include <vector>
#include <iostream>
#include <algorithm>
#include <type_traits>
using namespace rehber::camera;
struct Source {
 std::vector<uint8_t> image;bool held=false,acquireOk=true,readOk=true,badCrc=false;
 uint32_t sizeOverride=0;unsigned acquisitions=0,releases=0,reads=0;
 explicit Source(size_t n=1027):image(n){for(size_t i=0;i<n;++i)image[i]=uint8_t(i*19);image[0]=255;image[1]=216;image[n-2]=255;image[n-1]=217;}
 bool acquire(uint64_t,uint32_t,uint32_t& n,uint32_t& crc){assert(!held);held=true;++acquisitions;n=sizeOverride?sizeOverride:uint32_t(image.size());crc=crc32(image.data(),image.size())^(badCrc?1u:0u);return acquireOk;}
 bool read(uint32_t offset,uint8_t* p,size_t n){assert(held);++reads;if(!readOk)return false;assert(offset+n<=image.size());std::copy_n(image.data()+offset,n,p);return true;}
 void release(){assert(held);held=false;++releases;}
};
struct Store {
 std::vector<uint8_t> partial,image;unsigned writes=0,commits=0;
 void invalidate(){partial.clear();image.clear();}
 bool begin(uint32_t n){partial.resize(n);return true;}
 bool write(uint32_t o,const uint8_t* p,size_t n){assert(o+n<=partial.size());std::copy_n(p,n,partial.data()+o);++writes;return true;}
 bool commit(uint64_t,uint32_t,uint32_t,uint32_t){image=partial;++commits;return true;}
};
using Tx=Sender<Source>;
static_assert(!std::is_copy_constructible_v<Tx>&&!std::is_move_constructible_v<Tx>);
std::vector<uint8_t> wire(const Packet& p){std::vector<uint8_t> v(packetBytes);size_t n=encode(p,v.data(),v.size());assert(n);v.resize(n);return v;}
struct Pair {
 Source source;Store store;Tx tx{source};Receiver<Store> rx{store};uint32_t now=100;uint64_t epoch=456;uint32_t ticket=10;
 explicit Pair(size_t n=1027):source(n){assert(rx.arm(epoch,ticket,now));assert(tx.start(epoch,ticket,now));}
 Packet emit(){Packet p;assert(tx.next(p,now));return p;}
 Packet deliver(const Packet& p){auto v=wire(p);Result r=rx.accept(v.data(),v.size(),now);assert(r==Result::Ack||r==Result::Duplicate);Packet ack;assert(rx.takeAck(ack));return ack;}
 void accept(const Packet& p){auto v=wire(p);assert(tx.acceptAck(v.data(),v.size(),now)==AckResult::Accepted);}
 void step(){auto p=emit();auto a=deliver(p);accept(a);}
 void abort(){Packet a;assert(tx.takeAbort(a));auto v=wire(a);assert(rx.accept(v.data(),v.size(),now)==Result::Rejected);assert(store.image.empty());}
 void finish(){for(unsigned guard=0;tx.state()==SendState::Active&&guard<2000;++guard){step();now+=4;}assert(tx.state()==SendState::Complete);assert(rx.ready(now));assert(store.image==source.image);assert(source.releases==1&&!source.held);assert(store.commits==1);}
};
unsigned cases=0;
int main(){
 for(size_t n:{4u,511u,512u,513u,1027u,imageLimit}){Pair p(n);p.finish();assert(p.source.reads==(n+511)/512);++cases;}
 // Drop every 37th DATA or ACK on first attempt. Cached retry is byte-identical.
 for(unsigned mode=0;mode<2;++mode){Pair p(imageLimit);unsigned packets=0;
  while(p.tx.state()==SendState::Active){auto frame=p.emit();auto original=wire(frame);bool drop=(packets++%37)==0;
   if(drop){if(mode==1)p.deliver(frame);p.now+=retryMs;Packet retry=p.emit();assert(wire(retry)==original);frame=retry;}
   auto ack=p.deliver(frame);p.accept(ack);p.now+=4;
  }
  assert(p.tx.state()==SendState::Complete&&p.rx.ready(p.now));assert(p.store.image==p.source.image);assert(p.source.reads==1024&&p.store.writes==1024&&p.store.commits==1);++cases;
 }
 // Each individual packet's ACK may be lost, including END's commit ACK.
 for(unsigned drop=0;drop<5;++drop){Pair p;for(unsigned i=0;i<5;++i){auto frame=p.emit();auto a=p.deliver(frame);if(i==drop){p.now+=retryMs;auto repeat=p.emit();assert(wire(frame)==wire(repeat));a=p.deliver(repeat);}p.accept(a);}
  assert(p.tx.state()==SendState::Complete&&p.store.commits==1&&p.store.writes==3&&p.source.reads==3);++cases;
 }
 // Delayed duplicate ACK must not advance the next outstanding packet.
 {Pair p;auto begin=p.emit();auto ack=p.deliver(begin);p.accept(ack);auto data=p.emit();auto v=wire(ack);assert(p.tx.acceptAck(v.data(),v.size(),p.now)==AckResult::Duplicate);assert(p.tx.acknowledgedBytes()==0);Packet none;assert(!p.tx.next(none,p.now+199));p.accept(p.deliver(data));p.finish();++cases;}
 // All retries lost -> exactly five handoffs, then failure at 1000ms.
 for(uint32_t start:{100u,UINT32_MAX-400u}){Pair p;p.tx.powerLost();p.now=start;assert(p.tx.start(p.epoch,p.ticket,p.now));
  for(unsigned i=0;i<transmitAttempts;++i){p.now=start+i*retryMs;p.emit();Packet no;assert(!p.tx.next(no,p.now+retryMs-1));}
  p.tx.tick(start+1000);assert(p.tx.state()==SendState::Failed&&!p.source.held&&p.tx.abortPending());p.abort();assert(!p.tx.abortPending());++cases;
 }
 // Mutate every bit in an otherwise-valid ACK; exact packet CRC rejects it.
 {Pair base;auto ack=wire(base.deliver(base.emit()));for(size_t bit=0;bit<ack.size()*8;++bit){Pair p;p.emit();auto bad=ack;bad[bit/8]^=uint8_t(1u<<(bit%8));assert(p.tx.acceptAck(bad.data(),bad.size(),p.now)==AckResult::Rejected);assert(p.tx.state()==SendState::Failed&&p.source.releases==1);p.abort();++cases;}}
 // Incorrect metadata with a recomputed CRC also fails.
 for(unsigned variant=0;variant<9;++variant){Pair p;auto a=p.deliver(p.emit());switch(variant){
 case 0:a.epoch++;break;case 1:a.ticket++;break;case 2:a.sequence++;break;case 3:a.offset++;break;case 4:a.total++;break;
 case 5:a.imageCrc++;break;case 6:a.length=1;break;case 7:a.op=Op::Data;break;case 8:a.offset=UINT32_MAX;break;}
 auto v=wire(a);assert(p.tx.acceptAck(v.data(),v.size(),p.now)==AckResult::Rejected);assert(p.tx.state()==SendState::Failed);p.abort();++cases;
 }
 // ACK before any transmission cannot create progress.
 {Pair p;Packet a;a.op=Op::Ack;a.epoch=p.epoch;a.ticket=p.ticket;auto w=wire(a);assert(p.tx.acceptAck(w.data(),w.size(),p.now)==AckResult::Rejected);assert(p.tx.state()==SendState::Failed&&!p.tx.abortPending());++cases;}
 // Cancel/power fault/destruction releases the exclusive source lease once.
 for(unsigned stage=0;stage<4;++stage)for(unsigned mode=0;mode<3;++mode){Pair p;if(stage==1)p.emit();if(stage==2)p.step();if(stage==3)p.finish();
  if(mode==0)p.tx.cancel();else if(mode==1)p.tx.powerLost();else p.tx.transportFault();
  if(mode==2&&stage==3){assert(p.tx.state()==SendState::Complete);}else{assert(!p.source.held);}
  if(p.tx.abortPending())p.abort();
  p.tx.powerLost();assert(p.source.releases==1);++cases;
 }
 {Source s;{Tx tx(s);assert(tx.start(1,2,0));}assert(!s.held&&s.releases==1);++cases;}
 // An active lease or queued abort cannot be silently replaced.
 {Pair p;assert(!p.tx.start(1,2,p.now));assert(p.source.acquisitions==1);p.emit();p.tx.cancel();assert(!p.tx.start(1,2,p.now));p.abort();assert(p.tx.start(1,2,p.now));assert(p.source.acquisitions==2);++cases;}
 // acquire/read/metadata failure returns source lease; no stale buffer access.
 for(unsigned variant=0;variant<5;++variant){Source s;Tx t(s);
  if(variant==0)s.acquireOk=false;
  if(variant==1)s.sizeOverride=3;
  if(variant==2)s.sizeOverride=imageLimit+1;
  if(variant<3){assert(!t.start(1,2,0));assert(s.releases==1&&!s.held&&!t.abortPending());}
  else {assert(!t.start(variant==3?0:1,variant==4?0:1,0));assert(s.acquisitions==0&&s.releases==0);}
  ++cases;
 }
 {Pair p;p.step();p.source.readOk=false;Packet no;assert(!p.tx.next(no,p.now));assert(p.tx.state()==SendState::Failed);p.abort();++cases;}
 // Lying/mutated image CRC cannot cause END publication.
 {Pair p;p.tx.powerLost();p.rx.cancel();p.source.badCrc=true;assert(p.tx.start(p.epoch,11,p.now));assert(p.rx.arm(p.epoch,11,p.now));
  p.step();p.step();p.step();p.step();Packet no;assert(!p.tx.next(no,p.now));assert(p.tx.state()==SendState::Failed);assert(p.store.commits==0);p.abort();++cases;
 }
 // Sender caches a pending chunk; mutation cannot change its retried bytes.
 {Pair p;p.step();auto data=p.emit();auto original=wire(data);p.source.image[0]^=1;p.now+=retryMs;auto again=p.emit();assert(wire(again)==original&&p.source.reads==1);p.tx.cancel();p.abort();++cases;}
 // Mutation of a not-yet-read chunk violates the lease contract; whole-image
 // CRC still prevents END publication rather than accepting a mixed image.
 {Pair p;p.step();auto first=p.emit();p.source.image[700]^=1;p.accept(p.deliver(first));p.step();p.step();
  Packet none;assert(!p.tx.next(none,p.now));assert(p.tx.state()==SendState::Failed&&p.store.commits==0);p.abort();++cases;
 }
 // Full-frame lifetime applies despite continual new ACK progress and duplicates.
 for(uint32_t start:{100u,UINT32_MAX-400u}){Pair p(imageLimit);p.tx.powerLost();p.rx.cancel();p.now=start;assert(p.tx.start(p.epoch,p.ticket,start));assert(p.rx.arm(p.epoch,p.ticket,start));
  for(unsigned i=0;i<30;++i){p.step();p.now+=1000;}
  p.tx.tick(p.now);assert(p.tx.state()==SendState::Failed);p.abort();++cases;
 }
 // Slow/repeated old ACK never refreshes current packet retry deadline.
 {Pair p;auto ack=p.deliver(p.emit());p.accept(ack);auto v=wire(ack);for(unsigned i=0;i<5;++i){p.now=100+i*200;p.emit();assert(p.tx.acceptAck(v.data(),v.size(),p.now+199)==AckResult::Duplicate);}p.tx.tick(1100);assert(p.tx.state()==SendState::Failed);p.abort();++cases;}
 // END-ACK duplicates are harmless; no second release or publication.
 {Pair p;Packet final;while(p.tx.state()==SendState::Active){auto f=p.emit();final=p.deliver(f);p.accept(final);}auto v=wire(final);assert(p.tx.acceptAck(v.data(),v.size(),p.now)==AckResult::Duplicate);assert(p.source.releases==1&&p.store.commits==1);p.tx.cancel();p.abort();++cases;}
 // Polling late does not renew a packet's 1000ms deadline or permit a burst.
 for(uint32_t start:{100u,UINT32_MAX-400u}){Pair p;p.tx.powerLost();p.now=start;assert(p.tx.start(p.epoch,p.ticket,start));p.emit();
  Packet no;assert(!p.tx.next(no,start+1000));assert(p.tx.state()==SendState::Failed&&p.source.releases==2);p.abort();++cases;
 }
 // END commit may precede final ACK delivery. Exhaustion queues an abort
 // that invalidates that already-published receiver image when delivered.
 {Pair p;for(unsigned i=0;i<4;++i)p.step();
  for(unsigned i=0;i<5;++i){auto end=p.emit();assert(end.op==Op::End);p.deliver(end);assert(p.rx.ready(p.now));p.now+=retryMs;}
  p.tx.tick(p.now);assert(p.tx.state()==SendState::Failed&&p.store.commits==1);p.abort();assert(!p.rx.ready(p.now));++cases;
 }
 // If ABORT itself is lost, receiver publication persists only to its own
 // absolute expiry. A sender-local failure cannot revoke remote state alone.
 {Pair p;for(unsigned i=0;i<4;++i)p.step();auto end=p.emit();p.deliver(end);p.tx.cancel();Packet lost;assert(p.tx.takeAbort(lost));
  assert(p.rx.ready(p.now));assert(!p.rx.ready(100+lifetimeMs));assert(p.store.image.empty());++cases;
 }
 // Real codec + both incremental streams, one byte per simulated foreground step.
 {Pair p(513);Stream<Store> inbound(p.rx);AckStream<Source> outbound(p.tx);
  while(p.tx.state()==SendState::Active){auto data=wire(p.emit());for(auto b:data)inbound.feed(b,p.now);
   Packet a;assert(p.rx.takeAck(a));auto ack=wire(a);bool complete=false;for(auto b:ack)complete=outbound.feed(b,p.now);
   assert(complete);p.now+=4;
  }assert(p.tx.state()==SendState::Complete&&p.store.image==p.source.image);++cases;
 }
 // A truncated ACK is not consumed; retries/timeout remain bounded.
 for(unsigned n=1;n<headerBytes;++n){Pair p;AckStream<Source> stream(p.tx);auto ack=wire(p.deliver(p.emit()));
  for(unsigned i=0;i<n;++i)assert(!stream.feed(ack[i],p.now));
  stream.tick(p.now+1500);assert(p.tx.state()==SendState::Failed&&!p.source.held);p.abort();++cases;
 }
 // Explicit UART overrun, bad ACK length and prefix reject in constant space.
 for(unsigned variant=0;variant<3;++variant){Pair p;AckStream<Source> stream(p.tx);auto ack=wire(p.deliver(p.emit()));
  if(variant==0)stream.fault();
  if(variant==1){ack[6]=1;for(auto b:ack)stream.feed(b,p.now);}
  if(variant==2)stream.feed('X',p.now);
  assert(p.tx.state()==SendState::Failed);p.abort();++cases;
 }
 // Deterministic noise never advances an armed sender or leaks its lease.
 uint32_t random=0xabcdef01;
 for(unsigned n=0;n<1000;++n){Pair p;AckStream<Source> stream(p.tx);p.emit();for(unsigned i=0;i<100;++i){random^=random<<13;random^=random>>17;random^=random<<5;stream.feed(uint8_t(random),p.now);}
  assert(p.tx.state()==SendState::Failed&&!p.source.held&&p.tx.acknowledgedBytes()==0);p.abort();++cases;
 }
 std::cout<<"{\"synthetic_cases\":"<<cases<<",\"max_image_bytes\":"<<imageLimit<<",\"host_sender_bytes\":"<<sizeof(Tx)<<",\"physical_test\":false}\n";
}
