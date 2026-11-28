#pragma once
#include <cstdint>
#include <cstddef>
namespace rehber_v10 {
struct GnssUtcSample {
  int64_t epochMs=0;
  uint32_t receivedAtMs=0,accuracyNs=0;
  // Receiver-reported flag only, not an authentication proof by this firmware.
  bool receiverReportsAuthenticated=false;
};
// NAV-PVT UTC qualifier. Caller supplies only checksum-verified 92-byte frames.
// Position and UTC validity are independent. No persistent clock/holdover.
class GnssUtc {
 public:
  static constexpr uint32_t maxAgeMs=2500,weekMs=604800000,maxAccuracyNs=100000000;
  void reset(){valid_=epoch_=false;sample_={};}
  void expire(uint32_t now){if(epoch_ && uint32_t(now-at_)>=maxAgeMs)reset();}
  bool get(uint32_t now,GnssUtcSample &out)const{
    if(!valid_ || uint32_t(now-sample_.receivedAtMs)>=maxAgeMs)return false;
    out=sample_;return true;
  }
  static bool calendarMs(unsigned year,unsigned month,unsigned day,unsigned hour,unsigned minute,unsigned second,int64_t &out){
    if(year<2000||year>2099||month<1||month>12||hour>23||minute>59||second>59)return false;
    const unsigned lengths[]={31,28,31,30,31,30,31,31,30,31,30,31};
    const bool leap=year%4==0&&(year%100!=0||year%400==0);
    if(day<1||day>lengths[month-1]+unsigned(month==2&&leap))return false;
    unsigned days=10957; // 1970-01-01 through 1999-12-31, Gregorian.
    for(unsigned y=2000;y<year;++y)days+=365+unsigned(y%4==0&&(y%100!=0||y%400==0));
    for(unsigned m=1;m<month;++m)days+=lengths[m-1]+unsigned(m==2&&leap);
    days+=day-1;out=((int64_t(days)*24+hour)*60+minute)*60000+int64_t(second)*1000;return true;
  }
  void acceptPvt(const uint8_t *p,size_t length,uint32_t now){
    expire(now);
    if(!p||length!=92){reset();return;}
    const uint32_t tow=u32(p),accuracy=u32(p+12);const int64_t raw=u32(p+16);
    const int64_t nano=raw<=0x7fffffffLL?raw:raw-0x100000000LL;
    int64_t milliseconds=0;
    // confirmedAvai is absent on some protocol versions, including M10's
    // protocol34. If advertised, both additional confirmations are required.
    if((p[11]&7)!=7 || ((p[22]&32) && (p[22]&192)!=192) ||
       tow>=weekMs || accuracy>maxAccuracyNs || nano < -1000000000LL || nano>1000000000LL ||
       !calendarMs(unsigned(p[4])|(unsigned(p[5])<<8),p[6],p[7],p[8],p[9],p[10],milliseconds)){
      reset();return;
    }
    // Floor, not truncation toward zero, also at negative submillisecond values.
    milliseconds+=nano>=0?nano/1000000:-((-nano+999999)/1000000);
    if(milliseconds<946684800000LL || milliseconds>=4102444800000LL){reset();return;}
    if(epoch_){
      const uint32_t delta=tow>=tow_?tow-tow_:weekMs-tow_+tow;
      if(delta==0){if(milliseconds!=previousMs_)reset();return;}
      const uint32_t elapsed=now-at_;const int64_t utcDelta=milliseconds-previousMs_;
      const int64_t discrepancy=utcDelta-int64_t(delta);
      valid_=delta<=5000 && elapsed>=300 && elapsed<maxAgeMs &&
        (delta>elapsed?delta-elapsed:elapsed-delta)<=1500 &&
        utcDelta>0 && discrepancy>=-250 && discrepancy<=250;
    }else valid_=false;
    epoch_=true;tow_=tow;at_=now;previousMs_=milliseconds;
    if(valid_)sample_={milliseconds,now,accuracy,(p[79]&32)!=0};
  }
 private:
  static uint32_t u32(const uint8_t *p){return uint32_t(p[0])|(uint32_t(p[1])<<8)|(uint32_t(p[2])<<16)|(uint32_t(p[3])<<24);}
  bool valid_=false,epoch_=false;uint32_t tow_=0,at_=0;int64_t previousMs_=0;GnssUtcSample sample_;
};
}
