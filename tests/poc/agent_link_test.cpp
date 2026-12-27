// Phone-free contract on the wristband side (firmware/poc/AgentLink.h,
// docs/architecture/TELEFONSUZ_AJAN.md): X-Agent-Actions whitelist parser, X-Device-State,
// BLE setup frames + RST1 TLV blob + merge, SOS JSON body and status header, the live look's
// actions (live / speed / forget) and its X-Live-* reply headers.
#include "../../firmware/poc/AgentLink.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
using namespace rehber::poc::agent;
static unsigned checks = 0, cases = 0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);assert(v);}}while(0)

// ---- blob builder (what the Android SetupBlob does) ----
struct Blob {
  std::vector<uint8_t> b{'R', 'S', 'T', '1'};
  Blob& tlv(uint8_t t, const std::string& v) {
    b.push_back(t); b.push_back(uint8_t(v.size() & 0xFF)); b.push_back(uint8_t(v.size() >> 8));
    b.insert(b.end(), v.begin(), v.end());
    return *this;
  }
  Blob& u8(uint8_t t, uint8_t v) { return tlv(t, std::string(1, char(v))); }
  Blob& u16(uint8_t t, uint16_t v) { return tlv(t, std::string{char(v & 0xFF), char(v >> 8)}); }
};
static std::string ca() {
  return "-----BEGIN CERTIFICATE-----\n" + std::string(200, 'A') + "\n-----END CERTIFICATE-----\n";
}
static const std::string kToken = "0123456789abcdef0123456789abcdef";   // 32

static std::vector<std::vector<uint8_t>> frames(const std::vector<uint8_t>& blob, size_t payload) {
  std::vector<std::vector<uint8_t>> f;
  const uint32_t c = crc32(blob.data(), blob.size());
  f.push_back({0x01, uint8_t(blob.size()), uint8_t(blob.size() >> 8), uint8_t(c), uint8_t(c >> 8), uint8_t(c >> 16), uint8_t(c >> 24)});
  for (size_t off = 0; off < blob.size(); off += payload) {
    std::vector<uint8_t> d{0x02, uint8_t(off), uint8_t(off >> 8)};
    const size_t k = blob.size() - off < payload ? blob.size() - off : payload;
    d.insert(d.end(), blob.begin() + long(off), blob.begin() + long(off + k));
    f.push_back(d);
  }
  f.push_back({0x03});
  return f;
}

