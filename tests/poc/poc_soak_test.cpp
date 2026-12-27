// A day of random use on the host: firmware/poc/PocRuntime.h with a model of the sketch around it (sound queue, one network
// task with slow, lost and refused answers, a camera that falls silent, Wi-Fi and phone that come and go, keys, falls,
// station, heat, a clock that is set late and goes past New Year). Nothing here says what a watch does; it looks for states
// that never end. What must hold in every run:
//   1. an SOS that began ends, and the wearer is told how: the quick tries within 200 s, the slow ones after them within
//      31 minutes; as long as they last, one goes out whenever the network is there; two keys held for four seconds always
//      start one;
//   2. no read, question or look lasts for ever, whatever the camera, the network and the speaker do;
//   3. left alone, the watch falls silent: no endless queue of sounds;
//   4. the time since power-on makes no difference: the same day begun just before millis() passes 2^31 and 2^32 (24.9 and
//      49.7 days) gives the same sounds, events and requests.
// Before that: damaged and random input for everything that reads bytes from outside (server headers, set-up frame, NMEA,
// the voice pack's table), in buffers of exactly its length, so that a read past the end is found by the address sanitizer.
// Usage: poc_soak_test [first seed] [seeds] [simulated minutes]
#include "../../firmware/poc/NmeaTime.h"
#include "../../firmware/poc/PocRuntime.h"
#include "../../firmware/poc/PromptPack.h"
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <string>
#include <vector>
using namespace rehber;
using namespace rehber::poc;
using protocol::BleCommand;
using protocol::BleEvent;

namespace {
struct Rng {
  uint64_t s;
  explicit Rng(uint64_t seed) : s(seed * 0x9E3779B97F4A7C15ull + 1) {}
  uint32_t next() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return uint32_t(s >> 32); }
  uint32_t below(uint32_t n) { return n ? next() % n : 0; }
  uint32_t range(uint32_t a, uint32_t b) { return a + below(b - a + 1); }
  bool chance(uint32_t permille) { return below(1000) < permille; }
};

enum class Board { V82, Voice, Module };
enum class Job { Preview, Capture, Agent, Scan, Glass, Ping, Live };

struct World : PocIo {
  Rng rng;
  Board board;
  uint32_t t0, rel = 0;
  bool mute;
  PocRuntime rt{*this};
  PocSensors s;
  std::string log;          // what the wearer, the phone and the server got, with the time since the start
  std::string fault;

  World(uint64_t seed, Board b, uint32_t start) : rng(seed), board(b), t0(start), mute(seed % 4 == 0) {}
  uint32_t now() const { return t0 + rel; }
  void note(const char* what, int v) {
    char b[48];
    std::snprintf(b, sizeof b, "%u %s %d\n", unsigned(rel), what, v);
    log += b;
  }
  void fail(const char* why) {
    if (fault.empty()) fault = std::string(why) + " at " + std::to_string(rel) + " ms, read " + std::to_string(int(rt.readState())) +
                               ", sos " + std::to_string(int(rt.sosState()));
  }

  // ---- speaker: a queue of 12 (PocAudio.cpp) ----
  struct Sound { bool answer; uint32_t ms; };
  std::deque<Sound> sounds;
  uint32_t soundLeft = 0;
  bool speakerDead = false;
  uint32_t lastSoundRel = 0;
  void play(Sound x) { if (!speakerDead && sounds.size() < 12) sounds.push_back(x); }
  void prompt(Prompt p) override {
    note("say", int(p));
    lastSoundRel = rel;
    if (told(p)) sosTold = true;
    if (p == Prompt::SosSent) phoneHasIt = true;
    if (p == Prompt::SosFailed) phoneHasIt = false;
    if (told(p)) lateTold = true;
    if (p == Prompt::SosSentServer) sentNow = true;
    play({false, 1500});
  }
  void earcon(const system::EarconSpec& e) override { note("tone", e.freqHz); lastSoundRel = rel; play({false, e.durationMs}); }
  void playAnswer(bool) override { note("answer", 0); play({true, answerMs}); }
  void stopAudio() override { sounds.clear(); soundLeft = 0; }
  uint32_t answerMs = 5000;
  void speaker() {
    if (sounds.empty()) return;
    if (!soundLeft) soundLeft = sounds.front().ms + 10;
    soundLeft = soundLeft > 10 ? soundLeft - 10 : 0;
    if (soundLeft) return;
    const bool answer = sounds.front().answer;
    sounds.pop_front();
    if (answer) rt.onPlaybackDone(now());
  }

