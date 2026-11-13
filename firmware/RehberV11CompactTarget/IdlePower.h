#ifndef REHBER_V11_COMPACT_TARGET_IDLEPOWER_H
#define REHBER_V11_COMPACT_TARGET_IDLEPOWER_H
#include <cstdint>
namespace rehber_v11 {
struct IdlePowerIo {
 virtual ~IdlePowerIo()=default;
 virtual uint32_t nowMs()const=0;
 virtual bool clock(uint32_t mhz)=0;
 virtual uint32_t cpuMhz()const=0;
 virtual uint32_t apbHz()const=0;
 virtual bool wakeRequested()=0;
 virtual bool auditOff()=0;
 virtual void waitMs(uint32_t ms)=0;
};
// CPU scaling only: no light/deep sleep, USB detach, GPIO or memory power change.
// Called by the sole application owner only when every asynchronous worker is
// quiescent. The normal application never runs below the verified 240 MHz.
class IdlePower {
 public:
 explicit IdlePower(IdlePowerIo& io):io_(io){}
 bool begin(){
  if(started_)return healthy_;
  started_=true;healthy_=fullClock();enabled_=healthy_;return healthy_;
 }
 bool healthy()const{return healthy_;}
 bool enabled()const{return enabled_;}
 uint32_t entries()const{return entries_;}
 uint64_t reducedMs()const{return reduced_;}
 bool poll(bool eligible){
  if(!healthy_||!enabled_)return false;
  if(!eligible||io_.wakeRequested()){settled_=false;return false;}
  const uint32_t now=io_.nowMs();
  if(!settled_){settled_=true;quietAt_=now;return false;}
  if(uint32_t(now-quietAt_)<1000)return false;
  if(!io_.auditOff()||io_.wakeRequested()){settled_=false;return false;}
  const bool changed=io_.clock(80);
  if(!changed||io_.cpuMhz()!=80||io_.apbHz()!=80000000){
   enabled_=false;healthy_=fullClock();settled_=false;return false;
  }
  ++entries_;const uint32_t at=io_.nowMs();
  while(uint32_t(io_.nowMs()-at)<1000){
   if(io_.wakeRequested()){settled_=false;break;}
   io_.waitMs(10); // RTOS remains running; pins and USB remain powered.
  }
  reduced_+=uint32_t(io_.nowMs()-at);
  healthy_=fullClock();
  if(!healthy_){enabled_=false;settled_=false;return true;}
  // Recheck IOX registers, main voltage and PG before any application work.
  if(!io_.auditOff())settled_=false;
  return true;
 }
 private:
 bool fullClock(){
  const bool set=io_.clock(240);
  return set&&io_.cpuMhz()==240&&io_.apbHz()==80000000;
 }
 IdlePowerIo& io_;
 bool started_=false,healthy_=false,enabled_=false,settled_=false;
 uint32_t quietAt_=0,entries_=0;uint64_t reduced_=0;
};
}

#endif // REHBER_V11_COMPACT_TARGET_IDLEPOWER_H
