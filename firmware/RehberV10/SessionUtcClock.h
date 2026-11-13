#pragma once
#include "GnssUtc.h"
#include <cstdio>
#include <cstring>
#include <initializer_list>
namespace rehber_v10 {
// Short RAM-only bridge from a qualified GNSS sample to modem startup.
// Monotonic extrapolation is bounded to 5 minutes; crystal drift/serial latency
// are not measured by this software. Call expire regularly while retaining it.
class SessionUtcClock {
 public:
  static constexpr uint32_t maxAgeMs=300000;
  void clear(){valid_=false;sample_={};}
  void expire(uint32_t now){if(valid_ && uint32_t(now-sample_.receivedAtMs)>=maxAgeMs)clear();}
  bool capture(const GnssUtcSample &sample,uint32_t now){
    clear();
    if(uint32_t(now-sample.receivedAtMs)>=GnssUtc::maxAgeMs || sample.accuracyNs>GnssUtc::maxAccuracyNs ||
       sample.epochMs<946684800000LL || sample.epochMs>=4102444800000LL)return false;
    sample_=sample;valid_=true;return true;
  }
  bool estimate(uint32_t now,int64_t &out)const{
    const uint32_t age=now-sample_.receivedAtMs;
    if(!valid_ || age>=maxAgeMs)return false;
    const int64_t value=sample_.epochMs+age;
    if(value>=4102444800000LL)return false;
    out=value;return true;
  }
  bool reusable(uint32_t now)const{int64_t utc=0;return estimate(now,utc)&&estimate(now+60000u,utc);}
  bool command(uint32_t now,char *out,size_t capacity)const{
    if(!out||!capacity)return false;
    out[0]=0;int64_t ms=0;if(!estimate(now,ms))return false;
    int64_t seconds=ms/1000;unsigned days=unsigned(seconds/86400-10957),year=2000,month=1;
    const unsigned lengths[]={31,28,31,30,31,30,31,31,30,31,30,31};
    while(days>=365u+unsigned(year%4==0)){days-=365u+unsigned(year%4==0);++year;}
    const bool leap=year%4==0;
    while(days>=lengths[month-1]+unsigned(month==2&&leap)){days-=lengths[month-1]+unsigned(month==2&&leap);++month;}
    seconds%=86400;
    const int n=std::snprintf(out,capacity,"AT+CCLK=\"%02u/%02u/%02u,%02u:%02u:%02u+00\"\r",year-2000,month,days+1,unsigned(seconds/3600),unsigned(seconds/60%60),unsigned(seconds%60));
    if(n<0||size_t(n)>=capacity){out[0]=0;return false;}return true;
  }
  bool matches(const char *line,uint32_t now)const{
    if(!line||std::strlen(line)!=29||std::strncmp(line,"+CCLK: \"",8))return false;
    const char *s=line+8;
    if(s[2]!='/'||s[5]!='/'||s[8]!=','||s[11]!=':'||s[14]!=':'||s[17]!='+'||s[18]!='0'||s[19]!='0'||s[20]!='"')return false;
    for(unsigned i:{0u,1u,3u,4u,6u,7u,9u,10u,12u,13u,15u,16u})if(s[i]<'0'||s[i]>'9')return false;
    auto pair=[s](unsigned i){return unsigned((s[i]-'0')*10+s[i+1]-'0');};
    int64_t rtc=0,expected=0;
    if(!GnssUtc::calendarMs(2000+pair(0),pair(3),pair(6),pair(9),pair(12),pair(15),rtc)||!estimate(now,expected))return false;
    const int64_t delta=rtc-expected;return delta>=-2000&&delta<=2000;
  }
 private:
  GnssUtcSample sample_;bool valid_=false;
};
}
