#pragma once
#include "OcrAudioResponse.h"
#include "Mp3Speech.h"
namespace rehber_v10 {
enum class OcrReplyState { Idle, Receiving, Playing, Done, Fault };
enum class OcrReplyFault { None, Response, Playback, Cancelled };
// Owns response-buffer lifetime; the MP3 player must have exclusive audio access.
class OcrSpeechReply {
 public:
  OcrSpeechReply(OcrAudioStorage &storage,Mp3Speech &player):response_(storage),player_(player) {}
  ~OcrSpeechReply() { stop(); }
  OcrSpeechReply(const OcrSpeechReply &)=delete;
  OcrSpeechReply &operator=(const OcrSpeechReply &)=delete;
  bool begin(const char *id,uint32_t now) {
    if(active()||player_.active())return false;
    fault_=OcrReplyFault::None;
    if(!response_.begin(id,now)){state_=OcrReplyState::Fault;fault_=OcrReplyFault::Response;return false;}
    state_=OcrReplyState::Receiving;return true;
  }
  bool feed(const uint8_t *bytes,size_t length,uint32_t now) {
    if(state_!=OcrReplyState::Receiving)return false;
    if(!response_.feed(bytes,length,now)){fail(OcrReplyFault::Response);return false;}return true;
  }
  bool finish(uint32_t now) {
    if(state_!=OcrReplyState::Receiving)return false;
    if(!response_.finish(now)){fail(OcrReplyFault::Response);return false;}
    if(!player_.start(response_.audio(),response_.audioBytes(),now)){fail(OcrReplyFault::Playback);return false;}
    state_=OcrReplyState::Playing;return true;
  }
  void poll(uint32_t now,bool inhibited) {
    if(!active())return;
    if(inhibited){stop();return;}
    if(state_==OcrReplyState::Receiving) {
      response_.poll(now);if(response_.state()==OcrResponseState::Fault)fail(OcrReplyFault::Response);
    } else {
      player_.poll(now,false);
      if(!player_.active()) {
        if(player_.state()==Mp3SpeechState::Done){response_.discardAudio();state_=OcrReplyState::Done;}
        else fail(OcrReplyFault::Playback);
      }
    }
  }
  void stop() { if(active()) { player_.stop();response_.cancel();fail(OcrReplyFault::Cancelled); } }
  bool active() const { return state_==OcrReplyState::Receiving || state_==OcrReplyState::Playing; }
  bool receiving() const { return state_==OcrReplyState::Receiving; }
  bool bodyComplete()const{return receiving()&&response_.bodyComplete();}
  OcrReplyState state() const { return state_; }
  OcrReplyFault fault() const { return fault_; }
  OcrResponseFault responseFault() const { return response_.fault(); }
 private:
  void fail(OcrReplyFault why) {
    player_.stop(); // Stop all borrowed-buffer access BEFORE releasing storage.
    response_.discardAudio();state_=OcrReplyState::Fault;fault_=why;
  }
  OcrAudioResponse response_;Mp3Speech &player_;
  OcrReplyState state_=OcrReplyState::Idle;OcrReplyFault fault_=OcrReplyFault::None;
};
}