  // ---- the camera / network task: one job at a time, an SOS has its own slot (PocCamera.cpp) ----
  struct Work { Job job; uint32_t gen; uint8_t index; };
  std::deque<Work> jobs;
  bool running = false, runningSos = false, captured = false;
  Work cur{};
  uint32_t curLeft = 0, gen = 0;
  bool sosSlot = false;
  uint8_t sosReq = 0, curSosReq = 0;
  bool camSilent = false, serverUp = true;
  bool queue(Job j, uint8_t index = 0) { if (jobs.size() >= 4) return false; jobs.push_back({j, gen, index}); return true; }
  uint32_t netMs() {
    if (!serverUp) return rng.chance(500) ? rng.range(20, 400) : rng.range(15000, 45000);   // refused, or no answer at all
    return rng.chance(900) ? rng.range(800, 6000) : rng.range(6000, 70000);
  }
  ReadResult netResult() {
    if (!s.wifiReady || !serverUp) return ReadResult::Network;
    const uint32_t r = rng.below(100);
    return r < 84 ? ReadResult::Ok : r < 90 ? ReadResult::Http : r < 94 ? ReadResult::Network : r < 97 ? ReadResult::Unavailable : ReadResult::Memory;
  }
  const char* actions() {
    static const char* const kList[] = {"", "", "", "read", "look", "light", "seek", "repeat", "clock", "status", "sos", "setup", "glass", "dir=3",
                                        "live=0", "live=1", "live=0,dir=9", "remind=1", "remind=5", "remind=0", "quiet=1", "quiet=0", "stop",
                                        "speed=fast", "volume=2", "forget", "update", "pulse", "locate", "snooze=5", "alarm=184800",
                                        "look,clock", "quiet=0,sos", "read,read,read,read,read,read,read,read", "alerts=1", "fall=1", "x=,=,,,"};
    return kList[rng.below(uint32_t(sizeof kList / sizeof kList[0]))];
  }
  void task() {
    if (!running) {
      if (sosSlot) {
        sosSlot = false;
        running = runningSos = true;
        curSosReq = sosReq;
        curLeft = netMs();
        return;
      }
      if (jobs.empty()) return;
      cur = jobs.front();
      jobs.pop_front();
      if (cur.gen != gen && cur.job != Job::Ping) return;
      running = true;
      captured = false;
      const bool camera = cur.job == Job::Preview || cur.job == Job::Capture || cur.job == Job::Scan || cur.job == Job::Live;
      curLeft = camera ? (camSilent ? 8000 : rng.range(150, 1200)) : netMs();
      return;
    }
    curLeft = curLeft > 10 ? curLeft - 10 : 0;
    const bool dropped = !runningSos && cur.gen != gen;
    if (curLeft && !(dropped && rng.chance(100))) return;   // a cancelled job ends at its next check
    const uint32_t t = now();
    if (runningSos) {
      running = runningSos = false;
      const ReadResult r = netResult();
      static const agent::SosResult kOdd[] = {agent::SosResult::Partial, agent::SosResult::Failed, agent::SosResult::NotConfigured, agent::SosResult::RateLimited};
      const agent::SosResult a = r == ReadResult::Ok ? agent::SosResult::Sent : r == ReadResult::Network ? agent::SosResult::Network : kOdd[rng.below(4)];
      rt.onSosResult(a, t, curSosReq);
      return;
    }
    if (dropped && cur.job != Job::Ping) { running = false; return; }
    const bool ok = !camSilent && !rng.chance(20);
    switch (cur.job) {
      case Job::Preview:
        running = false;
        if (ok) rt.onPreview(uint8_t(rng.below(256)), t);   // a failure says nothing: the runtime's own limit
        return;
      case Job::Capture:
        if (!captured) {
          captured = true;
          curLeft = netMs();
          rt.onCaptureDone(ok, t);
          running = ok;
          return;
        }
        running = false;
        rt.onAnswer(netResult(), t, rng.chance(300) ? "dir=4" : nullptr);
        return;
      case Job::Agent: {
        running = false;
        const ReadResult r = netResult();
        rt.onAgentReply(r, r == ReadResult::Ok ? actions() : nullptr, r == ReadResult::Ok && rng.chance(950), t, rng.chance(30));
        return;
      }
      case Job::Scan: running = false; rt.onScanFrame(ok, t); return;
      case Job::Glass:
        running = false;
        rt.onGlassResult(netResult(), agent::GlassStatus(rng.below(6)), rng.chance(500) ? "10,-30,120" : nullptr, rng.chance(900), t);
        return;
      case Job::Ping:
        running = false;
        rt.onPingResult(link::Ping(rng.below(8)), t);
        return;
      case Job::Live:
        if (!captured) {
          captured = true;
          curLeft = netMs();
          rt.onLiveFrame(ok, t);
          running = ok;
          return;
        }
        running = false;
        rt.onLiveReply(netResult(), agent::LiveStatus(rng.below(5)), rng.chance(100), uint16_t(rng.below(5000)), rng.chance(200) ? "dir=2" : nullptr, rng.chance(700), t);
        return;
    }
  }
  void requestPreview() override { note("preview", 0); queue(Job::Preview); }
  void requestCapture(const system::CapturePlan&, UploadTarget t) override { note("capture", int(t)); queue(Job::Capture); }
  void cancelRead() override { ++gen; }
  void sendAgentText(const char*) override { note("ask", 0); if (!queue(Job::Agent)) agentLost = true; }
  bool agentLost = false, scanLost = false, liveLost = false, glassLost = false;   // the sketch's *FailPending flags
  void requestScanFrame(uint8_t i) override { if (!queue(Job::Scan, i)) scanLost = true; }
  void sendGlassScan(uint8_t n, const char*, const char*) override { note("glass", n); if (!queue(Job::Glass)) glassLost = true; }
  void discardScan() override { scanLost = glassLost = false; ++gen; }
  void requestLiveFrame() override { note("live", 0); if (!queue(Job::Live)) liveLost = true; }
  void pingServer() override { note("ping", 0); queue(Job::Ping); }
  void lost() {
    const uint32_t t = now();
    if (agentLost) { agentLost = false; if (rt.readState() == ReadState::AgentWait) rt.onAgentReply(ReadResult::Memory, nullptr, false, t); }
    if (scanLost) { scanLost = false; rt.onScanFrame(false, t); }
    if (liveLost) { liveLost = false; rt.onLiveFrame(false, t); }
    if (glassLost) { glassLost = false; rt.onGlassResult(ReadResult::Memory, agent::GlassStatus::Unavailable, nullptr, false, t); }
  }

