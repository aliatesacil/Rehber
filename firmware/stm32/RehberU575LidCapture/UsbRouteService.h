#pragma once
#include <cstdio>
#include "RouteGuidance.h"
namespace rehber_v11 {
class UsbRouteIo {
 public:
 virtual ~UsbRouteIo()=default;
 virtual bool ready()const=0;
 virtual uint32_t epoch()const=0;
 virtual bool overflow()const=0;
 virtual int read(uint8_t*,size_t)=0;
 virtual int write(const uint8_t*,size_t)=0;
 virtual bool serviceReady()const=0;
 virtual bool save(const uint8_t*,size_t)=0;
};
// Foreground-only bounded protocol. ISR owns neither the application nor flash.
class UsbRouteService {
 enum class State { Quiet,Command,Ready,Length,Payload };
 UsbRouteIo& io_;State state_=State::Quiet;
 uint8_t bytes_[rehber_v10::MAX_ROUTE_BYTES]{};
 uint16_t length_=0,used_=0;uint8_t lengthBytes_=0;
 char output_[64]{};size_t outputSize_=0;
 uint32_t epoch_=0,quietAt_=0,startedAt_=0;bool linked_=false;
 void quiet(uint32_t now){state_=State::Quiet;quietAt_=now;length_=used_=lengthBytes_=0;}
 void message(const char* s){outputSize_=strlen(s);memcpy(output_,s,outputSize_);}
 bool guard(bool readHeld,bool stopHeld)const{return readHeld&&!stopHeld&&io_.serviceReady();}
 public:
 explicit UsbRouteService(UsbRouteIo& io):io_(io){}
 void poll(uint32_t now,bool readHeld,bool stopHeld){
  const bool ready=io_.ready();const uint32_t epoch=io_.epoch();
  if(!ready||!linked_||epoch!=epoch_){linked_=ready;epoch_=epoch;outputSize_=0;quiet(now);if(!ready)return;}
  if(io_.overflow()){outputSize_=0;quiet(now);return;} // Reconnect required after receive overflow.
  const bool transfer=state_==State::Ready||state_==State::Length||state_==State::Payload;
  if(transfer&&(!guard(readHeld,stopHeld)||uint32_t(now-startedAt_)>=10000)){
   outputSize_=0;quiet(now);message("ERR route upload cancelled\n");
  }
  // Keep at most one short response pending; never spin waiting for endpoint IN.
  if(outputSize_){
   if(io_.write(reinterpret_cast<const uint8_t*>(output_),outputSize_)!=int(outputSize_))return;
   outputSize_=0;
   if(state_==State::Ready)state_=State::Length;
   return;
  }
  for(unsigned budget=0;budget<64;++budget){
   uint8_t b=0;if(io_.read(&b,1)!=1)break;
   if(!io_.ready()||io_.epoch()!=epoch_||io_.overflow()){outputSize_=0;quiet(now);return;}
   if(state_==State::Quiet){quietAt_=now;continue;}
   if(state_==State::Command){
    if(b=='H'){message("REHBER-V10-ROUTE/1 MAX=912\n");break;}
    if(b=='F'){
     if(!guard(readHeld,stopHeld)){quiet(now);message("ERR hold READ, release STOP, idle\n");}
     else{length_=used_=lengthBytes_=0;startedAt_=now;state_=State::Ready;message("READY-V10-FLASH1\n");}
     break;
    }
    if(b!='\r'&&b!='\n'){quiet(now);message("ERR unsupported command\n");break;}
   }else if(state_==State::Length){
    length_|=uint16_t(b)<<(8*lengthBytes_++);
    if(lengthBytes_==2){
     if(length_<30||length_>sizeof(bytes_)){quiet(now);message("ERR route length\n");break;}
     state_=State::Payload;
    }
   }else if(state_==State::Payload){
    bytes_[used_++]=b;
    if(used_==length_){
     const bool ok=io_.ready()&&io_.epoch()==epoch_&&!io_.overflow()&&guard(readHeld,stopHeld)&&rehber_v10::RouteGuidance::validate(bytes_,used_)&&io_.save(bytes_,used_);
     // Bus reset/disconnect during a synchronous commit cannot earn a stale receipt.
     if(io_.ready()&&io_.epoch()==epoch_&&!io_.overflow()){
      if(ok){snprintf(output_,sizeof(output_),"OK-V10-FLASH1 %08lX\n",static_cast<unsigned long>(rehber_v10::u32(bytes_+used_-4)));outputSize_=strlen(output_);}
      else message("ERR route rejected\n");
     }
     quiet(now);break;
    }
   }
  }
  if(state_==State::Quiet&&uint32_t(now-quietAt_)>=300)state_=State::Command;
 }
};
}
