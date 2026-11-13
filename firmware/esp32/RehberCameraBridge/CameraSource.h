#pragma once
#include <atomic>
#include <cstring>
#include "CameraCaptureSession.h"
namespace rehber::bridge {
using namespace rehber::camera;
struct CameraPins {
 int data[8]={-1,-1,-1,-1,-1,-1,-1,-1};int xclk=-1,pclk=-1,vsync=-1,href=-1,sda=-1,scl=-1,reset=-1,pwdn=-1;
 bool valid()const{
  int p[16];for(unsigned i=0;i<8;++i)p[i]=data[i];p[8]=xclk;p[9]=pclk;p[10]=vsync;p[11]=href;p[12]=sda;p[13]=scl;p[14]=reset;p[15]=pwdn;
  for(unsigned i=0;i<16;++i){if(i>=14&&p[i]==-1)continue;if(!((p[i]>=4&&p[i]<=18)||p[i]==21))return false;for(unsigned j=0;j<i;++j)if(p[j]==p[i])return false;}return true;
 }
};
struct Qualification {
 bool pins=false,railsReset=false,freshFrames=false,PSRAMschedule=false;
 bool all()const{return pins&&railsReset&&freshFrames&&PSRAMschedule;}
};
enum class SourcePhase:uint32_t {Idle,Working,Ready,Cleaning,Failed,Poisoned};
// One foreground session caller, one worker; no other caller. The worker owns
// SDK/DMA/frame lifetime. Foreground borrows an immutable <=512KiB SDK frame;
// no full-frame copy. Backend blocks ONLY on worker, never foreground.
// Backend: init(pins), sensorOk(), get(Frame&), put(Frame&), deinit(), now(),
// wake(), waitTick(), psramReady(); Frame holds buf,len,width,height,jpeg.
template<class Backend> class CameraSource {
 Backend& io_;CameraPins pins_;std::atomic<SourcePhase> phase_{SourcePhase::Idle};
 std::atomic<bool> cancel_{false},held_{false};bool configured_=false;
 uint64_t epoch_=0;uint32_t ticket_=0,requested_=0,crc_=0;typename Backend::Frame frame_{};
 static constexpr uint32_t maxMs=captureWaitMs;
 bool cancelled()const{return cancel_.load(std::memory_order_acquire);}
 bool timedOut()const{return uint32_t(io_.now()-requested_)>=maxMs;}
 bool frameValid()const{return frame_.buf&&frame_.jpeg&&frame_.width==1600&&frame_.height==1200&&frame_.len>=4&&frame_.len<=imageLimit&&frame_.buf[0]==255&&frame_.buf[1]==216&&frame_.buf[frame_.len-2]==255&&frame_.buf[frame_.len-1]==217;}
 public:
 explicit CameraSource(Backend& b):io_(b){}
 CameraSource(const CameraSource&)=delete;CameraSource& operator=(const CameraSource&)=delete;
 // Must be Idle; no worker wake until begin. Qualification is external evidence,
 // never inferred from a successful I2C transaction or nominal configuration.
 bool configure(const CameraPins& p,const Qualification& q){if(phase()!=SourcePhase::Idle)return false;configured_=false;if(!q.all()||!p.valid()||!io_.psramReady())return false;pins_=p;configured_=true;return true;}
 bool begin(uint64_t e,uint32_t t,uint32_t now){
  if(!configured_||!e||!t||phase()!=SourcePhase::Idle||held_.load())return false;
  epoch_=e;ticket_=t;requested_=now;crc_=0;cancel_.store(false,std::memory_order_release);phase_.store(SourcePhase::Working,std::memory_order_release);io_.wake();return true;
 }
 CaptureResult poll(uint32_t now,Control& out){
  out={};auto s=phase();if(s==SourcePhase::Ready&&!cancelled()&&uint32_t(now-requested_)<maxMs){out={ControlOp::Ready,epoch_,ticket_,uint32_t(frame_.len),crc_};return CaptureResult::Ready;}
  if(s==SourcePhase::Working&&!cancelled()&&uint32_t(now-requested_)<maxMs)return CaptureResult::Pending;
  cancel();return CaptureResult::Failed;
 }
 void cancel(){cancel_.store(true,std::memory_order_release);}
 bool acquire(uint64_t e,uint32_t t,uint32_t& bytes,uint32_t& crc){bytes=crc=0;if(phase()!=SourcePhase::Ready||cancelled()||e!=epoch_||t!=ticket_||held_.exchange(true))return false;bytes=uint32_t(frame_.len);crc=crc_;return true;}
 bool read(uint32_t at,uint8_t* out,size_t n){
  if(!out||!n||n>chunkBytes||!held_.load()||cancelled()||phase()!=SourcePhase::Ready||at>frame_.len||n>frame_.len-at)return false;
  auto a=uintptr_t(out),b=uintptr_t(frame_.buf);if(a>UINTPTR_MAX-n||(a<b+frame_.len&&b<a+n))return false;
  std::memcpy(out,frame_.buf+at,n);return true;
 }
 void release(){held_.store(false,std::memory_order_release);}
 SourcePhase phase()const{return phase_.load(std::memory_order_acquire);}
 // Worker only, once per wake. Publishes Ready after startup-frame discard,
 // dimensions/sensor/format/size checks and whole-image CRC, before granting data.
 void work(){
  if(phase()!=SourcePhase::Working)return;
  if(cancelled()){phase_.store(SourcePhase::Idle,std::memory_order_release);return;}
  if(timedOut()){phase_.store(SourcePhase::Failed,std::memory_order_release);return;}
  bool initialized=io_.init(pins_),good=initialized&&io_.sensorOk(),frameHeld=false;
  for(unsigned i=0;good&&i<3&&!cancelled()&&!timedOut();++i){
   if(!io_.get(frame_)){good=false;break;}
   frameHeld=true;
   if(i<2){io_.put(frame_);frameHeld=false;frame_={};}else good=frameValid();
  }
  good=good&&frame_.buf&&!cancelled()&&!timedOut();
  if(good){crc_=crc32(frame_.buf,frame_.len);good=!cancelled()&&!timedOut();}
  if(good){phase_.store(SourcePhase::Ready,std::memory_order_release);while(!cancelled())io_.waitTick();}
  phase_.store(SourcePhase::Cleaning,std::memory_order_release);
  while(held_.load(std::memory_order_acquire))io_.waitTick();
  if(frameHeld)io_.put(frame_);
  frame_={};const bool cleaned=io_.deinit();
  // Init failure may leave partial SDK state. Require deinit success too;
  // otherwise deny retries until MCU reset. No forced task deletion or free.
  phase_.store(!cleaned?SourcePhase::Poisoned:(good||cancelled()?SourcePhase::Idle:SourcePhase::Failed),std::memory_order_release);
 }
};
}