  // ---- the rest of the sketch ----
  bool listening = false;
  bool startListening() override { listening = board != Board::V82 && !rng.chance(30); note("listen", listening); return listening; }
  void stopListening(bool send) override { listening = false; if (send && !queue(Job::Agent)) agentLost = true; }
  void motor(uint16_t) override {}
  void setVolume(system::VolumeLevel) override {}
  void drumTo(float) override { drumLeft = 300; }
  void drumStop() override { drumLeft = 0; }
  uint32_t drumLeft = 0;
  void savePrefs(const PocPrefs&) override { note("save", 0); }
  bool phoneAnswers = true;
  uint32_t phoneDueRel = 0;
  void bleEvent(const uint8_t p[8]) override {
    if (!protocol::isValidBleEventPacket(p, 8)) fail("bad event");
    if (BleEvent(p[1]) != BleEvent::Status) note("event", p[1] * 256 + p[6]);
    if (BleEvent(p[1]) == BleEvent::SosTriggered) ++sosEvents;
    if (BleEvent(p[1]) == BleEvent::SosTriggered || BleEvent(p[1]) == BleEvent::FallConfirmed) {
      alarmNow = true;
      phoneHasIt = false;
      if (s.phoneConnected && phoneAnswers) phoneDueRel = rel + rng.range(200, 20000);
    }
  }
  bool bleAccepted() override { return s.phoneConnected; }
  uint32_t kept = 0, ids = 0;
  void keepSos(uint32_t r) override { kept = r; }
  uint32_t newSosId() override { return ++ids; }
  void sendSos(agent::SosKind k) override { note("sos", int(k)); note("event", int(rt.sosId())); sosSlot = true; sosReq = rt.sosRequest(); triedRel = rel; }
  bool startUpdate() override { return false; }
  bool startPulse() override { return board == Board::Module && rng.chance(500); }
  bool startLocate() override { return board != Board::Voice; }

