#pragma once
#include <cstdint>
// Wrist fall detector with a cancelable pre-alarm (accelerometer magnitude only).
//
// A blind person who falls alone may not be able to find the phone or reach the SOS chord. The
// detector looks for the classic three-part signature and then ASKS before it alarms:
//
//   1. free fall   |a| drops well below 1 g shortly before the hit (optional, raises specificity)
//   2. impact      |a| spikes above the impact threshold
//   3. stillness   after the bounce settles, |a| stays near 1 g (lying still) for several seconds
//
// The wrist is the hardest place for this: clapping, knocking on a door or setting a hand down
// hard all produce "impacts". Three guards keep false alarms rare: the free-fall requirement
// (Standard profile), the stillness requirement (people keep moving after a clap), and the worn
// flag (a bracelet dropped on a table is not a fallen person). Whatever still gets through is
// caught by the pre-alarm: the band vibrates and asks "Düştün mü? İyiysen durdurma tuşuna bas"
// for prealarmMs before SOS is sent. Only an explicit cancel stops the countdown; movement does
// not, because an injured person also moves.
//
// Thresholds are starting values from the published threshold-based approach and MUST be tuned
// on recorded wrist data before any real use; no sensitivity/specificity is claimed here.
// Feed samples at >= 25 Hz (LIS2DW12 low-power mode is enough). Time arithmetic is wrap-safe.
namespace rehber::health {

enum class FallEvent : uint8_t {
  None = 0,
  Suspected,      // pre-alarm starts: strong tacton + "Düştün mü?" prompt
  CountdownTick,  // repeat the SOS-countdown tacton
  Cancelled,      // wearer pressed STOP: say "Tamam, iptal edildi"
  Confirmed,      // countdown ran out: start SOS
};

enum class FallState : uint8_t { Idle = 0, Settling, WatchingStillness, PreAlarm };

struct FallConfig {
  uint16_t impactMg = 2800;
  uint16_t freeFallMg = 600;
  uint16_t freeFallLookbackMs = 1000;
  bool requireFreeFall = true;
  uint16_t settleMs = 1500;        // ignore the bounce right after the hit
  uint16_t stillBandMg = 180;      // |a| within 1 g +- band counts as still
  uint16_t stillNeededMs = 4000;   // continuous stillness that makes a fall "suspected"
  uint16_t stillWindowMs = 10000;  // give up if no such stillness within this window
  uint32_t prealarmMs = 30000;     // time to cancel before SOS
  uint16_t countdownTickMs = 5000;

  static constexpr FallConfig standard() { return {}; }
  // Older or frail wearers: softer falls (sliding off a chair) must count, so the impact
  // threshold is lower and free fall is not required. Expect more pre-alarms to cancel.
  static constexpr FallConfig sensitive() {
    return {2300, 600, 1000, false, 1500, 180, 3000, 10000, 30000, 5000};
  }
};

class FallDetector {
 public:
  explicit FallDetector(FallConfig cfg = FallConfig::standard()) : c_(cfg) {}

  // Only the thresholds: a fall that has begun goes on with the new ones. The phone sends its profile at every connection, and
  // it may reconnect beside someone who has just fallen: starting over here would lose the alarm without a word.
  void setConfig(FallConfig cfg) { c_ = cfg; }
  const FallConfig& config() const { return c_; }

  // Off: no new fall is looked for. One that has begun is still brought to its end; only cancel() (the wearer) stops it.
  void setEnabled(bool on) {
    enabled_ = on;
    if (!on && state_ == FallState::Idle) lowSeen_ = false;
  }
  bool enabled() const { return enabled_; }
  FallState state() const { return state_; }

