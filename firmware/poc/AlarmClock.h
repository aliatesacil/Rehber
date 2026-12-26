#pragma once
#include <cstdint>
// The wristband's alarm clock (docs/architecture/TELEFONSUZ_AJAN.md section 4.17): when each alarm is due. Pure integer
// arithmetic on local minutes since 1970, no Arduino dependency (tests/poc/alarm_clock_test.cpp). PocRuntime rings.
//
// One alarm is one number, the same on the server (services/ocr/alarms.py):
//   spec = minute of the day + 1440 * days;  days 1..127: every week on those days (bit 0 = Monday)
//                                            days 128..134: once, on that weekday (0 = Monday), within the next week
namespace rehber::poc {

constexpr uint8_t kAlarmSlots = 6;              // = alarms.MAX_ALARMS
constexpr int32_t kAlarmDay = 1440, kAlarmOnce = 128;
constexpr int32_t kAlarmMaxSpec = kAlarmDay - 1 + kAlarmDay * (kAlarmOnce + 6);
constexpr uint32_t kAlarmLateMin = 10;          // later than this (the watch was off) it is "missed", not rung

constexpr bool alarmValid(int32_t spec) { return spec >= kAlarmDay && spec <= kAlarmMaxSpec; }
constexpr bool alarmIsOnce(int32_t spec) { return spec / kAlarmDay >= kAlarmOnce; }

// The first time strictly after `now` (local minutes since 1970-01-01, a Thursday).
constexpr uint32_t alarmNext(int32_t spec, uint32_t now) {
  const uint32_t minute = uint32_t(spec % kAlarmDay), days = uint32_t(spec / kAlarmDay);
  const uint32_t mask = days >= uint32_t(kAlarmOnce) ? 1u << (days - uint32_t(kAlarmOnce)) : days;
  for (uint32_t d = now / uint32_t(kAlarmDay);; ++d) {
    const uint32_t at = d * uint32_t(kAlarmDay) + minute;
    if (at > now && (mask >> ((d + 3u) % 7u) & 1u)) return at;
  }
}

// What is kept in flash: 49 bytes of facts, checked on load.
struct AlarmSlot {
  int32_t spec = 0;      // 0 = free
  uint32_t due = 0;      // local minute; 0 = not worked out yet (the time was not known)
};
struct AlarmTable {
  AlarmSlot slot[kAlarmSlots];
};

class AlarmClock {
 public:
  struct Due {
    int32_t spec = 0;    // 0 = nothing
    bool missed = false;
  };

  const AlarmTable& table() const { return t_; }
  void load(const AlarmTable& t) {
    clear();
    for (const AlarmSlot& s : t.slot)
      if (alarmValid(s.spec) && find(s.spec) < 0) t_.slot[freeSlot()] = s;
  }
  uint8_t count() const {
    uint8_t n = 0;
    for (const AlarmSlot& s : t_.slot) n = uint8_t(n + (s.spec != 0));
    return n;
  }
  // now = 0: the time is not known yet; the due time is worked out when it is.
  bool add(int32_t spec, uint32_t now) {
    if (!alarmValid(spec)) return false;
    if (find(spec) >= 0) return true;
    const int8_t i = freeSlot();
    if (i < 0) return false;
    t_.slot[i] = AlarmSlot{spec, now ? alarmNext(spec, now) : 0u};
    return true;
  }
  bool remove(int32_t spec) {
    const int8_t i = find(spec);
    if (i < 0 || spec == 0) return false;
    t_.slot[i] = AlarmSlot{};
    if (active_ == spec) active_ = 0;
    return true;
  }
  void clear() {
    t_ = AlarmTable{};
    active_ = 0;
  }

  // Call with the current local minute (0 = unknown). An alarm that rings only once stays in the table until finish(),
  // so a reset while it rings does not lose it.
  Due step(uint32_t now) {
    if (!now) return {};
    for (AlarmSlot& s : t_.slot) {
      if (!s.spec || s.spec == active_) continue;
      if (!s.due || s.due > now + 7u * uint32_t(kAlarmDay)) s.due = alarmNext(s.spec, now);   // unknown, or the clock went back
      if (s.due > now) continue;
      const Due d{s.spec, now - s.due >= kAlarmLateMin};
      if (alarmIsOnce(s.spec)) {
        if (d.missed) s = AlarmSlot{};
        else active_ = s.spec;
      } else {
        s.due = alarmNext(s.spec, now);
      }
      return d;
    }
    return {};
  }
  // Minutes until the next alarm (UINT32_MAX: none, or the time is not known). Right after a step().
  uint32_t minutesToNext(uint32_t now) const {
    uint32_t best = UINT32_MAX;
    if (!now) return best;
    for (const AlarmSlot& s : t_.slot)
      if (s.spec && s.spec != active_ && s.due >= now && s.due - now < best) best = s.due - now;
    return best;
  }
  // The alarm `spec` was closed, or nobody came: one that rings once is over.
  void finish(int32_t spec) {
    if (spec && alarmIsOnce(spec)) remove(spec);
    if (active_ == spec) active_ = 0;
  }
  // One that was snoozed when the watch starts again on purpose: due at that minute, then as before.
  void again(int32_t spec, uint32_t at) {
    const int8_t i = find(spec);
    if (i < 0 || spec == 0) return;
    t_.slot[i].due = at;
    if (active_ == spec) active_ = 0;
  }
  int32_t active() const { return active_; }

 private:
  int8_t find(int32_t spec) const {
    for (uint8_t i = 0; i < kAlarmSlots; ++i)
      if (t_.slot[i].spec == spec) return int8_t(i);
    return -1;
  }
  int8_t freeSlot() const { return find(0); }

  AlarmTable t_{};
  int32_t active_ = 0;   // the once-only alarm that is ringing or snoozed
};

}  // namespace rehber::poc
