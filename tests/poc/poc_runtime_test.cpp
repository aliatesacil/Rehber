// PoC runtime (firmware/poc/PocRuntime.h) on the host: READ+STOP chord on the one-pin ladder,
// GPS RMC time, ERM duty cap, and the whole device behaviour through a fake PocIo - read flow
// with staged waiting cues, low light, timeout and STOP, repeat/status/volume/SOS gestures, fall
// pre-alarm and cancel, obstacle haptic sonar and its priority against other cues, low battery,
// the BLE v1 commands/events the Android app understands, and the live look / panel guide loop
// with answer speed and "forget" (TELEFONSUZ_AJAN.md sections 4.10, 4.11).
#include "../../firmware/poc/PocRuntime.h"
#include "../../firmware/poc/NmeaTime.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <ctime>
#include <initializer_list>
#include <string>
#include <utility>
#include <vector>
#include <random>
using namespace rehber;
using namespace rehber::poc;
using rehber::protocol::BleEvent;
static unsigned checks = 0, cases = 0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);assert(v);}}while(0)

// ---- ADS1115 counts for the ladder (10 k pull-up to the rail, READ 10 k, STOP 1 k) ----
static int16_t ads(float volts) { float c = volts / 125e-6f; return int16_t(c > 32767 ? 32767 : c < 0 ? 0 : std::lround(c)); }
struct Ladder {
  float up = 10000, rRead = 10000, rStop = 1000, vdd = 3.3f;
  int16_t level(bool read, bool stop) const {
    if (!read && !stop) return ads(vdd);
    float r = read && stop ? 1.f / (1.f / rRead + 1.f / rStop) : read ? rRead : rStop;
    return ads(vdd * r / (r + up));
  }
};

// ---- fake hardware ----
struct FakeIo : PocIo {
  uint16_t drive = 0;
  unsigned previews = 0, captures = 0, cancels = 0, plays = 0, replays = 0, stops = 0, earcons = 0, drumStops = 0;
  std::vector<Prompt> prompts;
  std::vector<std::vector<uint8_t>> events;
  std::vector<float> drum;
  system::VolumeLevel volume = system::VolumeLevel::Low;
  system::CapturePlan lastPlan{};
  UploadTarget lastTarget = UploadTarget::Read;
  bool micOk = true;
  unsigned listens = 0, sent = 0, dropped = 0, sosSends = 0, saves = 0;
  agent::SosKind lastSos = agent::SosKind::Manual;
  PocPrefs saved{};
  void motor(uint16_t d) override { drive = d; }
  void requestPreview() override { ++previews; }
  void requestCapture(const system::CapturePlan& p, UploadTarget t) override { ++captures; lastPlan = p; lastTarget = t; }
  void cancelRead() override { ++cancels; }
  void playAnswer(bool replay) override { replay ? ++replays : ++plays; }
  void stopAudio() override { ++stops; }
  void prompt(Prompt p) override { prompts.push_back(p); }
  uint16_t lastEarconHz = 0;
  void earcon(const system::EarconSpec& e) override { ++earcons; lastEarconHz = e.freqHz; }
  void setVolume(system::VolumeLevel v) override { volume = v; }
  void drumTo(float deg) override { drum.push_back(deg); }
  void drumStop() override { ++drumStops; }
  void bleEvent(const uint8_t p[8]) override {
    CHECK(protocol::isValidBleEventPacket(p, 8));
    events.emplace_back(p, p + 8);
  }
  bool startListening() override { ++listens; return micOk; }
  std::vector<uint16_t> afterWake;   // 20 ms levels heard after "Rehber" before it was recognised
  uint8_t wakeLevels(uint16_t* out, uint8_t max) override {
    const uint8_t n = uint8_t(std::min<size_t>(afterWake.size(), max));
    std::copy(afterWake.begin(), afterWake.begin() + n, out);
    return n;
  }
  void stopListening(bool send) override { send ? ++sent : ++dropped; }
  void sendSos(agent::SosKind k) override { ++sosSends; lastSos = k; keptAtSend = kept; }
  uint8_t kept = 0, keptAtSend = 0;   // the NVS record that outlives a reset, and what it held when the radio started
  uint32_t keptId = 0, ids = 0;       // the number of the event in it
  unsigned keeps = 0;
  void keepSos(uint32_t record) override { ++keeps; kept = uint8_t(record); keptId = record >> 8; }
  uint32_t newSosId() override { return 0xAB000000u + ++ids; }
  void savePrefs(const PocPrefs& p) override { ++saves; saved = p; }
  int soundWatch = -1;
  void setSoundWatch(bool on) override { soundWatch = on; }
  bool accepts = true;   // the last notification left on an encrypted link to a phone that asked for them
  bool bleAccepted() override { return accepts; }
  std::vector<std::string> agentTexts;
  void sendAgentText(const char* text) override { agentTexts.emplace_back(text); }
  // glass / Taptic
  bool tapsOk = false;   // the fake driver plays Taps (DRV2605L)
  std::vector<haptics::Tap> taps;
  std::vector<uint16_t> tapLevels;
  std::vector<uint8_t> scanFrameReqs;
  unsigned glassSends = 0, discards = 0;
  uint8_t glassFrames = 0;
  std::string glassPose, glassCamera;
  bool tap(haptics::Tap t, uint16_t level) override {
    if (!tapsOk) return false;
    taps.push_back(t);
    tapLevels.push_back(level);
    return true;
  }
  void requestScanFrame(uint8_t i) override { scanFrameReqs.push_back(i); }
  void sendGlassScan(uint8_t n, const char* pose, const char* cam) override {
    ++glassSends; glassFrames = n; glassPose = pose ? pose : ""; glassCamera = cam ? cam : "";
  }
  void discardScan() override { ++discards; }
  int soundMask = -1;
  void setSoundMask(uint16_t m) override { soundMask = m; }
  unsigned pings = 0;
  void pingServer() override { ++pings; }
  agent::ReminderNote note;   // what a restart leaves in flash (beforeRestart), beside the alarms
  AlarmTable alarms{};
  void saveAlarms(const AlarmTable& t) override { alarms = t; }
  void keepReminders(const agent::ReminderNote& n) override { note = n; }
  unsigned liveFrames = 0, forgets = 0;   // live look (section 4.10), "forget" (4.11)
  void requestLiveFrame() override { ++liveFrames; }
  void forgetAnswer() override { ++forgets; }
  std::vector<uint8_t> setupResults() const { std::vector<uint8_t> r; for (auto& v : events) if (v[1] == uint8_t(BleEvent::SetupResult)) r.push_back(v[6]); return r; }
  unsigned tapCount(haptics::Tap t) const { unsigned n = 0; for (auto x : taps) n += x == t; return n; }
  unsigned count(BleEvent e) const { unsigned n = 0; for (auto& v : events) n += v[1] == uint8_t(e); return n; }
  const std::vector<uint8_t>* last(BleEvent e) const { for (size_t i = events.size(); i-- > 0;) if (events[i][1] == uint8_t(e)) return &events[i]; return nullptr; }
  bool said(Prompt p) const { for (Prompt q : prompts) if (q == p) return true; return false; }
  unsigned saidCount(Prompt p) const { unsigned n = 0; for (Prompt q : prompts) n += q == p; return n; }
};

struct Sim {
  FakeIo io;
  PocRuntime rt{io};
  PocSensors s;
  Ladder ladder;
  uint32_t t = 1000;
  bool read = false, stop = false;
  uint16_t tofMm = 0;          // 0: no ToF samples
  uint8_t tofStatus = 0;
  bool walking = false;
  int16_t accelZ = 1000;       // still, flat
  int16_t accelY = 0;          // along the forearm: -1000 = the arm hangs
  int micLevel = -1;           // -1: the microphone gives no level
  float gx = 0, gy = 0, gz = 0; // signed body rates (attitude filter)
  uint16_t maxDrive = 0;
  unsigned drivenTicks = 0;
  bool beats = false;           // the app on the phone: a heartbeat every 2 s
  uint8_t beatSeq = 0;
  explicit Sim(PocConfig c = {}, bool wifi = true, bool phone = true, uint32_t start = 1000) {
    t = start;
    s.wifiReady = wifi; s.sosIds = true; s.phoneConnected = phone; s.cellMv = 3900; s.clockValid = false;
    rt.begin(t, c);
  }
  void tick(uint32_t ms) {
    for (uint32_t e = 0; e < ms; e += 10) {
      t += 10;
      if (beats && s.phoneConnected && t % 2000 == 0) {
        uint8_t p[4];
        protocol::packBleCommand(protocol::BleCommand::Heartbeat, ++beatSeq, p);
        rt.onBleCommand(p, 4, t);
      }
      s.keyFresh = true;
      s.keyRaw = ladder.level(read, stop);
      s.imuFresh = (t % 20) == 0;
      s.axMg = 0; s.ayMg = accelY;
      s.micFresh = micLevel >= 0 && s.imuFresh; s.micLevel = uint16_t(micLevel < 0 ? 0 : micLevel);
      s.azMg = walking ? int16_t(1000 + 260 * std::sin(t * 2 * 3.14159265 * 1.8 / 1000.0)) : accelZ;
      s.gyroDps = walking ? 40.f : std::max(2.f, std::fabs(gx) + std::fabs(gy) + std::fabs(gz));
      s.gxDps = gx; s.gyDps = gy; s.gzDps = gz;
      s.tofFresh = tofMm > 0 && (t % 50) == 0;
      s.tof = sensors::TofSample{tofMm, tofStatus};
      s.cellFresh = (t % 1000) == 0;
      rt.step(t, s);
      if (io.drive > maxDrive) maxDrive = io.drive;
      drivenTicks += io.drive > 0;
    }
  }
  // One-armed control (sensors/ArmGesture.h): the forearm out and back twice, 72 degrees each way.
  void twist(uint32_t after = 400) {
    for (int k = 0; k < 4; ++k) { gy = k % 2 ? -300.f : 300.f; tick(240); gy = 0; tick(40); }
    tick(after);
  }
  void armDown() { accelY = -1000; accelZ = 0; tick(1000); }
  void armShown() { accelY = 700; accelZ = -700; tick(1000); }   // forearm up, watch face a little down
  void resetDrive() { maxDrive = 0; drivenTicks = 0; }
  void press(bool r, bool st, uint32_t holdMs, uint32_t after = 0) { read = r; stop = st; tick(holdMs); read = stop = false; tick(after); }
  void tap(uint32_t after = 600) { press(true, false, 100, after); }
};

// States no public path reaches (PocRuntime declares this friend for host tests only).
namespace rehber::poc {
struct PocRuntimeProbe {
  static void setRead(PocRuntime& r, ReadState s) { r.read_ = s; }
  static void holdHaptic(PocRuntime& r, bool on) {   // something keeps the motor's load (as a long buzz would)
    if (on) r.load_.request(system::Load::Haptic);
    else r.load_.release(system::Load::Haptic);
  }
};
}  // namespace rehber::poc

