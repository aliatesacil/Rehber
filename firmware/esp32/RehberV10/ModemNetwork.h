#pragma once
#include "ModemProbe.h"
#include "PdpContext.h"
namespace rehber_v10 {
struct ModemCommandIo:ModemProbeIo {
 virtual bool sendCommand(const char *command,size_t length)=0;
};
struct ModemDataIo:ModemCommandIo {
 // Nonblocking binary TX: 0 means FIFO busy, -1 failure, otherwise bytes accepted.
 virtual int writeData(const uint8_t *bytes,size_t length)=0;
};
enum class NetworkState { Idle, Starting, WaitingRegistration, Registered, Fault };
enum class NetworkFault { None, Transport, Timeout, PollLate, NotAllowed, Response, SimLocked, SimUnavailable, RegistrationDenied, RegistrationTimeout, PdpLost };
// Serialized SIM/EPS and optional IPv4 PDP session. No TLS/internet claim.
class ModemNetwork {
 public:
  explicit ModemNetwork(ModemCommandIo &io):io_(io){}
  bool begin(uint32_t now,bool allowed){
    if(!allowed||active())return false;
    state_=NetworkState::Starting;fault_=NetworkFault::None;step_=Step::Errors;
    at_=last_=waitingAt_=idleAt_=now;simSeen_=regSeen_=pending_=false;reg_=0;nextConfig_=false;pdp_=PdpState::Off;ip_[0]=0;
    if(!io_.discardInput()){fail(NetworkFault::Transport);return false;}return issue(now);
  }
  void cancel(){state_=NetworkState::Idle;pending_=simSeen_=regSeen_=nextConfig_=false;used_=0;pdp_=PdpState::Off;ip_[0]=0;}
  bool active()const{return state_!=NetworkState::Idle&&state_!=NetworkState::Fault;}
  bool registered(uint32_t now)const{
    return state_==NetworkState::Registered&&simSeen_&&regSeen_&&
      uint32_t(now-simAt_)<10000&&uint32_t(now-regAt_)<5000;
  }
  bool requestData(const char *apn,uint32_t now){
    if(!registered(now)||pending_||nextConfig_||pdp_!=PdpState::Off||used_||!pdpConfigCommand(apn,pdpCommand_,sizeof(pdpCommand_)))return false;
    pdp_=PdpState::Configuring;step_=Step::Flow;nextConfig_=true;return true;
  }
  bool dataContextReady(uint32_t now)const{return pdp_==PdpState::Active&&registered(now)&&uint32_t(now-pdpAt_)<7000;}
  // Transfer the whole UART stream only at a transaction boundary. Do not
  // flush: a queued PDP-loss URC must be seen by the new owner.
  bool takeDataContext(uint32_t now){
    if(!dataContextReady(now)||pending_||nextConfig_||used_||sawCR_)return false;
    cancel();return true;
  }
  PdpState pdpState()const{return pdp_;}
  const char *ipAddress()const{return ip_;}
  NetworkState state()const{return state_;}
  NetworkFault fault()const{return fault_;}
  uint8_t registrationCode()const{return reg_;}
  void poll(uint32_t now,bool allowed){
    if(!active())return;
    if(!allowed){fail(NetworkFault::NotAllowed);return;}
    if(uint32_t(now-last_)>100){fail(NetworkFault::PollLate);return;}last_=now;
    if(state_==NetworkState::WaitingRegistration&&uint32_t(now-waitingAt_)>=90000){fail(NetworkFault::RegistrationTimeout);return;}
    const uint32_t timeout=step_==Step::Sim?5000u:step_==Step::PdpActivate?150000u:2000u;
    if(pending_&&uint32_t(now-at_)>=timeout){fail(NetworkFault::Timeout);return;}
    if(!pending_&&uint32_t(now-idleAt_)>=5000){fail(NetworkFault::Timeout);return;}
    // Read during idle too, so deactivation URCs aren't thrown away by the
    // next query. Each poll owns the complete UART stream; no second reader.
    uint8_t bytes[128];const int count=io_.read(bytes,sizeof(bytes));
    if(count<0||count>int(sizeof(bytes))){fail(NetworkFault::Transport);return;}
    bool completed=false;
    for(int i=0;i<count&&active();++i){
      const uint8_t b=bytes[i];
      if(!used_&&!sawCR_)lineAt_=now;
      if(b=='\r'){sawCR_=true;continue;}
      if(b=='\n'){
        line_[used_]=0;
        if(pdp_!=PdpState::Off){const int loss=pdpDeactivation(line_);
          if(loss){fail(loss>0?NetworkFault::PdpLost:NetworkFault::Response);return;}}
        if(pending_&&!completed)completed=consume(now);
        used_=0;sawCR_=false;continue;
      }
      if(sawCR_||b<32||b>126||used_>=sizeof(line_)-1){fail(NetworkFault::Response);return;}
      line_[used_++]=char(b);
    }
    if((used_||sawCR_)&&uint32_t(now-lineAt_)>=2000){fail(NetworkFault::Timeout);return;}
    if(!active()||pending_||completed||count||used_||sawCR_)return;
    if(nextConfig_){nextConfig_=false;issue(now);return;}
    if(!simSeen_||uint32_t(now-simAt_)>=8000)step_=Step::Sim;
    else if(uint32_t(now-queryAt_)>=2000)step_=Step::Registration;
    else if(pdp_==PdpState::Active&&uint32_t(now-pdpAt_)>=4000)step_=Step::PdpAddress;
    else return;
    issue(now);
  }