  // One accelerometer sample: vector magnitude in milli-g, and whether the band is on the wrist.
  FallEvent update(uint32_t nowMs, uint16_t magnitudeMg, bool worn) {
    if (!enabled_ && state_ == FallState::Idle) return FallEvent::None;
    // Expire stale free-fall timestamps so a 49.7-day uint32 rollover cannot resurrect an old dip.
    if (lowSeen_ && uint32_t(nowMs - lastLowMs_) > c_.freeFallLookbackMs) {
      lowSeen_ = false;
    }
    if (magnitudeMg < c_.freeFallMg) {
      lowSeen_ = true;
      lastLowMs_ = nowMs;
    }
    switch (state_) {
      case FallState::Idle: {
        if (!worn || magnitudeMg < c_.impactMg) return FallEvent::None;
        const bool fell = lowSeen_ && uint32_t(nowMs - lastLowMs_) <= c_.freeFallLookbackMs;
        if (c_.requireFreeFall && !fell) return FallEvent::None;
        state_ = FallState::Settling;
        impactMs_ = nowMs;
        return FallEvent::None;
      }
      case FallState::Settling:
        if (!worn) return reset();
        if (uint32_t(nowMs - impactMs_) >= c_.settleMs) {
          state_ = FallState::WatchingStillness;
          watchMs_ = nowMs;
          stillSinceMs_ = nowMs;
        }
        return FallEvent::None;
      case FallState::WatchingStillness: {
        if (!worn) return reset();
        const uint16_t dev = magnitudeMg > 1000 ? uint16_t(magnitudeMg - 1000) : uint16_t(1000 - magnitudeMg);
        if (dev > c_.stillBandMg) stillSinceMs_ = nowMs;  // moved: stillness starts over
        if (uint32_t(nowMs - stillSinceMs_) >= c_.stillNeededMs) {
          state_ = FallState::PreAlarm;
          alarmMs_ = nowMs;
          lastTickMs_ = nowMs;
          return FallEvent::Suspected;
        }
        if (uint32_t(nowMs - watchMs_) >= c_.stillWindowMs) return reset();  // got up and moved on
        return FallEvent::None;
      }
      case FallState::PreAlarm:
        if (uint32_t(nowMs - alarmMs_) >= c_.prealarmMs) {
          state_ = FallState::Idle;
          return FallEvent::Confirmed;
        }
        if (c_.countdownTickMs > 0u && uint32_t(nowMs - lastTickMs_) >= c_.countdownTickMs) {
          lastTickMs_ = nowMs;
          return FallEvent::CountdownTick;
        }
        return FallEvent::None;
    }
    return FallEvent::None;
  }

  // STOP pressed. Returns Cancelled when a pre-alarm was running. Before it there is nothing to cancel: the wearer has not
  // been asked yet, and the key may have been hit by the falling wrist itself, so the fall is not forgotten (None).
  FallEvent cancel() {
    if (state_ != FallState::PreAlarm) return FallEvent::None;
    state_ = FallState::Idle;
    return FallEvent::Cancelled;
  }

  // Seconds left to cancel, for the spoken countdown ("20 saniye içinde yardım çağrılacak").
  uint32_t secondsLeft(uint32_t nowMs) const {
    if (state_ != FallState::PreAlarm) return 0;
    const uint32_t gone = uint32_t(nowMs - alarmMs_);
    return gone >= c_.prealarmMs ? 0 : (c_.prealarmMs - gone + 999u) / 1000u;
  }

 private:
  FallEvent reset() {
    state_ = FallState::Idle;
    return FallEvent::None;
  }

  FallConfig c_;
  bool enabled_ = true;
  FallState state_ = FallState::Idle;
  bool lowSeen_ = false;
  uint32_t lastLowMs_ = 0;
  uint32_t impactMs_ = 0;
  uint32_t watchMs_ = 0;
  uint32_t stillSinceMs_ = 0;
  uint32_t alarmMs_ = 0;
  uint32_t lastTickMs_ = 0;
};

inline const char* promptFor(FallEvent e) {
  switch (e) {
    case FallEvent::Suspected:
      return "Düştün mü? İyiysen durdurma tuşuna bas. Basmazsan yardım çağıracağım.";
    case FallEvent::Cancelled: return "Tamam, iptal edildi.";
    case FallEvent::Confirmed: return "Yardım çağrılıyor.";
    default: return "";
  }
}

}  // namespace rehber::health
