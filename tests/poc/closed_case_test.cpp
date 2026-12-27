// The closed case of the module watch (PocRuntime.h closedCase(), RestSleep.h), on the host. The heat calculation
// (hardware/v13-modullu/isi-sonuc.json) says that the wrist side reaches 40 degC while the case sensor still reads 33-36: the
// processor's own sensor ends continuous camera work at 50 and lets no read start from 46; falls, SOS and alarms go on. The camera is
// on only while something needs it, and the watch sleeps in the charging station as well. Nothing was measured.
#include "../../firmware/poc/PocRuntime.h"
#include "../../firmware/poc/RestSleep.h"
#include "../../firmware/poc/ExposureSettle.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace rehber;
using namespace rehber::poc;
using rehber::protocol::BleEvent;
static unsigned checks = 0, cases = 0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);std::abort();}}while(0)

struct Io : PocIo {
  std::vector<Prompt> prompts;
  std::vector<uint8_t> events;
  unsigned previews = 0, captures = 0, sos = 0, listens = 0, scans = 0;
  void motor(uint16_t) override {}
  void requestPreview() override { ++previews; }
  void requestCapture(const system::CapturePlan&, UploadTarget) override { ++captures; }
  void cancelRead() override {}
  void playAnswer(bool) override {}
  void stopAudio() override {}
  void prompt(Prompt p) override { prompts.push_back(p); }
  void earcon(const system::EarconSpec&) override {}
  void setVolume(system::VolumeLevel) override {}
  void drumTo(float) override {}
  void drumStop() override {}
  void bleEvent(const uint8_t p[8]) override { events.push_back(p[1]); }
  bool startListening() override { ++listens; return true; }
  void stopListening(bool) override {}
  void sendSos(agent::SosKind) override { ++sos; }
  void sendAgentText(const char*) override {}
  void setSoundWatch(bool) override {}
  void savePrefs(const PocPrefs&) override {}
  void sendGlassScan(uint8_t, const char*, const char*) override { ++scans; }
  unsigned said(Prompt p) const { unsigned n = 0; for (Prompt q : prompts) n += q == p; return n; }
  unsigned count(BleEvent e) const { unsigned n = 0; for (uint8_t v : events) n += v == uint8_t(e); return n; }
};

// The watch as the sketch runs it: awake in steps of 10 ms, asleep one step per slice; the camera and Wi-Fi as it switches them.
struct Watch {
  Io io;
  PocRuntime rt{io};
  RestSleep rest;
  PocSensors s;
  uint32_t t = 1000, lastImu = 0, lastCell = 0, wifiAt = 0, sleptMs = 0, fallAt = 0;
  bool wifi = true, turning = false, camera = true, read = false, stop = false;
  RestPhase was = RestPhase::Awake;
  static PocConfig module(bool closed = true) {   // false: every other board
    PocConfig c; if (closed) closedCase(c); c.chargeWatch = closed; c.micPresent = true; c.provisioned = true; c.wifiCount = 1; c.fallMode = FallMode::On; return c;
  }
  explicit Watch(PocConfig c = module()) { s.cellMv = 3900; s.caseTempC = 34.0f; s.chipTempC = 40.0f; rt.begin(t, c); run(200); }
  int16_t az() const {
    if (!fallAt || t < fallAt) return 1000;
    const uint32_t e = t - fallAt;
    return e < 320 ? 150 : e < 380 ? 3600 : 1010;
  }
  void step() {
    s.keyFresh = s.keysDirect = true;
    s.keys = {read, stop};
    s.imuFresh = t - lastImu >= 20;
    if (s.imuFresh) lastImu = t;
    s.azMg = az();
    s.gxDps = s.gyroDps = turning ? 60.f : 1.f;
    s.cellFresh = t - lastCell >= 1000;
    if (s.cellFresh) lastCell = t;
    s.wifiReady = wifi;
    s.wifiJoining = !wifi && (rest.phase() != RestPhase::Awake || rest.joining(t));
    rt.step(t, s);
    const RestPhase p = rest.step(t, rt.quietMs(t), rt.restAllowed(), rt.minutesToAlarm(), false, rt.idleMs());
    if (p != was) {
      if (p == RestPhase::Rest) wifi = false;
      else if (was == RestPhase::Rest) wifiAt = t + 2500;
      was = p;
    }
    if (rest.radio() && !wifi && t >= wifiAt) wifi = true;
    if (rest.phase() == RestPhase::Awake) {   // powerStep() of the sketch
      const bool off = rt.cameraOff() && (!camera || rt.cameraIdle());
      if (off != !camera && !(off && rt.holdCamera())) camera = !off;
    }
    const uint32_t slice = rt.moving(t) ? 0 : rest.sliceMs();
    t += slice ? slice : 10;
    sleptMs += slice;
  }
  void run(uint32_t ms) { for (const uint32_t end = t + ms; int32_t(end - t) > 0;) step(); }
  // Constant numbers would look like a stuck sensor: the last step flickers as in a real one.
  void at(float chip, uint32_t ms) { for (uint32_t e = 0; e < ms; e += 5000) { s.chipTempC = chip + ((e / 5000) & 1) * 0.1f; run(ms - e < 5000 ? ms - e : 5000); } }
  void tap() { read = true; run(100); read = false; run(600); }
  void say(const char* actions) {
    read = true; run(900); read = false; run(200); CHECK(rt.readState() == ReadState::AgentWait);
    rt.onAgentReply(ReadResult::Ok, actions, true, t); run(50); rt.onPlaybackDone(t); run(50);
  }
  void pump() {   // 10 ms, and the server answers every frame at once
    run(10);
    if (rt.readState() != ReadState::LiveCapture) return;
    rt.onLiveFrame(true, t); run(10); rt.onLiveReply(ReadResult::Ok, agent::LiveStatus::Quiet, false, 3000, "", false, t);
  }
  bool live() const { return isLiveState(rt.readState()); }
  void frame() {   // one frame of the loop with nothing new to say
    for (int i = 0; i < 600 && rt.readState() != ReadState::LiveCapture; ++i) run(10);
    CHECK(rt.readState() == ReadState::LiveCapture);
    rt.onLiveFrame(true, t); run(10); rt.onLiveReply(ReadResult::Ok, agent::LiveStatus::Quiet, false, 3000, "", false, t); run(10);
  }
};

