#ifndef REHBER_V11_COMPACT_TARGET_NRFPOSITIONCLIENT_H
#define REHBER_V11_COMPACT_TARGET_NRFPOSITIONCLIENT_H
#include "NrfModelProbe.h"
#include "NrfPositionWire.h"
namespace rehber_v11 {
enum class NrfPositionState { Idle, Starting, Running, Stopping, Fault };
struct NrfPosition {np_frame sample{};uint32_t receivedAtMs=0;bool utcQualified=false;};
class NrfPositionClient {
 public:
  explicit NrfPositionClient(NrfSerialIo &io):io_(io){}
  bool begin(){if(state_!=NrfPositionState::Idle)return false;clearPosition();state_=NrfPositionState::Starting;return issue(1);}
  // For normal shutdown the application can request stop. Emergency/physical
  // STOP immediately cancels this client and uses the existing power controller.
  bool stop(){if(state_!=NrfPositionState::Running || busy_)return false;clearPosition();state_=NrfPositionState::Stopping;return issue(0);}
  void cancel(){state_=NrfPositionState::Idle;busy_=false;clearPosition();}
  NrfPositionState state()const{return state_;}
  bool active()const{return state_!=NrfPositionState::Idle&&state_!=NrfPositionState::Fault;}
  bool fix(uint32_t now,NrfPosition &out)const {
    if(state_!=NrfPositionState::Running || !valid_ || uint32_t(now-position_.receivedAtMs)>=2500)return false;
    out=position_;return true;
  }
  void poll() {
    if(!active())return;
    const uint32_t now=io_.nowMs();
    if(uint32_t(now-servicedAt_)>200){fail();return;}servicedAt_=now;
    if(valid_&&uint32_t(now-position_.receivedAtMs)>=2500)clearPosition();
    if(!busy_){if(state_==NrfPositionState::Running&&uint32_t(now-queryAt_)>=1000)issue(2);return;}
    if(uint32_t(now-queryAt_)>=2500){fail();return;}
    if(sent_<commandSize_){
      int n=io_.transmit(reinterpret_cast<const uint8_t*>(command_)+sent_,commandSize_-sent_);
      if(n<0||size_t(n)>commandSize_-sent_){fail();return;}sent_+=size_t(n);return;
    }
    uint8_t bytes[96];int n=io_.receive(bytes,sizeof(bytes));
    if(n<0||n>int(sizeof(bytes))){fail();return;}
    for(int i=0;i<n&&active();++i){
      uint8_t c=bytes[i];if(++total_>512){fail();break;}
      if(!busy_){if(c!='\r'&&c!='\n')fail();continue;}
      if(cr_&&c!='\n'){fail();break;}
      if(c=='\r'){cr_=true;continue;}
      if(c=='\n'){
        cr_=false;line_[used_]=0;
        if(used_){
          if(!strcmp(line_,"OK")) {if(!haveReply_)fail();else finish();}
          else if(haveReply_ || !np_decode(line_,&candidate_) || candidate_.request!=request_)fail();
          else haveReply_=true;
        }
        used_=0;
      }else if(c<32||c>126||used_==sizeof(line_)-1){fail();break;}
      else line_[used_++]=char(c);
    }
  }
 private:
  NrfSerialIo &io_;NrfPositionState state_=NrfPositionState::Idle;
  NrfPosition position_{};np_frame previous_{},candidate_{};
  uint32_t request_=0,queryAt_=0,servicedAt_=0,previousAt_=0;
  char command_[40]{},line_[240]{};
  size_t commandSize_=0,sent_=0,used_=0,total_=0;
  unsigned action_=0;bool busy_=false,cr_=false,haveReply_=false,epoch_=false,valid_=false;
  void clearPosition(){valid_=epoch_=false;position_={};previous_={};}
  void fail(){state_=NrfPositionState::Fault;busy_=false;clearPosition();}
  bool issue(unsigned action){
    if(!io_.clearRx()){fail();return false;}
    if(++request_==0)++request_;
    int n=snprintf(command_,sizeof(command_),"AT#RPOS2=%lu,%u\r",(unsigned long)request_,action);
    if(n<=0||size_t(n)>=sizeof(command_)){fail();return false;}
    commandSize_=size_t(n);action_=action;busy_=true;sent_=used_=total_=0;cr_=haveReply_=false;
    queryAt_=servicedAt_=io_.nowMs();return true;
  }
  static bool sameSample(np_frame a,np_frame b){
    a.request=b.request=1;a.age_ms=b.age_ms=0;
    char aa[240],bb[240];return np_encode(aa,sizeof(aa),&a)>0&&np_encode(bb,sizeof(bb),&b)>0&&!strcmp(aa,bb);
  }
  void finish(){
    busy_=false;const uint32_t now=io_.nowMs();
    if(action_==0){if(candidate_.state!=NP_OFF){fail();return;}cancel();return;}
    if(candidate_.state==NP_OFF){fail();return;}
    state_=NrfPositionState::Running;
    if(candidate_.state!=NP_FIX || candidate_.accuracy_mm>10000 || candidate_.satellites<4){clearPosition();return;}
    const uint32_t roundTrip=now-queryAt_,age=candidate_.age_ms+roundTrip;
    if(age>=2500){clearPosition();return;}
    const uint32_t sampleAt=now-age; // Upper-bound age includes the entire request round trip.
    if(epoch_&&candidate_.sequence==previous_.sequence){
      if(!sameSample(candidate_,previous_))fail();
      return; // Repeated PVT never refreshes the host receive time.
    }
    const uint32_t delta=candidate_.uptime_ms-previous_.uptime_ms,elapsed=sampleAt-previousAt_;
    const uint32_t steps=candidate_.sequence-previous_.sequence;
    bool advance=epoch_&&steps>0&&steps<=5&&delta>=300&&delta<=5000&&elapsed>=300&&elapsed<2500&&
       (delta>elapsed?delta-elapsed:elapsed-delta)<=1500;
    bool clock=advance&&candidate_.utc_ms&&previous_.utc_ms&&candidate_.utc_ms>previous_.utc_ms;
    if(clock){uint64_t change=candidate_.utc_ms-previous_.utc_ms;clock=change<=5000&&
       (change>delta?change-delta:delta-change)<=250;}
    previous_=candidate_;previousAt_=sampleAt;epoch_=true;valid_=advance;
    position_={candidate_,sampleAt,clock};
  }
};
}

#endif // REHBER_V11_COMPACT_TARGET_NRFPOSITIONCLIENT_H
