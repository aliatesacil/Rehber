#pragma once
#include "LidCaptureSession.h"
#include <cstdint>
namespace rehber_v11 {
enum class LidReadGesture:uint8_t {None,Short,Step,Navigation};
class LidReadButton {
 bool initialized_=false,raw_=false,armed_=false,candidate_=false;
 uint32_t changed_=0,down_=0;
 public:
 LidReadGesture poll(uint32_t now,bool pressed,bool inhibited,bool navigation){
  if(!initialized_){initialized_=true;raw_=pressed;changed_=now;}
  if(raw_!=pressed){raw_=pressed;changed_=now;}
  if(inhibited){armed_=candidate_=false;changed_=now;return LidReadGesture::None;}
  if(uint32_t(now-changed_)<20)return LidReadGesture::None;
  if(!pressed){
   LidReadGesture action=LidReadGesture::None;uint32_t held=uint32_t(now-down_);
   if(candidate_&&held>=30&&held<=1500)action=LidReadGesture::Short;
   else if(candidate_&&!navigation&&held>=3000&&held<=10000)action=LidReadGesture::Step;
   candidate_=false;armed_=true;return action;
  }
  if(armed_){armed_=false;candidate_=true;down_=now;}
  if(navigation&&candidate_&&uint32_t(now-down_)>=3000){candidate_=false;return LidReadGesture::Navigation;}
  return LidReadGesture::None;
 }
};
// Stopped: immediate STOP acknowledgement, so a blind user knows the press landed.
enum class LidReadCue:uint8_t {Ready,Image,Refused,Stopped};
struct LidReadIo {
 virtual ~LidReadIo()=default;
 virtual uint32_t now()const=0;
 virtual bool externalBusy()const=0;
 virtual bool feedbackBusy()const=0;
 virtual bool move(float)=0;
 virtual bool motionReady()const=0;
 virtual bool motionFault()const=0;
 virtual bool captureBegin()=0;
 virtual bool captureFault()const=0;
 virtual bool image(LidImageView&)const=0;
 virtual bool releaseImage(uint32_t)=0;
 virtual void stopMotion()=0;
 virtual void cancelCapture()=0;
 virtual bool clean()const=0;
 virtual bool held()const=0;
 virtual bool cue(LidReadCue)=0;
 virtual void quietCue()=0;
 virtual bool navigation()=0;
};
enum class LidReadPhase:uint8_t {Idle,Moving,Aim,Capturing,Image,Stopping,Held};
enum class LidReadFault:uint8_t {None,Unavailable,Motion,Capture,Feedback,Cancelled,Expired,ServiceGap,Cleanup};
// Sole owner of physical READ, separate from the existing sole motor/haptic and
// Hall/ADC/camera owners. No gesture, movement or capture is queued while busy.
class LidReadControl {
 LidReadIo& io_;LidReadButton button_;LidReadPhase phase_=LidReadPhase::Idle;LidReadFault fault_=LidReadFault::None;
 uint32_t at_=0,last_=0;bool polled_=false,borrowed_=false,cancelled_=false;
 float angle_=30;LidImageView view_{};
 bool notify(LidReadCue cue){if(io_.cue(cue))return true;fault_=LidReadFault::Feedback;return false;}
 void stopWith(LidReadFault f){
  if(cancelled_)return;
  if(fault_==LidReadFault::None)fault_=f;
  io_.quietCue();io_.stopMotion();cancelled_=true;
  // A published image is electrically quiet. Keep bytes alive while a consumer
  // holds its view, including STOP/cable/timeout; no capture cancel/release yet.
  if(borrowed_)return;
  io_.cancelCapture();view_={};phase_=LidReadPhase::Stopping;
 }
 void move(float target){
  fault_=LidReadFault::None;cancelled_=false;view_={};angle_=target;
  if(!io_.move(target)){stopWith(LidReadFault::Unavailable);return;}
  phase_=LidReadPhase::Moving;at_=last_=io_.now();
 }
 float nextAngle()const{return angle_==30?45:angle_==45?0:angle_==0?15:30;}
 public:
 static constexpr uint32_t maximumGapMs=50,aimWaitMs=30000,imageUnborrowedWaitMs=30000;
 explicit LidReadControl(LidReadIo& io):io_(io){}
 bool busy()const{return phase_!=LidReadPhase::Idle;}
 LidReadPhase phase()const{return phase_;}LidReadFault fault()const{return fault_;}
 bool borrowed()const{return borrowed_;}bool cancelled()const{return cancelled_;}float targetAngle()const{return angle_;}
 void cancel(){if(busy()&&phase_!=LidReadPhase::Held)stopWith(LidReadFault::Cancelled);}
 void poll(bool read,bool stop,bool cable){
  uint32_t now=io_.now();
  bool late=polled_&&uint32_t(now-last_)>maximumGapMs;polled_=true;last_=now;
  if(stop||cable){
   const bool ack=stop&&busy()&&phase_!=LidReadPhase::Held&&!cancelled_;
   cancel();if(ack)io_.cue(LidReadCue::Stopped); // best effort: a missed cue must not block the stop
   button_.poll(now,read,true,false);return;
  }
  if(late){if(busy()&&!cancelled_)stopWith(LidReadFault::ServiceGap);button_.poll(now,read,true,false);return;}
  if(phase_==LidReadPhase::Held){button_.poll(now,read,true,false);return;}
  if(phase_==LidReadPhase::Stopping){
   button_.poll(now,read,true,false);
   if(io_.held()){phase_=LidReadPhase::Held;fault_=LidReadFault::Cleanup;}
   else if(io_.clean()){phase_=LidReadPhase::Idle;if(fault_!=LidReadFault::None&&fault_!=LidReadFault::Cancelled)notify(LidReadCue::Refused);}
   return;
  }
  if(cancelled_&&borrowed_){button_.poll(now,read,true,false);return;}
  // Published/borrowed frames are electrically quiet. A consumer may use the
  // modem while reading bytes; an unrelated service cannot free its buffer.
  if(io_.externalBusy()&&!borrowed_){if(busy())stopWith(LidReadFault::Unavailable);button_.poll(now,read,true,false);return;}
  if(phase_==LidReadPhase::Moving){
   button_.poll(now,read,true,false);
   if(io_.motionFault()){stopWith(LidReadFault::Motion);return;}
   if(io_.motionReady()){phase_=LidReadPhase::Aim;at_=io_.now();if(!notify(LidReadCue::Ready))stopWith(LidReadFault::Feedback);}
   return;
  }
  if(phase_==LidReadPhase::Capturing){
   button_.poll(now,read,true,false);
   if(io_.captureFault()){stopWith(LidReadFault::Capture);return;}
   LidImageView v{};
   if(io_.image(v)){
    if(!v.data||!v.bytes||!v.ticket){stopWith(LidReadFault::Capture);return;}
    view_=v;phase_=LidReadPhase::Image;at_=io_.now();
    if(!notify(LidReadCue::Image))stopWith(LidReadFault::Feedback);
   }return;
  }
  if(phase_==LidReadPhase::Aim&&!io_.motionReady()){stopWith(LidReadFault::Motion);return;}
  if((phase_==LidReadPhase::Aim&&uint32_t(now-at_)>=aimWaitMs)||
     (phase_==LidReadPhase::Image&&!borrowed_&&uint32_t(now-at_)>=imageUnborrowedWaitMs)){
   stopWith(LidReadFault::Expired);button_.poll(now,read,true,false);return;
  }
  auto gesture=button_.poll(now,read,borrowed_||io_.feedbackBusy(),phase_==LidReadPhase::Idle);
  if(gesture==LidReadGesture::None)return;
  if(gesture==LidReadGesture::Navigation){if(!io_.navigation())notify(LidReadCue::Refused);return;}
  if(phase_==LidReadPhase::Idle){if(gesture==LidReadGesture::Short)move(30);return;}
  if(phase_==LidReadPhase::Image){
   if(!io_.releaseImage(view_.ticket)){stopWith(LidReadFault::Cleanup);return;}
   view_={};move(gesture==LidReadGesture::Step?nextAngle():30);return;
  }
  if(gesture==LidReadGesture::Step){move(nextAngle());return;}
  if(gesture==LidReadGesture::Short){
   if(!io_.captureBegin()){stopWith(LidReadFault::Capture);return;}
   phase_=LidReadPhase::Capturing;at_=last_=io_.now();
  }
 }
 bool borrowImage(LidImageView& out){
  if(phase_!=LidReadPhase::Image||borrowed_||cancelled_)return false;
  LidImageView current{};if(!io_.image(current)||current.ticket!=view_.ticket||current.data!=view_.data||current.bytes!=view_.bytes)return false;
  borrowed_=true;out=view_;return true;
 }
 bool finishImage(uint32_t ticket){
  if(!borrowed_||phase_!=LidReadPhase::Image||ticket!=view_.ticket)return false;
  // Consumer must stop using its pointer BEFORE calling this service.
  if(!io_.releaseImage(ticket)){fault_=LidReadFault::Cleanup;cancelled_=true;io_.stopMotion();return false;}
  borrowed_=false;view_={};io_.stopMotion();phase_=LidReadPhase::Stopping;
  return true;
 }
 bool frameCancelled(uint32_t ticket)const{return !borrowed_||ticket!=view_.ticket||cancelled_;}
};
}
