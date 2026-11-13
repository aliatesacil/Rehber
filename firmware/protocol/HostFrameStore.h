#pragma once
#include "CameraTransfer.h"
#include <limits>
namespace rehber::camera {
enum class FrameOwner:uint8_t { Free,Reserved,Capture,Published,OcrJob };
struct OcrToken {uint64_t epoch=0,generation=0;uint32_t ticket=0;};
struct OcrJobInfo {OcrToken token{};uint32_t bytes=0,crc=0,requestedAt=0;};
enum class FrameRead:uint8_t { Invalid,Data,End };
// Single foreground owner of caller-provided RAM. No pointer is exposed to
// consumers; bounded chunk copies go into transport-owned queues. Caller must
// disable ALL other writers/DMA aliases and keep this buffer/object alive.
// CRC/markers validate transport only, not full JPEG, optical or power quality.
class HostFrameStore {
 uint8_t* data_;size_t capacity_;FrameOwner owner_=FrameOwner::Free;
 uint64_t generation_=0,epoch_=0,lastEpoch_=0;uint32_t ticket_=0,lastTicket_=0;
 uint32_t requestedAt_=0,total_=0,written_=0,running_=~0u,crc_=0;
 static constexpr uint32_t ocrLifetimeMs=60000;
 bool bufferValid()const{return data_&&capacity_>=4&&uintptr_t(data_)<=std::numeric_limits<uintptr_t>::max()-capacity_;}
 bool overlaps(const void* p,size_t n)const{
  if(!p||!n)return false;
  auto a=uintptr_t(p),b=uintptr_t(data_);if(a>std::numeric_limits<uintptr_t>::max()-n)return true;
  return a<b+capacity_&&b<a+n;
 }
 void free(){owner_=FrameOwner::Free;epoch_=0;ticket_=requestedAt_=total_=written_=crc_=0;running_=~0u;}
 bool failCapture(){invalidate();return false;}
 bool equal(const OcrToken& t)const{return t.epoch==epoch_&&t.ticket==ticket_&&t.generation==generation_;}
 public:
 // Seed is the last issued generation if restoring persistent metadata. Epoch
 // must also advance across reboot externally; persistence is not supplied here.
 HostFrameStore(uint8_t* buffer,size_t capacity,uint64_t generationSeed=0):data_(buffer),capacity_(capacity),generation_(generationSeed){}
 HostFrameStore(const HostFrameStore&)=delete;HostFrameStore& operator=(const HostFrameStore&)=delete;
 HostFrameStore(HostFrameStore&&)=delete;HostFrameStore& operator=(HostFrameStore&&)=delete;
 FrameOwner owner()const{return owner_;}
 bool available()const{return owner_==FrameOwner::Free&&bufferValid()&&generation_!=std::numeric_limits<uint64_t>::max();}
 bool captureLeaseHeld()const{return owner_==FrameOwner::Reserved||owner_==FrameOwner::Capture||owner_==FrameOwner::Published;}
 // Receiver.arm calls invalidate: arm it BEFORE reserving. The helper below
 // enforces this order and never calls arm while an OCR job owns the buffer.
 bool reserve(uint64_t epoch,uint32_t ticket,uint32_t now){
  if(!available()||!epoch||!ticket||epoch<lastEpoch_||(epoch==lastEpoch_&&ticket<=lastTicket_))return false;
  ++generation_;lastEpoch_=epoch;lastTicket_=ticket;epoch_=epoch;ticket_=ticket;requestedAt_=now;
  total_=written_=crc_=0;running_=~0u;owner_=FrameOwner::Reserved;return true;
 }
 // Receiver Sink API: cancel only source ownership, never a sealed host job.
 void invalidate(){if(owner_!=FrameOwner::OcrJob)free();}
 bool begin(uint32_t total){
  if(owner_!=FrameOwner::Reserved)return false;
  if(total<4||total>imageLimit||total>capacity_)return failCapture();
  total_=total;written_=0;running_=~0u;owner_=FrameOwner::Capture;return true;
 }
 bool write(uint32_t offset,const uint8_t* bytes,size_t n){
  if(owner_!=FrameOwner::Capture)return false;
  if(!bytes||!n||n>chunkBytes||offset!=written_||n>total_-written_||overlaps(bytes,n))return failCapture();
  std::memcpy(data_+written_,bytes,n);running_=crcStep(running_,bytes,n);written_+=uint32_t(n);return true;
 }
 bool commit(uint64_t epoch,uint32_t ticket,uint32_t total,uint32_t crc){
  if(owner_!=FrameOwner::Capture)return false;
  if(epoch!=epoch_||ticket!=ticket_||total!=total_||written_!=total_||~running_!=crc||
     data_[0]!=255||data_[1]!=216||data_[total_-2]!=255||data_[total_-1]!=217)return failCapture();
  crc_=crc;owner_=FrameOwner::Published;return true;
 }
 void poll(uint32_t now){
  if(owner_==FrameOwner::Free)return;
  uint32_t limit=owner_==FrameOwner::OcrJob?ocrLifetimeMs:lifetimeMs;
  if(uint32_t(now-requestedAt_)>=limit)free();
 }
 // Low-level ownership handoff only. Caller must also check current power,
 // pose and Receiver validity; use sealCaptureForOcr for the coupled path.
 bool seal(uint32_t now,OcrJobInfo& out){
  out={};poll(now);if(owner_!=FrameOwner::Published)return false;
  owner_=FrameOwner::OcrJob;out={{epoch_,generation_,ticket_},total_,crc_,requestedAt_};return true;
 }
 bool matches(const OcrToken& t,uint32_t now){poll(now);return owner_==FrameOwner::OcrJob&&equal(t);}
 FrameRead read(const OcrToken& t,uint32_t offset,uint8_t* out,size_t capacity,uint32_t now,size_t& copied){
  copied=0;if(!matches(t,now)||offset>total_)return FrameRead::Invalid;
  if(offset==total_)return FrameRead::End;
  size_t n=total_-offset;if(n>chunkBytes)n=chunkBytes;if(n>capacity)n=capacity;
  if(!out||!n||overlaps(out,n))return FrameRead::Invalid;
  std::memcpy(out,data_+offset,n);copied=n;return FrameRead::Data;
 }
 bool release(const OcrToken& t,uint32_t now){if(!matches(t,now))return false;free();return true;}
 // User STOP/reset must call this, in addition to cancelling transport/TTS.
 // Already-copied UART/network bytes cannot be recalled by a memory owner.
 void cancelAll(){free();}
};
// Existing image bytes are not copied or reallocated at handoff. All calls must
// share the receiver/power guard's foreground context. Capture pose/physical
// qualification remains external; these helpers do not create such evidence.
template<class Guard>
bool beginHostCapture(HostFrameStore& store,Receiver<HostFrameStore>& rx,Guard& guard,uint64_t epoch,uint32_t ticket,uint32_t now,bool pose){
 store.poll(now);
 if(!store.available()||!guard.canAcquire(now,pose,store.available()))return false;
 if(!rx.arm(epoch,ticket,now))return false;
 if(!store.reserve(epoch,ticket,now)){rx.cancel();return false;}return true;
}
template<class Guard>
bool sealCaptureForOcr(HostFrameStore& store,Receiver<HostFrameStore>& rx,Guard& guard,uint32_t now,bool pose,OcrJobInfo& out){
 out={};
 if(!guard.canAcquire(now,pose,store.captureLeaseHeld())||!rx.ready(now)||!store.seal(now,out))return false;
 // cancel receiver AFTER transfer of ownership. Its invalidate call can no
 // longer drop the sealed job. Normal camera shutdown may now do the same.
 rx.cancel();guard.finish();return true;
}
}
