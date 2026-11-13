#pragma once
#include "CameraTransfer.h"

namespace rehber::camera {
constexpr uint32_t retryMs=200;
constexpr unsigned transmitAttempts=5; // first transmission + four repeats
static_assert(retryMs*transmitAttempts<idleLimitMs,"fail locally before receiver idle timeout");
enum class SendState : uint8_t { Idle, Active, Complete, Failed };
enum class AckResult : uint8_t { Accepted, Duplicate, Rejected };
// Source contract: acquire pins one immutable image exclusively for this request;
// it returns its exact length and CRC. read is exact/bounded and copies bytes.
// release is safe after a failed acquire and invalidates access to that lease.
// No callback runs in IRQ context; caller serializes all calls. This interface
// does not prove freshness of capture or prevent an implementation lying about it.
template<class Source> class Sender {
 Source& source_;SendState state_=SendState::Idle;
 bool held_=false,waiting_=false,prepared_=false,sentAny_=false,abortPending_=false;
 uint64_t epoch_=0;uint32_t ticket_=0,total_=0,imageCrc_=0,offset_=0,sequence_=0;
 uint32_t started_=0,lastSent_=0,packetAt_=0,running_=~0u;unsigned attempts_=0;
 Packet pending_{};uint8_t previousAck_[headerBytes]{};bool haveAck_=false;
 void release(){if(held_){held_=false;source_.release();}}
 void fail(){abortPending_=sentAny_;release();waiting_=prepared_=false;state_=SendState::Failed;}
 bool prepare(){
  clearPacket(pending_);pending_.epoch=epoch_;pending_.ticket=ticket_;
  pending_.sequence=sequence_;pending_.offset=offset_;pending_.total=total_;pending_.imageCrc=imageCrc_;
  if(!sequence_)pending_.op=Op::Begin;
  else if(offset_<total_){
   pending_.op=Op::Data;const uint32_t left=total_-offset_;
   pending_.length=uint16_t(left>chunkBytes?chunkBytes:left);
   if(!source_.read(offset_,pending_.data,pending_.length)){fail();return false;}
   // Only the first read contributes; retries use this exact cached packet.
   running_=crcStep(running_,pending_.data,pending_.length);
  }else{
   if(~running_!=imageCrc_){fail();return false;}
   pending_.op=Op::End;
  }
  prepared_=true;return true;
 }
 public:
 explicit Sender(Source& source):source_(source){}
 ~Sender(){release();}
 Sender(const Sender&)=delete;Sender& operator=(const Sender&)=delete;
 Sender(Sender&&)=delete;Sender& operator=(Sender&&)=delete;
 SendState state()const{return state_;}
 uint32_t acknowledgedBytes()const{return offset_;}
 bool abortPending()const{return abortPending_;}
 // Host must arm its receiver with the same never-reused (epoch,ticket) first.
 // An active transfer is never implicitly replaced. A queued abort must be
 // drained, or powerLost called only after physical link queues are discarded.
 bool start(uint64_t epoch,uint32_t ticket,uint32_t now){
  if(state_==SendState::Active||abortPending_)return false;
  release();epoch_=epoch;ticket_=ticket;started_=lastSent_=now;
  total_=imageCrc_=offset_=sequence_=0;running_=~0u;attempts_=0;
  waiting_=prepared_=sentAny_=haveAck_=false;
  if(!epoch||!ticket){state_=SendState::Failed;return false;}
  held_=true;
  if(!source_.acquire(epoch,ticket,total_,imageCrc_)||total_<4||total_>imageLimit){fail();return false;}
  state_=SendState::Active;return true;
 }
 void tick(uint32_t now){
  if(state_!=SendState::Active)return;
  if(uint32_t(now-started_)>=lifetimeMs||
     (waiting_&&uint32_t(now-packetAt_)>=retryMs*transmitAttempts))fail();
 }
 // Handoff to a bounded UART queue, not proof of physical transmission. Caller
 // must report queue failure/overrun and cannot keep older packets after reset.
 bool next(Packet& out,uint32_t now){
  clearPacket(out);tick(now);if(state_!=SendState::Active)return false;
  if(waiting_&&uint32_t(now-lastSent_)<retryMs)return false;
  if(!prepared_&&!prepare())return false;
  out=pending_;if(!waiting_)packetAt_=now;waiting_=true;lastSent_=now;++attempts_;sentAny_=true;return true;
 }
 AckResult acceptAck(const uint8_t* wire,size_t n,uint32_t now){
  tick(now);if(state_!=SendState::Active&&state_!=SendState::Complete)return AckResult::Rejected;
  Packet a;if(!decode(wire,n,a)){if(state_==SendState::Active)fail();return AckResult::Rejected;}
  // An earlier ACK may arrive after the next packet is handed off. Ignore only
  // an exact byte-for-byte repeat of the last accepted ACK, without extending time.
  if(haveAck_&&n==headerBytes&&!std::memcmp(previousAck_,wire,n))return AckResult::Duplicate;
  if(state_!=SendState::Active)return AckResult::Rejected;
  if(!waiting_||a.op!=Op::Ack||a.length||a.epoch!=epoch_||a.ticket!=ticket_||
     a.total!=total_||a.imageCrc!=imageCrc_||a.sequence!=pending_.sequence||
     a.offset!=pending_.offset+pending_.length){fail();return AckResult::Rejected;}
  std::memcpy(previousAck_,wire,headerBytes);haveAck_=true;waiting_=prepared_=false;attempts_=0;
  if(pending_.op==Op::End){release();state_=SendState::Complete;return AckResult::Accepted;}
  offset_+=pending_.length;++sequence_;return AckResult::Accepted;
 }
 void cancel(){
  abortPending_=abortPending_||((state_==SendState::Active||state_==SendState::Complete)&&sentAny_);
  release();waiting_=prepared_=false;state_=SendState::Idle;
 }
 void transportFault(){if(state_==SendState::Active)fail();}
 // One best-effort abort, no retransmission or ACK protocol. Host must also use
 // its timeout/cancel path; this cannot promise immediate remote invalidation.
 bool takeAbort(Packet& out){
  clearPacket(out);if(!abortPending_)return false;
  out.op=Op::Abort;out.epoch=epoch_;out.ticket=ticket_;out.sequence=sequence_;
  out.offset=offset_;out.total=total_;out.imageCrc=imageCrc_;abortPending_=false;return true;
 }
 void powerLost(){release();state_=SendState::Idle;waiting_=prepared_=sentAny_=abortPending_=haveAck_=false;epoch_=0;ticket_=0;}
};
// ACK is always header-only. The stream owns a bounded 40-byte buffer and
// shares Sender's foreground context. Reset before every new request.
template<class Source> class AckStream {
 Sender<Source>& sender_;uint8_t bytes_[headerBytes]{};size_t used_=0;uint32_t firstAt_=0;
 public:
 explicit AckStream(Sender<Source>& sender):sender_(sender){}
 void reset(){used_=0;}
 void fault(){reset();sender_.transportFault();}
 void tick(uint32_t now){sender_.tick(now);if(used_&&uint32_t(now-firstAt_)>=idleLimitMs)fault();}
 // false means incomplete or rejected; sender.state() distinguishes failure.
 // Complete duplicate ACKs return true but do not refresh any deadline.
 bool feed(uint8_t byte,uint32_t now){
  tick(now);if(sender_.state()!=SendState::Active&&sender_.state()!=SendState::Complete){reset();return false;}
  if(!used_)firstAt_=now;
  bytes_[used_++]=byte;
  constexpr uint8_t prefix[6]={'R','C','A','M',1,uint8_t(Op::Ack)};
  if(used_<=6&&byte!=prefix[used_-1]){fault();return false;}
  if(used_==8&&u16(bytes_+6)!=0){fault();return false;}
  if(used_==headerBytes){reset();return sender_.acceptAck(bytes_,headerBytes,now)!=AckResult::Rejected;}
  return false;
 }
};
}
