#pragma once
#include <cstring>
#include <mp3dec.h>
#include "Mp3Speech.h"
namespace rehber_v10 {
// Arduino-ESP32 3.3.2 provides chmorgan/esp-libhelix-mp3 1.0.3.
class HelixSpeechDecoder final : public SpeechMp3Decoder {
 public:
  bool begin() override { end();decoder_=MP3InitDecoder();return decoder_!=nullptr; }
  bool decode(const uint8_t *frame,size_t bytes,int16_t *pcm,size_t &samples) override {
    samples=0;
    if (!decoder_ || !pcm || bytes<144 || bytes>145 || speechMp3FrameBytes(frame,bytes)!=bytes) return false;
    // Helix's API uses a mutable input cursor. Bound it to exactly one checked
    // frame and include four zero guard bytes for word-oriented bit readers.
    unsigned char bounded[149]{};
    std::memcpy(bounded,frame,bytes);
    MP3FrameInfo info{};
    if (MP3GetNextFrameInfo(decoder_,&info,bounded)!=ERR_MP3_NONE || !format(info)) return false;
    unsigned char *cursor=bounded;int left=static_cast<int>(bytes);
    if (MP3Decode(decoder_,&cursor,&left,pcm,0)!=ERR_MP3_NONE || left!=0 || cursor!=bounded+bytes) return false;
    MP3GetLastFrameInfo(decoder_,&info);
    if (!format(info)) return false;
    samples=576;return true;
  }
  void end() override { if(decoder_) { MP3FreeDecoder(decoder_);decoder_=nullptr; } }
 private:
  static bool format(const MP3FrameInfo &i) {
    return i.layer==3 && i.version==MPEG2 && i.bitrate==32000 && i.nChans==1 &&
           i.samprate==16000 && i.bitsPerSample==16 && i.outputSamps==576;
  }
  HMP3Decoder decoder_=nullptr;
};
}
