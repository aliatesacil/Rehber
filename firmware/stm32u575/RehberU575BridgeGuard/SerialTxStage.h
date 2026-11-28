#pragma once
#include <atomic>
#include <cstdint>
#include <cstddef>
// One foreground producer, one ISR consumer; reset only while IRQ disabled.
// No DMA or pointer borrow; last byte is copied before ownership is released.
class SerialTxStage {
 uint8_t bytes_[256]{};uint32_t size_=0,at_=0;std::atomic<uint32_t> busy_{0};
 public:
 static_assert(std::atomic<uint32_t>::is_always_lock_free);
 bool busy()const{return busy_.load(std::memory_order_acquire)!=0;}
 template<class Queue> bool fill(Queue& q){
  if(busy())return false;
  size_=at_=0;
  while(size_<sizeof(bytes_)&&!q.empty()){
   size_t n=q.take(bytes_+size_,sizeof(bytes_)-size_);if(!n){size_=0;return false;}size_+=uint32_t(n);
  }
  if(!size_)return false;
  busy_.store(1,std::memory_order_release);return true;
 }
 bool nextFromIsr(uint8_t& out){
  if(!busy())return false;
  out=bytes_[at_++];if(at_==size_)busy_.store(0,std::memory_order_release);return true;
 }
 void resetQuiesced(){size_=at_=0;busy_.store(0,std::memory_order_release);}
};