  // ---- invariants ----
  static bool told(Prompt p) {
    switch (p) {
      case Prompt::SosSent: case Prompt::SosNoPhone: case Prompt::SosSentServer: case Prompt::SosFailed: case Prompt::SosNotConfigured:
      case Prompt::SosCancelled: case Prompt::SosRateLimited: return true;
      default: return false;
    }
  }
  bool sosTold = false;
  SosState sosWas = SosState::Idle;
  ReadState readWas = ReadState::Idle;
  uint32_t sosSinceRel = 0, readSinceRel = 0, chordRel = 0;
  bool read = false, stop = false;
  void check() {
    const SosState so = rt.sosState();
    if ((so != SosState::Idle && sosWas == SosState::Idle) || alarmNow) sosSinceRel = rel;   // a new alarm starts its tries anew
    alarmNow = false;
    if (so == SosState::Idle && sosWas != SosState::Idle && !sosTold) fail("an SOS ended without a word");
    if (so == SosState::Idle) sosTold = false;
    if (so != SosState::Idle && rel - sosSinceRel > 200000) fail("an SOS that never ends");
    sosWas = so;
    sawLate(so);
    const ReadState r = rt.readState();
    if (r != readWas) { readWas = r; readSinceRel = rel; }
    if (r != ReadState::Idle && rel - readSinceRel > 100000) fail("a state that never ends");
    if (sounds.size() > 12) fail("sound queue");
  }

  // The slow phase. `patient`: a wearer who waits, without STOP and with whatever the network is at that moment; else the day's
  // random keys and network go on, and end most of them early.
  bool lateWas = false, patient = false, phoneHasIt = false;
  uint32_t lateSinceRel = 0, triedRel = 0, wifiSinceRel = 0;
  unsigned lates = 0, latesOver = 0, latesSent = 0;
  void sawLate(SosState so) {
    const bool late = rt.sosLate();
    if (!s.wifiReady) wifiSinceRel = rel;
    if (late && !s.sosIds) fail("slow tries to a server that would send each of them on");
    if (late && !lateWas) { ++lates; lateSinceRel = triedRel = rel; patient = rng.chance(500); }
    if (late) {
      if (so != SosState::Idle) fail("quick and slow tries at once");
      if (!kept) fail("slow tries that a reset would forget");
      if (rel - lateSinceRel > 1831000) fail("slow tries that never end");
      if (rel - triedRel > 240000 && rel - wifiSinceRel > 240000) fail("slow tries that stopped");
    } else if (lateWas) {
      // a new alarm takes its place; what the phone has was told when it had it
      if (so == SosState::Idle && !lateTold && !phoneHasIt) fail("the slow tries ended without a word");
      if (rel - lateSinceRel >= 1790000) ++latesOver;
      if (sentNow) ++latesSent;
      patient = false;
    }
    if (!late && so == SosState::Idle && kept) fail("a record of an SOS that is over");
    lateWas = late;
    lateTold = sentNow = false;
  }
  bool lateTold = false, sentNow = false;

