// Alarm clock (firmware/poc/AlarmClock.h, TELEFONSUZ_AJAN.md section 4.17): when each alarm is due, on the
// pure class and through the whole device (PocRuntime + a fake board): ringing, STOP, snooze, quiet mode, SOS and
// fall before it, a reboot, a clock that jumps.
#include "../../firmware/poc/AlarmClock.h"
#include "../../firmware/poc/NmeaTime.h"
#include "../../firmware/poc/PocRuntime.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
using namespace rehber;
using namespace rehber::poc;
static unsigned checks = 0, cases = 0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);assert(v);}}while(0)

static constexpr int32_t once(int minute, int day) { return minute + 1440 * (128 + day); }
static constexpr int32_t weekly(int minute, int mask) { return minute + 1440 * mask; }
// Monday 7 December 2026 00:00 local = 20794 days after 1970-01-01.
static constexpr uint32_t MON = 20794u * 1440u;

struct Io final : PocIo {
  uint16_t drive = 0;
  std::vector<Prompt> prompts;
  std::vector<std::string> texts;
  std::vector<system::VolumeLevel> volumes;
  unsigned earcons = 0, stops = 0, listens = 0, saves = 0, plays = 0, forgets = 0;
  AlarmTable saved;
  void motor(uint16_t d) override { drive = d; }
  void requestPreview() override {}
  void requestCapture(const system::CapturePlan&, UploadTarget) override {}
  void cancelRead() override {}
  void playAnswer(bool) override { ++plays; }
  void stopAudio() override { ++stops; }
  void prompt(Prompt p) override { prompts.push_back(p); }
  void earcon(const system::EarconSpec&) override { ++earcons; }
  void setVolume(system::VolumeLevel v) override { volumes.push_back(v); }
  void drumTo(float) override {}
  void drumStop() override {}
  void bleEvent(const uint8_t*) override {}
  bool startListening() override { ++listens; return true; }
  void stopListening(bool) override {}
  void sendAgentText(const char* t) override { texts.emplace_back(t); }
  void sendSos(agent::SosKind) override {}
  void savePrefs(const PocPrefs&) override {}
  void forgetAnswer() override { ++forgets; }
  void saveAlarms(const AlarmTable& t) override { ++saves; saved = t; }
  unsigned said(Prompt p) const { unsigned n = 0; for (Prompt q : prompts) n += q == p; return n; }
};

struct Sim {
  Io io;
  PocRuntime rt{io};
  PocSensors s;
  uint32_t t = 1000, clock0 = 0;   // clock0: local minute at t = 0, 0 = the time is not known
  bool read = false, stop = false;
  unsigned driven = 0; uint16_t maxDrive = 0;
  static PocConfig mic() { PocConfig c; c.micPresent = true; c.obstacleWanted = false; return c; }
  explicit Sim(uint32_t minute, PocConfig c = mic()) : clock0(minute) {
    s.wifiReady = true; s.cellMv = 3900; s.imuFresh = false;
    rt.begin(t, c);
    tick(1500);
  }
  uint32_t minute() const { return clock0 ? clock0 + t / 60000u : 0; }
  void tick(uint32_t ms) {
    for (uint32_t e = 0; e < ms; e += 10) {
      t += 10;
      s.keyFresh = true;
      s.keyRaw = !read && !stop ? 26400 : read && stop ? 2200 : read ? 13200 : 2400;
      s.imuFresh = t % 20 == 0;
      s.cellFresh = t % 1000 == 0;
      s.localMin = minute();
      s.clockValid = clock0 != 0;
      rt.step(t, s);
      driven += io.drive > 0;
      if (io.drive > maxDrive) maxDrive = io.drive;
    }
  }
  void to(uint32_t localMinute) { while (minute() < localMinute) tick(1000); }
  void press(bool r, bool st, uint32_t hold = 100, uint32_t after = 700) { read = r; stop = st; tick(hold); read = stop = false; tick(after); }
  void reply(const char* actions) {
    press(true, false, 1200, 60);
    rt.onAgentReply(ReadResult::Ok, actions, false, t);
  }
  std::string state() { char b[agent::kStateCap]; rt.deviceState(b, sizeof b); return b; }
};

