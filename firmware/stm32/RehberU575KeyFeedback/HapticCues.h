#pragma once
#include <cstdint>
namespace rehber_v10 {
enum class HapticSide { Left, Right };
// Stopped is appended: one long pulse, unlike any navigation or READ pattern.
enum class HapticCue { Left, Right, Straight, Arrived, ReadAccepted, ReadFailed, Stopped };
enum class HapticState { Off, Idle, Gap, On, Fault };
enum class HapticFault { None, LatePoll, Output, InvalidCue };
struct HapticIo {
  virtual ~HapticIo() = default;
  // Adapter must force BOTH motor outputs LOW, including disabling any PWM mux.
  virtual void allOff() = 0;
  // Only the selected pin may be set HIGH; other pin must remain LOW.
  virtual bool drive(HapticSide side) = 0;
};
class HapticCues {
 public:
  explicit HapticCues(HapticIo &io) : io_(io) {}
  void begin(uint32_t now) {
    io_.allOff();state_=HapticState::Idle;fault_=HapticFault::None;last_=at_=now;
  }
  bool request(HapticCue cue,uint32_t now) {
    poll(now);
    if (state_!=HapticState::Idle) return false; // No queue of stale directions.
    switch(cue) {
      case HapticCue::Left: case HapticCue::Right: count_=1;break;
      case HapticCue::Straight: count_=2;break;
      case HapticCue::Arrived: count_=4;break;
      case HapticCue::ReadAccepted: count_=2;break;
      case HapticCue::ReadFailed: count_=3;break;
      case HapticCue::Stopped: count_=1;break;
      default: fail(HapticFault::InvalidCue);return false;
    }
    cue_=cue;index_=0;io_.allOff();state_=HapticState::Gap;at_=last_=now;return true;
  }
  void poll(uint32_t now) {
    if (state_!=HapticState::Gap && state_!=HapticState::On) return;
    // Detect scheduler stalls on return. Cannot switch off while CPU is stalled:
    // the target needs a watchdog/reset path with verified GPIO LOW behaviour.
    if (uint32_t(now-last_)>50) { fail(HapticFault::LatePoll);return; }
    last_=now;
    if (state_==HapticState::Gap) {
      if (uint32_t(now-at_)<100) return;
      io_.allOff();
      const HapticSide side=(cue_==HapticCue::Right || cue_==HapticCue::ReadFailed)?HapticSide::Right:
        ((cue_==HapticCue::Left || cue_==HapticCue::ReadAccepted || index_%2==0)?HapticSide::Left:HapticSide::Right);
      if (!io_.drive(side)) { fail(HapticFault::Output);return; }
      state_=HapticState::On;at_=now;return;
    }
    const uint32_t width=cue_==HapticCue::Stopped?400u:cue_==HapticCue::ReadAccepted?50u:cue_==HapticCue::ReadFailed?80u:count_==1?200u:140u;
    if (uint32_t(now-at_)<width) return;
    io_.allOff();at_=now;
    state_=++index_==count_?HapticState::Idle:HapticState::Gap;
  }
  void stop() {
    io_.allOff(); // Also works before begin and after a fault.
    if (state_!=HapticState::Fault && state_!=HapticState::Off) state_=HapticState::Idle;
  }
  HapticState state() const {return state_;}
  HapticFault fault() const {return fault_;}
 private:
  void fail(HapticFault f) {io_.allOff();fault_=f;state_=HapticState::Fault;}
  HapticIo &io_;
  HapticCue cue_=HapticCue::Left;
  HapticState state_=HapticState::Off;
  HapticFault fault_=HapticFault::None;
  uint32_t at_=0,last_=0;
  uint8_t index_=0,count_=0;
};
}