  // ---- a day ----
  uint32_t nextRel = 0, keyUntilRel = 0, fallRel = 0, dockUntilRel = 0;
  int fallPhase = 0;
  bool walking = false, quietPhase = false;
  uint32_t clockAtRel = 0, localBase = 0;
  float caseC = 31.0f, chipC = 40.0f;
  void begin() {
    PocConfig c;
    c.profile = system::UserProfileKind(rng.below(4));
    c.micPresent = board != Board::V82;
    c.tofPresent = rng.chance(300);
    c.wifiCount = uint8_t(rng.range(1, 2));
    c.contacts = uint8_t(rng.below(3));
    c.quiet = rng.chance(150);
    c.cloudConsent = rng.chance(700);
    c.fallMode = rng.chance(700) ? FallMode::On : FallMode::Profile;
    c.soundWatch = rng.chance(400);
    c.setupAtBoot = rng.chance(50);
    c.keptSos = rng.chance(50) ? rng.below(256) | rng.below(2) << 20 : 0u;
    c.alarms.slot[0].spec = rng.chance(500) ? int32_t(rng.below(1440) + 1440 * 127) : 0;
    c.armControl = rng.chance(200);
    c.wakeWord = board == Board::Module && rng.chance(300);
    if (board == Board::Module) { closedCase(c); c.chargeWatch = c.hasCaptureLed = true; c.pulsePresent = rng.chance(500); }
    speakerDead = rng.chance(40) || mute;   // every fourth seed for certain, so that the four of a plain run have one
    s.wifiReady = rng.chance(800);
    s.sosIds = rng.chance(900);
    s.phoneConnected = rng.chance(300);
    s.cellMv = 3900;
    s.keysDirect = board == Board::Module;
    s.wearSensor = board == Board::V82 && rng.chance(600);
    s.wearIr = 60000;
    clockAtRel = rng.chance(200) ? UINT32_MAX : rng.below(600000);
    localBase = 29980620u + rng.below(60);   // the last hour of 2026 in Turkey (local minutes since 1970)
    rt.begin(now(), c);
  }
  void act() {
    if (quietPhase) return;
    const uint32_t t = now();
    const uint32_t what = rng.below(34);
    if (patient && ((what >= 8 && what <= 12) || what == 14 || what == 17 || what == 22)) { nextRel = rel + rng.range(10, 30000); return; }
    switch (what) {
      case 0: case 1: case 2: case 3: case 4: case 5: read = true; keyUntilRel = rel + rng.range(30, 300); nextRel = keyUntilRel + rng.range(20, 9000); return;
      case 6: case 7: read = true; keyUntilRel = rel + rng.range(300, 4000); nextRel = keyUntilRel + rng.range(20, 6000); return;
      case 8: case 9: case 10: stop = true; keyUntilRel = rel + rng.range(30, 1500); nextRel = keyUntilRel + rng.range(20, 3000); return;
      case 11: read = stop = true; keyUntilRel = rel + rng.range(100, 5000); nextRel = keyUntilRel + rng.range(20, 60000); return;
      case 12: s.wifiReady = !s.wifiReady; s.wifiRssi = int8_t(s.wifiReady ? -60 : 0); break;
      case 13: s.phoneConnected = !s.phoneConnected; phoneAnswers = rng.chance(700); break;
      case 14: serverUp = rng.chance(700); break;
      case 15: camSilent = rng.chance(300); break;
      case 16: walking = !walking; break;
      case 17: fallRel = rel; fallPhase = 1; break;
      case 18: s.docked = board == Board::Module && !s.docked; break;
      case 19: caseC = rng.chance(500) ? float(rng.range(28, 38)) : float(rng.range(39, 43)); break;
      case 20: chipC = rng.chance(600) ? float(rng.range(35, 45)) : float(rng.range(46, 75)); break;
      case 21: s.cellMv = rng.chance(150) ? 0 : uint16_t(rng.range(3300, 4200)); break;
      case 22: {
        uint8_t p[4];
        protocol::packBleCommand(BleCommand(rng.below(25)), uint8_t(rng.next()), p);
        if (rng.chance(100)) p[rng.below(4)] ^= uint8_t(1u << rng.below(8));
        if (s.phoneConnected) rt.onBleCommand(p, 4, t);
        break;
      }
      case 23: if (board != Board::V82) rt.onSoundAlert(sensors::SoundAlert(rng.below(14)), t); break;
      case 24: if (board == Board::Module) rt.onWakeWord(t); break;
      case 25: if (rt.setupWindowOpen(t)) rt.onSetupResult(agent::SetupCode(rng.below(7)), t); break;
      case 26: s.locValid = s.gpsFix = !s.locValid; break;
      case 27: answerMs = rng.range(300, 60000); break;
      case 28: s.wearIr = rng.chance(700) ? 60000 : 2000; break;
      case 29: s.tof = sensors::TofSample{uint16_t(rng.range(100, 3500)), uint8_t(rng.chance(200) ? 4 : 0)}; break;
      default: break;
    }
    nextRel = rel + rng.range(10, 30000);
  }
  void tick() {
    rel += 10;
    if (keyUntilRel && rel >= keyUntilRel) { read = stop = false; keyUntilRel = 0; }
    if (rel >= nextRel) act();
    if (phoneDueRel && rel >= phoneDueRel) {
      phoneDueRel = 0;
      uint8_t p[4];
      protocol::packBleCommand(rng.chance(600) ? BleCommand::SosSent : BleCommand::SosFailed, uint8_t(rng.next()), p);
      if (s.phoneConnected) {
        if (rt.onBleCommand(p, 4, now())) sosTold = lateTold = true;   // in quiet mode the phone's answer is felt, not heard
      }
    }
    speaker();
    task();
    lost();
    s.keyFresh = true;
    s.keys = {read, stop};
    s.keyRaw = int16_t(read && stop ? 2200 : read ? 13200 : stop ? 2400 : 26400);
    s.imuFresh = rel % 20 == 0;
    int16_t z = 1000;
    float g = 2.0f;
    if (walking) { z = int16_t(1000 + 260 * std::sin(double(rel) * 0.0113)); g = 40.0f; }
    if (fallPhase) {
      const uint32_t since = rel - fallRel;
      if (since < 400) z = 80;
      else if (since < 460) z = 6000;
      else if (since < 30000) { z = 1000; g = 1.0f; }
      else fallPhase = 0;
    }
    s.azMg = z;
    s.gyroDps = s.gxDps = g;
    s.imuTempC = s.caseTempC = caseC;
    s.chipTempC = board == Board::Module ? chipC : NAN;
    s.wearFresh = rel % 250 == 0;
    s.tofFresh = rel % 50 == 0;
    s.cellFresh = rel % 1000 == 0;
    s.micFresh = listening && rel % 20 == 0;
    s.micLevel = uint16_t(rng.chance(500) ? 900 : 60);
    s.clockValid = rel >= clockAtRel;
    s.localMin = s.clockValid ? localBase + rel / 60000u : 0;
    s.hour24 = uint8_t(s.localMin / 60u % 24u);
    s.minute = uint8_t(s.localMin % 60u);
    drumLeft = drumLeft > 10 ? drumLeft - 10 : 0;
    s.drumMoving = drumLeft > 0;
    s.audioBusy = !sounds.empty();
    s.netBusy = running;
    // two keys held for four seconds: an alarm runs, or one just ended (counted from a moment without keys)
    if (read && stop) { if (!chordRel) { chordRel = rel; chordSos = sosEvents; } }
    rt.step(now(), s);
    if (chordRel && rel - chordRel == 4000 && !rt.calibrating() && sosEvents == chordSos && rt.sosState() == SosState::Idle && !sosTold)
      fail("two keys held, no alarm");
    if (!(read && stop)) chordRel = 0;
    check();
  }
  unsigned sosEvents = 0, chordSos = 0;
  bool alarmNow = false;

