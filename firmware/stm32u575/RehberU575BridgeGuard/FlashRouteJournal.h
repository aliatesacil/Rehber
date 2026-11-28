#pragma once
#include "RouteStore.h"
namespace rehber_v11 {
enum class FlashRead { Ok, Corrupt, IoError };
struct RouteFlashIo {
 virtual ~RouteFlashIo()=default;
 virtual bool supported()const=0;
 virtual FlashRead read(unsigned slot,size_t offset,uint8_t* out,size_t size)=0;
 virtual bool erase(unsigned slot)=0;
 // Exactly one previously erased 16-byte quadword. No rewriting ECC words.
 virtual bool program(unsigned slot,size_t offset,const uint8_t* quad)=0;
};
class FlashRouteJournal final:public rehber_v10::RouteStorageIo {
 RouteFlashIo& io_;
 uint8_t scratch_[rehber_v10::MAX_ROUTE_BYTES]{};
 struct Slot {rehber_v10::StoreResult state=rehber_v10::StoreResult::Missing;uint32_t seq=0,size=0,crc=0;};
 static void put(uint8_t* p,uint32_t v){for(unsigned i=0;i<4;++i)p[i]=uint8_t(v>>(8*i));}
 static bool erased(const uint8_t* p,size_t n){for(size_t i=0;i<n;++i)if(p[i]!=255)return false;return true;}
 Slot inspect(unsigned slot){
  using namespace rehber_v10;Slot s;uint8_t h[16],c[16];
  FlashRead r=io_.read(slot,commitOffset,c,16);
  if(r!=FlashRead::Ok){s.state=r==FlashRead::Corrupt?StoreResult::Corrupt:StoreResult::IoError;return s;}
  r=io_.read(slot,0,h,16);
  if(r!=FlashRead::Ok){s.state=r==FlashRead::Corrupt?StoreResult::Corrupt:StoreResult::IoError;return s;}
  if(erased(c,16)&&erased(h,16))return s;
  s.state=StoreResult::Corrupt;
  if(memcmp(h,"RJS1",4)||memcmp(c,"CMR1",4))return s;
  s.seq=u32(h+4);s.size=u32(h+8);s.crc=u32(h+12);
  if(s.size<30||s.size>MAX_ROUTE_BYTES||u32(c+4)!=s.seq||u32(c+8)!=~s.seq||u32(c+12)!=crc32(h,16))return s;
  r=io_.read(slot,16,scratch_,s.size);
  if(r!=FlashRead::Ok){s.state=r==FlashRead::Corrupt?StoreResult::Corrupt:StoreResult::IoError;return s;}
  if(crc32(scratch_,s.size)==s.crc&&RouteGuidance::validate(scratch_,s.size))s.state=StoreResult::Ok;
  return s;
 }
 // Serial-number comparison handles wrap. Half-range/same-sequence divergence
 // cannot result from normal alternating writes and is refused.
 int newest(const Slot& a,const Slot& b){
  using rehber_v10::StoreResult;
  if(a.state==StoreResult::IoError||b.state==StoreResult::IoError)return -2;
  if(a.state!=StoreResult::Ok)return b.state==StoreResult::Ok?1:-1;
  if(b.state!=StoreResult::Ok)return 0;
  const uint32_t delta=a.seq-b.seq;
  if(delta==0||delta==0x80000000U)return -3;
  return delta<0x80000000U?0:1;
 }
 public:
 static constexpr size_t pageBytes=8192,commitOffset=16+rehber_v10::MAX_ROUTE_BYTES;
 explicit FlashRouteJournal(RouteFlashIo& io):io_(io){}
 rehber_v10::StoreResult read(uint8_t* out,size_t capacity,size_t& size)override{
  using namespace rehber_v10;size=0;
  if(!out||!io_.supported())return StoreResult::IoError;
  const Slot a=inspect(0),b=inspect(1);const int current=newest(a,b);
  if(current==-2)return StoreResult::IoError;
  if(current==-3)return StoreResult::Corrupt;
  if(current<0)return a.state==StoreResult::Missing&&b.state==StoreResult::Missing?StoreResult::Missing:StoreResult::Corrupt;
  const Slot& s=current?b:a;if(s.size>capacity)return StoreResult::Corrupt;
  const auto r=io_.read(unsigned(current),16,out,s.size);
  if(r!=FlashRead::Ok)return r==FlashRead::Corrupt?StoreResult::Corrupt:StoreResult::IoError;
  if(crc32(out,s.size)!=s.crc||!RouteGuidance::validate(out,s.size))return StoreResult::Corrupt;
  size=s.size;return StoreResult::Ok;
 }
 bool writeCommitted(const uint8_t* bytes,size_t size)override{
  using namespace rehber_v10;
  if(!io_.supported()||!RouteGuidance::validate(bytes,size))return false;
  const Slot a=inspect(0),b=inspect(1);const int current=newest(a,b);
  if(current<-1)return false;
  const Slot& old=current==1?b:a;
  if(current>=0&&size==old.size&&crc32(bytes,size)==old.crc){
   if(io_.read(unsigned(current),16,scratch_,size)!=FlashRead::Ok)return false;
   if(memcmp(bytes,scratch_,size)==0)return true; // avoid needless erase wear
  }
  const unsigned target=current==0?1:0;
  const uint32_t seq=current<0?0:old.seq+1U;
  uint8_t h[16],c[16],q[16];memcpy(h,"RJS1",4);put(h+4,seq);put(h+8,uint32_t(size));put(h+12,crc32(bytes,size));
  memcpy(c,"CMR1",4);put(c+4,seq);put(c+8,~seq);put(c+12,crc32(h,16));
  if(!io_.erase(target)||!io_.program(target,0,h))return false;
  for(size_t at=0;at<size;at+=16){memset(q,255,16);const size_t n=size-at<16?size-at:16;memcpy(q,bytes+at,n);if(!io_.program(target,16+at,q))return false;}
  // Compare every byte before the separate final commit quadword.
  if(io_.read(target,0,q,16)!=FlashRead::Ok||memcmp(q,h,16)||io_.read(target,16,scratch_,size)!=FlashRead::Ok||memcmp(bytes,scratch_,size))return false;
  if(!io_.program(target,commitOffset,c))return false;
  size_t restored=0;
  return read(scratch_,sizeof(scratch_),restored)==StoreResult::Ok&&restored==size&&memcmp(bytes,scratch_,size)==0;
 }
};
}
