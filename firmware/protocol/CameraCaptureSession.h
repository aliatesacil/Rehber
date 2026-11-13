#pragma once
#include "HostFrameStore.h"
#include "CameraSender.h"
namespace rehber::camera {
// Project-private control v1. Separate bounded dispatcher must distinguish
// 32-byte RCTL controls from RCAM image packets, reset on link faults/overrun.
constexpr size_t controlBytes=32;
constexpr uint32_t captureWaitMs=4000,controlWaitMs=1000,sessionMs=8000;
enum class ControlOp:uint8_t { Request=1,Ready=2,Go=3,Done=4,Cancel=5,Error=6 };
struct Control {ControlOp op=ControlOp::Request;uint64_t epoch=0;uint32_t ticket=0,bytes=0,crc=0;};
inline bool validControl(const Control& c){
 if(!c.epoch||!c.ticket||uint8_t(c.op)<1||uint8_t(c.op)>6)return false;
 bool frame=c.op==ControlOp::Ready||c.op==ControlOp::Go||c.op==ControlOp::Done;
 return frame?(c.bytes>=4&&c.bytes<=imageLimit):(!c.bytes&&!c.crc);
}
inline bool encodeControl(const Control& c,uint8_t* out,size_t capacity){
 if(!out||capacity<controlBytes||!validControl(c))return false;
 out[0]='R';out[1]='C';out[2]='T';out[3]='L';out[4]=1;out[5]=uint8_t(c.op);out[6]=out[7]=0;
 p64(out+8,c.epoch);p32(out+16,c.ticket);p32(out+20,c.bytes);p32(out+24,c.crc);p32(out+28,crc32(out,28));return true;
}
inline bool decodeControl(const uint8_t* in,size_t n,Control& c){
 c={};if(!in||n!=controlBytes||in[0]!='R'||in[1]!='C'||in[2]!='T'||in[3]!='L'||in[4]!=1||in[6]||in[7]||u32(in+28)!=crc32(in,28))return false;
 Control v{ControlOp(in[5]),u64(in+8),u32(in+16),u32(in+20),u32(in+24)};if(!validControl(v))return false;c=v;return true;
}
inline bool identity(const Control& a,const Control& b){return a.epoch==b.epoch&&a.ticket==b.ticket;}
inline bool sameFrame(const Control& a,const Control& b){return identity(a,b)&&a.bytes==b.bytes&&a.crc==b.crc;}
enum class HostSessionState:uint8_t { Idle,Capturing,Receiving,AwaitDone,Complete,Failed };
// Link: bool sendControl(Control), bool sendImage(Packet), bool discardLink().
// All callbacks bounded, non-reentrant foreground calls, copy arguments; same
// clock/context as Receiver/Guard. IRQ only feeds bounded external queues.
// Owns protocol flow, not physical pins, persistent IDs, DMA, JPEG decode or OCR.
template<class Guard,class Link> class HostCaptureSession {
 HostFrameStore& store_;Receiver<HostFrameStore>& rx_;Guard& guard_;Link& link_;
 HostSessionState state_=HostSessionState::Idle;Control request_{},frame_{};
 uint64_t lastEpoch_=0;uint32_t lastTicket_=0,started_=0,phaseAt_=0,sentAt_=0;OcrJobInfo job_{};
 bool active()const{return state_==HostSessionState::Capturing||state_==HostSessionState::Receiving||state_==HostSessionState::AwaitDone;}
 void fail(){rx_.cancel();guard_.cancel();link_.discardLink();state_=HostSessionState::Failed;job_={};}
 bool send(ControlOp op){Control c=op==ControlOp::Request?request_:frame_;c.op=op;if(!link_.sendControl(c)){fail();return false;}return true;}
 public:
 HostCaptureSession(HostFrameStore& s,Receiver<HostFrameStore>& r,Guard& g,Link& l):store_(s),rx_(r),guard_(g),link_(l){}
 HostCaptureSession(const HostCaptureSession&)=delete;HostCaptureSession& operator=(const HostCaptureSession&)=delete;
 HostCaptureSession(HostCaptureSession&&)=delete;HostCaptureSession& operator=(HostCaptureSession&&)=delete;
 ~HostCaptureSession(){if(active())fail();}
 HostSessionState state()const{return state_;}
 bool request(uint64_t epoch,uint32_t ticket,uint32_t now,bool pose){
  store_.poll(now);
  if(active()||!epoch||!ticket||epoch<lastEpoch_||(epoch==lastEpoch_&&ticket<=lastTicket_)||!store_.available()||!guard_.canAcquire(now,pose,true))return false;
  if(!link_.discardLink()){fail();return false;}
  rx_.cancel();lastEpoch_=epoch;lastTicket_=ticket;request_={ControlOp::Request,epoch,ticket,0,0};frame_={};job_={};started_=phaseAt_=sentAt_=now;state_=HostSessionState::Capturing;return send(ControlOp::Request);
 }
 void poll(uint32_t now,bool pose){
  store_.poll(now);if(!active())return;
  bool lease=state_==HostSessionState::Capturing?store_.available():store_.captureLeaseHeld();
  if(!guard_.canAcquire(now,pose,lease)||uint32_t(now-started_)>=sessionMs){fail();return;}
  if(state_==HostSessionState::Capturing){
   if(uint32_t(now-phaseAt_)>=captureWaitMs){fail();return;}
   if(uint32_t(now-sentAt_)>=retryMs){sentAt_=now;send(ControlOp::Request);}return;
  }
  rx_.tick(now);if(rx_.state()==State::Failed){fail();return;}
  if(state_==HostSessionState::AwaitDone&&uint32_t(now-phaseAt_)>=controlWaitMs){fail();return;}
  // GO loss is retried only until first BEGIN; it never rearms the receiver.
  if(state_==HostSessionState::Receiving&&rx_.state()==State::Armed&&uint32_t(now-sentAt_)>=retryMs){
   if(uint32_t(now-phaseAt_)>=controlWaitMs){fail();return;}sentAt_=now;send(ControlOp::Go);
  }
 }
 bool control(const uint8_t* wire,size_t n,uint32_t now,bool pose){
  poll(now,pose);Control c;if(!decodeControl(wire,n,c)){if(active())fail();return false;}
  if(state_==HostSessionState::Complete)return c.op==ControlOp::Done&&sameFrame(c,frame_)&&store_.matches(job_.token,now);
  if(!active())return false;
  if(!identity(c,request_)){fail();return false;}
  if(c.op==ControlOp::Ready){
   if(state_==HostSessionState::Capturing){
    // Arm NOW, but reserve with ORIGINAL request time: slow capture consumes
    // the global freshness budget, never the receiver's initial idle timeout.
    if(!store_.available()||!rx_.arm(c.epoch,c.ticket,now)||!store_.reserve(c.epoch,c.ticket,started_)){fail();return false;}
    frame_=c;state_=HostSessionState::Receiving;phaseAt_=sentAt_=now;return send(ControlOp::Go);
   }
   if(!sameFrame(c,frame_)){fail();return false;}return send(ControlOp::Go);
  }
  if(c.op==ControlOp::Done&&state_==HostSessionState::AwaitDone&&sameFrame(c,frame_)){
   // DONE proves only that the cooperating Sender accepted the final ACK.
   // It is neither cryptographic proof nor physical camera freshness evidence.
   if(!sealCaptureForOcr(store_,rx_,guard_,now,pose,job_)){fail();return false;}
   state_=HostSessionState::Complete;return true;
  }
  fail();return false;
 }
 bool image(const uint8_t* wire,size_t n,uint32_t now,bool pose){
  poll(now,pose);if(!active())return false;
  if(state_!=HostSessionState::Receiving&&state_!=HostSessionState::AwaitDone){fail();return false;}
  Packet p;if(!decode(wire,n,p)||p.epoch!=frame_.epoch||p.ticket!=frame_.ticket||p.total!=frame_.bytes||p.imageCrc!=frame_.crc){fail();return false;}
  auto result=rx_.accept(wire,n,now);if(result!=Result::Ack&&result!=Result::Duplicate){fail();return false;}
  Packet ack;if(!rx_.takeAck(ack)||!link_.sendImage(ack)){fail();return false;}
  if(rx_.ready(now)&&state_!=HostSessionState::AwaitDone){state_=HostSessionState::AwaitDone;phaseAt_=now;}return true;
 }
 bool job(uint32_t now,OcrJobInfo& out){out={};if(state_!=HostSessionState::Complete||!store_.matches(job_.token,now))return false;out=job_;return true;}
 void transportFault(){if(active())fail();}
 // STOP also revokes an already completed job. External network/TTS queues
 // and all other RAM writers still require their own cancellation/ownership.
 void stop(){store_.cancelAll();rx_.cancel();guard_.cancel();link_.discardLink();job_={};state_=HostSessionState::Idle;}
};
enum class CaptureResult:uint8_t { Pending,Ready,Failed };
enum class BridgeSessionState:uint8_t { Idle,Capturing,Ready,Streaming,Done,Failed };
// Driver: begin(epoch,ticket,now), poll(now,Control& captured)->CaptureResult,
// cancel(), and immutable Sender Source acquire/read/release methods. poll's
// Ready metadata MUST describe the same pinned image acquired by Sender.
// Caller qualifies the actual camera freshness, capture/DMA and clock backend.
template<class Driver,class Link> class BridgeCaptureSession {
 Driver& driver_;Link& link_;Sender<Driver> sender_;BridgeSessionState state_=BridgeSessionState::Idle;
 Control request_{},frame_{};uint64_t lastEpoch_=0;uint32_t lastTicket_=0,started_=0,phaseAt_=0,sentAt_=0;
 bool active()const{return state_==BridgeSessionState::Capturing||state_==BridgeSessionState::Ready||state_==BridgeSessionState::Streaming;}
 void fail(){sender_.powerLost();driver_.cancel();link_.discardLink();state_=BridgeSessionState::Failed;}
 bool send(ControlOp op){Control c=frame_;c.op=op;if(!link_.sendControl(c)){fail();return false;}return true;}
 public:
 BridgeCaptureSession(Driver& d,Link& l):driver_(d),link_(l),sender_(d){}
 BridgeCaptureSession(const BridgeCaptureSession&)=delete;BridgeCaptureSession& operator=(const BridgeCaptureSession&)=delete;
 BridgeCaptureSession(BridgeCaptureSession&&)=delete;BridgeCaptureSession& operator=(BridgeCaptureSession&&)=delete;
 ~BridgeCaptureSession(){sender_.powerLost();driver_.cancel();}
 BridgeSessionState state()const{return state_;}
 void poll(uint32_t now){
  if(active()&&uint32_t(now-started_)>=sessionMs){fail();return;}
  if(state_==BridgeSessionState::Capturing){
   if(uint32_t(now-phaseAt_)>=captureWaitMs){fail();return;}
   Control c;auto result=driver_.poll(now,c);
   if(result==CaptureResult::Failed){fail();return;}
   if(result==CaptureResult::Ready){if(!validControl(c)||c.op!=ControlOp::Ready||!identity(c,request_)){fail();return;}frame_=c;state_=BridgeSessionState::Ready;phaseAt_=sentAt_=now;send(ControlOp::Ready);}return;
  }
  if(state_==BridgeSessionState::Ready||state_==BridgeSessionState::Done){
   if(uint32_t(now-phaseAt_)>=controlWaitMs){if(state_==BridgeSessionState::Ready)fail();return;}
   if(uint32_t(now-sentAt_)>=retryMs){sentAt_=now;send(state_==BridgeSessionState::Ready?ControlOp::Ready:ControlOp::Done);}return;
  }
  if(state_==BridgeSessionState::Streaming){
   sender_.tick(now);if(sender_.state()==SendState::Failed){fail();return;}
   Packet p;if(sender_.next(p,now)){
    if(p.total!=frame_.bytes||p.imageCrc!=frame_.crc||!link_.sendImage(p)){fail();return;}
   }
   if(sender_.state()==SendState::Failed)fail();
  }
 }
 bool control(const uint8_t* wire,size_t n,uint32_t now){
  poll(now);Control c;if(!decodeControl(wire,n,c)){if(active())fail();return false;}
  if(c.op==ControlOp::Request){
   if(identity(c,request_)&&state_!=BridgeSessionState::Idle&&state_!=BridgeSessionState::Failed){
    if(state_==BridgeSessionState::Ready)return send(ControlOp::Ready);
    if(state_==BridgeSessionState::Done)return send(ControlOp::Done);
    return true; // duplicate never recaptures or extends a deadline
   }
   if(active()){fail();return false;}
   if(c.epoch<lastEpoch_||(c.epoch==lastEpoch_&&c.ticket<=lastTicket_))return false;
   if(!link_.discardLink()){fail();return false;}
   sender_.powerLost();driver_.cancel();request_=c;frame_={};lastEpoch_=c.epoch;lastTicket_=c.ticket;started_=phaseAt_=sentAt_=now;state_=BridgeSessionState::Capturing;
   if(!driver_.begin(c.epoch,c.ticket,now)){fail();return false;}return true;
  }
  if(!identity(c,request_)){if(active())fail();return false;}
  if(c.op==ControlOp::Cancel||c.op==ControlOp::Error){fail();return true;}
  if(c.op==ControlOp::Go&&sameFrame(c,frame_)){
   if(state_==BridgeSessionState::Ready){if(!sender_.start(c.epoch,c.ticket,now)){fail();return false;}state_=BridgeSessionState::Streaming;poll(now);return state_==BridgeSessionState::Streaming;}
   if(state_==BridgeSessionState::Streaming)return true;
   if(state_==BridgeSessionState::Done)return send(ControlOp::Done);
  }
  if(active())fail();
  return false;
 }
 bool image(const uint8_t* wire,size_t n,uint32_t now){
  poll(now);if(state_!=BridgeSessionState::Streaming&&state_!=BridgeSessionState::Done)return false;
  auto result=sender_.acceptAck(wire,n,now);if(result==AckResult::Rejected){fail();return false;}
  if(sender_.state()==SendState::Complete){
   if(state_!=BridgeSessionState::Done){driver_.cancel();state_=BridgeSessionState::Done;phaseAt_=sentAt_=now;return send(ControlOp::Done);}
  }return true;
 }
 void powerLost(){sender_.powerLost();driver_.cancel();link_.discardLink();state_=BridgeSessionState::Idle;}
 void transportFault(){if(active())fail();}
};
}
