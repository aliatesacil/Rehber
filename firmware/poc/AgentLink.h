#pragma once
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include "../haptics/HapticPointer.h"
#include "AlarmClock.h"
#include "../sensors/AttitudeFilter.h"
// Phone-free wristband contract (docs/architecture/TELEFONSUZ_AJAN.md), the parts the device must
// parse or produce, with no Arduino dependency so they are host-tested (tests/poc/agent_link_test.cpp):
//   - X-Agent-Actions: the AI agent's device actions (section 5), strict whitelist parser
//   - X-Device-State: what the agent may know about the wristband (section 4.5)
//   - BLE setup: BEGIN/DATA/COMMIT/ABORT frames, the "RST1" TLV blob and its merge into the stored
//     settings (section 3). The phone is needed for this first setup only.
//   - /v1/glass: floor-scan request headers and the X-Glass-Status / X-Glass-Targets reply
//     (docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md section 4)
//   - /v1/agent/live: the X-Live-Status / X-Live-Urgent / X-Live-Next-Ms reply headers (section 4.10)
namespace rehber::poc::agent {

// ---------------- CRC32 (IEEE 802.3, zlib / java.util.zip.CRC32) ----------------
inline uint32_t crc32Update(uint32_t crc, const uint8_t* p, size_t n) {
  crc = ~crc;
  for (size_t i = 0; i < n; ++i) {
    crc ^= p[i];
    for (int b = 0; b < 8; ++b) crc = (crc >> 1) ^ (0xEDB88320u & (0u - (crc & 1u)));
  }
  return ~crc;
}
inline uint32_t crc32(const uint8_t* p, size_t n) { return crc32Update(0, p, n); }

// ---------------- agent actions (X-Agent-Actions) ----------------
enum class ActionKind : uint8_t {
  Stop = 0,
  // settings: applied the moment the reply arrives, before its speech plays, and saved
  Quiet, Volume, Profile, Rate, Obstacle, Fall, Cloud, Alerts,
  // flow: run in order after the reply's speech, each when the device is idle again
  Read, Look, Light, Seek, Repeat, Clock, Status, Sos, Setup,
  // glass / silent-direction additions (append only): floor scan for shards; a clock direction 1..12
  // played as the vibration direction code after the speech
  Glass, Dir,
  // sound recognition (append only): a setting, the new mask of recognised sounds (SES_TANIMA.md)
  Sounds,
  // reminders (append only, TELEFONSUZ_AJAN.md section 4.8): whole minutes from now (1..1440) for a
  // reminder the device keeps; 0 deletes them all. Applied the moment the reply arrives (STOP over the
  // spoken confirmation keeps it), neither a saved setting nor a flow step.
  Remind,
  // live look, answer speed, forget (append only, 16 Dec 2026, sections 4.10 / 4.11):
  //   Live   flow: the live loop after the speech, value kLiveLook / kLivePanel
  //   Speed  setting: kSpeedCareful / kSpeedFast, saved, sent back as "spd"
  //   Forget flow: drop the stored last answer (repeat, the answer kept in quiet mode)
  Live, Speed, Forget,
  // alarm clock (append only, 24 Dec 2026, section 4.17, AlarmClock.h). Applied the moment the reply arrives, like Remind:
  //   Alarm    an alarm number to keep; AlarmOff: 0 = all, 1 = the ringing one, else that number; Snooze: 1..60 minutes
  Alarm, AlarmOff, Snooze,
  // wireless update (append only, section 4.19, FirmwareUpdate.h): a flow step without a value
  Update,
  // pulse (append only): a flow step without a value; the device measures and says the number itself
  Pulse,
  // position (append only): wake the receiver; the device asks "Neredeyim?" again once it has a fix
  Locate,
  // walking route (append only, 27 Dec 2026, docs/architecture/YOL_TARIFI.md): NavStart is a flow step (find the position, ask
  // for the route), NavStop ends the guidance the moment the reply arrives
  NavStart, NavStop,
  // key practice (append only, 1 Jan 2027, section 4.22): from the moment the reply arrives the keys are explained, not obeyed
  Practice,
};

constexpr bool isSetting(ActionKind k) {
  return (k >= ActionKind::Quiet && k <= ActionKind::Alerts) || k == ActionKind::Sounds || k == ActionKind::Speed;
}
constexpr bool isImmediate(ActionKind k) {
  return k == ActionKind::Remind || (k >= ActionKind::Alarm && k <= ActionKind::Snooze) || k == ActionKind::NavStop ||
         k == ActionKind::Practice;
}
constexpr bool isFlow(ActionKind k) {
  return k >= ActionKind::Read && k != ActionKind::Sounds && k != ActionKind::Speed && !isImmediate(k);
}

// ---------------- live look and panel guide (TELEFONSUZ_AJAN.md section 4.10) ----------------
constexpr int16_t kLiveLook = 0, kLivePanel = 1;           // "live" values
constexpr int16_t kSpeedCareful = 0, kSpeedFast = 1;       // "speed" values (careful is the default)
constexpr size_t kLiveMaxJpeg = 204800;                    // one SVGA frame or smaller
constexpr uint16_t kLiveNextMinMs = 400, kLiveNextMaxMs = 5000;
// Used when X-Live-Next-Ms is missing or malformed: what the server itself sends for each case.
constexpr uint16_t kLiveNextCarefulMs = 3000, kLiveNextFastMs = 1500, kLiveNextPanelMs = 800;
constexpr uint32_t kLiveMaxMs = 600000;                    // the loop ends after 10 minutes (as the session)
constexpr uint8_t kLiveMaxFails = 3;                       // consecutive failed frames end the loop

// X-Live-Status. Unknown is anything else: the device keeps looking (an ended session says "ended").
enum class LiveStatus : uint8_t { Said = 0, Quiet, Done, Ended, Unknown };
inline LiveStatus parseLiveStatus(const char* s) {
  if (!s) return LiveStatus::Unknown;
  if (!std::strcmp(s, "said")) return LiveStatus::Said;
  if (!std::strcmp(s, "quiet")) return LiveStatus::Quiet;
  if (!std::strcmp(s, "done")) return LiveStatus::Done;
  if (!std::strcmp(s, "ended")) return LiveStatus::Ended;
  return LiveStatus::Unknown;
}
// X-Live-Urgent: only an exact "1" is a warning.
inline bool parseLiveUrgent(const char* s) { return s && s[0] == '1' && s[1] == 0; }
// X-Live-Next-Ms: decimal milliseconds clamped to 400..5000; 0 = missing or malformed (the caller's default).
inline uint16_t parseLiveNextMs(const char* s) {
  if (!s || !*s) return 0;
  uint32_t v = 0;
  size_t n = 0;
  for (; s[n]; ++n) {
    if (s[n] < '0' || s[n] > '9' || n >= 6) return 0;
    v = v * 10u + uint32_t(s[n] - '0');
  }
  return uint16_t(v < kLiveNextMinMs ? kLiveNextMinMs : v > kLiveNextMaxMs ? kLiveNextMaxMs : v);
}

// ---------------- walking route (YOL_TARIFI.md section 3.2) ----------------
// X-Nav-Status. Only Ok carries a route; the others are told by the reply's speech.
enum class NavStatus : uint8_t { Ok = 0, NoDest, NotFound, TooFar, NoRoute, NoLocation, Unavailable, Unknown };
inline NavStatus parseNavStatus(const char* s) {
  static constexpr const char* kNames[] = {"ok", "no_dest", "not_found", "too_far", "no_route", "no_location", "unavailable"};
  for (uint8_t i = 0; s && i < sizeof kNames / sizeof kNames[0]; ++i)
    if (!std::strcmp(s, kNames[i])) return NavStatus(i);
  return NavStatus::Unknown;
}
// X-Agent-Text the device sends once it has arrived; the server answers with the name of the place.
constexpr const char* kNavArrivedText = "Vardım";

// ---------------- reminders (TELEFONSUZ_AJAN.md section 4.8) ----------------
constexpr int16_t kRemindMaxMinutes = 1440;   // 24 h: the timer is relative; a restart on purpose keeps it, a reset does not
constexpr uint8_t kReminderSlots = 4;         // = reminders.MAX_PER_KEY on the server
// The reply asks "Acil yardım mı istiyorsun?" (section 4.7). The server takes the "evet" for 45 s; the watch does not restart
// so long, and a little longer for the answer's way there.
constexpr const char* kHelpIntent = "confirm_sos";
constexpr uint32_t kHelpAnswerMs = 50000;
// X-Agent-Text the device sends when a timer runs out; the server answers with the wearer's words.
constexpr const char* kReminderDueText = "hatırlatma zamanı";
// What a restart on purpose leaves in flash (PocRuntime::beforeRestart): seconds left, 0 = free slot.
struct ReminderNote {
  uint32_t leftS[kReminderSlots] = {};
};

// ---------------- alarm clock (section 4.17) ----------------
constexpr int32_t kAlarmOffAll = 0, kAlarmOffRinging = 1;
constexpr uint8_t kSnoozeMinutes = 5, kSnoozeMaxMinutes = 60;   // = alarms.SNOOZE_MIN / SNOOZE_MAX
// X-Agent-Text after the wearer closed an alarm, followed by its number; the server answers with what it was set for.
constexpr const char* kAlarmClosedText = "alarm kapandı";

// ---------------- sound recognition (docs/architecture/SES_TANIMA.md section 3) ----------------
// SoundAlert value v (1..13) <-> agent name; bit (v - 1) of the "sounds" mask.
constexpr uint8_t kSoundCount = 13;
constexpr uint16_t kSoundMaskAll = 0x1FFF;
constexpr uint16_t kSoundMaskDefault = 0x003F;   // smoke, siren, horn, bell, glass, knock
constexpr uint16_t kSoundMaskSafety = 0x0017;    // smoke, siren, horn, glass
inline const char* soundAgentName(uint8_t value) {
  static constexpr const char* kNames[kSoundCount] = {"smoke", "siren", "horn", "bell", "glass", "knock", "cough",
                                                      "baby",  "dog",   "cat",  "water", "beep", "kettle"};
  return value >= 1 && value <= kSoundCount ? kNames[value - 1] : "";
}
constexpr uint16_t soundBit(uint8_t value) { return value >= 1 && value <= kSoundCount ? uint16_t(1u << (value - 1)) : 0; }

// Volume values: 0..2 absolute, kVolumeUp / kVolumeDown relative. Fall: 0 off, 1 on, kFallAuto.
constexpr int16_t kVolumeUp = 10, kVolumeDown = 11, kFallAuto = 2;

struct Action {
  ActionKind kind = ActionKind::Stop;
  int32_t value = 0;   // up to kAlarmMaxSpec
};

constexpr size_t kMaxActions = 8;
constexpr size_t kMaxActionsChars = 200;

struct ActionList {
  Action items[kMaxActions];
  uint8_t count = 0;
  uint8_t skipped = 0;   // unknown names, bad values, overflow
};

namespace detail {
inline bool eq(const char* a, size_t n, const char* lit) { return std::strlen(lit) == n && std::memcmp(a, lit, n) == 0; }
inline bool nameChar(char c) { return c >= 'a' && c <= 'z'; }
inline bool valueChar(char c) { return (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '+' || c == '-'; }
inline bool parseUint(const char* v, size_t n, int32_t lo, int32_t hi, int32_t& out, size_t maxDigits = 5) {
  if (n == 0 || n > maxDigits) return false;
  int32_t x = 0;
  for (size_t i = 0; i < n; ++i) {
    if (v[i] < '0' || v[i] > '9') return false;
    x = x * 10 + (v[i] - '0');
  }
  if (x < lo || x > hi) return false;
  out = x;
  return true;
}
inline bool parseBool(const char* v, size_t n, int32_t& out) {
  if (n != 1 || (v[0] != '0' && v[0] != '1')) return false;
  out = v[0] - '0';
  return true;
}
}  // namespace detail

// One action from "name" or "name=value" (already split). False = not in the whitelist.
inline bool parseAction(const char* name, size_t nn, const char* val, size_t vn, bool hasValue, Action& out) {
  using detail::eq;
  struct Flow { const char* name; ActionKind kind; };
  static constexpr Flow kFlow[] = {
      {"stop", ActionKind::Stop}, {"read", ActionKind::Read}, {"look", ActionKind::Look},
      {"light", ActionKind::Light}, {"seek", ActionKind::Seek}, {"repeat", ActionKind::Repeat},
      {"clock", ActionKind::Clock}, {"status", ActionKind::Status}, {"sos", ActionKind::Sos},
      {"setup", ActionKind::Setup}, {"glass", ActionKind::Glass}, {"forget", ActionKind::Forget},
      {"update", ActionKind::Update}, {"pulse", ActionKind::Pulse}, {"locate", ActionKind::Locate},
      {"practice", ActionKind::Practice},
  };
  for (const Flow& f : kFlow) {
    if (eq(name, nn, f.name)) {
      if (hasValue) return false;   // these take no value
      out = Action{f.kind, 0};
      return true;
    }
  }
  if (!hasValue) return false;
  int32_t v = 0;
  if (eq(name, nn, "quiet")) { if (!detail::parseBool(val, vn, v)) return false; out = {ActionKind::Quiet, v}; return true; }
  if (eq(name, nn, "obstacle")) { if (!detail::parseBool(val, vn, v)) return false; out = {ActionKind::Obstacle, v}; return true; }
  if (eq(name, nn, "cloud")) { if (!detail::parseBool(val, vn, v)) return false; out = {ActionKind::Cloud, v}; return true; }
  if (eq(name, nn, "alerts")) { if (!detail::parseBool(val, vn, v)) return false; out = {ActionKind::Alerts, v}; return true; }
  if (eq(name, nn, "volume")) {
    if (eq(val, vn, "up")) v = kVolumeUp;
    else if (eq(val, vn, "down")) v = kVolumeDown;
    else if (!detail::parseUint(val, vn, 0, 2, v)) return false;
    out = {ActionKind::Volume, v};
    return true;
  }
  if (eq(name, nn, "profile")) {
    if (eq(val, vn, "child")) v = 0;
    else if (eq(val, vn, "standard")) v = 1;
    else if (eq(val, vn, "senior")) v = 2;
    else if (eq(val, vn, "expert")) v = 3;
    else return false;
    out = {ActionKind::Profile, v};   // = system::UserProfileKind
    return true;
  }
  if (eq(name, nn, "rate")) { if (!detail::parseUint(val, vn, 100, 300, v)) return false; out = {ActionKind::Rate, v}; return true; }
  if (eq(name, nn, "dir")) { if (!detail::parseUint(val, vn, 1, 12, v)) return false; out = {ActionKind::Dir, v}; return true; }
  if (eq(name, nn, "remind")) {
    if (!detail::parseUint(val, vn, 0, kRemindMaxMinutes, v)) return false;
    out = {ActionKind::Remind, v};
    return true;
  }
  if (eq(name, nn, "alarm")) {
    if (!detail::parseUint(val, vn, 0, kAlarmMaxSpec, v, 6) || !alarmValid(v)) return false;
    out = {ActionKind::Alarm, v};
    return true;
  }
  if (eq(name, nn, "alarmoff")) {
    if (!detail::parseUint(val, vn, 0, kAlarmMaxSpec, v, 6) || (v > kAlarmOffRinging && !alarmValid(v))) return false;
    out = {ActionKind::AlarmOff, v};
    return true;
  }
  if (eq(name, nn, "snooze")) {
    if (!detail::parseUint(val, vn, 1, kSnoozeMaxMinutes, v)) return false;
    out = {ActionKind::Snooze, v};
    return true;
  }
  if (eq(name, nn, "sounds")) {   // 1-4 lowercase hex digits, <= kSoundMaskAll
    if (vn == 0 || vn > 4) return false;
    uint32_t m = 0;
    for (size_t k = 0; k < vn; ++k) {
      const char c = val[k];
      const int d = c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1;
      if (d < 0) return false;
      m = m * 16u + uint32_t(d);
    }
    if (m > kSoundMaskAll) return false;
    out = {ActionKind::Sounds, int32_t(m)};
    return true;
  }
  if (eq(name, nn, "fall")) {
    if (eq(val, vn, "auto")) v = kFallAuto;
    else if (!detail::parseBool(val, vn, v)) return false;
    out = {ActionKind::Fall, v};
    return true;
  }
  if (eq(name, nn, "live")) {
    if (eq(val, vn, "look")) v = kLiveLook;
    else if (eq(val, vn, "panel")) v = kLivePanel;
    else return false;
    out = {ActionKind::Live, v};
    return true;
  }
  if (eq(name, nn, "nav")) {
    if (eq(val, vn, "start")) out = {ActionKind::NavStart, 0};
    else if (eq(val, vn, "stop")) out = {ActionKind::NavStop, 0};
    else return false;
    return true;
  }
  if (eq(name, nn, "speed")) {
    if (eq(val, vn, "fast")) v = kSpeedFast;
    else if (eq(val, vn, "careful")) v = kSpeedCareful;
    else return false;
    out = {ActionKind::Speed, v};
    return true;
  }
  return false;
}

// "quiet=1,volume=up,look" -> actions in order. Anything malformed is skipped, never guessed.
// Spaces around commas are tolerated (proxies sometimes fold headers); an over-long header
// (> kMaxActionsChars) is rejected as a whole.
inline ActionList parseActions(const char* s, size_t len) {
  ActionList out;
  if (!s || len == 0) return out;
  if (len > kMaxActionsChars) {
    out.skipped = 1;
    return out;
  }
  size_t i = 0;
  while (i < len) {
    while (i < len && (s[i] == ' ' || s[i] == ',')) ++i;
    if (i >= len) break;
    const size_t start = i;
    while (i < len && s[i] != ',') ++i;
    size_t end = i;
    while (end > start && s[end - 1] == ' ') --end;
    const char* tok = s + start;
    const size_t n = end - start;
    size_t eqPos = n;
    for (size_t k = 0; k < n; ++k) if (tok[k] == '=') { eqPos = k; break; }
    const size_t nn = eqPos;
    const bool hasValue = eqPos < n;
    const char* val = hasValue ? tok + eqPos + 1 : tok + n;
    const size_t vn = hasValue ? n - eqPos - 1 : 0;
    bool ok = nn >= 1 && nn <= 12 && (!hasValue || (vn >= 1 && vn <= 16));
    for (size_t k = 0; ok && k < nn; ++k) ok = detail::nameChar(tok[k]);
    for (size_t k = 0; ok && k < vn; ++k) ok = detail::valueChar(val[k]);
    Action a;
    if (ok) ok = parseAction(tok, nn, val, vn, hasValue, a);
    if (!ok || out.count >= kMaxActions) {
      if (out.skipped < 255) ++out.skipped;
      continue;
    }
    out.items[out.count++] = a;
  }
  return out;
}
inline ActionList parseActions(const char* s) { return parseActions(s, s ? std::strlen(s) : 0); }

// ---------------- X-Device-State ----------------
constexpr size_t kStateCap = 321;   // X-Device-State: at most 320 characters (agent.MAX_STATE_CHARS)
struct DeviceState {
  uint16_t batteryMv = 0;      // 0 on USB / unknown
  bool usb = false, low = false;
  uint8_t profile = 1;         // system::UserProfileKind
  bool quiet = false;
  uint8_t volume = 1;          // system::VolumeLevel
  uint16_t rateWpm = 165;
  int8_t obstacle = -1;        // -1 no sensor ("na"), 0 off, 1 on
  bool fall = false, cloud = false, alerts = false;
  int8_t wifiRssi = 0;         // 0 = not associated (omitted)
  bool phone = false, gpsFix = false, clockValid = false, haveAnswer = false, mic = false;
  bool locValid = false;
  int32_t latE7 = 0, lonE7 = 0;
  uint16_t accM = 0;
  uint8_t contacts = 0;
  uint8_t reminders = 0;       // timers set (0..kReminderSlots); 0 after a reboot tells the server to forget
  const char* fw = "poc";
  // sound recognition: the mask (sent with a microphone) and the last recognised sound (< 10 min)
  uint16_t soundMask = kSoundMaskDefault;
  uint8_t heard = 0;           // SoundAlert value, 0 = none
  uint16_t heardAgeS = 0;
  // section 4.11 / 4.10: answer speed ("spd" f / c) and whether the live loop runs (also while paused for a question)
  bool fast = false;
  bool live = false;
  // section 4.17: the alarms set here ("alm=<n>.<n>", "alm=0" none) and whether one rings or is snoozed ("ring=1")
  int32_t alarms[kAlarmSlots] = {};
  uint8_t alarmCount = 0;
  bool ringing = false;
  // GNSS receiver and pulse sensor: "gps=2" receiver but no fix (0: as boards without one have always sent), "hr=1" only with a working sensor, "lage" = age of an old position
  bool gpsPresent = false;
  bool pulse = false;
  uint16_t locAgeS = 0;
  // YOL_TARIFI.md section 4: -1 no guidance on this device (key left out), 0 able to, 1 guiding now
  int8_t nav = -1;
  bool practice = false;       // section 4.22: this firmware has the key practice ("prac=1", last: never instead of the position)
};

constexpr const char* profileStateName(uint8_t p) {
  return p == 0 ? "child" : p == 2 ? "senior" : p == 3 ? "expert" : "standard";
}

namespace detail {
// 1e-7 degrees -> "-41.0123456" with 6 decimals (truncated toward zero; < 0.11 m).
inline int formatE7(char* out, size_t cap, int32_t e7) {
  const bool neg = e7 < 0;
  const uint32_t a = neg ? uint32_t(-int64_t(e7)) : uint32_t(e7);
  return std::snprintf(out, cap, "%s%lu.%06lu", neg ? "-" : "", (unsigned long)(a / 10000000u),
                       (unsigned long)((a % 10000000u) / 10u));
}
}  // namespace detail

// Writes the header value; returns its length (0 if cap is too small). Always NUL-terminated.
inline size_t formatDeviceState(const DeviceState& d, char* out, size_t cap) {
  if (!out || cap == 0) return 0;
  out[0] = 0;
  char obst[3] = "na";
  if (d.obstacle >= 0) { obst[0] = char('0' + (d.obstacle ? 1 : 0)); obst[1] = 0; }
  const char* gps = d.gpsFix ? "1" : d.gpsPresent ? "2" : "0";
  int n = std::snprintf(out, cap,
                        "bat=%u;usb=%d;low=%d;prof=%s;quiet=%d;vol=%u;rate=%u;obst=%s;fall=%d;cloud=%d;alerts=%d;ble=%d;"
                        "gps=%s;clock=%d;last=%d;mic=%d;contacts=%u;rem=%u;spd=%c;live=%d;fw=%s",
                        unsigned(d.batteryMv), d.usb, d.low, profileStateName(d.profile), d.quiet, unsigned(d.volume),
                        unsigned(d.rateWpm), obst, d.fall, d.cloud, d.alerts, d.phone, gps, d.clockValid, d.haveAnswer,
                        d.mic, unsigned(d.contacts), unsigned(d.reminders > kReminderSlots ? kReminderSlots : d.reminders),
                        d.fast ? 'f' : 'c', d.live, d.fw ? d.fw : "poc");
  if (n < 0 || size_t(n) >= cap) { out[0] = 0; return 0; }
  size_t len = size_t(n);
  {
    size_t at = len;   // whole or not at all: a cut list would look like deleted alarms
    int m = std::snprintf(out + at, cap - at, d.alarmCount ? ";alm=" : ";alm=0");
    for (uint8_t i = 0; m > 0 && size_t(m) < cap - at && i < d.alarmCount && i < kAlarmSlots; ++i) {
      at += size_t(m);
      m = std::snprintf(out + at, cap - at, i ? ".%ld" : "%ld", long(d.alarms[i]));
    }
    if (m > 0 && size_t(m) < cap - at) {
      at += size_t(m);
      m = d.ringing ? std::snprintf(out + at, cap - at, ";ring=1") : 0;
      if (m >= 0 && size_t(m) < cap - at) at += size_t(m), len = at;
    }
    out[len] = 0;
  }
  if (d.pulse) {
    const int m = std::snprintf(out + len, cap - len, ";hr=1");
    if (m < 0 || size_t(m) >= cap - len) { out[len] = 0; return len; }
    len += size_t(m);
  }
  if (d.nav >= 0) {
    const int m = std::snprintf(out + len, cap - len, ";nav=%d", d.nav ? 1 : 0);
    if (m < 0 || size_t(m) >= cap - len) { out[len] = 0; return len; }
    len += size_t(m);
  }
  if (d.wifiRssi < 0) {
    const int m = std::snprintf(out + len, cap - len, ";wifi=%d", int(d.wifiRssi));
    if (m < 0 || size_t(m) >= cap - len) { out[len] = 0; return len; }
    len += size_t(m);
  }
  if (d.mic) {
    const int m = std::snprintf(out + len, cap - len, ";snd=%x", unsigned(d.soundMask & kSoundMaskAll));
    if (m < 0 || size_t(m) >= cap - len) { out[len] = 0; return len; }
    len += size_t(m);
  }
  if (d.mic && d.heard >= 1 && d.heard <= kSoundCount && d.heardAgeS <= 600) {
    const int m = std::snprintf(out + len, cap - len, ";heard=%s:%u", soundAgentName(d.heard), unsigned(d.heardAgeS));
    if (m < 0 || size_t(m) >= cap - len) { out[len] = 0; return len; }
    len += size_t(m);
  }
  if (d.locValid) {
    char lat[16], lon[16];
    detail::formatE7(lat, sizeof lat, d.latE7);
    detail::formatE7(lon, sizeof lon, d.lonE7);
    char age[12] = "";   // the age goes with the position or not at all: an old one must not look new
    if (d.locAgeS >= 10) std::snprintf(age, sizeof age, ";lage=%u", unsigned(d.locAgeS));
    const int m = std::snprintf(out + len, cap - len, ";loc=%s,%s,%u%s", lat, lon, unsigned(d.accM), age);
    if (m < 0 || size_t(m) >= cap - len) { out[len] = 0; return len; }
    len += size_t(m);
  }
  if (d.practice) {
    const int m = std::snprintf(out + len, cap - len, ";prac=1");
    if (m < 0 || size_t(m) >= cap - len) { out[len] = 0; return len; }
    len += size_t(m);
  }
  return len;
}

// ---------------- BLE setup (section 3) ----------------
enum class SetupCode : uint8_t { Ok = 0, WindowClosed = 1, Frame = 2, Crc = 3, Invalid = 4, TooBig = 5, Storage = 6 };

constexpr size_t kSetupMaxBlob = 3072, kSetupMinBlob = 8;
constexpr uint8_t kSetupBegin = 0x01, kSetupData = 0x02, kSetupCommit = 0x03, kSetupAbort = 0x04;
constexpr size_t kSetupMaxDataPayload = 240;

enum class SetupStep : uint8_t { Continue = 0, Ready, Error, Aborted };

// Reassembles one blob from frames written to the SETUP characteristic. Ready = COMMIT after a
// complete transfer whose CRC matched; error() tells why on Error.
class SetupAssembler {
 public:
  SetupStep feed(const uint8_t* p, size_t n) {
    if (!p || n == 0) return fail(SetupCode::Frame);
    switch (p[0]) {
      case kSetupBegin: {
        reset();
        if (n != 7) return fail(SetupCode::Frame);
        const size_t len = size_t(p[1]) | (size_t(p[2]) << 8);
        if (len > kSetupMaxBlob) return fail(SetupCode::TooBig);
        if (len < kSetupMinBlob) return fail(SetupCode::Invalid);
        expected_ = len;
        crc_ = uint32_t(p[3]) | (uint32_t(p[4]) << 8) | (uint32_t(p[5]) << 16) | (uint32_t(p[6]) << 24);
        active_ = true;
        return SetupStep::Continue;
      }
      case kSetupData: {
        if (!active_ || n < 4 || n - 3 > kSetupMaxDataPayload) return fail(SetupCode::Frame);
        const size_t off = size_t(p[1]) | (size_t(p[2]) << 8);
        const size_t k = n - 3;
        if (off != got_) return fail(SetupCode::Frame);
        if (got_ + k > expected_) return fail(SetupCode::TooBig);
        std::memcpy(buf_ + got_, p + 3, k);
        got_ += k;
        return SetupStep::Continue;
      }
      case kSetupCommit: {
        if (!active_ || n != 1 || got_ != expected_) return fail(SetupCode::Frame);
        if (crc32(buf_, got_) != crc_) return fail(SetupCode::Crc);
        active_ = false;
        ready_ = true;
        return SetupStep::Ready;
      }
      case kSetupAbort:
        reset();
        return SetupStep::Aborted;
      default:
        return fail(SetupCode::Frame);
    }
  }
  // Also wipes what was received: a setup blob carries Wi-Fi passwords and the device token.
  void reset() {
    std::memset(buf_, 0, got_);
    active_ = ready_ = false;
    got_ = expected_ = 0;
    crc_ = 0;
  }
  bool active() const { return active_; }
  const uint8_t* blob() const { return ready_ ? buf_ : nullptr; }
  size_t size() const { return ready_ ? got_ : 0; }
  SetupCode error() const { return err_; }

