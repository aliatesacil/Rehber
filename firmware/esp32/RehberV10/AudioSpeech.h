#pragma once
#include <cstddef>
#include <cstdint>
#include "ControlExpander.h"
#include "BoardPins.h"
#include "AudioBoardProfile.h"
namespace rehber_v10 {
// Target HAL must continuously transmit zero on an empty DMA queue, never replay
// an old buffer. Writes are nonblocking, accept whole stereo frames, and copy
// input before returning. stopAndClear must halt DMA and discard pending samples.
struct AudioI2s {
  virtual ~AudioI2s() = default;
  virtual bool start16kStereo16() = 0; // Standard I2S,32 BCLK/frame,512kHz BCLK.
  virtual bool write(const int16_t *interleaved, size_t frames, size_t &accepted) = 0;
  virtual void stopAndClear() = 0;
};
struct AudioIo {
  virtual ~AudioIo() = default;
  virtual bool amplifier(bool enabled) = 0;
  virtual void emergencyReset() = 0; // Physical IOX RESET; affects other domains.
};
class ExpanderAudioIo final : public AudioIo {
 public:
  explicit ExpanderAudioIo(ControlExpander &expander) : expander_(expander) {}
  bool amplifier(bool enabled) override { return expander_.setOutput(pins::iox::AMP_EN,enabled); }
  void emergencyReset() override { expander_.stop(); }
 private:
  ControlExpander &expander_;
};
enum class AudioState { Off, Warming, Ready, Fault };
enum class AudioFault { None, AmplifierBus, I2sStart, I2sWrite, InvalidBuffer, InputTimeout };
class AudioSpeech {
 public:
  AudioSpeech(AudioIo &io, AudioI2s &i2s) : io_(io), i2s_(i2s) {}
  bool start(uint32_t now) {
    if (!io_.amplifier(false)) { fail(AudioFault::AmplifierBus); return false; }
    i2s_.stopAndClear(); gain_=0;
    if (!i2s_.start16kStereo16()) { fail(AudioFault::I2sStart); return false; }
    if (!io_.amplifier(true)) { fail(AudioFault::AmplifierBus); return false; }
    state_=AudioState::Warming;fault_=AudioFault::None;at_=lastData_=now;return true;
  }
  void poll(uint32_t now) {
    if (state_==AudioState::Warming && uint32_t(now-at_)>=10) state_=AudioState::Ready;
    if ((state_==AudioState::Warming || state_==AudioState::Ready) && uint32_t(now-lastData_)>=100)
      fail(AudioFault::InputTimeout);
  }
  // Feed decoded signed PCM16 mono at16kHz. Return CONSUMED input frames; retry
  // the remaining input later. Network/WAV bytes must never be passed directly.
  size_t writeMono(const int16_t *pcm, size_t frames, uint32_t now) {
    poll(now);
    if (state_!=AudioState::Ready || frames==0) return 0;
    if (!pcm) { fail(AudioFault::InvalidBuffer); return 0; }
    const size_t n=frames>128?128:frames;
    int16_t stereo[256]; int32_t next=gain_;
    for (size_t i=0;i<n;++i) {
      next=step(next,targetGain_);
      const int16_t sample=audio_profile::compensate(
          static_cast<int16_t>((int32_t(pcm[i])*next)/32768));
      stereo[2*i]=sample;stereo[2*i+1]=sample;
    }
    size_t accepted=0;
    if (!i2s_.write(stereo,n,accepted) || accepted>n) { fail(AudioFault::I2sWrite); return 0; }
    for (size_t i=0;i<accepted;++i) gain_=step(gain_,targetGain_);
    if (accepted) lastData_=now;
    return accepted;
  }
  void setVolume(unsigned percent) {
    if (percent>100) percent=100;
    // Reference ceiling -6.02dBFS for3dB hardware; WLP6dB gets an extra
    // digital3dB reduction after the same ramp. Not acoustic certification.
    targetGain_=int32_t(16384u*percent/100u);
  }
  bool stop() {
    const bool ok=io_.amplifier(false); // Shutdown BEFORE DMA/clocks stop.
    if (!ok) io_.emergencyReset();
    i2s_.stopAndClear();gain_=0;
    state_=ok?AudioState::Off:AudioState::Fault;
    fault_=ok?AudioFault::None:AudioFault::AmplifierBus;
    return ok;
  }
  AudioState state() const { return state_; }
  AudioFault fault() const { return fault_; }
 private:
  static int32_t step(int32_t value,int32_t target) {
    constexpr int32_t delta=103; // Full permitted gain ramp in160frames/10ms.
    if (value<target) return target-value>delta?value+delta:target;
    return value-target>delta?value-delta:target;
  }
  void fail(AudioFault fault) {
    if (!io_.amplifier(false) || fault==AudioFault::AmplifierBus) io_.emergencyReset();
    i2s_.stopAndClear();gain_=0;fault_=fault;state_=AudioState::Fault;
  }
  AudioIo &io_; AudioI2s &i2s_;
  AudioState state_=AudioState::Off; AudioFault fault_=AudioFault::None;
  uint32_t at_=0,lastData_=0;
  int32_t gain_=0,targetGain_=8192; // Default50% of the capped range.
};
}
