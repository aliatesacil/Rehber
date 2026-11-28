#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace rehber_v10 {
struct ModemProbeIo {
 virtual ~ModemProbeIo()=default;
 virtual bool discardInput()=0;
 virtual bool sendAttention()=0;
 virtual int read(uint8_t *bytes,size_t capacity)=0;
};
enum class ProbeState { Idle, Waiting, Responded, Fault };
// Only AT responsiveness, not SIM/network/data readiness. Fixed memory, no retries.
class ModemProbe {
 public:
  explicit ModemProbe(ModemProbeIo &io):io_(io){}
  bool begin(uint32_t now,bool allowed){
    if(!allowed||state_==ProbeState::Waiting)return false;
    used_=0;sawCR_=false;at_=last_=now;
    if(!io_.discardInput()||!io_.sendAttention()){state_=ProbeState::Fault;return false;}
    state_=ProbeState::Waiting;return true;
  }
  void cancel(){state_=ProbeState::Idle;used_=0;sawCR_=false;}
  void poll(uint32_t now,bool allowed){
    if(state_!=ProbeState::Waiting)return;
    if(!allowed||uint32_t(now-at_)>=2000||uint32_t(now-last_)>100){state_=ProbeState::Fault;return;}
    last_=now;uint8_t bytes[128];const int size=io_.read(bytes,sizeof(bytes));
    if(size<0||size>int(sizeof(bytes))){state_=ProbeState::Fault;return;}
    for(int i=0;i<size;++i){
      const uint8_t b=bytes[i];
      if(b=='\r'){sawCR_=true;continue;}
      if(b=='\n'){
        line_[used_]=0;
        if(!strcmp(line_,"OK")){state_=ProbeState::Responded;return;}
        if(!strcmp(line_,"ERROR")||!strncmp(line_,"+CME ERROR:",11)){state_=ProbeState::Fault;return;}
        used_=0;sawCR_=false;continue;
      }
      if(sawCR_||b<32||b>126||used_>=sizeof(line_)-1){state_=ProbeState::Fault;return;}
      line_[used_++]=char(b);
    }
  }
  ProbeState state()const{return state_;}
 private:
  ModemProbeIo &io_;ProbeState state_=ProbeState::Idle;
  bool sawCR_=false;uint32_t at_=0,last_=0;size_t used_=0;char line_[128]={};
};
}