  void day(uint32_t minutes) {
    begin();
    while (rel < minutes * 60000u && fault.empty()) tick();
    // 3: nobody touches it any more, everything works
    quietPhase = true;
    read = stop = false;
    keyUntilRel = 0;
    walking = false; fallPhase = 0; serverUp = s.wifiReady = true; camSilent = false; caseC = 31.0f; chipC = 38.0f; s.cellMv = 3900; s.docked = false;
    s.tof = sensors::TofSample{3500, 0};
    const uint32_t end = rel;
    for (uint32_t i = 0; i < 90000 && fault.empty(); ++i) tick();      // 15 minutes: a live look ends after ten
    const uint32_t settled = rel;
    size_t before = log.size();
    for (uint32_t i = 0; i < 30000 && fault.empty(); ++i) tick();      // five more
    unsigned lines = 0;
    for (size_t i = before; i < log.size(); ++i) lines += log[i] == '\n';
    if (fault.empty() && lines > 60) fail("it does not fall silent");
    if (fault.empty() && rt.readState() != ReadState::Idle) fail("still busy after a quiet quarter of an hour");
    (void)end; (void)settled;
  }
};

std::string tlv(uint8_t type, const std::string& v) { return std::string{char(type), char(v.size()), char(v.size() >> 8)} + v; }