int main() {
  // ================= ERM duty cap =================
  {++cases;
   CHECK(ermDutyPermille(1000, 4200) == 714);          // 3.0 V mean on a full cell
   CHECK(ermDutyPermille(1000, 3500) == 750);          // ERM_MAX_DUTY_PCT
   CHECK(ermDutyPermille(500, 3700) == 375);
   CHECK(ermDutyPermille(1000, 2900) == 750 && ermDutyPermille(0, 4200) == 0 && ermDutyPermille(1500, 3600) == 750);
   for (uint16_t mv = 3000; mv <= 4350; mv += 50) CHECK(ermDutyPermille(1000, mv) * uint32_t(mv) / 1000u <= 3000u);}

  // ================= walking detector (gates the obstacle pulses) =================
  {++cases;MotionActivity walk, held, still; uint32_t t = 0;
   for (int i = 0; i < 200; ++i, t += 20) {
     const double ph = 2 * 3.14159265 * 1.8 * t / 1000.0;
     walk.update(uint16_t(1000 + 260 * std::sin(ph)), 20);    // swinging arm
     held.update(uint16_t(1000 + 100 * std::sin(ph)), 20);    // forearm held forward while walking
     still.update(uint16_t(1000 + 12 * std::sin(ph * 4)), 20); // seated, small tremor
   }
   CHECK(walk.active() && held.active() && !still.active());}

  // ================= READ + STOP chord on one ladder pin =================
  unsigned chordCases = 0;
  for (float tolR : {.8f, 1.f, 1.2f}) for (float tolS : {.8f, 1.f, 1.2f}) for (float tolU : {.8f, 1.f, 1.2f}) for (float vdd : {3.2f, 3.3f, 3.4f}) {
    ++cases; ++chordCases;
    Ladder L{10000 * tolU, 10000 * tolR, 1000 * tolS, vdd};
    KeyChord k; uint32_t t = 0; KeyPair p;
    auto hold = [&](bool r, bool s, uint32_t ms, int noise = 0) { for (uint32_t e = 0; e < ms; e += 5) { int16_t raw = L.level(r, s); if (noise) raw = int16_t(raw + ((t / 5) % 3 == 0 ? noise : (t / 5) % 3 == 1 ? -noise : 0)); p = k.sample(raw, t += 5); } };
    // (a) nothing learned yet: READ held, STOP added -> both (order rule)
    hold(true, false, 60); CHECK(p.read && !p.stop);
    hold(true, true, 60); CHECK(p.read && p.stop);
    hold(true, false, 60); CHECK(p.read && !p.stop);          // STOP released, READ still held
    hold(false, false, 60); CHECK(!p.read && !p.stop);
    // (b) a plain STOP press teaches the STOP-only level; +-3 counts of noise and 1.5 % rail sag never make a chord
    hold(false, true, 200, 3); CHECK(!p.read && p.stop);
    CHECK(k.learnedStopLevel() > 0);
    Ladder sag = L; sag.vdd = vdd * 0.985f;
    for (int i = 0; i < 40; ++i) { p = k.sample(sag.level(false, true), t += 5); CHECK(!p.read && p.stop); }
    // (c) STOP held, READ added -> both; READ released -> STOP only
    hold(false, true, 40); hold(true, true, 60); CHECK(p.read && p.stop);
    hold(false, true, 60); CHECK(!p.read && p.stop);
    hold(false, false, 60);
    // (d) both pressed at once from nothing: the learned level spots it
    hold(true, true, 60); CHECK(p.read && p.stop);
    hold(false, false, 60);
    // (e) READ released and STOP pressed within the debounce time: STOP only, not a chord
    hold(true, false, 60);
    for (int i = 0; i < 2; ++i) p = k.sample(L.level(false, false), t += 5);   // 10 ms "none": shorter than the debounce
    hold(false, true, 100); CHECK(!p.read && p.stop);
    hold(false, false, 60);
  }

  // ================= both keys at the same moment, before any plain STOP press =================
  // Neither key comes first by more than the debounce time: no order, no step. Until 27 Dec 2026 the level was taken for STOP
  // alone and learned as that, so the next chords failed too.
  for (float tolR : {.99f, 1.f, 1.01f}) for (float tolS : {.99f, 1.f, 1.01f}) for (float tolU : {.99f, 1.f, 1.01f}) for (int gap = -40; gap <= 40; gap += 10) for (bool tapFirst : {false, true}) {
    ++cases; ++chordCases;
    Ladder L{10000 * tolU, 10000 * tolR, 1000 * tolS, 3.3f};
    KeyChord k; uint32_t t = 0; KeyPair p;
    auto hold = [&](bool r, bool s, uint32_t ms) { for (uint32_t e = 0; e < ms; e += 10) { t += 10; p = k.sample(int16_t(L.level(r, s) - int(t / 10 % 3)), t); } };
    auto both = [&](uint32_t ms) { gap > 0 ? hold(true, false, uint32_t(gap)) : hold(false, true, uint32_t(-gap)); hold(true, true, ms); };
    hold(false, false, 200);
    if (tapFirst) { both(150); hold(false, false, 300); }                    // squeezed for a moment while it was put on
    both(tapFirst ? 1300 : 600); CHECK(p.read && p.stop);
    hold(false, false, 300);
    hold(true, false, 100); hold(true, true, 100); CHECK(p.read && p.stop);  // the next one, READ first
    hold(false, false, 300);
    hold(false, true, 3000); CHECK(!p.read && p.stop);                       // STOP alone is still STOP alone, however long
    hold(false, false, 300);
    both(100); CHECK(p.read && p.stop);                                      // learned by now: at once
  }
  {++cases;Sim m; m.tick(1000); m.press(true, true, 3200, 100);               // right after power-on, both keys together
   CHECK(m.io.sosSends == 1 && m.io.count(BleEvent::SosTriggered) == 1);
   Sim n; n.tick(1000); n.press(true, true, 100, 500); n.press(true, true, 3200, 100);   // squeezed for a moment before: known only
   CHECK(n.io.sosSends == 1);                                                  // after 1.2 s, but the three seconds run from the press
   Sim k; k.tick(1000); k.press(true, true, 2800, 100); CHECK(k.io.sosSends == 0);       // and not sooner
   Sim o; o.tick(1000); o.press(false, true, 6000, 100); CHECK(o.io.sosSends == 0);}     // STOP alone is no alarm, however long

  // ================= the rail sags for a moment while a key is held (Wi-Fi, vibration, speaker) =================
  // The converter then reads less, as if a key had been added. sosAt: the first moment at which the chord has lasted three
  // seconds as BlindButtonUx counts it (lateMs included); 0: never.
  {struct Hold {
     KeyChord k; uint32_t t = 0, down = 0, sosAt = 0; KeyPair p; bool both = false; int16_t idle;
     explicit Hold(int16_t idleRaw = 26400) : idle(idleRaw) { put(1.f, 0.f, 400); }
     void one(float share, float sag) {
       t += 10; p = k.sample(int16_t(float(idle) * share * (1.f - sag)), t);
       const bool now = p.read && p.stop;
       if (now && !both) down = t - k.lateMs();
       both = now;
       if (both && !sosAt && t - down >= 3000) sosAt = t;
     }
     void put(float share, float sag, uint32_t ms) { for (uint32_t e = 0; e < ms; e += 10) one(share, sag); }
     void tapStop(float share) { put(share, 0.f, 200); put(1.f, 0.f, 300); }
   };
   // STOP alone and both keys as shares of the idle level; with 1 % resistors never below / above these two
   constexpr float stopLow = .990f / (10.1f + .990f), bothHigh = .9182f / (9.9f + .9182f), both = 1.f / 12.f, stop = 1.f / 11.f;
   for (const bool tap : {false, true}) for (uint32_t at = 0; at < 5000; at += 70) {
     ++cases; Hold h; if (tap) h.tapStop(stopLow);
     h.put(stopLow, 0.f, at); h.one(stopLow, .025f); h.put(stopLow, 0.f, 5000);   // one low sample in a long STOP
     CHECK(h.sosAt == 0 && !h.both);
     Hold r; if (tap) r.tapStop(stopLow);
     r.put(stopLow, 0.f, at); r.one(both, 0.f); r.put(stopLow, 0.f, 2500);        // READ brushed while STOP is held
     CHECK(r.sosAt == 0 && !r.both);
   }
   std::mt19937 g(41); std::uniform_real_distribution<float> u(0.f, 1.f);
   for (int n = 0; n < 200; ++n) {   // one sample in ten is low
     ++cases; Hold h; if (n % 2) h.tapStop(stopLow);
     for (int i = 0; i < 1000; ++i) h.one(stopLow, u(g) < .1f ? .03f * u(g) : 0.f);
     CHECK(h.sosAt == 0);
     Hold c; if (n % 2) c.tapStop(stop);
     const uint32_t from = c.t;
     for (int i = 0; i < 400; ++i) c.one(both, u(g) < .1f ? .05f * u(g) : 0.f);
     CHECK(c.sosAt && c.sosAt - from <= 3100);
   }
   for (const bool tap : {false, true}) for (uint32_t at = 600; at < 2900; at += 100) for (uint32_t burst : {10u, 50u, 100u, 300u}) {
     ++cases; Hold c; if (tap) c.tapStop(stop);
     const uint32_t from = c.t;
     c.put(both, 0.f, at); c.put(both, .06f, burst); c.put(both, 0.f, 3400 - at);   // a longer sag must not count as "READ let go"
     CHECK(c.sosAt && c.sosAt - from <= 3100);
     c.put(stop, 0.f, 100); CHECK(!c.p.read && c.p.stop);                           // and letting READ go is still seen
   }
   for (const int16_t rail : {int16_t(24800), int16_t(26400), int16_t(27200)}) for (const bool tap : {false, true}) {   // 3.1 / 3.3 / 3.4 V: the level counts as a share of the idle one
     ++cases; Hold h(rail); if (tap) h.tapStop(stopLow);
     h.put(stopLow, .015f, 6000); CHECK(h.sosAt == 0 && !h.both);
     Hold c(rail); c.put(bothHigh, 0.f, 3200); CHECK(c.sosAt != 0);
   }
   for (const float share : {stopLow, stop}) for (const auto& sag : {std::pair(.042f, .005f), std::pair(.05f, .015f), std::pair(.06f, .025f)}) for (uint32_t burst : {50u, 300u, 1000u}) {
     ++cases; Hold h; h.tapStop(share);                                             // a sag that does not end where it began
     h.put(share, 0.f, 600); h.put(share, sag.first, burst); h.put(share, sag.second, 500); CHECK(!h.both);
     h.put(share, share == stopLow ? .02f : sag.second, 5000); CHECK(h.sosAt == 0 && !h.both);
   }
   for (const float share : {stopLow, stop}) for (const int16_t later : {int16_t(25700), int16_t(25200), int16_t(24800), int16_t(27500)}) {
     ++cases; Hold h; h.tapStop(share); h.idle = later; h.put(1.f, 0.f, 1500);     // the rail is another one than when STOP was learned
     h.put(share, 0.f, 5000); CHECK(h.sosAt == 0 && !h.both);
     h.put(1.f, 0.f, 300);
     const uint32_t from = h.t;
     h.put(share == stop ? both : .9f * .990f / (10.1f + .9f * .990f), 0.f, 3300); CHECK(h.sosAt && h.sosAt - from <= 3100);
   }}

  // ================= GPS RMC time =================
  {++cases;NmeaUtc u{};
   const char a[] = "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6A";
   CHECK(parseRmc(a, sizeof a - 1, u) && u.hour == 12 && u.minute == 35 && u.second == 19 && u.day == 23 && u.month == 3);
   CHECK(u.posValid && u.latE7 == 481173000 && u.lonE7 == 115166666);   // 48 07.038 N, 011 31.000 E
   {auto sum = [](char* l) { unsigned char x = 0; for (size_t k = 1; l[k] != '*'; ++k) x ^= (unsigned char)l[k];
                             std::snprintf(l + std::strlen(l) - 2, 3, "%02X", x); };
    NmeaUtc q{}; char sw[] = "$GPRMC,081836,A,3751.65,S,14507.36,W,000.0,360.0,130998,011.3,E*00"; sum(sw);
    CHECK(parseRmc(sw, std::strlen(sw), q) && q.posValid && q.latE7 == -378608333 && q.lonE7 == -1451226666);
    NmeaUtc e{}; char empty[] = "$GPRMC,123519,A,,,,,022.4,084.4,230394,003.1,W*00"; sum(empty);
    CHECK(parseRmc(empty, std::strlen(empty), e) && !e.posValid && e.hour == 12);
    NmeaUtc w{}; char wrong[] = "$GPRMC,123519,A,4867.038,N,01131.000,E,022.4,084.4,230394,003.1,W*00"; sum(wrong);
    CHECK(parseRmc(wrong, std::strlen(wrong), w) && !w.posValid);}             // 67 minutes: not a position
   const char b[] = "$GNRMC,213000.00,A,3955.123,N,03250.456,E,0.1,,051226,,,A*64";
   CHECK(parseRmc(b, sizeof b - 1, u) && u.year == 2026 && u.month == 12 && u.day == 5);
   CHECK(unixSeconds(u) == 1796506200);
   uint8_t h = 99, m = 99; localHourMinute(u, h, m); CHECK(h == 0 && m == 30);   // 21:30 UTC = 00:30 in Turkey
   // The system clock (time_t) goes the same way, without newlib's localtime_r/tzset (they cost 2.3 kB of IRAM).
   // It must equal the C library's own UTC+3 for every minute of two days and for spread-out dates.
   {bool same = true;
    auto one = [&](int64_t t) { uint8_t hh = 99, mm = 99; localHourMinute(t, hh, mm);
      const time_t shifted = time_t(t + 10800); tm r{}; gmtime_r(&shifted, &r); same = same && hh == r.tm_hour && mm == r.tm_min; };
    for (int64_t t = 1796506200 - 86400; t < 1796506200 + 86400; t += 59) one(t);
    for (int64_t t = 1767225600; t < 4102444800LL; t += 7654321) one(t);
    CHECK(same);
    uint8_t hh = 99, mm = 99; localHourMinute(int64_t(1796506200), hh, mm); CHECK(hh == 0 && mm == 30);}
   const char bad[] = "$GNRMC,213000.00,A,3955.123,N,03250.456,E,0.1,,051226,,,A*65";
   CHECK(!parseRmc(bad, sizeof bad - 1, u));
   const char voidFix[] = "$GPRMC,123519,V,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*7D";
   CHECK(!parseRmc(voidFix, sizeof voidFix - 1, u));
   const char gga[] = "$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*47";
   CHECK(!parseRmc(gga, sizeof gga - 1, u));
   CHECK(daysFromCivil(1970, 1, 1) == 0 && daysFromCivil(2000, 3, 1) == 11017);}

  // ================= boot announcements =================
  {++cases;Sim a; CHECK(a.io.said(Prompt::Ready) && a.io.said(Prompt::ObstacleNoSensor) && !a.io.said(Prompt::ObstacleOn));
   PocConfig c; c.tofPresent = true; Sim b(c); CHECK(b.io.said(Prompt::ObstacleOn) && !b.io.said(Prompt::ObstacleNoSensor));
   CHECK(b.io.volume == system::VolumeLevel::Medium);
   b.tick(50); CHECK(b.io.count(BleEvent::Status) == 1);}            // phone link -> status right away

  // ================= read: bright, wait cues, answer, repeat =================
  unsigned ticksWhileWaiting = 0;
  {++cases;Sim m; m.tick(100); m.resetDrive();
   m.tap(); CHECK(m.io.previews == 1 && m.rt.readState() == ReadState::Preview);
   CHECK(m.maxDrive > 0 && m.io.earcons >= 1 && !m.io.drum.empty());   // Ack tap + earcon, drum to the read angle
   CHECK(!m.rt.obstacleActive());
   m.rt.onPreview(150, m.t); m.tick(100);
   CHECK(m.io.captures == 1 && m.rt.readState() == ReadState::Capturing && m.rt.cameraActive());
   CHECK(m.io.lastPlan.aid == system::CaptureAid::None);
   // while the camera exposes, a navigation cue from the phone must not shake the picture
   uint8_t cmd[4]; protocol::packBleCommand(protocol::BleCommand::Left, 7, cmd);
   CHECK(m.rt.onBleCommand(cmd, 4, m.t));
   m.resetDrive(); m.tick(300); CHECK(m.maxDrive == 0);
   m.rt.onCaptureDone(true, m.t); CHECK(m.rt.readState() == ReadState::Uploading && !m.rt.cameraActive());
   m.resetDrive(); m.tick(4000);
   ticksWhileWaiting = m.drivenTicks;
   CHECK(m.drivenTicks > 0 && m.io.said(Prompt::WaitFiller));                     // heartbeat taps + "Okuyorum."
   m.rt.onAnswer(ReadResult::Ok, m.t);
   CHECK(m.io.plays == 1 && m.rt.readState() == ReadState::Playing);
   CHECK(m.io.last(BleEvent::CameraResult) && (*m.io.last(BleEvent::CameraResult))[6] == 0);
   CHECK(m.io.count(BleEvent::Read) == 0);                                        // the phone must not start its own read
   m.s.audioBusy = true; m.tick(500); m.s.audioBusy = false; m.rt.onPlaybackDone(m.t);
   CHECK(m.rt.readState() == ReadState::Idle);
   m.tick(200);
   m.press(true, false, 80, 120); m.press(true, false, 80, 600);                 // double READ
   CHECK(m.io.replays == 1 && m.io.count(BleEvent::Repeat) == 0);}

  // ================= read: dark, dim, timeout, STOP, camera fault =================
  {++cases;Sim m; m.tick(100); m.tap(); m.rt.onPreview(20, m.t); m.tick(50);
   CHECK(m.io.captures == 0 && m.io.said(Prompt::AskForLight) && m.rt.readState() == ReadState::Idle);
   CHECK((*m.io.last(BleEvent::CameraResult))[6] == uint8_t(ReadResult::Dark));
   CHECK(m.io.last(BleEvent::LightState) && (*m.io.last(BleEvent::LightState))[6] == 0);}
  {++cases;Sim m; m.tick(100); m.tap(); m.rt.onPreview(60, m.t);
   CHECK(m.rt.readState() == ReadState::WaitStill && m.io.said(Prompt::WaitHoldSteady));
   m.walking = true; m.tick(800); CHECK(m.io.captures == 0);                       // shaking: keeps waiting (1.2 s limit)
   m.walking = false; m.tick(300); CHECK(m.io.captures == 1 && m.io.lastPlan.waitForStill);}
  {++cases;Sim m; m.tick(100); m.tap(); m.rt.onPreview(150, m.t); m.tick(100); m.rt.onCaptureDone(true, m.t);
   m.tick(25000);                                                                 // the answer never comes
   CHECK(m.io.said(Prompt::ReadTimeout) && m.io.said(Prompt::WaitSlow) && m.io.cancels >= 1);
   CHECK((*m.io.last(BleEvent::CameraResult))[6] == uint8_t(ReadResult::Timeout) && m.rt.readState() == ReadState::Idle);}
  {++cases;Sim m; m.tick(100); m.tap(); m.rt.onPreview(150, m.t); m.tick(100); m.rt.onCaptureDone(true, m.t); m.tick(1000);
   const unsigned c0 = m.io.cancels; m.resetDrive();
   m.press(false, true, 60, 400);                                                 // STOP while waiting: on the press edge
   CHECK(m.io.cancels == c0 + 1 && m.rt.readState() == ReadState::Idle && m.io.count(BleEvent::Stopped) == 1);
   CHECK((*m.io.last(BleEvent::CameraResult))[6] == uint8_t(ReadResult::Cancelled) && m.maxDrive >= 900);
   m.rt.onAnswer(ReadResult::Ok, m.t); CHECK(m.io.plays == 0);}                    // a late answer is ignored
  {++cases;Sim m; m.tick(100); m.tap(); m.tick(3000);                             // preview never reported
   CHECK(m.rt.readState() == ReadState::Idle && (*m.io.last(BleEvent::CameraResult))[6] == uint8_t(ReadResult::Camera));
   m.press(true, false, 80, 120); m.press(true, false, 80, 600);
   CHECK(m.io.said(Prompt::NothingToRepeat));}

  // ================= no WiFi: the phone reads, or nothing can =================
  {++cases;Sim m({}, false, true); m.tick(100); m.tap();
   CHECK(m.io.count(BleEvent::Read) == 1 && m.io.said(Prompt::ReadPhone) && m.io.previews == 0);
   m.press(true, false, 80, 120); m.press(true, false, 80, 600);
   CHECK(m.io.count(BleEvent::Repeat) == 1);                                       // the phone has the text
   Sim n({}, false, false); n.tick(100); n.tap();
   CHECK(n.io.said(Prompt::ReadNoLink) && n.io.count(BleEvent::Read) == 0);}

  // ================= status, volume, SOS chord =================
  {++cases;Sim m; m.s.clockValid = true; m.s.hour24 = 7; m.s.minute = 40; m.tick(100);
   m.press(true, false, 1700, 100);                                              // no mic: the agent menu
   CHECK(m.rt.menuOpen() && m.io.said(Prompt::MenuOpen) && m.io.said(Prompt::MenuStatus));
   m.press(true, false, 1700, 100);                                              // its first entry: the status
   CHECK(!m.rt.menuOpen() && m.io.said(Prompt::BatteryGood) && m.io.said(Prompt::LinkWifi) && m.io.said(Prompt::ObstacleNoSensor) && m.rt.clockActive());
   m.tick(9000);
   m.press(false, true, 1700, 300);
   CHECK(m.io.volume == system::VolumeLevel::High);
   m.resetDrive();
   m.read = true; m.tick(100); m.stop = true; m.tick(3200); m.read = m.stop = false; m.tick(300);
   CHECK(m.io.count(BleEvent::SosTriggered) == 1 && m.io.said(Prompt::SosSending) && m.io.sosSends == 1 && m.maxDrive >= 900);
   CHECK(m.io.lastSos == agent::SosKind::Manual && m.rt.sosState() == SosState::Sending);
   m.rt.onSosResult(agent::SosResult::Sent, m.t); CHECK(m.io.said(Prompt::SosSentServer) && m.rt.sosState() == SosState::Idle);
   CHECK(m.io.volume == system::VolumeLevel::High);                                // the chord is not a STOP long press
   // STOP first, then READ: found by the step in the ladder level (STOP-only level learned above)
   m.stop = true; m.tick(200); m.read = true; m.tick(3200); m.read = m.stop = false; m.tick(300);
   CHECK(m.io.count(BleEvent::SosTriggered) == 2 && m.io.sosSends == 2);
   // no WiFi, no phone: says so, keeps retrying while WiFi is down, gives up after the window
   Sim n({}, false, false); n.tick(100); n.read = true; n.tick(100); n.stop = true; n.tick(3200); n.read = n.stop = false; n.tick(100);
   CHECK(n.io.said(Prompt::SosRetrying) && n.io.sosSends == 0 && n.rt.sosState() == SosState::WaitRetry);
   n.tick(40000); CHECK(n.io.sosSends == 0);
   n.s.wifiReady = true; n.tick(21000); CHECK(n.io.sosSends == 1);                // WiFi back: sent
   n.rt.onSosResult(agent::SosResult::Network, n.t); CHECK(n.rt.sosState() == SosState::WaitRetry);
   n.s.wifiReady = false; n.tick(130000);
   CHECK(n.rt.sosState() == SosState::Idle && n.io.said(Prompt::SosFailed) && n.io.sosSends == 1);
   // no WiFi but a phone: the phone's SMS path, said as such once the phone was heard after the event
   Sim p({}, false, true); p.beats = true; p.tick(100); p.read = true; p.tick(100); p.stop = true; p.tick(3200);
   CHECK(p.io.count(BleEvent::SosTriggered) == 1 && p.io.said(Prompt::SosSending) && !p.io.said(Prompt::SosSent));
   p.read = p.stop = false; p.tick(3000);
   CHECK(p.io.saidCount(Prompt::SosSent) == 1 && !p.io.said(Prompt::SosRetrying));
   p.tick(150000); CHECK(p.rt.sosState() == SosState::Idle && !p.io.said(Prompt::SosFailed) && p.io.saidCount(Prompt::SosSent) == 1);}

  // ================= "sent to the phone" only when a phone has it =================
  {++cases;const auto chord = [](Sim& m) { m.read = true; m.tick(100); m.stop = true; m.tick(3200); m.read = m.stop = false; m.tick(100); };
   // a stranger's link without encryption or subscription, or a program that never speaks the app's language
   for (const bool accepts : {false, true}) {
     Sim m({}, false, true); m.io.accepts = accepts; m.tick(100); chord(m); m.tick(8000);
     CHECK(!m.io.said(Prompt::SosSent) && m.io.saidCount(Prompt::SosRetrying) == 1);
     m.s.wifiReady = true; m.tick(21000); CHECK(m.io.sosSends == 1);                // the server path was never given up
     m.rt.onSosResult(agent::SosResult::Sent, m.t); CHECK(m.io.said(Prompt::SosSentServer));
     Sim f({}, false, true); f.io.accepts = accepts; f.tick(100); chord(f); f.tick(130000);
     CHECK(f.io.saidCount(Prompt::SosFailed) == 1 && !f.io.said(Prompt::SosSent) && f.rt.sosState() == SosState::Idle);
   }
   // the server refuses or has no contacts: the same question
   for (const agent::SosResult r : {agent::SosResult::NotConfigured, agent::SosResult::RateLimited}) {
     const Prompt why = r == agent::SosResult::NotConfigured ? Prompt::SosNotConfigured : Prompt::SosRateLimited;
     Sim q; q.tick(100); chord(q); q.rt.onSosResult(r, q.t);
     CHECK(!q.io.said(Prompt::SosSent) && !q.io.said(why) && q.rt.sosState() != SosState::Idle && q.io.kept != 0);   // not settled: outlives a reset
     q.tick(7000); CHECK(q.io.saidCount(why) == 1 && !q.io.said(Prompt::SosSent) && q.rt.sosState() == SosState::Idle && q.io.kept == 0);
     Sim h; h.beats = true; h.tick(100); chord(h); h.rt.onSosResult(r, h.t); h.tick(3000);
     CHECK(h.io.saidCount(Prompt::SosSent) == 1 && !h.io.said(why) && h.rt.sosState() == SosState::Idle);
   }
   // the phone goes out of range right after the event, or comes back only after it: it does not have the alarm
   Sim g({}, false, true); g.beats = true; g.tick(100); g.read = true; g.tick(100); g.stop = true; g.tick(3200); g.s.phoneConnected = false;
   g.read = g.stop = false; g.tick(4000); g.s.phoneConnected = true; g.tick(130000);
   CHECK(g.io.count(BleEvent::SosTriggered) == 1 && !g.io.said(Prompt::SosSent) && g.io.said(Prompt::SosRetrying) && g.io.said(Prompt::SosFailed));
   Sim k({}, false, false); k.beats = true; k.tick(100); chord(k); k.s.phoneConnected = true; k.tick(130000);
   CHECK(!k.io.said(Prompt::SosSent) && k.io.said(Prompt::SosFailed));
   // Wi-Fi fails while the phone already has it: "could not be sent" would be false
   Sim w; w.beats = true; w.tick(100); chord(w); w.tick(3000); w.rt.onSosResult(agent::SosResult::Network, w.t);
   CHECK(w.io.saidCount(Prompt::SosSent) == 1 && !w.io.said(Prompt::SosRetrying) && w.rt.sosState() == SosState::WaitRetry);
   w.tick(21000); CHECK(w.io.sosSends == 2);
   for (int i = 0; i < 4; ++i) { if (w.rt.sosState() == SosState::Sending) w.rt.onSosResult(agent::SosResult::Network, w.t); w.tick(21000); }
   CHECK(!w.io.said(Prompt::SosFailed) && w.io.saidCount(Prompt::SosSent) == 1 && w.rt.sosState() == SosState::Idle);}

  // ================= Bluetooth did not start: no word of an open setup =================
  {++cases;PocConfig c; c.provisioned = false; c.wifiCount = 0; c.setupLink = false;
   Sim m(c, false, false); m.tick(700000);
   CHECK(!m.io.said(Prompt::SetupOpen) && m.io.saidCount(Prompt::SetupRejected) == 1);
   PocConfig d; d.setupAtBoot = true; d.setupLink = false;                          // STOP held, settings stored: back to the daily mode
   Sim n(d); n.tick(100); CHECK(!n.rt.setupWindowOpen(n.t) && n.io.said(Prompt::SetupRejected) && !n.io.said(Prompt::SetupOpen));}

  // ================= fall: pre-alarm, cancel, confirm =================
  {++cases;PocConfig c; c.fallMode = FallMode::On; Sim m(c);
   auto fall = [&]() { m.accelZ = 250; m.tick(200); m.accelZ = 3600; m.tick(40); m.accelZ = 1000; m.tick(6000); };
   m.tick(100); fall();
   CHECK(m.io.count(BleEvent::FallSuspected) == 1 && m.io.said(Prompt::FallQuestion));
   CHECK((*m.io.last(BleEvent::FallSuspected))[6] >= 29 && (*m.io.last(BleEvent::FallSuspected))[6] <= 30);
   m.resetDrive(); m.tick(300); CHECK(m.maxDrive >= 900);                          // urgent tacton, never weakened
   m.press(false, true, 60, 200);
   CHECK(m.io.count(BleEvent::FallCancelled) == 1 && m.io.said(Prompt::FallCancelled) && m.io.count(BleEvent::FallConfirmed) == 0);
   m.tick(2000); fall(); m.tick(31000);
   CHECK(m.io.count(BleEvent::FallConfirmed) == 1 && m.io.said(Prompt::HelpCalling));
   CHECK(m.io.sosSends == 1 && m.io.lastSos == agent::SosKind::Fall);
   Sim off; off.tick(100); off.accelZ = 250; off.tick(200); off.accelZ = 3600; off.tick(40); off.accelZ = 1000; off.tick(6000);
   CHECK(off.io.count(BleEvent::FallSuspected) == 0);}                            // Standard profile: off unless asked

  // ================= the STOP key hit by the falling wrist cancels nothing; pressed in the countdown it does =================
  {++cases; using protocol::BleCommand; PocConfig c; c.fallMode = FallMode::On; uint8_t p[4], seq = 60;
   auto hit = [](Sim& m) { m.accelZ = 250; m.tick(200); m.accelZ = 3600; m.tick(40); m.accelZ = 1000; };
   for (const uint32_t after : {0u, 500u, 1400u, 3000u, 5000u}) {                 // the bounce and the stillness
     for (const uint32_t held : {60u, 150u, 600u, 2500u}) {
       if (after + held > 5400u) continue;                                        // the countdown starts at about 5.5 s
       Sim m(c); m.tick(100); hit(m); m.tick(after); m.press(false, true, held, 0);
       CHECK(m.rt.fall().state() != health::FallState::Idle);
       m.tick(50000);
       CHECK(m.io.count(BleEvent::FallSuspected) == 1 && m.io.sosSends == 1 && !m.io.said(Prompt::FallCancelled));
     }
   }
   Sim b(c); b.tick(100); b.accelZ = 250; b.tick(150); b.stop = true; b.tick(50);  // pressed before the impact, let go after it
   b.accelZ = 3600; b.tick(40); b.accelZ = 1000; b.tick(100); b.stop = false; b.tick(50000);
   CHECK(b.io.count(BleEvent::FallSuspected) == 1 && b.io.sosSends == 1);
   Sim r(c); r.tick(100); hit(r); r.tick(2000);                                   // "stop everything" on the phone: no alarm runs yet
   protocol::packBleCommand(BleCommand::StopAll, ++seq, p); CHECK(r.rt.onBleCommand(p, 4, r.t)); r.tick(50000);
   CHECK(r.io.sosSends == 1);
   for (const uint32_t held : {60u, 150u, 600u}) {                                // meant: once the question has been asked
     Sim m(c); m.tick(100); hit(m); m.tick(1000); m.press(false, true, 100, 0); m.tick(8000);
     CHECK(m.rt.fall().state() == health::FallState::PreAlarm);
     m.press(false, true, held, 200);
     CHECK(m.io.count(BleEvent::FallCancelled) == 1 && m.io.said(Prompt::FallCancelled));
     m.tick(60000); CHECK(m.io.sosSends == 0);
   }
   // the chord during the countdown is a call of its own, and the fall is still reported: two are better than none (PROTOKOL.md)
   Sim two(c); two.tick(100); hit(two); two.tick(8000);
   two.read = true; two.tick(100); two.stop = true; two.tick(3200); two.read = two.stop = false; two.tick(100);
   CHECK(two.io.sosSends == 1 && two.io.lastSos == agent::SosKind::Manual && two.io.count(BleEvent::FallCancelled) == 0);
   two.rt.onSosResult(agent::SosResult::Sent, two.t); two.tick(40000);
   CHECK(two.io.sosSends == 2 && two.io.lastSos == agent::SosKind::Fall);}

  // ================= STOP (5) of the phone ends its route cue; only STOP_ALL (7) and the key cancel an alarm =================
  {++cases;PocConfig c; c.fallMode = FallMode::On; uint8_t p[4], seq = 100;
   auto phone = [&](Sim& m, protocol::BleCommand op) { protocol::packBleCommand(op, ++seq, p); return m.rt.onBleCommand(p, 4, m.t); };
   auto fall = [](Sim& m) { m.accelZ = 250; m.tick(200); m.accelZ = 3600; m.tick(40); m.accelZ = 1000; m.tick(6000); };
   Sim m(c); m.tick(100); fall(m);
   CHECK(m.rt.fall().state() == health::FallState::PreAlarm);
   // the screen goes dark, or the route is on hold: again and again while the wearer lies on the ground
   for (int i = 0; i < 6; ++i) { CHECK(phone(m, protocol::BleCommand::Stop)); m.tick(5000); }
   CHECK(m.io.count(BleEvent::FallCancelled) == 0 && !m.io.said(Prompt::FallCancelled));
   m.tick(1500);
   CHECK(m.io.count(BleEvent::FallConfirmed) == 1 && m.io.sosSends == 1 && m.io.lastSos == agent::SosKind::Fall);
   CHECK(m.io.count(BleEvent::Stopped) == 0);                                      // that event is the key's word
   // the wearer's own "stop everything" on the phone still cancels, also with the number of the last packet
   Sim n(c); n.tick(100); fall(n); CHECK(phone(n, protocol::BleCommand::Stop));
   protocol::packBleCommand(protocol::BleCommand::StopAll, seq, p); CHECK(n.rt.onBleCommand(p, 4, n.t));
   CHECK(n.io.count(BleEvent::FallCancelled) == 1 && n.io.said(Prompt::FallCancelled));
   n.tick(40000); CHECK(n.io.sosSends == 0 && n.io.count(BleEvent::FallConfirmed) == 0);
   // the countdown of a spoken call for help
   PocConfig v; v.micPresent = true;
   auto help = [&](Sim& k) { k.tick(100); k.read = true; k.tick(1200); k.read = false; k.tick(30);
     k.rt.onAgentReply(ReadResult::Ok, "sos", false, k.t); k.tick(100); };
   Sim a(v); help(a); CHECK(a.rt.sosState() == SosState::Countdown);
   CHECK(phone(a, protocol::BleCommand::Stop)); CHECK(a.rt.sosState() == SosState::Countdown && !a.io.said(Prompt::SosCancelled));
   a.tick(20000); CHECK(a.io.sosSends == 1);
   Sim b(v); help(b); CHECK(phone(b, protocol::BleCommand::StopAll)); CHECK(b.rt.sosState() == SosState::Idle && b.io.said(Prompt::SosCancelled));
   b.tick(20000); CHECK(b.io.sosSends == 0);
   // its own cue it does take back; a smoke alarm and a read are not the route's
   Sim d; d.tick(1000); CHECK(phone(d, protocol::BleCommand::Right)); d.tick(20); CHECK(d.rt.tactons().busy());
   CHECK(phone(d, protocol::BleCommand::Stop)); CHECK(!d.rt.tactons().busy());
   d.tick(1000); CHECK(phone(d, protocol::BleCommand::AlertSmoke)); d.tick(20);
   CHECK(phone(d, protocol::BleCommand::Stop)); CHECK(d.rt.tactons().active() == haptics::TactonId::AlarmSmoke);
   d.tick(3000); d.tap(); d.rt.onPreview(150, d.t); d.tick(100); CHECK(d.rt.readState() == ReadState::Capturing);
   CHECK(phone(d, protocol::BleCommand::Stop)); CHECK(d.rt.readState() == ReadState::Capturing && d.io.cancels == 0);
   CHECK(phone(d, protocol::BleCommand::StopAll)); CHECK(d.rt.readState() == ReadState::Idle);}

  // ================= the phone sends its profile at every connection: an alarm that has begun goes on =================
  {++cases; using protocol::BleCommand; uint8_t p[4], seq = 150;
   auto phone = [&](Sim& m, BleCommand op) { protocol::packBleCommand(op, ++seq, p); return m.rt.onBleCommand(p, 4, m.t); };
   const BleCommand all[] = {BleCommand::ProfileChild, BleCommand::ProfileStandard, BleCommand::ProfileSenior, BleCommand::ProfileExpert};
   for (const FallMode mode : {FallMode::On, FallMode::Profile}) {
     for (const BleCommand op : all) {
       for (const uint32_t after : {300u, 1000u, 3000u, 12000u}) {              // the bounce, stillness, the countdown
         PocConfig c; c.fallMode = mode; c.profile = system::UserProfileKind::Senior;
         Sim m(c); m.tick(100); m.accelZ = 250; m.tick(200); m.accelZ = 3600; m.tick(40); m.accelZ = 1000; m.tick(after);
         CHECK(m.rt.fall().state() != health::FallState::Idle);
         m.s.phoneConnected = true; CHECK(phone(m, op)); CHECK(phone(m, BleCommand::QuietOff)); m.tick(50000);
         CHECK(m.io.sosSends == 1 && m.io.count(BleEvent::FallConfirmed) == 1 && m.io.count(BleEvent::FallCancelled) == 0);
       }
     }
   }
   // after it, a profile without fall detection holds
   PocConfig c; c.fallMode = FallMode::Profile; c.profile = system::UserProfileKind::Senior;
   Sim m(c); m.tick(100); CHECK(phone(m, BleCommand::ProfileStandard));
   m.accelZ = 250; m.tick(200); m.accelZ = 3600; m.tick(40); m.accelZ = 1000; m.tick(60000); CHECK(m.io.sosSends == 0);
   // "düşme algısını kapat" while the countdown runs: STOP is what cancels it, so the question is asked again
   PocConfig t; t.fallMode = FallMode::On; t.micPresent = true;
   Sim o(t); o.tick(100); o.accelZ = 250; o.tick(200); o.accelZ = 3600; o.tick(40); o.accelZ = 1000; o.tick(6000);
   CHECK(o.io.saidCount(Prompt::FallQuestion) == 1);
   o.read = true; o.tick(1200); o.read = false; o.tick(30); o.rt.onAgentReply(ReadResult::Ok, "fall=0", false, o.t); o.tick(100);
   CHECK(!o.rt.fall().enabled() && o.rt.fall().state() == health::FallState::PreAlarm && o.io.saidCount(Prompt::FallQuestion) == 2);
   o.tick(40000); CHECK(o.io.sosSends == 1);
   // the same profile again changes nothing: not the volume chosen with the key either
   Sim u; u.tick(100); const auto was = u.rt.preferences().volume; u.press(false, true, 1700, 300);
   const auto chosen = u.rt.preferences().volume; CHECK(chosen != was);
   CHECK(phone(u, BleCommand::ProfileStandard)); CHECK(u.rt.preferences().volume == chosen);
   CHECK(phone(u, BleCommand::ProfileSenior)); CHECK(u.rt.preferences().volume == u.rt.profile().defaultVolume);
   // both keys held for the SOS, its countdown, and an SOS that waits for the network
   for (const BleCommand op : all) {
     Sim k; k.tick(100); k.read = true; k.tick(100); k.stop = true; k.tick(2000); CHECK(phone(k, op)); k.tick(1200);
     k.read = k.stop = false; k.tick(500); CHECK(k.io.sosSends == 1);
     PocConfig v; v.micPresent = true;
     Sim h(v); h.tick(100); h.read = true; h.tick(1200); h.read = false; h.tick(30);
     h.rt.onAgentReply(ReadResult::Ok, "sos", false, h.t); h.tick(100); CHECK(h.rt.sosState() == SosState::Countdown);
     CHECK(phone(h, op)); h.tick(20000); CHECK(h.io.sosSends == 1);
     Sim w({}, false, false); w.tick(100); w.read = true; w.tick(100); w.stop = true; w.tick(3200); w.read = w.stop = false; w.tick(100);
     CHECK(w.rt.sosState() == SosState::WaitRetry && phone(w, op)); w.s.wifiReady = true; w.tick(20100); CHECK(w.io.sosSends == 1);
   }}

  // ================= obstacle sonar and haptic priority =================
  unsigned obstaclePulses = 0;
  {++cases;PocConfig c; c.tofPresent = true; Sim m(c); m.walking = true; m.tick(2000);
   CHECK(m.rt.walking());
   m.tofMm = 3500; m.tick(500); CHECK(m.rt.obstacle().zone == sensors::ObstacleZone::Clear);
   // a navigation cue is playing when something comes close: the urgent sonar takes over
   uint8_t cmd[4]; protocol::packBleCommand(protocol::BleCommand::Right, 1, cmd); CHECK(m.rt.onBleCommand(cmd, 4, m.t));
   m.tick(20); CHECK(m.rt.tactons().busy());
   m.tofMm = 600; m.resetDrive(); unsigned urgentSeen = 0;
   for (int i = 0; i < 100; ++i) { m.tick(10); urgentSeen += m.rt.obstacle().urgentEvent; obstaclePulses += m.rt.obstacle().pulse; }
   CHECK(urgentSeen == 1 && !m.rt.tactons().busy() && m.maxDrive >= 900 && obstaclePulses >= 7);
   // a safety alarm (smoke, from the phone) is never cut by the obstacle
   m.tofMm = 3500; m.tick(1000);
   protocol::packBleCommand(protocol::BleCommand::AlertSmoke, 2, cmd); CHECK(m.rt.onBleCommand(cmd, 4, m.t));
   m.tofMm = 600; m.tick(200);
   CHECK(m.rt.tactons().busy() && m.rt.tactons().active() == haptics::TactonId::AlarmSmoke);
   // standing still in front of a wall: silent
   m.tick(2000); m.walking = false; m.tofMm = 1200; m.tick(3000); m.resetDrive(); m.tick(2000);
   CHECK(m.rt.obstacle().zone == sensors::ObstacleZone::Near && m.drivenTicks == 0);
   // a read switches the sonar off (the page in front of the camera is not an obstacle)
   m.tap(); CHECK(!m.rt.obstacleActive() && m.rt.readState() == ReadState::Preview);
   m.press(false, true, 60, 200); m.tick(200); CHECK(m.rt.obstacleActive());
   // the sensor stops answering: said once
   m.tofMm = 0; m.tick(5000); CHECK(m.io.saidCount(Prompt::ObstacleFault) == 1);
   m.tofMm = 1200; m.tick(500); CHECK(m.io.saidCount(Prompt::ObstacleOn) == 2);}
  {++cases;Sim m; m.walking = true; m.tofMm = 600; m.tick(3000);                  // no sensor at boot: nothing
   CHECK(!m.rt.obstacleActive() && m.drivenTicks == 0);}

  // ================= power =================
  {++cases;Sim m; m.tick(1500); m.s.cellMv = 3400; m.tick(1500);
   CHECK(m.io.count(BleEvent::LowBattery) == 0);                                   // one or two low readings: a WiFi sag
   m.tick(2000); CHECK(m.io.count(BleEvent::LowBattery) == 1 && m.io.said(Prompt::BatteryLowWarn) && m.rt.lowBattery());
   m.tick(20000); CHECK(m.io.count(BleEvent::LowBattery) == 1);
   CHECK((m.rt.flags() & 2) && !(m.rt.flags() & 4));
   m.s.cellMv = 3700; m.tick(1500); CHECK(!m.rt.lowBattery() && (m.rt.flags() & 4));
   m.s.cellMv = 0; m.tick(1500); CHECK(m.rt.usbPowered() && (m.rt.flags() & 1));
   const auto* st = m.io.last(BleEvent::Status); CHECK(st != nullptr);}

  // ================= BLE commands =================
  {++cases;Sim m; m.tick(100); uint8_t p[4];
   protocol::packBleCommand(protocol::BleCommand::Heartbeat, 40, p);
   CHECK(m.rt.onBleCommand(p, 4, m.t) && (*m.io.last(BleEvent::Ack))[2] == 40 && (*m.io.last(BleEvent::Ack))[6] == 0);
   const size_t n = m.io.events.size();
   CHECK(!m.rt.onBleCommand(p, 4, m.t) && m.io.events.size() == n);                // duplicate sequence
   uint8_t bad[4] = {1, 3, 41, 0}; CHECK(!m.rt.onBleCommand(bad, 4, m.t));         // bad checksum
   uint8_t fix[4] = {1, 8, 42, 0}; fix[3] = protocol::bleChecksum(fix, 3); CHECK(!m.rt.onBleCommand(fix, 4, m.t));   // WAIT_FIX is local-only
   // profile: senior -> sensitive fall detection on, earlier obstacle warnings, louder
   protocol::packBleCommand(protocol::BleCommand::ProfileSenior, 43, p); CHECK(m.rt.onBleCommand(p, 4, m.t));
   CHECK(m.rt.fall().enabled() && m.rt.fall().config().impactMg == 2300 && m.io.volume == system::VolumeLevel::High);
   // haptic clock: unknown time first, then 7:40 = LONG short short | LONG LONG short short
   protocol::packBleCommand(protocol::BleCommand::HapticClock, 44, p);
   CHECK(!m.rt.onBleCommand(p, 4, m.t) && m.io.said(Prompt::ClockUnknown) && (*m.io.last(BleEvent::Ack))[6] == 1);
   m.tick(1000);
   m.s.clockValid = true; m.s.hour24 = 7; m.s.minute = 40;
   protocol::packBleCommand(protocol::BleCommand::HapticClock, 45, p);
   m.tick(10); CHECK(m.rt.onBleCommand(p, 4, m.t));
   std::vector<uint32_t> on; bool was = false; uint32_t since = 0;
   for (int i = 0; i < 1000 && (m.rt.clockActive() || was); ++i) { m.tick(10); bool d = m.io.drive > 0;
     if (d && !was) { since = m.t; }
     if (!d && was) { on.push_back(m.t - since); }
     was = d; }
   CHECK(on.size() == 7);
   if (on.size() == 7) { const uint32_t split = (480 + 140) / 2;   // senior clock timing
     const bool longs[7] = {true, false, false, true, true, false, false};
     for (int i = 0; i < 7; ++i) CHECK((on[i] > split) == longs[i]); }
   // light check through the camera
   protocol::packBleCommand(protocol::BleCommand::LightCheck, 46, p); CHECK(m.rt.onBleCommand(p, 4, m.t));
   CHECK(m.io.previews == 1); m.rt.onPreview(200, m.t);
   CHECK((*m.io.last(BleEvent::LightState))[6] == 2 && m.io.said(Prompt::LightBright));
   // quiet mode: a read is felt, not heard
   protocol::packBleCommand(protocol::BleCommand::QuietOn, 47, p); CHECK(m.rt.onBleCommand(p, 4, m.t));
   const size_t prompts0 = m.io.prompts.size(); const unsigned earcons0 = m.io.earcons;
   m.tap(); m.rt.onPreview(150, m.t); m.tick(100); m.rt.onCaptureDone(true, m.t); m.tick(5000);
   CHECK(m.io.prompts.size() == prompts0 && m.io.earcons == earcons0);
   // STOP from the phone
   protocol::packBleCommand(protocol::BleCommand::StopAll, 48, p); CHECK(m.rt.onBleCommand(p, 4, m.t));
   CHECK(m.rt.readState() == ReadState::Idle && m.io.count(BleEvent::Stopped) >= 1);
   // events carry the battery voltage and the nRF52 flag layout
   const auto* e = m.io.last(BleEvent::Stopped);
   CHECK(e && ((*e)[3] | ((*e)[4] << 8)) == 3900 && ((*e)[5] & 4) && ((*e)[5] & 8));}

  // ================= load arbiter: camera waits for the motor and the drum =================
  {++cases;Sim m; m.tick(100); m.tap(); m.s.drumMoving = true; m.rt.onPreview(150, m.t); m.tick(300);
   CHECK(m.io.captures == 0 && m.rt.load().active(system::Load::Drum));
   m.s.drumMoving = false; m.tick(20);
   CHECK(m.io.captures == 1 && m.rt.load().active(system::Load::Camera) && !m.rt.load().active(system::Load::Haptic));
   m.rt.onCaptureDone(false, m.t);
   CHECK(m.rt.readState() == ReadState::Idle && !m.rt.load().active(system::Load::Camera));
   CHECK((*m.io.last(BleEvent::CameraResult))[6] == uint8_t(ReadResult::Camera));}

  // ================= phone-free: push-to-talk agent =================
  PocConfig mic; mic.micPresent = true;
  auto talk = [](Sim& m, uint32_t speakMs) {   // hold READ past the talk threshold, speak, release
    m.read = true; m.tick(700 + speakMs); m.read = false; m.tick(30);
  };
  {++cases;Sim m(mic); m.tick(100);
   m.read = true; m.tick(700);
   CHECK(m.rt.readState() == ReadState::Listening && m.io.listens == 1 && m.io.earcons >= 1);
   m.tick(1500); m.read = false; m.tick(30);
   CHECK(m.io.sent == 1 && m.io.dropped == 0 && m.rt.readState() == ReadState::AgentWait);
   CHECK(!m.io.said(Prompt::BatteryGood));                                         // the long press is a question now
   // settings first (saved, heard in the reply), flow actions after the speech
   m.rt.onAgentReply(ReadResult::Ok, "volume=2,quiet=1,read", true, m.t);
   CHECK(m.io.volume == system::VolumeLevel::High && m.rt.preferences().quietMode);
   CHECK(m.io.saves >= 1 && m.io.saved.quiet && m.io.saved.volume == system::VolumeLevel::High);
   CHECK(m.rt.readState() == ReadState::AgentPlaying && m.io.plays == 1 && m.rt.pendingActions() == 1);
   m.tick(500); CHECK(m.io.previews == 0);
   m.rt.onPlaybackDone(m.t); m.tick(20);
   CHECK(m.rt.readState() == ReadState::Preview && m.io.previews == 1 && m.rt.pendingActions() == 0);
   m.rt.onPreview(150, m.t); m.tick(300);
   CHECK(m.io.captures == 1 && m.io.lastTarget == UploadTarget::Read);
   // barge-in: holding READ over a spoken answer stops it and listens (pending actions dropped)
   {Sim b(mic); b.tick(100); talk(b, 600); b.rt.onAgentReply(ReadResult::Ok, "read", true, b.t);
    CHECK(b.rt.readState() == ReadState::AgentPlaying && b.rt.pendingActions() == 1);
    const unsigned stops0 = b.io.stops; b.read = true; b.tick(700);
    CHECK(b.rt.readState() == ReadState::Listening && b.io.stops > stops0 && b.rt.pendingActions() == 0);
    b.tick(500); b.read = false; b.tick(30); CHECK(b.io.sent == 2);
    b.rt.onPlaybackDone(b.t); CHECK(b.rt.readState() == ReadState::AgentWait);}   // the late "done" changes nothing
   // the reply is what "repeat" plays back
   m.press(false, true, 60, 100);
   Sim r(mic); r.tick(100); talk(r, 800); r.rt.onAgentReply(ReadResult::Ok, "", true, r.t); r.rt.onPlaybackDone(r.t); r.tick(20);
   r.press(true, false, 80, 120); r.press(true, false, 80, 600);
   CHECK(r.io.replays == 1);}

  {++cases;Sim m(mic); m.tick(100); talk(m, 900);   // "look": the agent's camera turn
   m.rt.onAgentReply(ReadResult::Ok, "look", false, m.t); m.tick(20);
   CHECK(m.rt.readState() == ReadState::Preview && m.rt.uploadTarget() == UploadTarget::Look);
   m.rt.onPreview(150, m.t); m.tick(300);
   CHECK(m.io.captures == 1 && m.io.lastTarget == UploadTarget::Look);
   m.rt.onCaptureDone(true, m.t); m.rt.onAnswer(ReadResult::Ok, m.t);
   CHECK(m.rt.readState() == ReadState::Playing && m.rt.uploadTarget() == UploadTarget::Read);
   m.rt.onPlaybackDone(m.t); m.tick(20);
   // a later plain READ uploads to /v1/read again
   m.tap(); m.rt.onPreview(150, m.t); m.tick(300); CHECK(m.io.captures == 2 && m.io.lastTarget == UploadTarget::Read);}

  {++cases;Sim m(mic); m.tick(100);   // too short, STOP, chord, no WiFi, no mic, failures, timeout
   m.read = true; m.tick(700); m.read = false; m.tick(30);
   CHECK(m.io.dropped == 1 && m.io.sent == 0 && m.io.said(Prompt::AgentTooShort) && m.rt.readState() == ReadState::Idle);
   m.read = true; m.tick(900); m.stop = true; m.tick(100);
   CHECK(m.io.dropped == 2 && m.rt.readState() == ReadState::Idle);              // STOP joins: recording dropped
   m.tick(3200); m.read = m.stop = false; m.tick(100);
   CHECK(m.io.count(BleEvent::SosTriggered) == 1 && m.io.sosSends == 1);       // ...and the held chord is still SOS
   m.rt.onSosResult(agent::SosResult::Sent, m.t); m.tick(2000);
   talk(m, 800); CHECK(m.rt.readState() == ReadState::AgentWait);
   const unsigned cancels0 = m.io.cancels;
   m.press(false, true, 60, 100);
   CHECK(m.rt.readState() == ReadState::Idle && m.io.cancels == cancels0 + 1);
   m.rt.onAgentReply(ReadResult::Ok, "read", true, m.t); m.tick(50);
   CHECK(m.io.plays == 0 && m.io.previews == 0);                                 // a late reply is ignored
   talk(m, 800); m.rt.onAgentReply(ReadResult::Unavailable, nullptr, false, m.t);
   CHECK(m.io.said(Prompt::AgentUnavailable) && m.rt.readState() == ReadState::Idle);
   talk(m, 800); m.rt.onAgentReply(ReadResult::Network, nullptr, false, m.t); CHECK(m.io.said(Prompt::AgentFailed));
   talk(m, 800); m.rt.onAgentReply(ReadResult::Config, nullptr, false, m.t); CHECK(m.io.said(Prompt::AgentNoLink));
   talk(m, 800); const unsigned c1 = m.io.cancels; m.tick(60000);
   CHECK(m.rt.readState() == ReadState::Idle && m.io.saidCount(Prompt::AgentFailed) == 2 && m.io.cancels == c1 + 1);
   Sim n(mic, false, false); n.tick(100); talk(n, 500);
   CHECK(n.io.listens == 0 && n.io.said(Prompt::AgentNoLink) && n.io.said(Prompt::BatteryGood) && n.io.said(Prompt::LinkNone));
   Sim f(mic); f.io.micOk = false; f.tick(100); talk(f, 500);
   CHECK(f.io.said(Prompt::MicFailed) && f.rt.readState() == ReadState::Idle);
   Sim none; none.tick(100); none.read = true; none.tick(1700); none.read = false; none.tick(100);
   CHECK(none.io.listens == 0 && none.rt.menuOpen() && none.io.said(Prompt::MenuOpen));   // no mic: the agent menu
   Sim t(mic); t.tick(100); t.tap(); CHECK(t.io.previews == 1);}                // a tap is still a read

  {++cases;Sim m(mic); m.tick(100);   // stop action, profile, rate, fall, obstacle, cloud, light, status, clock
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "stop,read", true, m.t); m.tick(50);
   CHECK(m.io.plays == 0 && m.io.previews == 0 && m.rt.readState() == ReadState::Idle && m.io.count(BleEvent::Stopped) == 1);
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "profile=senior", true, m.t);
   CHECK(m.rt.profileKind() == system::UserProfileKind::Senior && m.rt.fall().enabled() && m.io.saved.profile == system::UserProfileKind::Senior);
   m.rt.onPlaybackDone(m.t);
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "rate=120,fall=0,obstacle=0,cloud=1,light", false, m.t);
   CHECK(m.rt.speechRate() == 120 && !m.rt.fall().enabled() && m.rt.cloudConsent() && m.io.saved.rateWpm == 120 && !m.io.saved.obstacle);
   m.tick(20); CHECK(m.rt.readState() == ReadState::LightCheck);
   m.rt.onPreview(10, m.t); CHECK(m.io.said(Prompt::LightDark) && m.rt.readState() == ReadState::Idle);
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "fall=auto,volume=down,status", false, m.t); m.tick(20);
   CHECK(m.rt.fall().enabled() && m.io.saved.fallMode == FallMode::Profile && m.io.said(Prompt::LinkWifi));
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "bogus=1,clock", false, m.t); m.tick(20);
   CHECK(m.io.said(Prompt::ClockUnknown));
   char st[240]; m.rt.deviceState(st, sizeof st);
   CHECK(std::strstr(st, "prof=senior") && std::strstr(st, "rate=120") && std::strstr(st, "cloud=1") && std::strstr(st, "mic=1"));}

  {++cases;Sim m(mic); m.tick(100);   // voice SOS: countdown, cancel, send
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "sos", true, m.t); m.rt.onPlaybackDone(m.t); m.tick(20);
   CHECK(m.rt.sosState() == SosState::Countdown && m.io.said(Prompt::SosCountdown));
   m.resetDrive(); m.tick(2000); CHECK(m.drivenTicks > 0);
   m.press(false, true, 60, 100);
   CHECK(m.rt.sosState() == SosState::Idle && m.io.said(Prompt::SosCancelled) && m.io.sosSends == 0 && m.io.count(BleEvent::SosTriggered) == 0);
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "sos", false, m.t); m.tick(5200);
   CHECK(m.io.sosSends == 1 && m.io.lastSos == agent::SosKind::Voice && m.io.count(BleEvent::SosTriggered) == 1);
   m.beats = true; m.rt.onSosResult(agent::SosResult::NotConfigured, m.t); m.tick(4000);
   CHECK(m.rt.sosState() == SosState::Idle && m.io.said(Prompt::SosSent));       // phone paired: its SMS path
   // a send that never answers is retried
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "sos", false, m.t); m.tick(5200);
   CHECK(m.io.sosSends == 2); m.tick(31000); CHECK(m.rt.sosState() == SosState::WaitRetry && !m.io.said(Prompt::SosRetrying));   // the phone has it
   m.tick(20000); CHECK(m.io.sosSends == 3);
   // the hourly cap is not a delivery: never "sent to your relatives"
   m.rt.onSosResult(agent::SosResult::RateLimited, m.t);
   CHECK(m.rt.sosState() == SosState::Idle && !m.io.said(Prompt::SosSentServer) && m.io.saidCount(Prompt::SosSent) == 2);
   Sim n(mic, true, false); n.tick(100);
   n.read = true; n.tick(100); n.stop = true; n.tick(3200); n.read = n.stop = false; n.tick(100);
   n.rt.onSosResult(agent::SosResult::RateLimited, n.t);
   CHECK(n.io.said(Prompt::SosRateLimited) && !n.io.said(Prompt::SosSentServer) && n.rt.sosState() == SosState::Idle);
   n.tick(60000); CHECK(n.io.sosSends == 1);}                                   // no pointless retry

  {++cases;Sim m(mic, true, false); m.tick(100);   // review findings: SOS against reads, retries, late results
   // an undelivered chord SOS is not replaced by the agent's "sos", and STOP cannot drop it
   m.read = true; m.tick(100); m.stop = true; m.tick(3200); m.read = m.stop = false; m.tick(100);
   m.rt.onSosResult(agent::SosResult::Network, m.t); CHECK(m.rt.sosState() == SosState::WaitRetry);
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "sos", false, m.t); m.tick(20);
   CHECK(m.io.said(Prompt::SosInProgress) && m.rt.sosState() == SosState::WaitRetry && !m.io.said(Prompt::SosCountdown));
   m.press(false, true, 60, 100); CHECK(m.rt.sosState() == SosState::WaitRetry);
   m.tick(20000); CHECK(m.io.sosSends == 2 && m.rt.sosState() == SosState::Sending);
   // ... and neither can STOP or the phone's STOP_ALL while the answer ("sos" accepted) is still being spoken: only the new wish goes
   for (int by = 0; by < 2; ++by) {
     Sim v(mic, true, false); v.tick(100);
     v.read = true; v.tick(100); v.stop = true; v.tick(3200); v.read = v.stop = false; v.tick(100);
     if (by) v.rt.onSosResult(agent::SosResult::Network, v.t);   // waiting for its next try; else the request is on its way
     const SosState before = v.rt.sosState(); CHECK(before == (by ? SosState::WaitRetry : SosState::Sending));
     talk(v, 600); v.rt.onAgentReply(ReadResult::Ok, "sos", true, v.t); v.tick(20);
     CHECK(v.rt.readState() == ReadState::AgentPlaying && v.rt.pendingActions() == 1);
     v.press(false, true, 60, 100);
     CHECK(v.rt.sosState() == before && v.rt.pendingActions() == 0 && !v.io.said(Prompt::SosCancelled));
     v.tick(60000); CHECK(v.io.sosSends >= 2 && !v.io.said(Prompt::SosCountdown));}
   // a send that timed out but then reports delivery is believed
   m.tick(31000); CHECK(m.rt.sosState() == SosState::WaitRetry);
   m.rt.onSosResult(agent::SosResult::Sent, m.t); CHECK(m.rt.sosState() == SosState::Idle && m.io.said(Prompt::SosSentServer));
   // at most four quick sends (contract section 6), then the failure is said (the slow ones: below)
   Sim f(mic, true, false); f.tick(100);
   f.read = true; f.tick(100); f.stop = true; f.tick(3200); f.read = f.stop = false; f.tick(100);
   for (int i = 0; i < 5; ++i) { if (f.rt.sosState() == SosState::Sending) f.rt.onSosResult(agent::SosResult::Network, f.t); f.tick(21000); }
   CHECK(f.io.sosSends == 4 && f.rt.sosState() == SosState::Idle && f.io.said(Prompt::SosFailed));
   // an SOS during a question frees the network task at once (the upload is cancelled)
   Sim q(mic); q.tick(100); talk(q, 600); CHECK(q.rt.readState() == ReadState::AgentWait);
   const unsigned c0 = q.io.cancels;
   q.read = true; q.tick(100); q.stop = true; q.tick(3200); q.read = q.stop = false; q.tick(100);
   CHECK(q.rt.readState() == ReadState::Idle && q.io.cancels > c0 && q.io.sosSends == 1);
   // settings that come with "stop" are kept
   Sim k(mic); k.tick(100); talk(k, 600); const unsigned saves0 = k.io.saves;
   k.rt.onAgentReply(ReadResult::Ok, "quiet=1,stop", true, k.t);
   CHECK(k.io.saves == saves0 + 1 && k.io.saved.quiet && k.io.plays == 0);}

  {++cases;   // an accepted voice SOS is never lost to a key: only STOP (or a "stop" reply) drops it
   // READ held over "Acil yardım isteniyor": the speech ends, the countdown starts at once, the question is heard
   Sim m(mic); m.tick(100); talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "sos", true, m.t); m.tick(300);
   CHECK(m.rt.readState() == ReadState::AgentPlaying && m.rt.sosState() == SosState::Idle);
   m.read = true; m.tick(700); CHECK(m.rt.readState() == ReadState::Listening && m.rt.sosState() == SosState::Countdown);
   m.tick(600); m.read = false; m.tick(30); CHECK(m.rt.readState() == ReadState::AgentWait);
   m.tick(5000); CHECK(m.io.sosSends == 1 && m.io.lastSos == agent::SosKind::Voice && m.io.count(BleEvent::SosTriggered) == 1);
   // the answer to that question still cancels it in time ("hayır")
   Sim c(mic); c.tick(100); talk(c, 600); c.rt.onAgentReply(ReadResult::Ok, "sos", true, c.t); c.tick(300);
   talk(c, 400); CHECK(c.rt.sosState() == SosState::Countdown);
   c.rt.onAgentReply(ReadResult::Ok, "stop", true, c.t); c.tick(8000);
   CHECK(c.rt.sosState() == SosState::Idle && c.io.said(Prompt::SosCancelled) && c.io.sosSends == 0);
   // any other answer does not, and neither does a second "sos" restart the five seconds
   Sim o(mic); o.tick(100); talk(o, 600); o.rt.onAgentReply(ReadResult::Ok, "sos", true, o.t); o.tick(300);
   talk(o, 400); o.rt.onAgentReply(ReadResult::Ok, "sos", false, o.t); o.tick(4500);
   CHECK(o.io.sosSends == 1 && o.io.count(BleEvent::SosTriggered) == 1);
   o.rt.onSosResult(agent::SosResult::Sent, o.t); o.tick(8000);
   CHECK(o.io.sosSends == 1 && o.io.count(BleEvent::SosTriggered) == 1);
   // STOP over the sentence: nothing is sent, and the cancel is said
   Sim x(mic); x.tick(100); talk(x, 600); x.rt.onAgentReply(ReadResult::Ok, "sos", true, x.t); x.tick(300);
   x.press(false, true, 60, 8000); CHECK(x.io.sosSends == 0 && x.rt.sosState() == SosState::Idle);
   CHECK(x.io.saidCount(Prompt::SosCancelled) == 1);
   // STOP while READ is held to say "hayır" (the chord rule used to swallow it), in either order of the keys
   for (uint32_t hold : {60u, 200u, 1000u, 2500u}) for (bool stopFirst : {false, true}) for (bool speaking : {false, true}) {
     Sim h(mic); h.tick(100); talk(h, 600); h.rt.onAgentReply(ReadResult::Ok, "sos", speaking, h.t); h.tick(300);
     (stopFirst ? h.stop : h.read) = true; h.tick(stopFirst ? 30 : 800);
     h.read = h.stop = true; h.tick(hold); h.stop = false; h.tick(100); h.read = false; h.tick(9000);
     CHECK(h.io.sosSends == 0 && h.io.count(BleEvent::SosTriggered) == 0 && h.io.saidCount(Prompt::SosCancelled) == 1);
   }
   // both keys held to the end are a new call: one alarm, not the countdown's and the chord's
   Sim d(mic); d.tick(100); talk(d, 600); d.rt.onAgentReply(ReadResult::Ok, "sos", false, d.t); d.tick(3000);
   d.read = true; d.tick(60); d.stop = true; d.tick(3300); d.read = d.stop = false; d.tick(6000);
   CHECK(d.io.sosSends == 1 && d.io.lastSos == agent::SosKind::Manual && d.io.count(BleEvent::SosTriggered) == 1);
   // queued behind a sentence of the device: a short READ (a page read) or a held one does not swallow it
   for (bool held : {false, true}) {
     Sim q(mic); q.tick(100); talk(q, 600); q.rt.onAgentReply(ReadResult::Ok, "sos", false, q.t);
     q.s.audioBusy = true; q.tick(200); CHECK(q.rt.sosState() == SosState::Idle);
     if (held) { q.read = true; q.tick(800); q.read = false; q.tick(30); } else q.tap();
     q.s.audioBusy = false; q.tick(6000);
     CHECK(q.io.sosSends == 1);
   }}

  {++cases;Sim m(mic); m.tick(100);   // light seeking: pitch follows brightness, ends after 20 s
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "seek", false, m.t); m.tick(20);
   CHECK(m.rt.readState() == ReadState::Seek && m.io.said(Prompt::SeekStart) && m.io.previews == 1);
   m.rt.onPreview(20, m.t); const uint16_t dark = m.io.lastEarconHz;
   m.tick(450); CHECK(m.io.previews == 2);
   m.rt.onPreview(230, m.t); CHECK(m.io.lastEarconHz > dark);
   m.tick(450); CHECK(m.io.previews == 3);                                       // every 400 ms
   m.tick(2600); CHECK(m.io.previews == 4);                                      // a lost frame is asked again
   m.tick(17000); CHECK(m.rt.readState() == ReadState::Idle && m.io.said(Prompt::SeekEnd));
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "seek", false, m.t); m.tick(500);
   m.press(false, true, 60, 100); CHECK(m.rt.readState() == ReadState::Idle);}

  {++cases;   // first setup window, results, live settings, stored prefs at boot
   PocConfig fresh; fresh.provisioned = false; Sim f(fresh); f.tick(100);
   CHECK(f.io.said(Prompt::SetupOpen) && f.rt.setupWindowOpen(f.t) && f.rt.setupWindowOpen(f.t + 3600000));
   Sim m(mic); m.tick(100);
   CHECK(!m.io.said(Prompt::SetupOpen) && !m.rt.setupWindowOpen(m.t));
   m.rt.onSetupResult(agent::SetupCode::WindowClosed, m.t);
   CHECK(m.io.said(Prompt::SetupRejected) && (*m.io.last(BleEvent::SetupResult))[6] == 1);
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "setup", false, m.t); m.tick(20);
   CHECK(m.io.said(Prompt::SetupOpen) && m.rt.setupWindowOpen(m.t) && m.rt.setupWindowOpen(m.t + 299000) && !m.rt.setupWindowOpen(m.t + 301000));
   static agent::StoredSettings st;
   std::strcpy(st.url, "https://r.example.org"); std::strcpy(st.token, "0123456789abcdef0123456789abcdef");
   std::memset(st.ca, 'A', 200); st.ca[200] = 0; st.contactCount = 2;
   st.profile = 2; st.volume = 0; st.rateWpm = 130; st.quiet = 1; st.cloud = 1; st.fallMode = 2; st.obstacle = 1;
   m.rt.applySettings(st);
   m.rt.onSetupResult(agent::SetupCode::Ok, m.t);
   // saved (0); no Wi-Fi network in it, so the link check says so at once (16 + Missing)
   CHECK(m.io.said(Prompt::SetupSaved) && m.io.setupResults() == std::vector<uint8_t>({1, 0, 17}));
   CHECK(m.io.said(Prompt::LinkMissing) && m.io.pings == 0);
   CHECK(m.rt.setupWindowOpen(m.t) && !m.rt.setupWindowOpen(m.t + 301000));   // reopened 5 min for the fix
   CHECK(m.rt.profileKind() == system::UserProfileKind::Senior && m.io.volume == system::VolumeLevel::Low && !m.rt.fall().enabled());
   char st2[240]; m.rt.deviceState(st2, sizeof st2);
   CHECK(std::strstr(st2, "quiet=1;vol=0;rate=130") && std::strstr(st2, "contacts=2") && std::strstr(st2, "cloud=1"));
   PocConfig boot; boot.setupAtBoot = true; boot.quiet = true; boot.volume = 2; boot.rateWpm = 200; boot.profile = system::UserProfileKind::Child;
   Sim b(boot); b.tick(100);
   CHECK(b.rt.setupWindowOpen(b.t) && b.rt.preferences().quietMode && b.rt.speechRate() == 200);
   CHECK(b.io.volume == system::VolumeLevel::Medium);                            // the child's cap holds
   // keys and BLE changes are saved too
   Sim k; k.tick(100); k.press(false, true, 1700, 300); CHECK(k.io.saves == 1);
   uint8_t p[4]; protocol::packBleCommand(protocol::BleCommand::QuietOn, 9, p); k.rt.onBleCommand(p, 4, k.t);
   CHECK(k.io.saves == 2 && k.io.saved.quiet);
   k.s.locValid = true; k.s.latE7 = 410000000; k.s.lonE7 = 290000000; k.s.accM = 30; k.s.wifiRssi = -70; k.tick(20);
   char st3[240]; k.rt.deviceState(st3, sizeof st3);
   CHECK(std::strstr(st3, "loc=41.000000,29.000000,30") && std::strstr(st3, "wifi=-70") && std::strstr(st3, "mic=0"));}

  {++cases;Sim m(mic); m.tick(100);   // listening for alarms without the phone (voice PoC)
   m.rt.onSoundAlert(sensors::SoundAlert::SmokeAlarm, m.t); CHECK(!m.io.said(Prompt::SoundSmoke));   // off: ignored
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "alerts=1", true, m.t);
   CHECK(m.io.soundWatch == 1 && m.rt.soundWatch() && m.io.saved.soundWatch);
   char st[240]; m.rt.deviceState(st, sizeof st); CHECK(std::strstr(st, "alerts=1"));
   m.rt.onPlaybackDone(m.t);
   m.rt.onSoundAlert(sensors::SoundAlert::Doorbell, m.t); m.tick(1500);   // told once the device is free
   CHECK(m.io.said(Prompt::SoundDoorbell));
   m.tick(3000);
   uint8_t q[4]; protocol::packBleCommand(protocol::BleCommand::QuietOn, 77, q); m.rt.onBleCommand(q, 4, m.t);
   const unsigned bells = m.io.saidCount(Prompt::SoundDoorbell);
   m.rt.onSoundAlert(sensors::SoundAlert::Doorbell, m.t); CHECK(m.io.saidCount(Prompt::SoundDoorbell) == bells);   // quiet: felt only
   m.resetDrive(); m.rt.onSoundAlert(sensors::SoundAlert::SmokeAlarm, m.t); m.tick(300);
   CHECK(m.io.said(Prompt::SoundSmoke) && m.maxDrive >= 900);                    // safety: felt and said in quiet mode
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "alerts=0", false, m.t);
   CHECK(m.io.soundWatch == 0 && !m.rt.soundWatch());
   PocConfig on = mic; on.soundWatch = true; Sim b(on); b.tick(50); CHECK(b.io.soundWatch == 1);   // restored at boot
   PocConfig noMic; noMic.soundWatch = true; Sim n(noMic); n.tick(50);
   CHECK(n.io.soundWatch == -1 && !n.rt.soundWatch());}                         // no mic: nothing to listen with

  {++cases;Sim m; m.tick(100);   // no microphone: the same agent, asked with the keys
   auto longPress = [](Sim& x) { x.press(true, false, 1700, 100); };
   longPress(m);
   CHECK(m.rt.menuOpen() && m.rt.menuIndex() == 0 && m.io.said(Prompt::MenuOpen));
   m.tap(); CHECK(m.rt.menuIndex() == 1 && m.io.said(Prompt::MenuExpiry));       // tap: next
   m.tap(); m.tap(); CHECK(m.rt.menuIndex() == 3 && m.io.said(Prompt::MenuMoney));
   m.press(true, false, 80, 120); m.press(true, false, 80, 600);                 // double tap: back
   CHECK(m.rt.menuIndex() == 2 && m.io.previews == 0 && m.io.replays == 0);      // keys do not read while in the menu
   m.press(true, false, 80, 120); m.press(true, false, 80, 600); CHECK(m.rt.menuIndex() == 1);
   longPress(m);                                                                 // choose: the agent gets the question
   CHECK(!m.rt.menuOpen() && m.io.agentTexts.size() == 1 && m.io.agentTexts[0] == "Son kullanma tarihi ne?");
   CHECK(m.rt.readState() == ReadState::AgentWait);
   m.rt.onAgentReply(ReadResult::Ok, "look", true, m.t); m.rt.onPlaybackDone(m.t); m.tick(20);
   CHECK(m.rt.readState() == ReadState::Preview && m.rt.uploadTarget() == UploadTarget::Look);
   m.rt.onPreview(150, m.t); m.tick(300); CHECK(m.io.captures == 1 && m.io.lastTarget == UploadTarget::Look);
   m.rt.onCaptureDone(true, m.t); m.rt.onAnswer(ReadResult::Ok, m.t); m.rt.onPlaybackDone(m.t); m.tick(100);
   // every entry: local ones run on the device, the rest go to the agent as text
   for (uint8_t i = 0; i < kAgentMenuSize; ++i) {
     Sim x; x.tick(100); longPress(x);
     for (uint8_t k = 0; k < i; ++k) x.tap();
     CHECK(x.rt.menuIndex() == i);
     longPress(x);
     const MenuEntry& e = kAgentMenu[i];
     CHECK(std::strlen(promptText(e.name)) > 3);
     if (e.text) CHECK(x.io.agentTexts.size() == 1 && x.io.agentTexts[0] == e.text);
     else CHECK(x.io.agentTexts.empty());
     if (e.local == MenuLocal::Status) CHECK(x.io.said(Prompt::BatteryGood));
     if (e.local == MenuLocal::Seek) CHECK(x.rt.readState() == ReadState::Seek);
     if (e.local == MenuLocal::Setup) CHECK(x.rt.setupWindowOpen(x.t));
     if (e.local == MenuLocal::Guide) CHECK(x.io.said(Prompt::GuideRead) && x.io.said(Prompt::GuideMenu) && !x.io.said(Prompt::GuideTalk));
   }
   // the texts mean what the menu says (the server's fast path is checked against them in
   // tests/service/agent_device_interop_test.py); STOP closes; idle closes; no WiFi says so
   Sim st; st.tick(100); longPress(st); st.press(false, true, 60, 100);
   CHECK(!st.rt.menuOpen() && st.io.said(Prompt::MenuClosed) && st.io.agentTexts.empty());
   Sim idle; idle.tick(100); longPress(idle); idle.tick(31000);
   CHECK(!idle.rt.menuOpen() && idle.io.said(Prompt::MenuClosed));
   Sim off({}, false, false); off.tick(100); longPress(off); off.tap(); longPress(off);
   CHECK(off.io.agentTexts.empty() && off.io.said(Prompt::AgentNoLink) && off.rt.readState() == ReadState::Idle);
   // the SOS chord still works with the menu open
   Sim sos; sos.tick(100); longPress(sos);
   sos.read = true; sos.tick(100); sos.stop = true; sos.tick(3200); sos.read = sos.stop = false; sos.tick(100);
   CHECK(sos.io.sosSends == 1 && !sos.rt.menuOpen());}

  // ================= link check after a phone setup (TELEFONSUZ_AJAN.md section 3.4) =================
  {++cases;
   static agent::StoredSettings st;
   std::strcpy(st.url, "https://r.example.org"); std::strcpy(st.token, "0123456789abcdef0123456789abcdef");
   std::memset(st.ca, 'A', 200); st.ca[200] = 0; st.wifiCount = 1;
   auto setup = [&](Sim& x) { x.rt.applySettings(st); x.rt.onSetupResult(agent::SetupCode::Ok, x.t); x.tick(20); };
   // the network comes up, the server answers: "Kurulum tamam" and the button guide (voice PoC: push-to-talk)
   PocConfig voice; voice.micPresent = true;
   Sim ok(voice, false, false); ok.tick(100); setup(ok);
   CHECK(ok.io.said(Prompt::SetupSaved) && ok.io.said(Prompt::LinkChecking) && ok.rt.linkChecking() && ok.io.pings == 0);
   ok.tick(5000); CHECK(ok.io.pings == 0);                                       // no Wi-Fi yet: no request
   ok.s.wifiReady = true; ok.tick(20); CHECK(ok.io.pings == 1);
   ok.tick(2000); ok.rt.onPingResult(link::Ping::Ok, ok.t); ok.tick(20);
   CHECK(!ok.rt.linkChecking() && ok.io.setupResults() == std::vector<uint8_t>({0, 16}) && !ok.rt.setupWindowOpen(ok.t));
   CHECK(ok.io.said(Prompt::LinkOk) && ok.io.said(Prompt::GuideRead) && ok.io.said(Prompt::GuideTalk) && ok.io.said(Prompt::GuideStop));
   CHECK(!ok.io.said(Prompt::GuideMenu));
   ok.rt.onPingResult(link::Ping::Token, ok.t); CHECK(ok.io.setupResults().size() == 2);   // a late answer: ignored
   // Wi-Fi never comes up: the last disconnect reason names the fix
   struct WifiCase { link::WifiFail fail; Prompt say; uint8_t code; };
   for (WifiCase c : {WifiCase{link::WifiFail::BadPassword, Prompt::LinkBadPassword, 19},
                      WifiCase{link::WifiFail::NoNetwork, Prompt::LinkNoNetwork, 18},
                      WifiCase{link::WifiFail::None, Prompt::LinkWifiFailed, 20}}) {
     Sim w({}, false, false); w.tick(100); w.s.wifiFail = c.fail; setup(w);
     w.tick(link::kWifiWaitMs - 1000); CHECK(w.rt.linkChecking() && !w.io.said(c.say));
     w.tick(1100); CHECK(!w.rt.linkChecking() && w.io.said(c.say) && w.io.setupResults().back() == c.code);
     CHECK(w.io.pings == 0 && !w.io.said(Prompt::GuideRead) && w.rt.setupWindowOpen(w.t));   // send the fix now
   }
   // the server side, as the network task reports it
   struct PingCase { link::Ping ping; Prompt say; uint8_t code; };
   for (PingCase c : {PingCase{link::Ping::Token, Prompt::LinkToken, 24}, PingCase{link::Ping::Certificate, Prompt::LinkCertificate, 23},
                      PingCase{link::Ping::NoAddress, Prompt::LinkNoAddress, 21}, PingCase{link::Ping::Unreachable, Prompt::LinkUnreachable, 22},
                      PingCase{link::Ping::ServerError, Prompt::LinkServerError, 25}, PingCase{link::Ping::NotConfigured, Prompt::LinkMissing, 17}}) {
     Sim w; w.tick(100); setup(w); CHECK(w.io.pings == 1);
     // an SOS during the check interrupts it: the network task drops the request, and its failure is not told as a set-up fault
     Sim a; a.tick(100); setup(a); a.read = true; a.tick(100); a.stop = true; a.tick(3200); a.read = a.stop = false; a.tick(100); CHECK(a.io.sosSends == 1 && a.rt.linkChecking());
     a.rt.onPingResult(link::Ping::Certificate, a.t); a.tick(60000);
     CHECK(!a.io.said(Prompt::LinkCertificate) && !a.io.said(Prompt::LinkUnreachable) && !a.io.said(Prompt::GuideRead));
     w.rt.onPingResult(c.ping, w.t); CHECK(w.io.said(c.say) && w.io.setupResults().back() == c.code && !w.io.said(Prompt::GuideRead));
   }
   Sim mute; mute.tick(100); setup(mute); mute.tick(link::kPingWaitMs + 100);      // no answer at all
   CHECK(mute.io.said(Prompt::LinkUnreachable) && mute.io.setupResults().back() == 22);
   // an SOS (its first send, or a retry) takes the network from a check: that is no fault of the server. Nothing is said
   // or sent for it, and the check begins again, so the phone still gets its answer
   { Sim k; k.tick(100); k.read = true; k.tick(100); k.stop = true; k.tick(3200); k.read = k.stop = false; k.tick(100);
     k.rt.onSosResult(agent::SosResult::Failed, k.t); k.tick(12000); CHECK(k.io.sosSends == 1);
     setup(k); k.tick(20); CHECK(k.rt.linkChecking() && k.io.pings == 0);           // the SOS is not out yet: it goes first
     k.tick(10000); CHECK(k.io.sosSends == 2 && k.io.pings == 0);
     CHECK(!k.io.said(Prompt::LinkServerError) && k.io.setupResults().size() == 1 && k.rt.linkChecking());
     k.rt.onSosResult(agent::SosResult::Sent, k.t); k.tick(50); CHECK(k.io.pings == 1);
     k.rt.onPingResult(link::Ping::Ok, k.t); k.tick(20);
     CHECK(!k.rt.linkChecking() && k.io.setupResults().back() == 16 && k.io.said(Prompt::LinkOk) && k.io.saidCount(Prompt::LinkChecking) == 1);
     Sim b; b.tick(100); setup(b); b.tick(20); b.read = true; b.tick(100); b.stop = true; b.tick(3200); b.read = b.stop = false; b.tick(100);
     CHECK(b.io.sosSends == 1 && b.rt.linkChecking());
     b.rt.onSosResult(agent::SosResult::Sent, b.t); b.tick(50); CHECK(b.io.pings == 2);
     b.rt.onPingResult(link::Ping::Cancelled, b.t); b.tick(50); CHECK(b.io.pings == 3 && b.rt.linkChecking());   // late, or for the second message
     b.rt.onPingResult(link::Ping::Token, b.t); CHECK(b.io.setupResults().back() == 24 && !b.rt.linkChecking());
     // no Wi-Fi at the SOS: it comes while the check waits for it too. A connection that is being made cannot be broken off,
     // so not one ping before the SOS is out, and every try at its own time
     Sim w({}, false, false); w.tick(100); setup(w); w.read = true; w.tick(100); w.stop = true; w.tick(3200); w.read = w.stop = false; w.tick(20);
     const uint32_t t0 = w.t; w.tick(3000); w.s.wifiReady = true; std::vector<uint32_t> sent; unsigned sends = 0;
     for (int i = 0; i < 9000; ++i) {
       w.tick(10);
       if (w.io.sosSends != sends) { sends = w.io.sosSends; sent.push_back(w.t - t0); w.rt.onSosResult(agent::SosResult::Network, w.t); }
       if (sends < 4) CHECK(w.io.pings == 0);
     }
     CHECK(sent.size() == 4); for (size_t i = 0; i < sent.size(); ++i) CHECK(sent[i] >= 20000 * (i + 1) - 500 && sent[i] <= 20000 * (i + 1) + 500);
     CHECK(w.io.said(Prompt::SosFailed) && w.io.pings == 1);                        // given up, and said: now the check
     // a Wi-Fi that never comes ends the check in its own time; one that is lost while the SOS is tried, after the SOS
     auto sosThen = [&](Sim& x) { x.tick(100); x.read = true; x.tick(100); x.stop = true; x.tick(3200); x.read = x.stop = false; x.tick(100);
       CHECK(x.io.sosSends == 1); x.rt.onSosResult(agent::SosResult::Failed, x.t); };
     Sim d; sosThen(d); d.s.wifiReady = false; setup(d); d.tick(link::kWifiWaitMs + 200);
     CHECK(!d.rt.linkChecking() && d.io.pings == 0 && d.io.setupResults().size() == 2);
     Sim g; sosThen(g); setup(g); g.s.wifiReady = false; g.tick(link::kWifiWaitMs + 200); CHECK(g.rt.linkChecking());
     g.tick(120000 + link::kWifiWaitMs);
     CHECK(!g.rt.linkChecking() && g.io.pings == 0 && g.io.setupResults().size() == 2 && g.rt.sosState() == SosState::Idle); }
   // later, with no Wi-Fi: a read and the status say why, when the device knows
   PocConfig one; one.wifiCount = 1;
   Sim r(one, false, false); r.s.wifiFail = link::WifiFail::BadPassword; r.tick(100); r.tap(600);
   CHECK(r.io.said(Prompt::ReadNoLink) && r.io.said(Prompt::LinkBadPassword));
   Sim n(one, false, false); n.tick(100); n.tap(600);                            // reason unknown: nothing invented
   CHECK(n.io.said(Prompt::ReadNoLink) && !n.io.said(Prompt::LinkBadPassword) && !n.io.said(Prompt::LinkNoNetwork));
   // reason codes: the IDF values the board test measured
   CHECK(link::wifiFailFromReason(201) == link::WifiFail::NoNetwork && link::wifiFailFromReason(15) == link::WifiFail::BadPassword);
   CHECK(link::wifiFailFromReason(0) == link::WifiFail::None && link::wifiFailFromReason(8) == link::WifiFail::Other);
   CHECK(link::wifiFailFromReason(2) == link::WifiFail::Other);   // also seen once with the right password
   { uint16_t r = 0; for (uint16_t x : {15, 2, 15, 2, 2}) r = link::keepReason(r, x); CHECK(r == 15); }   // wrong password
   { uint16_t r = 0; for (uint16_t x : {2, 8}) r = link::keepReason(r, x); CHECK(r == 2); }               // AUTH_EXPIRE alone
   CHECK(link::keepReason(201, 8) == 201 && link::keepReason(15, 201) == 201);
   CHECK(link::fromHttp(200) == link::Ping::Ok && link::fromHttp(401) == link::Ping::Token && link::fromHttp(404) == link::Ping::ServerError);}

  // ================= glass: alert, offer, floor scan, direction code, pointer =================
  {++cases;
   PocConfig c; c.micPresent = true; c.soundWatch = true; c.cloudConsent = true;
   Sim g(c); g.tick(1500);
   g.rt.onSoundAlert(sensors::SoundAlert::GlassBreak, g.t);
   CHECK(g.rt.tactons().active() == haptics::TactonId::AlertGlass);
   CHECK(g.io.said(Prompt::SoundGlass) && g.io.said(Prompt::GlassOffer) && g.rt.glassOfferOpen(g.t));
   g.tick(1500);
   g.tap();                                                         // READ tap within the offer: scan, not read
   CHECK(isGlassState(g.rt.readState()) && g.io.previews == 0 && g.io.said(Prompt::GlassScanStart));
   CHECK(!g.rt.glassOfferOpen(g.t));
   g.tick(800);                                                     // still arm -> frame 0
   CHECK(g.io.scanFrameReqs.size() == 1 && g.io.scanFrameReqs[0] == 0 && g.rt.readState() == ReadState::GlassCapture);
   CHECK(g.rt.cameraActive());
   g.rt.onScanFrame(true, g.t);
   CHECK(g.rt.scanFrames() == 1 && g.rt.readState() == ReadState::GlassAim && !g.rt.cameraActive());
   CHECK(g.rt.tactons().active() == haptics::TactonId::ScanCaptured);
   g.tick(1500); CHECK(g.io.scanFrameReqs.size() == 1);             // same direction: no second frame
   {  // the arm turns while the sensor grabs the frame: the pose would be wrong, so it is taken again
     PocConfig mc = c; Sim mv(mc); mv.tick(1500);
     mv.rt.onSoundAlert(sensors::SoundAlert::GlassBreak, mv.t); mv.tick(1500); mv.tap(); mv.tick(800);
     CHECK(mv.rt.readState() == ReadState::GlassCapture && mv.io.scanFrameReqs.size() == 1);
     mv.gz = -40; mv.tick(500); mv.gz = 0;
     mv.rt.onScanFrame(true, mv.t);
     CHECK(mv.rt.scanFrames() == 0 && mv.rt.readState() == ReadState::GlassAim);
     mv.tick(800);
     CHECK(mv.io.scanFrameReqs.size() == 2 && mv.io.scanFrameReqs[1] == 0);   // same slot again
     mv.rt.onScanFrame(true, mv.t); CHECK(mv.rt.scanFrames() == 1);
   }
   g.gz = -60; g.tick(1000); g.gz = 0;                              // turn right ~60 deg
   g.tick(800);
   CHECK(g.io.scanFrameReqs.size() == 2 && g.io.scanFrameReqs[1] == 1);
   CHECK(std::fabs(g.rt.attitude().azimuthDeg(sensors::Vec3f{0, 1, 0}) - 60.f) < 5.f);
   g.rt.onScanFrame(true, g.t);
   g.gz = 120; g.tick(1000); g.gz = 0; g.tick(800);                 // turn left to ~-60 deg
   CHECK(g.io.scanFrameReqs.size() == 3);
   g.rt.onScanFrame(true, g.t);                                     // third frame: send at once
   CHECK(g.io.glassSends == 1 && g.io.glassFrames == 3 && g.rt.readState() == ReadState::GlassUpload);
   CHECK(std::count(g.io.glassPose.begin(), g.io.glassPose.end(), ';') == 2);
   CHECK(std::count(g.io.glassPose.begin(), g.io.glassPose.end(), ',') == 24);
   CHECK(g.io.glassCamera == "hfov=54,vfov=41,h=100");
   g.tick(200);
   g.rt.onGlassResult(ReadResult::Ok, agent::GlassStatus::Found, "60:80:s;-30:150:l", true, g.t);
   CHECK(g.rt.readState() == ReadState::GlassPlaying && g.io.plays == 1);
   CHECK(g.rt.glassTargets().count == 2 && g.rt.glassTargets().items[0].azimuthDeg == 60);
   g.rt.onPlaybackDone(g.t);
   CHECK(g.rt.readState() == ReadState::Idle && g.rt.clockActive() && g.rt.pointerActive());   // direction code (2 o'clock)
   g.tick(6000); CHECK(!g.rt.clockActive() && g.rt.pointerActive());
   g.resetDrive();
   g.gz = -60; g.tick(1400); g.gz = 0;                              // sweep from ~-60 to ~+24 deg: detent ticks
   CHECK(g.drivenTicks > 0);                                        // fallback pulses through the motor (no ROM taps)
   g.tick(25000); CHECK(!g.rt.pointerActive() && g.io.said(Prompt::GlassPointerEnd));
   // 2 x READ repeats the spoken result
   g.press(true, false, 80, 120); g.press(true, false, 80, 600); CHECK(g.io.replays == 1);}

  {++cases;   // quiet mode: no speech at all, the vibration carries everything
   PocConfig c; c.micPresent = true; c.soundWatch = true; c.cloudConsent = true; c.quiet = true;
   c.hapticEffects = true;
   Sim q(c); q.io.tapsOk = true; q.tick(1500);
   const size_t said0 = q.io.prompts.size();
   q.rt.onSoundAlert(sensors::SoundAlert::GlassBreak, q.t);
   CHECK(q.rt.tactons().active() == haptics::TactonId::AlertGlass && q.io.prompts.size() == said0);
   q.tick(2000); q.tap();
   CHECK(isGlassState(q.rt.readState()) && q.io.prompts.size() == said0);
   CHECK(q.io.tapCount(haptics::Tap::Click) >= 1);                  // ReadAccepted as a braked ROM click
   q.tick(800); q.rt.onScanFrame(true, q.t);
   q.tick(4200);                                                    // one frame, then the arm rests: send it
   CHECK(q.io.glassSends == 1 && q.io.glassFrames == 1);
   q.rt.onGlassResult(ReadResult::Ok, agent::GlassStatus::Found, "-90:0:l", true, q.t);
   CHECK(q.io.plays == 0 && q.rt.readState() == ReadState::Idle && q.rt.clockActive());   // 9 o'clock, silently
   q.tick(6000);
   const size_t taps0 = q.io.taps.size();
   q.gz = 60; q.tick(1700); q.gz = 0; q.tick(300);                  // turn left to the shard at -90
   CHECK(q.io.taps.size() > taps0 && q.io.tapCount(haptics::Tap::Click) + q.io.tapCount(haptics::Tap::StrongClick) >= 2);
   CHECK(q.io.prompts.size() == said0);
   q.press(false, true, 60, 200); CHECK(!q.rt.pointerActive());}  // STOP ends the pointer

  {++cases;   // nothing seen, failures, and what is refused before the sweep
   // a spoken question (mic: READ held) and the agent's reply actions
   auto agentSays = [](Sim& x, const char* actions, bool audio) {
     x.press(true, false, 1200, 60);
     CHECK(x.rt.readState() == ReadState::AgentWait);
     x.rt.onAgentReply(ReadResult::Ok, actions, audio, x.t);
   };
   PocConfig c; c.cloudConsent = true; c.micPresent = true;
   Sim n(c); n.tick(1500);
   agentSays(n, "glass", false);         // the agent's "cam ara"
   n.tick(30); CHECK(n.rt.readState() == ReadState::GlassAim);
   n.tick(800); n.rt.onScanFrame(true, n.t); n.tick(4200);
   CHECK(n.io.glassSends == 1);
   n.rt.onGlassResult(ReadResult::Ok, agent::GlassStatus::None, nullptr, true, n.t);
   CHECK(n.rt.tactons().active() == haptics::TactonId::ScanNothing && n.rt.readState() == ReadState::GlassPlaying);
   n.rt.onPlaybackDone(n.t); CHECK(!n.rt.clockActive() && !n.rt.pointerActive());
   // no frame in 12 s (the arm never stops)
   Sim m(c); m.tick(1500); agentSays(m, "glass", false);
   m.gz = 40; m.tick(12500); m.gz = 0;
   CHECK(m.io.scanFrameReqs.empty() && m.io.said(Prompt::GlassNoFrames) && m.rt.readState() == ReadState::Idle);
   // camera failure, upload failure, timeout of the capture
   Sim f(c); f.tick(1500); agentSays(f, "glass", false); f.tick(800);
   f.rt.onScanFrame(false, f.t); CHECK(f.io.said(Prompt::GlassScanFailed) && f.rt.readState() == ReadState::Idle);
   Sim u(c); u.tick(1500); agentSays(u, "glass", false); u.tick(800);
   u.rt.onScanFrame(true, u.t); u.tick(4200);
   u.rt.onGlassResult(ReadResult::Network, agent::GlassStatus::Unavailable, nullptr, false, u.t);
   CHECK(u.io.said(Prompt::GlassScanFailed) && !u.rt.pointerActive());
   Sim to(c); to.tick(1500); agentSays(to, "glass", false); to.tick(800);
   CHECK(to.rt.readState() == ReadState::GlassCapture); to.tick(4100);
   CHECK(to.rt.readState() == ReadState::Idle && to.io.discards >= 2 && !to.rt.cameraActive());
   // the server's other statuses: ReadFailed vibration + its speech
   Sim d(c); d.tick(1500); agentSays(d, "glass", false); d.tick(800);
   d.rt.onScanFrame(true, d.t); d.tick(4200);
   d.rt.onGlassResult(ReadResult::Ok, agent::GlassStatus::Dark, nullptr, true, d.t);
   CHECK(d.rt.tactons().active() == haptics::TactonId::ReadFailed && d.io.plays == 1);
   // STOP during the sweep drops the frames
   Sim st(c); st.tick(1500); agentSays(st, "glass", false); st.tick(200);
   const unsigned disc = st.io.discards;
   st.press(false, true, 60, 100); CHECK(st.rt.readState() == ReadState::Idle && st.io.discards == disc + 1);
   // the default settings (cloud consent off) scan too: the shards are found by the local model on the user's own server,
   // which answers no_consent itself if it ever needs one
   PocConfig nm; nm.micPresent = true;
   Sim nc(nm); nc.tick(1500); CHECK(!nc.rt.cloudConsent()); agentSays(nc, "glass", false); nc.tick(30);
   CHECK(nc.rt.readState() == ReadState::GlassAim && nc.io.said(Prompt::GlassScanStart) && !nc.io.said(Prompt::GlassNoConsent));
   nc.press(false, true, 60, 100); CHECK(nc.rt.readState() == ReadState::Idle);
   // refused before the sweep: no WiFi
   auto longPress = [](Sim& x) { x.press(true, false, 1700, 100); };
   PocConfig nmc = c; nmc.micPresent = false;
   Sim nw(nmc, false, false); nw.tick(1500); longPress(nw);
   for (uint8_t i = 0; i < kAgentMenuSize && kAgentMenu[i].local != MenuLocal::Glass; ++i) nw.tap();
   longPress(nw); CHECK(nw.io.said(Prompt::GlassNoLink) && nw.rt.readState() == ReadState::Idle);
   // the offer ends: a READ tap reads again
   PocConfig w = c; w.micPresent = true; w.soundWatch = true;
   Sim o(w); o.tick(1500); o.rt.onSoundAlert(sensors::SoundAlert::GlassBreak, o.t); o.tick(61000);
   o.tap(); CHECK(o.rt.readState() == ReadState::Preview);}

  {++cases;   // "dir": the agent's or a look answer's clock direction, felt after the speech
   auto agentSays = [](Sim& x, const char* actions, bool audio) {
     x.press(true, false, 1200, 60);
     CHECK(x.rt.readState() == ReadState::AgentWait);
     x.rt.onAgentReply(ReadResult::Ok, actions, audio, x.t);
   };
   PocConfig mic; mic.micPresent = true;
   Sim a(mic); a.tick(1500);
   agentSays(a, "dir=3", true);
   CHECK(a.rt.readState() == ReadState::AgentPlaying && !a.rt.clockActive());
   a.rt.onPlaybackDone(a.t); a.tick(30); CHECK(a.rt.clockActive());
   Sim l(mic); l.tick(1500);
   agentSays(l, "look", true); l.rt.onPlaybackDone(l.t); l.tick(20);
   l.rt.onPreview(150, l.t); l.tick(300); l.rt.onCaptureDone(true, l.t);
   l.rt.onAnswer(ReadResult::Ok, l.t, "dir=9,quiet=1");             // only dir is taken from a look reply
   CHECK(l.rt.readState() == ReadState::Playing && l.rt.pendingActions() == 1 && !l.rt.preferences().quietMode);
   l.rt.onPlaybackDone(l.t); l.tick(30); CHECK(l.rt.clockActive());
   Sim r; r.tick(1500); r.tap(); r.rt.onPreview(150, r.t); r.tick(300); r.rt.onCaptureDone(true, r.t);
   r.rt.onAnswer(ReadResult::Ok, r.t, "dir=9"); CHECK(r.rt.pendingActions() == 0);}   // a plain read: ignored

  {++cases;   // Taptic: with a ROM-effect driver the one-pulse acks are taps, not streamed levels
   PocConfig c; c.hapticEffects = true;
   Sim t(c); t.io.tapsOk = true; t.tick(1500); t.resetDrive();
   t.tap();                                                         // READ: the ack is a braked ROM click
   CHECK(t.io.tapCount(haptics::Tap::Click) >= 1 && t.drivenTicks == 0);
   for (uint16_t lv : t.io.tapLevels) CHECK(lv > 0 && lv <= 1000);
   Sim e(c); e.tick(1500); e.resetDrive(); e.tap();                 // driver refuses: level path
   CHECK(e.io.taps.empty() && e.drivenTicks > 0);
   Sim d; d.io.tapsOk = true; d.tick(1500); d.resetDrive(); d.tap();   // v82 config: never asks for taps
   CHECK(d.io.taps.empty() && d.drivenTicks > 0);}

  // ================= sound recognition (SES_TANIMA.md) =================
  {++cases;
   PocConfig c; c.micPresent = true; c.soundWatch = true;
   Sim r(c); r.tick(1500);
   CHECK(r.io.soundMask == agent::kSoundMaskDefault && r.rt.soundMask() == agent::kSoundMaskDefault);
   // a sound the wearer did not switch on: nothing at all
   const size_t p0 = r.io.prompts.size();
   r.rt.onSoundAlert(sensors::SoundAlert::Cough, r.t); r.tick(100);
   CHECK(r.io.prompts.size() == p0 && r.rt.lastHeard() == 0 && !r.rt.tactons().busy());
   // knock (on by default): SoundHeard + its name, and the device state carries it
   r.rt.onSoundAlert(sensors::SoundAlert::DoorKnock, r.t);
   CHECK(r.rt.tactons().active() == haptics::TactonId::SoundHeard && r.io.said(Prompt::SoundKnock));
   CHECK(r.rt.lastHeard() == uint8_t(sensors::SoundAlert::DoorKnock));
   r.tick(12000);
   char st[256]; r.rt.deviceState(st, sizeof st);
   CHECK(std::strstr(st, ";snd=3f") && std::strstr(st, ";heard=knock:12"));
   // the agent switches cough on: saved, told to the sketch, then a cough is told
   r.press(true, false, 1200, 60); CHECK(r.rt.readState() == ReadState::AgentWait);
   r.rt.onAgentReply(ReadResult::Ok, "sounds=7f", false, r.t);
   CHECK(r.rt.soundMask() == 0x7f && r.io.soundMask == 0x7f && r.io.saved.soundMask == 0x7f);
   r.tick(2000);
   r.rt.onSoundAlert(sensors::SoundAlert::Cough, r.t);
   CHECK(r.io.said(Prompt::SoundCough));
   // an information sound waits while the device reads, and is told afterwards
   Sim w(c); w.tick(1500); w.tap(); CHECK(w.rt.readState() != ReadState::Idle);
   w.rt.onSoundAlert(sensors::SoundAlert::Doorbell, w.t); w.tick(50);
   CHECK(!w.io.said(Prompt::SoundDoorbell) && w.rt.pendingSound() == uint8_t(sensors::SoundAlert::Doorbell));
   w.press(false, true, 60, 300);                                   // STOP: idle again
   w.tick(1500); CHECK(w.io.said(Prompt::SoundDoorbell) && w.rt.pendingSound() == 0);
   // ... but not forever: after soundHoldMs it is dropped (still "heard")
   Sim o(c); o.tick(1500); o.tap(); o.rt.onPreview(150, o.t); o.tick(300); o.rt.onCaptureDone(true, o.t);
   CHECK(o.rt.readState() == ReadState::Uploading);                 // busy for up to 20 s
   o.rt.onSoundAlert(sensors::SoundAlert::DoorKnock, o.t); o.tick(11000);
   CHECK(o.rt.pendingSound() == 0 && !o.io.said(Prompt::SoundKnock) && o.rt.lastHeard() == uint8_t(sensors::SoundAlert::DoorKnock));
   // quiet mode: the silent sound code, no speech; safety sounds keep their alarm and speech
   PocConfig qc = c; qc.quiet = true;
   Sim q(qc); q.tick(1500);
   const size_t q0 = q.io.prompts.size();
   q.rt.onSoundAlert(sensors::SoundAlert::DoorKnock, q.t); q.tick(20);
   CHECK(q.rt.clockActive() && q.io.prompts.size() == q0);
   q.tick(8000);
   q.rt.onSoundAlert(sensors::SoundAlert::SmokeAlarm, q.t);
   CHECK(q.rt.tactons().active() == haptics::TactonId::AlarmSmoke && q.io.said(Prompt::SoundSmoke));
   // factory reset: back to the default mask, saved
   const unsigned sv = r.io.saves;
   r.rt.setSoundMask(agent::kSoundMaskDefault);
   CHECK(r.rt.soundMask() == agent::kSoundMaskDefault && r.io.soundMask == agent::kSoundMaskDefault &&
         r.io.saves == sv + 1 && r.io.saved.soundMask == agent::kSoundMaskDefault);
   r.rt.setSoundMask(agent::kSoundMaskDefault); CHECK(r.io.saves == sv + 1);   // unchanged: no NVS write
   // the sound watch off: nothing, whatever the mask
   PocConfig off = c; off.soundWatch = false;
   Sim f(off); f.tick(1500); const size_t f0 = f.io.prompts.size();
   f.rt.onSoundAlert(sensors::SoundAlert::DoorKnock, f.t); f.tick(100);
   CHECK(f.io.prompts.size() == f0 && f.rt.lastHeard() == 0);
   // no microphone: the state carries no sound keys
   Sim n; n.tick(1500); n.rt.deviceState(st, sizeof st); CHECK(!std::strstr(st, "snd=") && n.io.soundMask == -1);}

  // ================= reminders (TELEFONSUZ_AJAN.md section 4.8) =================
  {++cases;Sim m(mic); m.tick(100); talk(m, 600);
   // "bir dakika sonra hatırlat": kept the moment the reply arrives; STOP over the confirmation keeps it
   m.rt.onAgentReply(ReadResult::Ok, "remind=1", true, m.t);
   CHECK(m.rt.reminderCount() == 1 && m.rt.readState() == ReadState::AgentPlaying && m.rt.pendingActions() == 0);
   m.press(false, true, 60, 100);
   CHECK(m.rt.reminderCount() == 1 && m.rt.readState() == ReadState::Idle);
   char st[240]; m.rt.deviceState(st, sizeof st); CHECK(std::strstr(st, ";rem=1;") != nullptr);
   m.tick(55000); CHECK(!m.io.said(Prompt::ReminderDue) && m.io.agentTexts.empty());
   m.resetDrive(); m.tick(6000);
   CHECK(m.io.saidCount(Prompt::ReminderDue) == 1 && m.rt.reminderCount() == 0 && m.drivenTicks > 0);
   CHECK(m.io.agentTexts.size() == 1 && m.io.agentTexts.back() == agent::kReminderDueText);
   CHECK(m.rt.readState() == ReadState::AgentWait && m.rt.reminderFetching());
   m.tick(5000); CHECK(!m.io.said(Prompt::AgentFiller) && !m.io.said(Prompt::AgentStillWorking));   // nobody asked
   const unsigned plays0 = m.io.plays;
   m.rt.onAgentReply(ReadResult::Ok, "", true, m.t);   // "İlacımı hatırlatmamı istedin."
   CHECK(m.rt.readState() == ReadState::AgentPlaying && m.io.plays == plays0 + 1 && !m.rt.reminderFetching());
   m.rt.onPlaybackDone(m.t); m.tick(20);
   m.rt.deviceState(st, sizeof st); CHECK(std::strstr(st, ";rem=0;") != nullptr);
   // a failed or late fetch is silent: the reminder has spoken already
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "remind=1,remind=2", false, m.t);
   CHECK(m.rt.reminderCount() == 2);
   m.tick(61000); m.rt.onAgentReply(ReadResult::Network, nullptr, false, m.t);
   CHECK(m.rt.readState() == ReadState::Idle && !m.io.said(Prompt::AgentFailed) && m.rt.reminderCount() == 1);
   const unsigned cancels0 = m.io.cancels;
   m.tick(60000);   // the second one: no answer at all
   CHECK(m.io.saidCount(Prompt::ReminderDue) == 3 && m.rt.readState() == ReadState::AgentWait);
   m.tick(13000);
   CHECK(m.rt.readState() == ReadState::Idle && m.io.cancels == cancels0 + 1 && !m.io.said(Prompt::AgentFailed));}

  {++cases;Sim m(mic); m.tick(100);   // never over a read; earliest first; four at most; remind=0 deletes
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "remind=3,remind=1,remind=2,remind=4,remind=5", false, m.t);
   CHECK(m.rt.reminderCount() == 4);   // the fifth is dropped (the server checks rem= too)
   m.tick(58600); m.tap();             // a read starts just before the first is due
   CHECK(m.rt.readState() == ReadState::Preview);
   m.tick(1500); CHECK(!m.io.said(Prompt::ReminderDue) && m.rt.reminderCount() == 4);   // due, held
   m.rt.onPreview(150, m.t); m.tick(300); m.rt.onCaptureDone(true, m.t); m.rt.onAnswer(ReadResult::Ok, m.t);
   m.tick(1000); CHECK(!m.io.said(Prompt::ReminderDue));   // nor over the answer
   m.rt.onPlaybackDone(m.t); m.tick(50);
   CHECK(m.io.saidCount(Prompt::ReminderDue) == 1 && m.rt.reminderCount() == 3);
   m.rt.onAgentReply(ReadResult::Ok, "", false, m.t); m.tick(20);
   // STOP during the fetch drops it
   m.tick(60000); CHECK(m.rt.reminderFetching());
   m.press(false, true, 60, 100); CHECK(!m.rt.reminderFetching() && m.rt.readState() == ReadState::Idle);
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "remind=0", true, m.t);
   CHECK(m.rt.reminderCount() == 0);
   m.rt.onPlaybackDone(m.t); m.tick(400000); CHECK(m.io.saidCount(Prompt::ReminderDue) == 2);}

  {++cases;Sim m(mic); m.tick(100);   // offline when it is due: the clip and the tacton, nothing sent
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "remind=1", false, m.t);
   m.s.wifiReady = false; m.tick(61000);
   CHECK(m.io.saidCount(Prompt::ReminderDue) == 1 && m.io.agentTexts.empty() && m.rt.readState() == ReadState::Idle);}

  {++cases;PocConfig q = mic; q.quiet = true; Sim m(q); m.tick(100);   // quiet mode: felt, words kept for 2 x READ
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "remind=1", false, m.t);
   m.resetDrive(); m.tick(61000);
   CHECK(!m.io.said(Prompt::ReminderDue) && m.drivenTicks > 0 && m.io.agentTexts.size() == 1);
   const unsigned plays0 = m.io.plays;
   m.rt.onAgentReply(ReadResult::Ok, "", true, m.t);
   CHECK(m.io.plays == plays0 && m.rt.readState() == ReadState::Idle);
   m.press(true, false, 80, 120); m.press(true, false, 80, 600);
   CHECK(m.io.replays == 1);}

  // ================= live look and panel guide (TELEFONSUZ_AJAN.md sections 4.10, 4.11, 6) =================
  using agent::LiveStatus;
  // a spoken question whose reply carries `actions` (e.g. "live=look"); its speech ends, the loop's first frame follows
  auto startLive = [&](Sim& x, const char* actions = "live=look") {
    talk(x, 600);
    x.rt.onAgentReply(ReadResult::Ok, actions, true, x.t);
    x.rt.onPlaybackDone(x.t);
    x.tick(200);
  };
  // ticks until the loop asks for its next frame (at most `ms`); how long that took, ~0u if it never did
  auto untilFrame = [](Sim& x, uint32_t ms) -> uint32_t {
    const unsigned n0 = x.io.liveFrames;
    const uint32_t t0 = x.t;
    for (uint32_t e = 0; e < ms && x.io.liveFrames == n0; e += 10) x.tick(10);
    return x.io.liveFrames > n0 ? x.t - t0 : ~0u;
  };
  // the asked-for frame is taken and its reply comes
  auto frame = [](Sim& x, LiveStatus st, bool urgent, uint16_t next, const char* actions, bool audio) {
    x.rt.onLiveFrame(true, x.t);
    x.rt.onLiveReply(ReadResult::Ok, st, urgent, next, actions, audio, x.t);
  };

  {++cases;Sim m(mic); m.tick(100);   // starts after the reply's speech; urgent tacton first, direction after the words
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "live=look", true, m.t);
   CHECK(m.rt.readState() == ReadState::AgentPlaying && m.rt.pendingActions() == 1 && !m.rt.liveActive());
   m.tick(1000); CHECK(m.io.liveFrames == 0);                                    // never over the reply's speech
   m.rt.onPlaybackDone(m.t); m.tick(200);
   CHECK(m.rt.liveActive() && m.rt.liveMode() == agent::kLiveLook && m.io.liveFrames == 1);
   CHECK(m.rt.readState() == ReadState::LiveCapture && m.rt.cameraActive());
   char st[256]; m.rt.deviceState(st, sizeof st); CHECK(std::strstr(st, ";spd=c;live=1;"));
   m.rt.onLiveFrame(true, m.t); CHECK(m.rt.readState() == ReadState::LiveUpload && !m.rt.cameraActive());
   const unsigned plays0 = m.io.plays;
   m.rt.onLiveReply(ReadResult::Ok, LiveStatus::Said, true, 3000, "dir=3", true, m.t);   // "Dikkat, önünde basamak."
   CHECK(m.rt.tactons().busy() && m.rt.tactons().active() == haptics::TactonId::AlertHorn);
   CHECK(m.io.plays == plays0 + 1 && m.rt.readState() == ReadState::LivePlaying && !m.rt.clockActive());
   m.tick(1500); CHECK(!m.rt.clockActive() && m.io.liveFrames == 1);
   m.rt.onPlaybackDone(m.t); m.tick(20);
   CHECK(m.rt.readState() == ReadState::LiveWait && m.rt.clockActive());        // "dir=3" as the direction code
   // the next frame: X-Live-Next-Ms after the speech, never over the direction code
   const uint32_t w1 = untilFrame(m, 15000);
   CHECK(w1 != ~0u && w1 >= 2980 && !m.rt.clockActive());
   frame(m, LiveStatus::Quiet, false, 1500, nullptr, false);                     // nothing new to say
   CHECK(m.rt.readState() == ReadState::LiveWait && m.io.plays == plays0 + 1);
   const uint32_t w2 = untilFrame(m, 6000); CHECK(w2 >= 1490 && w2 <= 1530);
   frame(m, LiveStatus::Quiet, false, 0, nullptr, false);                        // header missing: "careful" 3000
   const uint32_t w3 = untilFrame(m, 6000); CHECK(w3 >= 2990 && w3 <= 3030);
   frame(m, LiveStatus::Unknown, false, 400, "quiet=1,dir=2", false);           // unknown status: keeps looking
   CHECK(m.rt.liveActive() && !m.rt.preferences().quietMode);                    // only dir is taken from a frame
   CHECK(m.io.count(BleEvent::CameraResult) == 0);}                              // not a camera read for the phone

  {++cases;PocConfig q = mic; q.quiet = true; Sim m(q); m.tick(100);   // quiet mode: felt, never said
   startLive(m); CHECK(m.io.liveFrames == 1);
   const size_t said0 = m.io.prompts.size(); const unsigned plays0 = m.io.plays;
   frame(m, LiveStatus::Said, true, 1500, "dir=9", true);
   CHECK(m.io.plays == plays0 && m.rt.readState() == ReadState::LiveWait);
   CHECK(m.rt.tactons().active() == haptics::TactonId::AlertHorn && !m.rt.clockActive());
   m.tick(1500); CHECK(m.rt.clockActive());                                      // the warning, then the direction
   m.press(false, true, 60, 100);
   CHECK(!m.rt.liveActive() && m.io.prompts.size() == said0);                    // STOP: felt, nothing said
   m.press(true, false, 80, 120); m.press(true, false, 80, 600); CHECK(m.io.replays == 1);}   // 2 x READ: the last words

  {++cases;Sim m(mic); m.tick(100);   // panel guide: done ends after its speech; ended ends at once and says so
   startLive(m, "live=panel");
   CHECK(m.rt.liveMode() == agent::kLivePanel && m.io.liveFrames == 1 && !m.rt.obstacleActive());
   frame(m, LiveStatus::Quiet, false, 0, nullptr, false);
   const uint32_t w = untilFrame(m, 3000); CHECK(w >= 790 && w <= 830);          // the panel's default 800 ms
   frame(m, LiveStatus::Said, false, 800, "dir=12", true);                       // "Biraz yukarı."
   m.rt.onPlaybackDone(m.t); m.tick(20); CHECK(m.rt.clockActive());
   CHECK(untilFrame(m, 15000) != ~0u);
   frame(m, LiveStatus::Done, false, 800, nullptr, true);                        // "Şimdi bas."
   CHECK(m.rt.readState() == ReadState::LivePlaying && m.rt.liveActive());
   m.rt.onPlaybackDone(m.t); m.tick(20);
   CHECK(!m.rt.liveActive() && m.rt.readState() == ReadState::Idle && !m.io.said(Prompt::LiveClosed));
   const unsigned f0 = m.io.liveFrames; m.tick(5000); CHECK(m.io.liveFrames == f0);
   startLive(m); CHECK(m.io.liveFrames == f0 + 1);
   frame(m, LiveStatus::Ended, false, 0, nullptr, false);                        // no session on the server
   CHECK(!m.rt.liveActive() && m.rt.readState() == ReadState::Idle && m.io.said(Prompt::LiveClosed));
   char st[256]; m.rt.deviceState(st, sizeof st); CHECK(std::strstr(st, ";live=0;"));
   m.tick(5000); CHECK(m.io.liveFrames == f0 + 1);}

  {++cases;Sim m(mic); m.tick(100);   // STOP ends it (stopped tacton + its sentence); a READ tap ends it and reads
   startLive(m); m.rt.onLiveFrame(true, m.t);                                    // uploading
   const unsigned c0 = m.io.cancels, plays0 = m.io.plays;
   m.press(false, true, 60, 100);
   CHECK(!m.rt.liveActive() && m.rt.readState() == ReadState::Idle && m.io.cancels == c0 + 1);
   CHECK(m.io.said(Prompt::LiveClosed) && m.rt.tactons().active() == haptics::TactonId::Stopped);
   m.rt.onLiveReply(ReadResult::Ok, LiveStatus::Said, false, 400, nullptr, true, m.t);   // a late reply: ignored
   CHECK(m.io.plays == plays0 && m.rt.readState() == ReadState::Idle);
   m.tick(10000); CHECK(m.io.liveFrames == 1);
   Sim r(mic); r.tick(100); startLive(r);
   frame(r, LiveStatus::Said, false, 5000, nullptr, true);                       // speaking
   CHECK(r.rt.readState() == ReadState::LivePlaying);
   const unsigned stops0 = r.io.stops;
   r.tap();
   CHECK(!r.rt.liveActive() && r.rt.readState() == ReadState::Preview && r.io.previews == 1 && r.io.stops > stops0);
   CHECK(!r.io.said(Prompt::LiveClosed));
   r.rt.onPreview(150, r.t); r.tick(300); CHECK(r.io.captures == 1 && r.io.lastTarget == UploadTarget::Read);
   Sim w(mic); w.tick(100); startLive(w); frame(w, LiveStatus::Quiet, false, 5000, nullptr, false);
   w.tap(); CHECK(!w.rt.liveActive() && w.rt.readState() == ReadState::Preview && w.io.liveFrames == 1);}

  {++cases;Sim m(mic); m.tick(100);   // three failed steps in a row end it; a good one in between resets the count
   startLive(m); m.rt.onLiveFrame(true, m.t);
   m.rt.onLiveReply(ReadResult::Network, LiveStatus::Unknown, false, 0, nullptr, false, m.t);
   CHECK(m.rt.liveActive() && m.rt.liveFailures() == 1 && m.rt.readState() == ReadState::LiveWait);
   CHECK(!m.io.said(Prompt::LiveStopped) && untilFrame(m, 4000) != ~0u);
   frame(m, LiveStatus::Quiet, false, 400, nullptr, false); CHECK(m.rt.liveFailures() == 0);
   CHECK(untilFrame(m, 1000) != ~0u); m.rt.onLiveFrame(false, m.t);            // camera fault
   CHECK(m.rt.liveFailures() == 1 && !m.rt.cameraActive());
   CHECK(untilFrame(m, 4000) != ~0u); m.tick(4100);                              // the frame never comes
   CHECK(m.rt.liveFailures() == 2 && !m.rt.cameraActive());
   CHECK(untilFrame(m, 4000) != ~0u); m.rt.onLiveFrame(true, m.t);
   const unsigned c0 = m.io.cancels; m.tick(30000);                              // a slow, cold Gemma: still waiting
   CHECK(m.rt.readState() == ReadState::LiveUpload && m.rt.liveFailures() == 2 && m.io.cancels == c0);
   m.tick(5100);                                                                 // no reply in 35 s (network: 30 s + TLS)
   CHECK(!m.rt.liveActive() && m.rt.liveFailures() == 3 && m.rt.tactons().active() == haptics::TactonId::ReadFailed);
   CHECK(m.io.cancels == c0 + 1 && m.rt.readState() == ReadState::Idle && m.io.said(Prompt::LiveStopped));
   m.tick(10000); CHECK(!m.rt.liveActive());
   Sim h(mic); h.tick(100); startLive(h); frame(h, LiveStatus::Quiet, false, 400, nullptr, false);
   CHECK(untilFrame(h, 1000) != ~0u); h.rt.onLiveFrame(true, h.t);
   h.rt.onLiveReply(ReadResult::Http, LiveStatus::Unknown, false, 0, nullptr, false, h.t);   // e.g. an old server's 404
   CHECK(h.rt.liveFailures() == 1);
   const unsigned hf = h.io.liveFrames;
   h.s.wifiReady = false; h.tick(12000);                                         // no Wi-Fi: no frame is even asked for
   CHECK(!h.rt.liveActive() && h.io.said(Prompt::LiveStopped) && h.io.liveFrames == hf);}

  {++cases;Sim m(mic); m.s.caseTempC = 33.0f; m.tick(100);   // ten minutes at most (while the case is measured, and cool)
   startLive(m); const uint32_t t0 = m.t; unsigned frames = 0;
   while (m.rt.liveActive() && m.t - t0 < 700000) {
     if (m.rt.readState() == ReadState::LiveCapture) { frame(m, LiveStatus::Quiet, false, 5000, nullptr, false); ++frames; }
     m.s.caseTempC = 33.0f + float((m.t - t0) / 10000) * 0.05f;                  // a measured one moves
     m.tick(10);
   }
   CHECK(!m.rt.liveActive() && m.io.said(Prompt::LiveClosed) && m.rt.readState() == ReadState::Idle);
   CHECK(m.t - t0 >= 600000 - 300 && m.t - t0 <= 600000 + 5100 && frames >= 115 && frames <= 121);}

  {++cases;Sim m(mic); m.tick(100);   // push-to-talk pauses it; only a reply with "live=" resumes it
   startLive(m); m.rt.onLiveFrame(true, m.t);                                    // the frame is uploading
   const unsigned c0 = m.io.cancels;
   talk(m, 600);
   CHECK(m.rt.readState() == ReadState::AgentWait && m.rt.livePaused() && m.io.cancels >= c0 + 1);
   char st[256]; m.rt.deviceState(st, sizeof st); CHECK(std::strstr(st, ";live=1;"));   // the question is the loop's
   m.rt.onLiveReply(ReadResult::Ok, LiveStatus::Said, false, 400, nullptr, true, m.t);   // the dropped frame's reply
   CHECK(m.rt.readState() == ReadState::AgentWait);
   m.rt.onAgentReply(ReadResult::Ok, "live=look", true, m.t);                    // "Bakıyorum."
   const unsigned f0 = m.io.liveFrames;
   m.tick(2000); CHECK(m.io.liveFrames == f0 && m.rt.livePaused());
   m.rt.onPlaybackDone(m.t); m.tick(200);
   CHECK(m.rt.liveActive() && !m.rt.livePaused() && m.io.liveFrames == f0 + 1);
   // a verified reading first, then back to the loop ("look,live=look")
   frame(m, LiveStatus::Quiet, false, 5000, nullptr, false);
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "look,live=look", true, m.t); m.rt.onPlaybackDone(m.t); m.tick(20);
   CHECK(m.rt.readState() == ReadState::Preview && m.rt.uploadTarget() == UploadTarget::Look && m.rt.livePaused());
   m.rt.onPreview(150, m.t); m.tick(300); m.rt.onCaptureDone(true, m.t); m.rt.onAnswer(ReadResult::Ok, m.t);
   m.rt.onPlaybackDone(m.t); m.tick(200);
   CHECK(m.rt.liveActive() && !m.rt.livePaused() && m.io.liveFrames == f0 + 2);
   // a reply without "live=" ends it ("canlı bakışı kapat", or any command the server does not keep it for)
   frame(m, LiveStatus::Quiet, false, 5000, nullptr, false);
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "", true, m.t);
   CHECK(m.rt.livePaused());
   m.rt.onPlaybackDone(m.t); m.tick(20);
   CHECK(!m.rt.liveActive() && m.rt.readState() == ReadState::Idle);
   m.tick(10000); CHECK(m.io.liveFrames == f0 + 2);
   // no reply at all ends it too
   startLive(m); talk(m, 600); m.rt.onAgentReply(ReadResult::Network, nullptr, false, m.t); m.tick(20);
   CHECK(!m.rt.liveActive() && m.io.said(Prompt::AgentFailed));
   // the paused question's STOP: the loop's sentence
   startLive(m); talk(m, 600); CHECK(m.rt.livePaused());
   m.press(false, true, 60, 100); CHECK(!m.rt.liveActive() && m.io.saidCount(Prompt::LiveClosed) == 1);}

  {++cases;Sim m(mic); m.tick(100);   // answer speed: a saved setting, reported as spd, sets the loop's default pace
   talk(m, 600); const unsigned s0 = m.io.saves;
   m.rt.onAgentReply(ReadResult::Ok, "speed=fast", true, m.t);
   CHECK(m.rt.fastAnswers() && m.io.saves == s0 + 1 && m.io.saved.fastAnswers && m.rt.pendingActions() == 0);
   char st[256]; m.rt.deviceState(st, sizeof st); CHECK(std::strstr(st, ";spd=f;"));
   m.rt.onPlaybackDone(m.t); m.tick(20);
   startLive(m); frame(m, LiveStatus::Quiet, false, 0, nullptr, false);
   const uint32_t w = untilFrame(m, 5000); CHECK(w >= 1490 && w <= 1530);       // no X-Live-Next-Ms: the fast 1500
   m.press(false, true, 60, 100);
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "speed=careful", false, m.t);
   CHECK(!m.rt.fastAnswers() && !m.io.saved.fastAnswers);
   m.rt.deviceState(st, sizeof st); CHECK(std::strstr(st, ";spd=c;"));
   PocConfig f = mic; f.fastAnswers = true; Sim b(f); b.tick(100);               // stored: back after a reboot
   b.rt.deviceState(st, sizeof st); CHECK(std::strstr(st, ";spd=f;") && b.rt.prefs().fastAnswers);
   const unsigned bs = b.io.saves; b.rt.setFastAnswers(false);                   // factory reset
   CHECK(!b.rt.fastAnswers() && b.io.saves == bs + 1 && !b.io.saved.fastAnswers);
   b.rt.setFastAnswers(false); CHECK(b.io.saves == bs + 1);}

  {++cases;Sim m(mic); m.tick(100);   // "forget": the stored answer goes (repeat, the words kept in quiet mode)
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "", true, m.t); m.rt.onPlaybackDone(m.t); m.tick(20);
   char st[256]; m.rt.deviceState(st, sizeof st); CHECK(std::strstr(st, ";last=1;"));
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "forget", true, m.t);         // "Tamam, unuttum."
   CHECK(m.io.forgets == 0 && m.rt.pendingActions() == 1);                       // after its own speech
   m.rt.onPlaybackDone(m.t); m.tick(20);
   CHECK(m.io.forgets == 1);
   m.rt.deviceState(st, sizeof st); CHECK(std::strstr(st, ";last=0;"));
   const unsigned r0 = m.io.replays;
   m.press(true, false, 80, 120); m.press(true, false, 80, 600);
   CHECK(m.io.replays == r0 && m.io.said(Prompt::NothingToRepeat));
   PocConfig q = mic; q.quiet = true; Sim k(q); k.tick(100);
   talk(k, 600); k.rt.onAgentReply(ReadResult::Ok, "remind=1", false, k.t); k.tick(61000);
   CHECK(k.rt.reminderFetching());
   k.rt.onAgentReply(ReadResult::Ok, "", true, k.t);                             // the words: kept, not played
   talk(k, 600); k.rt.onAgentReply(ReadResult::Ok, "forget", false, k.t); k.tick(20);
   CHECK(k.io.forgets == 1);
   k.press(true, false, 80, 120); k.press(true, false, 80, 600);
   CHECK(k.io.replays == 0 && k.io.said(Prompt::NothingToRepeat));}

  {++cases;   // no microphone: "Canlı bak" in the menu, right before "Tuşlar"
   CHECK(kAgentMenu[kAgentMenuSize - 1].name == Prompt::MenuGuide);
   const MenuEntry& e = kAgentMenu[kAgentMenuSize - 2];
   CHECK(e.name == Prompt::MenuLive && e.text && std::string(e.text) == "canlı bak" && e.local == MenuLocal::None);
   Sim m; m.tick(100); m.press(true, false, 1700, 100);
   m.press(true, false, 80, 120); m.press(true, false, 80, 600);                 // back: "Tuşlar"
   m.press(true, false, 80, 120); m.press(true, false, 80, 600);                 // back: "Canlı bak"
   CHECK(m.rt.menuIndex() == kAgentMenuSize - 2 && m.io.said(Prompt::MenuLive));
   m.press(true, false, 1700, 100);
   CHECK(m.io.agentTexts.size() == 1 && m.io.agentTexts[0] == "canlı bak");
   m.rt.onAgentReply(ReadResult::Ok, "live=look", true, m.t); m.rt.onPlaybackDone(m.t); m.tick(200);
   CHECK(m.rt.liveActive() && m.io.liveFrames == 1);                             // the loop needs no microphone
   m.press(true, false, 1700, 100); CHECK(!m.rt.menuOpen() && m.rt.liveActive()); // no menu over the loop
   m.press(false, true, 60, 100); CHECK(!m.rt.liveActive() && m.io.said(Prompt::LiveClosed));}

  {++cases;PocConfig c = mic; c.tofPresent = true; Sim m(c); m.tick(100);   // sonar, reminders, heat and SOS
   talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "remind=1", false, m.t); m.tick(20);
   startLive(m); frame(m, LiveStatus::Quiet, false, 5000, nullptr, false);
   CHECK(m.rt.obstacleActive());                                                 // a live look is a walk: sonar on
   for (uint32_t e = 0; e < 65000 && !m.io.said(Prompt::ReminderDue); e += 10) {
     if (m.rt.readState() == ReadState::LiveCapture) frame(m, LiveStatus::Quiet, false, 5000, nullptr, false);
     m.tick(10);
   }
   CHECK(m.io.said(Prompt::ReminderDue) && m.rt.liveActive() && m.rt.reminderCount() == 0);   // not held 10 minutes
   CHECK(m.io.agentTexts.empty() && !m.rt.reminderFetching());                   // no words: the loop owns the network
   m.read = true; m.tick(100); m.stop = true; m.tick(3200); m.read = m.stop = false; m.tick(100);
   CHECK(!m.rt.liveActive() && m.io.sosSends == 1 && !m.io.said(Prompt::LiveClosed));   // SOS: ends it, no words
   Sim p(c); p.tick(100); startLive(p, "live=panel"); frame(p, LiveStatus::Quiet, false, 5000, nullptr, false);
   CHECK(!p.rt.obstacleActive());                                                // panel: the hand is at the panel
   Sim h(mic); h.tick(100); startLive(h); frame(h, LiveStatus::Quiet, false, 400, nullptr, false);
   h.s.skinTempC = 45.0f; h.tick(1000);
   CHECK(!h.rt.liveActive() && h.io.said(Prompt::Cooling) && h.rt.readState() == ReadState::Idle);
   startLive(h); CHECK(!h.rt.liveActive() && h.io.saidCount(Prompt::Cooling) == 2);   // refused while warm
   // no temperature at all (26 Dec 2026): a long live look ends by the clock, and says why
   Sim b(mic); b.tick(100); startLive(b); uint32_t shown = 0;
   for (uint32_t e = 0; e < 240000 && b.rt.liveActive(); e += 10) {
     if (b.rt.readState() == ReadState::LiveCapture) { frame(b, LiveStatus::Quiet, false, 2000, nullptr, false); ++shown; }
     b.tick(10);
   }
   CHECK(!b.rt.liveActive() && shown > 50 && b.t > 175000 && b.t < 190000);
   CHECK(b.io.saidCount(Prompt::CameraResting) == 1 && !b.io.said(Prompt::Cooling) && !b.io.said(Prompt::LiveClosed));
   startLive(b); CHECK(!b.rt.liveActive() && b.io.saidCount(Prompt::CameraResting) == 2);}

  {++cases;PocConfig c = mic; c.soundWatch = true; c.cloudConsent = true; Sim m(c); m.tick(100);   // sound watch between frames
   CHECK(!m.rt.soundWatchMayResume(m.t, 2900) && m.rt.soundWatchMayResume(m.t, 3000));   // idle: after the camera rested 3 s
   startLive(m);
   CHECK(m.rt.readState() == ReadState::LiveCapture && !m.rt.soundWatchMayResume(m.t, 100000));   // the frame owns I2S0
   m.rt.onLiveFrame(true, m.t); CHECK(!m.rt.soundWatchMayResume(m.t, 100000));
   m.rt.onLiveReply(ReadResult::Ok, LiveStatus::Said, false, 3000, nullptr, true, m.t);
   CHECK(!m.rt.soundWatchMayResume(m.t, 100000));                               // the speaker would mute it anyway
   m.rt.onPlaybackDone(m.t); m.tick(10);
   CHECK(m.rt.readState() == ReadState::LiveWait && m.rt.soundWatchMayResume(m.t, 0));   // next frame ~3 s away
   m.tick(2100); CHECK(!m.rt.soundWatchMayResume(m.t, 0));                     // < 1 s left: the frame takes it back
   CHECK(untilFrame(m, 2000) != ~0u);
   frame(m, LiveStatus::Quiet, false, 3000, nullptr, false);
   // a horn heard between frames: felt and said at once; the loop goes on, its next frame after the alarm's vibration
   m.rt.onSoundAlert(sensors::SoundAlert::CarHorn, m.t);
   CHECK(m.rt.tactons().active() == haptics::TactonId::AlertHorn && m.io.said(Prompt::SoundHorn));
   CHECK(m.rt.liveActive() && m.rt.readState() == ReadState::LiveWait);
   m.tick(1500);
   m.rt.onSoundAlert(sensors::SoundAlert::DoorKnock, m.t); m.tick(20);         // information sound: told between frames
   CHECK(m.io.said(Prompt::SoundKnock) && m.rt.readState() == ReadState::LiveWait);
   CHECK(untilFrame(m, 5000) != ~0u && m.rt.liveActive());
   frame(m, LiveStatus::Quiet, false, 3000, nullptr, false);
   m.rt.onSoundAlert(sensors::SoundAlert::GlassBreak, m.t);                    // glass: the READ tap then scans
   CHECK(m.rt.tactons().active() == haptics::TactonId::AlertGlass && m.io.said(Prompt::SoundGlass));
   m.tick(1500); m.tap();
   CHECK(!m.rt.liveActive() && isGlassState(m.rt.readState()));
   // the panel guide's 800 ms leave no room for the watch
   Sim p(c); p.tick(100); startLive(p, "live=panel"); frame(p, LiveStatus::Quiet, false, 0, nullptr, false);
   bool open = false;
   for (int i = 0; i < 90; ++i) { p.tick(10); open = open || p.rt.soundWatchMayResume(p.t, 0); }
   CHECK(!open && p.io.liveFrames == 2);
   Sim n(mic); n.tick(100); startLive(n); frame(n, LiveStatus::Quiet, false, 5000, nullptr, false);
   CHECK(!n.rt.soundWatchMayResume(n.t, 100000));}                             // "alarm dinle" off: never

  {++cases;Sim m(mic); m.tick(100);   // a camera held back by the motor: a failed step after 5 s, never a silent stall
   startLive(m); frame(m, LiveStatus::Quiet, false, 400, nullptr, false);
   PocRuntimeProbe::holdHaptic(m.rt, true);
   const unsigned f0 = m.io.liveFrames;
   m.tick(4800); CHECK(m.io.liveFrames == f0 && m.rt.liveFailures() == 0 && m.rt.liveActive());
   m.tick(800); CHECK(m.io.liveFrames == f0 && m.rt.liveFailures() == 1);      // 5 s held back
   m.tick(17000);
   CHECK(!m.rt.liveActive() && m.io.said(Prompt::LiveStopped) && m.io.liveFrames == f0);
   PocRuntimeProbe::holdHaptic(m.rt, false);
   // held back a while, then free: the frame goes and the count stays clean
   Sim h(mic); h.tick(100); startLive(h); frame(h, LiveStatus::Quiet, false, 400, nullptr, false);
   PocRuntimeProbe::holdHaptic(h.rt, true); h.tick(3000); PocRuntimeProbe::holdHaptic(h.rt, false);
   CHECK(untilFrame(h, 100) != ~0u && h.rt.liveFailures() == 0);
   frame(h, LiveStatus::Quiet, false, 400, nullptr, false);
   PocRuntimeProbe::holdHaptic(h.rt, true); h.tick(4000); PocRuntimeProbe::holdHaptic(h.rt, false);
   CHECK(untilFrame(h, 100) != ~0u && h.rt.liveFailures() == 0);               // the 5 s start afresh each time
   // a real obstacle buzz (walking towards a wall) pulses with gaps: the frames still come between the pulses
   PocConfig t = mic; t.tofPresent = true; Sim o(t); o.tick(100); startLive(o);
   o.walking = true; o.tofMm = 3500;
   unsigned frames = 0, buzz = 0;
   for (int i = 0; i < 2200; ++i) {
     if (i == 200) o.tofMm = 500;
     if (o.rt.readState() == ReadState::LiveCapture) { frame(o, LiveStatus::Quiet, false, 1500, nullptr, false); ++frames; }
     o.tick(10); buzz += o.io.drive > 0;
   }
   CHECK(o.rt.obstacleActive() && buzz > 100 && frames >= 10 && o.rt.liveFailures() == 0 && o.rt.liveActive());}

  {++cases;PocConfig c = mic; c.readAngleDeg = 40.0f; Sim m(c); m.tick(100);   // a path that does not end the loop itself
   const float park = m.rt.preferences().mapDrumTiltDeg(0.0f), look = m.rt.preferences().mapDrumTiltDeg(40.0f);
   startLive(m); frame(m, LiveStatus::Quiet, false, 5000, nullptr, false);
   CHECK(m.io.drum.back() == look);
   PocRuntimeProbe::setRead(m.rt, ReadState::Idle); m.tick(20);
   CHECK(!m.rt.liveActive() && m.io.drum.back() == park && m.io.said(Prompt::LiveClosed));
   CHECK(m.rt.tactons().active() == haptics::TactonId::ReadFailed);
   m.tick(10000); CHECK(m.io.liveFrames == 1);
   // taken over by speech: it says what happens, no cue of the loop's; a camera read keeps the drum
   Sim s(c); s.tick(100); startLive(s); frame(s, LiveStatus::Quiet, false, 5000, nullptr, false);
   PocRuntimeProbe::setRead(s.rt, ReadState::Playing); s.tick(20);
   CHECK(!s.rt.liveActive() && !s.io.said(Prompt::LiveClosed) && s.io.drum.back() == look);
   s.rt.onPlaybackDone(s.t); CHECK(s.rt.readState() == ReadState::Idle && s.io.drum.back() == park);}

  {++cases;Sim m(mic); m.tick(100);   // 2 x READ during the loop: it ends and the last sentence is said again
   startLive(m); frame(m, LiveStatus::Said, false, 5000, nullptr, true);        // "Önünde bir kapı var."
   m.rt.onPlaybackDone(m.t); m.tick(20);
   CHECK(m.rt.readState() == ReadState::LiveWait);
   m.press(true, false, 80, 120); m.press(true, false, 80, 600);
   CHECK(!m.rt.liveActive() && m.io.replays == 1 && m.rt.readState() == ReadState::Playing);
   CHECK(!m.io.said(Prompt::LiveClosed) && m.io.liveFrames == 1);
   m.rt.onPlaybackDone(m.t); m.tick(6000); CHECK(m.io.liveFrames == 1);
   Sim s(mic); s.tick(100); startLive(s); frame(s, LiveStatus::Said, false, 5000, nullptr, true);
   const unsigned stops0 = s.io.stops;                                           // over the frame's own speech
   s.press(true, false, 80, 120); s.press(true, false, 80, 600);
   CHECK(!s.rt.liveActive() && s.io.stops > stops0 && s.io.replays == 1);}

  // ================= an SOS outlives a reset =================
  {++cases;const auto chord = [](Sim& m) { m.read = true; m.tick(100); m.stop = true; m.tick(3200); m.read = m.stop = false; m.tick(300); };
   const auto reboot = [](uint8_t kept) { PocConfig c; c.keptSos = kept; return c; };
   Sim a; a.tick(100); CHECK(a.io.keeps == 0);                                    // no SOS: the flash is never written
   chord(a); CHECK(a.io.sosSends == 1 && a.io.keptAtSend != 0 && a.io.keeps == 1);   // stored before the radio starts
   a.rt.onSosResult(agent::SosResult::Sent, a.t); a.tick(100); CHECK(a.io.kept == 0 && a.io.keeps == 2);
   // the cell gives way while sending: after the boot the wearer hears a countdown, then it goes out again
   Sim b; b.tick(100); chord(b); const uint8_t left = b.io.kept; CHECK(left != 0);
   Sim c(reboot(left)); CHECK(c.io.prompts.front() == Prompt::SosCountdown);      // not after "hazır": the five seconds are running
   c.tick(100);
   CHECK(c.rt.sosState() == SosState::Countdown && c.io.said(Prompt::SosCountdown) && c.io.sosSends == 0);
   CHECK(c.io.kept != 0 && c.io.kept != left);                                    // still stored, and this boot is counted
   c.tick(5500); CHECK(c.io.sosSends == 1 && c.io.lastSos == agent::SosKind::Manual && c.io.count(BleEvent::SosTriggered) == 1);
   c.rt.onSosResult(agent::SosResult::Sent, c.t); c.tick(100); CHECK(c.io.kept == 0 && c.io.said(Prompt::SosSentServer));
   // switched on hours later, or a false alarm: STOP ends it for good
   Sim d(reboot(left)); d.tick(1000); d.press(false, true, 60, 8000);
   CHECK(d.io.sosSends == 0 && d.io.said(Prompt::SosCancelled) && d.io.kept == 0);
   // the network is not up yet after the boot: it waits for it
   Sim e(reboot(left), false, false); e.tick(6000); CHECK(e.io.sosSends == 0 && e.io.kept != 0);
   e.s.wifiReady = true; e.tick(21000); CHECK(e.io.sosSends == 1);
   // a cell that resets on every try: three more boots, then it says so instead of looping for ever
   uint8_t k = left; unsigned boots = 0;
   for (; boots < 10; ++boots) {
     Sim f(reboot(k)); f.tick(6000);
     if (!f.io.sosSends) { CHECK(f.io.said(Prompt::SosFailed) && f.io.kept == 0 && f.rt.sosState() == SosState::Idle); break; }
     k = f.io.kept;
   }
   CHECK(boots == 3);
   // giving up, a refusal by the server and a new alarm all leave the right thing behind
   Sim g({}, false, false); g.tick(100); chord(g); CHECK(g.io.kept != 0); g.tick(150000); CHECK(g.io.said(Prompt::SosFailed) && g.io.kept != 0);
   g.tick(1800000); CHECK(g.io.kept == 0);                                         // half an hour of slow tries later
   Sim h; h.tick(100); chord(h); h.rt.onSosResult(agent::SosResult::NotConfigured, h.t); h.tick(7000); CHECK(h.io.kept == 0);   // the silent phone has 6.5 s
   Sim i(reboot(k)); i.tick(100); chord(i); CHECK(i.io.kept == left);             // a new alarm gets its own three tries
   PocConfig voice = reboot(left); voice.micPresent = true;                       // so does a spoken one after a resumed one
   Sim w(voice); w.tick(6000); w.rt.onSosResult(agent::SosResult::Sent, w.t); w.tick(8000);
   talk(w, 600); w.rt.onAgentReply(ReadResult::Ok, "sos", false, w.t); w.tick(9000);
   CHECK(w.io.sosSends == 2 && w.io.lastSos == agent::SosKind::Voice && w.io.kept == uint8_t(agent::SosKind::Voice) + 1);
   // every stored kind comes back as itself; anything else in the byte is dropped, never sent
   for (unsigned v = 1; v < 256; ++v) {
     Sim j(reboot(uint8_t(v))); j.tick(6000);
     const uint8_t kind = uint8_t((v & 15) - 1), tries = uint8_t(v >> 4);
     CHECK(j.io.sosSends == (kind <= 2 && tries < 3 ? 1u : 0u));
     if (j.io.sosSends) CHECK(uint8_t(j.io.lastSos) == kind); else CHECK(j.io.kept == 0);
   }}

  // ================= the event's number: one alarm, one number, also after a reset =================
  {++cases;const auto chord = [](Sim& m) { m.read = true; m.tick(100); m.stop = true; m.tick(3200); m.read = m.stop = false; m.tick(300); };
   Sim a; a.tick(100); chord(a); const uint32_t one = a.rt.sosId();
   CHECK(one == 1 && a.io.keptId == one);                                           // 24 bits, stored with the alarm
   a.rt.onSosResult(agent::SosResult::Network, a.t); a.tick(21000); CHECK(a.io.sosSends == 2 && a.rt.sosId() == one);
   PocConfig c; c.keptSos = a.io.keptId << 8 | a.io.kept; Sim b(c); b.io.ids = 100; b.tick(6000);
   CHECK(b.io.sosSends == 1 && b.rt.sosId() == one && b.io.keptId == one);          // the server knows it again
   PocConfig c2; c2.keptSos = b.io.keptId << 8 | b.io.kept; Sim b2(c2); b2.io.ids = 200; b2.tick(1000);
   CHECK(b2.io.keptId == one && (b2.io.kept >> 4) == 2);                             // already before the countdown ends: a third reset may come in it
   b2.tick(5000); CHECK(b2.io.sosSends == 1 && b2.rt.sosId() == one);
   b.rt.onSosResult(agent::SosResult::Sent, b.t); b.tick(2000); CHECK(b.io.kept == 0 && b.io.keptId == 0);
   chord(b); CHECK(b.io.sosSends == 2 && b.rt.sosId() == 101);                       // the next press is another event
   Sim d(c); d.io.ids = 50; d.tick(1000); chord(d); CHECK(d.rt.sosId() == 51 && d.io.sosSends == 1);   // also over the resumed countdown
   PocConfig old; old.keptSos = 1; Sim e(old); e.tick(6000); CHECK(e.io.sosSends == 1 && e.rt.sosId() == 0);}   // a record without one

  // ================= SOS: after "could not be sent" once a minute for half an hour =================
  for (const uint32_t from : {1000u, 0x80000000u - 900000u, 0u - 900000u}) {   // also over 24.9 and 49.7 days
   ++cases;
   const auto chord = [](Sim& m) { m.read = true; m.tick(100); m.stop = true; m.tick(3200); m.read = m.stop = false; m.tick(100); };
   // `lost`: the server cannot be reached and every try ends at once; else there is no Wi-Fi at all
   const auto late = [&](Sim& m, bool lost) { m.tick(100); m.s.wifiReady = lost; chord(m);
     for (int i = 0; i < 1300 && !m.rt.sosLate(); ++i) { if (m.rt.sosState() == SosState::Sending) m.rt.onSosResult(agent::SosResult::Network, m.t); m.tick(100); }
     CHECK(m.rt.sosLate() && m.rt.sosState() == SosState::Idle && m.io.saidCount(Prompt::SosFailed) == 1 && m.io.kept != 0); };
   using agent::SosResult;
   // no connection: not a word for ten minutes, then Wi-Fi comes back and the same event goes out within a minute
   {Sim m({}, false, false, from); late(m, false); const uint32_t id = m.rt.sosId(); m.tick(1000); const size_t words = m.io.prompts.size();
    m.tick(600000); CHECK(m.io.prompts.size() == words && m.io.sosSends == 0);
    m.s.wifiReady = true; m.tick(60500); CHECK(m.io.sosSends == 1 && m.rt.sosId() == id && m.io.prompts.size() == words && m.io.keptAtSend != 0);
    m.resetDrive(); m.rt.onSosResult(SosResult::Sent, m.t); m.tick(500);
    CHECK(m.io.prompts.back() == Prompt::SosSentServer && m.maxDrive > 0 && !m.rt.sosLate() && m.io.kept == 0);
    m.tick(400000); CHECK(m.io.sosSends == 1 && m.io.prompts.size() == words + 1);}
   // the server never takes it: one try a minute, half an hour, and the end is said once more
   {Sim m({}, true, false, from); late(m, true); const unsigned first = m.io.sosSends; const uint32_t began = m.t; uint32_t last = m.t; unsigned seen = first;
    while (m.rt.sosLate() && uint32_t(m.t - began) < 2000000u) {
      m.tick(100);
      if (m.io.sosSends != seen) { seen = m.io.sosSends; CHECK(uint32_t(m.t - last) >= 59900u); last = m.t; m.rt.onSosResult(SosResult::Failed, m.t); }
    }
    CHECK(uint32_t(m.t - began) >= 1790000u && uint32_t(m.t - began) <= 1801000u && m.io.sosSends - first >= 28 && m.io.sosSends - first <= 30);
    m.tick(200); CHECK(m.io.saidCount(Prompt::SosFailed) == 2 && m.io.prompts.back() == Prompt::SosFailed && m.io.kept == 0);
    const unsigned all = m.io.sosSends; m.tick(300000); CHECK(m.io.sosSends == all && m.io.saidCount(Prompt::SosFailed) == 2);}
   // a try without any answer: the next one comes at its minute; a late "delivered" to the earlier one counts
   {Sim m({}, true, false, from); late(m, true); const unsigned first = m.io.sosSends; m.tick(61000); CHECK(m.io.sosSends == first + 1);
    const uint8_t one = m.rt.sosRequest(); m.tick(60000); CHECK(m.io.sosSends == first + 2); m.rt.onSosResult(SosResult::Sent, m.t, one);
    m.tick(100); CHECK(m.io.saidCount(Prompt::SosSentServer) == 1 && !m.rt.sosLate());
    m.rt.onSosResult(SosResult::Sent, m.t, m.rt.sosRequest()); m.tick(100); CHECK(m.io.saidCount(Prompt::SosSentServer) == 1);}   // told once
   {Sim m({}, true, false, from); late(m, true); m.tick(61000); const uint8_t one = m.rt.sosRequest(); m.tick(60000); CHECK(m.rt.sosRequest() != one);
    const size_t words = m.io.prompts.size();
    for (const SosResult r : {SosResult::NotConfigured, SosResult::RateLimited, SosResult::Failed}) m.rt.onSosResult(r, m.t, one);
    m.tick(8000); CHECK(m.rt.sosLate() && m.io.prompts.size() == words && !m.rt.mayRestart(m.t));   // an earlier one's bad answer ends nothing
    m.rt.onSosResult(SosResult::Failed, m.t); m.tick(8000); CHECK(m.rt.mayRestart(m.t));}
   // STOP drops it and says so; with a try on its way the good result is still told, a bad one is not
   for (int k = 0; k < 4; ++k) {
     Sim m({}, true, false, from); late(m, true); if (k) m.tick(61000);
     const unsigned sends = m.io.sosSends; m.press(false, true, 60, 200);
     CHECK(m.io.saidCount(Prompt::SosCancelled) == 1 && !m.rt.sosLate() && m.io.kept == 0);
     const size_t words = m.io.prompts.size();
     if (k == 1 || k == 2) m.rt.onSosResult(k == 1 ? SosResult::Sent : SosResult::Failed, m.t);
     m.tick(400000); CHECK(m.io.sosSends == sends && m.io.prompts.size() == words + (k == 1 ? 1u : 0u));
     if (k == 1) CHECK(m.io.prompts.back() == Prompt::SosSentServer);
     m.press(false, true, 60, 200); CHECK(m.io.saidCount(Prompt::SosCancelled) == 1);   // nothing more to drop
   }
   // STOP during the quick tries changes nothing, as before
   {Sim m({}, true, false, from); m.tick(100); chord(m); m.rt.onSosResult(SosResult::Network, m.t); m.press(false, true, 60, 200);
    CHECK(m.rt.sosState() == SosState::WaitRetry && !m.io.said(Prompt::SosCancelled)); m.tick(21000); CHECK(m.io.sosSends == 2);}
   // a new call is a new event with its own quick tries; the old one is gone, also when the new countdown is cancelled
   {PocConfig mc; mc.micPresent = true; Sim m(mc, true, false, from); late(m, true); const uint32_t id = m.rt.sosId(); const unsigned sends = m.io.sosSends;
    chord(m); CHECK(m.rt.sosId() != id && !m.rt.sosLate() && m.io.sosSends == sends + 1 && m.rt.sosState() == SosState::Sending);
    m.rt.onSosResult(SosResult::Network, m.t); m.tick(21000); CHECK(m.io.sosSends == sends + 2);
    Sim q(mc, true, false, from); late(q, true); q.tick(61000); const uint8_t old = q.rt.sosRequest(); const unsigned tried = q.io.sosSends;
    chord(q); CHECK(q.io.sosSends == tried + 1); q.rt.onSosResult(SosResult::NotConfigured, q.t, old); CHECK(q.rt.sosState() == SosState::Sending);
    q.rt.onSosResult(SosResult::Sent, q.t); q.tick(3000);                              // the old try's time ended with it: the camera's runs
    q.tap(); q.tick(6000); CHECK(q.rt.readState() == ReadState::Idle && q.io.previews == 1);
    Sim v(mc, true, false, from); late(v, true); v.press(true, false, 1200, 100);
    v.rt.onAgentReply(ReadResult::Ok, "sos", false, v.t); v.tick(500); const unsigned before = v.io.sosSends; CHECK(v.rt.sosState() == SosState::Countdown && !v.rt.sosLate());
    v.press(false, true, 60, 200); CHECK(v.io.saidCount(Prompt::SosCancelled) == 1 && v.io.kept == 0); v.tick(300000); CHECK(v.io.sosSends == before);}
   // the server answers that it cannot help: said, and the end
   for (const SosResult r : {SosResult::NotConfigured, SosResult::RateLimited}) {
     Sim m({}, true, false, from); late(m, true); m.tick(61000); const unsigned sends = m.io.sosSends; m.rt.onSosResult(r, m.t); m.tick(300000);
     CHECK(m.io.prompts.back() == (r == SosResult::NotConfigured ? Prompt::SosNotConfigured : Prompt::SosRateLimited));
     CHECK(m.io.sosSends == sends && !m.rt.sosLate() && m.io.kept == 0);
   }
   // reads go on: a try that is due waits for the camera and the network, and goes out before the answer has ended
   {Sim m({}, true, false, from); late(m, true); m.tick(55000); const unsigned sends = m.io.sosSends; m.tap(); CHECK(m.rt.readState() == ReadState::Preview);
    m.tick(1000); m.rt.onPreview(120, m.t); m.tick(300); CHECK(m.rt.readState() == ReadState::Capturing); m.rt.onCaptureDone(true, m.t); m.tick(9000);
    CHECK(m.rt.readState() == ReadState::Uploading && m.io.sosSends == sends); m.rt.onAnswer(ReadResult::Ok, m.t); m.tick(50);
    CHECK(m.rt.readState() == ReadState::Playing && m.io.sosSends == sends + 1 && m.io.plays == 1);
    // READ while a try is on its way: the picture waits behind it, and its time runs only afterwards
    m.rt.onPlaybackDone(m.t); m.tap(); CHECK(m.rt.readState() == ReadState::Preview); m.tick(9000); CHECK(m.rt.readState() == ReadState::Preview);
    m.rt.onSosResult(SosResult::Failed, m.t); m.tick(1000); m.rt.onPreview(120, m.t); m.tick(300); CHECK(m.rt.readState() == ReadState::Capturing);}
   // a try that takes nearly its half minute: neither the read nor a question behind it is given up for it
   {Sim m({}, true, false, from); late(m, true); m.tick(61000); m.tap(); m.tick(28000); CHECK(m.rt.readState() == ReadState::Preview);
    m.rt.onSosResult(SosResult::Failed, m.t); m.tick(500); m.rt.onPreview(120, m.t); m.tick(300); m.rt.onCaptureDone(true, m.t); m.tick(9000);
    CHECK(m.rt.readState() == ReadState::Uploading && !m.io.said(Prompt::ReadTimeout)); m.rt.onAnswer(ReadResult::Ok, m.t); CHECK(m.rt.readState() == ReadState::Playing);
    m.rt.onPlaybackDone(m.t); m.tick(40000); m.rt.onSosResult(SosResult::Failed, m.t); m.tap(); const uint32_t asked = m.t;   // the next one waits as long as ever
    m.tick(500); m.rt.onPreview(120, m.t); m.tick(300); m.rt.onCaptureDone(true, m.t); while (m.rt.readState() == ReadState::Uploading) m.tick(100);
    CHECK(m.io.said(Prompt::ReadTimeout) && m.t - asked < 27000);
    PocConfig mc; mc.micPresent = true; Sim v(mc, true, false, from); late(v, true); v.tick(61000); v.press(true, false, 1200, 100);
    CHECK(v.rt.readState() == ReadState::AgentWait); v.tick(26000); v.rt.onSosResult(SosResult::Failed, v.t); v.tick(9000);
    CHECK(v.rt.readState() == ReadState::AgentWait && !v.io.said(Prompt::AgentFailed)); v.rt.onAgentReply(ReadResult::Ok, "", true, v.t);
    CHECK(v.rt.readState() == ReadState::AgentPlaying);}
   // the check of a new set-up and a try do not take the network from each other
   {Sim m({}, true, false, from); late(m, true); m.tick(50000);
    static agent::StoredSettings st; std::strcpy(st.url, "https://r.example.org"); std::strcpy(st.token, "0123456789abcdef0123456789abcdef");
    std::memset(st.ca, 'A', 200); st.ca[200] = 0; st.wifiCount = 1;
    const auto setup = [&] { m.rt.applySettings(st); m.rt.onSetupResult(agent::SetupCode::Ok, m.t); }; setup(); m.tick(100); CHECK(m.io.pings == 1);
    const unsigned sends = m.io.sosSends; m.tick(20000); CHECK(m.io.sosSends == sends); m.rt.onPingResult(link::Ping::Ok, m.t); m.tick(50); CHECK(m.io.sosSends == sends + 1);
    setup(); m.tick(5000); CHECK(m.io.pings == 1); m.rt.onSosResult(SosResult::Failed, m.t); m.tick(100); CHECK(m.io.pings == 2);}
   // a server that never said it knows the number would send every try on: the quick ones are all, as before
   {Sim m({}, true, false, from); m.s.sosIds = false; m.tick(100); chord(m);
    for (int i = 0; i < 1300; ++i) { if (m.rt.sosState() == SosState::Sending) m.rt.onSosResult(SosResult::Network, m.t); m.tick(100); }
    CHECK(!m.rt.sosLate() && m.io.sosSends == 4 && m.io.saidCount(Prompt::SosFailed) == 1 && m.io.kept == 0);
    Sim n({}, true, false, from); late(n, true); n.s.sosIds = false; const unsigned sends = n.io.sosSends;            // another server set up meanwhile
    n.tick(300000); CHECK(n.io.sosSends == sends); n.s.sosIds = true; n.tick(100); CHECK(n.io.sosSends == sends + 1);}
   // a network task that never comes back does not hold the read for ever
   {Sim m({}, true, false, from); late(m, true); m.tick(61000); m.tap(); const size_t words = m.io.prompts.size(); m.tick(34000);
    CHECK(m.rt.readState() == ReadState::Idle && m.io.prompts.size() > words && m.rt.sosLate());}
  }

  // ================= the slow tries and the phone =================
  {++cases; using protocol::BleCommand; using agent::SosResult; uint8_t p[4], seq = 100;
   auto phone = [&](Sim& m, BleCommand op) { protocol::packBleCommand(op, ++seq, p); return m.rt.onBleCommand(p, 4, m.t); };
   auto chord = [](Sim& m) { m.read = true; m.tick(100); m.stop = true; m.tick(3200); m.read = m.stop = false; m.tick(100); };
   auto quick = [](Sim& m) { for (int i = 0; i < 4; ++i) { if (m.rt.sosState() == SosState::Sending) m.rt.onSosResult(SosResult::Network, m.t); m.tick(21000); } };
   // its SMS went out: nothing more is sent, whenever the word comes
   Sim a; a.beats = true; a.tick(100); chord(a); a.tick(3000); CHECK(phone(a, BleCommand::SosSent)); quick(a);
   CHECK(!a.rt.sosLate() && a.io.kept == 0); const unsigned as = a.io.sosSends; a.tick(200000); CHECK(a.io.sosSends == as);
   Sim b; b.beats = true; b.tick(100); chord(b); quick(b); CHECK(b.rt.sosLate()); CHECK(phone(b, BleCommand::SosSent)); b.tick(100);
   CHECK(!b.rt.sosLate() && b.io.kept == 0 && b.io.saidCount(Prompt::SosSent) == 1);
   // it has the alarm and does not say what became of it: the server's tries go on, and end without a false "could not be sent"
   Sim c; c.beats = true; c.tick(100); chord(c); quick(c); CHECK(c.rt.sosLate() && c.io.saidCount(Prompt::SosSent) == 1 && !c.io.said(Prompt::SosFailed));
   c.tick(1900000); CHECK(!c.rt.sosLate() && c.io.sosSends > 20 && !c.io.said(Prompt::SosFailed) && c.io.kept == 0);
   // its SMS failed, before or during them: they go on, and this end is told
   Sim d; d.beats = true; d.tick(100); chord(d); d.tick(2000); CHECK(phone(d, BleCommand::SosFailed)); quick(d); CHECK(d.rt.sosLate() && d.io.saidCount(Prompt::SosFailed) == 1);
   d.tick(1900000); CHECK(!d.rt.sosLate() && d.io.saidCount(Prompt::SosFailed) == 2);
   Sim e; e.beats = true; e.tick(100); chord(e); quick(e); CHECK(phone(e, BleCommand::SosFailed)); CHECK(e.rt.sosLate() && e.io.saidCount(Prompt::SosFailed) == 1);
   e.tick(61000); e.rt.onSosResult(SosResult::Sent, e.t); CHECK(e.io.prompts.back() == Prompt::SosSentServer && !e.rt.sosLate());
   // the wearer calls the message off in the app: the quick tries end as always, no slow ones follow
   Sim f; f.beats = true; f.tick(100); chord(f); f.tick(3000); CHECK(phone(f, BleCommand::StopAll)); quick(f); CHECK(!f.rt.sosLate() && f.io.prompts.back() == Prompt::SosFailed);
   // "stop everything" in the app during the slow ones is the wearer's STOP; STOP (5) is not
   Sim g; g.beats = true; g.tick(100); chord(g); quick(g); CHECK(phone(g, BleCommand::Stop)); g.tick(100); CHECK(g.rt.sosLate());
   CHECK(phone(g, BleCommand::StopAll)); g.tick(100); CHECK(!g.rt.sosLate() && g.io.saidCount(Prompt::SosCancelled) == 1 && g.io.kept == 0);
   // a watch without a server has no address to try
   PocConfig nc; nc.provisioned = false; Sim h(nc, false, false); h.tick(100); chord(h); h.tick(130000); CHECK(h.io.said(Prompt::SosFailed) && !h.rt.sosLate() && h.io.kept == 0);}

  // ================= the slow tries beside the rest: live look, arm, position, restart =================
  {++cases; using agent::SosResult; using agent::LiveStatus;
   auto chord = [](Sim& m) { m.read = true; m.tick(100); m.stop = true; m.tick(3200); m.read = m.stop = false; m.tick(100); };
   auto late = [&](Sim& m) { m.tick(100); chord(m);
     for (int i = 0; i < 1300 && !m.rt.sosLate(); ++i) { if (m.rt.sosState() == SosState::Sending) m.rt.onSosResult(SosResult::Network, m.t); m.tick(100); } CHECK(m.rt.sosLate()); };
   // the live look asks for one picture after the other: a try gets its turn between two of them
   Sim m(mic, true, false); late(m); talk(m, 600); m.rt.onAgentReply(ReadResult::Ok, "live=look", false, m.t); m.tick(100); CHECK(m.rt.liveActive());
   const unsigned s0 = m.io.sosSends; unsigned frames = m.io.liveFrames, held = 0; uint32_t busy = 0;
   for (int i = 0; i < 9000; ++i) {
     m.tick(10);
     if (m.io.sosSends > s0 && !busy) { busy = m.t; held = m.io.liveFrames; }
     if (busy && m.t - busy == 5000) { CHECK(m.io.liveFrames == held); m.rt.onSosResult(SosResult::Failed, m.t); busy = 1; }
     if (m.rt.readState() == ReadState::LiveCapture && m.io.liveFrames != frames) { frames = m.io.liveFrames; m.rt.onLiveFrame(true, m.t); m.tick(300); m.rt.onLiveReply(ReadResult::Ok, LiveStatus::Quiet, false, 1000, nullptr, false, m.t); }
   }
   CHECK(m.io.sosSends > s0 && m.io.liveFrames > held + 3 && m.rt.liveActive() && m.rt.sosLate());
   // the arm's gesture stops an answer, never the call for help
   PocConfig ac = mic; ac.armControl = true; Sim a(ac, true, false); late(a); a.armDown(); a.s.audioBusy = true; const unsigned stops = a.io.count(BleEvent::Stopped);
   a.twist(); CHECK(a.io.count(BleEvent::Stopped) == stops + 1 && a.rt.sosLate() && !a.io.said(Prompt::SosCancelled));
   // a restart on purpose waits for a try that is on its way, not for the half hour: the record goes on after it
   Sim r({}, true, false); late(r); r.tick(5000); CHECK(r.rt.mayRestart(r.t)); r.tick(56000); CHECK(!r.rt.mayRestart(r.t));
   r.rt.onSosResult(SosResult::Failed, r.t); r.tick(3000); CHECK(r.rt.mayRestart(r.t) && r.io.kept != 0);}

  // ================= prompt table =================
  {++cases;for (uint8_t i = 1; i < uint8_t(Prompt::Count); ++i) CHECK(std::strlen(promptText(Prompt(i))) >= 3);
   CHECK(promptTone(Prompt::FallQuestion) == PromptTone::Alarm && promptTone(Prompt::Ready) == PromptTone::Ok);}

  // ================= one-armed control: the other hand holds the cane =================
  PocConfig arm = mic; arm.armControl = true;
  {++cases;Sim off(mic); off.armDown(); off.twist(); off.armShown(); off.twist(3000);   // off unless switched on
   CHECK(off.io.listens == 0 && off.io.previews == 0 && off.rt.readState() == ReadState::Idle);

   Sim m(arm); m.micLevel = 60; m.armDown(); m.twist();                          // arm down: listen, no key held
   CHECK(m.rt.readState() == ReadState::Listening && m.io.listens == 1);
   m.tick(500); m.micLevel = 1500; m.tick(900); m.micLevel = 60; m.tick(600);
   CHECK(m.rt.readState() == ReadState::Listening);                              // a short pause is not the end
   m.tick(800);
   CHECK(m.io.sent == 1 && m.io.dropped == 0 && m.rt.readState() == ReadState::AgentWait);
   m.rt.onAgentReply(ReadResult::Ok, "", true, m.t); m.tick(500);
   const unsigned stops0 = m.io.stops;
   CHECK(m.rt.readState() == ReadState::AgentPlaying);
   m.twist();                                                                    // speaking: silence, nothing else
   CHECK(m.rt.readState() == ReadState::Idle && m.io.stops > stops0);
   m.tick(3000); CHECK(m.io.listens == 1 && m.io.previews == 0);

   Sim n(arm); n.micLevel = 60; n.armDown(); const size_t said = n.io.prompts.size(); n.twist(); n.tick(5000);   // a false alarm: nothing leaves, nothing said
   CHECK(n.io.listens == 1 && n.io.sent == 0 && n.io.dropped == 1 && n.io.prompts.size() == said && n.rt.readState() == ReadState::Idle);}

  {++cases;Sim m(arm); m.armShown(); CHECK(m.io.previews == 0);                  // raising alone reads nothing
   m.twist(300); CHECK(m.io.previews == 0);
   m.tick(1500); CHECK(m.io.previews == 1 && m.rt.readState() == ReadState::Preview && m.io.listens == 0);
   Sim w(arm); w.armShown(); w.twist(300); w.gx = 80; w.tick(2500);              // the arm moves on: no photo
   CHECK(w.io.previews == 0 && w.rt.readState() == ReadState::Idle);}

  {++cases;   // never touches an alarm; not off the wrist; not in the menu
   Sim s1(arm); s1.micLevel = 60; s1.armDown(); s1.read = true; s1.tick(700); s1.micLevel = 1500; s1.tick(900); s1.read = false; s1.tick(30);
   s1.rt.onAgentReply(ReadResult::Ok, "sos", true, s1.t); s1.rt.onPlaybackDone(s1.t); s1.tick(300);
   CHECK(s1.io.said(Prompt::SosCountdown));
   s1.s.audioBusy = true; s1.twist(); s1.s.audioBusy = false;                    // even over its own countdown sentence
   CHECK(!s1.io.said(Prompt::SosCancelled));
   s1.tick(5000); CHECK(s1.io.sosSends == 1);
   PocConfig fc = arm; fc.fallMode = FallMode::On;
   Sim f(fc); f.armDown(); f.accelY = 250; f.tick(200); f.accelY = 3600; f.tick(40); f.accelY = -1000; f.tick(6000);
   CHECK(f.io.said(Prompt::FallQuestion)); f.twist();
   CHECK(!f.io.said(Prompt::FallCancelled) && f.io.count(BleEvent::FallCancelled) == 0 && f.io.listens == 0);
   Sim off(arm); off.s.wearSensor = true; off.s.wearFresh = true; off.s.wearIr = 0; off.armDown(); off.tick(8000);
   CHECK(!off.rt.worn()); off.twist(); CHECK(off.io.listens == 0);
   PocConfig nm = arm; nm.micPresent = false;
   Sim menu(nm); menu.armDown(); menu.read = true; menu.tick(1700); menu.read = false; menu.tick(100);
   CHECK(menu.rt.menuOpen()); menu.s.audioBusy = true; menu.twist(); CHECK(menu.rt.menuOpen());}

  {++cases;   // the keys keep their meaning while the arm's recording runs
   Sim k(arm); k.micLevel = 60; k.armDown(); k.twist(); k.press(false, true, 80, 100);
   CHECK(k.io.dropped == 1 && k.io.sent == 0 && k.rt.readState() == ReadState::Idle);
   Sim t(arm); t.micLevel = 1500; t.armDown(); t.twist(); t.tick(500); t.press(true, false, 120, 60);   // READ: "that was it"
   CHECK(t.io.sent == 1 && t.rt.readState() == ReadState::AgentWait);
   Sim h(arm); h.micLevel = 1500; h.armDown(); h.read = true; h.tick(700); h.twist(); h.read = false; h.tick(30);
   CHECK(h.io.sent == 1 && h.io.dropped == 0);                                   // READ held: the arm may move freely
   Sim c(arm); c.micLevel = 1500; c.armDown(); c.twist(); c.tick(800); c.twist();                       // turned again: never mind
   CHECK(c.io.dropped == 1 && c.io.sent == 0 && c.rt.readState() == ReadState::Idle);}

  {++cases;   // live look (street warnings): the gesture asks a question and never ends the loop
   Sim m(arm); m.micLevel = 60; m.armDown();
   startLive(m); CHECK(m.rt.liveActive());
   m.twist(); CHECK(m.rt.readState() == ReadState::Listening && m.rt.livePaused());
   const unsigned f0 = m.io.liveFrames;
   m.tick(6000);
   CHECK(m.io.sent == 1 && m.rt.liveActive() && !m.rt.livePaused() && m.io.liveFrames > f0 && !m.io.said(Prompt::LiveClosed));
   frame(m, LiveStatus::Quiet, false, 3000, "", false); m.tick(200);
   m.twist(); CHECK(m.rt.liveActive() && m.rt.readState() == ReadState::Listening);}

  // ================= "Rehber": the voice starts the question, no key and no gesture =================
  PocConfig wake = mic; wake.wakeWord = true;
  {++cases;Sim off(mic); off.rt.onWakeWord(off.t); off.tick(100);                // off unless switched on
   CHECK(off.io.listens == 0 && off.rt.readState() == ReadState::Idle);

   Sim m(wake); m.micLevel = 60; m.tick(100); m.rt.onWakeWord(m.t);
   CHECK(m.rt.readState() == ReadState::Listening && m.io.listens == 1);
   m.rt.onWakeWord(m.t); CHECK(m.io.listens == 1);                               // said twice: one question
   m.tick(500); m.micLevel = 1500; m.tick(900); m.micLevel = 60; m.tick(1400);
   CHECK(m.io.sent == 1 && m.io.dropped == 0 && m.rt.readState() == ReadState::AgentWait);

   Sim n(wake); n.micLevel = 60; n.tick(100); const size_t said = n.io.prompts.size(); n.rt.onWakeWord(n.t); n.tick(5000);   // a false wake
   CHECK(n.io.listens == 1 && n.io.sent == 0 && n.io.dropped == 1 && n.io.prompts.size() == said && n.rt.readState() == ReadState::Idle);

   // "Rehber, dur." in one breath: by the time the name is recognised the rest has been said. The recording starts with it.
   Sim q(wake); q.micLevel = 60; q.tick(100); q.io.afterWake.assign(30, 60); std::fill(q.io.afterWake.begin() + 4, q.io.afterWake.begin() + 20, uint16_t(1500));
   const unsigned tones = q.io.earcons; q.rt.onWakeWord(q.t);
   CHECK(q.rt.readState() == ReadState::Listening && q.io.earcons == tones); q.tick(1500);
   CHECK(q.io.sent == 1 && q.io.dropped == 0);  // no tone over someone who is still speaking
   Sim z(wake); z.micLevel = 60; z.tick(100); z.io.afterWake.assign(30, 60); z.rt.onWakeWord(z.t); z.tick(5000);
   CHECK(z.io.sent == 0 && z.io.dropped == 1);                                   // the name alone, then nothing

   Sim k(wake); k.micLevel = 60; k.read = true; k.tick(200); k.rt.onWakeWord(k.t); CHECK(k.io.listens == 0);   // a key is held
   Sim s1(wake); s1.micLevel = 60; s1.read = true; s1.tick(700); s1.micLevel = 1500; s1.tick(900); s1.read = false; s1.tick(30);
   s1.rt.onAgentReply(ReadResult::Ok, "sos", true, s1.t); s1.rt.onPlaybackDone(s1.t); s1.tick(300);
   CHECK(s1.io.said(Prompt::SosCountdown)); const unsigned l0 = s1.io.listens; s1.rt.onWakeWord(s1.t);
   CHECK(s1.io.listens == l0 && !s1.io.said(Prompt::SosCancelled)); s1.tick(5000); CHECK(s1.io.sosSends == 1);

   Sim v(wake); v.micLevel = 60; startLive(v); v.rt.onWakeWord(v.t);             // live look: asks, then goes on
   CHECK(v.rt.readState() == ReadState::Listening && v.rt.livePaused()); v.tick(6000); CHECK(v.rt.liveActive() && !v.rt.livePaused());}

  // ================= a restart (mode change, wireless update) waits for everything it would wipe without a word =================
  // What the sketch does in modeStep(): free = it would restart now.
  {++cases;PocConfig c = mic; c.fallMode = FallMode::On;
   auto hit = [](Sim& m) { m.accelZ = 250; m.tick(200); m.accelZ = 3600; m.tick(40); m.accelZ = 1000; };
   auto heldFor = [](Sim& m, uint32_t ms) { for (uint32_t e = 0; e < ms; e += 10) { m.tick(10); if (m.rt.mayRestart(m.t)) return false; } return true; };
   auto freeWithin = [](Sim& m, uint32_t ms) { for (uint32_t e = 0; e < ms; e += 10) { m.tick(10); if (m.rt.mayRestart(m.t)) return true; } return false; };
   Sim idle(c); CHECK(freeWithin(idle, 3000)); idle.tick(5000); CHECK(idle.rt.mayRestart(idle.t));
   // from the impact, through the stillness and the countdown, to the word that it was delivered
   Sim f(c); f.tick(5000); hit(f); CHECK(heldFor(f, 45000)); CHECK(f.io.sosSends == 1);
   f.rt.onSosResult(agent::SosResult::Sent, f.t); CHECK(freeWithin(f, 5000));
   Sim up(c); up.tick(5000); hit(up); up.tick(1500); CHECK(!up.rt.mayRestart(up.t));   // stood up and walked on: free again
   up.walking = true; CHECK(freeWithin(up, 90000)); CHECK(up.io.count(BleEvent::FallSuspected) == 0);
   // the chord from its first moment (three seconds), the send, the tries after it
   Sim k(c); k.tick(5000); k.read = true; k.tick(50); CHECK(heldFor(k, 50)); k.stop = true; CHECK(heldFor(k, 3200)); k.read = k.stop = false;
   CHECK(k.rt.sosState() == SosState::Sending); k.rt.onSosResult(agent::SosResult::Network, k.t);
   CHECK(k.rt.sosState() == SosState::WaitRetry && heldFor(k, 19000)); k.tick(2000);
   CHECK(k.io.sosSends == 2); k.rt.onSosResult(agent::SosResult::Sent, k.t); CHECK(freeWithin(k, 5000));
   // "Acil yardım mı istiyorsun?": the answer counts for 45 s; an ordinary answer holds nothing
   Sim q(c); q.tick(5000); talk(q, 600); q.rt.onAgentReply(ReadResult::Ok, "", true, q.t, true); q.tick(3000); q.rt.onPlaybackDone(q.t);
   CHECK(heldFor(q, 45000)); CHECK(freeWithin(q, 5000));
   talk(q, 600); q.rt.onAgentReply(ReadResult::Ok, "", true, q.t); q.tick(3000); q.rt.onPlaybackDone(q.t); CHECK(freeWithin(q, 3000));
   Sim y(c); y.tick(5000); talk(y, 600); y.rt.onAgentReply(ReadResult::Ok, "sos", true, y.t); y.tick(500); y.rt.onPlaybackDone(y.t);
   CHECK(heldFor(y, 8000)); CHECK(y.io.sosSends == 1);
   // the phone has the alarm and may still say that it reached nobody: the link stays, five minutes at most
   Sim p(c, false, true); p.beats = true; p.tick(5000); p.read = true; p.tick(100); p.stop = true; p.tick(3200); p.read = p.stop = false; p.tick(125000);
   CHECK(p.rt.sosState() == SosState::Idle && p.io.said(Prompt::SosSent)); CHECK(heldFor(p, 160000)); CHECK(freeWithin(p, 30000));}
  // a snoozed alarm and the reminders go over the restart
  {++cases;PocConfig c = mic; Sim m(c); m.s.clockValid = true; m.s.localMin = 29600000; m.tick(100);
   talk(m, 600); const uint32_t in2 = (m.s.localMin + 2) % 1440 + 1440 * 127;      // every day
   m.rt.onAgentReply(ReadResult::Ok, ("alarm=" + std::to_string(in2) + ",remind=3,remind=7").c_str(), false, m.t);
   CHECK(m.rt.alarmCount() == 1 && m.rt.reminderCount() == 2);
   m.s.localMin += 2; m.tick(300); CHECK(m.rt.alarmRinging()); m.tick(3000); CHECK(!m.rt.mayRestart(m.t));
   m.tap(); CHECK(!m.rt.alarmRinging() && m.rt.alarmPending()); m.tick(5000); CHECK(m.rt.mayRestart(m.t));
   m.rt.beforeRestart(m.t);
   PocConfig d = mic; d.alarms = m.io.alarms; d.keptReminders = m.io.note;
   Sim n(d); n.s.clockValid = true; n.s.localMin = m.s.localMin; n.tick(1000);
   CHECK(n.rt.reminderCount() == 2 && n.rt.alarmCount() == 1 && !n.rt.alarmRinging());
   n.s.localMin += 4; n.tick(1000); CHECK(!n.rt.alarmRinging());
   n.s.localMin += 1; n.tick(1000); CHECK(n.rt.alarmRinging());                    // five minutes, as promised
   n.press(false, true, 60, 200); CHECK(n.rt.alarmCount() == 1);                   // and it stays an alarm of every day
   n.tick(170000); CHECK(n.io.said(Prompt::ReminderDue) && n.rt.reminderCount() == 1);
   n.tick(20000); if (n.rt.readState() == ReadState::AgentWait) n.rt.onAgentReply(ReadResult::Network, "", false, n.t);
   n.tick(230000); CHECK(n.rt.reminderCount() == 0);
   Sim e(mic); e.tick(100); talk(e, 600); e.rt.onAgentReply(ReadResult::Ok, "sos", true, e.t); e.rt.eraseWearer(e.t); e.tick(6000);
   CHECK(e.io.sosSends == 1);}                                                     // a factory reset over an accepted call for help

  // ================= SOS_SENT / SOS_FAILED (23 / 24): what became of the phone's message =================
  {++cases; using protocol::BleCommand; uint8_t p[4], seq = 100;
   auto phone = [&](Sim& m, BleCommand op) { protocol::packBleCommand(op, ++seq, p); return m.rt.onBleCommand(p, 4, m.t); };
   auto chord = [](Sim& m) { m.read = true; m.tick(100); m.stop = true; m.tick(3200); m.read = m.stop = false; m.tick(100); };
   auto start = [&](Sim& m) { m.beats = true; m.tick(100); chord(m); };
   // no server: "sent to the phone", then the phone finds no contact or no SIM: heard and felt, once
   Sim a({}, false, true); start(a); a.tick(3000); CHECK(a.io.saidCount(Prompt::SosSent) == 1);
   a.tick(2000); a.resetDrive(); CHECK(phone(a, BleCommand::SosFailed)); a.tick(500);
   CHECK(a.io.saidCount(Prompt::SosFailed) == 1 && a.maxDrive > 0 && a.rt.sosState() == SosState::WaitRetry);   // nothing is cancelled
   CHECK(phone(a, BleCommand::SosFailed)); a.tick(150000);
   CHECK(a.io.saidCount(Prompt::SosFailed) == 1 && a.io.saidCount(Prompt::SosSent) == 1 && a.rt.sosState() == SosState::Idle);
   CHECK(!a.io.said(Prompt::SosRetrying));                                         // no promise after it that would end without a word
   // it is no proof of "sent to the phone" either
   Sim b({}, false, true); b.tick(100); chord(b); b.tick(400); CHECK(phone(b, BleCommand::SosFailed)); b.tick(150000);
   CHECK(b.io.saidCount(Prompt::SosFailed) == 1 && !b.io.said(Prompt::SosSent));
   // the server's tries go on, and when it takes the alarm after all that is said as today
   Sim d; start(d); d.rt.onSosResult(agent::SosResult::Network, d.t); CHECK(phone(d, BleCommand::SosFailed)); d.tick(21000);
   CHECK(d.io.sosSends == 2 && d.io.saidCount(Prompt::SosFailed) == 1); d.rt.onSosResult(agent::SosResult::Sent, d.t); d.tick(200);
   CHECK(d.io.saidCount(Prompt::SosSentServer) == 1 && d.rt.sosState() == SosState::Idle);
   Sim d2; start(d2); CHECK(phone(d2, BleCommand::SosFailed)); CHECK(d2.rt.sosState() == SosState::Sending);
   for (int i = 0; i < 4; ++i) { if (d2.rt.sosState() == SosState::Sending) d2.rt.onSosResult(agent::SosResult::Network, d2.t); d2.tick(21000); }
   CHECK(d2.io.sosSends == 4 && d2.rt.sosState() == SosState::Idle && d2.io.saidCount(Prompt::SosFailed) == 1);
   // the server already has it: the phone's failure changes nothing for the wearer
   Sim e; start(e); e.rt.onSosResult(agent::SosResult::Sent, e.t); e.tick(3000); const size_t words = e.io.prompts.size();
   e.resetDrive(); CHECK(phone(e, BleCommand::SosFailed)); e.tick(3000); CHECK(e.io.prompts.size() == words && e.maxDrive == 0);
   // 23: no word of its own; "sent to the phone" if that has not been said yet
   Sim g({}, false, true); start(g); g.tick(3000); const size_t w0 = g.io.prompts.size(); CHECK(phone(g, BleCommand::SosSent)); g.tick(100000);
   CHECK(g.io.prompts.size() == w0 && g.io.saidCount(Prompt::SosSent) == 1 && !g.io.said(Prompt::SosFailed));
   Sim g2({}, false, true); g2.tick(100); chord(g2); g2.tick(8000); CHECK(!g2.io.said(Prompt::SosSent));
   CHECK(phone(g2, BleCommand::SosSent)); g2.tick(150000); CHECK(g2.io.saidCount(Prompt::SosSent) == 1 && !g2.io.said(Prompt::SosFailed));
   Sim g3; start(g3); g3.rt.onSosResult(agent::SosResult::Sent, g3.t); CHECK(phone(g3, BleCommand::SosSent)); g3.tick(3000);
   CHECK(!g3.io.said(Prompt::SosSent));                                            // "yakınlarına gönderildi" says more
   Sim g4({}, false, true); start(g4); CHECK(phone(g4, BleCommand::SosFailed)); CHECK(phone(g4, BleCommand::SosSent)); g4.tick(1000);
   CHECK(g4.io.prompts.back() == Prompt::SosSent);                                 // a later try got through: "could not be sent" is not the last word
   // quiet: felt, not said
   PocConfig qc; qc.quiet = true; Sim h(qc, false, true); start(h); h.tick(5000); h.resetDrive(); CHECK(phone(h, BleCommand::SosFailed)); h.tick(500);
   CHECK(!h.io.said(Prompt::SosFailed) && h.maxDrive > 0);
   // no SOS, one older than five minutes, or no encrypted link: refused, no effect
   Sim i; i.beats = true; i.tick(5000); i.resetDrive(); const size_t w1 = i.io.prompts.size();
   for (const BleCommand op : {BleCommand::SosSent, BleCommand::SosFailed}) { CHECK(!phone(i, op)); CHECK((*i.io.last(BleEvent::Ack))[6] == 1); }
   i.tick(2000); CHECK(i.io.prompts.size() == w1 && i.maxDrive == 0);
   Sim o({}, false, true); start(o); o.tick(295000); CHECK(phone(o, BleCommand::SosFailed)); CHECK(o.io.saidCount(Prompt::SosFailed) == 1);
   PocConfig alone; alone.provisioned = false;                                     // no server: no slow tries, the alarm is over
   Sim o2(alone, false, true); start(o2); o2.tick(301000); CHECK(!phone(o2, BleCommand::SosFailed)); CHECK(!o2.io.said(Prompt::SosFailed));
   Sim o3({}, false, true); start(o3); o3.tick(301000); CHECK(o3.rt.sosLate()); CHECK(phone(o3, BleCommand::SosFailed)); CHECK(o3.io.saidCount(Prompt::SosFailed) == 1);
   Sim x({}, false, true); start(x); x.tick(3000); x.s.phoneConnected = false; x.tick(100);
   CHECK(!phone(x, BleCommand::SosFailed)); CHECK(!x.io.said(Prompt::SosFailed));
   // a fall is not called off by it, and the next alarm has its own answer
   PocConfig fc; fc.fallMode = FallMode::On; Sim j(fc, false, true); start(j); j.tick(1000);
   j.accelZ = 250; j.tick(200); j.accelZ = 3600; j.tick(40); j.accelZ = 1000; j.tick(8000); CHECK(j.rt.fall().state() == health::FallState::PreAlarm);
   CHECK(phone(j, BleCommand::SosFailed)); CHECK(j.rt.fall().state() == health::FallState::PreAlarm); j.tick(32000);
   CHECK(j.io.count(BleEvent::FallConfirmed) == 1); CHECK(phone(j, BleCommand::SosFailed)); CHECK(j.io.saidCount(Prompt::SosFailed) == 2);}

  // ================= the message is called off on the phone, or with the STOP key: "sent to the phone" is not the last word =================
  {++cases; using protocol::BleCommand; uint8_t p[4], seq = 100;
   auto phone = [&](Sim& m, BleCommand op) { protocol::packBleCommand(op, ++seq, p); return m.rt.onBleCommand(p, 4, m.t); };
   auto chord = [](Sim& m) { m.read = true; m.tick(100); m.stop = true; m.tick(3200); m.read = m.stop = false; m.tick(100); };
   // `over`: the server's path is over, the phone has it and that was said
   auto start = [&](Sim& m, bool over) { m.beats = true; m.tick(100); chord(m);
     m.rt.onSosResult(over ? agent::SosResult::RateLimited : agent::SosResult::Network, m.t); m.tick(3000);
     CHECK(m.io.prompts.back() == Prompt::SosSent && m.rt.sosState() == (over ? SosState::Idle : SosState::WaitRetry)); };
   Sim a; start(a, true); CHECK(phone(a, BleCommand::StopAll)); a.tick(200);
   CHECK(a.io.prompts.back() == Prompt::SosCancelled && a.io.count(BleEvent::Stopped) == 1);
   CHECK(phone(a, BleCommand::StopAll)); a.tick(60000); CHECK(a.io.saidCount(Prompt::SosCancelled) == 1);
   // the server still tries: its result is the last word, whatever it is
   Sim b; start(b, false); CHECK(phone(b, BleCommand::StopAll)); b.tick(200); CHECK(!b.io.said(Prompt::SosCancelled) && b.rt.sosState() == SosState::WaitRetry);
   for (int i = 0; i < 4; ++i) { if (b.rt.sosState() == SosState::Sending) b.rt.onSosResult(agent::SosResult::Network, b.t); b.tick(21000); }
   CHECK(b.io.sosSends == 4 && b.io.prompts.back() == Prompt::SosFailed && b.io.saidCount(Prompt::SosSent) == 1);
   Sim b2; start(b2, false); CHECK(phone(b2, BleCommand::StopAll)); b2.tick(21000); b2.rt.onSosResult(agent::SosResult::Sent, b2.t); b2.tick(100);
   CHECK(b2.io.prompts.back() == Prompt::SosSentServer && !b2.io.said(Prompt::SosCancelled));
   // cancelled before anything was said of the phone (the server has just refused)
   Sim b3; b3.tick(100); chord(b3); b3.rt.onSosResult(agent::SosResult::NotConfigured, b3.t); b3.tick(500); CHECK(b3.rt.sosState() == SosState::Phone);
   CHECK(phone(b3, BleCommand::StopAll)); b3.tick(20000);
   CHECK(b3.rt.sosState() == SosState::Idle && b3.io.prompts.back() == Prompt::SosCancelled && !b3.io.said(Prompt::SosSent) && b3.io.kept == 0);
   // a result is known, the server has it, 45 s are over, or the event never left: an ordinary "stop everything"
   for (int k = 0; k < 5; ++k) {
     Sim c; if (k == 3) c.io.accepts = false;
     if (k == 3) { c.beats = true; c.tick(100); chord(c); c.rt.onSosResult(agent::SosResult::RateLimited, c.t); c.tick(3000); }
     else if (k == 1) { c.beats = true; c.tick(100); chord(c); c.rt.onSosResult(agent::SosResult::Sent, c.t); c.tick(3000); }
     else start(c, true);
     if (k == 0) CHECK(phone(c, BleCommand::SosSent));
     if (k == 2) c.tick(43000);
     if (k == 4) CHECK(phone(c, BleCommand::SosFailed));
     CHECK(phone(c, BleCommand::StopAll)); c.tick(200); CHECK(!c.io.said(Prompt::SosCancelled) && c.io.count(BleEvent::Stopped) == 1);
   }
   Sim c5; c5.beats = true; c5.tick(100); chord(c5); CHECK(phone(c5, BleCommand::StopAll)); c5.rt.onSosResult(agent::SosResult::RateLimited, c5.t);
   c5.tick(3000); CHECK(!c5.io.said(Prompt::SosSent) && c5.io.prompts.back() == Prompt::SosRateLimited);            // called off at once
   CHECK(phone(c5, BleCommand::SosSent)); CHECK(c5.io.prompts.back() == Prompt::SosSent);                           // its message had left already
   PocConfig qc; qc.quiet = true; Sim d(qc); start(d, true); d.press(false, true, 60, 1500); d.resetDrive();
   CHECK(phone(d, BleCommand::StopAll)); d.tick(500); CHECK(!d.io.said(Prompt::SosCancelled) && d.maxDrive > 0);        // quiet: felt
   // the STOP key: the phone calls its message off and answers with 7. One word, and nothing is stopped a second time
   Sim e; start(e, true); e.press(false, true, 60, 200); const size_t w = e.io.prompts.size(); const unsigned stops = e.io.stops;
   CHECK(e.io.count(BleEvent::Stopped) == 1); e.tick(800); e.resetDrive(); CHECK(phone(e, BleCommand::StopAll)); e.tick(1000);
   CHECK(e.io.prompts.size() == w + 1 && e.io.prompts.back() == Prompt::SosCancelled);
   CHECK(e.io.count(BleEvent::Stopped) == 1 && e.io.stops == stops && e.maxDrive == 0);
   Sim e2; start(e2, false); e2.press(false, true, 60, 200); const size_t w2 = e2.io.prompts.size(); CHECK(phone(e2, BleCommand::StopAll)); e2.tick(500);
   CHECK(e2.io.prompts.size() == w2 && e2.io.count(BleEvent::Stopped) == 1 && e2.rt.sosState() == SosState::WaitRetry);
   // what began after the key goes on: a new call for help, also when that key had just ended another countdown
   PocConfig mc = mic; Sim f(mc); start(f, true); f.press(false, true, 60, 100); talk(f, 600);
   f.rt.onAgentReply(ReadResult::Ok, "sos", false, f.t); f.tick(50); CHECK(f.rt.sosState() == SosState::Countdown);
   CHECK(phone(f, BleCommand::StopAll)); f.tick(100); CHECK(f.rt.sosState() == SosState::Countdown && !f.io.said(Prompt::SosCancelled));
   CHECK(phone(f, BleCommand::StopAll)); f.tick(100); CHECK(f.rt.sosState() == SosState::Idle);                          // only one is an answer to the key
   Sim g(mc); start(g, true); talk(g, 600); g.rt.onAgentReply(ReadResult::Ok, "sos", false, g.t); g.tick(500);
   CHECK(g.rt.sosState() == SosState::Countdown); g.press(false, true, 60, 100); CHECK(g.io.saidCount(Prompt::SosCancelled) == 1);
   CHECK(phone(g, BleCommand::StopAll)); g.tick(500); CHECK(g.io.saidCount(Prompt::SosCancelled) == 1);
   // no alarm at the phone: 7 after the key stops as always
   Sim h(mc); h.beats = true; h.tick(100); h.press(false, true, 60, 200); const unsigned s0 = h.io.count(BleEvent::Stopped);
   CHECK(phone(h, BleCommand::StopAll)); h.tick(100); CHECK(h.io.count(BleEvent::Stopped) == s0 + 1 && !h.io.said(Prompt::SosCancelled));}

  // ================= two alarms: the phone's result and the server's answer belong to one of them =================
  {++cases; using protocol::BleCommand; uint8_t p[4], seq = 100;
   auto phone = [&](Sim& m, BleCommand op) { protocol::packBleCommand(op, ++seq, p); return m.rt.onBleCommand(p, 4, m.t); };
   auto chord = [](Sim& m) { m.read = true; m.tick(100); m.stop = true; m.tick(3200); m.read = m.stop = false; m.tick(20); };
   // the first left on the link, the second did not: 23 / 24 are not the second one's
   for (const BleCommand op : {BleCommand::SosSent, BleCommand::SosFailed}) {
     Sim a({}, false, true); a.tick(100); chord(a); a.tick(5000); a.s.phoneConnected = false; a.tick(5000); chord(a); a.tick(2000);
     a.s.phoneConnected = true; a.tick(100); const size_t w = a.io.prompts.size(); CHECK(!phone(a, op)); CHECK((*a.io.last(BleEvent::Ack))[6] == 1);
     a.tick(100); CHECK(a.io.prompts.size() == w); CHECK(!phone(a, BleCommand::SosSent)); a.tick(130000);
     CHECK(!a.io.said(Prompt::SosSent) && a.io.prompts.back() == Prompt::SosFailed);
   }
   // both left, the first has had no result yet: a "sent" may be the first one's. No good word on it, and a failure still counts
   Sim b({}, false, true); b.tick(100); chord(b); b.tick(9000); chord(b); b.tick(100); CHECK(phone(b, BleCommand::SosSent)); b.tick(8000);
   CHECK(!b.io.said(Prompt::SosSent)); CHECK(phone(b, BleCommand::SosFailed)); b.tick(100); CHECK(b.io.prompts.back() == Prompt::SosFailed);
   CHECK(phone(b, BleCommand::SosSent)); b.tick(100); CHECK(b.io.prompts.back() == Prompt::SosSent);
   // the first one had its result: the next is the second one's
   Sim c({}, false, true); c.tick(100); chord(c); c.tick(1000); CHECK(phone(c, BleCommand::SosSent)); CHECK(c.io.saidCount(Prompt::SosSent) == 1);
   c.tick(9000); chord(c); c.tick(1000); CHECK(phone(c, BleCommand::SosSent)); CHECK(c.io.saidCount(Prompt::SosSent) == 2);
   // begun again after a reset: what the phone did with the first one is not known either
   PocConfig k; k.keptSos = 1; Sim r(k, false, true); r.tick(6000); CHECK(r.io.count(BleEvent::SosTriggered) == 1); CHECK(phone(r, BleCommand::SosSent));
   CHECK(!r.io.said(Prompt::SosSent));
   // the server's late answer to the first is not the second one's, neither a good nor a bad one
   for (const agent::SosResult late : {agent::SosResult::Sent, agent::SosResult::RateLimited, agent::SosResult::Network}) {
     Sim s({}, true, false); s.tick(100); chord(s); const uint8_t one = s.rt.sosRequest(); s.tick(2000); chord(s); const uint8_t two = s.rt.sosRequest();
     CHECK(s.io.sosSends == 2 && one != two); s.rt.onSosResult(late, s.t, one); s.tick(100);
     CHECK(s.rt.sosState() == SosState::Sending && !s.io.said(Prompt::SosSentServer) && !s.io.said(Prompt::SosRateLimited) && s.io.kept != 0);
     s.rt.onSosResult(agent::SosResult::Sent, s.t, two); s.tick(100); CHECK(s.io.said(Prompt::SosSentServer) && s.rt.sosState() == SosState::Idle);
   }
   // within one call: a late "delivered" counts for every try, a late failure only for the last
   Sim u({}, true, false); u.tick(100); chord(u); const uint8_t t1 = u.rt.sosRequest(); u.tick(51000); const uint8_t t2 = u.rt.sosRequest();
   CHECK(u.io.sosSends == 2 && t1 != t2 && u.rt.sosState() == SosState::Sending); u.rt.onSosResult(agent::SosResult::RateLimited, u.t, t1);
   CHECK(u.rt.sosState() == SosState::Sending); u.rt.onSosResult(agent::SosResult::Sent, u.t, t1); CHECK(u.rt.sosState() == SosState::Idle && u.io.said(Prompt::SosSentServer));}

  // ================= what the exhibition brings: no server, a refused token, a silent camera, a sound part that does not answer =================
  {++cases;  // the reason first, then "again": a press more does not help against a token or a server that is off
   const struct { ReadResult r; bool wifi; Prompt why; uint8_t phone; } kFails[] = {
       {ReadResult::Network, true, Prompt::LinkUnreachable, 4}, {ReadResult::Denied, true, Prompt::LinkToken, 6}, {ReadResult::Http, true, Prompt::LinkServerError, 6}};
   for (const auto& f : kFails) for (bool quiet : {false, true}) {
     PocConfig c; c.quiet = quiet; Sim m(c); m.tick(100); m.tap(); m.rt.onPreview(150, m.t); m.tick(100); m.rt.onCaptureDone(true, m.t); m.tick(500); m.resetDrive();
     m.rt.onAnswer(f.r, m.t); m.tick(300);
     CHECK(m.rt.readState() == ReadState::Idle && m.maxDrive > 0 && m.io.said(f.why) == !quiet && m.io.said(Prompt::ReadFailed) == !quiet);
     CHECK((*m.io.last(BleEvent::CameraResult))[6] == f.phone);                    // the app knows no new code
     if (!quiet) CHECK(m.io.prompts[m.io.prompts.size() - 2] == f.why && m.io.prompts.back() == Prompt::ReadFailed);
   }
   Sim n; n.tick(100); n.tap(); n.rt.onPreview(150, n.t); n.tick(100); n.rt.onCaptureDone(true, n.t); n.s.wifiReady = false; n.tick(500);
   n.rt.onAnswer(ReadResult::Network, n.t); CHECK(n.io.said(Prompt::ReadNoLink) && !n.io.said(Prompt::LinkUnreachable));}   // Wi-Fi itself went away
  {++cases;  // the light check of a camera that gives no picture ends with the sound and the touch of a failure
   for (bool quiet : {false, true}) {
     PocConfig c; c.quiet = quiet; Sim m(c); m.tick(500); m.resetDrive(); const unsigned tones = m.io.earcons;
     uint8_t p[4]; protocol::packBleCommand(protocol::BleCommand::LightCheck, 5, p); CHECK(m.rt.onBleCommand(p, 4, m.t)); m.tick(20);
     CHECK(m.rt.readState() == ReadState::LightCheck); m.tick(3000);
     CHECK(m.rt.readState() == ReadState::Idle && m.maxDrive > 0 && m.io.said(Prompt::ReadFailed) == !quiet && (m.io.earcons > tones) == !quiet);
   }}
  {++cases;  // "finished" never comes (the sound part did not start, or its queue was full): READ works again by itself
   Sim m; m.tick(100); m.tap(); m.rt.onPreview(150, m.t); m.tick(100); m.rt.onCaptureDone(true, m.t); m.tick(500); m.rt.onAnswer(ReadResult::Ok, m.t);
   CHECK(m.rt.readState() == ReadState::Playing); m.s.audioBusy = true; m.tick(60000); CHECK(m.rt.readState() == ReadState::Playing);   // a long answer is not cut
   m.s.audioBusy = false; m.tick(3000); CHECK(m.rt.readState() == ReadState::Idle);
   const unsigned p0 = m.io.previews; m.tap(); CHECK(m.io.previews == p0 + 1);}
  {++cases;  // a deadline that passed does not come back when millis() is 2^31 further on (24.9 days)
   PocConfig c; c.micPresent = c.soundWatch = c.setupAtBoot = true; c.soundMask = 0xFFFF; Sim m(c); m.tick(1000); CHECK(m.rt.setupWindowOpen(m.t));
   m.rt.onSoundAlert(sensors::SoundAlert::GlassBreak, m.t); m.tick(20); CHECK(m.rt.glassOfferOpen(m.t));
   m.tick(310000); CHECK(!m.rt.setupWindowOpen(m.t) && !m.rt.glassOfferOpen(m.t));
   for (int i = 0; i < 4; ++i) {                 // 12.4 days a step, 49.7 in all
     m.t += 1u << 30; m.s.keyFresh = false; m.rt.step(m.t, m.s);
     CHECK(!m.rt.setupWindowOpen(m.t) && !m.rt.glassOfferOpen(m.t));
     m.tick(5000); const unsigned n0 = m.io.saidCount(Prompt::SoundKnock); m.rt.onSoundAlert(sensors::SoundAlert::DoorKnock, m.t); m.tick(3000);
     CHECK(m.io.saidCount(Prompt::SoundKnock) == n0 + 1);
   }}

  std::printf("poc_runtime_test: %u scenarios (%u chord tolerance cases), %u checks passed (wait ticks felt %u, urgent obstacle pulses %u)\n",
              cases, chordCases, checks, ticksWhileWaiting, obstaclePulses);
}
