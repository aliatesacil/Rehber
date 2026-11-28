#pragma once
#include "BridgeHardware.h"
// Ops holds the SAME ADC1 transaction lease across all8 conversions. Every
// start attempt gets STOP; an uncertain STOP poisons all ADC users. No retries.
template<class Ops> bool bridgeAdcScan(Ops& io,BridgeAdcRaw& out){
 out={};if(!io.lock())return false;
 BridgeAdcRaw value{};value.startedAt=io.now();value.factory14=io.factory();
 if(!value.factory14||value.factory14>=16383){io.unlock();return false;}
 uint16_t result[4]{};
 for(unsigned channel=0;channel<4;++channel){
  if(!io.configure(channel)){if(!io.stop())io.poison();io.unlock();return false;}
  for(unsigned pass=0;pass<2;++pass){
   bool started=io.start(),done=started&&io.wait();uint32_t raw=done?io.value():16383;
   bool stopped=io.stop();if(!stopped)io.poison();
   if(!started||!done||!stopped||raw>=16383||!io.live()||uint32_t(io.now()-value.startedAt)>2){io.unlock();return false;}
   if(pass)result[channel]=uint16_t(raw);
  }
 }
 value.referenceBefore=result[0];value.bridge=result[1];value.host=result[2];value.referenceAfter=result[3];value.publishedAt=io.now();io.unlock();out=value;return true;
}
struct BridgeChannelCalibration {
 uint32_t gainPpm=0;int16_t offsetMv=0;uint16_t maximumTotalErrorMv=0;bool physicalVerified=false;
 bool valid()const{return physicalVerified&&gainPpm>=1900000&&gainPpm<=2100000&&offsetMv>=-200&&offsetMv<=200&&maximumTotalErrorMv>0&&maximumTotalErrorMv<=10;}
};
struct BridgeCalibration {
 BridgeChannelCalibration bridge{},host{};bool referenceAndEnvironmentVerified=false;
 bool valid()const{return referenceAndEnvironmentVerified&&bridge.valid()&&host.valid();}
};
// Calibration flags/error budgets are commissioning assertions, NOT measured
// evidence. No default coefficients supplied and nominalgain2 is never enabled.
inline bool bridgeConvert(const BridgeAdcRaw& raw,const BridgeCalibration& c,uint16_t& hostMv,uint16_t& bridgeMv){
 hostMv=bridgeMv=0;
 if(!c.valid()||!raw.factory14||raw.factory14>=16383||!raw.referenceBefore||!raw.referenceAfter||raw.referenceBefore>=16383||raw.referenceAfter>=16383||raw.host>=16383||raw.bridge>=16383||uint32_t(raw.publishedAt-raw.startedAt)>2)return false;
 uint32_t a=raw.referenceBefore,b=raw.referenceAfter,delta=a>b?a-b:b-a;
 if(delta*1000>a)return false; // project0.1% bracket drift gate, not total accuracy proof
 uint32_t avg=(a+b+1)/2,vdda=(uint32_t(raw.factory14)*3000+avg/2)/avg;
 uint32_t first=(uint32_t(raw.factory14)*3000+a/2)/a,last=(uint32_t(raw.factory14)*3000+b/2)/b;
 if(vdda<2700||vdda>3600||first<2700||first>3600||last<2700||last>3600)return false;
 auto convert=[&](uint16_t code,const BridgeChannelCalibration& cal,uint16_t& out){
  constexpr uint64_t den=uint64_t(16383)*1000000;
  int64_t mv=int64_t((uint64_t(code)*vdda*cal.gainPpm+den/2)/den)+cal.offsetMv;
  if(mv<0||mv>6600)return false;
  out=uint16_t(mv);return true;
 };
 uint16_t h=0,v=0;if(!convert(raw.host,c.host,h)||!convert(raw.bridge,c.bridge,v))return false;hostMv=h;bridgeMv=v;return true;
}
