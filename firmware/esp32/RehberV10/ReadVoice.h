#pragma once
#include "ReadNotice.h"
#include "Mp3Speech.h"
namespace rehber_v10 {
struct ReadClip {const uint8_t *data;size_t bytes;};
using ReadClips=ReadClip (*)(ReadNotice);
enum class ReadVoiceState { Idle, Pending, Speaking, Done, Dropped, Fault, Cancelled };
// One offline notice, never a queue. Caller exclusively arbitrates shared MP3,
// I2S and amplifier; resourcesIdle must stay true throughout playback.
class ReadVoice {
 public:
  ReadVoice(Mp3Speech &player,ReadClips clips):player_(player),clips_(clips){}
  ~ReadVoice(){stop();}
  ReadVoice(const ReadVoice &)=delete;
  ReadVoice &operator=(const ReadVoice &)=delete;
  bool request(ReadNotice notice,uint32_t now){
    if(busy()||notice<=ReadNotice::None||notice>=ReadNotice::Count)return false;
    notice_=notice;state_=ReadVoiceState::Pending;at_=last_=now;return true;
  }
  bool busy()const{return state_==ReadVoiceState::Pending||state_==ReadVoiceState::Speaking;}
  bool speaking()const{return state_==ReadVoiceState::Speaking;}
  ReadVoiceState state()const{return state_;}
  ReadNotice notice()const{return notice_;}
  void stop(){if(speaking())player_.stop();if(busy())state_=ReadVoiceState::Cancelled;}
  void poll(uint32_t now,bool resourcesIdle,bool inhibited){
    if(!busy())return;
    if(inhibited||uint32_t(now-last_)>100){stop();return;}last_=now;
    if(state_==ReadVoiceState::Pending){
      if(uint32_t(now-at_)>=30000){state_=ReadVoiceState::Dropped;return;}
      // Do not interrupt another MP3 owner even if the board gate is wrong.
      if(!resourcesIdle||player_.active())return;
      const ReadClip clip=clips_?clips_(notice_):ReadClip{nullptr,0};
      if(!clip.data||clip.bytes>32000||!player_.start(clip.data,clip.bytes,now)){state_=ReadVoiceState::Fault;return;}
      state_=ReadVoiceState::Speaking;at_=now;return;
    }
    if(!resourcesIdle||uint32_t(now-at_)>=15000){stop();return;}
    player_.poll(now,false);
    if(!player_.active())state_=player_.state()==Mp3SpeechState::Done?ReadVoiceState::Done:ReadVoiceState::Fault;
  }
 private:
  Mp3Speech &player_;ReadClips clips_;ReadNotice notice_=ReadNotice::None;
  ReadVoiceState state_=ReadVoiceState::Idle;uint32_t at_=0,last_=0;
};
}
