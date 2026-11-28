#ifndef REHBER_V11_COMPACT_TARGET_NRFOCRTRANSFER_H
#define REHBER_V11_COMPACT_TARGET_NRFOCRTRANSFER_H
#include "NrfCellClient.h"
#include "OcrAudioResponse.h"
#include <cstdio>
namespace rehber_v11 {
struct NrfOcrEndpoint {const char *apn,*host,*token,*caPem;};
enum class NrfOcrState {Idle,Configure,Certificate,Open,Header,Image,Receive,Close,Stopping,Done,Fault};
enum class NrfOcrFault {None,Configuration,Image,Transport,Remote,Response,Timeout,Cancelled};
// UART transfer only. Caller establishes fresh UTC, stopped GNSS and exclusive
// radio ownership before begin, then powers radio off through its sequencer.
// JPEG/CA are borrowed until borrowsInputs() is false. Audio is never played
// here: the shared-rail application must first confirm radio power is off.
class NrfOcrTransfer {
 public:
  NrfOcrTransfer(NrfCellClient &client,rehber_v10::OcrAudioStorage &storage):client_(client),response_(storage){}
  ~NrfOcrTransfer(){cancel();eraseInputs();}
  NrfOcrTransfer(const NrfOcrTransfer&)=delete;
  NrfOcrTransfer& operator=(const NrfOcrTransfer&)=delete;
  bool begin(const NrfOcrEndpoint&e,uint64_t session,uint64_t utc,const char*id,const uint8_t*jpeg,size_t n,uint32_t now){
    if(state_!=NrfOcrState::Idle||client_.state()!=CellClientState::Idle)return false;
    size_t token=bounded(e.token,128),ca=bounded(e.caPem,RC_CA_MAX);
    if(token<32||token>128||!cell_pem(e.caPem,ca)||!validId(id))return fail(NrfOcrFault::Configuration);
    for(size_t i=0;i<token;i++)if(!alnum(e.token[i])&&!strchr("-._~+/=",e.token[i]))return fail(NrfOcrFault::Configuration);
    if(!jpeg||n<4||n>512u*1024u||jpeg[0]!=255||jpeg[1]!=216||jpeg[n-2]!=255||jpeg[n-1]!=217)return fail(NrfOcrFault::Image);
    // Validate strings before snprintf dereferences them.
    if(!cell_label(e.apn,bounded(e.apn,63),false)||!cell_label(e.host,bounded(e.host,63),true))return fail(NrfOcrFault::Configuration);
    int size=snprintf(header_,sizeof(header_),"POST /v1/read HTTP/1.1\r\nHost: %s\r\nAuthorization: Bearer %s\r\nContent-Type: image/jpeg\r\nContent-Length: %lu\r\nX-Request-Id: %s\r\nAccept: audio/mpeg\r\nAccept-Encoding: identity\r\nConnection: close\r\n\r\n",e.host,e.token,(unsigned long)n,id);
    if(size<=0||size>=int(sizeof(header_)))return fail(NrfOcrFault::Configuration);
    if(!client_.begin(session,e.apn,e.host,ca,utc))return fail(NrfOcrFault::Configuration);
    memcpy(id_,id,33);ca_=e.caPem;caBytes_=ca;image_=jpeg;imageBytes_=n;headerBytes_=size;
    offset_=0;started_=last_=now;state_=NrfOcrState::Configure;return true;
  }
  bool active()const{return state_!=NrfOcrState::Idle&&state_!=NrfOcrState::Done&&state_!=NrfOcrState::Fault;}
  bool borrowsInputs()const{return ca_||image_;}
  NrfOcrState state()const{return state_;}
  NrfOcrFault fault()const{return fault_;}
  uint16_t remoteStatus()const{return remote_;}
  const uint8_t* audio()const{return state_==NrfOcrState::Done?response_.audio():nullptr;}
  size_t audioBytes()const{return audio()?response_.audioBytes():0;}
  void cancel(){
    if(state_==NrfOcrState::Done){response_.cancel();state_=NrfOcrState::Fault;fault_=NrfOcrFault::Cancelled;}
    else if(active()&&state_!=NrfOcrState::Stopping)fail(NrfOcrFault::Cancelled);
  }
  void resetAfterPowerOff(){client_.resetAfterPowerOff();response_.cancel();response_.discardAudio();eraseInputs();state_=NrfOcrState::Idle;fault_=NrfOcrFault::None;remote_=0;}
  void poll(uint32_t now){
    if(!active())return;
    if(state_!=NrfOcrState::Stopping&&(uint32_t(now-last_)>200||uint32_t(now-started_)>=295000))fail(NrfOcrFault::Timeout);
    last_=now;client_.poll();
    if(client_.state()==CellClientState::Fault){fail(NrfOcrFault::Transport);return;}
    if(state_==NrfOcrState::Receive||state_==NrfOcrState::Close){response_.poll(now);if(!response_.receiving()){fail(NrfOcrFault::Response);return;}}
    const rc_frame *r=client_.response();if(!r)return;
    if(state_==NrfOcrState::Stopping){state_=NrfOcrState::Fault;return;}
    if(r->status>=RC_CONFIG_ERROR){remote_=r->status;fail(NrfOcrFault::Remote);return;}
    switch(state_){
    case NrfOcrState::Configure:case NrfOcrState::Certificate:
      if(offset_<caBytes_){
        uint8_t chunk[RC_PAYLOAD];size_t n=caBytes_-offset_;if(n>RC_PAYLOAD-2)n=RC_PAYLOAD-2;
        rc_p16(chunk,uint16_t(offset_));memcpy(chunk+2,ca_+offset_,n);offset_+=n;
        issue(NrfOcrState::Certificate,RC_CA,chunk,n+2);rc_erase(chunk,sizeof(chunk));
      }else{ca_=nullptr;offset_=0;issue(NrfOcrState::Open,RC_OPEN);}
      break;
    case NrfOcrState::Open:issue(NrfOcrState::Header,RC_SEND,reinterpret_cast<const uint8_t*>(header_),headerBytes_);break;
    case NrfOcrState::Header:rc_erase(header_,sizeof(header_));sendImage();break;
    case NrfOcrState::Image:
      if(offset_<imageBytes_)sendImage();
      else{image_=nullptr;if(!response_.begin(id_,now)){fail(NrfOcrFault::Response);break;}issue(NrfOcrState::Receive,RC_RECV);}
      break;
    case NrfOcrState::Receive:
      if(r->status==RC_EOF){if(!response_.bodyComplete()){fail(NrfOcrFault::Response);break;}issue(NrfOcrState::Close,RC_CLOSE);break;}
      if(r->status==RC_AGAIN){if(uint32_t(now-retryAt_)<50)break;retryAt_=now;issue(NrfOcrState::Receive,RC_RECV);break;}
      for(size_t offset=0;offset<r->length;){size_t n=r->length-offset;if(n>128)n=128;
        if(!response_.feed(r->data+offset,n,now)){fail(NrfOcrFault::Response);break;}offset+=n;}
      if(state_!=NrfOcrState::Receive)break;
      // A close acknowledgment after the entire fixed-length body is also a
      // valid boundary. No indefinite wait for a server's TCP close is needed.
      issue(response_.bodyComplete()?NrfOcrState::Close:NrfOcrState::Receive,response_.bodyComplete()?RC_CLOSE:RC_RECV);break;
    case NrfOcrState::Close:
      if(!response_.finish(now)){fail(NrfOcrFault::Response);break;}
      eraseInputs();state_=NrfOcrState::Done;break;
    default:fail(NrfOcrFault::Transport);break;
    }
  }
 private:
  static size_t bounded(const char*s,size_t max){if(!s)return 0;size_t n=0;while(n<=max&&s[n])n++;return n;}
  static bool alnum(char c){return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9');}
  static bool validId(const char*s){if(bounded(s,32)!=32)return false;for(size_t i=0;i<32;i++)if(!((s[i]>='a'&&s[i]<='f')||(s[i]>='0'&&s[i]<='9')))return false;return true;}
  void eraseInputs(){ca_=nullptr;image_=nullptr;rc_erase(header_,sizeof(header_));rc_erase(id_,sizeof(id_));}
  bool fail(NrfOcrFault why){
    if(fault_==NrfOcrFault::None)fault_=why;
    response_.cancel();response_.discardAudio();eraseInputs();
    if(state_==NrfOcrState::Stopping){state_=NrfOcrState::Fault;return false;}
    state_=client_.abort()?NrfOcrState::Stopping:NrfOcrState::Fault;return false;
  }
  void issue(NrfOcrState next,uint8_t op,const uint8_t*data=nullptr,size_t n=0){
    if(!client_.request(op,data,n)){fail(NrfOcrFault::Transport);return;}state_=next;
  }
  void sendImage(){size_t n=imageBytes_-offset_;if(n>RC_PAYLOAD)n=RC_PAYLOAD;const uint8_t*p=image_+offset_;offset_+=n;issue(NrfOcrState::Image,RC_SEND,p,n);}
  NrfCellClient &client_;rehber_v10::OcrAudioResponse response_;
  NrfOcrState state_=NrfOcrState::Idle;NrfOcrFault fault_=NrfOcrFault::None;uint16_t remote_=0;
  const char*ca_=nullptr;const uint8_t*image_=nullptr;char header_[640]{},id_[33]{};
  size_t caBytes_=0,imageBytes_=0,headerBytes_=0,offset_=0;uint32_t started_=0,last_=0,retryAt_=0;
};
}

#endif // REHBER_V11_COMPACT_TARGET_NRFOCRTRANSFER_H
