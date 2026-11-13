#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace rehber::camera {
// Project-private v1; CRC detects transmission errors, not malicious peers.
constexpr size_t headerBytes=40, chunkBytes=512, packetBytes=headerBytes+chunkBytes;
constexpr uint32_t imageLimit=512u*1024u, idleLimitMs=1500, lifetimeMs=30000;
enum class Op : uint8_t { Begin=1, Data=2, End=3, Abort=4, Ack=5 };
struct Packet {
 Op op=Op::Begin; uint64_t epoch=0; uint32_t ticket=0, sequence=0, offset=0,total=0,imageCrc=0;
 uint16_t length=0; uint8_t data[chunkBytes]{};
};
// Clear in place: avoid a second ~552-byte temporary on the MCU stack.
inline void clearPacket(Packet& p){
 p.op=Op::Begin;p.epoch=0;p.ticket=p.sequence=p.offset=p.total=p.imageCrc=0;
 p.length=0;std::memset(p.data,0,sizeof(p.data));
}
inline uint16_t u16(const uint8_t* p){return uint16_t(p[0])|uint16_t(p[1])<<8;}
inline uint32_t u32(const uint8_t* p){return uint32_t(p[0])|uint32_t(p[1])<<8|uint32_t(p[2])<<16|uint32_t(p[3])<<24;}
inline uint64_t u64(const uint8_t* p){return uint64_t(u32(p))|uint64_t(u32(p+4))<<32;}
inline void p16(uint8_t* p,uint16_t v){p[0]=uint8_t(v);p[1]=uint8_t(v>>8);}
inline void p32(uint8_t* p,uint32_t v){for(unsigned i=0;i<4;++i)p[i]=uint8_t(v>>(8*i));}
inline void p64(uint8_t* p,uint64_t v){p32(p,uint32_t(v));p32(p+4,uint32_t(v>>32));}
inline uint32_t crcStep(uint32_t c,const uint8_t* p,size_t n){
 while(n--){c^=*p++;for(unsigned i=0;i<8;++i)c=(c>>1)^(0xedb88320u&(0u-(c&1u)));}return c;
}
inline uint32_t crc32(const uint8_t* p,size_t n){return ~crcStep(~0u,p,n);}
inline size_t encode(const Packet& p,uint8_t* out,size_t capacity){
 if(!out||!p.epoch||!p.ticket||p.length>chunkBytes||capacity<headerBytes+p.length||
    uint8_t(p.op)<1||uint8_t(p.op)>5)return 0;
 out[0]='R';out[1]='C';out[2]='A';out[3]='M';out[4]=1;out[5]=uint8_t(p.op);
 p16(out+6,p.length);p64(out+8,p.epoch);p32(out+16,p.ticket);p32(out+20,p.sequence);
 p32(out+24,p.offset);p32(out+28,p.total);p32(out+32,p.imageCrc);
 std::memcpy(out+headerBytes,p.data,p.length);
 p32(out+36,~crcStep(crcStep(~0u,out,36),out+headerBytes,p.length));return headerBytes+p.length;
}
inline bool decode(const uint8_t* in,size_t n,Packet& out){
 clearPacket(out);if(!in||n<headerBytes||in[0]!='R'||in[1]!='C'||in[2]!='A'||in[3]!='M'||in[4]!=1||
 in[5]<1||in[5]>5||u16(in+6)>chunkBytes||n!=headerBytes+u16(in+6)||!u64(in+8)||!u32(in+16))return false;
 if(u32(in+36)!=~crcStep(crcStep(~0u,in,36),in+headerBytes,n-headerBytes))return false;
 out.op=Op(in[5]);out.length=u16(in+6);out.epoch=u64(in+8);out.ticket=u32(in+16);
 out.sequence=u32(in+20);out.offset=u32(in+24);out.total=u32(in+28);out.imageCrc=u32(in+32);
 std::memcpy(out.data,in+headerBytes,out.length);return true;
}
enum class State : uint8_t { Idle, Armed, Receiving, Ready, Failed };
enum class Result : uint8_t { None, Ack, Duplicate, Rejected };
// Sink contract: begin/write operate only on private staging; commit publishes
// atomically; invalidate removes staging AND any previously published image.
// All callbacks are bounded/non-reentrant, never retain the supplied byte pointer.
// They run in foreground context, not in a UART IRQ. Caller serializes all access.
template<class Sink> class Receiver {
 Sink& sink_; State state_=State::Idle; uint64_t epoch_=0;uint32_t ticket_=0;
 uint32_t started_=0,progress_=0,total_=0,expectedCrc_=0,received_=0,next_=0,running_=~0u;
 uint8_t first_[2]{},last_[2]{};
 uint8_t previous_[packetBytes]{};size_t previousSize_=0;
 Packet ack_{};bool ackPending_=false;
 void invalidate(){sink_.invalidate();ackPending_=false;previousSize_=0;total_=received_=next_=0;running_=~0u;first_[0]=first_[1]=last_[0]=last_[1]=0;}
 Result fail(){invalidate();state_=State::Failed;return Result::Rejected;}
 void acknowledge(const Packet& p,const uint8_t* wire,size_t n){
  std::memcpy(previous_,wire,n);previousSize_=n;
  clearPacket(ack_);ack_.op=Op::Ack;ack_.epoch=epoch_;ack_.ticket=ticket_;ack_.sequence=p.sequence;
  ack_.offset=received_;ack_.total=total_;ack_.imageCrc=expectedCrc_;ackPending_=true;
 }
 public:
 explicit Receiver(Sink& sink):sink_(sink){}
 State state()const{return state_;}
 uint32_t received()const{return received_;}
 // Epoch/ticket must never repeat over a bridge reset or host reboot. This
 // component cannot manufacture persistent uniqueness; caller must enforce it.
 bool arm(uint64_t epoch,uint32_t ticket,uint32_t now){
  invalidate();epoch_=epoch;ticket_=ticket;started_=progress_=now;
  state_=(epoch&&ticket)?State::Armed:State::Failed;return state_==State::Armed;
 }
 void cancel(){invalidate();epoch_=0;ticket_=0;state_=State::Idle;}
 void powerLost(){cancel();}
 bool tick(uint32_t now){
  if(state_!=State::Armed&&state_!=State::Receiving&&state_!=State::Ready)return false;
  if(uint32_t(now-started_)>=lifetimeMs||
     (state_!=State::Ready&&uint32_t(now-progress_)>=idleLimitMs)){fail();return true;}return false;
 }
 bool ready(uint32_t now){tick(now);return state_==State::Ready;}
 bool takeAck(Packet& p){clearPacket(p);if(!ackPending_)return false;p=ack_;ackPending_=false;return true;}
 // Called on UART framing/overrun/CRC/partial-frame errors. Do not reuse session.
 void transportFault(){if(state_==State::Armed||state_==State::Receiving||state_==State::Ready)fail();}
 Result accept(const uint8_t* wire,size_t n,uint32_t now){
  tick(now);if(state_!=State::Armed&&state_!=State::Receiving&&state_!=State::Ready)return Result::Rejected;
  Packet p;if(!decode(wire,n,p))return fail();
  if(p.epoch!=epoch_||p.ticket!=ticket_)return fail();
  if(previousSize_==n&&!std::memcmp(previous_,wire,n)){
   // ACK loss: no second write/commit and no extension of either deadline.
   ackPending_=true;return Result::Duplicate;
  }
  if(state_==State::Ready)return fail();
  if(p.op==Op::Abort)return fail();
  if(state_==State::Armed){
   if(p.op!=Op::Begin||p.sequence||p.offset||p.length||p.total<4||p.total>imageLimit)return fail();
   total_=p.total;expectedCrc_=p.imageCrc;
   if(!sink_.begin(total_))return fail();
   next_=1;state_=State::Receiving;progress_=now;acknowledge(p,wire,n);return Result::Ack;
  }
  if(p.total!=total_||p.imageCrc!=expectedCrc_||p.sequence!=next_||p.offset!=received_)return fail();
  if(p.op==Op::Data){
   if(!p.length||p.length>total_-received_)return fail();
   if(!sink_.write(received_,p.data,p.length))return fail();
   for(size_t i=0;i<p.length;++i){if(received_+i<2)first_[received_+i]=p.data[i];last_[0]=last_[1];last_[1]=p.data[i];}
   running_=crcStep(running_,p.data,p.length);received_+=p.length;++next_;progress_=now;
   acknowledge(p,wire,n);return Result::Ack;
  }
  if(p.op!=Op::End||p.length||received_!=total_||~running_!=expectedCrc_||
     first_[0]!=0xff||first_[1]!=0xd8||last_[0]!=0xff||last_[1]!=0xd9)return fail();
  // SOI/EOI and CRC are transport checks, not full JPEG decoder validation.
  if(!sink_.commit(epoch_,ticket_,total_,expectedCrc_))return fail();
  state_=State::Ready;acknowledge(p,wire,n);return Result::Ack;
 }
};
// Strict framed UART parser. No resynchronization inside an armed transfer:
// malformed/oversize headers fail closed. reset() is required before each arm.
// Feed/poll must share receiver's foreground context; ISR only fills a bounded
// external ring. Ring overrun is a transportFault, never silent byte dropping.
template<class Sink> class Stream {
 Receiver<Sink>& receiver_;uint8_t data_[packetBytes]{};size_t used_=0,needed_=headerBytes;
 uint32_t firstAt_=0;
 public:
 explicit Stream(Receiver<Sink>& receiver):receiver_(receiver){}
 void reset(){used_=0;needed_=headerBytes;}
 void fault(){reset();receiver_.transportFault();}
 void tick(uint32_t now){receiver_.tick(now);if(used_&&uint32_t(now-firstAt_)>=idleLimitMs)fault();}
 Result feed(uint8_t byte,uint32_t now){
  tick(now);const auto s=receiver_.state();
  if(s!=State::Armed&&s!=State::Receiving&&s!=State::Ready){reset();return Result::Rejected;}
  if(!used_)firstAt_=now;
  data_[used_++]=byte;
  // Reject early noise rather than waiting for an entire bogus payload.
  constexpr uint8_t prefix[5]={'R','C','A','M',1};
  if(used_<=5&&byte!=prefix[used_-1]){fault();return Result::Rejected;}
  if(used_==headerBytes){
   if(u16(data_+6)>chunkBytes){fault();return Result::Rejected;}
   needed_=headerBytes+u16(data_+6);
  }
  if(used_==needed_){const size_t n=used_;reset();return receiver_.accept(data_,n,now);}return Result::None;
 }
};
}
