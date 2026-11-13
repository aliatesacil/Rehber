#pragma once
#include <cstdint>
#include "CameraByteLink.h"
namespace rehber::bridge {
// ESP32-S3 aligned32 load/store + MEMW, NOT a general C++ atomic/RMW.
// ONLY one CPU: foreground and its ISR. A second CPU/task/producer is forbidden.
// ISR may interrupt foreground; foreground can never run concurrently with ISR.
// Reset ONLY after this UART ISR is disabled/quiescent on its allocation core.
class alignas(4) SameCoreWord {
 volatile uint32_t value_=0;
 static void fence(){
#if defined(__XTENSA__)
  __asm__ __volatile__("memw":::"memory");
#else
  std::atomic_signal_fence(std::memory_order_seq_cst);
#endif
 }
 public:
 SameCoreWord()=default;SameCoreWord(const SameCoreWord&)=delete;SameCoreWord& operator=(const SameCoreWord&)=delete;
 uint32_t load()const{uint32_t v=value_;fence();return v;}
 void store(uint32_t v){fence();value_=v;}
};
static_assert(sizeof(SameCoreWord)==4&&alignof(SameCoreWord)==4);
class SameCoreIngress {
 rehber::camera::ReceivedByte data_[2048]{};SameCoreWord head_,tail_,fault_;
 public:
 bool failed()const{return fault_.load()!=0;}
 void reportFault(){fault_.store(1);}
 bool pushFromIsr(uint8_t b,uint32_t at){
  if(failed())return false;
  uint32_t h=head_.load(),t=tail_.load();if(uint32_t(h-t)>=2048){reportFault();return false;}data_[h&2047]={at,b};head_.store(h+1);return true;
 }
 bool popForeground(rehber::camera::ReceivedByte& out){out={};if(failed())return false;uint32_t t=tail_.load(),h=head_.load();if(t==h)return false;out=data_[t&2047];tail_.store(t+1);return true;}
 void resetQuiesced(uint32_t seed=0){head_.store(seed);tail_.store(seed);fault_.store(0);}
};
}
