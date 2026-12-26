#pragma once
#include <cstdint>
// Rest mode of the module watch: when nothing has happened for two minutes and the wrist is still, the camera and Wi-Fi
// go off and the chip sleeps in slices of 100 ms. Between two slices the runtime takes one step (keys, movement, alarms,
// battery), so a fall or an alarm is not lost; a key ends a slice at once. A moving wrist ends the slices, not the rest:
// starting Wi-Fi holds the loop for a while (how long was not measured), and a stumble comes right before a fall. A key, an
// alarm, a hit or a call for help starts it (PocRuntime quietMs()). Decisions only: the sketch parks the camera,
// switches Wi-Fi and calls esp_light_sleep_start(). The installed core cannot sleep by itself with Wi-Fi connected
// (CONFIG_PM_ENABLE is off in its libraries). The currents were not measured. Test: tests/poc/rest_sleep_test.cpp.
//
// The sleeping chip keeps time with an RC oscillator, so the clock is set again over Wi-Fi every hour, and shortly
// before an alarm.
namespace rehber::poc {

struct RestConfig {
  uint32_t afterMs = 120000;       // this long quiet: rest
  uint32_t sliceMs = 100;          // a fall of half a metre lasts 320 ms: two or more looks at it
  uint32_t syncEveryMs = 3600000;  // set the clock again
  uint32_t syncAlarmMin = 10;      // an alarm this near: the clock must not be older than this
  uint32_t syncWindowMs = 15000;   // Wi-Fi and the time server get this long
  uint32_t joinMs = 8000;          // after the rest Wi-Fi is "coming" for this long; then "no connection" is said
};

enum class RestPhase : uint8_t {
  Awake = 0,
  Rest,       // camera and Wi-Fi off, slices
  Sync,       // still resting, Wi-Fi on for the clock
};

class RestSleep {
 public:
  explicit RestSleep(RestConfig cfg = {}) : c_(cfg) {}

  // Once per loop pass. quietMs: since the last key, movement or work; minToAlarm: UINT32_MAX = none; synced: the clock
  // was set since Wi-Fi came up. afterMs: another limit than the configured one (PocRuntime idleMs()). moving: the clock
  // waits for a still wrist (awake, the chip keeps time with its crystal).
  RestPhase step(uint32_t nowMs, uint32_t quietMs, bool allowed, uint32_t minToAlarm, bool synced, uint32_t afterMs = 0,
                 bool moving = false) {
    if (!allowed || quietMs < (afterMs ? afterMs : c_.afterMs)) {
      if (phase_ != RestPhase::Awake) {
        phase_ = RestPhase::Awake;
        joining_ = true;
        joinSinceMs_ = nowMs;
      }
    } else if (phase_ == RestPhase::Awake) {
      phase_ = RestPhase::Rest;     // Wi-Fi was on until now: the clock is as fresh as it gets
      syncedMs_ = nowMs;
    } else if (phase_ == RestPhase::Rest) {
      const uint32_t age = uint32_t(nowMs - syncedMs_);
      if (moving) return phase_;
      if (age >= c_.syncEveryMs || (minToAlarm <= c_.syncAlarmMin && age > (c_.syncAlarmMin + 1) * 60000u)) {
        phase_ = RestPhase::Sync;
        windowMs_ = nowMs;
      }
    } else if (synced || uint32_t(nowMs - windowMs_) >= c_.syncWindowMs) {
      phase_ = RestPhase::Rest;     // without a network: the next try in an hour, or before the alarm
      syncedMs_ = nowMs;
    }
    if (joining_ && uint32_t(nowMs - joinSinceMs_) >= c_.joinMs) joining_ = false;
    return phase_;
  }

  RestPhase phase() const { return phase_; }
  bool radio() const { return phase_ != RestPhase::Rest; }
  // How long the chip may sleep now (0 = not at all). A held key ends every slice at once, so it is debounced as usual.
  uint32_t sliceMs() const { return phase_ == RestPhase::Rest ? c_.sliceMs : 0u; }
  // The rest has just ended and Wi-Fi is on its way: a read or a question starts now and waits for it before sending.
  bool joining(uint32_t nowMs) const { return joining_ && uint32_t(nowMs - joinSinceMs_) < c_.joinMs; }
  uint32_t syncedMs() const { return syncedMs_; }
  const RestConfig& config() const { return c_; }

 private:
  RestConfig c_;
  RestPhase phase_ = RestPhase::Awake;
  bool joining_ = false;
  uint32_t joinSinceMs_ = 0, syncedMs_ = 0, windowMs_ = 0;
};

}  // namespace rehber::poc