int main() {
  {++cases; CHECK(localMinutes(int64_t(MON) * 60 - 3 * 3600) == MON && localMinutes(int64_t(MON) * 60 - 3 * 3600 - 1) == MON - 1);}
  // ================= the number and the next time =================
  {++cases;
   CHECK(alarmValid(once(450, 1)) && alarmValid(weekly(0, 1)) && alarmValid(weekly(480, 127)) && alarmValid(kAlarmMaxSpec));
   for (int32_t bad : {0, -1, 1, 1439, int(kAlarmMaxSpec) + 1, 1440 * 200}) CHECK(!alarmValid(bad));
   CHECK(alarmNext(once(450, 1), MON + 875) == MON + 1440 + 450);          // Monday 14:35 -> Tuesday 07:30
   CHECK(alarmNext(weekly(540, 1), MON + 875) == MON + 7 * 1440 + 540);    // Monday 09:00 has passed: next Monday
   CHECK(alarmNext(weekly(540, 1), MON + 539) == MON + 540);
   CHECK(alarmNext(weekly(540, 1), MON + 540) == MON + 7 * 1440 + 540);    // the minute itself is not "next"
   CHECK(alarmNext(weekly(0, 127), MON + 1439) == MON + 1440);
   for (int day = 0; day < 7; ++day) for (int m = 0; m < 1440; m += 97) for (uint32_t now = MON; now < MON + 1440; now += 311) {
     const uint32_t at = alarmNext(once(m, day), now);
     CHECK(at > now && at <= now + 7 * 1440 && at % 1440 == uint32_t(m) && (at / 1440 + 3) % 7 == uint32_t(day));
   }}

  // ================= table: six at most, no doubles, sorted out by time =================
  {++cases; AlarmClock a;
   for (int h = 6; h < 12; ++h) CHECK(a.add(weekly(h * 60, 127), MON));
   CHECK(a.count() == 6 && a.add(weekly(360, 127), MON) && a.count() == 6 && !a.add(weekly(5, 127), MON));
   CHECK(a.remove(weekly(360, 127)) && !a.remove(weekly(360, 127)) && a.count() == 5);
   a.clear(); CHECK(a.count() == 0 && !a.add(17, MON));}

  // ================= due, missed, and a clock that jumps =================
  {++cases; AlarmClock a; a.add(once(450, 1), MON + 875);
   CHECK(a.step(MON + 1440 + 449).spec == 0);
   AlarmClock::Due d = a.step(MON + 1440 + 450); CHECK(d.spec == once(450, 1) && !d.missed);
   CHECK(a.step(MON + 1440 + 451).spec == 0 && a.count() == 1);   // still there until finished (a reset in between rings again)
   a.finish(d.spec); CHECK(a.count() == 0);
   a.add(weekly(480, 127), MON);
   d = a.step(MON + 480); CHECK(d.spec == weekly(480, 127)); a.finish(d.spec);
   CHECK(a.count() == 1 && a.step(MON + 481).spec == 0 && a.step(MON + 1440 + 480).spec == weekly(480, 127));}
  {++cases; AlarmClock a; a.add(once(450, 1), MON); a.add(weekly(480, 127), MON);   // off for two days
   AlarmClock::Due d = a.step(MON + 2 * 1440 + 600); CHECK(d.missed && d.spec == once(450, 1) && a.count() == 1);
   d = a.step(MON + 2 * 1440 + 600); CHECK(d.missed && d.spec == weekly(480, 127) && a.count() == 1);
   CHECK(a.step(MON + 2 * 1440 + 600).spec == 0 && a.step(MON + 3 * 1440 + 480).spec == weekly(480, 127));}
  {++cases; AlarmClock a; a.add(once(450, 1), MON);   // late by 9 minutes (a slow restart): it rings, not missed
   AlarmClock::Due d = a.step(MON + 1440 + 459); CHECK(d.spec && !d.missed);}
  {++cases; AlarmClock a; a.add(weekly(480, 127), 0);   // set before the time was known
   CHECK(a.step(0).spec == 0 && a.step(MON + 479).spec == 0 && a.step(MON + 480).spec == weekly(480, 127));}
  {++cases; AlarmClock a; a.add(weekly(480, 127), MON + 30 * 1440);   // the clock was a month ahead and is corrected
   CHECK(a.step(MON + 100).spec == 0 && a.step(MON + 480).spec == weekly(480, 127));}
  {++cases; AlarmClock a; a.add(once(450, 1), MON); a.add(weekly(480, 127), MON);   // stored bytes survive a reboot
   AlarmClock b; b.load(a.table()); CHECK(b.count() == 2 && b.step(MON + 480).spec == weekly(480, 127));
   AlarmTable junk; for (AlarmSlot& x : junk.slot) x = AlarmSlot{int32_t(0xA5A5A5A5), 0xA5A5A5A5u}; AlarmClock c; c.load(junk); CHECK(c.count() == 0);}

  // ================= the device: set, ring, STOP =================
  {++cases; Sim m(MON + 440);
   m.reply("alarm=10530");   // 07:30 on Monday..Wednesday (mask 7)
   CHECK(m.rt.alarmCount() == 1 && m.io.saves == 1 && m.io.saved.slot[0].spec == 450 + 1440 * 7);
   CHECK(m.state().find(";alm=10530;") != std::string::npos && m.state().find("ring=") == std::string::npos);
   m.to(MON + 449); CHECK(!m.rt.alarmRinging() && !m.io.said(Prompt::AlarmRinging));
   m.driven = 0; m.maxDrive = 0; m.io.earcons = 0;
   m.to(MON + 450); m.tick(3000);
   CHECK(m.rt.alarmRinging() && m.io.said(Prompt::AlarmRinging) == 1 && m.driven > 0 && m.io.earcons > 0);
   CHECK(m.io.volumes.back() == system::settingsFor(system::UserProfileKind::Standard).maxVolume);
   CHECK(m.state().find(";ring=1") != std::string::npos);
   m.s.audioBusy = false; m.press(false, true);
   CHECK(!m.rt.alarmRinging() && m.io.said(Prompt::AlarmOff) == 1 && m.io.volumes.back() == system::VolumeLevel::Medium);
   CHECK(m.io.texts.size() == 1 && m.io.texts.back() == "alarm kapandı 10530");   // "Bu alarmı ilaç için kurmuştun."
   m.rt.onAgentReply(ReadResult::Ok, "", true, m.t); CHECK(m.io.plays == 1); m.rt.onPlaybackDone(m.t);
   const unsigned rang = m.io.said(Prompt::AlarmRinging);
   m.to(MON + 1440 + 449); CHECK(m.io.said(Prompt::AlarmRinging) == rang && m.rt.alarmCount() == 1);
   m.to(MON + 1440 + 450); m.tick(2000); CHECK(m.rt.alarmRinging());}

  // a strong vibration, not the soft reminder one
  {++cases; Sim m(MON + 449); m.reply("remind=1"); m.driven = 0; m.maxDrive = 0; m.tick(70000); const uint16_t soft = m.maxDrive;
   m.rt.onAgentReply(ReadResult::Network, nullptr, false, m.t);
   Sim n(MON + 449); n.reply("alarm=10530"); n.maxDrive = 0; n.to(MON + 450); n.tick(3000);
   CHECK(n.maxDrive > soft);}

  // ================= a watch that is hot and lets its camera rest still rings =================
  {++cases; Sim m(MON + 449); m.reply("alarm=10530"); m.s.caseTempC = 45.0f; m.s.chipTempC = 90.0f; m.tick(1000);
   CHECK(m.rt.cameraResting()); m.to(MON + 450); m.tick(3000); CHECK(m.rt.alarmRinging() && m.driven > 0);}

  // ================= nobody comes: three rounds, then "kaçan alarm", the volume goes back =================
  {++cases; Sim m(MON + 449); m.reply("alarm=184770");   // once, Monday 07:30
   CHECK(m.rt.alarmCount() == 1);
   m.to(MON + 450); m.tick(65000); CHECK(!m.rt.alarmRinging() && m.rt.alarmPending());
   CHECK(m.io.volumes.back() == system::VolumeLevel::Medium && m.state().find(";ring=1") != std::string::npos);
   m.to(MON + 456); m.tick(8000); CHECK(m.rt.alarmRinging());
   m.to(MON + 470); CHECK(!m.rt.alarmPending() && m.io.said(Prompt::AlarmMissed) == 1 && m.rt.alarmCount() == 0);
   CHECK(m.state().find(";alm=0;") != std::string::npos && m.io.said(Prompt::AlarmRinging) >= 3 && m.io.said(Prompt::AlarmRinging) <= 9);}

  // ================= READ = five more minutes; "on dakika ertele"; "alarmı kapat" =================
  {++cases; Sim m(MON + 449); m.reply("alarm=184770"); m.to(MON + 450); m.tick(3000);
   m.press(true, false); CHECK(!m.rt.alarmRinging() && m.rt.alarmPending() && m.io.said(Prompt::AlarmSnoozed) == 1);
   m.to(MON + 454); CHECK(!m.rt.alarmRinging()); m.to(MON + 456); CHECK(m.rt.alarmRinging());
   m.press(true, false, 1200, 60);   // held: it falls silent and listens
   CHECK(m.io.listens == 2 && !m.rt.alarmRinging() && m.rt.alarmPending());
   m.rt.onAgentReply(ReadResult::Ok, "snooze=10", false, m.t);
   m.to(m.minute() + 9); CHECK(!m.rt.alarmRinging()); m.to(m.minute() + 2); CHECK(m.rt.alarmRinging());
   m.press(true, false, 1200, 60); m.rt.onAgentReply(ReadResult::Ok, "alarmoff=1", false, m.t);
   CHECK(!m.rt.alarmPending() && m.rt.alarmCount() == 0); m.to(m.minute() + 20); CHECK(!m.rt.alarmRinging() && !m.io.said(Prompt::AlarmMissed));}

  // STOP while it is only snoozed does not kill it; deleting it does
  {++cases; Sim m(MON + 449); m.reply("alarm=184770"); m.to(MON + 450); m.tick(3000); m.press(true, false);
   m.press(false, true); CHECK(m.rt.alarmPending());
   m.reply("alarmoff=184770"); CHECK(!m.rt.alarmPending() && m.rt.alarmCount() == 0);}

  // ================= quiet mode: felt, not heard =================
  {++cases; PocConfig q = Sim::mic(); q.quiet = true; Sim m(MON + 449, q); m.reply("alarm=184770");
   m.to(MON + 450); m.io.earcons = 0; m.driven = 0; m.tick(5000);
   CHECK(m.rt.alarmRinging() && m.driven > 0 && m.io.earcons == 0 && !m.io.said(Prompt::AlarmRinging));}

  // ================= SOS first: the countdown silences the alarm, and STOP then cancels the SOS, not the alarm =====
  {++cases; Sim m(MON + 449); m.reply("alarm=184770"); m.to(MON + 450); m.tick(3000); CHECK(m.rt.alarmRinging());
   m.press(true, false, 1200, 60); m.rt.onAgentReply(ReadResult::Ok, "sos", false, m.t); m.tick(200);
   CHECK(m.rt.sosState() == SosState::Countdown && !m.rt.alarmRinging());
   m.press(false, true); CHECK(m.rt.sosState() == SosState::Idle && m.rt.alarmPending());
   Sim n(MON + 449); n.reply("alarm=184770"); n.to(MON + 450); n.tick(3000);
   n.read = true; n.tick(60); n.press(true, true, 3300, 60); CHECK(n.rt.sosState() == SosState::Sending && n.rt.alarmPending());   // the chord works while it rings
   const unsigned e0 = n.io.earcons; n.tick(3000); CHECK(n.io.earcons == e0);}

  // ================= during a read it waits; the read is not cut =================
  {++cases; Sim m(MON + 449); m.reply("alarm=184770"); m.tick(20000); m.to(MON + 449);
   while (m.minute() < MON + 450 || !m.rt.alarmPending()) { if (m.rt.readState() == ReadState::Idle && (m.t % 60000) > 58000) m.press(true, false, 100, 400); m.tick(50); if (m.minute() > MON + 451) break; }
   CHECK(m.rt.readState() != ReadState::Idle ? !m.rt.alarmRinging() : m.rt.alarmRinging());}

  // ================= the time is not known: nothing rings, nothing is lost =================
  {++cases; Sim m(0); m.reply("alarm=184770"); CHECK(m.rt.alarmCount() == 1); m.tick(200000); CHECK(!m.rt.alarmPending());}

  // ================= power off over the alarm: said once at the next start =================
  {++cases; PocConfig c = Sim::mic(); AlarmClock a; a.add(once(450, 0), MON); a.add(weekly(480, 127), MON); c.alarms = a.table();
   Sim m(MON + 600, c); m.tick(3000);
   CHECK(m.io.said(Prompt::AlarmMissed) == 1 && !m.rt.alarmPending() && m.rt.alarmCount() == 1 && m.io.saves >= 1);
   m.to(MON + 1440 + 480); m.tick(2000); CHECK(m.rt.alarmRinging());}

  // ================= switched on after a power cut, no network: the alarms are there, the time is not =================
  {++cases; PocConfig c = Sim::mic(); AlarmClock a; a.add(weekly(480, 127), MON); c.alarms = a.table();
   Sim m(0, c); m.s.wifiReady = false; m.tick(100000); CHECK(m.io.said(Prompt::ClockUnknown) == 0);   // Wi-Fi may still come
   m.tick(30000); CHECK(m.io.said(Prompt::ClockUnknown) == 1 && m.driven > 0);
   m.tick(30 * 60000); CHECK(m.io.said(Prompt::ClockUnknown) == 1 && !m.rt.alarmRinging());           // once, not all night
   m.press(true, false, 1700, 300); m.rt.onAgentReply(ReadResult::Ok, "status", false, m.t); m.tick(2000);
   CHECK(m.io.said(Prompt::ClockUnknown) == 2);                                                       // and whenever it is asked for its state
   Sim k(MON + 600, c); k.tick(200000); CHECK(k.io.said(Prompt::ClockUnknown) == 0);                  // the time is known
   Sim n(0); n.tick(200000); CHECK(n.io.said(Prompt::ClockUnknown) == 0);                             // no alarm to miss
   PocConfig q = c; q.quiet = true; Sim s(0, q); s.driven = 0; s.tick(130000);
   CHECK(s.io.said(Prompt::ClockUnknown) == 0 && s.driven > 0);                                       // quiet mode: felt, as a missed alarm
   Sim late(0, c); late.tick(60000); late.clock0 = MON + 470; late.tick(300000);
   CHECK(late.io.said(Prompt::ClockUnknown) == 0);}

  // ================= a factory reset takes what the wearer left outside the settings (alarms, reminders, answer, threshold) =================
  {++cases; PocConfig c = Sim::mic(); AlarmClock a; a.add(once(450, 1), MON); a.add(weekly(480, 127), MON); c.alarms = a.table(); c.hapticThresholdPermille = 700;
   Sim m(MON + 449, c); m.tick(1000); m.reply("remind=60"); m.to(MON + 480); m.tick(3000);   // still waiting at the reset
   CHECK(m.rt.alarmRinging() && m.rt.hapticThreshold() == 700 && m.rt.reminderCount() == 1);
   m.rt.eraseWearer(m.t);
   CHECK(!m.rt.alarmPending() && m.rt.alarmCount() == 0 && m.rt.reminderCount() == 0 && m.io.forgets == 1);
   CHECK(m.rt.hapticThreshold() == Sim(MON).rt.hapticThreshold() && m.rt.prefs().hapticThresholdPermille == 0);
   for (const AlarmSlot& s : m.io.saved.slot) CHECK(s.spec == 0);                 // the stored table is empty too
   m.io.prompts.clear(); m.to(MON + 1440 + 485); CHECK(!m.io.said(Prompt::AlarmRinging) && !m.io.said(Prompt::AlarmMissed) && !m.io.said(Prompt::ReminderDue));}

  // ================= bad numbers never set one =================
  {++cases; Sim m(MON + 449);
   for (const char* bad : {"alarm=0", "alarm=17", "alarm=194400", "alarm=", "alarm", "alarm=1000000", "alarmoff=9", "snooze=0", "snooze=61"}) {
     m.reply(bad); CHECK(m.rt.alarmCount() == 0 && !m.rt.alarmPending()); }
   m.reply("snooze=5"); CHECK(!m.rt.alarmPending());   // nothing to snooze
   m.reply("alarm=184770,alarm=10530"); CHECK(m.rt.alarmCount() == 2);
   m.reply("alarmoff=0"); CHECK(m.rt.alarmCount() == 0 && m.state().find(";alm=0;") != std::string::npos);}

  // ================= the state header still fits with six alarms and everything else =================
  {++cases; Sim m(MON + 449); m.s.locValid = true; m.s.latE7 = -410123456; m.s.lonE7 = 1289765432; m.s.accM = 65535; m.s.wifiRssi = -100;
   m.reply("alarm=184770,alarm=185190,alarm=194399,alarm=183999"); m.reply("alarm=184321,alarm=184322");
   const std::string st = m.state(); CHECK(m.rt.alarmCount() == 6 && st.size() <= 320 && st.find(";loc=") != std::string::npos);}

  std::printf("PASS poc_alarm cases=%u checks=%u\n", cases, checks);
}
