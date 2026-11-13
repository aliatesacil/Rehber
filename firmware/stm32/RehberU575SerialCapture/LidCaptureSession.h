#pragma once
#include "CameraDmaCore.h"
#include <cstdint>
#include <cstddef>
namespace rehber_v11 {
struct LidCaptureProfile {
 bool physicallyVerified=false;
 uint8_t discardFrames=0;
 uint16_t minimumWarmupMs=0;
};
struct LidImageView {const uint8_t* data=nullptr;size_t bytes=0;uint32_t ticket=0,capturedAt=0;};
struct LidCaptureIo {
 virtual ~LidCaptureIo()=default;
 virtual uint32_t now()const=0;
 virtual bool poseAllowed()const=0;
 virtual bool acquire()=0;
 virtual bool poweredBegin()=0;
 virtual void poweredPoll()=0;
 virtual bool interfaceReady()const=0;
 virtual bool powerOff()const=0;
 virtual bool powerFault()const=0;
 virtual bool configBegin()=0;
 virtual void configPoll()=0;
 virtual bool configReady()const=0;
 virtual bool configFailed()const=0;
 virtual bool dmaRequest()=0;
 virtual void dmaPoll()=0;
 virtual void dmaCancel()=0;
 virtual bool dmaStatus(CameraDmaPhase&,CameraDmaResult&,bool&,size_t&)const=0;
 virtual const uint8_t* dmaData(size_t&)const=0;
 virtual bool dmaRelease()=0;
 virtual void poweredStop()=0;
 virtual bool release()=0;
};
enum class LidCapturePhase:uint8_t {Idle,Powering,Configuring,Warming,Capturing,Stopping,Image,Held};
enum class LidCaptureFault:uint8_t {None,Unqualified,Pose,Owner,Power,Config,Dma,Deadline,ServiceGap,Cancelled,Cleanup};
// One foreground caller; a published view is immutable until its ticket is
// released or STOP/cable cancellation invalidates it. No default qualification.
class LidCaptureSession {
 LidCaptureIo& io_;LidCaptureProfile profile_{};
 LidCapturePhase phase_=LidCapturePhase::Idle;LidCaptureFault fault_=LidCaptureFault::None;
 bool configured_=false,lease_=false,shutdown_=false,frame_=false;
 uint32_t began_=0,last_=0,configAt_=0,capturedAt_=0,epoch_=0;uint8_t discarded_=0;
 size_t bytes_=0;
 void held(LidCaptureFault f){fault_=f;bytes_=0;frame_=false;phase_=LidCapturePhase::Held;}
 void stopWith(LidCaptureFault f){
  if(fault_==LidCaptureFault::None)fault_=f;
  if(f!=LidCaptureFault::None){frame_=false;bytes_=0;}
  if(phase_!=LidCapturePhase::Stopping){io_.dmaCancel();shutdown_=false;phase_=LidCapturePhase::Stopping;}
 }
 bool gate(){if(!io_.poseAllowed()){stopWith(LidCaptureFault::Pose);return false;}return true;}
 bool request(){
  if(!gate())return false;
  if(!io_.dmaRequest()){stopWith(LidCaptureFault::Dma);return false;}
  if(!gate())return false;
  return true;
 }
 public:
 static constexpr uint32_t totalDeadlineMs=28000,maximumServiceGapMs=50;
 explicit LidCaptureSession(LidCaptureIo& io):io_(io){}
 bool configure(const LidCaptureProfile& p){
  if(phase_!=LidCapturePhase::Idle||!p.physicallyVerified||p.discardFrames<2||p.discardFrames>4||p.minimumWarmupMs<200||p.minimumWarmupMs>2000)return false;
  profile_=p;configured_=true;return true;
 }
 bool begin(){
  if(phase_!=LidCapturePhase::Idle||!configured_||!profile_.physicallyVerified||epoch_==UINT32_MAX||!io_.poseAllowed())return false;
  if(!io_.acquire())return false;
  lease_=true;fault_=LidCaptureFault::None;frame_=shutdown_=false;bytes_=0;discarded_=0;
  began_=last_=io_.now();phase_=LidCapturePhase::Powering;
  if(!gate())return false;
  if(!io_.poweredBegin()){stopWith(LidCaptureFault::Power);return false;}
  if(!gate())return false;
  // The caller's next service gap starts after acknowledged synchronous I/O.
  // Pose is rechecked above after that work; total deadline still starts before it.
  last_=io_.now();
  return true;
 }
 void cancel(){if(phase_!=LidCapturePhase::Idle&&phase_!=LidCapturePhase::Held)stopWith(LidCaptureFault::Cancelled);}
 void poll(bool cancelRequest=false){
  if(phase_==LidCapturePhase::Idle||phase_==LidCapturePhase::Held)return;
  if(cancelRequest)cancel();
  if(phase_==LidCapturePhase::Image)return; // New physical motion does not alter a saved frame.
  uint32_t now=io_.now();
  // Scheduling delay excludes our own bounded, acknowledged I/O. Each action
  // is still followed by the fresh pose gate and the whole-session deadline.
  struct PollAck {uint32_t& last;LidCaptureIo& io;~PollAck(){last=io.now();}} ack{last_,io_};
  if(phase_!=LidCapturePhase::Stopping){
   if(uint32_t(now-last_)>maximumServiceGapMs)stopWith(LidCaptureFault::ServiceGap);
   else if(uint32_t(now-began_)>=totalDeadlineMs)stopWith(LidCaptureFault::Deadline);
   else gate();
  }
  last_=io_.now();
  if(phase_==LidCapturePhase::Stopping){
   if(frame_&&!io_.poseAllowed()){frame_=false;bytes_=0;if(fault_==LidCaptureFault::None)fault_=LidCaptureFault::Pose;}
   io_.dmaPoll();CameraDmaPhase dp;CameraDmaResult dr;bool quiet=false;size_t n=0;
   if(!io_.dmaStatus(dp,dr,quiet,n)||dp==CameraDmaPhase::Poisoned){
    // The native power stop fails closed on poisoned DMA: no XCLK takeover,
    // independent expander reset cuts rails, and neither lease nor image frees.
    io_.poweredStop();held(LidCaptureFault::Cleanup);return;
   }
   if(!quiet||dp==CameraDmaPhase::Capturing||dp==CameraDmaPhase::Draining)return;
   if(!shutdown_){io_.poweredStop();shutdown_=true;}
   io_.poweredPoll();
   if(io_.powerFault()){held(LidCaptureFault::Cleanup);return;}
   if(!io_.powerOff())return;
   if(lease_){if(!io_.release()){held(LidCaptureFault::Cleanup);return;}lease_=false;}
   if(frame_){size_t count=0;const auto* data=io_.dmaData(count);
    if(!data||count!=bytes_||dr!=CameraDmaResult::Ok||dp!=CameraDmaPhase::Done){held(LidCaptureFault::Cleanup);return;}
    ++epoch_;phase_=LidCapturePhase::Image;
   }else{
    if(!io_.dmaRelease()){held(LidCaptureFault::Cleanup);return;}
    phase_=LidCapturePhase::Idle;
   }
   return;
  }
  io_.poweredPoll();
  if(io_.powerFault()){stopWith(LidCaptureFault::Power);return;}
  if(!gate())return;
  if(phase_==LidCapturePhase::Powering){
   if(io_.interfaceReady()){
    if(!io_.configBegin()){stopWith(LidCaptureFault::Config);return;}
    if(!gate())return;
    phase_=LidCapturePhase::Configuring;
   }return;
  }
  if(phase_==LidCapturePhase::Configuring){
   io_.configPoll();if(!gate())return;
   if(io_.configFailed()){stopWith(LidCaptureFault::Config);return;}
   if(io_.configReady()){configAt_=io_.now();phase_=LidCapturePhase::Warming;request();}
   return;
  }
  io_.dmaPoll();if(!gate())return;
  CameraDmaPhase dp;CameraDmaResult dr;bool quiet=false;size_t n=0;
  if(!io_.dmaStatus(dp,dr,quiet,n)||dp==CameraDmaPhase::Poisoned){stopWith(LidCaptureFault::Dma);return;}
  if(dp!=CameraDmaPhase::Done)return;
  if(!quiet||dr!=CameraDmaResult::Ok||!n||n>CameraDmaCore::capacity){stopWith(LidCaptureFault::Dma);return;}
  if(phase_==LidCapturePhase::Warming){
   if(!io_.dmaRelease()){stopWith(LidCaptureFault::Cleanup);return;}
   ++discarded_;
   if(discarded_>=profile_.discardFrames&&uint32_t(io_.now()-configAt_)>=profile_.minimumWarmupMs)phase_=LidCapturePhase::Capturing;
   // Maximum extra warmup frames: at most4 prescribed plus8 to cover elapsed
   // settling. A persistently implausibly fast fixture/sensor cannot spin forever.
   if(discarded_>=12){stopWith(LidCaptureFault::Deadline);return;}
   request();return;
  }
  size_t count=0;const uint8_t* data=io_.dmaData(count);
  if(!data||count!=n){stopWith(LidCaptureFault::Dma);return;}
  capturedAt_=io_.now();bytes_=n;frame_=true;stopWith(LidCaptureFault::None);
 }
 bool image(LidImageView& out)const{
  if(phase_!=LidCapturePhase::Image||fault_!=LidCaptureFault::None)return false;
  size_t n=0;const auto* p=io_.dmaData(n);if(!p||n!=bytes_)return false;
  out={p,n,epoch_,capturedAt_};return true;
 }
 bool releaseImage(uint32_t ticket){
  if(phase_!=LidCapturePhase::Image||ticket!=epoch_||!ticket)return false;
  if(!io_.dmaRelease()){held(LidCaptureFault::Cleanup);return false;}
  frame_=false;bytes_=0;phase_=LidCapturePhase::Idle;return true;
 }
 bool busy()const{return phase_!=LidCapturePhase::Idle;}
 bool configured()const{return configured_;}
 LidCapturePhase phase()const{return phase_;}LidCaptureFault fault()const{return fault_;}
};
}
