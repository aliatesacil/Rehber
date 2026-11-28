#ifndef REHBER_U575_CAMERA_DMA_CORE_H
#define REHBER_U575_CAMERA_DMA_CORE_H
#include "JpegFrame.h"
namespace rehber_v11 {
struct CameraDmaSample {bool frame,error,full,fifoEmpty,captureOff;size_t written;};
class CameraDmaIo {public:virtual ~CameraDmaIo()=default;virtual bool start()=0;virtual CameraDmaSample sample()=0;virtual bool stop()=0;virtual uint8_t* buffer()=0;};
enum class CameraDmaPhase:uint8_t {Idle,Capturing,Draining,Done,Poisoned};
enum class CameraDmaResult:uint8_t {None,Ok,Cancelled,Timeout,Overflow,Transfer,Format,Cleanup};
class CameraDmaCore {
 public:
 static constexpr size_t capacity=512*1024;
 explicit CameraDmaCore(CameraDmaIo& io):io_(io){}
 bool request(uint32_t now,bool interfaceReady){
  if(!interfaceReady||phase_!=CameraDmaPhase::Idle)return false;
  bytes_=0;result_=CameraDmaResult::None;cancel_=false;stable_=false;
  if(!io_.start()){finish(CameraDmaResult::Transfer);return false;}
  start_=now;phase_=CameraDmaPhase::Capturing;quiet_=false;return true;
 }
 void cancel(){if(busy())cancel_=true;}
 void poll(uint32_t now){
  if(!busy())return;
  if(cancel_){finish(CameraDmaResult::Cancelled);return;}
  auto s=io_.sample();
  if(s.error||s.written>capacity||s.written%4){finish(CameraDmaResult::Transfer);return;}
  if(s.full){finish(CameraDmaResult::Overflow);return;}
  if(uint32_t(now-start_)>=3000){finish(CameraDmaResult::Timeout);return;}
  if(phase_==CameraDmaPhase::Capturing&&s.frame){phase_=CameraDmaPhase::Draining;drain_=now;stable_=false;}
  if(phase_!=CameraDmaPhase::Draining)return;
  if(uint32_t(now-drain_)>=20){finish(CameraDmaResult::Timeout);return;}
  if(!s.captureOff||!s.fifoEmpty){stable_=false;return;}
  if(!stable_||last_!=s.written){last_=s.written;stableAt_=now;stable_=true;return;}
  if(uint32_t(now-stableAt_)<1)return;
  if(!io_.stop()){poison();return;}
  quiet_=true;bytes_=jpegFrameBytes(io_.buffer(),s.written);
  result_=bytes_?CameraDmaResult::Ok:CameraDmaResult::Format;phase_=CameraDmaPhase::Done;
 }
 bool release(){if(!quiet_||busy()||phase_==CameraDmaPhase::Poisoned)return false;bytes_=0;result_=CameraDmaResult::None;phase_=CameraDmaPhase::Idle;return true;}
 bool busy()const{return phase_==CameraDmaPhase::Capturing||phase_==CameraDmaPhase::Draining;}
 bool quiescent()const{return quiet_;}
 CameraDmaPhase phase()const{return phase_;}
 CameraDmaResult result()const{return result_;}
 size_t bytes()const{return phase_==CameraDmaPhase::Done&&quiet_&&result_==CameraDmaResult::Ok?bytes_:0;}
 const uint8_t* data(){return bytes()?io_.buffer():nullptr;}
 private:
 void poison(){bytes_=0;quiet_=false;result_=CameraDmaResult::Cleanup;phase_=CameraDmaPhase::Poisoned;}
 void finish(CameraDmaResult why){bytes_=0;if(!io_.stop()){poison();return;}quiet_=true;result_=why;phase_=CameraDmaPhase::Done;}
 CameraDmaIo& io_;CameraDmaPhase phase_=CameraDmaPhase::Idle;CameraDmaResult result_=CameraDmaResult::None;
 uint32_t start_=0,drain_=0,stableAt_=0;size_t bytes_=0,last_=0;bool cancel_=false,stable_=false,quiet_=true;
};
}
#endif
