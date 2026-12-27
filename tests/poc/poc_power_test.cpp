// PoC runtime (firmware/poc/PocRuntime.h), 11 Dec 2026 additions, on the host with a fake PocIo:
//   wear      MAX30102 IR -> WearFitMonitor: off the wrist no fall alarm, no obstacle pulses, no non-urgent
//             vibration; no sensor / a lost sensor = always worn (today's behaviour)
//   comfort   case floor >= 40 degC (MAX30102, else MPU6050) or a hot processor: camera work refused, hysteresis;
//             no fresh case temperature: after long camera work a rest by the clock (26 Dec 2026), never no guard
//   battery   readings under load ignored, median, SOS survival mode at <= 10 % (what stays, what goes), USB
//   CPU       cpuMhz(): idle 2 min / off the wrist / survival -> 80, key or motion -> 240, sound watch keeps 240
//   trace     ReadTrace for the Deney B "ttfa:" line: key edge, capture, answer, playback, failures, STOP
//   haptics   PerceptionStaircase calibration with a simulated wearer, cancel, SOS chord, menu entry, stored value
//   dock      ChargeFeedback: felt and said, no fall alarm in it, alarms still ring; two-pin keys; reading light
//   IMU       MPU6050 / MPU-6500-family die temperature decode (ImuTemp.h)
#include "../../firmware/poc/PocRuntime.h"
#include "../../firmware/poc/ImuTemp.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
using namespace rehber;
using namespace rehber::poc;
using rehber::protocol::BleEvent;
static unsigned checks = 0, cases = 0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);assert(v);std::abort();}}while(0)

static int16_t ads(float volts) { float c = volts / 125e-6f; return int16_t(c > 32767 ? 32767 : c < 0 ? 0 : std::lround(c)); }
static int16_t ladder(bool read, bool stop) {
  if (!read && !stop) return ads(3.3f);
  const float r = read && stop ? 1.f / (1.f / 10000 + 1.f / 1000) : read ? 10000.f : 1000.f;
  return ads(3.3f * r / (r + 10000.f));
}

struct FakeIo : PocIo {
  uint16_t drive = 0;
  unsigned previews = 0, captures = 0, cancels = 0, plays = 0, listens = 0, sosSends = 0, saves = 0, earcons = 0;
  std::vector<Prompt> prompts;
  std::vector<std::vector<uint8_t>> events;
  std::vector<std::string> agentTexts;
  int soundWatch = -1;
  uint16_t led = 0;
  PocPrefs saved{};
  void motor(uint16_t d) override { drive = d; }
  void requestPreview() override { ++previews; }
  void requestCapture(const system::CapturePlan& p, UploadTarget) override { ++captures; led = p.ledPermille; }
  void cancelRead() override { ++cancels; }
  void playAnswer(bool) override { ++plays; }
  void stopAudio() override {}
  void prompt(Prompt p) override { prompts.push_back(p); }
  void earcon(const system::EarconSpec&) override { ++earcons; }
  void setVolume(system::VolumeLevel) override {}
  void drumTo(float) override {}
  void drumStop() override {}
  void bleEvent(const uint8_t p[8]) override { events.emplace_back(p, p + 8); }
  bool startListening() override { ++listens; return true; }
  void stopListening(bool) override {}
  void sendAgentText(const char* t) override { agentTexts.emplace_back(t); }
  void sendSos(agent::SosKind) override { ++sosSends; }
  void savePrefs(const PocPrefs& p) override { ++saves; saved = p; }
  void setSoundWatch(bool on) override { soundWatch = on; }
  bool said(Prompt p) const { for (Prompt q : prompts) if (q == p) return true; return false; }
  unsigned saidCount(Prompt p) const { unsigned n = 0; for (Prompt q : prompts) n += q == p; return n; }
  unsigned count(BleEvent e) const { unsigned n = 0; for (auto& v : events) n += v[1] == uint8_t(e); return n; }
  int lastResult(BleEvent e) const { for (size_t i = events.size(); i-- > 0;) if (events[i][1] == uint8_t(e)) return events[i][6]; return -1; }
};

struct Sim {
  FakeIo io;
  PocRuntime rt{io};
  PocSensors s;
  uint32_t t = 1000;
  bool read = false, stop = false, walking = false;
  int16_t accelZ = 1000;
  uint32_t ir = 0;               // 0 with wearSensor: an off-wrist reading
  uint16_t tofMm = 0;
  unsigned drivenTicks = 0;
  uint16_t maxDrive = 0;
  explicit Sim(PocConfig c = {}, bool wifi = true) {
    s.wifiReady = wifi; s.sosIds = true; s.cellMv = 3900; s.clockValid = false;
    c.fallMode = FallMode::On;   // the PoC build's default (Config.h REHBER_POC_FALL_MODE 1)
    rt.begin(t, c);
  }
  void tick(uint32_t ms) {
    for (uint32_t e = 0; e < ms; e += 10) {
      t += 10;
      s.keyFresh = true;
      s.keyRaw = ladder(read, stop);
      s.imuFresh = (t % 20) == 0;
      s.axMg = 0; s.ayMg = 0;
      s.azMg = walking ? int16_t(1000 + 260 * std::sin(t * 2 * 3.14159265 * 1.8 / 1000.0)) : accelZ;
      s.gyroDps = walking ? 40.f : 2.f;
      s.tofFresh = tofMm > 0 && (t % 50) == 0;
      s.tof = sensors::TofSample{tofMm, 0};
      s.cellFresh = (t % 1000) == 0;
      s.wearFresh = s.wearSensor && (t % 250) == 0;
      s.wearIr = ir;
      rt.step(t, s);
      drivenTicks += io.drive > 0;
      if (io.drive > maxDrive) maxDrive = io.drive;
    }
  }
  void press(bool r, bool st, uint32_t holdMs, uint32_t after = 0) { read = r; stop = st; tick(holdMs); read = stop = false; tick(after); }
  void tap(uint32_t after = 600) { press(true, false, 100, after); }
  // READ first, then STOP (the ladder reads "both" as STOP until a plain STOP press has taught its level)
  void chord(uint32_t holdMs = 3200, uint32_t after = 500) { read = true; tick(60); stop = true; tick(holdMs); read = stop = false; tick(after); }
  void fall() { accelZ = 250; tick(200); accelZ = 3600; tick(40); accelZ = 1000; tick(6000); }
  void resetDrive() { drivenTicks = 0; maxDrive = 0; }
};

