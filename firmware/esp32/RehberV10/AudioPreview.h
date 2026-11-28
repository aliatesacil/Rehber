#pragma once
#include "AudioSpeech.h"
namespace rehber_v10 {
// Commissioning-only 200 ms / 500 Hz tone. This is not speech synthesis or OCR.
// One bounded write per poll; phase advances only by accepted input frames.
class AudioPreview {
 public:
  explicit AudioPreview(AudioSpeech &speech):speech_(speech) {}
  bool start(uint32_t now) {
    if (active_) return false;
    speech_.setVolume(25);
    if (!speech_.start(now)) return false;
    position_=0;started_=now;active_=true;draining_=false;return true;
  }
  void poll(uint32_t now,bool inhibited) {
    if (!active_) return;
    if (inhibited || uint32_t(now-started_)>=1000) { stop();return; }
    speech_.poll(now);
    if (speech_.state()==AudioState::Fault) { active_=false;return; }
    if (draining_) {
      // Four 128-frame descriptors at 16 kHz need at most 32 ms to drain.
      if (uint32_t(now-drainAt_)>=40) stop();
      return;
    }
    if (speech_.state()!=AudioState::Ready) return;
    int16_t pcm[128];
    const size_t n=3200-position_>128?128:3200-position_;
    constexpr int16_t wave[32]={0,799,1567,2276,2896,3406,3784,4017,4096,4017,3784,3406,2896,2276,1567,799,
                              0,-799,-1567,-2276,-2896,-3406,-3784,-4017,-4096,-4017,-3784,-3406,-2896,-2276,-1567,-799};
    for (size_t i=0;i<n;++i) {
      const size_t at=position_+i;
      const int32_t fade=at>=2880?int32_t(3199-at):320;
      pcm[i]=int16_t(int32_t(wave[at%32])*fade/320); // 20 ms fade-out.
    }
    position_+=speech_.writeMono(pcm,n,now);
    if (speech_.state()==AudioState::Fault) { active_=false;return; }
    if (position_==3200) { draining_=true;drainAt_=now; }
  }
  void stop() { if(active_) speech_.stop();active_=false;draining_=false; }
  bool active() const { return active_; }
 private:
  AudioSpeech &speech_;
  size_t position_=0;
  uint32_t started_=0,drainAt_=0;
  bool active_=false,draining_=false;
};
}