 private:
  SetupStep fail(SetupCode c) {
    reset();
    err_ = c;
    return SetupStep::Error;
  }
  uint8_t buf_[kSetupMaxBlob] = {};
  size_t got_ = 0, expected_ = 0;
  uint32_t crc_ = 0;
  bool active_ = false, ready_ = false;
  SetupCode err_ = SetupCode::Ok;
};

constexpr uint8_t kMaxWifi = 3, kMaxContacts = 3;
constexpr size_t kSsidMax = 32, kPassMax = 64, kUrlMax = 120, kTokenMin = 32, kTokenMax = 128;
constexpr size_t kCaMin = 128, kCaMax = 2800, kNameMax = 32, kContactMax = 16;

enum SetupField : uint16_t {
  kHasWifi = 1u << 0, kHasUrl = 1u << 1, kHasToken = 1u << 2, kHasCa = 1u << 3, kHasProfile = 1u << 4,
  kHasFall = 1u << 5, kHasCloud = 1u << 6, kHasWrist = 1u << 7, kHasRate = 1u << 8, kHasName = 1u << 9,
  kHasQuiet = 1u << 10, kHasContacts = 1u << 11, kFactoryReset = 1u << 12,
};

struct WifiNet {
  char ssid[kSsidMax + 1] = {};
  char pass[kPassMax + 1] = {};
};

// Everything the wristband keeps between power cycles (NVS on the device). The phone writes the
// first-setup part; the agent and the keys change the preference part later.
struct StoredSettings {
  WifiNet wifi[kMaxWifi];
  uint8_t wifiCount = 0;
  char url[kUrlMax + 1] = {};       // "https://host[:port][/prefix]", endpoints are appended
  char token[kTokenMax + 1] = {};
  char ca[kCaMax + 1] = {};
  char name[kNameMax + 1] = {};
  char contacts[kMaxContacts][kContactMax + 1] = {};
  uint8_t contactCount = 0;
  // preferences (also changed by the agent / keys); 0xFF / 0 = "profile default"
  uint8_t profile = 1, fallMode = 0, cloud = 0, wrist = 0, quiet = 0, volume = 0xFF, obstacle = 1;
  uint8_t soundWatch = 0;           // voice PoC: listen for smoke alarm / siren / horn / doorbell
  uint16_t rateWpm = 0;
};

// Has what the device needs to talk to the server itself (a Wi-Fi network is checked separately).
inline bool serverConfigured(const StoredSettings& s) {
  return std::strncmp(s.url, "https://", 8) == 0 && std::strlen(s.token) >= kTokenMin && std::strlen(s.ca) >= kCaMin;
}

// What the watch remembers of a server that tells the tries of one alarm apart by their number (reply header X-Sos-Id): a
// mark of its address, so that another server counts as unknown until it says so itself. FNV-1a; never 0 or kNoSosIds.
constexpr uint32_t kNoSosIds = 1;   // it answered without the header
constexpr uint32_t serverMark(const char* url) {
  uint32_t h = 2166136261u;
  for (; *url; ++url) h = (h ^ uint8_t(*url)) * 16777619u;
  return h > kNoSosIds ? h : 2;
}

// One parsed blob: only the fields it carried (`present`), not yet merged.
struct SetupData {
  uint16_t present = 0;
  StoredSettings v;
  bool contactsClear = false;
};

namespace detail {
inline bool printableAscii(const uint8_t* p, size_t n) {
  for (size_t i = 0; i < n; ++i) if (p[i] < 0x21 || p[i] > 0x7E) return false;
  return true;
}
inline bool noControl(const uint8_t* p, size_t n) {   // UTF-8 text: no NUL / control bytes
  for (size_t i = 0; i < n; ++i) if (p[i] < 0x20 || p[i] == 0x7F) return false;
  return true;
}
inline bool contains(const uint8_t* p, size_t n, const char* needle) {
  const size_t m = std::strlen(needle);
  for (size_t i = 0; i + m <= n; ++i) if (std::memcmp(p + i, needle, m) == 0) return true;
  return false;
}
inline bool e164(const uint8_t* p, size_t n) {
  if (n < 8 || n > 16 || p[0] != '+' || p[1] < '1' || p[1] > '9') return false;
  for (size_t i = 2; i < n; ++i) if (p[i] < '0' || p[i] > '9') return false;
  return true;
}
inline void copyText(char* dst, const uint8_t* p, size_t n) {
  std::memcpy(dst, p, n);
  dst[n] = 0;
}
}  // namespace detail

// Validates the whole blob first; out is only meaningful on Ok. Rules: TLV table in section 3.2.
inline SetupCode parseSetupBlob(const uint8_t* b, size_t len, SetupData& out) {
  out = SetupData{};
  if (!b || len < 4 || len > kSetupMaxBlob) return len > kSetupMaxBlob ? SetupCode::TooBig : SetupCode::Invalid;
  if (std::memcmp(b, "RST1", 4) != 0) return SetupCode::Invalid;
  size_t i = 4;
  bool pendingSsid = false;
  while (i < len) {
    if (len - i < 3) return SetupCode::Invalid;
    const uint8_t type = b[i];
    const size_t n = size_t(b[i + 1]) | (size_t(b[i + 2]) << 8);
    i += 3;
    if (n > len - i) return SetupCode::Invalid;
    const uint8_t* v = b + i;
    i += n;
    if (pendingSsid && type != 0x02) return SetupCode::Invalid;   // an SSID must be followed by its password
    StoredSettings& s = out.v;
    switch (type) {
      case 0x01:
        if (n < 1 || n > kSsidMax || !detail::noControl(v, n) || s.wifiCount >= kMaxWifi) return SetupCode::Invalid;
        detail::copyText(s.wifi[s.wifiCount].ssid, v, n);
        pendingSsid = true;
        break;
      case 0x02:
        if (!pendingSsid || (n != 0 && (n < 8 || n > kPassMax)) || !detail::noControl(v, n)) return SetupCode::Invalid;
        detail::copyText(s.wifi[s.wifiCount].pass, v, n);
        ++s.wifiCount;
        pendingSsid = false;
        out.present |= kHasWifi;
        break;
      case 0x10:
        if (n < 9 || n > kUrlMax || std::memcmp(v, "https://", 8) != 0 || v[n - 1] == '/' || !detail::printableAscii(v, n))
          return SetupCode::Invalid;
        detail::copyText(s.url, v, n);
        out.present |= kHasUrl;
        break;
      case 0x11:
        if (n < kTokenMin || n > kTokenMax || !detail::printableAscii(v, n)) return SetupCode::Invalid;
        detail::copyText(s.token, v, n);
        out.present |= kHasToken;
        break;
      case 0x12:
        if (n < kCaMin || n > kCaMax || !detail::contains(v, n, "-----BEGIN CERTIFICATE-----")) return SetupCode::Invalid;
        for (size_t k = 0; k < n; ++k) if (v[k] == 0) return SetupCode::Invalid;
        detail::copyText(s.ca, v, n);
        out.present |= kHasCa;
        break;
      case 0x20: if (n != 1 || v[0] > 3) return SetupCode::Invalid; s.profile = v[0]; out.present |= kHasProfile; break;
      case 0x21: if (n != 1 || v[0] > 2) return SetupCode::Invalid; s.fallMode = v[0]; out.present |= kHasFall; break;
      case 0x22: if (n != 1 || v[0] > 1) return SetupCode::Invalid; s.cloud = v[0]; out.present |= kHasCloud; break;
      case 0x23: if (n != 1 || v[0] > 1) return SetupCode::Invalid; s.wrist = v[0]; out.present |= kHasWrist; break;
      case 0x24: {
        if (n != 2) return SetupCode::Invalid;
        const uint16_t r = uint16_t(v[0] | (v[1] << 8));
        if (r < 100 || r > 300) return SetupCode::Invalid;
        s.rateWpm = r;
        out.present |= kHasRate;
        break;
      }
      case 0x25:
        if (n > kNameMax || !detail::noControl(v, n)) return SetupCode::Invalid;
        detail::copyText(s.name, v, n);
        out.present |= kHasName;
        break;
      case 0x26: if (n != 1 || v[0] > 1) return SetupCode::Invalid; s.quiet = v[0]; out.present |= kHasQuiet; break;
      case 0x30:
        if (!detail::e164(v, n) || s.contactCount >= kMaxContacts) return SetupCode::Invalid;
        detail::copyText(s.contacts[s.contactCount++], v, n);
        out.present |= kHasContacts;
        break;
      case 0x31:
        if (n != 0) return SetupCode::Invalid;
        out.contactsClear = true;
        out.present |= kHasContacts;
        break;
      case 0x7F:
        if (n != 0) return SetupCode::Invalid;
        out.present |= kFactoryReset;
        break;
      default:
        return SetupCode::Invalid;   // unknown type: a newer phone app needs "RST2"
    }
  }
  if (pendingSsid) return SetupCode::Invalid;
  if (out.present == 0) return SetupCode::Invalid;
  return SetupCode::Ok;
}

// Field present -> replaces the stored one; Wi-Fi list and contact list are replaced as a whole.
inline void mergeSetup(StoredSettings& s, const SetupData& d) {
  if (d.present & kFactoryReset) s = StoredSettings{};
  const StoredSettings& v = d.v;
  if (d.present & kHasWifi) {
    for (uint8_t i = 0; i < kMaxWifi; ++i) s.wifi[i] = i < v.wifiCount ? v.wifi[i] : WifiNet{};
    s.wifiCount = v.wifiCount;
  }
  if (d.present & kHasUrl) std::memcpy(s.url, v.url, sizeof s.url);
  if (d.present & kHasToken) std::memcpy(s.token, v.token, sizeof s.token);
  if (d.present & kHasCa) std::memcpy(s.ca, v.ca, sizeof s.ca);
  if (d.present & kHasName) std::memcpy(s.name, v.name, sizeof s.name);
  if (d.present & kHasProfile) {
    s.profile = v.profile;
    s.volume = 0xFF;   // a new profile brings its own volume and speech rate
    s.rateWpm = 0;
  }
  if (d.present & kHasFall) s.fallMode = v.fallMode;
  if (d.present & kHasCloud) s.cloud = v.cloud;
  if (d.present & kHasWrist) s.wrist = v.wrist;
  if (d.present & kHasRate) s.rateWpm = v.rateWpm;
  if (d.present & kHasQuiet) s.quiet = v.quiet;
  if (d.present & kHasContacts) {
    for (uint8_t i = 0; i < kMaxContacts; ++i) {
      if (i < v.contactCount) std::memcpy(s.contacts[i], v.contacts[i], sizeof s.contacts[i]);
      else s.contacts[i][0] = 0;
    }
    s.contactCount = v.contactCount;
  }
}

// ---------------- SOS request body (section 4.3) ----------------
enum class SosKind : uint8_t { Manual = 0, Fall, Voice };
constexpr const char* sosKindName(SosKind k) { return k == SosKind::Fall ? "fall" : k == SosKind::Voice ? "voice" : "sos"; }

struct SosRequest {
  SosKind kind = SosKind::Manual;
  uint32_t id = 0;       // section 4.3: the same number for every try of one alarm; 0 = none
  const StoredSettings* settings = nullptr;   // name + contacts
  const char* profileApi = "yetiskin";
  uint16_t batteryMv = 0;
  bool usb = false;
  bool locValid = false;
  int32_t latE7 = 0, lonE7 = 0;
  uint16_t accM = 0, ageS = 0;
  bool follow = false;   // section 4.20: the position that was missing from the alert, not a new alert
  struct Ap { uint8_t bssid[6]; int8_t rssi; };
  const Ap* aps = nullptr;
  uint8_t apCount = 0;
};

namespace detail {
// JSON string body with the escapes JSON needs; UTF-8 passes through.
inline size_t jsonString(char* out, size_t cap, const char* s) {
  size_t n = 0;
  auto put = [&](char c) { if (n + 1 < cap) out[n] = c; ++n; };
  put('"');
  for (const char* p = s; p && *p; ++p) {
    const unsigned char c = (unsigned char)*p;
    if (c == '"' || c == '\\') { put('\\'); put(char(c)); }
    else if (c < 0x20) {
      char esc[8];
      std::snprintf(esc, sizeof esc, "\\u%04x", unsigned(c));
      for (const char* e = esc; *e; ++e) put(*e);
    } else put(char(c));
  }
  put('"');
  if (cap) out[n < cap ? n : cap - 1] = 0;
  return n;
}
}  // namespace detail

// Returns the JSON length, or 0 when it does not fit in cap (the body must never be cut).
inline size_t formatSosJson(const SosRequest& r, char* out, size_t cap) {
  if (!out || cap < 2) return 0;
  size_t n = 0;
  bool overflow = false;
  auto app = [&](const char* fmt, auto... args) {
    if (overflow) return;
    const int m = std::snprintf(out + n, cap - n, fmt, args...);
    if (m < 0 || size_t(m) >= cap - n) { overflow = true; return; }
    n += size_t(m);
  };
  auto lit = [&](const char* s) { app("%s", s); };
  auto appStr = [&](const char* s) {
    if (overflow) return;
    const size_t m = detail::jsonString(out + n, cap - n, s);
    if (m >= cap - n) { overflow = true; return; }
    n += m;
  };
  app("{\"kind\":\"%s\",\"name\":", sosKindName(r.kind));
  appStr(r.settings ? r.settings->name : "");
  lit(",\"contacts\":[");
  for (uint8_t i = 0; r.settings && i < r.settings->contactCount; ++i) {
    if (i) lit(",");
    appStr(r.settings->contacts[i]);
  }
  app("],\"battery_mv\":%u,\"usb\":%s,\"profile\":", unsigned(r.batteryMv), r.usb ? "true" : "false");
  appStr(r.profileApi ? r.profileApi : "yetiskin");
  if (r.id) app(",\"id\":\"%06x\"", unsigned(r.id));
  if (r.follow) lit(",\"follow\":true");
  if (r.locValid) {
    char lat[16], lon[16];
    detail::formatE7(lat, sizeof lat, r.latE7);
    detail::formatE7(lon, sizeof lon, r.lonE7);
    app(",\"loc\":{\"lat\":%s,\"lon\":%s,\"acc_m\":%u,\"age_s\":%u}", lat, lon, unsigned(r.accM), unsigned(r.ageS));
  }
  if (r.aps && r.apCount) {
    lit(",\"wifi\":[");
    for (uint8_t i = 0; i < r.apCount && i < 8; ++i) {
      const uint8_t* b = r.aps[i].bssid;
      app("%s{\"bssid\":\"%02x:%02x:%02x:%02x:%02x:%02x\",\"rssi\":%d}", i ? "," : "", b[0], b[1], b[2], b[3], b[4], b[5],
          int(r.aps[i].rssi));
    }
    lit("]");
  }
  lit("}");
  if (overflow) { out[0] = 0; return 0; }
  return n;
}

// X-Sos-Status header -> result
enum class SosResult : uint8_t { Sent = 0, Partial, Failed, NotConfigured, RateLimited, Network };
inline SosResult parseSosStatus(const char* s) {
  if (!s) return SosResult::Failed;
  if (!std::strcmp(s, "sent")) return SosResult::Sent;
  if (!std::strcmp(s, "partial")) return SosResult::Partial;
  if (!std::strcmp(s, "not_configured")) return SosResult::NotConfigured;
  if (!std::strcmp(s, "rate_limited")) return SosResult::RateLimited;
  return SosResult::Failed;
}

// ---------------- /v1/glass (floor scan for broken glass) ----------------
// X-Glass-Status -> result. Anything unknown is Unavailable (never "nothing there").
enum class GlassStatus : uint8_t { Found = 0, None, NoFloor, Dark, NoConsent, Unavailable };
inline GlassStatus parseGlassStatus(const char* s) {
  if (!s) return GlassStatus::Unavailable;
  if (!std::strcmp(s, "found")) return GlassStatus::Found;
  if (!std::strcmp(s, "none")) return GlassStatus::None;
  if (!std::strcmp(s, "no_floor")) return GlassStatus::NoFloor;
  if (!std::strcmp(s, "dark")) return GlassStatus::Dark;
  if (!std::strcmp(s, "no_consent")) return GlassStatus::NoConsent;
  return GlassStatus::Unavailable;
}

constexpr uint8_t kGlassMaxFrames = 3;
constexpr uint8_t kGlassMaxTargets = haptics::HapticPointer::kMaxTargets;

struct GlassTargets {
  haptics::PointerTarget items[kGlassMaxTargets];
  uint8_t count = 0;
  uint8_t skipped = 0;   // malformed entries
};

// "45:80:s;-30:150:l;90:0:s" -> targets in order (the server sends the nearest first). Each entry is
// az (-180..180) : cm (0..999, 0 = unknown) : s|l. A malformed entry is skipped, never guessed.
inline GlassTargets parseGlassTargets(const char* s) {
  GlassTargets out;
  if (!s) return out;
  const size_t len = std::strlen(s);
  if (len > 160) {
    out.skipped = 1;
    return out;
  }
  size_t i = 0;
  while (i < len) {
    while (i < len && (s[i] == ' ' || s[i] == ';')) ++i;
    if (i >= len) break;
    const size_t start = i;
    while (i < len && s[i] != ';') ++i;
    size_t end = i;
    while (end > start && s[end - 1] == ' ') --end;
    const char* t = s + start;
    const size_t n = end - start;
    // az
    size_t k = 0;
    bool neg = false, ok = n >= 5;
    if (ok && t[k] == '-') { neg = true; ++k; }
    int32_t az = 0, cm = 0;
    size_t digits = 0;
    while (ok && k < n && t[k] >= '0' && t[k] <= '9' && digits < 4) { az = az * 10 + (t[k++] - '0'); ++digits; }
    ok = ok && digits > 0 && k < n && t[k] == ':' && az <= 180;
    ++k;
    digits = 0;
    while (ok && k < n && t[k] >= '0' && t[k] <= '9' && digits < 4) { cm = cm * 10 + (t[k++] - '0'); ++digits; }
    ok = ok && digits > 0 && cm <= 999 && k + 2 == n && t[k] == ':' && (t[k + 1] == 's' || t[k + 1] == 'l');
    if (!ok || out.count >= kGlassMaxTargets) {
      if (out.skipped < 255) ++out.skipped;
      continue;
    }
    haptics::PointerTarget& p = out.items[out.count++];
    p.azimuthDeg = int16_t(neg ? -az : az);
    p.distanceCm = uint16_t(cm);
    p.large = t[k + 1] == 'l';
  }
  return out;
}

// X-Glass-Pose: one camera->world 3x3 rotation per frame, row-major, 4 decimals, frames split by ';'.
// Fixed point only (the server refuses exponents). 0 = does not fit.
inline size_t formatGlassPose(const sensors::Mat3f* r, uint8_t frames, char* out, size_t cap) {
  if (!out || cap == 0) return 0;
  out[0] = 0;
  if (!r || frames == 0 || frames > kGlassMaxFrames) return 0;
  size_t n = 0;
  for (uint8_t f = 0; f < frames; ++f) {
    for (uint8_t i = 0; i < 9; ++i) {
      float v = r[f].m[i / 3][i % 3];
      if (!(v == v)) v = 0.0f;              // NaN
      if (v > 1.0f) v = 1.0f;               // a rotation entry; clamp rounding noise
      if (v < -1.0f) v = -1.0f;
      const long q = long(v * 10000.0f + (v < 0 ? -0.5f : 0.5f));
      const long a = q < 0 ? -q : q;
      const int w = std::snprintf(out + n, cap - n, "%s%s%ld.%04ld", i ? "," : (f ? ";" : ""), q < 0 ? "-" : "",
                                  a / 10000, a % 10000);
      if (w < 0 || size_t(w) >= cap - n) { out[0] = 0; return 0; }
      n += size_t(w);
    }
  }
  return n;
}

// X-Glass-Camera: "hfov=54,vfov=41,h=100" (degrees, degrees, centimetres above the floor).
inline size_t formatGlassCamera(float hfovDeg, float vfovDeg, uint16_t heightCm, char* out, size_t cap) {
  if (!out || cap == 0) return 0;
  const int w = std::snprintf(out, cap, "hfov=%d,vfov=%d,h=%u", int(hfovDeg + 0.5f), int(vfovDeg + 0.5f),
                              unsigned(heightCm));
  if (w < 0 || size_t(w) >= cap) { out[0] = 0; return 0; }
  return size_t(w);
}

}  // namespace rehber::poc::agent