// Empty: every parser kept its promises.
std::string fuzzParsers(uint32_t seed, uint32_t rounds) {
  static const std::string kGood[] = {
      "vol=60,profile=yetiskin,look,remind=15,sounds=511,live=look,sos,stop,dir=9",
      "45:80:s;-30:150:l;90:0:s",
      "$GPRMC,235959.00,A,4100.1234,N,02858.5678,E,0.1,,311226,,,A*00",
      "$GNGGA,000001.00,4100.1234,N,02858.5678,E,1,08,1.02,35.0,M,37.0,M,,*00",
      std::string("RST1") + tlv(0x01, "ev") + tlv(0x02, "parola123") + tlv(0x10, "https://192.168.1.2") + tlv(0x25, "Ay\xc5\x9f" "e"),
  };
  {
    agent::SetupData d;
    const std::string& b = kGood[4];
    if (agent::parseSetupBlob(reinterpret_cast<const uint8_t*>(b.data()), b.size(), d) != agent::SetupCode::Ok) return "the good set-up is refused";
  }
  Rng rng(seed);
  for (uint32_t n = 0; n < rounds; ++n) {
    std::string t = rng.chance(100) ? std::string(rng.below(80), char(rng.next())) : kGood[rng.below(5)];
    for (uint32_t k = rng.below(5); k; --k) {
      const size_t at = rng.below(uint32_t(t.size() + 1));
      switch (rng.below(5)) {
        case 0: if (at < t.size()) t[at] = char(rng.next()); break;
        case 1: t.resize(at); break;
        case 2: t.insert(at, rng.below(40), char(rng.range(32, 126))); break;
        case 3: t.insert(at, kGood[rng.below(5)]); break;
        default: if (at < t.size()) t.erase(at, rng.range(1, 6)); break;
      }
    }
    const size_t star = t.find('*');
    if (t[0] == '$' && star != std::string::npos && rng.chance(700)) {   // with the right sum, or nothing gets past it
      uint8_t sum = 0;
      for (size_t i = 1; i < star; ++i) sum ^= uint8_t(t[i]);
      char hex[3];
      std::snprintf(hex, sizeof hex, "%02X", sum);
      t = t.substr(0, star + 1) + hex;
    }
    const std::vector<char> raw(t.begin(), t.end());       // exactly t.size() bytes, no 0 behind them
    const std::vector<char> text(t.c_str(), t.c_str() + t.size() + 1);
    if (agent::parseActions(raw.data(), raw.size()).count > agent::kMaxActions) return "too many actions";
    if (agent::parseGlassTargets(text.data()).count > agent::kGlassMaxTargets) return "too many targets";
    NmeaUtc u;
    if (parseRmc(raw.data(), raw.size(), u) && (u.month < 1 || u.month > 12 || u.day < 1 || u.day > 31 || u.hour > 23 || u.minute > 59 || u.second > 60))
      return "a time that does not exist: " + t;
    NmeaFix f;
    if (parseGga(raw.data(), raw.size(), f) && f.posValid && (std::abs(f.latE7) > 900000000 || std::abs(int64_t(f.lonE7)) > 1800000000)) return "not on earth: " + t;
    agent::SetupData d;
    if (agent::parseSetupBlob(reinterpret_cast<const uint8_t*>(raw.data()), raw.size(), d) == agent::SetupCode::Ok) {
      if (d.v.wifiCount > 3) return "too many networks";
      if (std::memchr(d.v.name, 0, sizeof d.v.name) == nullptr) return "a name without an end";
    }
    uint8_t entry[8];
    for (uint8_t& b : entry) b = rng.chance(600) ? 0 : uint8_t(rng.next());
    pack::Span sp;
    const size_t file = rng.below(700000);
    if (pack::parseEntry(entry, file, 134, 65536, sp) && (sp.length > 65536 || size_t(sp.offset) + sp.length > file)) return "a clip outside the pack";
  }
  return "";
}

}  // namespace

