#pragma once
#include "AudioSpeech.h"
namespace rehber_v10 {
// Service contract: untagged MPEG2 Layer III, 32 kbit/s, 16 kHz, mono.
// Do not resynchronize past garbage or silently accept a changed audio format.
inline size_t speechMp3FrameBytes(const uint8_t *p,size_t left) {
  if (!p || left<4 || p[0]!=0xff || p[1]!=0xf3 ||
      (p[2]&0xfc)!=0x48 || (p[3]&0xc0)!=0xc0 || (p[3]&3)==2) return 0;
  const size_t bytes=144+((p[2]>>1)&1);
  return bytes<=left?bytes:0;
}
struct SpeechMp3Decoder {
  virtual ~SpeechMp3Decoder()=default;
  virtual bool begin()=0;
  // A complete, validated frame; output storage has room for 2304 samples.
  virtual bool decode(const uint8_t *frame,size_t bytes,int16_t *pcm,size_t &samples)=0;
  virtual void end()=0;
};
enum class Mp3SpeechState { Idle, Validating, Playing, Draining, Done, Fault };
enum class Mp3SpeechFault { None, Input, Format, Duration, Decoder, Audio, Timeout, Cancelled };
class Mp3Speech {
 public:
  Mp3Speech(AudioSpeech &speech,SpeechMp3Decoder &decoder):speech_(speech),decoder_(decoder) {}
  // Borrow a COMPLETE authenticated response, maximum256000 bytes. Caller must
  // retain it unchanged until active()==false; no compressed input is copied here.
  bool start(const uint8_t *data,size_t bytes,uint32_t now) {
    if (active()) return false;
    if (!data || bytes<144 || bytes>256000) { state_=Mp3SpeechState::Fault;fault_=Mp3SpeechFault::Input;return false; }
    data_=data;size_=bytes;offset_=0;frames_=0;pcmAt_=pcmCount_=0;
    started_=now;audioStarted_=false;fault_=Mp3SpeechFault::None;state_=Mp3SpeechState::Validating;return true;
  }
  void poll(uint32_t now,bool inhibited) {
    if (!active()) return;
    if (inhibited) { fail(Mp3SpeechFault::Cancelled);return; }
    if (uint32_t(now-started_)>=65000 ||
        (state_==Mp3SpeechState::Validating && uint32_t(now-started_)>=3000)) {
      fail(Mp3SpeechFault::Timeout);return;
    }
    if (state_==Mp3SpeechState::Validating) {
      const size_t bytes=speechMp3FrameBytes(data_+offset_,size_-offset_);
      if (!bytes) { fail(Mp3SpeechFault::Format);return; }
      offset_+=bytes;
      // Up to60 seconds of source speech plus encoder delay/padding, bounded61s.
      if (++frames_>1694) { fail(Mp3SpeechFault::Duration);return; }
      if (offset_==size_) {
        if (!decoder_.begin()) { fail(Mp3SpeechFault::Decoder);return; }
        speech_.setVolume(50);
        if (!speech_.start(now)) { fail(Mp3SpeechFault::Audio);return; }
        audioStarted_=true;offset_=0;state_=Mp3SpeechState::Playing;
      }
      return; // One header per poll; STOP remains serviceable before playback.
    }
    speech_.poll(now);
    if (speech_.state()==AudioState::Fault) { fail(Mp3SpeechFault::Audio);return; }
    if (state_==Mp3SpeechState::Draining) {
      if (uint32_t(now-drainAt_)>=40) {
        const bool ok=speech_.stop();audioStarted_=false;decoder_.end();releaseInput();
        state_=ok?Mp3SpeechState::Done:Mp3SpeechState::Fault;
        fault_=ok?Mp3SpeechFault::None:Mp3SpeechFault::Audio;
      }
      return;
    }
    if (speech_.state()!=AudioState::Ready) return;
    if (pcmAt_==pcmCount_) {
      const size_t bytes=speechMp3FrameBytes(data_+offset_,size_-offset_);
      if (!bytes) { fail(Mp3SpeechFault::Format);return; }
      pcmCount_=0;
      if (!decoder_.decode(data_+offset_,bytes,pcm_,pcmCount_) || pcmCount_!=576) {
        fail(Mp3SpeechFault::Decoder);return;
      }
      offset_+=bytes;pcmAt_=0;
      return; // At most one decode OR one128-frame output write per poll.
    }
    pcmAt_+=speech_.writeMono(pcm_+pcmAt_,pcmCount_-pcmAt_,now);
    if (speech_.state()==AudioState::Fault) { fail(Mp3SpeechFault::Audio);return; }
    if (pcmAt_==pcmCount_ && offset_==size_) { state_=Mp3SpeechState::Draining;drainAt_=now; }
  }
  void stop() { if(active()) fail(Mp3SpeechFault::Cancelled); }
  bool active() const { return state_==Mp3SpeechState::Validating || state_==Mp3SpeechState::Playing || state_==Mp3SpeechState::Draining; }
  Mp3SpeechState state() const { return state_; }
  Mp3SpeechFault fault() const { return fault_; }
 private:
  void releaseInput() { data_=nullptr;size_=offset_=pcmAt_=pcmCount_=0; }
  void fail(Mp3SpeechFault fault) {
    // AudioSpeech already muted on its own fault; keep that original diagnostic.
    if (audioStarted_ && speech_.state()!=AudioState::Fault && !speech_.stop()) fault=Mp3SpeechFault::Audio;
    audioStarted_=false;decoder_.end();releaseInput();state_=Mp3SpeechState::Fault;fault_=fault;
  }
  AudioSpeech &speech_; SpeechMp3Decoder &decoder_;
  const uint8_t *data_=nullptr;
  size_t size_=0,offset_=0,frames_=0,pcmAt_=0,pcmCount_=0;
  int16_t pcm_[2304]{}; // Helix's absolute stereo/MPEG1 maximum, not trusted header size.
  uint32_t started_=0,drainAt_=0;
  bool audioStarted_=false;
  Mp3SpeechState state_=Mp3SpeechState::Idle;
  Mp3SpeechFault fault_=Mp3SpeechFault::None;
};
}
