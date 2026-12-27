#include "PocSettings.h"
#include <Preferences.h>
#include <freertos/FreeRTOS.h>
#include <freertos/semphr.h>
#include "Config.h"
#include "../../poc/FactoryWipe.h"

namespace poc_settings {
namespace {
namespace agent = rehber::poc::agent;

// NVS layout (namespace "rehber"). Strings are stored as blobs including their NUL, so an empty value
// (factory reset) is still a key that overrides the build default. Byte 0 of "prefs" is its layout version.
constexpr const char* kNs = "rehber";
constexpr uint8_t kPrefsVersion = 2;   // 2: + sound watch (byte 10); version 1 (10 bytes) still loads
constexpr size_t kPrefsLen = 11, kPrefsLenV1 = 10;
constexpr size_t kWifiLen = 1 + sizeof(Settings::wifi);
constexpr size_t kContactsLen = 1 + sizeof(Settings::contacts);
constexpr const char* kSetupBootKey = "sboot";  // takeSetupBoot / setSetupBoot, outside the groups
constexpr const char* kAlarmKey = "alm";         // the alarm clock's table, outside the groups
constexpr const char* kRemindKey = "rem";        // the reminders over a restart on purpose, outside the groups
constexpr const char* kSosKey = "sos";           // an SOS in progress (keepSos), outside the groups
constexpr const char* kSosIdKey = "sid";         // the server that knows an SOS by its number (sosIdServer), outside the groups
constexpr const char* kHapticCalKey = "hcal";   // PocHaptic calibration (loadHapticCal), outside the groups
constexpr const char* kSoundMaskKey = "snd";     // sound recognition mask (soundMask), outside the groups
constexpr const char* kHapticThresholdKey = "hthr";   // vibration calibration (hapticThreshold), outside the groups
constexpr const char* kSpeedKey = "spd";         // answer speed (fastAnswers), outside the groups

Settings s_;
SemaphoreHandle_t mtx_ = nullptr;
uint8_t savedPrefs_[kPrefsLen] = {};
bool havePrefs_ = false;
uint16_t soundMask_ = agent::kSoundMaskDefault;
uint16_t savedSoundMask_ = agent::kSoundMaskDefault;   // in NVS (an absent key reads as the default)
bool fast_ = false;
uint32_t sosIdServer_ = 0;                              // as in NVS
bool savedFast_ = false;                                // in NVS (an absent key reads as careful)

template <size_t N>
void copyIfFits(char (&dst)[N], const char* src, size_t minLen) {
  const size_t n = strlen(src);
  if (n >= minLen && n < N) memcpy(dst, src, n + 1);
}

uint8_t clampU8(int v, int hi, uint8_t fallback) { return v >= 0 && v <= hi ? uint8_t(v) : fallback; }

// Build defaults (Config.h / ConfigPrivate.h): what a device never set up by a phone uses.
void seedDefaults(Settings& s) {
  static const Settings kEmpty{};   // constant-initialised (flash): no 3.5 kB temporary on the stack
  s = kEmpty;
  const size_t ssid = strlen(REHBER_WIFI_SSID), pass = strlen(REHBER_WIFI_PASS);
  if (ssid >= 1 && ssid <= agent::kSsidMax && (pass == 0 || (pass >= 8 && pass <= agent::kPassMax))) {
    memcpy(s.wifi[0].ssid, REHBER_WIFI_SSID, ssid + 1);
    memcpy(s.wifi[0].pass, REHBER_WIFI_PASS, pass + 1);
    s.wifiCount = 1;
  }
  // Base URL; older ConfigPrivate.h files carry the full ".../v1/read".
  const char* url = REHBER_URL;
  size_t n = strlen(url);
  static constexpr char kRead[] = "/v1/read";
  if (n >= sizeof kRead - 1 && strcmp(url + n - (sizeof kRead - 1), kRead) == 0) n -= sizeof kRead - 1;
  while (n > 8 && url[n - 1] == '/') --n;
  if (n >= 9 && n <= agent::kUrlMax && strncmp(url, "https://", 8) == 0) {
    memcpy(s.url, url, n);
    s.url[n] = 0;
  }
  copyIfFits(s.token, REHBER_TOKEN, agent::kTokenMin);
  copyIfFits(s.ca, REHBER_ROOT_CA, agent::kCaMin);   // a PEM longer than 2800 bytes does not fit: not used
  s.profile = clampU8(REHBER_POC_PROFILE, 3, 1);
  s.fallMode = clampU8(REHBER_POC_FALL_MODE, 2, 0);
  s.obstacle = REHBER_POC_OBSTACLE ? 1 : 0;
}

void packPrefs(const Settings& s, uint8_t b[kPrefsLen]) {
  b[0] = kPrefsVersion;
  b[1] = s.profile;
  b[2] = s.fallMode;
  b[3] = s.cloud;
  b[4] = s.wrist;
  b[5] = s.quiet;
  b[6] = s.volume;
  b[7] = s.obstacle;
  b[8] = uint8_t(s.rateWpm & 0xFF);
  b[9] = uint8_t(s.rateWpm >> 8);
  b[10] = s.soundWatch;
}

void unpackPrefs(const uint8_t b[kPrefsLen], Settings& s) {
  s.profile = b[1] <= 3 ? b[1] : 1;
  s.fallMode = b[2] <= 2 ? b[2] : 0;
  s.cloud = b[3] ? 1 : 0;
  s.wrist = b[4] ? 1 : 0;
  s.quiet = b[5] ? 1 : 0;
  s.volume = b[6] <= 2 ? b[6] : 0xFF;
  s.obstacle = b[7] ? 1 : 0;
  const uint16_t r = uint16_t(b[8] | (b[9] << 8));
  s.rateWpm = r >= 100 && r <= 300 ? r : 0;
  s.soundWatch = b[0] >= 2 && b[10] ? 1 : 0;
}

// A NUL-terminated string blob of at most N bytes, read in place (no stack copy: the CA is 2.8 kB and this
// runs on the 8 kB loop task). Absent: dst keeps the build default. Malformed: dst becomes empty.
template <size_t N>
bool loadString(Preferences& p, const char* key, char (&dst)[N]) {
  const size_t n = p.getBytesLength(key);
  if (n == 0) return false;
  if (n > N || p.getBytes(key, dst, n) != n || dst[n - 1] != 0 || strlen(dst) != n - 1) {
    memset(dst, 0, N);
    return false;
  }
  return true;
}

bool saveString(Preferences& p, const char* key, const char* v) {
  const size_t n = strlen(v) + 1;
  return p.putBytes(key, v, n) == n;
}

bool writeSoundMask(Preferences& p) {
  if (soundMask_ == savedSoundMask_) return true;
  if (p.putUShort(kSoundMaskKey, soundMask_) != sizeof(uint16_t)) return false;
  savedSoundMask_ = soundMask_;
  return true;
}

bool writeSpeed(Preferences& p) {
  if (fast_ == savedFast_) return true;
  if (p.putUChar(kSpeedKey, fast_ ? 1 : 0) != 1) return false;
  savedFast_ = fast_;
  return true;
}

bool writePrefs(Preferences& p) {
  uint8_t b[kPrefsLen];
  packPrefs(s_, b);
  if (havePrefs_ && memcmp(b, savedPrefs_, kPrefsLen) == 0) return true;
  if (p.putBytes("prefs", b, kPrefsLen) != kPrefsLen) return false;
  memcpy(savedPrefs_, b, kPrefsLen);
  havePrefs_ = true;
  return true;
}
}  // namespace

uint8_t begin() {
  if (!mtx_) mtx_ = xSemaphoreCreateMutex();
  lock();
  Settings& s = s_;
  seedDefaults(s);
  uint8_t groups = 0;
  Preferences p;
  bool clean = true;
  if (p.begin(kNs, true)) {
    clean = !p.isKey(rehber::poc::kWipeKey);
    p.end();
  }
  if (!clean && p.begin(kNs, false)) {   // the power went during a factory reset: finish it before anything is read
    clean = rehber::poc::finishWipe(p);
    p.end();
  }
  if (clean && p.begin(kNs, true)) {   // read-only open fails when the namespace was never written
    uint8_t w[kWifiLen];
    if (p.getBytesLength("wifi") == kWifiLen && p.getBytes("wifi", w, kWifiLen) == kWifiLen && w[0] <= agent::kMaxWifi) {
      s.wifiCount = w[0];
      memcpy(s.wifi, w + 1, sizeof s.wifi);
      for (agent::WifiNet& net : s.wifi) {   // never trust a terminator from flash
        net.ssid[agent::kSsidMax] = 0;
        net.pass[agent::kPassMax] = 0;
      }
      ++groups;
    }
    memset(w, 0, sizeof w);   // passwords off the stack
    if (loadString(p, "url", s.url)) ++groups;
    if (loadString(p, "tok", s.token)) ++groups;
    if (loadString(p, "ca", s.ca)) ++groups;
    if (loadString(p, "name", s.name)) ++groups;
    uint8_t c[kContactsLen];
    if (p.getBytesLength("ct") == kContactsLen && p.getBytes("ct", c, kContactsLen) == kContactsLen &&
        c[0] <= agent::kMaxContacts) {
      s.contactCount = c[0];
      memcpy(s.contacts, c + 1, sizeof s.contacts);
      for (auto& ct : s.contacts) ct[agent::kContactMax] = 0;
      ++groups;
    }
    uint8_t b[kPrefsLen] = {};
    const size_t n = p.getBytesLength("prefs");
    if ((n == kPrefsLen || n == kPrefsLenV1) && p.getBytes("prefs", b, n) == n &&
        ((n == kPrefsLen && b[0] == kPrefsVersion) || (n == kPrefsLenV1 && b[0] == 1))) {
      unpackPrefs(b, s);
      if (n == kPrefsLen) {
        memcpy(savedPrefs_, b, kPrefsLen);
        havePrefs_ = true;   // a version-1 record is rewritten in the new layout on the next save
      }
      ++groups;
    }
    savedSoundMask_ = p.getUShort(kSoundMaskKey, agent::kSoundMaskDefault);
    soundMask_ = uint16_t(savedSoundMask_ & agent::kSoundMaskAll);
    savedFast_ = p.getUChar(kSpeedKey, 0) == 1;
    fast_ = savedFast_;
    sosIdServer_ = p.getUInt(kSosIdKey, 0);
    p.end();
  }
  unlock();
  return groups;
}

Settings& get() { return s_; }

void lock() {
  if (mtx_) xSemaphoreTake(mtx_, portMAX_DELAY);
}

void unlock() {
  if (mtx_) xSemaphoreGive(mtx_);
}

static bool writeAll(Preferences& p) {
  uint8_t w[kWifiLen];
  w[0] = s_.wifiCount;
  memcpy(w + 1, s_.wifi, sizeof s_.wifi);
  bool ok = p.putBytes("wifi", w, kWifiLen) == kWifiLen;
  memset(w, 0, sizeof w);
  ok = saveString(p, "url", s_.url) && ok;
  ok = saveString(p, "tok", s_.token) && ok;
  ok = saveString(p, "ca", s_.ca) && ok;
  ok = saveString(p, "name", s_.name) && ok;
  uint8_t c[kContactsLen];
  c[0] = s_.contactCount;
  memcpy(c + 1, s_.contacts, sizeof s_.contacts);
  ok = p.putBytes("ct", c, kContactsLen) == kContactsLen && ok;
  ok = writePrefs(p) && ok;
  ok = writeSoundMask(p) && ok;
  ok = writeSpeed(p) && ok;
  return ok;
}

// The keys are gone: absent ones read as the defaults, and everything has to be written again.
static void forgetSaved() {
  savedSoundMask_ = agent::kSoundMaskDefault;
  savedFast_ = false;
  sosIdServer_ = 0;
  havePrefs_ = false;
}

bool save() {
  Preferences p;
  if (!p.begin(kNs, false)) return false;
  bool ok = true;
  if (p.isKey(rehber::poc::kWipeKey)) {   // a factory reset that could not delete everything: first that, or the next boot
    forgetSaved();                        // would delete what is written here
    ok = rehber::poc::finishWipe(p);
  }
  ok = ok && writeAll(p);
  p.end();
  return ok;
}

bool resetAndSave() {
  Preferences p;
  if (!p.begin(kNs, false)) return false;
  soundMask_ = agent::kSoundMaskDefault;
  fast_ = false;
  forgetSaved();
  const bool ok = rehber::poc::wipeAndWrite(p, writeAll);
  p.end();
  return ok;
}

bool savePrefs() {
  uint8_t b[kPrefsLen];
  packPrefs(s_, b);
  if (havePrefs_ && memcmp(b, savedPrefs_, kPrefsLen) == 0 && soundMask_ == savedSoundMask_ && fast_ == savedFast_) {
    return true;   // no flash write, no NVS open
  }
  Preferences p;
  if (!p.begin(kNs, false)) return false;
  const bool prefsOk = writePrefs(p);
  const bool maskOk = writeSoundMask(p);
  const bool speedOk = writeSpeed(p);
  p.end();
  return prefsOk && maskOk && speedOk;
}

uint16_t soundMask() { return soundMask_; }

void setSoundMask(uint16_t mask) { soundMask_ = uint16_t(mask & agent::kSoundMaskAll); }

bool fastAnswers() { return fast_; }

void setFastAnswers(bool fast) { fast_ = fast; }

bool loadHapticCal(uint8_t* out, size_t len) {
  if (!out || !len) return false;
  Preferences p;
  if (!p.begin(kNs, true)) return false;   // namespace never written
  const bool ok = p.getBytesLength(kHapticCalKey) == len && p.getBytes(kHapticCalKey, out, len) == len;
  p.end();
  return ok;
}

// "Start in setup mode next time" (RehberPoc.ino: daily mode has no Bluetooth, so a setup asked for at run time
// restarts the board). Its own NVS key, read once and cleared at boot.
bool takeSetupBoot() {
  Preferences p;
  if (!p.begin(kNs, false)) return false;
  const bool set = p.getUChar(kSetupBootKey, 0) != 0;
  if (set) p.remove(kSetupBootKey);
  p.end();
  return set;
}

bool setSetupBoot() {
  Preferences p;
  if (!p.begin(kNs, false)) return false;
  const bool ok = p.putUChar(kSetupBootKey, 1) == 1;
  p.end();
  return ok;
}

uint32_t keptSos() {
  Preferences p;
  if (!p.begin(kNs, true)) return 0;   // namespace never written
  uint32_t v = p.getUInt(kSosKey, 0);
  if (!v) v = p.getUChar(kSosKey, 0);   // from a program before 27 Dec 2026: one byte, without the event's number
  p.end();
  return v;
}

bool keepSos(uint32_t record) {
  Preferences p;
  if (!p.begin(kNs, false)) return false;
  const bool ok = record ? p.putUInt(kSosKey, record) == 4 || (p.remove(kSosKey) && p.putUInt(kSosKey, record) == 4)   // over the byte
                         : (!p.isKey(kSosKey) || p.remove(kSosKey));
  p.end();
  return ok;
}

uint32_t sosIdServer() { return sosIdServer_; }

void keepSosIdServer(uint32_t mark) {
  if (mark == sosIdServer_) return;
  sosIdServer_ = mark;   // also when the flash refuses: it is not asked again in every step
  Preferences p;
  if (!p.begin(kNs, false)) return;
  p.putUInt(kSosIdKey, mark);
  p.end();
}

void loadAlarms(rehber::poc::AlarmTable& out) {
  out = rehber::poc::AlarmTable{};
  Preferences p;
  if (!p.begin(kNs, true)) return;   // namespace never written
  if (p.getBytesLength(kAlarmKey) == sizeof out && p.getBytes(kAlarmKey, &out, sizeof out) != sizeof out)
    out = rehber::poc::AlarmTable{};   // AlarmClock::load checks every entry
  p.end();
}

bool saveAlarms(const rehber::poc::AlarmTable& t) {
  Preferences p;
  if (!p.begin(kNs, false)) return false;
  const bool ok = p.putBytes(kAlarmKey, &t, sizeof t) == sizeof t;
  p.end();
  return ok;
}

void takeReminders(rehber::poc::agent::ReminderNote& out) {
  out = rehber::poc::agent::ReminderNote{};
  Preferences p;
  if (!p.begin(kNs, false)) return;
  if (p.isKey(kRemindKey)) {
    if (p.getBytesLength(kRemindKey) == sizeof out && p.getBytes(kRemindKey, &out, sizeof out) != sizeof out)
      out = rehber::poc::agent::ReminderNote{};
    p.remove(kRemindKey);   // a later reset has its own time: old minutes would be wrong
  }
  p.end();
}

bool keepReminders(const rehber::poc::agent::ReminderNote& n) {
  Preferences p;
  if (!p.begin(kNs, false)) return false;
  const bool ok = p.putBytes(kRemindKey, &n, sizeof n) == sizeof n;
  p.end();
  return ok;
}

uint16_t loadHapticThreshold() {
  Preferences p;
  if (!p.begin(kNs, true)) return 0;   // namespace never written
  const uint16_t v = p.getUShort(kHapticThresholdKey, 0);
  p.end();
  return v <= 1000 ? v : 0;
}

bool saveHapticThreshold(uint16_t permille) {
  if (permille > 1000) return false;
  Preferences p;
  if (!p.begin(kNs, false)) return false;
  const bool ok = p.putUShort(kHapticThresholdKey, permille) == sizeof(uint16_t);
  p.end();
  return ok;
}

bool saveHapticCal(const uint8_t* in, size_t len) {
  if (!in || !len) return false;
  Preferences p;
  if (!p.begin(kNs, false)) return false;
  const bool ok = p.putBytes(kHapticCalKey, in, len) == len;
  p.end();
  return ok;
}

}  // namespace poc_settings
