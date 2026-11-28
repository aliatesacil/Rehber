#pragma once
#include <cstdint>
#include <cstddef>
#include "GnssUtc.h"
namespace rehber_v10 {
struct GnssFix {
  int32_t latitudeE7=0,longitudeE7=0;
  uint32_t horizontalAccuracyMm=0,timeOfWeekMs=0,receivedAtMs=0;
  uint8_t satellites=0;
  int32_t speedMmS=0,courseE5=0;
  uint32_t speedAccuracyMmS=0,courseAccuracyE5=0;
};
// UBX NAV-PVT, M10 SPG5.10 public interface section3.15.11. No navigation
// action is inferred from this position/accuracy estimate.
class GnssPosition {
 public:
  static constexpr uint32_t maxAgeMs=2500,weekMs=604800000;
  bool utc(uint32_t now,GnssUtcSample &out)const{return utc_.get(now,out);}
  void reset() { utc_.reset();state_=0;used_=length_=0;valid_=epoch_=false;fix_={}; }
  void expire(uint32_t now) {
    utc_.expire(now);
    if(epoch_ && uint32_t(now-epochAt_)>=maxAgeMs){valid_=false;epoch_=false;}
  }
  bool fix(uint32_t now,GnssFix &out) const {
    if (!valid_ || uint32_t(now-fix_.receivedAtMs)>=maxAgeMs) return false;
    out=fix_;return true;
  }
  void feed(uint8_t b,uint32_t now) {
    expire(now);
    if (state_ && uint32_t(now-frameAt_)>=250) { state_=0;valid_=false;utc_.reset(); }
    switch(state_) {
      case 0: if(b==0xb5){state_=1;frameAt_=now;} break;
      case 1: if(b==0x62){state_=2;a_=sum_=0;}else if(b!=0xb5)state_=0;else frameAt_=now; break;
      case 2: cls_=b;checksum(b);state_=3;break;
      case 3: id_=b;checksum(b);state_=4;break;
      case 4: length_=b;checksum(b);state_=5;break;
      case 5:
        length_|=uint16_t(b)<<8;checksum(b);used_=0;
        if(length_>512){valid_=false;utc_.reset();state_=b==0xb5?1:0;frameAt_=now;}
        else state_=length_?6:7;
        break;
      case 6:
        if(cls_==1 && id_==7 && length_==92) payload_[used_]=b;
        checksum(b);if(++used_==length_)state_=7;break;
      case 7: checkA_=b;state_=8;break;
      case 8: {
        const bool match=checkA_==a_ && b==sum_;
        state_=0;
        if(cls_==1 && id_==7){if(match && length_==92){utc_.acceptPvt(payload_,length_,now);publish(now);}else {valid_=false;utc_.reset();}}
        // Preserve a possible new sync after a corrupt/truncated frame.
        if(!match && b==0xb5){state_=1;frameAt_=now;}
        break;
      }
    }
  }
 private:
  void checksum(uint8_t b){a_=uint8_t(a_+b);sum_=uint8_t(sum_+a_);}
  uint32_t u32(size_t at) const {
    return uint32_t(payload_[at])|(uint32_t(payload_[at+1])<<8)|
      (uint32_t(payload_[at+2])<<16)|(uint32_t(payload_[at+3])<<24);
  }
  int32_t i32(size_t at) const {
    const uint32_t v=u32(at);
    return v<=0x7fffffffu?int32_t(v):int32_t(int64_t(v)-0x100000000LL);
  }
  void publish(uint32_t now) {
    const uint32_t tow=u32(0),acc=u32(40);
    const int32_t lon=i32(24),lat=i32(28);
    const bool usable=tow<weekMs && payload_[20]==3 && (payload_[21]&1) &&
      !(payload_[78]&1) && payload_[23]>=4 && acc>0 && acc<=10000 &&
      lon>=-1800000000 && lon<=1800000000 && lat>=-900000000 && lat<=900000000;
    if(!usable){valid_=false;epoch_=false;return;}
    if(epoch_){
      const uint32_t delta=tow>=tow_?tow-tow_:weekMs-tow_+tow;
      if(delta==0)return; // duplicates never refresh receive age or validity
      const uint32_t elapsed=now-epochAt_;
      // Two advancing epochs, separated in local time, are required. Burst
      // backlog, receiver time resets and delayed frames restart acquisition.
      if(delta<=5000 && elapsed>=300 && elapsed<=maxAgeMs &&
         (delta>elapsed?delta-elapsed:elapsed-delta)<=1500){
        fix_={lat,lon,acc,tow,now,payload_[23],i32(60),i32(64),u32(68),u32(72)};valid_=true;
      }else valid_=false;
    }else valid_=false;
    epoch_=true;tow_=tow;epochAt_=now;
  }
  uint8_t payload_[92]={},state_=0,cls_=0,id_=0,a_=0,sum_=0,checkA_=0;
  uint16_t length_=0,used_=0;
  uint32_t frameAt_=0,tow_=0,epochAt_=0;
  bool valid_=false,epoch_=false;
  GnssFix fix_;
  GnssUtc utc_;
};
}