constexpr uint32_t kOn = 131000;    // 0.50 of full scale: skin
constexpr uint32_t kOff = 2600;     // 0.01: air

int main() {
  // ================= wear =================
  {++cases;  // no sensor: always worn, falls detected as before
   Sim m; m.tick(500);
   CHECK(m.rt.worn() && m.rt.wearState() == health::WearState::Unknown);
   m.fall(); CHECK(m.io.count(BleEvent::FallSuspected) == 1 && m.io.said(Prompt::FallQuestion));}
  {++cases;  // sensor on the wrist: worn, falls detected
   Sim m; m.s.wearSensor = true; m.ir = kOn; m.tick(1000);
   CHECK(m.rt.worn() && m.rt.wearState() == health::WearState::OnWrist);
   m.fall(); CHECK(m.io.count(BleEvent::FallSuspected) == 1);}
  {++cases;  // off the wrist: no fall alarm, no obstacle pulses, no ordinary vibration; urgent cues still play
   PocConfig c; c.tofPresent = true;
   Sim m(c); m.s.wearSensor = true; m.ir = kOn; m.tick(1000);
   m.ir = kOff; m.tick(3000); CHECK(m.rt.worn());                         // 4 s debounce: not yet
   m.tick(1500); CHECK(!m.rt.worn() && m.rt.wearState() == health::WearState::OffWrist);
   m.fall(); CHECK(m.io.count(BleEvent::FallSuspected) == 0 && !m.io.said(Prompt::FallQuestion));
   m.resetDrive(); m.walking = true; m.tofMm = 600; m.tick(3000); m.walking = false; m.tofMm = 0;
   CHECK(m.drivenTicks == 0 && !m.rt.obstacleActive());                   // a band on a table near a wall is quiet
   m.resetDrive(); m.tap(1500);                                           // READ: the accepted tap is not felt...
   CHECK(m.io.previews == 1 && m.drivenTicks == 0);
   m.rt.onPreview(150, m.t); m.tick(50); m.rt.onCaptureDone(true, m.t); m.rt.onAnswer(ReadResult::Ok, m.t);
   m.rt.onPlaybackDone(m.t); m.tick(100);
   m.resetDrive(); m.chord();                                             // ...but the SOS chord's alarm is
   CHECK(m.io.sosSends == 1 && m.maxDrive >= 900);
   // back on the wrist (1.5 s debounce): falls are detected again
   Sim n; n.s.wearSensor = true; n.ir = kOff; n.tick(1000); CHECK(!n.rt.worn());   // Unknown -> off at once
   n.ir = kOn; n.tick(1000); CHECK(!n.rt.worn());
   n.tick(1000); CHECK(n.rt.worn());
   n.fall(); CHECK(n.io.count(BleEvent::FallSuspected) == 1);}
  {++cases;  // the sensor is lost (bursts fail): back to "always worn"
   Sim m; m.s.wearSensor = true; m.ir = kOff; m.tick(1000); CHECK(!m.rt.worn());
   m.s.wearSensor = false; m.tick(20); CHECK(m.rt.worn());
   m.fall(); CHECK(m.io.count(BleEvent::FallSuspected) == 1);}
  {++cases;  // a reading between the thresholds keeps the state (hysteresis), Unknown stays worn
   Sim m; m.s.wearSensor = true; m.ir = 23500; m.tick(3000);                // 0.09 of full scale
   CHECK(m.rt.worn() && m.rt.wearState() == health::WearState::Unknown);
   m.ir = kOn; m.tick(300); m.ir = 23500; m.tick(10000); CHECK(m.rt.worn() && m.rt.wearState() == health::WearState::OnWrist);}
  {++cases;  // a pre-alarm that has started keeps running when the band comes off (a fall can loosen it)
   Sim m; m.s.wearSensor = true; m.ir = kOn; m.tick(1000);
   m.fall(); CHECK(m.rt.fall().state() == health::FallState::PreAlarm);
   m.ir = kOff; m.tick(6000); CHECK(!m.rt.worn() && m.rt.fall().state() == health::FallState::PreAlarm);
   m.tick(25000); CHECK(m.io.count(BleEvent::FallConfirmed) == 1 && m.io.sosSends == 1);}

  // ================= comfort =================
  {++cases;  // a cool case, or a single read without any temperature: nothing is held back
   Sim m; m.tick(100); CHECK(!m.rt.cameraResting());
   m.tap(1000); CHECK(m.io.previews == 1 && !m.io.said(Prompt::Cooling) && !m.io.said(Prompt::CameraResting));}
  {++cases;  // hot: said once, camera work refused with the Thermal result, hysteresis, then back
   Sim m; m.s.skinTempC = 34.0f; m.tick(100); CHECK(!m.rt.cameraResting());
   m.s.skinTempC = 40.2f; m.tick(100); CHECK(m.rt.cameraResting() && m.io.saidCount(Prompt::Cooling) == 1);
   m.tick(5000); CHECK(m.io.saidCount(Prompt::Cooling) == 1);
   m.tap(1000); CHECK(m.io.previews == 0 && m.io.saidCount(Prompt::Cooling) == 2 &&
                      m.io.lastResult(BleEvent::CameraResult) == int(ReadResult::Thermal));
   CHECK(m.rt.readState() == ReadState::Idle);
   m.s.skinTempC = 39.6f; m.tick(500); CHECK(m.rt.cameraResting());       // inside the 0.6 degC hysteresis
   m.s.skinTempC = 39.3f; m.tick(100); CHECK(!m.rt.cameraResting() && m.io.said(Prompt::Cooled));
   m.tap(1000); CHECK(m.io.previews == 1);
   // quiet mode: no speech, the refusal is still felt
   PocConfig q; q.quiet = true; Sim w(q); w.s.skinTempC = 41.0f; w.tick(100); w.resetDrive(); w.tap(1500);
   CHECK(!w.io.said(Prompt::Cooling) && w.io.previews == 0 && w.drivenTicks > 0);}
  {++cases;  // no MAX30102 (the module watch, or a lost sensor): the MPU6050 at the same case floor takes its place
   Sim m; m.s.caseTempC = 34.0f; m.tick(100); CHECK(!m.rt.cameraResting());
   m.s.caseTempC = 40.2f; m.tick(100); CHECK(m.rt.cameraResting() && m.io.saidCount(Prompt::Cooling) == 1);
   m.tap(1000); CHECK(m.io.previews == 0);
   m.s.caseTempC = 39.3f; m.tick(100); CHECK(!m.rt.cameraResting() && m.io.said(Prompt::Cooled));
   // a fresh MAX30102 goes first: it is the one against the skin
   Sim n; n.s.caseTempC = 45.0f; n.s.skinTempC = 34.0f; n.tick(100); CHECK(!n.rt.cameraResting());
   n.s.skinTempC = NAN; n.tick(100); CHECK(n.rt.cameraResting());
   // a number no case can have is no reading
   Sim b; b.s.caseTempC = 140.0f; b.tick(100); CHECK(!b.rt.cameraResting());
   b.s.caseTempC = -60.0f; b.tick(100); CHECK(!b.rt.cameraResting());}
  {++cases;  // the reading is lost while the watch is hot: it does not become cool by that
   Sim m; m.s.caseTempC = 41.0f; m.tick(100); CHECK(m.rt.cameraResting());
   m.s.caseTempC = NAN; m.tick(1000); CHECK(m.rt.cameraResting() && !m.io.said(Prompt::Cooled));
   m.tap(1000); CHECK(m.io.previews == 0);
   m.tick(170000); CHECK(m.rt.cameraResting());                           // a whole rest by the clock ...
   m.tick(15000); CHECK(!m.rt.cameraResting());
   CHECK(m.io.said(Prompt::CameraRested) && !m.io.said(Prompt::Cooled));  // ... and nobody measured that it cooled
   m.tap(1000); CHECK(m.io.previews == 1);}
  {++cases;  // no temperature at all: three minutes of camera and network work, then three minutes of rest
   Sim m; m.s.netBusy = true; m.tick(178000); CHECK(!m.rt.cameraResting());
   m.tick(3000); CHECK(m.rt.cameraResting() && m.io.saidCount(Prompt::CameraResting) == 1);
   CHECK(!m.io.said(Prompt::Cooling));                                    // "it is warm" was not measured
   m.s.netBusy = false; m.tap(1000);
   CHECK(m.io.previews == 0 && m.io.saidCount(Prompt::CameraResting) == 2 &&
         m.io.lastResult(BleEvent::CameraResult) == int(ReadResult::Thermal));
   m.tick(170000); CHECK(m.rt.cameraResting());
   m.tick(12000); CHECK(!m.rt.cameraResting() && m.io.saidCount(Prompt::CameraRested) == 1);
   m.tap(1000); CHECK(m.io.previews == 1);
   // short reads with pauses never get there; pauses count half (the camera still streams between two reads)
   Sim n; for (int i = 0; i < 20; ++i) { n.s.netBusy = true; n.tick(8000); n.s.netBusy = false; n.tick(20000); }
   CHECK(!n.rt.cameraResting());
   Sim k; for (int i = 0; i < 5; ++i) { k.s.netBusy = true; k.tick(60000); k.s.netBusy = false; k.tick(20000); }
   CHECK(k.rt.cameraResting());                                           // 5 minutes of work, 20 s pauses
   // a fresh, cool case temperature: work alone is no reason
   Sim c; c.s.netBusy = true; for (int i = 0; i < 8; ++i) { c.s.caseTempC = 33.0f + i * 0.3f; c.tick(50000); } CHECK(!c.rt.cameraResting());
   c.s.caseTempC = NAN; c.tick(100); CHECK(c.rt.cameraResting());         // but it was counted: now it is
   // quiet mode: no sentence, the rest is the same
   PocConfig q; q.quiet = true; Sim w(q); w.s.netBusy = true; w.tick(182000);
   CHECK(w.rt.cameraResting() && !w.io.said(Prompt::CameraResting));}
  {++cases;  // ... and at the pace of the real loop too, a few milliseconds a turn (rounding must not swallow the half)
   for (uint32_t turn : {1u, 3u, 10u}) {
     Sim m; m.s.netBusy = true; m.tick(182000); m.s.netBusy = false; m.s.docked = true; m.tick(2000); const uint32_t t0 = m.t;
     m.s.keyFresh = m.s.imuFresh = false;
     while (m.rt.cameraResting() && m.t - t0 < 900000) { m.t += turn; m.rt.step(m.t, m.s); }
     CHECK(m.t - t0 > 340000 && m.t - t0 < 362000); }}
  {++cases;  // in the charging station the rest takes twice as long: the cell is warmed there
   Sim m; m.s.netBusy = true; m.tick(182000); CHECK(m.rt.cameraResting());
   m.s.netBusy = false; m.s.docked = true; m.tick(200000); CHECK(m.rt.cameraResting());
   m.tick(170000); CHECK(!m.rt.cameraResting());
   Sim h; h.s.docked = true; h.s.caseTempC = 41.0f; h.tick(5000);      // hot while it charges: the camera waits there too
   CHECK(h.rt.cameraResting()); h.tap(1000); CHECK(h.io.previews == 0);}
  {++cases;  // a rest that does not cool the case (a hot day, the sun, a sensor that reads high): the camera is not what heats
             // it, and a wearer who cannot see must not lose reading for ever. One short piece of work after every whole rest
   Sim m; m.s.caseTempC = 40.5f; m.tick(100); CHECK(m.rt.cameraResting() && m.io.saidCount(Prompt::Cooling) == 1);
   m.tick(170000); CHECK(m.rt.cameraResting()); m.tap(1000); CHECK(m.io.previews == 0);
   m.tick(12000); CHECK(!m.rt.cameraResting() && m.io.saidCount(Prompt::CameraRested) == 1 && !m.io.said(Prompt::Cooled));   // rested, not cooled
   m.tick(3 * 3600000); CHECK(!m.rt.cameraResting() && m.io.saidCount(Prompt::Cooling) == 2 && m.io.saidCount(Prompt::CameraRested) == 1);   // no chatter
   m.tap(1000); CHECK(m.io.previews == 1);
   m.s.netBusy = true; m.tick(25000); CHECK(m.rt.cameraResting()); m.s.netBusy = false;         // the short piece is used up
   m.tick(170000); CHECK(m.rt.cameraResting()); m.tick(12000); CHECK(!m.rt.cameraResting());
   m.s.caseTempC = 39.0f; m.tick(100); m.s.netBusy = true; m.tick(100000); CHECK(!m.rt.cameraResting());   // cool again: no limit left over
   // a camera that only waits streams and warms the case: in a warm case it is on during the read alone
   Sim w; w.tick(1000); CHECK(!w.rt.cameraOff());
   w.s.caseTempC = 40.5f; w.tick(100); CHECK(w.rt.cameraOff()); w.tick(185000); CHECK(!w.rt.cameraResting() && w.rt.cameraOff());
   w.tap(1000); CHECK(w.io.previews == 1 && w.rt.readState() != ReadState::Idle && !w.rt.cameraOff());
   w.press(false, true, 100, 300); CHECK(w.rt.readState() == ReadState::Idle && w.rt.cameraOff());
   w.s.caseTempC = 39.0f; w.tick(100); CHECK(!w.rt.cameraOff());
   // it goes on warming, or is far over: no work at all, however long it lasts
   Sim h; h.s.caseTempC = 41.4f; h.tick(100); h.tick(3600000); CHECK(h.rt.cameraResting()); h.tap(1000); CHECK(h.io.previews == 0);
   Sim g; g.s.caseTempC = 40.5f; g.tick(185000); CHECK(!g.rt.cameraResting());
   g.s.caseTempC = 41.2f; g.tick(100); CHECK(g.rt.cameraResting());
   // the processor is a guard of its own
   Sim k; k.s.caseTempC = 40.5f; k.s.chipTempC = 80.0f; k.tick(400000); CHECK(k.rt.cameraResting());}
  {++cases;  // in the station with nobody using it: no word about warm or cool; somebody who asks hears it, and the end of it
   Sim m; m.s.docked = true; m.tick(5000); m.s.caseTempC = 40.2f; m.tick(5000); CHECK(m.rt.cameraResting());
   m.s.caseTempC = 39.0f; m.tick(5000); CHECK(!m.rt.cameraResting());
   CHECK(!m.io.said(Prompt::Cooling) && !m.io.said(Prompt::Cooled) && !m.io.said(Prompt::CameraRested));
   m.s.caseTempC = 40.2f; m.tick(1000); m.tap(1000); CHECK(m.io.previews == 0 && m.io.saidCount(Prompt::Cooling) == 1);
   m.s.caseTempC = 39.0f; m.tick(1000); CHECK(m.io.saidCount(Prompt::Cooled) == 1);
   // warm on the arm, then put into the station for the night: it does not speak up when it has cooled
   Sim n; n.s.caseTempC = 40.2f; n.tick(1000); CHECK(n.io.said(Prompt::Cooling)); n.s.docked = true; n.tick(5000);
   n.s.caseTempC = 38.0f; n.tick(5000); CHECK(!n.rt.cameraResting() && !n.io.said(Prompt::Cooled));}
  {++cases;  // a reading that never moves by a single step through minutes of camera work is a stuck part, not a cool case
   Sim m; m.s.caseTempC = 36.5f; m.s.netBusy = true; m.tick(178000); CHECK(!m.rt.cameraResting());
   m.tick(3000); CHECK(m.rt.cameraResting() && m.io.said(Prompt::CameraResting) && !m.io.said(Prompt::Cooling));
   // a real one moves: one step of the MAX30102 (0.0625 degC) now and then is enough
   Sim r; r.s.netBusy = true; for (int i = 0; i < 12; ++i) { r.s.skinTempC = 36.5f + (i & 1) * 0.0625f; r.tick(100000); }
   CHECK(!r.rt.cameraResting());
   // at rest a real one may well stand still for hours: that says nothing
   Sim i; i.s.caseTempC = 24.0f; i.tick(6 * 3600000); i.s.netBusy = true; i.tick(100000); CHECK(!i.rt.cameraResting());
   // the skin sensor is stuck, the one beside it lives: that one is believed
   Sim b; b.s.skinTempC = 30.0f; b.s.netBusy = true;
   for (int j = 0; j < 40; ++j) { b.s.caseTempC = 36.0f + j * 0.05f; b.tick(5000); }
   CHECK(!b.rt.cameraResting()); b.s.caseTempC = 40.4f; b.tick(100); CHECK(b.rt.cameraResting() && b.io.said(Prompt::Cooling));}
  {++cases;  // the processor itself: hot over 70, back under 60, or under 70 after a whole rest
   Sim m; m.s.caseTempC = 33.0f; m.s.chipTempC = 69.0f; m.tick(100); CHECK(!m.rt.cameraResting());
   m.s.chipTempC = 71.0f; m.tick(100); CHECK(m.rt.cameraResting() && m.io.said(Prompt::Cooling));
   m.s.chipTempC = 62.0f; m.tick(100); CHECK(m.rt.cameraResting());
   m.s.chipTempC = 59.0f; m.tick(100); CHECK(!m.rt.cameraResting() && m.io.said(Prompt::Cooled));
   m.s.chipTempC = 71.0f; m.tick(100); m.s.chipTempC = 65.0f; m.tick(170000); CHECK(m.rt.cameraResting());
   m.tick(15000); CHECK(!m.rt.cameraResting());                           // a warm room must not keep it shut for ever
   m.s.chipTempC = 71.0f; m.tick(100); m.s.chipTempC = NAN; m.tick(5000); CHECK(m.rt.cameraResting());
   // it says nothing about the case: without a case temperature the clock still counts
   Sim n; n.s.chipTempC = 45.0f; n.s.netBusy = true; n.tick(182000); CHECK(n.rt.cameraResting());}
  {++cases;  // hot: falls, SOS and voice questions go on as always (alarms: alarm_clock_test)
   PocConfig c; c.micPresent = true; Sim m(c); m.s.caseTempC = 45.0f; m.s.chipTempC = 90.0f; m.tick(500);
   CHECK(m.rt.cameraResting());
   m.press(true, false, 900, 0); CHECK(m.io.listens == 1);
   m.press(false, true, 100, 1000);
   m.fall(); CHECK(m.io.count(BleEvent::FallSuspected) == 1 && m.io.said(Prompt::FallQuestion));
   m.press(false, true, 100, 300);
   m.chord(); CHECK(m.io.sosSends == 1);}

  // ================= battery =================
  {++cases;  // readings under a load and right after it do not count
   Sim m; m.tick(1500);
   m.s.cellMv = 3400; m.s.audioBusy = true; m.tick(10000);
   CHECK(m.io.count(BleEvent::LowBattery) == 0 && m.rt.cellRestMv() == 0);
   m.s.audioBusy = false; m.tick(1900);                                   // the cell recovers: still nothing
   CHECK(m.io.count(BleEvent::LowBattery) == 0);
   m.tick(4000); CHECK(m.io.count(BleEvent::LowBattery) == 1 && m.rt.lowBattery());
   // the network task (Wi-Fi TX) and the drum count as loads too
   Sim n; n.tick(1500); n.s.cellMv = 3400; n.s.netBusy = true; n.tick(6000); CHECK(n.rt.cellRestMv() == 0);
   n.s.netBusy = false; n.s.drumMoving = true; n.tick(6000); CHECK(n.rt.cellRestMv() == 0);}
  {++cases;  // median: one odd reading does not move the estimate
   Sim m; m.tick(4500); CHECK(m.rt.cellRestMv() == 3900 && m.rt.cellPercent() == 64);
   m.s.cellMv = 3500; m.tick(1000); m.s.cellMv = 3900; m.tick(2000);
   CHECK(m.rt.cellRestMv() == 3900 && !m.rt.survival());}
  {++cases;  // survival mode at <= 10 %
   PocConfig c; c.micPresent = true; c.soundWatch = true;
   Sim m(c); m.s.clockValid = true; m.s.hour24 = 10; m.s.minute = 20; m.tick(500);
   CHECK(m.io.soundWatch == 1);
   m.s.cellMv = 3650; m.tick(4000);                                       // ~7 %: three resting readings
   CHECK(m.rt.survival() && m.rt.cellPercent() <= 10 && m.io.saidCount(Prompt::SurvivalOn) == 1);
   CHECK(m.io.soundWatch == 0 && m.rt.prefs().soundWatch);                // off now, the stored choice kept
   CHECK(m.rt.cpuMhz() == 80);
   m.tick(20000); CHECK(m.io.saidCount(Prompt::SurvivalOn) == 1);         // announced once
   // camera read refused
   m.tap(1000); CHECK(m.io.previews == 0 && m.io.said(Prompt::SurvivalRefused) &&
                      m.io.lastResult(BleEvent::CameraResult) == int(ReadResult::Battery));
   CHECK(m.rt.cpuMhz() == 80);                                            // a key does not raise it here
   // the agent refused
   m.press(true, false, 900, 600); CHECK(m.io.listens == 0 && m.rt.readState() == ReadState::Idle);
   // the sound watch's alarms are not acted on
   m.rt.onSoundAlert(sensors::SoundAlert::SmokeAlarm, m.t); CHECK(!m.io.said(Prompt::SoundSmoke));
   // the haptic clock works (triple tap in profiles that have it; here through BLE)
   uint8_t p[4]; protocol::packBleCommand(protocol::BleCommand::HapticClock, 7, p);
   CHECK(m.rt.onBleCommand(p, 4, m.t) && m.rt.clockActive());
   m.tick(9000);
   // fall detection works, and the SOS chord sends
   m.fall(); CHECK(m.io.count(BleEvent::FallSuspected) == 1);
   m.press(false, true, 100, 300);                                        // STOP cancels the pre-alarm
   m.chord(); CHECK(m.io.sosSends == 1);
   // USB: out of the survival mode, the sound watch comes back
   m.s.cellMv = 0; m.tick(1100);
   CHECK(!m.rt.survival() && m.rt.usbPowered() && m.io.said(Prompt::SurvivalOff) && m.io.soundWatch == 1);}
  {++cases;  // no mic: the menu's questions, the light check, seeking and the floor scan are refused too
   Sim m; m.tick(500); m.s.cellMv = 3650; m.tick(4000); CHECK(m.rt.survival());
   m.press(true, false, 1600, 600); CHECK(m.rt.menuOpen());              // the menu itself is local
   m.tap(); m.press(true, false, 1600, 600);                              // "Son kullanma tarihi" -> agent text
   CHECK(m.io.agentTexts.empty() && m.io.saidCount(Prompt::SurvivalRefused) >= 1);
   uint8_t p[4]; protocol::packBleCommand(protocol::BleCommand::LightCheck, 9, p);
   CHECK(!m.rt.onBleCommand(p, 4, m.t) && m.io.previews == 0);
   // status says the battery is low
   m.io.prompts.clear(); m.press(true, false, 1600, 600); m.press(true, false, 1600, 600);   // menu, choose "Durum"
   CHECK(m.io.said(Prompt::BatteryLow));}
  {++cases;  // a full cell never enters it; 3.69 V is the 10 % line of the curve
   Sim m; m.tick(30000); CHECK(!m.rt.survival() && !m.io.said(Prompt::SurvivalOn));
   CHECK(cellPercent(3690) == 10 && cellPercent(3700) == 13 && cellPercent(4200) == 100 && cellPercent(3000) == 0);}

  // ================= CPU clock =================
  {++cases;
   Sim m; m.tick(1000); CHECK(m.rt.cpuMhz() == 240);
   m.tick(118000); CHECK(m.rt.cpuMhz() == 240);
   m.tick(2000); CHECK(m.rt.cpuMhz() == 80);                              // 2 min of nothing
   m.read = true; m.tick(40); CHECK(m.rt.cpuMhz() == 240);                // the key (after its 20 ms debounce)
   m.read = false; m.tick(1000); CHECK(m.rt.cpuMhz() == 240);             // a read is running now
   m.rt.onPreview(150, m.t); m.tick(50); m.rt.onCaptureDone(true, m.t); m.rt.onAnswer(ReadResult::Ok, m.t);
   m.rt.onPlaybackDone(m.t); m.tick(125000); CHECK(m.rt.cpuMhz() == 80);
   m.walking = true; m.tick(1500); CHECK(m.rt.cpuMhz() == 240);           // wrist motion
   m.walking = false; m.tick(1000);
   m.s.gzDps = 60; m.tick(100); CHECK(m.rt.cpuMhz() == 240); m.s.gzDps = 0;}
  {++cases;  // off the wrist and idle: slow at once; a key brings it back
   Sim m; m.s.wearSensor = true; m.ir = kOff; m.tick(3000); CHECK(!m.rt.worn() && m.rt.cpuMhz() == 80);
   m.stop = true; m.tick(40); CHECK(m.rt.cpuMhz() == 240); m.stop = false; m.tick(1000);}
  {++cases;  // the sound watch's classifier keeps the fast clock
   PocConfig c; c.micPresent = true; c.soundWatch = true; Sim m(c); m.tick(180000); CHECK(m.rt.cpuMhz() == 240);}

  // ================= read trace (Deney B) =================
  {++cases;
   Sim m; m.tick(500);
   ReadTrace tr; CHECK(!m.rt.takeReadTrace(tr));
   const uint32_t down = m.t + 10;
   m.tap(700);                                                            // READ edge, then the double-tap window
   CHECK(m.rt.readState() == ReadState::Preview);
   m.rt.onPreview(150, m.t); m.tick(30);
   const uint32_t cap = m.t; m.rt.onCaptureDone(true, m.t); m.tick(1500);
   const uint32_t ans = m.t; m.rt.onAnswer(ReadResult::Ok, m.t); m.tick(2000);
   CHECK(!m.rt.takeReadTrace(tr));                                        // still playing
   const uint32_t done = m.t; m.rt.onPlaybackDone(m.t);
   CHECK(m.rt.takeReadTrace(tr) && !m.rt.takeReadTrace(tr));
   CHECK(tr.fromKey && tr.pressMs >= down && tr.pressMs <= down + 40);   // the debounced edge (KeyChord, 20 ms)
   CHECK(tr.startMs > tr.pressMs && tr.startMs - tr.pressMs < 1000);
   CHECK(tr.captureMs == cap && tr.answerMs == ans && tr.doneMs == done && tr.result == ReadResult::Ok && !tr.dim);
   // dim scene, capture fails
   m.tick(500); m.tap(700); m.rt.onPreview(40, m.t); m.tick(3000);
   if (m.rt.readState() == ReadState::Capturing) m.rt.onCaptureDone(false, m.t);
   m.tick(100);
   CHECK(m.rt.takeReadTrace(tr) && tr.dim && tr.result == ReadResult::Camera && tr.answerMs == 0);
   // STOP during the upload
   m.tick(500); m.tap(700); m.rt.onPreview(150, m.t); m.tick(30); m.rt.onCaptureDone(true, m.t); m.tick(500);
   m.press(false, true, 100, 300);
   CHECK(m.rt.takeReadTrace(tr) && tr.result == ReadResult::Cancelled && tr.captureMs && !tr.answerMs);
   // a server failure
   m.tick(500); m.tap(700); m.rt.onPreview(150, m.t); m.tick(30); m.rt.onCaptureDone(true, m.t); m.tick(300);
   m.rt.onAnswer(ReadResult::Http, m.t);
   CHECK(m.rt.takeReadTrace(tr) && tr.result == ReadResult::Http && tr.answerMs);
   // repeat (2 x READ) plays the stored answer: no new trace
   m.tick(500); m.press(true, false, 80, 120); m.press(true, false, 80, 600); m.rt.onPlaybackDone(m.t);
   CHECK(!m.rt.takeReadTrace(tr));}
  {++cases;  // a read the agent asked for: no key edge, press = start
   PocConfig c; c.micPresent = true; Sim m(c); m.tick(500);
   m.press(true, false, 900, 0); m.tick(50);
   m.rt.onAgentReply(ReadResult::Ok, "read", false, m.t); m.tick(50);
   CHECK(m.rt.readState() == ReadState::Preview);
   m.rt.onPreview(150, m.t); m.tick(30); m.rt.onCaptureDone(true, m.t); m.rt.onAnswer(ReadResult::Ok, m.t);
   m.rt.onPlaybackDone(m.t);
   ReadTrace tr; CHECK(m.rt.takeReadTrace(tr) && !tr.fromKey && tr.pressMs == tr.startMs);}

  // ================= vibration calibration =================
  // A simulated wearer who feels every pulse at or above `feel` and answers with the keys.
  auto calibrate = [](Sim& m, uint16_t feel, std::vector<uint16_t>* levels = nullptr) {
    for (int guard = 0; guard < 200 && m.rt.calibrating(); ++guard) {
      uint16_t level = 0;
      for (int i = 0; i < 400 && level == 0 && m.rt.calibrating(); ++i) { m.tick(10); level = m.io.drive; }
      if (!level) break;
      if (levels) levels->push_back(level);
      while (m.io.drive) m.tick(10);
      if (level >= feel) m.tap(600); else m.press(false, true, 100, 400);
    }
  };
  {++cases;
   PocConfig c; c.calibrateAtBoot = true; Sim m(c);
   CHECK(m.rt.calibrating() && m.io.said(Prompt::CalibStart));
   m.tick(1000); CHECK(m.io.drive == 0);                                  // the instructions first
   std::vector<uint16_t> levels;
   calibrate(m, 350, &levels);
   CHECK(!m.rt.calibrating() && m.io.said(Prompt::CalibSaved) && !m.io.said(Prompt::CalibWeak));
   CHECK(levels.size() >= 8 && levels.size() <= 40 && levels[0] == 600);
   const uint16_t th = m.rt.hapticThreshold();
   CHECK(th >= 330 && th <= 370 && m.io.saved.hapticThresholdPermille == th && m.rt.prefs().hapticThresholdPermille == th);
   // applied: a normal tacton's weakest step is now at least 1.5 x the threshold
   m.resetDrive(); m.tap(1500); CHECK(m.maxDrive >= th * 3 / 2 - 1);
   // keys work normally again
   CHECK(m.io.previews == 1);}
  {++cases;  // a wearer who never feels it: the ceiling, "tighten the strap"
   PocConfig c; c.calibrateAtBoot = true; Sim m(c); calibrate(m, 2000);
   CHECK(!m.rt.calibrating() && m.io.said(Prompt::CalibWeak) && m.rt.hapticThreshold() == 1000);}
  {++cases;  // a long STOP cancels; nothing saved; the SOS chord always works
   PocConfig c; c.calibrateAtBoot = true; Sim m(c); m.tick(3000);
   m.press(false, true, 1600, 300); CHECK(!m.rt.calibrating() && m.io.said(Prompt::CalibCancelled) && m.io.saves == 0);
   Sim n(c); n.tick(3000); n.chord();
   CHECK(!n.rt.calibrating() && n.io.sosSends == 1);
   // no answer for 5 s counts as "not felt": the level goes up
   Sim w(c); std::vector<uint16_t> lv;
   for (int i = 0; i < 3 && w.rt.calibrating(); ++i) {
     uint16_t level = 0;
     for (int k = 0; k < 400 && !level; ++k) { w.tick(10); level = w.io.drive; }
     lv.push_back(level);
     w.tick(5500);
   }
   CHECK(lv.size() == 3 && lv[1] > lv[0] && lv[2] > lv[1]);
   // not in the survival mode
   PocConfig z; Sim y(z); y.tick(500); y.s.cellMv = 3650; y.tick(4000); CHECK(y.rt.survival());
   y.press(true, false, 1600, 600);                                       // menu
   for (uint8_t i = 0; i < kAgentMenuSize && kAgentMenu[y.rt.menuIndex()].local != MenuLocal::Calib; ++i) y.tap();
   y.press(true, false, 1600, 600); CHECK(!y.rt.calibrating());}
  {++cases;  // the menu entry starts it (no mic), and a stored value is applied at boot
   Sim m; m.tick(500); m.press(true, false, 1600, 600); CHECK(m.rt.menuOpen());
   for (uint8_t i = 0; i < kAgentMenuSize && kAgentMenu[m.rt.menuIndex()].local != MenuLocal::Calib; ++i) m.tap();
   CHECK(kAgentMenu[m.rt.menuIndex()].name == Prompt::MenuCalib);
   m.press(true, false, 1600, 600); CHECK(m.rt.calibrating() && !m.rt.menuOpen());
   PocConfig c; c.hapticThresholdPermille = 500; Sim s(c); CHECK(s.rt.hapticThreshold() == 500 && s.rt.prefs().hapticThresholdPermille == 500);
   Sim d; CHECK(d.rt.hapticThreshold() == 300 && d.rt.prefs().hapticThresholdPermille == 0);}

  // ================= IMU die temperature (ImuTemp.h) =================
  {++cases;
   CHECK(std::fabs(imuTempC(0, 0x68) - 36.53f) < 0.01f && std::fabs(imuTempC(-5620, 0x68) - 20.0f) < 0.05f);
   CHECK(std::fabs(imuTempC(0, 0x70) - 21.0f) < 0.01f && std::fabs(imuTempC(3339, 0x71) - 31.0f) < 0.05f);
   CHECK(imuIs6500Family(0x73) && !imuIs6500Family(0x68) && !imuIs6500Family(0x98) && !imuIs6500Family(0x72));
   CHECK(imuTempC(32767, 0x68) < 140.0f && imuTempC(-32768, 0x68) > -60.0f);
   CHECK(std::fabs(imuTempC(-521, 0x68) - 35.0f) < 0.01f);               // the data sheet's own point: -521 LSB at 35 degC
   CHECK(imuTempKnown(0x68) && imuTempKnown(0x70) && !imuTempKnown(0x98) && !imuTempKnown(0x72) && !imuTempKnown(0));
   const uint8_t dead[14] = {}; uint8_t alive[14] = {}; alive[4] = 0x10;   // reset by a supply dip / 1 g on Z
   CHECK(imuAsleep(dead, 14) && !imuAsleep(alive, 14));}
  {++cases;  // the measuring range the chip really has, from its own registers (GYRO_CONFIG 0x1B, ACCEL_CONFIG 0x1C)
   CHECK(accelLsbPerG(0x00) == 16384 && accelLsbPerG(0x08) == 8192 && accelLsbPerG(kAccelConfig) == 4096 && accelLsbPerG(0x18) == 2048);
   CHECK(accelRangeG(kAccelConfig) == 8 && accelRangeG(0) == 2 && accelRangeG(0xE0 | 0x18) == 16);      // self-test bits are not the range
   CHECK(accelMg(4096, kAccelConfig) == 1000 && accelMg(16384, 0x00) == 1000 && accelMg(-32768, 0x18) == -16000);
   CHECK(std::fabs(gyroLsbPerDps(0x00) - 131.0f) < 0.01f && std::fabs(gyroLsbPerDps(kGyroConfig) - 65.5f) < 0.01f);
   // an MPU-6500 after a supply dip: awake again by itself, at +/-2 g. Lying still would read 4 g, and no fall would ever start
   const uint8_t ours[2] = {kGyroConfig, kAccelConfig}, reset[2] = {0, 0}, test[2] = {uint8_t(kGyroConfig | 0xE0), kAccelConfig};
   CHECK(sameRange(ours, ours) && !sameRange(reset, ours) && sameRange(test, ours));}

  // ================= charging dock (module watch, ChargeFeedback.h) =================
  {++cases;  // placed: felt and said; in the dock no fall alarm; lifted: said, falls again
   PocConfig c; c.armControl = true;
   Sim m(c); m.tick(500); CHECK(m.rt.worn() && !m.rt.docked());
   m.resetDrive(); m.s.docked = true; m.tick(100); CHECK(!m.rt.docked() && !m.io.said(Prompt::ChargeStarted));   // contacts settle
   m.tick(1500); CHECK(m.rt.docked() && !m.rt.worn() && m.rt.usbPowered());
   CHECK(m.io.saidCount(Prompt::ChargeStarted) == 1 && m.drivenTicks > 20);   // felt by the hand that put it there
   m.fall(); CHECK(m.io.count(BleEvent::FallSuspected) == 0);
   m.resetDrive(); m.s.docked = false; m.tick(300); CHECK(!m.rt.docked() && m.rt.worn() && !m.rt.usbPowered());
   m.tick(700); CHECK(m.drivenTicks > 0);       // felt as well: until 26 Dec 2026 "not on the wrist" held it back
   CHECK(m.io.saidCount(Prompt::ChargeRemoved) == 1 && m.io.saidCount(Prompt::ChargePoor) == 0);
   m.fall(); CHECK(m.io.count(BleEvent::FallSuspected) == 1);}
  {++cases;  // lost within 2 s: says what to do; quiet mode only vibrates
   Sim m; m.tick(500); m.s.docked = true; m.tick(400); m.s.docked = false; m.tick(400);
   CHECK(m.io.saidCount(Prompt::ChargePoor) == 1 && m.io.saidCount(Prompt::ChargeRemoved) == 0);
   PocConfig q; q.quiet = true; Sim n(q); n.tick(500); n.resetDrive(); n.s.docked = true; n.tick(1500);
   CHECK(!n.io.said(Prompt::ChargeStarted) && n.drivenTicks > 20);
   n.tick(3000); n.resetDrive(); n.s.docked = false; n.tick(1000); CHECK(n.io.prompts.empty() || !n.io.said(Prompt::ChargeRemoved)); CHECK(n.drivenTicks > 0);}
  {++cases;  // only the station's own events: what else would vibrate in it stays still, and a night adds no sound
   uint8_t cue[4]; protocol::packBleCommand(protocol::BleCommand::Left, 7, cue);
   Sim a; a.tick(500); a.resetDrive(); a.rt.onBleCommand(cue, 4, a.t); a.tick(1000); CHECK(a.drivenTicks > 0);   // on the wrist
   Sim m; m.s.clockValid = true; m.s.localMin = 1000 * 1440 + 23 * 60; m.tick(500); m.io.prompts.clear(); m.s.docked = true; m.tick(4000);
   CHECK(m.io.prompts.size() == 1 && m.io.said(Prompt::ChargeStarted));
   m.resetDrive(); m.rt.onBleCommand(cue, 4, m.t); m.tick(1000); CHECK(m.drivenTicks == 0);}
  {++cases;  // switched on in the dock: silent, not worn; charging voltage is not a charge estimate; ends survival mode
   Sim m; m.s.docked = true; m.tick(4000);
   CHECK(m.rt.docked() && !m.rt.worn() && !m.io.said(Prompt::ChargeStarted) && m.rt.cellPercent() < 0);
   Sim n; n.s.cellMv = 3650; n.tick(6000); CHECK(n.rt.survival());
   n.s.docked = true; n.s.cellMv = 3800; n.tick(1500); CHECK(!n.rt.survival() && !n.rt.lowBattery());}
  {++cases;  // an alarm still rings in the dock: that is where the watch is at night
   PocConfig c; c.alarms.slot[0].spec = 420 + 1440 * 127;   // every day at 07:00
   Sim m(c); m.s.docked = true; m.s.clockValid = true; m.s.localMin = 1000 * 1440 + 419; m.tick(500);
   m.resetDrive(); m.s.localMin += 1; m.tick(1500);
   CHECK(m.rt.alarmRinging() && m.io.said(Prompt::AlarmRinging) && m.maxDrive >= 500);}

  // ================= two keys on two pins (module watch) =================
  {++cases;
   KeyPairDebounce d; uint32_t t = 0;
   for (int i = 0; i < 10; ++i, t += 5) CHECK(!d.sample({i % 2 == 0, false}, t).read);   // bounce
   for (int i = 0; i < 5; ++i, t += 5) d.sample({true, false}, t);
   CHECK(d.state().read && !d.state().stop);
   for (int i = 0; i < 5; ++i, t += 5) d.sample({true, true}, t);
   CHECK(d.state().read && d.state().stop);
   for (int i = 0; i < 5; ++i, t += 5) d.sample({false, true}, t);
   CHECK(!d.state().read && d.state().stop);}
  {++cases;  // the runtime takes them instead of the ladder, chord included
   Sim m; m.s.keysDirect = true; m.tick(300); m.s.keys = {true, false}; m.tick(100); m.s.keys = {}; m.tick(600);
   CHECK(m.io.previews == 1);
   Sim n; n.s.keysDirect = true; n.tick(300); n.s.keys = {true, true}; n.tick(3300); n.s.keys = {}; n.tick(300);
   CHECK(n.io.sosSends == 1);}

  // ================= reading light (module watch) =================
  {++cases;  // dark room: with a light the shot is taken, after the arm is still; without one it asks for light
   PocConfig c; c.hasCaptureLed = true;
   Sim m(c); m.tick(500); m.tap(); CHECK(m.io.previews == 1); m.rt.onPreview(10, m.t); m.tick(20);
   CHECK(m.io.captures == 0 && m.rt.readState() == ReadState::WaitStill); m.tick(400);
   CHECK(m.io.captures == 1 && m.io.led == 600 && !m.io.said(Prompt::AskForLight));
   Sim n; n.tick(500); n.tap(); n.rt.onPreview(10, n.t); n.tick(400);
   CHECK(n.io.captures == 0 && n.io.said(Prompt::AskForLight));}

  {++cases;  // survival mode: slow, but not while the alarm is on its way (the TLS handshake is all arithmetic)
   Sim m; m.tick(500); m.s.cellMv = 3650; m.tick(4000); CHECK(m.rt.survival() && m.rt.cpuMhz() == 80);
   m.chord(); CHECK(m.io.sosSends == 1 && m.rt.sosState() == SosState::Sending && m.rt.cpuMhz() == 240);
   m.rt.onSosResult(agent::SosResult::Sent, m.t); m.tick(20); CHECK(m.rt.survival() && m.rt.cpuMhz() == 80);}

  {++cases;  // ... and in its slow phase: 240 MHz only while a try is on its way, switched up at most once a minute
   Sim m; m.tick(500); m.s.cellMv = 3650; m.tick(4000); CHECK(m.rt.survival()); m.chord();
   for (int i = 0; i < 1300 && !m.rt.sosLate(); ++i) { if (m.rt.sosState() == SosState::Sending) m.rt.onSosResult(agent::SosResult::Network, m.t); m.tick(100); }
   m.tick(20); CHECK(m.rt.sosLate() && m.rt.survival() && m.rt.cpuMhz() == 80);
   uint32_t fast = 0, ups = 0, upAt = 0, seen = m.io.sosSends, answer = 0, begin = m.t; uint16_t was = 80; const unsigned words = unsigned(m.io.prompts.size());
   while (m.rt.sosLate() && m.t - begin < 2000000) {
     m.tick(10); const uint16_t now = m.rt.cpuMhz();
     if (now > was) { ++ups; CHECK(!upAt || m.t - upAt >= 59000); upAt = m.t; }
     fast += now > 80 ? 10 : 0; was = now;
     if (m.io.sosSends != seen) { seen = m.io.sosSends; answer = m.t + 1500; CHECK(now == 240); }
     if (answer && m.t >= answer) { answer = 0; m.rt.onSosResult(agent::SosResult::Network, m.t); }
   }
   CHECK(!m.rt.sosLate() && ups >= 28 && ups <= 30 && fast < 31u * 1600u && m.io.saidCount(Prompt::SosFailed) == 2);
   CHECK(m.io.prompts.size() - words == 1 + (m.io.saidCount(Prompt::BatteryLowWarn) ? m.io.saidCount(Prompt::BatteryLowWarn) - 1 : 0));
   // no Wi-Fi: nothing to send, so the clock stays where it is
   Sim n({}, false); n.tick(500); n.s.cellMv = 3650; n.tick(4000); n.chord(); n.tick(130000); CHECK(n.rt.sosLate());
   for (int i = 0; i < 60000; ++i) { n.tick(10); CHECK(n.rt.cpuMhz() == 80); } CHECK(n.io.sosSends == 0);}

  // every new prompt has words (the clip pack is generated from them)
  {++cases; for (uint8_t i = uint8_t(Prompt::SurvivalOn); i < uint8_t(Prompt::Count); ++i) CHECK(std::strlen(promptText(Prompt(i))) >= 3);}

  std::printf("poc_power_test: %u scenarios, %u checks passed\n", cases, checks);
  return 0;
}