 private:
  enum class Step { Errors, NoUrc, Sim, Registration, Flow, PdpConfig, PdpActivate, PdpAddress };
  bool issue(uint32_t now){
    const char *command=step_==Step::Errors?"AT+CMEE=2\r":step_==Step::NoUrc?"AT+CEREG=0\r":step_==Step::Sim?"AT+CPIN?\r":step_==Step::Registration?"AT+CEREG?\r":
      step_==Step::Flow?"AT+IFC=0,0\r":step_==Step::PdpConfig?pdpCommand_:step_==Step::PdpActivate?"AT+QIACT=1\r":"AT+QIACT?\r";
    used_=0;sawCR_=response_=false;at_=now;
    if(!io_.sendCommand(command,strlen(command))){fail(NetworkFault::Transport);return false;}
    pending_=true;return true;
  }
  bool consume(uint32_t now){
    if(!strcmp(line_,"ERROR")||!strncmp(line_,"+CME ERROR:",11)){
      fail(step_==Step::Sim?NetworkFault::SimUnavailable:NetworkFault::Response);return true;
    }
    if(step_==Step::Sim&&!strncmp(line_,"+CPIN:",6)){
      if(response_){fail(NetworkFault::Response);return true;}response_=true;
      if(!strcmp(line_,"+CPIN: SIM PIN")||!strcmp(line_,"+CPIN: SIM PUK")||
         !strcmp(line_,"+CPIN: SIM PIN2")||!strcmp(line_,"+CPIN: SIM PUK2")){fail(NetworkFault::SimLocked);return true;}
      if(strcmp(line_,"+CPIN: READY")){fail(NetworkFault::SimUnavailable);return true;}
    }
    if(step_==Step::Registration&&!strncmp(line_,"+CEREG:",7)){
      // CEREG=0 was acknowledged: query format must be exactly <n=0>,<stat>.
      if(response_||strlen(line_)!=11||strncmp(line_,"+CEREG: 0,",10)||line_[10]<'0'||line_[10]>'5'){
        fail(NetworkFault::Response);return true;
      }
      response_=true;candidateReg_=uint8_t(line_[10]-'0');
      // A loss indication invalidates prior readiness before the final OK.
      if(candidateReg_!=1&&candidateReg_!=5)regSeen_=false;
    }
    if(step_==Step::PdpAddress&&!strncmp(line_,"+QIACT:",7)){
      char freshIp[16]={};const int result=parsePdpContext(line_,freshIp);
      if(result<0||(result>0&&response_)){fail(NetworkFault::Response);return true;}
      if(result>0){response_=true;memcpy(candidateIp_,freshIp,sizeof(freshIp));}
    }
    if(strcmp(line_,"OK"))return false;
    if((step_==Step::Sim||step_==Step::Registration||step_==Step::PdpAddress)&&!response_){fail(NetworkFault::Response);return true;}
    pending_=false;idleAt_=now;
    if(step_==Step::Errors){step_=Step::NoUrc;nextConfig_=true;}
    else if(step_==Step::NoUrc){step_=Step::Sim;nextConfig_=true;}
    else if(step_==Step::Sim){simSeen_=true;simAt_=now;step_=Step::Registration;nextConfig_=true;}
    else if(step_==Step::Flow){step_=Step::PdpConfig;nextConfig_=true;}
    else if(step_==Step::PdpConfig){pdp_=PdpState::Activating;step_=Step::PdpActivate;nextConfig_=true;}
    else if(step_==Step::PdpActivate){pdp_=PdpState::Checking;step_=Step::PdpAddress;nextConfig_=true;}
    else if(step_==Step::PdpAddress){
      const bool activated=pdp_==PdpState::Checking;
      pdp_=PdpState::Active;pdpAt_=now;memcpy(ip_,candidateIp_,sizeof(ip_));
      if(activated){simSeen_=regSeen_=false;step_=Step::Sim;nextConfig_=true;}
    }
    else {
      reg_=candidateReg_;regSeen_=true;regAt_=queryAt_=now;
      if(reg_==3){fail(NetworkFault::RegistrationDenied);return true;}
      if(reg_==1||reg_==5)state_=NetworkState::Registered;
      else {if(pdp_!=PdpState::Off){fail(NetworkFault::PdpLost);return true;}if(state_!=NetworkState::WaitingRegistration)waitingAt_=now;state_=NetworkState::WaitingRegistration;}
    }
    return true;
  }
  void fail(NetworkFault why){state_=NetworkState::Fault;fault_=why;pending_=simSeen_=regSeen_=nextConfig_=false;pdp_=PdpState::Off;ip_[0]=0;}
  ModemCommandIo &io_;NetworkState state_=NetworkState::Idle;NetworkFault fault_=NetworkFault::None;
  Step step_=Step::Errors;PdpState pdp_=PdpState::Off;
  char pdpCommand_[97]={},ip_[16]={},candidateIp_[16]={};
  uint32_t pdpAt_=0,lineAt_=0,idleAt_=0;
  uint32_t at_=0,last_=0,simAt_=0,regAt_=0,queryAt_=0,waitingAt_=0;
  bool simSeen_=false,regSeen_=false,pending_=false,sawCR_=false,response_=false,nextConfig_=false;
  uint8_t reg_=0,candidateReg_=0;size_t used_=0;char line_[128]={};
};
}
