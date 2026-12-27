// Rest mode of the module watch (firmware/poc/RestSleep.h with PocRuntime.h), on the host: when it starts, that a key,
// a movement, a fall and an alarm are never lost while it sleeps in slices, and that the clock is set again in time.
#include "../../firmware/poc/PocRuntime.h"
#include "../../firmware/poc/RestSleep.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
using namespace rehber;
using namespace rehber::poc;
using rehber::protocol::BleEvent;
static unsigned checks = 0, cases = 0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);std::abort();}}while(0)

struct Io : PocIo {
  std::vector<Prompt> prompts;
  std::vector<uint8_t> events;
  unsigned previews = 0, sos = 0, listens = 0;
  uint16_t drive = 0;
  void motor(uint16_t d) override { drive = d; }
  void requestPreview() override { ++previews; }
  void requestCapture(const system::CapturePlan&, UploadTarget) override {}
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
  std::vector<std::string> texts;
  void sendAgentText(const char* t) override { texts.emplace_back(t); }
  void setSoundWatch(bool) override {}
  void savePrefs(const PocPrefs&) override {}
  bool said(Prompt p) const { for (Prompt q : prompts) if (q == p) return true; return false; }
  unsigned count(BleEvent e) const { unsigned n = 0; for (uint8_t v : events) n += v == uint8_t(e); return n; }
};

// The watch as the sketch runs it: 10 ms steps while awake, one step per slice while it sleeps; a pressed key ends a
// slice at once; Wi-Fi comes back joinTakesMs after the rest ends.
struct Watch {
  Io io;
  PocRuntime rt{io};
  RestSleep rest;
  PocSensors s;
  uint32_t t = 1000, lastImu = 0, wifiAt = 0, joinTakesMs = 2500, sleptMs = 0, steps = 0, syncs = 0, wakes = 0;
  uint32_t fallAt = 0, keyFrom = 0, keyTo = 0, stopFrom = 0, stopTo = 0;
  int64_t startMin = 0;            // local minute at t = 0; 0 = clock not known
  uint32_t wakeBlockMs = 0;        // the Wi-Fi start holds the loop this long: no sample is taken (WiFi.mode() waits for its task)
  bool wifi = true, networkThere = true, turning = false;
  RestPhase was = RestPhase::Awake;
  explicit Watch(PocConfig c = {}, bool fallOn = true) {
    c.fallMode = fallOn ? FallMode::On : FallMode::Off;
    c.provisioned = true;
    c.wifiCount = 1;
    c.hasCaptureLed = true;
    s.cellMv = 3900;
    rt.begin(t, c);
  }
  bool keyDown() const { return (t >= keyFrom && t < keyTo) || (t >= stopFrom && t < stopTo); }
  int16_t az() const {
    if (!fallAt || t < fallAt) return 1000;
    const uint32_t e = t - fallAt;
    return e < 320 ? 150 : e < 380 ? 3600 : 1010;     // 0.5 m drop, the hit, then still
  }
  void step() {
    s.keyFresh = true;
    s.keysDirect = true;
    s.keys = {t >= keyFrom && t < keyTo, t >= stopFrom && t < stopTo};
    s.imuFresh = t - lastImu >= 20;
    if (s.imuFresh) lastImu = t;
    s.azMg = az();
    s.gxDps = s.gyroDps = turning ? 60.f : 1.f;
    s.cellFresh = steps % 100 == 0;
    s.clockValid = startMin != 0;
    s.localMin = startMin ? uint32_t(startMin + t / 60000) : 0;
    s.wifiReady = wifi; s.sosIds = true;
    s.wifiJoining = !wifi && (rest.phase() != RestPhase::Awake || rest.joining(t));   // as RehberPoc.ino
    rt.step(t, s);
    ++steps;
    const RestPhase p = rest.step(t, rt.quietMs(t), rt.restAllowed(), rt.minutesToAlarm(), wifi && was == RestPhase::Sync && t - wifiAt > 500, rt.idleMs(), rt.moving(t));
    uint32_t block = 0;
    if (p != was) {
      if (p == RestPhase::Rest) wifi = false;
      else if (was == RestPhase::Rest) { wifiAt = t + joinTakesMs; syncs += p == RestPhase::Sync; wakes += p == RestPhase::Awake; block = wakeBlockMs; }
      was = p;
    }
    if (rest.radio() && !wifi && networkThere && t >= wifiAt) wifi = true;
    uint32_t slice = rt.moving(t) ? 0 : rest.sliceMs();
    if (!slice) { t += 10 + block; return; }
    for (; slice >= 1; --slice, ++t, ++sleptMs)
      if (keyDown()) { t += 2; return; }
  }
  void run(uint32_t ms) { for (const uint32_t end = t + ms; int32_t(end - t) > 0;) step(); }
};

