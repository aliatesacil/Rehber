#pragma once
#include "CameraCaptureSession.h"
#include <atomic>
namespace rehber::camera {
constexpr uint32_t ingressAgeMs=5,partialFrameMs=20;
constexpr size_t ingressServiceBytes=512,txCopyBytes=64;
struct ReceivedByte {uint32_t at=0;uint8_t byte=0;};
// Exactly one ISR producer and one foreground consumer. Reset ONLY with UART
// IRQ/DMA producer disabled and quiescent, not concurrently with push/pop.
// at is the qualified receive timestamp, not the later dequeue time.
template<size_t Capacity=2048> class CameraIngress {
 static_assert(Capacity>=2&&(Capacity&(Capacity-1))==0&&Capacity<=65536);
 static_assert(std::atomic<uint32_t>::is_always_lock_free);
 ReceivedByte data_[Capacity]{};std::atomic<uint32_t> head_,tail_,fault_{0};
 public:
 explicit CameraIngress(uint32_t seed=0):head_(seed),tail_(seed){}
 CameraIngress(const CameraIngress&)=delete;CameraIngress& operator=(const CameraIngress&)=delete;
 bool failed()const{return fault_.load(std::memory_order_acquire)!=0;}
 void reportFault(){fault_.store(1,std::memory_order_release);}
 bool pushFromIsr(uint8_t byte,uint32_t at){
  if(failed())return false;
  uint32_t h=head_.load(std::memory_order_relaxed),t=tail_.load(std::memory_order_acquire);
  if(uint32_t(h-t)>=Capacity){reportFault();return false;}
  data_[h&(Capacity-1)]={at,byte};head_.store(h+1,std::memory_order_release);return true;
 }
 bool popForeground(ReceivedByte& out){
  out={};if(failed())return false;
  uint32_t t=tail_.load(std::memory_order_relaxed),h=head_.load(std::memory_order_acquire);if(t==h)return false;
  out=data_[t&(Capacity-1)];tail_.store(t+1,std::memory_order_release);return true;
 }
 void resetQuiesced(uint32_t seed=0){head_.store(seed,std::memory_order_relaxed);tail_.store(seed,std::memory_order_relaxed);fault_.store(0,std::memory_order_release);}
};
// Foreground-only bounded encoder and byte-copy queue; no DMA pointer exposed.
// take copies into transport-owned memory. Backend MUST abort/quiesce in-flight
// TX on discard; reset cannot recall bytes already copied to hardware/network.
template<size_t Slots=4> class CameraTxQueue {
 static_assert(Slots>=1&&Slots<=16);
 struct Frame {uint8_t data[packetBytes]{};uint16_t size=0;};
 Frame frames_[Slots]{};size_t first_=0,count_=0,offset_=0;bool fault_=false;
 bool overlaps(const void* p,size_t n)const{auto a=uintptr_t(p),b=uintptr_t(this);return a>UINTPTR_MAX-n||(a<b+sizeof(*this)&&b<a+n);}
 public:
 CameraTxQueue()=default;CameraTxQueue(const CameraTxQueue&)=delete;CameraTxQueue& operator=(const CameraTxQueue&)=delete;
 bool failed()const{return fault_;}bool empty()const{return count_==0;}
 bool sendControl(const Control& c){
  if(fault_||count_==Slots){fault_=true;return false;}auto& f=frames_[(first_+count_)%Slots];
  if(!encodeControl(c,f.data,sizeof(f.data))){fault_=true;return false;}f.size=controlBytes;++count_;return true;
 }
 bool sendImage(const Packet& p){
  if(fault_||count_==Slots){fault_=true;return false;}auto& f=frames_[(first_+count_)%Slots];auto n=encode(p,f.data,sizeof(f.data));
  if(!n){fault_=true;return false;}f.size=uint16_t(n);++count_;return true;
 }
 size_t take(uint8_t* out,size_t capacity){
  if(fault_||!count_)return 0;
  size_t n=frames_[first_].size-offset_;if(n>txCopyBytes)n=txCopyBytes;if(n>capacity)n=capacity;
  if(!out||!n||overlaps(out,n)){fault_=true;return 0;}
  std::memcpy(out,frames_[first_].data+offset_,n);offset_+=n;if(offset_==frames_[first_].size){first_=(first_+1)%Slots;--count_;offset_=0;}return n;
 }
 void resetQuiesced(){first_=count_=offset_=0;fault_=false;}
};
// Endpoint: bool control(bytes,size,now), bool image(bytes,size,now), and
// void transportFault(). Host adapter supplies the current qualified lid pose.
// No scanning/resync after noise: latched until explicit quiesced link reset.
template<class Endpoint> class CameraDispatcher {
 Endpoint& endpoint_;uint8_t data_[packetBytes]{};size_t used_=0,needed_=0;
 uint32_t firstAt_=0,lastAt_=0;bool haveAt_=false,control_=false,fault_=false;
 void clearPartial(){used_=needed_=0;firstAt_=0;}
 public:
 explicit CameraDispatcher(Endpoint& e):endpoint_(e){}
 CameraDispatcher(const CameraDispatcher&)=delete;CameraDispatcher& operator=(const CameraDispatcher&)=delete;
 bool failed()const{return fault_;}size_t pendingBytes()const{return used_;}
 void fault(){if(fault_)return;fault_=true;clearPartial();endpoint_.transportFault();}
 void resetQuiesced(){clearPartial();lastAt_=0;haveAt_=control_=fault_=false;}
 void poll(uint32_t now){if(!fault_&&used_&&uint32_t(now-firstAt_)>=partialFrameMs)fault();}
 bool feed(uint8_t byte,uint32_t arrivedAt,uint32_t now){
  poll(now);if(fault_)return false;
  if(uint32_t(now-arrivedAt)>ingressAgeMs||(haveAt_&&uint32_t(arrivedAt-lastAt_)>0x7fffffffu)){fault();return false;}
  lastAt_=arrivedAt;haveAt_=true;if(!used_)firstAt_=arrivedAt;
  if(uint32_t(now-firstAt_)>=partialFrameMs){fault();return false;}
  data_[used_++]=byte;
  bool bad=(used_==1&&byte!='R')||(used_==2&&byte!='C')||(used_==3&&byte!='T'&&byte!='A');
  if(used_==3)control_=byte=='T';
  if(used_==4){bad=byte!=(control_?'L':'M');needed_=control_?controlBytes:headerBytes;}
  if(used_==5)bad=byte!=1;
  if(used_==8){if(control_)bad=data_[6]||data_[7];else{auto length=u16(data_+6);bad=length>chunkBytes;needed_=headerBytes+length;}}
  if(bad){fault();return false;}
  if(needed_&&used_==needed_){size_t n=used_;bool isControl=control_;clearPartial();bool ok=isControl?endpoint_.control(data_,n,now):endpoint_.image(data_,n,now);if(!ok){fault();return false;}}
  return true;
 }
};
template<size_t Capacity,class Endpoint>
size_t serviceCameraIngress(CameraIngress<Capacity>& ring,CameraDispatcher<Endpoint>& parser,uint32_t now){
 parser.poll(now);if(ring.failed()){parser.fault();return 0;}
 size_t used=0;ReceivedByte e;
 while(used<ingressServiceBytes&&!parser.failed()&&ring.popForeground(e)){
  if(ring.failed()){parser.fault();break;}++used;if(!parser.feed(e.byte,e.at,now))break;
 }
 if(ring.failed())parser.fault();
 return used;
}
}
