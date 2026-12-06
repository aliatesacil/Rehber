// PoC runtime (firmware/poc/PocRuntime.h) on the host: READ+STOP chord on the one-pin ladder,
// GPS RMC time, ERM duty cap, and the whole device behaviour through a fake PocIo - read flow
// with staged waiting cues, low light, timeout and STOP, repeat/status/volume/SOS gestures, fall
// pre-alarm and cancel, obstacle haptic sonar and its priority against other cues, low battery,
// and the BLE v1 commands/events the Android app understands.
#include "../../firmware/poc/PocRuntime.h"
#include "../../firmware/poc/NmeaTime.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <initializer_list>
#include <vector>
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
  void motor(uint16_t d) override { drive = d; }
  void requestPreview() override { ++previews; }
  void requestCapture(const system::CapturePlan& p) override { ++captures; lastPlan = p; }
  void cancelRead() override { ++cancels; }
  void playAnswer(bool replay) override { replay ? ++replays : ++plays; }
  void stopAudio() override { ++stops; }
  void prompt(Prompt p) override { prompts.push_back(p); }
  void earcon(const system::EarconSpec&) override { ++earcons; }
  void setVolume(system::VolumeLevel v) override { volume = v; }
  void drumTo(float deg) override { drum.push_back(deg); }
  void drumStop() override { ++drumStops; }
  void bleEvent(const uint8_t p[8]) override {
    CHECK(protocol::isValidBleEventPacket(p, 8));
    events.emplace_back(p, p + 8);
  }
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
  uint16_t maxDrive = 0;
  unsigned drivenTicks = 0;
  explicit Sim(PocConfig c = {}, bool wifi = true, bool phone = true) {
    s.wifiReady = wifi; s.phoneConnected = phone; s.cellMv = 3900; s.clockValid = false;
    rt.begin(t, c);
  }
  void tick(uint32_t ms) {
    for (uint32_t e = 0; e < ms; e += 10) {
      t += 10;
      s.keyFresh = true;
      s.keyRaw = ladder.level(read, stop);
      s.imuFresh = (t % 20) == 0;
      s.axMg = 0; s.ayMg = 0;
      s.azMg = walking ? int16_t(1000 + 260 * std::sin(t * 2 * 3.14159265 * 1.8 / 1000.0)) : accelZ;
      s.gyroDps = walking ? 40.f : 2.f;
      s.tofFresh = tofMm > 0 && (t % 50) == 0;
      s.tof = sensors::TofSample{tofMm, tofStatus};
      s.cellFresh = (t % 1000) == 0;
      rt.step(t, s);
      if (io.drive > maxDrive) maxDrive = io.drive;
      drivenTicks += io.drive > 0;
    }
  }
  void resetDrive() { maxDrive = 0; drivenTicks = 0; }
  void press(bool r, bool st, uint32_t holdMs, uint32_t after = 0) { read = r; stop = st; tick(holdMs); read = stop = false; tick(after); }
  void tap(uint32_t after = 600) { press(true, false, 100, after); }
};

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

  // ================= GPS RMC time =================
  {++cases;NmeaUtc u{};
   const char a[] = "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6A";
   CHECK(parseRmc(a, sizeof a - 1, u) && u.hour == 12 && u.minute == 35 && u.second == 19 && u.day == 23 && u.month == 3);
   const char b[] = "$GNRMC,213000.00,A,3955.123,N,03250.456,E,0.1,,051226,,,A*64";
   CHECK(parseRmc(b, sizeof b - 1, u) && u.year == 2026 && u.month == 12 && u.day == 5);
   CHECK(unixSeconds(u) == 1796506200);
   uint8_t h = 99, m = 99; localHourMinute(u, h, m); CHECK(h == 0 && m == 30);   // 21:30 UTC = 00:30 in Turkey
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
   m.press(true, false, 1700, 100);
   CHECK(m.io.said(Prompt::BatteryGood) && m.io.said(Prompt::LinkWifi) && m.io.said(Prompt::ObstacleNoSensor) && m.rt.clockActive());
   m.tick(9000);
   m.press(false, true, 1700, 300);
   CHECK(m.io.volume == system::VolumeLevel::High);
   m.resetDrive();
   m.read = true; m.tick(100); m.stop = true; m.tick(3200); m.read = m.stop = false; m.tick(300);
   CHECK(m.io.count(BleEvent::SosTriggered) == 1 && m.io.said(Prompt::SosSent) && m.maxDrive >= 900);
   CHECK(m.io.volume == system::VolumeLevel::High);                                // the chord is not a STOP long press
   // STOP first, then READ: found by the step in the ladder level (STOP-only level learned above)
   m.stop = true; m.tick(200); m.read = true; m.tick(3200); m.read = m.stop = false; m.tick(300);
   CHECK(m.io.count(BleEvent::SosTriggered) == 2);
   Sim n({}, true, false); n.tick(100); n.read = true; n.tick(100); n.stop = true; n.tick(3200); n.read = n.stop = false; n.tick(100);
   CHECK(n.io.said(Prompt::SosNoPhone));}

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
   Sim off; off.tick(100); off.accelZ = 250; off.tick(200); off.accelZ = 3600; off.tick(40); off.accelZ = 1000; off.tick(6000);
   CHECK(off.io.count(BleEvent::FallSuspected) == 0);}                            // Standard profile: off unless asked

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

  // ================= prompt table =================
  {++cases;for (uint8_t i = 1; i < uint8_t(Prompt::Count); ++i) CHECK(std::strlen(promptText(Prompt(i))) > 3);
   CHECK(promptTone(Prompt::FallQuestion) == PromptTone::Alarm && promptTone(Prompt::Ready) == PromptTone::Ok);}

  std::printf("poc_runtime_test: %u scenarios (%u chord tolerance cases), %u checks passed (wait ticks felt %u, urgent obstacle pulses %u)\n",
              cases, chordCases, checks, ticksWhileWaiting, obstaclePulses);
}
