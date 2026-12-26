// Host ASan/UBSan test for the everyday-assist layer added on 5 December 2026:
// staged waiting feedback, wrist fall detection with a cancelable pre-alarm, the silent haptic
// clock, low-light capture planning + visibility beacon, and age/experience profiles.
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>
#include "../../firmware/haptics/HapticClock.h"
#include "../../firmware/health/FallDetector.h"
#include "../../firmware/system/AnswerWait.h"
#include "../../firmware/system/LowLightAssist.h"
#include "../../firmware/system/UserProfile.h"

namespace {
using namespace rehber;

// ---------------------------------------------------------------- AnswerWait
struct WaitLog {
  std::vector<std::pair<uint32_t, system::WaitCue>> cues;
  uint32_t firstAt(system::WaitCue c) const {
    for (const auto& e : cues) if (e.second == c) return e.first;
    return UINT32_MAX;
  }
  int count(system::WaitCue c) const {
    int n = 0;
    for (const auto& e : cues) n += e.second == c;
    return n;
  }
};

WaitLog runWait(system::WaitTiming timing, uint32_t startMs, uint32_t forMs) {
  system::AnswerWait w(timing);
  WaitLog log;
  assert(w.start(startMs) == system::WaitCue::Ack);
  for (uint32_t dt = 100; dt <= forMs; dt += 100) {
    const system::WaitCue c = w.poll(startMs + dt);
    if (c != system::WaitCue::None) log.cues.push_back({dt, c});
    if (c == system::WaitCue::Timeout) break;
  }
  return log;
}

void testAnswerWait() {
  using system::WaitCue;
  using system::WaitTiming;
  static_assert(WaitTiming::standard().valid() && WaitTiming::guided().valid() &&
                WaitTiming::concise().valid() && WaitTiming::cellularRead().valid());

  // A fast answer hears the acknowledgement and nothing else.
  {
    system::AnswerWait w;
    assert(w.start(1000) == WaitCue::Ack);
    for (uint32_t t = 1050; t < 1900; t += 50) assert(w.poll(t) == WaitCue::None);
    assert(w.finish(1900) == 900 && !w.active());
    assert(w.poll(9000) == WaitCue::None);
  }
  // Stages arrive in order; every spoken cue exactly once; ticks keep clear of speech.
  {
    const WaitLog log = runWait(WaitTiming::standard(), 0, 30000);
    assert(log.firstAt(WaitCue::Tick) == 1000);
    assert(log.firstAt(WaitCue::Filler) == 2500);
    assert(log.firstAt(WaitCue::StillWorking) == 6000);
    assert(log.firstAt(WaitCue::SlowHint) == 10000);
    assert(log.firstAt(WaitCue::Timeout) == 20000);
    assert(log.count(WaitCue::Filler) == 1 && log.count(WaitCue::StillWorking) == 1);
    assert(log.count(WaitCue::SlowHint) == 1 && log.count(WaitCue::Timeout) == 1);
    assert(log.count(WaitCue::Tick) >= 6);
    uint32_t lastSpeech = 0;
    bool spoke = false;
    for (const auto& e : log.cues) {
      if (system::isSpoken(e.second)) { lastSpeech = e.first; spoke = true; }
      else if (e.second == WaitCue::Tick && spoke) assert(e.first - lastSpeech >= system::AnswerWait::kSpeechHoldMs);
    }
  }
  // The same schedule across a uint32 millisecond wrap.
  {
    const WaitLog log = runWait(WaitTiming::standard(), UINT32_MAX - 3000u, 30000);
    assert(log.firstAt(WaitCue::Filler) == 2500 && log.firstAt(WaitCue::Timeout) == 20000);
    assert(log.count(WaitCue::Filler) == 1);
  }
  // Expert: ticks only. Guided: words sooner, more patience. LTE read: longest patience.
  {
    const WaitLog expert = runWait(WaitTiming::concise(), 0, 6900);
    assert(expert.count(WaitCue::Filler) == 0 && expert.count(WaitCue::StillWorking) == 0);
    assert(expert.count(WaitCue::Tick) >= 3);
    const WaitLog guided = runWait(WaitTiming::guided(), 0, 30000);
    assert(guided.firstAt(WaitCue::Filler) == 1800 && guided.firstAt(WaitCue::Timeout) == 25000);
    const WaitLog lte = runWait(WaitTiming::cellularRead(), 0, 40000);
    assert(lte.firstAt(WaitCue::Filler) == 2000 && lte.firstAt(WaitCue::Timeout) == 30000);
  }
  // A late poll gets only the current stage, never a backlog of stale phrases.
  {
    system::AnswerWait w;
    w.start(0);
    assert(w.poll(11000) == WaitCue::SlowHint);
    for (uint32_t t = 11100; t < 14000; t += 100) {
      const WaitCue c = w.poll(t);
      assert(c == WaitCue::None || c == WaitCue::Tick);
    }
  }
  // An invalid timing falls back to the standard one instead of misbehaving.
  {
    system::AnswerWait w(WaitTiming{1000, 0, 500, 400, 300, 200, true});
    w.start(0);
    assert(w.poll(2500) == WaitCue::Filler);
  }
  // Taps and wording.
  assert(system::tactonFor(WaitCue::Ack) == haptics::TactonId::ReadAccepted);
  assert(system::tactonFor(WaitCue::Tick) == haptics::TactonId::WorkingTick);
  assert(system::tactonFor(WaitCue::Timeout) == haptics::TactonId::ReadFailed);
  assert(system::tactonFor(WaitCue::Filler) == haptics::TactonId::None);
  for (int task = 0; task < 4; ++task) {
    for (int cue = 0; cue <= 6; ++cue) {
      const char* p = system::promptFor(static_cast<WaitCue>(cue), static_cast<system::WaitTask>(task));
      assert((std::strlen(p) > 0) == system::isSpoken(static_cast<WaitCue>(cue)));
    }
    assert(std::strstr(system::promptFor(WaitCue::SlowHint, static_cast<system::WaitTask>(task)),
                       "durdurma tuşuna bas") != nullptr);
  }
}

// ---------------------------------------------------------------- FallDetector
// Synthetic 50 Hz wrist traces (milli-g magnitude).
struct Trace {
  std::vector<uint16_t> mg;
  void hold(uint16_t value, uint32_t ms) { for (uint32_t i = 0; i < ms / 20; ++i) mg.push_back(value); }
  void still(uint32_t ms) {  // lying or resting: 1 g with sensor noise
    for (uint32_t i = 0; i < ms / 20; ++i) mg.push_back(uint16_t(1000 + ((i * 37u) % 41u) - 20));
  }
  void walk(uint32_t ms) {  // arm swing: about +-400 mg at 2 Hz
    for (uint32_t i = 0; i < ms / 20; ++i)
      mg.push_back(uint16_t(1000.0 + 400.0 * std::sin(2.0 * 3.14159265358979 * 2.0 * (i * 0.02))));
  }
  void fall() {
    hold(300, 300);   // free fall
    hold(3600, 60);   // impact
    hold(1700, 80);   // bounce
    hold(600, 60);
    hold(1300, 100);
  }
};

struct FallRun {
  int suspected = 0, ticks = 0, cancelled = 0, confirmed = 0;
  uint32_t suspectedAtMs = 0, confirmedAtMs = 0;
};

FallRun runFall(health::FallDetector& d, const Trace& tr, uint32_t t0, bool worn, int cancelAtSample = -1) {
  FallRun r;
  for (size_t i = 0; i < tr.mg.size(); ++i) {
    const uint32_t now = t0 + uint32_t(i) * 20u;
    if (int(i) == cancelAtSample && d.cancel() == health::FallEvent::Cancelled) ++r.cancelled;
    switch (d.update(now, tr.mg[i], worn)) {
      case health::FallEvent::Suspected: ++r.suspected; r.suspectedAtMs = uint32_t(i) * 20u; break;
      case health::FallEvent::CountdownTick: ++r.ticks; break;
      case health::FallEvent::Confirmed: ++r.confirmed; r.confirmedAtMs = uint32_t(i) * 20u; break;
      default: break;
    }
  }
  return r;
}

void testFallDetector() {
  using health::FallConfig;
  using health::FallDetector;
  // 1. A real fall: free fall, impact, then lying still -> pre-alarm, countdown ticks, SOS.
  {
    Trace tr; tr.walk(3000); tr.fall(); tr.still(45000);
    FallDetector d;
    const FallRun r = runFall(d, tr, 0, true);
    assert(r.suspected == 1 && r.confirmed == 1 && r.cancelled == 0);
    // impact at ~3.3 s; settle 1.5 s + stillness 4 s -> suspected about 5.5-6.5 s after the hit
    assert(r.suspectedAtMs >= 3300 + 5500 && r.suspectedAtMs <= 3300 + 6500);
    assert(r.confirmedAtMs - r.suspectedAtMs >= 30000 && r.confirmedAtMs - r.suspectedAtMs <= 30040);
    assert(r.ticks == 5);  // every 5 s during the 30 s countdown
    assert(d.state() == health::FallState::Idle);
  }
  // 2. Same fall, wearer is fine and presses STOP during the countdown -> no SOS.
  {
    Trace tr; tr.walk(3000); tr.fall(); tr.still(45000);
    FallDetector d;
    const FallRun r = runFall(d, tr, 0, true, int((3300 + 6500 + 8000) / 20));
    assert(r.suspected == 1 && r.cancelled == 1 && r.confirmed == 0);
    assert(d.cancel() == health::FallEvent::None);  // nothing left to cancel
  }
  // 2b. The falling wrist hits the key: before the question is asked there is nothing to cancel, and the fall is not forgotten.
  for (int at = 3300 / 20; at < (3300 + 5400) / 20; at += 10) {
    Trace tr; tr.walk(3000); tr.fall(); tr.still(45000);
    FallDetector d;
    const FallRun r = runFall(d, tr, 0, true, at);
    assert(r.cancelled == 0 && r.suspected == 1 && r.confirmed == 1);
  }
  // 3. Across a uint32 clock wrap.
  {
    Trace tr; tr.walk(3000); tr.fall(); tr.still(45000);
    FallDetector d;
    const FallRun r = runFall(d, tr, UINT32_MAX - 20000u, true);
    assert(r.suspected == 1 && r.confirmed == 1 && r.ticks == 5);
  }
  // 4. Clap / knock on a door: big spike, no free fall, arm keeps moving -> nothing.
  {
    Trace tr; tr.walk(2000); tr.hold(4200, 40); tr.walk(15000);
    FallDetector d;
    assert(runFall(d, tr, 0, true).suspected == 0);
    FallDetector s(FallConfig::sensitive());
    assert(runFall(s, tr, 0, true).suspected == 0);  // stillness guard still holds
  }
  // 5. Hand set down hard on a table, then resting: Standard rejects it (no free fall);
  //    Sensitive asks - the documented price of catching soft falls - and STOP clears it.
  {
    Trace tr; tr.still(2000); tr.hold(3000, 40); tr.still(12000);
    FallDetector d;
    assert(runFall(d, tr, 0, true).suspected == 0);
    FallDetector s(FallConfig::sensitive());
    const FallRun r = runFall(s, tr, 0, true, int(11000 / 20));
    assert(r.suspected == 1 && r.cancelled == 1 && r.confirmed == 0);
  }
  // 6. Bracelet dropped while not worn: full signature, but nobody fell.
  {
    Trace tr; tr.still(1000); tr.fall(); tr.still(45000);
    FallDetector d;
    const FallRun r = runFall(d, tr, 0, false);
    assert(r.suspected == 0 && r.confirmed == 0);
  }
  // 7. Jump or stumble with recovery: free fall and impact, but walking continues.
  {
    Trace tr; tr.walk(2000); tr.fall(); tr.walk(20000);
    FallDetector d;
    assert(runFall(d, tr, 0, true).suspected == 0);
    assert(d.state() == health::FallState::Idle);
  }
  // 8. Sitting down heavily: below both thresholds.
  {
    Trace tr; tr.walk(2000); tr.hold(750, 200); tr.hold(2100, 60); tr.still(15000);
    FallDetector d;
    assert(runFall(d, tr, 0, true).suspected == 0);
  }
  // 9. A soft fall with no clear free fall (sliding off a chair): only Sensitive catches it.
  {
    Trace tr; tr.walk(2000); tr.hold(800, 200); tr.hold(2500, 60); tr.hold(1400, 100); tr.still(45000);
    FallDetector d;
    assert(runFall(d, tr, 0, true).suspected == 0);
    FallDetector s(FallConfig::sensitive());
    const FallRun r = runFall(s, tr, 0, true);
    assert(r.suspected == 1 && r.confirmed == 1);
  }
  // 10. Disabled detector never fires; countdown seconds are reported for the spoken prompt.
  {
    Trace tr; tr.walk(1000); tr.fall(); tr.still(12000);
    FallDetector off;
    off.setEnabled(false);
    assert(runFall(off, tr, 0, true).suspected == 0);
    FallDetector d;
    const FallRun r = runFall(d, tr, 0, true);
    assert(r.suspected == 1 && d.state() == health::FallState::PreAlarm);
    const uint32_t end = uint32_t(tr.mg.size()) * 20u;
    const uint32_t left = d.secondsLeft(end);
    assert(left > 20 && left <= 30);
    assert(std::strlen(health::promptFor(health::FallEvent::Suspected)) > 0);
    assert(std::strlen(health::promptFor(health::FallEvent::CountdownTick)) == 0);
  }
  // 11. New thresholds, or the detector switched off, in the middle of a fall: the fall that has begun is brought to its end.
  // The phone sends its profile at every connection, also to someone who has just fallen beside it. (Until 26 Dec 2026 both
  // threw the fall away without a word.)
  {
    Trace tr; tr.walk(1000); tr.fall(); tr.still(45000);
    for (const bool off : {false, true}) {
      for (const int at : {40, 60, 75, 120, 250, 400, 900}) {   // before it, the free fall, the bounce, stillness, countdown
        FallDetector d(FallConfig::sensitive());
        FallRun r;
        bool changedInFall = false;
        for (size_t i = 0; i < tr.mg.size(); ++i) {
          if (int(i) == at) {
            changedInFall = d.state() != health::FallState::Idle;
            if (off) d.setEnabled(false);
            else d.setConfig(FallConfig::sensitive());
          }
          switch (d.update(uint32_t(i) * 20u, tr.mg[i], true)) {
            case health::FallEvent::Suspected: ++r.suspected; break;
            case health::FallEvent::Confirmed: ++r.confirmed; break;
            default: break;
          }
        }
        assert(changedInFall == (at >= 75));
        assert(r.confirmed == (!off || changedInFall ? 1 : 0) && r.suspected == r.confirmed);
      }
    }
    // switched off: the running one can still be cancelled, and no new one starts after it
    FallDetector d;
    runFall(d, tr, 0, true, 100000);
    Trace again; again.walk(1000); again.fall(); again.still(9000);
    const FallRun first = runFall(d, again, 100000, true);
    assert(first.suspected == 1 && d.state() == health::FallState::PreAlarm);
    d.setEnabled(false);
    assert(!d.enabled() && d.cancel() == health::FallEvent::Cancelled);
    assert(runFall(d, tr, 200000, true).suspected == 0);
  }
}

// ---------------------------------------------------------------- HapticClock
struct RawOut final : haptics::TactonOutput {
  std::vector<uint16_t> writes;
  bool ok = true;
  bool setDrive(uint16_t permille) override {
    writes.push_back(permille);
    return ok;
  }
};

void testHapticClock() {
  using namespace haptics;
  // Every minute of the day encodes to its rounded time and decodes back unambiguously.
  uint32_t longest = 0;
  uint8_t maxSteps = 0;
  for (int h = 0; h < 24; ++h) {
    for (int m = 0; m < 60; ++m) {
      const ClockPattern p = encodeTime(uint8_t(h), uint8_t(m));
      const ClockReading want = roundedReading(uint8_t(h), uint8_t(m));
      const ClockReading got = decodeTime(p);
      assert(got.hour12 == want.hour12 && got.minute == want.minute);
      assert(p.count >= 1 && p.count <= ClockPattern::kMaxSteps);
      assert(p.hourTaps >= 1 && p.hourTaps <= 5 && p.count - p.hourTaps <= 5);
      assert(p.steps[p.count - 1].gapMs == 0);
      longest = durationMs(p) > longest ? durationMs(p) : longest;
      maxSteps = p.count > maxSteps ? p.count : maxSteps;
    }
  }
  assert(maxSteps == 10 && longest < 6000);
  // Rounding: nearest five minutes, carrying into the next hour and across midnight / noon.
  assert(roundedReading(14, 37).hour12 == 2 && roundedReading(14, 37).minute == 35);
  assert(roundedReading(14, 38).minute == 40);
  assert(roundedReading(14, 58).hour12 == 3 && roundedReading(14, 58).minute == 0);
  assert(roundedReading(23, 59).hour12 == 12 && roundedReading(23, 59).minute == 0);
  assert(roundedReading(0, 10).hour12 == 12 && roundedReading(12, 0).hour12 == 12);
  // 7:00 = LONG short short and nothing else; 2:40 = short short | LONG LONG short short.
  {
    const ClockPattern seven = encodeTime(19, 1);
    assert(seven.count == 3 && seven.steps[0].onMs > seven.steps[1].onMs && seven.steps[1].onMs == seven.steps[2].onMs);
    const ClockPattern p = encodeTime(14, 40);
    assert(p.count == 6 && p.hourTaps == 2);
    assert(p.steps[1].gapMs >= 4 * p.steps[0].gapMs);          // group pause is unmistakable
    assert(p.steps[2].onMs >= 3 * p.steps[0].onMs);            // long is >= 3x short
  }
  // Playback: motor on/off per step, off at the end, off on stop and on a stalled poll.
  {
    RawOut out;
    StepSequencePlayer player(out);
    const ClockPattern p = encodeTime(14, 40);
    assert(player.play(p, 0));
    uint32_t onTime = 0, t = 0;
    for (; player.active() && t < 10000; t += 5) {
      player.poll(t);
      if (!out.writes.empty() && out.writes.back() > 0) onTime += 5;
    }
    assert(!player.active() && out.writes.back() == 0);
    int pulses = 0;
    for (size_t i = 0; i < out.writes.size(); ++i) pulses += out.writes[i] > 0;
    assert(pulses == p.count);
    uint32_t wantOn = 0;
    for (uint8_t i = 0; i < p.count; ++i) wantOn += p.steps[i].onMs;
    assert(onTime + 40 >= wantOn && onTime <= wantOn + 40);
    assert(t >= durationMs(p) && t <= durationMs(p) + 50);

    RawOut out2;
    StepSequencePlayer p2(out2);
    assert(p2.play(p, 0));
    p2.poll(50);
    p2.stop();
    assert(!p2.active() && out2.writes.back() == 0);
    assert(p2.play(p, 1000));
    p2.poll(1500);  // main loop stalled 500 ms with the motor on: fail safe
    assert(!p2.active() && out2.writes.back() == 0);
    RawOut bad;
    bad.ok = false;
    StepSequencePlayer p3(bad);
    assert(!p3.play(p, 0) && !p3.active() && bad.writes.back() == 0);
    ClockPattern empty{};
    assert(!p2.play(empty, 0));
  }
}

// ---------------------------------------------------------------- LowLightAssist
void testLowLight() {
  using namespace system;
  // Bright: shoot at once with a short exposure.
  static_assert(planCapture(180, 1000).aid == CaptureAid::None && !planCapture(180, 1000).waitForStill);
  static_assert(planCapture(95, 1000).exposureMs <= 10);
  // Dim: long exposure + steady hand; a little fill light only below luma 55.
  static_assert(planCapture(70, 1000).aid == CaptureAid::HoldSteady && planCapture(70, 1000).ledPermille == 0);
  static_assert(planCapture(45, 1000).ledPermille == 400 && planCapture(45, 250).ledPermille == 250);
  static_assert(planCapture(45, 0).aid == CaptureAid::HoldSteady && planCapture(45, 0).waitForStill);
  // Dark: LED for the shot within the thermal budget; without light, say so instead of shooting.
  static_assert(planCapture(10, 1000).aid == CaptureAid::LedPulse && planCapture(10, 500).ledPermille == 500);
  static_assert(planCapture(10, 0).aid == CaptureAid::AskForLight);
  assert(std::strlen(promptFor(CaptureAid::AskForLight)) > 0 && std::strlen(promptFor(CaptureAid::None)) == 0);
  // Thresholds agree with the existing classifier (Dark < 35 <= Dim < 95 <= Bright).
  for (int luma = 0; luma < 256; ++luma) {
    const CaptureAid aid = planCapture(uint8_t(luma), 1000).aid;
    const AmbientLight amb = classifyAmbientLight(uint8_t(luma));
    assert((amb == AmbientLight::Bright) == (aid == CaptureAid::None));
    assert((amb == AmbientLight::Dark) == (aid == CaptureAid::LedPulse));
  }

  // Stillness gate: fires in the first steady 150 ms, or times out; never blocks.
  {
    StillnessGate g;
    g.begin(0, 1200);
    uint32_t t = 0;
    StillResult r = StillResult::Waiting;
    for (; t < 400; t += 20) { r = g.update(t, uint16_t(1000 + ((t / 20) % 2 ? 250 : -250))); assert(r == StillResult::Waiting); }
    for (; t < 2000 && r == StillResult::Waiting; t += 20) r = g.update(t, 1010);
    assert(r == StillResult::Steady && t >= 400 + 150 && t <= 400 + 150 + 40);
    assert(g.update(t + 500, 1900) == StillResult::Steady);  // latched
    g.begin(5000, 1200);
    r = StillResult::Waiting;
    for (t = 5000; t < 8000 && r == StillResult::Waiting; t += 20) r = g.update(t, uint16_t(1000 + ((t / 20) % 2 ? 250 : -250)));
    assert(r == StillResult::TimedOut && t >= 6200 && t <= 6240);
    StillnessGate fresh;
    assert(fresh.update(0, 1000) == StillResult::TimedOut);  // not begun: never claims "steady"
  }

  // Visibility beacon.
  {
    VisibilityBeacon b;
    BeaconInput in{true, true, true, true, false, 80};
    uint32_t t = 0;
    int lit = 0;
    for (; t < 19900; t += 20) assert(!b.update(t, in));  // dark must persist 20 s first
    for (; t < 30000; t += 20) lit += b.update(t, in);
    assert(b.active() && b.takeChange() && !b.takeChange());
    // 60 ms on per 1000 ms -> 3 of every 50 polls.
    assert(lit >= 3 * 9 && lit <= 3 * 11);
    // Standing still: stays on for a minute (waiting at a crossing), then switches off.
    in.walking = false;
    for (; t < 30000 + 59000; t += 20) b.update(t, in);
    assert(b.active());
    for (; t < 30000 + 62000; t += 20) b.update(t, in);
    assert(!b.active() && b.takeChange());
    // Walking again in the dark: back on at once (dark has persisted all along).
    in.walking = true;
    b.update(t, in);
    assert(b.active());
    // Private mode, low battery, not worn, user opt-out or daylight each switch it off.
    BeaconInput v = in; v.privateMode = true; t += 20; assert(!b.update(t, v) && !b.active());
    t += 20; b.update(t, in); assert(b.active());
    v = in; v.batteryPercent = 19; t += 20; b.update(t, v); assert(!b.active());
    t += 20; b.update(t, in); assert(b.active());
    v = in; v.worn = false; t += 20; b.update(t, v); assert(!b.active());
    t += 20; b.update(t, in); assert(b.active());
    v = in; v.enabledByUser = false; t += 20; b.update(t, v); assert(!b.active());
    t += 20; b.update(t, in); assert(b.active());
    v = in; v.dark = false; t += 20; b.update(t, v); assert(!b.active());
    // Light again -> the 20 s dark hold starts over.
    t += 20; b.update(t, in); assert(!b.active());
    // Never on for someone who has not walked at all (sitting in a dark room).
    VisibilityBeacon idle;
    BeaconInput sit{true, true, false, true, false, 80};
    for (uint32_t k = 0; k < 120000; k += 50) assert(!idle.update(k, sit));
  }
}

// ---------------------------------------------------------------- UserProfile
void testUserProfile() {
  using namespace system;
  constexpr UserProfileSettings child = settingsFor(UserProfileKind::Child);
  constexpr UserProfileSettings standard = settingsFor(UserProfileKind::Standard);
  constexpr UserProfileSettings senior = settingsFor(UserProfileKind::Senior);
  constexpr UserProfileSettings expert = settingsFor(UserProfileKind::Expert);
  // Standard is exactly today's default behaviour.
  static_assert(standard.ux.doublePressWindowMs == BlindUxConfig{}.doublePressWindowMs);
  static_assert(standard.speechRateWpm == 165 && standard.hapticScalePermille == 1000 && !standard.fallDetection);
  // Senior: slower/louder speech, wider double press, stronger taps, sensitive fall alarm.
  static_assert(senior.speechRateWpm < standard.speechRateWpm && senior.defaultVolume == VolumeLevel::High);
  static_assert(senior.ux.doublePressWindowMs > standard.ux.doublePressWindowMs);
  static_assert(senior.hapticScalePermille > 1000 && senior.fallDetection && !senior.fall.requireFreeFall);
  static_assert(senior.wait.fillerMs < standard.wait.fillerMs && senior.wait.timeoutMs > standard.wait.timeoutMs);
  // Child: capped volume, lighter taps, no fall alarm, guardian told on SOS.
  static_assert(child.maxVolume == VolumeLevel::Medium && child.hapticScalePermille < 1000);
  static_assert(!child.fallDetection && child.notifyGuardianOnSos && child.verbosity == PromptVerbosity::Guided);
  // Expert: fastest keys, concise, ticks instead of fillers.
  static_assert(expert.ux.doublePressWindowMs < standard.ux.doublePressWindowMs && expert.ux.emitPreWarm);
  static_assert(!expert.wait.spokenFiller && expert.verbosity == PromptVerbosity::Concise);
  static_assert(child.wait.valid() && standard.wait.valid() && senior.wait.valid() && expert.wait.valid());

  // Applying a profile keeps wrist side and audio route.
  BlindUserPreferences prefs;
  prefs.wrist = WristSide::Right;
  prefs.audioRoute = AudioRoute::OpenEarBluetooth;
  applyProfile(UserProfileKind::Senior, prefs);
  assert(prefs.speechRateWpm == 140 && prefs.volume == VolumeLevel::High);
  assert(prefs.wrist == WristSide::Right && prefs.audioRoute == AudioRoute::OpenEarBluetooth);
  // A child cannot reach the loudest step by cycling the volume.
  applyProfile(UserProfileKind::Child, prefs);
  for (int i = 0; i < 7; ++i) assert(cycleVolumeCapped(prefs, child.maxVolume) != VolumeLevel::High);
  // Haptic scaling saturates at full drive.
  static_assert(scaleHaptic(650, 1250) == 812 && scaleHaptic(900, 1250) == 1000 && scaleHaptic(1000, 850) == 850);
  // The senior double-press window really accepts a slow second press that Standard would miss.
  {
    BlindButtonUx slow(senior.ux), normal(standard.ux);
    UserAction a = UserAction::None, b = UserAction::None;
    for (uint32_t t = 0; t <= 1600; t += 10) {
      const bool down = (t >= 100 && t < 200) || (t >= 700 && t < 800);  // second release 600 ms after the first
      const UserAction x = slow.poll(down, false, t), y = normal.poll(down, false, t);
      if (x != UserAction::None) a = x;
      if (y != UserAction::None) b = y;
    }
    assert(a == UserAction::RepeatLastRead && b == UserAction::ReadOrCapture);
  }
}
}  // namespace

int main() {
  testAnswerWait();
  testFallDetector();
  testHapticClock();
  testLowLight();
  testUserProfile();
  std::puts("daily_assist_test: OK");
  return 0;
}
