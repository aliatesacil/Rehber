#pragma once
#include "CameraTransfer.h"
namespace rehber::camera {
enum class IdentityRead:uint8_t {Ok,Corrupt,IoError};
enum class IdentityFault:uint8_t {None,Unsupported,Read,Exhausted,Program,Verify,NotReady,TicketExhausted};
// Append-only positional journal. No erase/rollover API. Every non-FF or ECC
// corrupt record consumes its POSITION, irrespective of its data. This prevents
// falling back to an older epoch after a torn/corrupt latest marker.
// IO supplies records(),supported(),read(index,16bytes),program(index,16bytes).
// IDs remain unique only while this reserved region is retained, under the
// stated flash/controller fault model; programming/mass erase can reset it.
template<class IO,uint32_t TicketLimit=UINT32_MAX> class CaptureIdentity {
 static_assert(TicketLimit>0);
 IO& io_;bool attempted_=false,ready_=false;uint64_t epoch_=0;uint32_t ticket_=0;IdentityFault fault_=IdentityFault::None;
 bool fail(IdentityFault f){fault_=f;ready_=false;return false;}
 static bool erased(const uint8_t* b){for(unsigned i=0;i<16;++i)if(b[i]!=255)return false;return true;}
 public:
 explicit CaptureIdentity(IO& io):io_(io){}
 CaptureIdentity(const CaptureIdentity&)=delete;CaptureIdentity& operator=(const CaptureIdentity&)=delete;
 bool reserve(){
  if(attempted_)return false;
  attempted_=true;
  if(!io_.supported()||!io_.records())return fail(IdentityFault::Unsupported);
  uint32_t next=0;uint8_t data[16];
  for(uint32_t index=0;index<io_.records();++index){
   std::memset(data,255,sizeof(data));auto r=io_.read(index,data);
   if(r==IdentityRead::IoError)return fail(IdentityFault::Read);
   if(r!=IdentityRead::Ok||!erased(data))next=index+1;
  }
  if(next>=io_.records())return fail(IdentityFault::Exhausted);
  uint8_t expected[16]={'R','C','I','1'};p32(expected+4,next);p32(expected+8,~next);p32(expected+12,crc32(expected,12));
  if(!io_.program(next,expected))return fail(IdentityFault::Program);
  if(io_.read(next,data)!=IdentityRead::Ok||std::memcmp(data,expected,16))return fail(IdentityFault::Verify);
  epoch_=uint64_t(next)+1;ticket_=0;ready_=true;fault_=IdentityFault::None;return true;
 }
 bool next(uint64_t& epoch,uint32_t& ticket){
  epoch=0;ticket=0;if(!ready_)return false;
  if(ticket_==TicketLimit)return fail(IdentityFault::TicketExhausted);
  epoch=epoch_;ticket=++ticket_;return true;
 }
 bool ready()const{return ready_;}IdentityFault fault()const{return fault_;}uint64_t epoch()const{return ready_?epoch_:0;}
};
}
