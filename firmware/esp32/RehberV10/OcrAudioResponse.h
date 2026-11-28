#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace rehber_v10 {
struct OcrAudioStorage {
  virtual ~OcrAudioStorage()=default;
  virtual bool reserve(size_t length)=0;
  virtual bool append(const uint8_t *data,size_t length)=0;
  virtual const uint8_t *data() const=0;
  virtual size_t size() const=0;
  virtual void clear()=0;
};
enum class OcrResponseState { Idle, Headers, Body, AwaitEof, Ready, Fault };
enum class OcrResponseFault { None, RequestId, Input, Syntax, Status, Headers, Length, Format, Mismatch, Storage, Timeout, Truncated, Excess, Cancelled };
// A deliberately narrow HTTP/1.x response reader for service/app.py. It does NOT
// establish TLS or authenticate a peer. A transport must do that before feeding
// bytes and request Connection: close. finish() requires genuine EOF, or a
// transport-acknowledged local close after bodyComplete(). An empty read is
// neither. The fixed Content-Length frames the single, non-reused response.
class OcrAudioResponse {
 public:
  explicit OcrAudioResponse(OcrAudioStorage &storage):storage_(storage) {}
  bool begin(const char *requestId,uint32_t now) {
    if (receiving()) return false;
    storage_.clear();state_=OcrResponseState::Idle;fault_=OcrResponseFault::None;
    if (!requestId) return fail(OcrResponseFault::RequestId);
    for(size_t i=0;i<32;++i) {
      const char c=requestId[i];
      if (!((c>='0'&&c<='9')||(c>='a'&&c<='f'))) return fail(OcrResponseFault::RequestId);
      id_[i]=c;
    }
    if(requestId[32]) return fail(OcrResponseFault::RequestId);
    id_[32]=0;used_=headerBytes_=fields_=length_=received_=0;seen_=0;statusSeen_=cr_=firstByte_=false;
    started_=last_=now;state_=OcrResponseState::Headers;return true;
  }
  bool feed(const uint8_t *data,size_t count,uint32_t now) {
    poll(now);
    if(!receiving()) return false;
    if(count>128 || (!data&&count)) return fail(OcrResponseFault::Input);
    for(size_t i=0;i<count;++i) {
      if(state_==OcrResponseState::AwaitEof) return fail(OcrResponseFault::Excess);
      if(state_==OcrResponseState::Body) {
        const size_t bytes=count-i;
        if(bytes>length_-received_) return fail(OcrResponseFault::Excess);
        if(!storage_.append(data+i,bytes)) return fail(OcrResponseFault::Storage);
        received_+=bytes;last_=now;
        if(received_==length_) state_=OcrResponseState::AwaitEof;
        return true;
      }
      if(++headerBytes_>8192) return fail(OcrResponseFault::Headers);
      const uint8_t b=data[i];firstByte_=true;last_=now;
      if(cr_) {
        if(b!='\n') return fail(OcrResponseFault::Syntax);
        cr_=false;line_[used_]=0;
        if(!line()) return false;
        used_=0;
      } else if(b=='\r') cr_=true;
      else {
        if(b=='\n'||(b<32&&b!='\t')||b>126||used_>=sizeof(line_)-1) return fail(OcrResponseFault::Syntax);
        line_[used_++]=char(b);
      }
    }
    return true;
  }
  bool finish(uint32_t now) {
    poll(now);
    if(state_==OcrResponseState::Fault) return false;
    if(state_!=OcrResponseState::AwaitEof || received_!=length_ || storage_.size()!=length_)
      return fail(OcrResponseFault::Truncated);
    state_=OcrResponseState::Ready;return true;
  }
  bool bodyComplete()const{return state_==OcrResponseState::AwaitEof;}
  void poll(uint32_t now) {
    if(!receiving()) return;
    if(uint32_t(now-started_)>=120000 ||
       (state_==OcrResponseState::Headers && (uint32_t(now-started_)>=60000 || (firstByte_&&uint32_t(now-last_)>=10000))) ||
       (state_!=OcrResponseState::Headers && uint32_t(now-last_)>=15000)) fail(OcrResponseFault::Timeout);
  }
  void cancel() { if(receiving() || state_==OcrResponseState::Ready) fail(OcrResponseFault::Cancelled); }
  void discardAudio() { storage_.clear(); }
  bool receiving() const { return state_==OcrResponseState::Headers || state_==OcrResponseState::Body || state_==OcrResponseState::AwaitEof; }
  const uint8_t *audio() const { return state_==OcrResponseState::Ready&&storage_.size()==length_?storage_.data():nullptr; }
  size_t audioBytes() const { return audio()?length_:0; }
  OcrResponseState state() const { return state_; }
  OcrResponseFault fault() const { return fault_; }
 private:
  static char lower(char c) { return c>='A'&&c<='Z'?char(c+('a'-'A')):c; }
  static bool equal(const char *a,const char *b) {
    while(*a&&*b) { if(lower(*a++)!=lower(*b++)) return false; }return *a==*b;
  }
  static bool token(char c) {
    return (c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||std::strchr("!#$%&'*+-.^_`|~",c);
  }
  bool fail(OcrResponseFault fault) { storage_.clear();state_=OcrResponseState::Fault;fault_=fault;return false; }
  bool line() {
    if(!statusSeen_) {
      if(used_<12 || (std::strncmp(line_,"HTTP/1.1 ",9)&&std::strncmp(line_,"HTTP/1.0 ",9)) ||
         std::strncmp(line_+9,"200",3) || (used_>12&&line_[12]!=' ')) return fail(OcrResponseFault::Status);
      statusSeen_=true;return true;
    }
    if(!used_) {
      if((seen_&15)!=15) return fail(OcrResponseFault::Headers);
      if(!storage_.reserve(length_)) return fail(OcrResponseFault::Storage);
      state_=OcrResponseState::Body;return true;
    }
    if(++fields_>32 || line_[0]==' ' || line_[0]=='\t') return fail(OcrResponseFault::Headers);
    char *colon=std::strchr(line_,':');
    if(!colon||colon==line_) return fail(OcrResponseFault::Syntax);
    for(char *p=line_;p<colon;++p) if(!token(*p)) return fail(OcrResponseFault::Syntax);
    *colon=0;char *value=colon+1;
    while(*value==' '||*value=='\t') ++value;
    char *end=line_+used_;while(end>value&&(end[-1]==' '||end[-1]=='\t')) *--end=0;
    unsigned bit=equal(line_,"Content-Length")?1:equal(line_,"Content-Type")?2:
                 equal(line_,"X-Audio-Format")?4:equal(line_,"X-Request-Id")?8:equal(line_,"Content-Encoding")?16:0;
    if(equal(line_,"Transfer-Encoding")) return fail(OcrResponseFault::Format);
    if(bit&&(seen_&bit)) return fail(OcrResponseFault::Headers);
    seen_|=bit;
    if(bit==1) {
      size_t n=0;if(!*value) return fail(OcrResponseFault::Length);
      for(char *p=value;*p;++p) {
        if(*p<'0'||*p>'9'||n>256000/10) return fail(OcrResponseFault::Length);
        n=n*10+size_t(*p-'0');if(n>256000) return fail(OcrResponseFault::Length);
      }
      if(n<144) return fail(OcrResponseFault::Length);
      length_=n;
    } else if(bit==2&&!equal(value,"audio/mpeg")) return fail(OcrResponseFault::Format);
    else if(bit==4&&std::strcmp(value,"mp3_16000_mono")) return fail(OcrResponseFault::Format);
    else if(bit==8&&std::strcmp(value,id_)) return fail(OcrResponseFault::Mismatch);
    else if(bit==16&&!equal(value,"identity")) return fail(OcrResponseFault::Format);
    return true;
  }
  OcrAudioStorage &storage_;
  OcrResponseState state_=OcrResponseState::Idle;OcrResponseFault fault_=OcrResponseFault::None;
  char id_[33]{},line_[512]{};
  size_t used_=0,headerBytes_=0,fields_=0,length_=0,received_=0;
  unsigned seen_=0;bool statusSeen_=false,cr_=false,firstByte_=false;
  uint32_t started_=0,last_=0;
};
}