int main() {
  {++cases;  // the numbers, and that only this board has them
   PocConfig c; CHECK(!c.chipGuard && c.chipHotC == 70.0f && c.chipHysteresisC == 10.0f && c.cameraWorkMs == 180000);
   CHECK(c.cameraHoldMs == 0 && c.cpuIdleMs == 120000 && c.previewTimeoutMs == 2500);
   closedCase(c); CHECK(c.chipGuard && c.chipHotC == 50.0f && c.chipHysteresisC == 8.0f && c.chipMaxC == 46.0f);
   CHECK(c.chipOnceC == 60.0f && c.blindWorkMs == 30000 && c.cameraRestMs == 180000 && c.cameraHoldMs == 15000 && c.cpuIdleMs == 30000);
   CHECK(c.previewTimeoutMs >= 1000 + ExposureSettle::kMaxMs + 500);}   // start, exposure, two frames
  {++cases;  // live look: ends at 50 with the reason, does not start again above 42, starts below it
   Watch w; w.say("live=look"); CHECK(w.live()); w.frame(); w.at(49.0f, 10000); CHECK(w.live() || w.rt.readState() == ReadState::LiveCapture);
   w.rt.onLiveFrame(true, w.t); w.rt.onLiveReply(ReadResult::Ok, agent::LiveStatus::Quiet, false, 5000, "", false, w.t); w.run(100);
   w.s.chipTempC = 50.0f; w.run(300);
   CHECK(!w.live() && w.rt.readState() == ReadState::Idle && w.io.said(Prompt::Cooling) == 1 && !w.camera);
   w.at(44.0f, 20000); CHECK(w.rt.cameraResting()); w.say("live=look"); CHECK(!w.live() && w.io.said(Prompt::Cooling) == 2);
   w.at(41.9f, 100); CHECK(!w.rt.cameraResting() && w.io.said(Prompt::Cooled) == 1);
   w.run(4000); w.say("live=look"); CHECK(w.live());}
  {++cases;  // light search and the glass scan end as well; a scan sends what it has
   Watch w; w.say("seek"); CHECK(w.rt.readState() == ReadState::Seek); w.s.chipTempC = 51.0f; w.run(300);
   CHECK(w.rt.readState() == ReadState::Idle && w.io.said(Prompt::Cooling) == 1 && !w.camera);
   Watch g; g.say("glass"); CHECK(g.rt.readState() == ReadState::GlassAim); g.s.chipTempC = 51.0f; g.run(300);
   CHECK(!isGlassState(g.rt.readState()) && g.io.said(Prompt::Cooling) == 1 && g.io.scans == 0);
   Watch h; h.say("glass"); for (int i = 0; i < 300 && h.rt.readState() != ReadState::GlassCapture; ++i) h.run(10);
   CHECK(h.rt.readState() == ReadState::GlassCapture); h.rt.onScanFrame(true, h.t); h.s.chipTempC = 51.0f; h.run(300);
   CHECK(h.rt.readState() == ReadState::GlassUpload && h.io.scans == 1);}
  {++cases;  // a single read starts below 46 although the live look has to wait, and is not cut when it gets hotter
   Watch w; w.say("live=look"); w.s.chipTempC = 50.0f; w.run(300); CHECK(!w.live() && w.io.said(Prompt::Cooling) == 1);
   w.at(45.5f, 1000); CHECK(w.rt.cameraResting() && !w.camera); const unsigned n = w.io.previews;
   w.tap(); CHECK(w.io.previews == n + 1 && w.camera && w.io.said(Prompt::Cooling) == 1);
   w.s.chipTempC = 54.0f; w.run(100); w.rt.onPreview(150, w.t); w.run(200); CHECK(w.io.captures == 1 && w.camera);
   w.rt.onCaptureDone(true, w.t); w.rt.onAnswer(ReadResult::Ok, w.t); w.run(50); w.rt.onPlaybackDone(w.t); w.run(200);
   CHECK(w.rt.readState() == ReadState::Idle && !w.camera && w.io.said(Prompt::ReadFailed) == 0);}
  {++cases;  // from 46 on no read starts: the reason each time somebody asks, and once when it can read again
   Watch w; w.io.prompts.clear(); w.at(46.0f, 5000); CHECK(w.rt.cameraResting()); CHECK(w.io.prompts.empty()); w.tap(); w.tap();
   CHECK(w.io.previews == 0 && w.io.said(Prompt::Cooling) == 2);
   w.at(45.5f, 5000); CHECK(w.io.said(Prompt::Cooled) == 0); w.at(44.8f, 5000); CHECK(w.io.said(Prompt::Cooled) == 1);
   w.tap(); CHECK(w.io.previews == 1); w.rt.onPreview(150, w.t); w.run(200); w.rt.onCaptureDone(false, w.t); w.run(100);
   w.at(41.0f, 5000); CHECK(w.io.said(Prompt::Cooled) == 1);
   Watch v; v.at(47.0f, 5000); v.say("look"); CHECK(v.io.previews == 0 && v.io.said(Prompt::Cooling) == 1);
   Watch q; q.say("quiet=1"); q.at(47.0f, 5000); q.io.prompts.clear(); q.tap(); CHECK(q.io.previews == 0);
   Watch h; h.at(47.0f, 185000); CHECK(h.rt.cameraResting()); h.at(45.5f, 5000); CHECK(!h.rt.cameraResting());}
  {++cases;  // it does not cool (the sun, a sensor that reads high): one read after every whole rest, or a blind person could never read
   for (float hot : {47.0f, 59.0f}) {
     Watch w; w.at(hot, 5000); w.io.prompts.clear(); w.tap(); CHECK(w.io.previews == 0 && w.io.said(Prompt::Cooling) == 1);
     w.at(hot, 170000); w.tap(); CHECK(w.io.previews == 0); w.at(hot, 12000);
     CHECK(w.io.said(Prompt::CameraRested) == 1 && w.io.said(Prompt::Cooled) == 0 && w.rt.coolingDown());
     w.say("live=look"); CHECK(!w.live()); w.at(hot, 185000);
     w.tap(); CHECK(w.io.previews == 1 && w.camera); w.s.netBusy = true; w.rt.onPreview(150, w.t); w.run(200); w.rt.onCaptureDone(true, w.t); w.run(30000);
     w.rt.onAnswer(ReadResult::Ok, w.t); w.s.netBusy = false; w.run(50); w.rt.onPlaybackDone(w.t); w.run(200);
     w.tap(); w.at(hot, 170000); w.tap(); CHECK(w.io.previews == 1); w.at(hot, 15000); w.tap(); CHECK(w.io.previews == 2);   // the rest begins after the read
   }
   Watch n; n.at(60.5f, 400000); n.tap(); CHECK(n.io.previews == 0);}
  {++cases;  // SOS, a fall, a voice question and an alarm at 55 and at 65
   for (float hot : {55.0f, 65.0f}) {
     Watch w; w.at(hot, 20000); w.read = w.stop = true; w.run(3300); w.read = w.stop = false; w.run(3500); CHECK(w.io.sos == 1);
     Watch f; f.at(hot, 20000); CHECK(f.sleptMs > 0); f.fallAt = f.t + 40; f.run(9000);
     CHECK(f.io.count(BleEvent::FallSuspected) == 1 && f.io.said(Prompt::FallQuestion) == 1);
     Watch q; q.at(hot, 20000); q.read = true; q.run(900); CHECK(q.io.listens == 1);
     PocConfig c = Watch::module(); c.alarms.slot[0].spec = 420 + 1440 * 127;
     Watch a(c); a.s.clockValid = true; a.s.localMin = 1000 * 1440 + 419; a.at(hot, 20000); ++a.s.localMin; a.run(1000); CHECK(a.rt.alarmRinging());
   }}
  {++cases;  // a fall at any moment of a slice of the early sleep
   for (uint32_t d = 0; d < 400; d += 7) {
     Watch w; w.at(55.0f, 20000); w.fallAt = w.t + 200 + d; w.run(9500); CHECK(w.io.count(BleEvent::FallSuspected) == 1);
   }}
  {++cases;  // the answer to an SOS still arrives while the watch cools down: Wi-Fi stays until then
   Watch w; w.at(55.0f, 20000); CHECK(!w.wifi); w.read = w.stop = true; w.run(3300); w.read = w.stop = false; w.run(6000);
   CHECK(w.io.sos == 1 && w.wifi && w.rt.cpuMhz() == 240); w.run(6000); CHECK(w.wifi);
   w.rt.onSosResult(agent::SosResult::Sent, w.t); w.run(500); CHECK(w.rt.sosState() == SosState::Idle && w.io.said(Prompt::SosSentServer) == 1);}
  {++cases;  // resting: camera off at once, 80 MHz and asleep within seconds, not after two minutes; a moving wrist keeps Wi-Fi off
   Watch w; w.say("live=look"); w.s.chipTempC = 50.0f; w.run(300); CHECK(!w.camera); w.run(700); CHECK(w.rt.cpuMhz() == 80);   // after the tacton
   w.run(4000); CHECK(!w.wifi && w.rest.phase() == RestPhase::Rest && w.sleptMs > 0);
   const uint32_t slept = w.sleptMs; w.turning = true; w.run(3000);
   CHECK(!w.wifi && w.rt.cpuMhz() == 80 && w.sleptMs - slept <= 100);   // awake for the fall detector, nothing more
   w.turning = false; w.run(8000); CHECK(w.sleptMs - slept > 1000);
   w.tap(); CHECK(w.rt.cpuMhz() == 240 && w.rest.phase() == RestPhase::Awake);
   Watch c; c.run(28000); CHECK(c.wifi && c.sleptMs == 0 && c.rt.cpuMhz() == 240); c.run(4000); CHECK(!c.wifi && c.sleptMs > 0);}
  {++cases;  // the camera is on for a picture, not for the wait: off 15 s after the last frame, on as the key goes down
   Watch w; CHECK(w.camera); w.run(16000); CHECK(!w.camera && w.wifi); w.read = true; w.run(80); CHECK(w.camera && w.io.previews == 0);
   w.read = false; w.run(600); CHECK(w.io.previews == 1); w.rt.onPreview(150, w.t); w.run(200); w.rt.onCaptureDone(true, w.t); w.run(3000);
   w.rt.onAnswer(ReadResult::Ok, w.t); w.s.audioBusy = true; w.run(11000); CHECK(w.camera && w.rt.readState() == ReadState::Playing);
   w.run(2000); CHECK(!w.camera && w.rt.readState() == ReadState::Playing);        // it still speaks
   w.s.audioBusy = false; w.rt.onPlaybackDone(w.t); w.run(500); w.tap(); CHECK(w.camera && w.io.previews == 2);
   Watch q; q.run(16000); q.read = true; q.run(3000); CHECK(q.io.listens == 1 && !q.camera); q.read = false; q.run(500); CHECK(!q.camera);  // a question
   Watch l; l.run(16000); l.say("live=look"); CHECK(l.camera); for (int i = 0; i < 2000; ++i) { l.pump(); l.s.chipTempC = 45.f + float(i % 2) * 0.1f; CHECK(l.camera); }}
  {++cases;  // the wrist moves and nobody asks anything: Wi-Fi stays, camera off, slow clock, awake for the fall detector
   Watch w; w.turning = true; w.run(31000); CHECK(!w.camera && w.wifi && w.sleptMs == 0 && w.rt.cpuMhz() == 80);
   w.turning = false; w.fallAt = w.t + 100; w.run(9000); CHECK(w.io.said(Prompt::FallQuestion) == 1 && w.rt.cpuMhz() == 240);
   Watch o(Watch::module(false)); o.turning = true; o.run(100000); CHECK(o.camera && o.rt.cpuMhz() == 240);}
  {++cases;  // in the station it sleeps too; the keys, the alarm, a reminder and being taken out wake it
   Watch w; w.s.docked = true; w.run(3000); CHECK(w.io.said(Prompt::ChargeStarted) == 1); w.run(40000);
   CHECK(!w.camera && !w.wifi && w.sleptMs > 5000 && w.rest.phase() == RestPhase::Rest && w.rt.cpuMhz() == 80);
   w.tap(); CHECK(w.io.previews == 1 && w.camera); w.rt.onPreview(150, w.t); w.run(200); w.rt.onCaptureDone(true, w.t);
   w.rt.onAnswer(ReadResult::Ok, w.t); w.run(50); w.rt.onPlaybackDone(w.t); w.run(40000); CHECK(w.rest.phase() == RestPhase::Rest);
   w.s.docked = false; w.run(3000); CHECK(w.io.said(Prompt::ChargeRemoved) == 1 && w.rest.phase() == RestPhase::Awake);
   PocConfig c = Watch::module(); c.alarms.slot[0].spec = 420 + 1440 * 127;
   Watch a(c); a.s.docked = a.s.clockValid = true; a.s.localMin = 1000 * 1440 + 419; a.run(50000); CHECK(a.rest.phase() == RestPhase::Rest);
   ++a.s.localMin; a.run(1000); CHECK(a.rt.alarmRinging() && a.io.said(Prompt::AlarmRinging) == 1);
   Watch m; m.say("remind=5"); m.s.docked = true; m.run(240000); CHECK(m.rest.phase() == RestPhase::Rest && !m.io.said(Prompt::ReminderDue));
   m.run(70000); CHECK(m.io.said(Prompt::ReminderDue) == 1);
   Watch o(Watch::module(false)); o.s.docked = true; o.run(400000); CHECK(o.sleptMs == 0 && o.camera);}
  {++cases;  // asleep in the station it still sees whether the cell fills; quiet mode stays quiet
   Watch w; w.s.docked = true; w.s.cellMv = 3700;
   for (int i = 0; i < 90; ++i) { w.run(60000); w.s.cellMv = uint16_t(w.s.cellMv + 1); }              // 60 mV an hour: it charges
   CHECK(w.io.said(Prompt::NotCharging) == 0 && w.sleptMs > 80u * 60000u);
   Watch f; f.s.docked = true; f.s.cellMv = 3850; f.run(70u * 60000u); CHECK(f.io.said(Prompt::NotCharging) == 1);  // the switch is open
   Watch q; q.say("quiet=1"); q.run(4000); q.io.prompts.clear(); q.s.docked = true; q.s.cellMv = 3850; q.run(70u * 60000u); CHECK(q.io.prompts.empty());}
  {++cases;  // after the sensor starts: frames are dropped until the brightness stands still, at most 1.4 s
   ExposureSettle a; CHECK(!a.done(120, 80) && !a.done(121, 160) && a.done(120, 240));
   ExposureSettle b; int n = 0; for (int l : {240, 210, 180, 160, 148, 142, 140, 139}) { ++n; if (b.done(l, uint32_t(n) * 90)) break; } CHECK(n == 8);
   ExposureSettle c; int k = 0; while (!c.done(k % 2 ? 60 : 200, uint32_t(k) * 90)) ++k; CHECK(uint32_t(k) * 90 >= 1400 && k < 18);
   ExposureSettle d; CHECK(!d.done(-1, 90) && !d.done(-1, 180) && !d.done(-1, 270) && d.done(-1, 1400));}
  {++cases;  // nothing is shut off while a fall is being asked about or an SOS counts down
   Watch w; w.fallAt = w.t + 100; for (int i = 0; i < 90 && !w.io.said(Prompt::FallQuestion); ++i) w.run(100);
   CHECK(w.io.said(Prompt::FallQuestion) == 1); w.s.chipTempC = 55.0f; w.run(500);
   CHECK(!w.rt.cameraResting() && w.camera && w.rt.cpuMhz() == 240 && w.wifi);
   w.stop = true; w.run(100); w.stop = false; w.run(1000); CHECK(w.rt.cameraResting() && !w.camera);
   Watch v; v.say("sos"); CHECK(v.rt.sosState() == SosState::Countdown); v.s.chipTempC = 55.0f; v.run(500); CHECK(!v.rt.cameraResting() && v.camera);}
  {++cases;  // no reading of the processor, or one that cannot be: 30 s of work, 180 s of rest
   for (float bad : {float(NAN), -40.0f, 200.0f, 20.0f}) {     // 20: colder than the case around it (34)
     Watch w; w.s.chipTempC = bad; w.say("live=look"); const uint32_t from = w.t;
     while (!w.rt.cameraResting() && w.t - from < 60000) w.pump();
     CHECK(w.t - from >= 25000 && w.t - from <= 31000); w.run(500);
     CHECK(!w.live() && !w.camera && w.io.said(Prompt::CameraResting) == 1 && w.io.said(Prompt::Cooling) == 0);
     const uint32_t rest = w.t; while (w.rt.cameraResting() && w.t - rest < 400000) w.run(10);
     CHECK(w.t - rest >= 178000 && w.t - rest <= 181000 && w.io.said(Prompt::CameraRested) == 1);
   }
   Watch s; s.s.chipTempC = 45.0f; s.s.netBusy = true; s.run(181000); CHECK(s.rt.cameraResting());   // stuck on one value
   Watch l; l.at(51.0f, 100); CHECK(l.rt.cameraResting()); l.s.chipTempC = NAN; l.run(100); l.run(170000); CHECK(l.rt.cameraResting());   // lost while hot
   Watch k; k.s.caseTempC = NAN; k.at(45.0f, 100); k.s.netBusy = true; k.at(45.0f, 400000); CHECK(!k.rt.cameraResting());}   // the processor is known: no clock
  {++cases;  // no chatter: a hot day with nobody using the camera says nothing, however often it goes over and back
   Watch w; for (int i = 0; i < 20; ++i) { w.at(51.0f, 10000); w.at(41.0f, 10000); }
   CHECK(w.io.said(Prompt::Cooling) == 0 && w.io.said(Prompt::Cooled) == 0);}
  {++cases;  // in the station: no live look, scan or light search; a single read as always. A running one ends there
   for (const char* job : {"live=look", "live=panel", "glass", "seek"}) {
     Watch w; w.s.docked = true; w.run(3000); w.say(job); w.run(200); CHECK(w.rt.readState() == ReadState::Idle && w.io.previews == 0);
     CHECK(!w.io.said(Prompt::SeekStart) && !w.io.said(Prompt::GlassScanStart));
     CHECK(w.io.said(job[0] == 'l' ? Prompt::LiveClosed : job[0] == 'g' ? Prompt::GlassScanFailed : Prompt::SeekEnd) == 1);
   }
   Watch r; r.s.docked = true; r.run(3000); r.tap(); CHECK(r.io.previews == 1);
   Watch l; l.say("live=look"); l.s.docked = true; l.run(8000); CHECK(!l.live() && l.io.said(Prompt::LiveClosed) == 1);}
  {++cases;  // every other board: live look at 69 and in the station, one read at 71 refused, two minutes to the slow clock
   const PocConfig c = Watch::module(false);
   Watch w(c); w.say("live=look"); w.at(69.0f, 1000); CHECK(w.live()); CHECK(!w.rt.cameraResting());
   Watch h(c); h.s.docked = true; h.run(3000); h.say("live=look"); CHECK(h.live());
   Watch r(c); r.at(71.0f, 3000); CHECK(r.rt.cameraResting() && r.io.said(Prompt::Cooling) == 1 && !r.rt.coolingDown() && r.rt.idleMs() == 120000);
   r.at(65.0f, 100); r.tap(); CHECK(r.io.previews == 0 && r.wifi && r.sleptMs == 0);
   Watch i(c); i.run(118000); CHECK(i.camera && i.rt.cpuMhz() == 240 && i.wifi); i.run(4000); CHECK(i.rt.cpuMhz() == 80 && !i.wifi);
   Watch n(c); n.s.chipTempC = NAN; n.s.netBusy = true; n.at(NAN, 170000); CHECK(!n.rt.cameraResting());}
  std::printf("closed_case_test: %u scenarios, %u checks\n", cases, checks);
}
