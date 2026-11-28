#pragma once
#include "RouteStore.h"
namespace rehber_v10 {
// u command -> READY-V10-RAM, then little-endian uint16 length + RBR2 blob.
// Transport controls byte budget; binary bytes must never become console commands.
class RouteUpload {
 public:
  bool begin(uint32_t now){if(active_)return false;active_=true;used_=expected_=0;lengthBytes_=0;receipt_=0;at_=now;return true;}
  void cancel(){active_=false;used_=expected_=0;}
  bool expired(uint32_t now)const{return active_&&uint32_t(now-at_)>=10000;}
  // -1 reject/cancel; 0 incomplete; 1 complete and validated.
  int feed(uint8_t b,uint32_t now,RouteGuidance &route,RouteStore *store=nullptr){
    if(!active_ || expired(now)){cancel();return -1;}
    if(lengthBytes_<2){expected_|=uint16_t(b)<<(8*lengthBytes_++);if(lengthBytes_==2&&(expected_<30||expected_>sizeof(bytes_))){cancel();return -1;}return 0;}
    bytes_[used_++]=b;
    if(used_<expected_)return 0;
    route.stop();
    const bool ok=(!store || store->save(bytes_,used_)) && route.load(bytes_,used_);
    if(ok)receipt_=u32(bytes_+used_-4);
    cancel();return ok?1:-1;
  }
  bool active()const{return active_;}
  uint32_t receipt()const{return receipt_;} // Only meaningful after feed returns 1.
 private:
  uint8_t bytes_[MAX_ROUTE_BYTES]={},lengthBytes_=0;uint16_t used_=0,expected_=0;
  bool active_=false;uint32_t at_=0,receipt_=0;
};
}
