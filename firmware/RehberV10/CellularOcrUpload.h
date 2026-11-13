#pragma once
#include "ModemNetwork.h"
#include "OcrSpeechReply.h"
#include <cstdio>
#include "SessionUtcClock.h"
#include "ModemCaStore.h"
namespace rehber_v10 {
struct OcrEndpoint { const char *host;const char *token;const char *caFile;const char *caPem; };
enum class UploadState { Idle, Configure, CaPrepare, ClockMode, ClockDisable, ClockSet, ClockRead, Open, OpenWait, Prompt, Writing, SendAck, Read, Payload, ReadTail, Close, Done, Fault };
enum class UploadFault { None, Configuration, Image, Transport, Protocol, Tls, Timeout, PollLate, NotAllowed, PdpLost, Response, Cancelled, Clock, Certificate };
// EG800Q native TLS, context0/socket0/PDP1, buffer mode. A provisioned trusted
// CA bytes are provisioned/read back and RTC is set/read back before TLS.
// Loop-task UART owner; caller stops the modem after Done/Fault and keeps JPEG
// alive while borrowsImage(). The socket is never reused for another response.
class CellularOcrUpload {
 public:
  CellularOcrUpload(ModemDataIo &io,OcrSpeechReply &reply):caStore_(io),io_(io),reply_(reply){}
  ~CellularOcrUpload(){cancel();}
  CellularOcrUpload(const CellularOcrUpload &)=delete;
  CellularOcrUpload &operator=(const CellularOcrUpload &)=delete;
  static bool configured(const OcrEndpoint &e){
    const size_t host=bounded(e.host,63),token=bounded(e.token,128),ca=bounded(e.caFile,48);
    if(host<3||host>63||token<32||token>128||ca<5||ca>48)return false;
    bool dot=false,letter=false;size_t label=0;
    for(size_t i=0;i<host;++i){char c=e.host[i];if((c>='a'&&c<='z')||(c>='A'&&c<='Z'))letter=true;
      if(c=='.'){if(!label||e.host[i-1]=='-')return false;dot=true;label=0;}
      else {if(!alnum(c)&&c!='-')return false;if(!label&&c=='-')return false;++label;}
    }
    if(!dot||!letter||!label||e.host[host-1]=='-')return false;
    for(size_t i=0;i<token;++i)if(!alnum(e.token[i])&&!std::strchr("-._~+/=",e.token[i]))return false;
    if(std::strcmp(e.caFile,ModemCaStore::filename)||!ModemCaStore::pemSize(e.caPem))return false;
    for(size_t i=4;i<ca;++i)if(!alnum(e.caFile[i])&&!std::strchr("._-",e.caFile[i]))return false;
    return true;
  }
  bool begin(const OcrEndpoint &e,const char *id,const uint8_t *jpeg,size_t bytes,uint32_t now,bool allowed,const SessionUtcClock &clock){
    if(active()||reply_.active())return false;
    fault_=UploadFault::None;clockVerified_=false;caPem_=e.caPem;caVerified_=false;
    if(!allowed)return fail(UploadFault::NotAllowed);
    if(!configured(e)||!validId(id))return fail(UploadFault::Configuration);
    int64_t utc=0;if(!clock.estimate(now,utc))return fail(UploadFault::Clock);
    clock_=clock;clockVerified_=clockSeen_=modeReset_=false;clockMode_=255;
    if(!jpeg||bytes<4||bytes>512u*1024u||jpeg[0]!=255||jpeg[1]!=216||jpeg[bytes-2]!=255||jpeg[bytes-1]!=217)return fail(UploadFault::Image);
    std::strcpy(host_,e.host);std::strcpy(ca_,e.caFile);std::strcpy(id_,id);
    const int n=std::snprintf(header_,sizeof(header_),"POST /v1/read HTTP/1.1\r\nHost: %s\r\nAuthorization: Bearer %s\r\nContent-Type: image/jpeg\r\nContent-Length: %lu\r\nX-Request-Id: %s\r\nAccept: audio/mpeg\r\nAccept-Encoding: identity\r\nConnection: close\r\n\r\n",e.host,e.token,static_cast<unsigned long>(bytes),id);
    if(n<=0||n>=int(sizeof(header_)))return fail(UploadFault::Configuration);
    headerLength_=size_t(n);jpeg_=jpeg;imageLength_=bytes;offset_=chunkSent_=chunkLength_=0;
    step_=used_=payload_=0;cr_=promptSpace_=remoteClosed_=readSeen_=false;
    state_=UploadState::Configure;needCommand_=true;started_=last_=at_=nextRead_=now;
    return true;
  }
  bool active()const{return state_!=UploadState::Idle&&state_!=UploadState::Done&&state_!=UploadState::Fault;}
  bool borrowsImage()const{return jpeg_!=nullptr;}
  UploadState state()const{return state_;}
  UploadFault fault()const{return fault_;}
  bool clockVerified()const{return clockVerified_;}
  bool caVerified()const{return caVerified_;}
  void cancel(){if(active())fail(UploadFault::Cancelled);}
  void poll(uint32_t now,bool allowed){
    if(!active())return;
    if(!allowed){fail(UploadFault::NotAllowed);return;}
    if(uint32_t(now-last_)>100){fail(UploadFault::PollLate);return;}last_=now;
    if(state_==UploadState::CaPrepare){
      caStore_.poll(now,allowed);
      if(caStore_.state()==CaState::Fault){fail(UploadFault::Certificate);return;}
      if(caStore_.verified()){caVerified_=true;transition(UploadState::ClockMode,now);}
      return;
    }
    const uint32_t timeout=(state_==UploadState::Open||state_==UploadState::OpenWait)?180000u:3000u;
    if(uint32_t(now-started_)>=360000||uint32_t(now-at_)>=timeout){fail(UploadFault::Timeout);return;}
    if((state_==UploadState::Read||state_==UploadState::Payload||state_==UploadState::ReadTail||state_==UploadState::Close)&&!reply_.receiving()){
      fail(UploadFault::Response);return;
    }
    uint8_t bytes[128];const int n=io_.read(bytes,sizeof(bytes));
    if(n<0||n>int(sizeof(bytes))){fail(UploadFault::Transport);return;}
    for(int i=0;i<n&&active();++i){
      const uint8_t b=bytes[i];
      if(state_==UploadState::Payload){
        size_t take=size_t(n-i);if(take>payload_)take=payload_;
        if(!reply_.feed(bytes+i,take,now)){fail(UploadFault::Response);return;}
        i+=int(take)-1;payload_-=take;
        if(!payload_)state_=UploadState::ReadTail;
        continue;
      }
      if(promptSpace_){promptSpace_=false;if(b==' ')continue;}
      if(state_==UploadState::Prompt&&!needCommand_&&!used_&&!cr_&&b=='>'){
        state_=UploadState::Writing;promptSpace_=true;at_=now;continue;
      }
      if(b=='\r'){if(cr_){fail(UploadFault::Protocol);return;}cr_=true;continue;}
      if(b=='\n'){
        if(!cr_){fail(UploadFault::Protocol);return;}cr_=false;line_[used_]=0;
        consume(now);used_=0;continue;
      }
      if(cr_||b<32||b>126||used_>=sizeof(line_)-1){fail(UploadFault::Protocol);return;}
      line_[used_++]=char(b);
    }
    if(!active())return;
    if(state_==UploadState::Writing){
      const uint8_t *data=offset_<headerLength_?reinterpret_cast<const uint8_t*>(header_)+offset_:jpeg_+offset_-headerLength_;
      size_t count=chunkLength_-chunkSent_;if(count>96)count=96;
      const int sent=io_.writeData(data+chunkSent_,count);
      if(sent<0||sent>int(count)){fail(UploadFault::Transport);return;}chunkSent_+=size_t(sent);
      if(chunkSent_==chunkLength_){state_=UploadState::SendAck;at_=now;}
      return;
    }
    // Drain command responses/URCs before emitting the next command. Never
    // discard bytes at ownership transitions or mistake a zero read for EOF.
    if(n||used_||cr_||!needCommand_)return;
    if(state_==UploadState::Read&&uint32_t(now-nextRead_)<50)return;
    issue(now);
  }
 private:
  static constexpr const char *config_[]={"ATE0\r","AT+QSSLCFG=\"sslversion\",0,3\r","AT+QSSLCFG=\"seclevel\",0,1\r",
    "AT+QSSLCFG=\"ciphersuite\",0,0XC02F\r","AT+QSSLCFG=\"ignorecertitem\",0,0\r",
    "AT+QSSLCFG=\"ignorelocaltime\",0,0\r","AT+QSSLCFG=\"sni\",0,1\r",
    "AT+QSSLCFG=\"session_cache\",0,0\r","AT+QSSLCFG=\"negotiatetime\",0,30\r",
    "AT+QSSLCFG=\"ignoremulticertchainverify\",0,0\r","AT+QSSLCFG=\"ignoreinvalidcertsign\",0,0\r",
    "AT+QSSLCFG=\"dtls\",0,0\r","AT+QSSLCFG=\"alpn\",0,\"http/1.1\"\r","AT+QSSLCFG=\"renegotiation\",0,0\r"};
  static bool alnum(char c){return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9');}
  static size_t bounded(const char *s,size_t max){if(!s)return 0;size_t n=0;while(n<=max&&s[n])++n;return n;}
  static bool validId(const char *s){if(bounded(s,32)!=32)return false;for(unsigned i=0;i<32;++i)if(!((s[i]>='0'&&s[i]<='9')||(s[i]>='a'&&s[i]<='f')))return false;return true;}
  void eraseHeader(){volatile char *p=header_;for(size_t i=0;i<sizeof(header_);++i)p[i]=0;}
  bool fail(UploadFault why){caStore_.cancel();reply_.stop();eraseHeader();jpeg_=nullptr;state_=UploadState::Fault;fault_=why;needCommand_=false;return false;}
  void transition(UploadState state,uint32_t now){state_=state;needCommand_=true;at_=now;}
  void issue(uint32_t now){
    command_[0]=0;
    if(state_==UploadState::Configure){
      if(step_<sizeof(config_)/sizeof(config_[0]))std::strcpy(command_,config_[step_]);
      else std::snprintf(command_,sizeof(command_),"AT+QSSLCFG=\"cacert\",0,\"%s\"\r",ca_);
    } else if(state_==UploadState::ClockMode){clockSeen_=false;std::strcpy(command_,"AT+CTZU?\r");}
    else if(state_==UploadState::ClockDisable)std::strcpy(command_,"AT+CTZU=0\r");
    else if(state_==UploadState::ClockSet){if(!clock_.command(now,command_,sizeof(command_))){fail(UploadFault::Clock);return;}}
    else if(state_==UploadState::ClockRead){clockSeen_=false;std::strcpy(command_,"AT+CCLK?\r");}
    else if(state_==UploadState::Open)std::snprintf(command_,sizeof(command_),"AT+QSSLOPEN=1,0,0,\"%s\",443,0\r",host_);
    else if(state_==UploadState::Prompt){
      chunkLength_=offset_<headerLength_?headerLength_-offset_:headerLength_+imageLength_-offset_;
      if(chunkLength_>512)chunkLength_=512;
      chunkSent_=0;
      std::snprintf(command_,sizeof(command_),"AT+QSSLSEND=0,%u\r",unsigned(chunkLength_));
    } else if(state_==UploadState::Read){readSeen_=false;std::strcpy(command_,"AT+QSSLRECV=0,128\r");}
    else if(state_==UploadState::Close)std::strcpy(command_,"AT+QSSLCLOSE=0,0\r");
    else {fail(UploadFault::Protocol);return;}
    if(!io_.sendCommand(command_,std::strlen(command_))){fail(UploadFault::Transport);return;}
    needCommand_=false;at_=now;
  }
  void consume(uint32_t now){
    if(!line_[0])return;
    if(pdpDeactivation(line_)){fail(UploadFault::PdpLost);return;}
    if(!std::strcmp(line_,"+QSSLURC: \"recv\",0"))return;
    if(!std::strcmp(line_,"+QSSLURC: \"closed\",0")){
      remoteClosed_=true;
      if(state_!=UploadState::Read&&state_!=UploadState::ReadTail&&state_!=UploadState::Close)fail(UploadFault::Transport);
      return;
    }
    if(!std::strcmp(line_,"ERROR")||!std::strcmp(line_,"SEND FAIL")||!std::strncmp(line_,"+CME ERROR:",11)){
      fail(clockPhase()?UploadFault::Clock:state_==UploadState::Configure||state_==UploadState::Open||state_==UploadState::OpenWait?UploadFault::Tls:UploadFault::Transport);return;
    }
    if(state_==UploadState::Configure&&step_==0&&!std::strcmp(line_,"ATE0"))return;
    if(needCommand_){fail(UploadFault::Protocol);return;}
    if(state_==UploadState::ClockMode){
      if(!clockSeen_ && (!std::strcmp(line_,"+CTZU: 0")||!std::strcmp(line_,"+CTZU: 1")||!std::strcmp(line_,"+CTZU: 3"))){clockMode_=uint8_t(line_[7]-'0');clockSeen_=true;return;}
      if(!std::strcmp(line_,"OK")&&clockSeen_){
        if(clockMode_==0)transition(UploadState::ClockSet,now);
        else if(modeReset_)fail(UploadFault::Clock);
        else transition(UploadState::ClockDisable,now);
        return;
      }
      fail(UploadFault::Clock);return;
    }
    if(state_==UploadState::ClockDisable&&!std::strcmp(line_,"OK")){modeReset_=true;transition(UploadState::ClockMode,now);return;}
    if(state_==UploadState::ClockSet&&!std::strcmp(line_,"OK")){transition(UploadState::ClockRead,now);return;}
    if(state_==UploadState::ClockRead){
      if(!clockSeen_ && clock_.matches(line_,now)){clockSeen_=true;return;}
      int64_t currentUtc=0;
      if(!std::strcmp(line_,"OK")&&clockSeen_&&clock_.estimate(now,currentUtc)){clockVerified_=true;transition(UploadState::Configure,now);return;}
      fail(UploadFault::Clock);return;
    }
    if(state_==UploadState::Configure&&!std::strcmp(line_,"OK")){
      if(step_==0){++step_;if(!caStore_.begin(caPem_,now)){fail(UploadFault::Certificate);return;}state_=UploadState::CaPrepare;needCommand_=false;return;}
      if(++step_==sizeof(config_)/sizeof(config_[0])+1)transition(UploadState::Open,now);else transition(UploadState::Configure,now);return;
    }
    if(state_==UploadState::Open&&!std::strcmp(line_,"OK")){state_=UploadState::OpenWait;return;}
    if(state_==UploadState::OpenWait){
      if(!std::strcmp(line_,"+QSSLOPEN: 0,0")){transition(UploadState::Prompt,now);return;}
      fail(UploadFault::Tls);return;
    }
    if(state_==UploadState::SendAck&&!std::strcmp(line_,"SEND OK")){
      offset_+=chunkLength_;
      if(offset_==headerLength_+imageLength_){
        eraseHeader();jpeg_=nullptr;
        if(!reply_.begin(id_,now)){fail(UploadFault::Response);return;}
        nextRead_=now-50;transition(UploadState::Read,now);
      }else transition(UploadState::Prompt,now);
      return;
    }
    if(state_==UploadState::Read&&!std::strncmp(line_,"+QSSLRECV: ",11)){
      const char *s=line_+11;unsigned length=0,digits=0;
      while(*s>='0'&&*s<='9'){if(++digits>3){fail(UploadFault::Protocol);return;}length=10*length+unsigned(*s++-'0');}
      if(!digits||*s||length>128||readSeen_){fail(UploadFault::Protocol);return;}
      readSeen_=true;payload_=length;state_=length?UploadState::Payload:UploadState::ReadTail;return;
    }
    if(state_==UploadState::ReadTail&&!std::strcmp(line_,"OK")&&readSeen_){
      if(reply_.bodyComplete())transition(UploadState::Close,now);
      else if(remoteClosed_)fail(UploadFault::Response);
      else {nextRead_=now;transition(UploadState::Read,now);}return;
    }
    if(state_==UploadState::Close&&!std::strcmp(line_,"OK")){
      if(!reply_.finish(now)){fail(UploadFault::Response);return;}
      state_=UploadState::Done;return;
    }
    fail(UploadFault::Protocol);
  }
  bool clockPhase()const{return state_>=UploadState::ClockMode&&state_<=UploadState::ClockRead;}
  ModemCaStore caStore_;const char *caPem_=nullptr;bool caVerified_=false;
  SessionUtcClock clock_;
  bool clockVerified_=false,clockSeen_=false,modeReset_=false;uint8_t clockMode_=255;
  ModemDataIo &io_;OcrSpeechReply &reply_;
  UploadState state_=UploadState::Idle;UploadFault fault_=UploadFault::None;
  const uint8_t *jpeg_=nullptr;size_t imageLength_=0,headerLength_=0,offset_=0,chunkLength_=0,chunkSent_=0,used_=0,payload_=0,step_=0;
  char host_[64]={},ca_[49]={},id_[33]={},header_[640]={},command_[97]={},line_[128]={};
  uint32_t started_=0,last_=0,at_=0,nextRead_=0;
  bool needCommand_=false,cr_=false,promptSpace_=false,remoteClosed_=false,readSeen_=false;
};
}
