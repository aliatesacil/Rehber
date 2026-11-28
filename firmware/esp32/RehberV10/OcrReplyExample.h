#pragma once
#include <cstdio>
#include "OcrSpeechReply.h"
namespace rehber_v10 {
// Local synthetic HTTP response only; does not exercise TLS, modem or OCR.
class OcrReplyExample {
 public:
  OcrReplyExample(OcrSpeechReply &reply,const uint8_t *audio,size_t bytes):reply_(reply),audio_(audio),bytes_(bytes) {}
  bool start(uint32_t now) {
    if(reply_.active())return false;
    const int n=std::snprintf(header_,sizeof(header_),
      "HTTP/1.1 200 OK\r\nContent-Length: %u\r\nContent-Type: audio/mpeg\r\n"
      "X-Audio-Format: mp3_16000_mono\r\nX-Request-Id: %s\r\nConnection: close\r\n\r\n",
      unsigned(bytes_),"01010101010101010101010101010101");
    if(n<=0||size_t(n)>=sizeof(header_)||!reply_.begin("01010101010101010101010101010101",now))return false;
    headerBytes_=size_t(n);headerOffset_=bodyOffset_=0;feeding_=true;return true;
  }
  void poll(uint32_t now) {
    if(!feeding_)return;
    if(!reply_.receiving()){feeding_=false;return;}
    if(headerOffset_<headerBytes_) {
      const size_t n=limited(headerBytes_-headerOffset_);
      if(!reply_.feed(reinterpret_cast<const uint8_t*>(header_)+headerOffset_,n,now))feeding_=false;
      headerOffset_+=n;
    } else if(bodyOffset_<bytes_) {
      const size_t n=limited(bytes_-bodyOffset_);
      if(!reply_.feed(audio_+bodyOffset_,n,now))feeding_=false;
      bodyOffset_+=n;
    } else { reply_.finish(now);feeding_=false; }
  }
 private:
  static size_t limited(size_t n){return n>128?128:n;}
  OcrSpeechReply &reply_;const uint8_t *audio_;size_t bytes_;
  char header_[256]{};size_t headerBytes_=0,headerOffset_=0,bodyOffset_=0;bool feeding_=false;
};
}
