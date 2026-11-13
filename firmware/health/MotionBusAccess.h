#pragma once
#include <cstddef>
#include <cstdint>
namespace rehber::health {
struct MotionGrant {
 virtual ~MotionGrant()=default;
 virtual bool motionGranted()const=0;
};
struct MotionBusBackend {
 virtual ~MotionBusBackend()=default;
 // ready() includes foreground, existing single bus owner/exclusion and HAL idle.
 virtual bool ready()const=0;
 virtual uint32_t nowMs()const=0;
 virtual bool read(uint8_t reg,uint8_t* bytes,size_t count)=0;
 virtual bool write(uint8_t reg,uint8_t value)=0;
};
// Only the exact LIS2DW12 profile used by Lis2dw12Fifo. Not an arbitrary bus API.
// One foreground caller; no concurrent/ISR use. Grant checked around every HAL call.
class MotionBusAccess {
 MotionBusBackend& bus_;bool entered_=false;
 static bool readable(uint8_t reg,size_t n){
  return (n==1&&(reg==0x0f||(reg>=0x20&&reg<=0x25)||reg==0x2e||reg==0x2f))||(reg==0x28&&n==6);
 }
 static bool writable(uint8_t reg,uint8_t v){
  return (reg==0x20&&(v==0||v==0x53))||(reg==0x21&&(v==0x40||v==0x0c))||
   (reg>=0x22&&reg<=0x25&&v==0)||(reg==0x2e&&(v==0||v==0xc0));
 }
 public:
 explicit MotionBusAccess(MotionBusBackend& bus):bus_(bus){}
 bool read(const MotionGrant& grant,uint8_t reg,uint8_t* bytes,size_t count){
  // Invalid oversized requests must not cause an unbounded caller-buffer write.
  if(!bytes||count==0||count>6)return false;
  for(size_t i=0;i<count;++i)bytes[i]=0;
  if(entered_||!readable(reg,count)||!bus_.ready()||!grant.motionGranted())return false;
  entered_=true;uint8_t scratch[6]{};const uint32_t at=bus_.nowMs();
  const bool ok=bus_.read(reg,scratch,count);
  const bool live=grant.motionGranted();
  const bool valid=ok&&live&&bus_.ready()&&uint32_t(bus_.nowMs()-at)<=5;
  entered_=false;
  if(valid)for(size_t i=0;i<count;++i)bytes[i]=scratch[i];
  return valid;
 }
 bool write(const MotionGrant& grant,uint8_t reg,uint8_t value){
  if(entered_||!writable(reg,value)||!bus_.ready()||!grant.motionGranted())return false;
  entered_=true;const uint32_t at=bus_.nowMs();const bool ok=bus_.write(reg,value);
  const bool live=grant.motionGranted();
  const bool valid=ok&&live&&bus_.ready()&&uint32_t(bus_.nowMs()-at)<=5;
  entered_=false;return valid;
 }
};
}