int main() {
  // ================= CRC32 =================
  {++cases;
   const char* v = "123456789";
   CHECK(crc32(reinterpret_cast<const uint8_t*>(v), 9) == 0xCBF43926u);
   CHECK(crc32(nullptr, 0) == 0);
   const uint8_t a[] = {1, 2, 3, 4, 5};
   CHECK(crc32Update(crc32(a, 2), a + 2, 3) == crc32(a, 5));}

  // ================= X-Agent-Actions =================
  {++cases;
   ActionList l = parseActions("quiet=1,volume=up,look");
   CHECK(l.count == 3 && l.skipped == 0);
   CHECK(l.items[0].kind == ActionKind::Quiet && l.items[0].value == 1 && isSetting(l.items[0].kind));
   CHECK(l.items[1].kind == ActionKind::Volume && l.items[1].value == kVolumeUp);
   CHECK(l.items[2].kind == ActionKind::Look && isFlow(l.items[2].kind));
   l = parseActions("profile=senior, rate=140 ,fall=auto,obstacle=0,cloud=1,volume=down,volume=2");
   CHECK(l.count == 7 && l.skipped == 0);
   CHECK(l.items[0].value == 2 && l.items[1].value == 140 && l.items[2].value == kFallAuto && l.items[3].value == 0);
   CHECK(l.items[4].kind == ActionKind::Cloud && l.items[5].value == kVolumeDown && l.items[6].value == 2);
   l = parseActions("alerts=1,alerts=0");
   CHECK(l.count == 2 && l.items[0].kind == ActionKind::Alerts && l.items[0].value == 1 && isSetting(ActionKind::Alerts));
   l = parseActions("read,light,seek,repeat,clock,status,sos,setup");
   CHECK(l.count == 8 && l.items[7].kind == ActionKind::Setup && l.items[6].kind == ActionKind::Sos);
   l = parseActions("stop");
   CHECK(l.count == 1 && l.items[0].kind == ActionKind::Stop && !isSetting(ActionKind::Stop) && !isFlow(ActionKind::Stop));}

  {++cases;   // whitelist: anything else is skipped, never guessed
   const char* bad[] = {"quiet=2", "quiet", "read=1", "volume=3", "volume=loud", "profile=admin", "rate=99", "rate=301",
                        "rate=1e3", "fall=maybe", "alerts=on", "alerts", "format=all", "READ", "re ad", "quiet=1=1", "=1", "look=", "unlock",
                        "obstacle=-1", "rate=00150x"};
   for (const char* b : bad) { ActionList l = parseActions(b); CHECK(l.count == 0 && l.skipped == 1); }
   ActionList l = parseActions("read,,  ,shell=rm,light");
   CHECK(l.count == 2 && l.skipped == 1 && l.items[1].kind == ActionKind::Light);
   l = parseActions("read,read,read,read,read,read,read,read,read,light");   // > 8
   CHECK(l.count == 8 && l.skipped == 2);
   std::string longest(201, 'a');
   l = parseActions(longest.c_str()); CHECK(l.count == 0 && l.skipped == 1);
   l = parseActions(nullptr); CHECK(l.count == 0 && l.skipped == 0);
   l = parseActions(""); CHECK(l.count == 0);
   l = parseActions("rate=0150"); CHECK(l.count == 1 && l.items[0].value == 150);
   // reminders (section 4.8): minutes 0..1440, applied on arrival, neither a setting nor a flow step
   l = parseActions("remind=10,remind=0,remind=1440,read");
   CHECK(l.count == 4 && l.skipped == 0 && l.items[0].kind == ActionKind::Remind && l.items[0].value == 10);
   CHECK(l.items[1].value == 0 && l.items[2].value == 1440 && l.items[3].kind == ActionKind::Read);
   CHECK(isImmediate(ActionKind::Remind) && !isSetting(ActionKind::Remind) && !isFlow(ActionKind::Remind));
   CHECK(isFlow(ActionKind::Dir) && !isImmediate(ActionKind::Read));
   l = parseActions("remind=1441,remind=-1,remind,remind=on,remind=000005");
   CHECK(l.count == 0 && l.skipped == 5);
   CHECK(std::strcmp(kReminderDueText, "hatırlatma zamanı") == 0);
   // the alarm clock (section 4.17): the number of AlarmClock.h, applied on arrival
   l = parseActions("alarmoff=0,alarm=186210,alarm=1440,alarmoff=1,alarmoff=184770,snooze=60");
   CHECK(l.count == 6 && l.skipped == 0 && l.items[1].kind == ActionKind::Alarm && l.items[1].value == 186210);
   CHECK(l.items[3].kind == ActionKind::AlarmOff && l.items[3].value == kAlarmOffRinging && l.items[5].value == 60);
   for (const char* bad : {"alarm=0", "alarm=1439", "alarm=194400", "alarm=0186210", "alarm", "alarmoff=2", "snooze=0", "snooze=61"}) {
     l = parseActions(bad); CHECK(l.count == 0 && l.skipped == 1); }
   for (ActionKind k : {ActionKind::Alarm, ActionKind::AlarmOff, ActionKind::Snooze}) CHECK(isImmediate(k) && !isSetting(k) && !isFlow(k));
   DeviceState d; char out[kStateCap];
   formatDeviceState(d, out, sizeof out); CHECK(std::strstr(out, ";alm=0") && !std::strstr(out, "ring="));
   d.alarmCount = 2; d.alarms[0] = 186210; d.alarms[1] = 10530; d.ringing = true;
   formatDeviceState(d, out, sizeof out); CHECK(std::strstr(out, ";alm=186210.10530;ring=1"));
   for (size_t cap = 1; cap < sizeof out; ++cap) {   // too little room: the whole list or none of it, never a cut number
     char small[kStateCap]; const size_t n = formatDeviceState(d, small, cap); CHECK(n < cap && std::strlen(small) == n);
     const char* a = std::strstr(small, "alm="); CHECK(!a || std::strstr(small, "alm=186210.10530")); }}

  // ================= X-Device-State =================
  {++cases;
   DeviceState d;
   d.batteryMv = 3870; d.profile = 2; d.quiet = true; d.volume = 1; d.rateWpm = 140; d.obstacle = -1; d.fall = true;
   d.cloud = true; d.alerts = true; d.wifiRssi = -61; d.phone = false; d.clockValid = true; d.haveAnswer = true; d.mic = true; d.contacts = 2;
   d.locValid = true; d.latE7 = 410123456; d.lonE7 = -289765432; d.accM = 25;
   char out[240];
   const size_t n = formatDeviceState(d, out, sizeof out);
   CHECK(n == std::strlen(out) && n <= 240);
   CHECK(std::string(out) ==
         "bat=3870;usb=0;low=0;prof=senior;quiet=1;vol=1;rate=140;obst=na;fall=1;cloud=1;alerts=1;ble=0;gps=0;clock=1;last=1;mic=1;"
         "contacts=2;rem=0;spd=c;live=0;fw=poc;alm=0;wifi=-61;snd=3f;loc=41.012345,-28.976543,25");
   for (const char* p = out; *p; ++p) CHECK(*p >= 0x20 && *p < 0x7F);   // ASCII header
   DeviceState off; off.obstacle = 0;
   formatDeviceState(off, out, sizeof out);
   CHECK(std::strstr(out, "obst=0") && !std::strstr(out, "wifi=") && !std::strstr(out, "loc="));
   char tiny[20];
   CHECK(formatDeviceState(d, tiny, sizeof tiny) == 0 && tiny[0] == 0);
   char mid[240];   // fits the base, not the location: the location is dropped, never cut
   const size_t m = formatDeviceState(d, mid, n - 10);
   CHECK(m == std::strlen(mid) && !std::strstr(mid, "loc=") && std::strstr(mid, "wifi=-61"));}

  // ================= setup frames =================
  std::vector<uint8_t> full;
  {Blob b; b.tlv(0x01, "EvAgi").tlv(0x02, "parola123").tlv(0x01, "Telefon").tlv(0x02, "")
          .tlv(0x10, "https://rehber.example.org:8443").tlv(0x11, kToken).tlv(0x12, ca())
          .u8(0x20, 2).u8(0x21, 1).u8(0x22, 1).u8(0x23, 1).u16(0x24, 140).tlv(0x25, "Ayşe").u8(0x26, 0)
          .tlv(0x30, "+905321112233").tlv(0x30, "+4915112345678");
   full = b.b;}
  for (size_t payload : {size_t(17), size_t(240)}) {
    ++cases;
    static SetupAssembler a;
    a.reset();
    const auto f = frames(full, payload);
    for (size_t i = 0; i + 1 < f.size(); ++i) CHECK(a.feed(f[i].data(), f[i].size()) == SetupStep::Continue);
    CHECK(a.feed(f.back().data(), 1) == SetupStep::Ready);
    CHECK(a.size() == full.size() && std::memcmp(a.blob(), full.data(), full.size()) == 0);
    const uint8_t* held = a.blob();
    a.reset();   // the blob held passwords and the token: wiped, not just forgotten
    bool zero = true;
    for (size_t i = 0; i < full.size(); ++i) zero &= held[i] == 0;
    CHECK(zero && a.blob() == nullptr);
  }
  {++cases;
   static SetupAssembler a;
   auto f = frames(full, 17);
   // out-of-order DATA
   a.feed(f[0].data(), f[0].size());
   CHECK(a.feed(f[2].data(), f[2].size()) == SetupStep::Error && a.error() == SetupCode::Frame && !a.active());
   // COMMIT before all data
   a.feed(f[0].data(), f[0].size()); a.feed(f[1].data(), f[1].size());
   CHECK(a.feed(f.back().data(), 1) == SetupStep::Error && a.error() == SetupCode::Frame);
   // CRC mismatch
   auto g = f; g[3][5] ^= 1;
   for (size_t i = 0; i + 1 < g.size(); ++i) a.feed(g[i].data(), g[i].size());
   CHECK(a.feed(g.back().data(), 1) == SetupStep::Error && a.error() == SetupCode::Crc && a.blob() == nullptr);
   // DATA without BEGIN, unknown frame, empty, too large, too small, oversize payload
   a.reset();
   CHECK(a.feed(f[1].data(), f[1].size()) == SetupStep::Error && a.error() == SetupCode::Frame);
   const uint8_t junk[] = {0x09}; CHECK(a.feed(junk, 1) == SetupStep::Error);
   CHECK(a.feed(nullptr, 0) == SetupStep::Error);
   const uint8_t big[] = {0x01, 0x01, 0x0C, 0, 0, 0, 0};   // 3073
   CHECK(a.feed(big, 7) == SetupStep::Error && a.error() == SetupCode::TooBig);
   const uint8_t small[] = {0x01, 0x04, 0x00, 0, 0, 0, 0};
   CHECK(a.feed(small, 7) == SetupStep::Error && a.error() == SetupCode::Invalid);
   a.feed(f[0].data(), f[0].size());
   std::vector<uint8_t> fat{0x02, 0, 0}; fat.resize(3 + 241, 'x');
   CHECK(a.feed(fat.data(), fat.size()) == SetupStep::Error && a.error() == SetupCode::Frame);
   // BEGIN restarts, ABORT drops, a new transfer after an error works
   a.feed(f[0].data(), f[0].size()); a.feed(f[1].data(), f[1].size());
   const uint8_t abort[] = {0x04}; CHECK(a.feed(abort, 1) == SetupStep::Aborted && !a.active());
   for (size_t i = 0; i + 1 < f.size(); ++i) a.feed(f[i].data(), f[i].size());
   CHECK(a.feed(f.back().data(), 1) == SetupStep::Ready);}

  // ================= RST1 blob =================
  {++cases;
   static SetupData d;
   CHECK(parseSetupBlob(full.data(), full.size(), d) == SetupCode::Ok);
   const StoredSettings& v = d.v;
   CHECK(v.wifiCount == 2 && !std::strcmp(v.wifi[0].ssid, "EvAgi") && !std::strcmp(v.wifi[0].pass, "parola123"));
   CHECK(!std::strcmp(v.wifi[1].ssid, "Telefon") && v.wifi[1].pass[0] == 0);
   CHECK(!std::strcmp(v.url, "https://rehber.example.org:8443") && !std::strcmp(v.token, kToken.c_str()));
   CHECK(std::strlen(v.ca) == ca().size() && v.profile == 2 && v.fallMode == 1 && v.cloud == 1 && v.wrist == 1);
   CHECK(v.rateWpm == 140 && !std::strcmp(v.name, "Ayşe") && v.quiet == 0 && v.contactCount == 2);
   CHECK(!std::strcmp(v.contacts[1], "+4915112345678"));
   CHECK(d.present == (kHasWifi | kHasUrl | kHasToken | kHasCa | kHasProfile | kHasFall | kHasCloud | kHasWrist | kHasRate |
                       kHasName | kHasQuiet | kHasContacts));}

  {++cases;   // every rule in section 3.2 rejects
   auto bad = [&](Blob b) { static SetupData d; return parseSetupBlob(b.b.data(), b.b.size(), d) == SetupCode::Invalid; };
   CHECK(bad(Blob{}));                                                            // nothing in it
   {Blob b; b.b[3] = '2'; b.u8(0x20, 1); CHECK(bad(b));}                          // RST2 not understood
   CHECK(bad(Blob{}.tlv(0x01, "a")));                                             // SSID without password
   CHECK(bad(Blob{}.tlv(0x01, "a").u8(0x20, 1).tlv(0x02, "")));                   // password not right after
   CHECK(bad(Blob{}.tlv(0x02, "parola123")));                                     // password alone
   CHECK(bad(Blob{}.tlv(0x01, "").tlv(0x02, "")));
   CHECK(bad(Blob{}.tlv(0x01, std::string(33, 's')).tlv(0x02, "")));
   CHECK(bad(Blob{}.tlv(0x01, "a").tlv(0x02, "short")));                          // WPA2 needs 8+
   CHECK(bad(Blob{}.tlv(0x01, "a").tlv(0x02, std::string(65, 'p'))));
   CHECK(bad(Blob{}.tlv(0x01, std::string("a\nb")).tlv(0x02, "")));
   {Blob b; for (int i = 0; i < 4; ++i) b.tlv(0x01, "n").tlv(0x02, ""); CHECK(bad(b));}
   CHECK(bad(Blob{}.tlv(0x10, "http://x.org")));
   CHECK(bad(Blob{}.tlv(0x10, "https://x.org/")));
   CHECK(bad(Blob{}.tlv(0x10, "https://")));
   CHECK(bad(Blob{}.tlv(0x10, "https://x.org/a b")));
   CHECK(bad(Blob{}.tlv(0x10, "https://" + std::string(113, 'x'))));
   CHECK(bad(Blob{}.tlv(0x11, std::string(31, 't'))));
   CHECK(bad(Blob{}.tlv(0x11, std::string(129, 't'))));
   CHECK(bad(Blob{}.tlv(0x11, std::string(31, 't') + " ")));
   CHECK(bad(Blob{}.tlv(0x12, std::string(300, 'A'))));                           // no BEGIN CERTIFICATE
   CHECK(bad(Blob{}.tlv(0x12, "-----BEGIN CERTIFICATE-----")));                   // too short
   CHECK(bad(Blob{}.tlv(0x12, ca() + std::string(1, '\0'))));
   CHECK(bad(Blob{}.u8(0x20, 4))); CHECK(bad(Blob{}.u8(0x21, 3))); CHECK(bad(Blob{}.u8(0x22, 2)));
   CHECK(bad(Blob{}.u8(0x23, 2))); CHECK(bad(Blob{}.u8(0x26, 2))); CHECK(bad(Blob{}.tlv(0x20, "")));
   CHECK(bad(Blob{}.u16(0x24, 99))); CHECK(bad(Blob{}.u16(0x24, 301))); CHECK(bad(Blob{}.u8(0x24, 150)));
   CHECK(bad(Blob{}.tlv(0x25, std::string(33, 'n'))));
   CHECK(bad(Blob{}.tlv(0x30, "05321112233"))); CHECK(bad(Blob{}.tlv(0x30, "+05321112233")));
   CHECK(bad(Blob{}.tlv(0x30, "+90532a112233"))); CHECK(bad(Blob{}.tlv(0x30, "+123456")));
   CHECK(bad(Blob{}.tlv(0x30, "+1234567890123456")));
   CHECK(bad(Blob{}.tlv(0x30, "+905321112233").tlv(0x30, "+905321112234").tlv(0x30, "+905321112235").tlv(0x30, "+905321112236")));
   CHECK(bad(Blob{}.tlv(0x31, "x"))); CHECK(bad(Blob{}.tlv(0x7F, "x"))); CHECK(bad(Blob{}.u8(0x40, 1)));
   {Blob b; b.u8(0x20, 1); b.b.push_back(0x21); CHECK(bad(b));}                   // cut header
   {Blob b; b.u8(0x20, 1); b.b.insert(b.b.end(), {0x25, 10, 0, 'a'}); CHECK(bad(b));}   // length past the end
   static SetupData d;
   CHECK(parseSetupBlob(full.data(), 3, d) == SetupCode::Invalid);
   std::vector<uint8_t> huge(3073, 0);
   CHECK(parseSetupBlob(huge.data(), huge.size(), d) == SetupCode::TooBig);
   const Blob minimal = Blob{}.tlv(0x30, "+12345678");
   CHECK(parseSetupBlob(minimal.b.data(), minimal.b.size(), d) == SetupCode::Ok);}  // shortest E.164 accepted

  // ================= merge =================
  {++cases;
   static StoredSettings s;
   static SetupData d;
   CHECK(!serverConfigured(s));
   static_assert(serverMark("") == 2166136261u && serverMark("a") == 0xE40C292Cu, "FNV-1a");
   CHECK(serverMark("https://r.example.org") != serverMark("https://r.example.com") && serverMark("https://r.example.org") > kNoSosIds);
   parseSetupBlob(full.data(), full.size(), d);
   mergeSetup(s, d);
   CHECK(serverConfigured(s) && s.wifiCount == 2 && s.contactCount == 2 && s.profile == 2 && s.rateWpm == 140);
   s.volume = 2;   // later changed by the agent
   // a partial update touches only its fields; lists are replaced as a whole
   Blob part; part.tlv(0x01, "Yeni").tlv(0x02, "yeniparola").tlv(0x30, "+905559998877").u8(0x22, 0);
   CHECK(parseSetupBlob(part.b.data(), part.b.size(), d) == SetupCode::Ok);
   mergeSetup(s, d);
   CHECK(s.wifiCount == 1 && !std::strcmp(s.wifi[0].ssid, "Yeni") && s.wifi[1].ssid[0] == 0);
   CHECK(s.contactCount == 1 && !std::strcmp(s.contacts[0], "+905559998877") && s.contacts[1][0] == 0);
   CHECK(s.cloud == 0 && s.profile == 2 && s.volume == 2 && serverConfigured(s) && !std::strcmp(s.name, "Ayşe"));
   // a new profile resets volume and rate to the profile's own
   Blob prof; prof.u8(0x20, 0);
   parseSetupBlob(prof.b.data(), prof.b.size(), d); mergeSetup(s, d);
   CHECK(s.profile == 0 && s.volume == 0xFF && s.rateWpm == 0);
   // clearing contacts, factory reset first
   Blob clear; clear.tlv(0x31, "");
   parseSetupBlob(clear.b.data(), clear.b.size(), d); mergeSetup(s, d);
   CHECK(s.contactCount == 0 && s.contacts[0][0] == 0 && s.wifiCount == 1);
   Blob reset; reset.tlv(0x7F, "").u8(0x20, 3);
   parseSetupBlob(reset.b.data(), reset.b.size(), d); mergeSetup(s, d);
   CHECK(!serverConfigured(s) && s.wifiCount == 0 && s.profile == 3 && s.name[0] == 0);}

  // ================= SOS body and status =================
  {++cases;
   static StoredSettings s;
   std::strcpy(s.name, "Ay\"şe\\");
   std::strcpy(s.contacts[0], "+905321112233"); std::strcpy(s.contacts[1], "+905321112234"); s.contactCount = 2;
   SosRequest r;
   r.kind = SosKind::Fall; r.settings = &s; r.profileApi = "yasli"; r.batteryMv = 3820;
   r.locValid = true; r.latE7 = 410123456; r.lonE7 = 289765432; r.accM = 25; r.ageS = 12;
   const SosRequest::Ap aps[2] = {{{0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff}, -61}, {{1, 2, 3, 4, 5, 6}, -80}};
   r.aps = aps; r.apCount = 2;
   char out[600];
   const size_t n = formatSosJson(r, out, sizeof out);
   CHECK(n == std::strlen(out));
   CHECK(std::string(out) ==
         "{\"kind\":\"fall\",\"name\":\"Ay\\\"şe\\\\\",\"contacts\":[\"+905321112233\",\"+905321112234\"],\"battery_mv\":3820,"
         "\"usb\":false,\"profile\":\"yasli\",\"loc\":{\"lat\":41.012345,\"lon\":28.976543,\"acc_m\":25,\"age_s\":12},"
         "\"wifi\":[{\"bssid\":\"aa:bb:cc:dd:ee:ff\",\"rssi\":-61},{\"bssid\":\"01:02:03:04:05:06\",\"rssi\":-80}]}");
   SosRequest bare; bare.kind = SosKind::Voice;
   formatSosJson(bare, out, sizeof out);
   CHECK(std::string(out) == "{\"kind\":\"voice\",\"name\":\"\",\"contacts\":[],\"battery_mv\":0,\"usb\":false,\"profile\":\"yetiskin\"}");
   char tiny[60];
   CHECK(std::strstr(out, "follow") == nullptr); r.follow = true; formatSosJson(r, out, sizeof out); CHECK(std::strstr(out, ",\"follow\":true,\"loc\":")); r.follow = false;
   CHECK(std::strstr(out, "\"id\"") == nullptr);                          // no number, no field: an older server and an older test see what they know
   r.id = 0xa1; formatSosJson(r, out, sizeof out); CHECK(std::strstr(out, ",\"id\":\"0000a1\",")); r.id = 0xffffff;
   formatSosJson(r, out, sizeof out); CHECK(std::strstr(out, ",\"id\":\"ffffff\",")); r.id = 0;
   CHECK(formatSosJson(r, tiny, sizeof tiny) == 0 && tiny[0] == 0);     // never a cut body
   std::strcpy(s.name, "a\tb");
   formatSosJson(r, out, sizeof out); CHECK(std::strstr(out, "\"name\":\"a\\u0009b\""));
   CHECK(parseSosStatus("sent") == SosResult::Sent && parseSosStatus("partial") == SosResult::Partial);
   CHECK(parseSosStatus("not_configured") == SosResult::NotConfigured && parseSosStatus("rate_limited") == SosResult::RateLimited);
   CHECK(parseSosStatus("failed") == SosResult::Failed && parseSosStatus("") == SosResult::Failed && parseSosStatus(nullptr) == SosResult::Failed);}

  // ================= glass / silent direction (CAM_PARCASI_VE_SESSIZ_YON.md) =================
  {++cases;
   ActionList g = parseActions("glass,dir=12");
   CHECK(g.count == 2 && g.skipped == 0 && g.items[0].kind == ActionKind::Glass && g.items[1].kind == ActionKind::Dir);
   CHECK(g.items[1].value == 12 && isFlow(ActionKind::Glass) && isFlow(ActionKind::Dir) && !isSetting(ActionKind::Dir));
   CHECK(parseActions("dir=1").items[0].value == 1);
   for (const char* bad : {"dir", "dir=0", "dir=13", "dir=-3", "dir=3a", "glass=1"}) {
     const ActionList b = parseActions(bad);
     CHECK(b.count == 0 && b.skipped == 1);
   }
   CHECK(parseGlassStatus("found") == GlassStatus::Found && parseGlassStatus("none") == GlassStatus::None);
   CHECK(parseGlassStatus("no_floor") == GlassStatus::NoFloor && parseGlassStatus("dark") == GlassStatus::Dark);
   CHECK(parseGlassStatus("no_consent") == GlassStatus::NoConsent);
   CHECK(parseGlassStatus("unavailable") == GlassStatus::Unavailable && parseGlassStatus("ok") == GlassStatus::Unavailable &&
         parseGlassStatus(nullptr) == GlassStatus::Unavailable);   // unknown never reads as "nothing there"
   GlassTargets t = parseGlassTargets("60:80:s;-30:150:l; 180:0:s ;-179:999:l");
   CHECK(t.count == 4 && t.skipped == 0);
   CHECK(t.items[0].azimuthDeg == 60 && t.items[0].distanceCm == 80 && !t.items[0].large);
   CHECK(t.items[1].azimuthDeg == -30 && t.items[1].distanceCm == 150 && t.items[1].large);
   CHECK(t.items[2].azimuthDeg == 180 && t.items[2].distanceCm == 0 && t.items[3].azimuthDeg == -179);
   t = parseGlassTargets("1:1:s;2:2:s;3:3:s;4:4:s;5:5:s");       // at most 4 (the pointer's limit)
   CHECK(t.count == 4 && t.skipped == 1);
   for (const char* bad : {"181:10:s", "10:1000:s", "10:10:x", "10:10", "a:10:s", "10::s", ":10:s", "10:10:s:", "--5:10:s"}) {
     const GlassTargets b = parseGlassTargets(bad);
     CHECK(b.count == 0 && b.skipped == 1);
   }
   CHECK(parseGlassTargets(nullptr).count == 0 && parseGlassTargets("").count == 0);
   CHECK(parseGlassTargets("10:10:s;bad;20:20:l").count == 2);
   // pose: row-major, 4 decimals, ';' between frames, fixed point only
   rehber::sensors::Mat3f r[2];
   r[0] = rehber::sensors::Mat3f::identity();
   const float c = std::cos(0.5f), sn = std::sin(0.5f);
   r[1].m[0][0] = c; r[1].m[0][1] = -sn; r[1].m[0][2] = 0;
   r[1].m[1][0] = sn; r[1].m[1][1] = c; r[1].m[1][2] = 0;
   r[1].m[2][0] = 0; r[1].m[2][1] = 0; r[1].m[2][2] = 1;
   char pose[256];
   const size_t n = formatGlassPose(r, 2, pose, sizeof pose);
   CHECK(n == std::strlen(pose));
   CHECK(std::string(pose) == "1.0000,0.0000,0.0000,0.0000,1.0000,0.0000,0.0000,0.0000,1.0000;"
                              "0.8776,-0.4794,0.0000,0.4794,0.8776,0.0000,0.0000,0.0000,1.0000");
   CHECK(!std::strchr(pose, 'e'));
   char small[20];
   CHECK(formatGlassPose(r, 2, small, sizeof small) == 0 && small[0] == 0);   // never a cut header
   CHECK(formatGlassPose(r, 0, pose, sizeof pose) == 0 && formatGlassPose(r, 4, pose, sizeof pose) == 0);
   rehber::sensors::Mat3f full[3] = {r[1], r[1], r[1]};
   for (auto& fm : full) fm.m[0][1] = -1.0f;                         // worst case: every entry signed
   CHECK(formatGlassPose(full, 3, pose, sizeof pose) > 0);           // 3 frames fit the runtime's buffer
   char cam[40];
   CHECK(formatGlassCamera(54.f, 41.f, 100, cam, sizeof cam) > 0 && std::string(cam) == "hfov=54,vfov=41,h=100");
   CHECK(formatGlassCamera(53.6f, 40.4f, 75, cam, sizeof cam) > 0 && std::string(cam) == "hfov=54,vfov=40,h=75");}

  // ================= sound recognition (SES_TANIMA.md) =================
  {++cases;
   ActionList a = parseActions("sounds=3f,sounds=1fff,sounds=0");
   CHECK(a.count == 3 && a.skipped == 0);
   CHECK(a.items[0].kind == ActionKind::Sounds && a.items[0].value == 0x3f && a.items[1].value == 0x1fff && a.items[2].value == 0);
   CHECK(isSetting(ActionKind::Sounds) && !isFlow(ActionKind::Sounds) && isFlow(ActionKind::Glass) && isFlow(ActionKind::Dir));
   for (const char* bad : {"sounds", "sounds=", "sounds=2000", "sounds=fffff", "sounds=3F", "sounds=g1", "sounds=-1"}) {
     const ActionList b = parseActions(bad);
     CHECK(b.count == 0 && b.skipped == 1);
   }
   CHECK(std::string(soundAgentName(1)) == "smoke" && std::string(soundAgentName(6)) == "knock" &&
         std::string(soundAgentName(13)) == "kettle" && std::string(soundAgentName(0)).empty() &&
         std::string(soundAgentName(14)).empty());
   CHECK(soundBit(1) == 1 && soundBit(13) == 0x1000 && soundBit(14) == 0);
   CHECK((kSoundMaskSafety & soundBit(1)) && (kSoundMaskSafety & soundBit(5)) && !(kSoundMaskSafety & soundBit(4)));
   CHECK((kSoundMaskDefault & kSoundMaskSafety) == kSoundMaskSafety);
   DeviceState d; d.mic = true; d.soundMask = 0x7f; d.heard = 6; d.heardAgeS = 12;
   char st[256];
   formatDeviceState(d, st, sizeof st);
   CHECK(std::strstr(st, ";snd=7f") && std::strstr(st, ";heard=knock:12"));
   d.heardAgeS = 601; formatDeviceState(d, st, sizeof st);
   CHECK(std::strstr(st, ";snd=7f") && !std::strstr(st, "heard="));   // older than 10 min: not said
   d.mic = false; formatDeviceState(d, st, sizeof st);
   CHECK(!std::strstr(st, "snd=") && !std::strstr(st, "heard="));     // no mic, nothing is listened to
   // the longest realistic header without alarms still fits 240 characters (320 with six)
   DeviceState w; w.batteryMv = 4200; w.profile = 2; w.rateWpm = 300; w.contacts = 3; w.fw = "poc-0.6v";
   w.wifiRssi = -100; w.mic = true; w.soundMask = 0x1fff; w.heard = 13; w.heardAgeS = 600;
   w.locValid = true; w.latE7 = -410123456; w.lonE7 = -1711234567; w.accM = 999;
   w.fast = true; w.live = true;
   const size_t n = formatDeviceState(w, st, sizeof st);
   CHECK(n <= 240 && std::strstr(st, "heard=kettle:600") && std::strstr(st, ";loc=") && std::strstr(st, ";spd=f;live=1;"));}

  // ================= live look, answer speed, forget (sections 4.10, 4.11) =================
  {++cases;
   ActionList a = parseActions("live=look,live=panel,speed=fast,speed=careful,forget");
   CHECK(a.count == 5 && a.skipped == 0);
   CHECK(a.items[0].kind == ActionKind::Live && a.items[0].value == kLiveLook);
   CHECK(a.items[1].kind == ActionKind::Live && a.items[1].value == kLivePanel);
   CHECK(a.items[2].kind == ActionKind::Speed && a.items[2].value == kSpeedFast);
   CHECK(a.items[3].kind == ActionKind::Speed && a.items[3].value == kSpeedCareful);
   CHECK(a.items[4].kind == ActionKind::Forget && a.items[4].value == 0);
   // speed is a setting (applied before the speech, saved); live and forget run after it
   CHECK(isSetting(ActionKind::Speed) && !isFlow(ActionKind::Speed) && !isImmediate(ActionKind::Speed));
   CHECK(isFlow(ActionKind::Live) && !isSetting(ActionKind::Live) && isFlow(ActionKind::Forget) && !isSetting(ActionKind::Forget));
   // the order the interop test indexes its names by: appended after remind
   CHECK(unsigned(ActionKind::Live) == unsigned(ActionKind::Remind) + 1 && unsigned(ActionKind::Speed) == unsigned(ActionKind::Live) + 1 &&
         unsigned(ActionKind::Forget) == unsigned(ActionKind::Speed) + 1);
   ActionList u = parseActions("update,update=1");
   CHECK(u.count == 1 && u.skipped == 1 && u.items[0].kind == ActionKind::Update && isFlow(ActionKind::Update) && !isSetting(ActionKind::Update));
   for (const char* bad : {"live", "live=", "live=1", "live=Look", "live=walk", "speed", "speed=1", "speed=slow",
                           "speed=normal", "forget=1", "forget=all"}) {
     const ActionList b = parseActions(bad);
     CHECK(b.count == 0 && b.skipped == 1);
   }
   // the way the server sends them (section 4.10): a verified look first, then back to the loop
   a = parseActions("look,live=look");
   CHECK(a.count == 2 && a.items[0].kind == ActionKind::Look && a.items[1].kind == ActionKind::Live);
   // X-Live-Status: anything unknown keeps looking (Unknown), never ends the loop by accident
   CHECK(parseLiveStatus("said") == LiveStatus::Said && parseLiveStatus("quiet") == LiveStatus::Quiet);
   CHECK(parseLiveStatus("done") == LiveStatus::Done && parseLiveStatus("ended") == LiveStatus::Ended);
   CHECK(parseLiveStatus("Done") == LiveStatus::Unknown && parseLiveStatus("") == LiveStatus::Unknown &&
         parseLiveStatus(nullptr) == LiveStatus::Unknown);
   // X-Live-Urgent: exactly "1"
   CHECK(parseLiveUrgent("1") && !parseLiveUrgent("0") && !parseLiveUrgent("11") && !parseLiveUrgent("") && !parseLiveUrgent(nullptr));
   // X-Live-Next-Ms: clamped to 400..5000; absent or malformed = 0 (the device's default by mode and speed)
   CHECK(parseLiveNextMs("3000") == 3000 && parseLiveNextMs("1500") == 1500 && parseLiveNextMs("800") == 800);
   CHECK(parseLiveNextMs("100") == 400 && parseLiveNextMs("0") == 400 && parseLiveNextMs("60000") == 5000);
   CHECK(parseLiveNextMs("999999") == 5000 && parseLiveNextMs("1234567") == 0);
   for (const char* bad : {"", "-1", "1e3", "3000ms", " 3000", "3.5"}) CHECK(parseLiveNextMs(bad) == 0);
   CHECK(parseLiveNextMs(nullptr) == 0);
   CHECK(kLiveMaxJpeg == 204800 && kLiveMaxMs == 600000 && kLiveMaxFails == 3);
   // device state: careful (default) and not looking; fast and looking
   DeviceState d;
   char st[256];
   formatDeviceState(d, st, sizeof st);
   CHECK(std::strstr(st, ";spd=c;live=0;"));
   d.fast = true; d.live = true;
   formatDeviceState(d, st, sizeof st);
   CHECK(std::strstr(st, ";spd=f;live=1;"));}

  std::printf("agent_link_test: %u scenarios, %u checks passed\n", cases, checks);
  return 0;
}