int main(int argc, char** argv) {
  const uint32_t first = argc > 1 ? uint32_t(std::atoi(argv[1])) : 19;   // 20 finds a lost end of speech; in 19 and 22 the slow tries of an SOS last to their end
  const uint32_t seeds = argc > 2 ? uint32_t(std::atoi(argv[2])) : 4;
  const uint32_t minutes = argc > 3 ? uint32_t(std::atoi(argv[3])) : 50;
  unsigned bad = 0, lates = 0, over = 0, sent = 0;
  const std::string wrong = fuzzParsers(first, 60000);
  if (!wrong.empty()) {
    std::fprintf(stderr, "parsers: %s\n", wrong.c_str());
    return 1;
  }
  for (uint32_t seed = first; seed < first + seeds; ++seed) {
    const Board b = Board(seed % 3);
    std::string logs[3];
    const uint32_t starts[3] = {1000u, 0x80000000u - 20u * 60000u, 0u - 20u * 60000u};
    for (int k = 0; k < 3; ++k) {
      World w(seed, b, starts[k]);
      w.day(minutes);
      if (!w.fault.empty()) {
        std::fprintf(stderr, "seed %u board %d start %d: %s\n", unsigned(seed), int(b), k, w.fault.c_str());
        size_t cut = w.log.size();
        for (int n = 0; n < 25 && cut; ++n) cut = w.log.rfind('\n', cut - 1) == std::string::npos ? 0 : w.log.rfind('\n', cut - 1);
        std::fprintf(stderr, "%s\n", w.log.c_str() + cut);
        ++bad;
        break;
      }
      logs[k] = w.log;
      lates += w.lates; over += w.latesOver; sent += w.latesSent;
      if (k && logs[k] != logs[0]) {
        size_t i = 0;
        while (i < logs[k].size() && i < logs[0].size() && logs[k][i] == logs[0][i]) ++i;
        i = logs[0].rfind('\n', i);
        i = i == std::string::npos ? 0 : i + 1;
        const size_t from = i > 400 ? logs[0].find('\n', i - 400) + 1 : 0;
        std::fprintf(stderr, "seed %u board %d: start %d differs after\n%s---\n%.80s\n--- not\n%.80s\n", unsigned(seed), int(b), k,
                     logs[0].substr(from, i - from).c_str(), logs[0].c_str() + i, logs[k].c_str() + i);
        ++bad;
        break;
      }
    }
  }
  if (bad) {
    std::fprintf(stderr, "%u of %u seeds failed\n", bad, unsigned(seeds));
    return 1;
  }
  std::printf("poc_soak_test: %u seeds, %u simulated minutes each, three start times: OK (slow SOS phases %u: %u sent, %u to the last minute)\n",
              unsigned(seeds), unsigned(minutes), lates, sent, over);
}
