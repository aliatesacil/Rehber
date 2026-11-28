#pragma once
#include "ModemNetwork.h"
#include <cstdio>
#include <cstring>
namespace rehber_v10 {
enum class CaState { Idle, List, Open, Read, Payload, Tail, Close, Confirm, Delete, Upload, Writing, UploadTail, Done, Fault };
// Sole UART owner after ATE0. Borrowed PEM must remain immutable until finished.
// Fault/cancel requires caller to power off modem: do not send AT in unknown
// binary mode or reuse a potentially open file handle on the same modem boot.
class ModemCaStore {
 public:
  static constexpr const char *filename="UFS:rhbca.pem";
  explicit ModemCaStore(ModemDataIo &io):io_(io){}
  static size_t pemSize(const char *p){
    if(!p)return 0;
    size_t n=0;while(n<=4096&&p[n])++n;
    constexpr const char *begin="-----BEGIN CERTIFICATE-----\n",*end="-----END CERTIFICATE-----\n";
    const size_t head=std::strlen(begin),tail=std::strlen(end);
    if(n<128||n>4096||std::strncmp(p,begin,head)||std::strcmp(p+n-tail,end))return 0;
    size_t count=0,line=0,pad=0;
    for(size_t i=head;i<n-tail;++i){const char c=p[i];
      if(c=='\n'){if(!line||line>64)return 0;line=0;continue;}
      if(c=='='){if(++pad>2)return 0;}
      else if(pad||!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='+'||c=='/'))return 0;
      ++count;++line;
    }
    // Envelope/base64 syntax only. X.509 trust/CA suitability is a deployment
    // requirement; modem TLS must still parse and verify the server chain.
    return !line&&count>=64&&count%4==0?n:0;
  }
  bool begin(const char *pem,uint32_t now){
    if(active())return false;
    length_=pemSize(pem);if(!length_){state_=CaState::Fault;return false;}
    pem_=pem;offset_=used_=remaining_=0;cr_=seen_=rewritten_=mismatch_=false;
    started_=last_=now;transition(CaState::List,now);return true;
  }
  bool active()const{return state_!=CaState::Idle&&state_!=CaState::Done&&state_!=CaState::Fault;}
  bool verified()const{return state_==CaState::Done;}
  bool rewritten()const{return rewritten_;}
  CaState state()const{return state_;}
  void cancel(){if(active())fail();}
  void poll(uint32_t now,bool allowed){
    if(!active())return;
    if(!allowed||uint32_t(now-last_)>100||uint32_t(now-started_)>=60000||uint32_t(now-at_)>=6000){fail();return;}
    last_=now;
    uint8_t bytes[128];const int n=io_.read(bytes,sizeof(bytes));
    if(n<0||n>int(sizeof(bytes))){fail();return;}
    for(int i=0;i<n&&state_!=CaState::Fault;++i){const uint8_t b=bytes[i];
      if(state_==CaState::Payload){
        if(offset_>=length_||b!=uint8_t(pem_[offset_]))mismatch_=true;
        ++offset_;if(!--remaining_)state_=CaState::Tail;continue;
      }
      if(b=='\r'){if(cr_){fail();return;}cr_=true;continue;}
      if(b=='\n'){if(!cr_){fail();return;}cr_=false;line_[used_]=0;consume(now);used_=0;continue;}
      if(cr_||b<32||b>126||used_>=sizeof(line_)-1){fail();return;}
      line_[used_++]=char(b);
    }
    if(state_==CaState::Done&&(used_||cr_)){fail();return;}
    if(!active())return;
    if(state_==CaState::Writing){
      size_t count=length_-offset_;if(count>96)count=96;
      const int sent=io_.writeData(reinterpret_cast<const uint8_t*>(pem_)+offset_,count);
      if(sent<0||sent>int(count)){fail();return;}
      offset_+=size_t(sent);
      if(offset_==length_){state_=CaState::UploadTail;seen_=false;at_=now;}
      return;
    }
    if(n||used_||cr_||!needCommand_)return;
    issue(now);
  }
 private:
  static bool decimal(const char *p,uint32_t &v){
    if(!*p)return false;
    v=0;
    for(;*p;++p){if(*p<'0'||*p>'9'||v>(UINT32_MAX-uint32_t(*p-'0'))/10)return false;v=v*10+uint32_t(*p-'0');}
    return true;
  }
  void fail(){state_=CaState::Fault;needCommand_=false;pem_=nullptr;}
  void transition(CaState next,uint32_t now){state_=next;needCommand_=true;seen_=false;at_=now;}
  void repair(uint32_t now,bool exists){if(rewritten_){fail();return;}transition(exists?CaState::Delete:CaState::Upload,now);}
  void issue(uint32_t now){
    char cmd[80]={};
    switch(state_){
      case CaState::List:case CaState::Confirm:std::snprintf(cmd,sizeof(cmd),"AT+QFLST=\"%s\"\r",filename);break;
      case CaState::Open:std::snprintf(cmd,sizeof(cmd),"AT+QFOPEN=\"%s\",2\r",filename);break;
      case CaState::Read:requested_=length_-offset_;if(requested_>128)requested_=128;std::snprintf(cmd,sizeof(cmd),"AT+QFREAD=%lu,%u\r",static_cast<unsigned long>(handle_),unsigned(requested_));break;
      case CaState::Close:std::snprintf(cmd,sizeof(cmd),"AT+QFCLOSE=%lu\r",static_cast<unsigned long>(handle_));break;
      case CaState::Delete:std::snprintf(cmd,sizeof(cmd),"AT+QFDEL=\"%s\"\r",filename);break;
      case CaState::Upload:std::snprintf(cmd,sizeof(cmd),"AT+QFUPL=\"%s\",%u,5,0\r",filename,unsigned(length_));break;
      default:fail();return;
    }
    if(!io_.sendCommand(cmd,std::strlen(cmd))){fail();return;}
    needCommand_=false;at_=now;
  }
  bool uploadResult()const{
    char prefix[32];std::snprintf(prefix,sizeof(prefix),"+QFUPL: %u,",unsigned(length_));
    const size_t n=std::strlen(prefix);if(std::strncmp(line_,prefix,n))return false;
    unsigned sum=0,digits=0;
    for(const char *p=line_+n;*p;++p){unsigned d;
      if(*p>='0'&&*p<='9')d=unsigned(*p-'0');else if(*p>='a'&&*p<='f')d=unsigned(*p-'a'+10);else if(*p>='A'&&*p<='F')d=unsigned(*p-'A'+10);else return false;
      if(++digits>4)return false;
      sum=sum*16+d;
    }
    unsigned expected=0;for(size_t i=0;i<length_;++i)expected^=unsigned(uint8_t(pem_[i]))<<(i%2?0:8);
    return digits&&sum==expected;
  }
  void consume(uint32_t now){
    if(!line_[0])return;
    if(needCommand_){fail();return;}
    if(state_==CaState::List&&!seen_&&!std::strcmp(line_,"+CME ERROR: 405")){repair(now,false);return;}
    if(!std::strcmp(line_,"ERROR")||!std::strncmp(line_,"+CME ERROR:",11)||pdpDeactivation(line_)){fail();return;}
    uint32_t value=0;
    if(state_==CaState::List||state_==CaState::Confirm){
      constexpr const char *prefix="+QFLST: \"UFS:rhbca.pem\",";
      if(!seen_&&!std::strncmp(line_,prefix,std::strlen(prefix))&&decimal(line_+std::strlen(prefix),value)){fileSize_=value;seen_=true;return;}
      if(!std::strcmp(line_,"OK")){
        if(state_==CaState::Confirm){if(seen_&&fileSize_==length_&&!mismatch_){state_=CaState::Done;pem_=nullptr;}else fail();}
        else if(!seen_)repair(now,false);
        else if(fileSize_!=length_)repair(now,true);
        else {offset_=0;mismatch_=false;transition(CaState::Open,now);}
        return;
      }
    }else if(state_==CaState::Open){
      if(!seen_&&!std::strncmp(line_,"+QFOPEN: ",9)&&decimal(line_+9,value)){handle_=value;seen_=true;return;}
      if(seen_&&!std::strcmp(line_,"OK")){transition(CaState::Read,now);return;}
    }else if(state_==CaState::Read){
      if(!std::strncmp(line_,"CONNECT ",8)&&decimal(line_+8,value)&&value==requested_){remaining_=value;state_=CaState::Payload;return;}
    }else if(state_==CaState::Tail&&!std::strcmp(line_,"OK")){
      transition(offset_==length_||mismatch_?CaState::Close:CaState::Read,now);return;
    }else if(state_==CaState::Close&&!std::strcmp(line_,"OK")){
      if(mismatch_)repair(now,true);else transition(CaState::Confirm,now);return;
    }else if(state_==CaState::Delete&&!std::strcmp(line_,"OK")){transition(CaState::Upload,now);return;}
    else if(state_==CaState::Upload&&!std::strcmp(line_,"CONNECT")){
      rewritten_=true;offset_=0;state_=CaState::Writing;at_=now;return;
    }else if(state_==CaState::UploadTail){
      if(!seen_&&uploadResult()){seen_=true;return;}
      if(seen_&&!std::strcmp(line_,"OK")){transition(CaState::List,now);return;}
    }
    fail();
  }
  ModemDataIo &io_;const char *pem_=nullptr;CaState state_=CaState::Idle;
  size_t length_=0,offset_=0,used_=0,remaining_=0,requested_=0;
  uint32_t started_=0,last_=0,at_=0,handle_=0,fileSize_=0;
  bool cr_=false,needCommand_=false,seen_=false,rewritten_=false,mismatch_=false;
  char line_[96]={};
};
}