int main() {
  {++cases;  // two quiet minutes, then it sleeps nearly all the time; before that not a moment
   Watch w; w.run(119000); CHECK(w.sleptMs == 0 && w.wifi); w.io.prompts.clear();
   w.run(5000); CHECK(w.rest.phase() == RestPhase::Rest && !w.wifi);
   const uint32_t a = w.sleptMs, n = w.steps; w.run(60000);
   CHECK(w.sleptMs - a > 59000 && w.steps - n <= 620);
   CHECK(w.io.prompts.empty() && w.io.drive == 0);}               // and says nothing about it
  {++cases;  // a wrist that moves keeps it awake
   Watch w; for (int i = 0; i < 40; ++i) { w.turning = true; w.run(200); w.turning = false; w.run(20000); }
   CHECK(w.sleptMs == 0);}
  {++cases;  // movement ends the sleep within a slice, but Wi-Fi waits for a key: a stumble comes before the fall
   Watch w; w.run(200000); CHECK(w.rest.phase() == RestPhase::Rest);
   w.turning = true; w.run(150); const uint32_t a = w.sleptMs; w.run(4u * 3600000u);
   CHECK(w.sleptMs == a && !w.wifi && w.wakes == 0 && w.syncs == 0); w.turning = false;   // four hours on foot
   w.run(4900); CHECK(w.syncs == 0); w.run(300); CHECK(w.syncs == 1);             // still again: first the clock it had put off
   w.run(8000); CHECK(w.sleptMs > a && !w.wifi && w.wakes == 0);                           // then it sleeps on
   w.keyFrom = w.t + 50; w.keyTo = w.keyFrom + 90; w.run(3500);
   CHECK(w.wifi && w.wakes == 1 && w.io.previews == 1 && !w.io.said(Prompt::ReadNoLink));}
  {++cases;  // a short tap on READ in the middle of a slice is a read: no "no connection", the picture is asked for at once
   for (uint32_t at = 200000; at < 200100; at += 7) {
     Watch w; w.keyFrom = at; w.keyTo = at + 90; w.run(at + 1500 - w.t);
     CHECK(w.io.previews == 1 && !w.io.said(Prompt::ReadNoLink) && w.rest.phase() == RestPhase::Awake);
   }}
  {++cases;  // READ held: it listens although Wi-Fi is still coming
   PocConfig c; c.micPresent = true;
   Watch w(c); w.keyFrom = 200040; w.keyTo = 202000; w.run(201500); CHECK(w.io.listens == 1 && !w.io.said(Prompt::AgentNoLink));}
  {++cases;  // the network is gone: after the time to join it is said, as before
   Watch w; w.run(200000); w.networkThere = false; w.keyFrom = w.t + 50; w.keyTo = w.keyFrom + 90; w.run(9000);
   CHECK(w.io.previews == 1 && !w.io.said(Prompt::ReadNoLink));
   w.keyFrom = w.t + 50; w.keyTo = w.keyFrom + 90; w.run(1500); CHECK(w.io.previews == 1 && w.io.said(Prompt::ReadNoLink));}
  {++cases;  // both keys for three seconds out of the rest: the call for help goes out as soon as Wi-Fi is there, not 20 s later
   Watch w; w.joinTakesMs = 5000; w.keyFrom = w.stopFrom = 200030; w.keyTo = w.stopTo = 203300; w.run(200000 + 6500 - w.t);
   CHECK(w.io.sos == 1 && !w.io.said(Prompt::SosRetrying) && !w.io.said(Prompt::SosFailed));}
  {++cases;  // an SOS that did not get through: it rests between the slow tries, and Wi-Fi comes once a minute for one
   const auto late = [](Watch& w) { w.keyFrom = w.stopFrom = w.t + 50; w.keyTo = w.stopTo = w.t + 3400;
     for (int i = 0; i < 40000 && !w.rt.sosLate(); ++i) { if (w.rt.sosState() == SosState::Sending) w.rt.onSosResult(agent::SosResult::Network, w.t); w.step(); }
     CHECK(w.rt.sosLate()); w.run(125000); };
   Watch w; w.networkThere = false; w.wifi = false; w.run(1000); late(w); CHECK(w.io.sos == 0 && w.io.said(Prompt::SosFailed));
   w.wakes = 0; const uint32_t a = w.sleptMs; w.run(600000);
   CHECK(w.wakes >= 8 && w.wakes <= 11 && w.sleptMs - a > 600000u * 80 / 100 && w.io.sos == 0);      // 8 s of looking for it, a minute's rest
   w.networkThere = true; const uint32_t back = w.t; while (!w.io.sos && w.t - back < 90000) w.step();
   CHECK(w.io.sos == 1 && w.wifi && w.t - back <= 72000); w.run(2000);
   w.rt.onSosResult(agent::SosResult::Sent, w.t); w.run(5000); CHECK(w.io.said(Prompt::SosSentServer) && !w.rt.sosLate());
   const unsigned k = w.wakes; w.run(130000); w.run(600000); CHECK(w.wakes == k && w.rest.phase() == RestPhase::Rest);
   Watch v; late(v); const unsigned s0 = v.io.sos; const uint32_t b = v.sleptMs;                      // Wi-Fi is there, the server is not
   for (uint32_t end = v.t + 600000, seen = s0, at = 0; int32_t(end - v.t) > 0;) {
     v.step(); if (v.io.sos != seen) { seen = v.io.sos; at = v.t; } if (at && v.t - at >= 3000) { at = 0; v.rt.onSosResult(agent::SosResult::Network, v.t); }
   }
   CHECK(v.io.sos - s0 >= 8 && v.io.sos - s0 <= 11 && v.sleptMs - b > 600000u * 80 / 100);
   // READ in the rest between two tries is a read like any other
   v.keyFrom = v.t + 50; v.keyTo = v.keyFrom + 90; v.run(9000); CHECK(v.io.previews == 1 && !v.io.said(Prompt::ReadNoLink));}
  {++cases;  // a fall out of bed, at any moment of a slice
   for (uint32_t at = 200000; at < 200600; at += 7) {
     Watch w; w.fallAt = at; w.run(at + 9000 - w.t); CHECK(w.io.count(BleEvent::FallSuspected) == 1 && w.io.said(Prompt::FallQuestion));
   }}
  {++cases;  // the same fall when the Wi-Fi start holds the loop, out of stillness and out of a stumble 0-1.5 s before it
   for (const uint32_t block : {300u, 400u, 1000u})
     for (const uint32_t stumble : {0u, 200u, 600u, 1100u, 1500u})
       for (uint32_t at = 210000; at < 210100; at += 7) {
         Watch w; w.wakeBlockMs = block; w.fallAt = at;
         w.run(at - stumble - w.t); w.turning = stumble > 0; w.run(at + 400 - w.t); w.turning = false; w.run(9000);
         CHECK(w.io.count(BleEvent::FallSuspected) == 1);
         CHECK(w.wakes == 1 && w.wifi);                             // the hit itself starts Wi-Fi, for the call that may follow
       }}
  {++cases;  // asked for its state out of the rest: "no connection" would be false, Wi-Fi is on its way
   PocConfig c; c.micPresent = false; Watch w(c); w.run(200000); w.keyFrom = w.t + 20; w.keyTo = w.keyFrom + 1700; w.run(2000);
   w.keyFrom = w.t + 20; w.keyTo = w.keyFrom + 1700; w.run(1750);
   CHECK(w.io.said(Prompt::BatteryGood) && !w.io.said(Prompt::LinkNone));}
  {++cases;  // the alarm of the morning rings in its minute; the clock was set again shortly before
   PocConfig c; c.alarms.slot[0].spec = 420 + 1440 * 127;          // every day 07:00
   Watch w(c); w.startMin = 1000 * 1440 + 23 * 60;                 // 23:00
   w.run(8u * 3600000u - 60000u); CHECK(!w.rt.alarmRinging() && w.rest.phase() == RestPhase::Rest);
   CHECK(w.sleptMs > 8u * 3600000u * 97 / 100 && w.syncs >= 8 && w.syncs <= 10);
   CHECK(uint32_t(w.t - w.rest.syncedMs()) <= 11u * 60000u);
   w.run(75000); CHECK(w.rt.alarmRinging() && w.io.said(Prompt::AlarmRinging) && w.rest.phase() == RestPhase::Awake);
   w.run(20000); CHECK(w.wifi && w.sleptMs > 0);}
  {++cases;  // a reminder in the middle of the rest: told at its time, and the wearer's own words are asked for
   PocConfig c; c.micPresent = true;
   Watch w(c); w.keyFrom = 2000; w.keyTo = 4000; w.run(4500); CHECK(w.rt.readState() == ReadState::AgentWait);
   w.rt.onAgentReply(ReadResult::Ok, "remind=30", false, w.t); w.run(29u * 60000u);
   CHECK(w.rest.phase() == RestPhase::Rest && !w.io.said(Prompt::ReminderDue));
   w.run(70000); CHECK(w.io.said(Prompt::ReminderDue) && w.wakes == 1);
   CHECK(w.io.texts.size() == 1 && w.io.texts[0] == agent::kReminderDueText);}
  {++cases;  // no network at night: each try ends after its window, the watch sleeps on
   Watch w; w.networkThere = false; w.wifi = false; w.run(4u * 3600000u);
   CHECK(w.sleptMs > 4u * 3600000u * 96 / 100 && w.syncs >= 3 && w.rest.phase() == RestPhase::Rest);}
  {++cases;  // never in the dock, while it listens for alarms in the room, during setup or with a phone connected
   Watch d; d.s.docked = true; d.run(400000); CHECK(d.sleptMs == 0);
   PocConfig c; c.micPresent = c.soundWatch = true; Watch l(c); l.run(400000); CHECK(l.sleptMs == 0);
   PocConfig b; b.setupAtBoot = true; Watch u(b); u.run(150000); CHECK(u.sleptMs == 0);
   Watch p; p.s.phoneConnected = true; p.run(400000); CHECK(p.sleptMs == 0);
   Watch x; x.run(200000); CHECK(x.sleptMs > 0); x.s.docked = true; x.run(1000);
   CHECK(x.rest.phase() == RestPhase::Awake && x.io.said(Prompt::ChargeStarted));}
  {++cases;  // millis() starts again after 49.7 days
   RestSleep r; uint32_t t = 0xFFFFFFFFu - 5000u; CHECK(r.step(t, 130000, true, UINT32_MAX, false) == RestPhase::Rest);
   for (int i = 0; i < 200; ++i) { t += 100; CHECK(r.step(t, 130000, true, UINT32_MAX, false) == RestPhase::Rest); }
   CHECK(r.step(t += 100, 0, true, UINT32_MAX, false) == RestPhase::Awake && r.joining(t) && r.joining(t + 7000) && !r.joining(t + 9000));}
  std::printf("rest_sleep_test: %u scenarios, %u checks passed\n", cases, checks);
}
