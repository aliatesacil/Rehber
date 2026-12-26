#include "../../firmware/sensors/MemsMicProfile.h"
#include "../../firmware/sensors/SoundAlertDetector.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <initializer_list>
#include <vector>

using namespace rehber::sensors;
using namespace rehber::haptics;

namespace {

constexpr float kPi = 3.14159265358979323846f;

std::vector<int16_t> synthTone(float freqHz, float amp, size_t frames, float freq2Hz = 0.f,
                               float amp2 = 0.f) {
  std::vector<int16_t> out(frames * SoundAlertDetector::kFrameSamples);
  for (size_t i = 0; i < out.size(); ++i) {
    const float t = float(i) / float(SoundAlertDetector::kSampleRateHz);
    float v = amp * std::sin(2.0f * kPi * freqHz * t);
    if (freq2Hz > 0.f) v += amp2 * std::sin(2.0f * kPi * freq2Hz * t);
    if (v > 32000.f) v = 32000.f;
    if (v < -32000.f) v = -32000.f;
    out[i] = int16_t(v);
  }
  return out;
}

SoundAlert runBuffer(SoundAlertDetector& det, const std::vector<int16_t>& pcm,
                     uint32_t& nowMs, bool speakerActive = false) {
  SoundAlert hit = SoundAlert::None;
  const size_t nFrames = pcm.size() / SoundAlertDetector::kFrameSamples;
  for (size_t f = 0; f < nFrames; ++f) {
    auto r = det.processFrame(pcm.data() + f * SoundAlertDetector::kFrameSamples,
                              SoundAlertDetector::kFrameSamples, nowMs, speakerActive);
    nowMs += SoundAlertDetector::kFrameMs;
    if (r.alert != SoundAlert::None) hit = r.alert;
  }
  return hit;
}

// Counts every alert of one kind over a buffer (cooldown checks).
int countAlerts(SoundAlertDetector& det, const std::vector<int16_t>& pcm, uint32_t& nowMs,
                SoundAlert kind) {
  int n = 0;
  const size_t nFrames = pcm.size() / SoundAlertDetector::kFrameSamples;
  for (size_t f = 0; f < nFrames; ++f) {
    auto r = det.processFrame(pcm.data() + f * SoundAlertDetector::kFrameSamples,
                              SoundAlertDetector::kFrameSamples, nowMs);
    nowMs += SoundAlertDetector::kFrameMs;
    if (r.alert == kind) ++n;
  }
  return n;
}

// Deterministic RNG (LCG) -> uniform [-1, 1).
struct Rng {
  uint32_t s;
  float uni() {
    s = s * 1664525u + 1013904223u;
    return float(int32_t(s >> 8) - (1 << 23)) / float(1 << 23);
  }
};

constexpr float kFs = float(SoundAlertDetector::kSampleRateHz);

void addClip(std::vector<float>& acc, size_t at, const std::vector<float>& x) {
  if (acc.size() < at + x.size()) acc.resize(at + x.size(), 0.f);
  for (size_t i = 0; i < x.size(); ++i) acc[at + i] += x[i];
}

std::vector<int16_t> toPcm(const std::vector<float>& x, float gain = 1.f) {
  const size_t n = (x.size() / SoundAlertDetector::kFrameSamples) * SoundAlertDetector::kFrameSamples;
  std::vector<int16_t> out(n);
  for (size_t i = 0; i < n; ++i) {
    float v = x[i] * gain;
    out[i] = int16_t(v > 32767.f ? 32767.f : (v < -32768.f ? -32768.f : v));
  }
  return out;
}

// Quiet room: low white background (rms ~ 0.58 * amp).
std::vector<float> background(Rng& r, size_t samples, float amp) {
  std::vector<float> x(samples);
  for (auto& v : x) v = amp * r.uni();
  return x;
}

// Broadband shatter noise: white noise through a first difference (energy mostly 2-8 kHz).
std::vector<float> hfNoise(Rng& r, size_t samples, float amp) {
  std::vector<float> x(samples);
  float prev = 0.f;
  for (auto& v : x) {
    const float w = r.uni();
    v = amp * 0.5f * (w - prev);
    prev = w;
  }
  return x;
}

// Synthetic glass break: a short low thud, then a dense high-frequency shatter that dies away
// exponentially (tau ~ 150 ms), with many short random "tinkles" (1-3 ms decaying 3-7.5 kHz tones,
// the falling fragments) scattered over 0.9 s.
std::vector<float> synthGlassBreak(Rng& r, float amp) {
  const size_t n = size_t(1.2f * kFs);
  std::vector<float> x(n, 0.f);
  for (size_t i = 0; i < size_t(0.03f * kFs); ++i) {  // thud: 160 Hz, 30 ms, decaying
    const float t = float(i) / kFs;
    x[i] += 0.35f * amp * std::exp(-t / 0.008f) * std::sin(2.f * kPi * 160.f * t);
  }
  const auto shatter = hfNoise(r, n, amp);
  for (size_t i = 0; i < n; ++i) x[i] += shatter[i] * std::exp(-float(i) / (0.15f * kFs));
  for (int k = 0; k < 60; ++k) {
    const size_t at = size_t((0.02f + 0.88f * 0.5f * (r.uni() + 1.f)) * kFs);
    const float f = 3000.f + 2250.f * (r.uni() + 1.f);
    const float len = 0.001f + 0.001f * (r.uni() + 1.f);
    const float a = 0.5f * amp * std::exp(-float(at) / (0.35f * kFs)) * (0.6f + 0.4f * r.uni());
    for (size_t i = 0; i < size_t(len * kFs) && at + i < n; ++i) {
      const float t = float(i) / kFs;
      x[at + i] += a * std::exp(-t / (0.4f * len)) * std::sin(2.f * kPi * f * t);
    }
  }
  return x;
}

// Plays `event` after 0.6 s of quiet background and follows it with 1.6 s more background.
std::vector<int16_t> scene(Rng& r, const std::vector<float>& event, float bgAmp, float gain = 1.f) {
  const size_t pre = size_t(0.6f * kFs);
  std::vector<float> x = background(r, pre + event.size() + size_t(1.6f * kFs), bgAmp);
  addClip(x, pre, event);
  return toPcm(x, gain);
}

// Synthetic whistling kettle: tone sweeping linearly f0 -> f1 over `dur` s (0.3 s attack), 15 % second
// harmonic, white "steam" hiss of rms `steamRms` under it, after `pre` s and before `post` s of quiet
// room (white, rms ~bgAmp). Optional gating `pulseMs` (> 0: on/off pulses of that length, cricket-like).
std::vector<int16_t> synthKettle(Rng& r, float f0, float f1, float dur, float amp, float steamRms, float gain = 1.f,
                                 float pre = 0.6f, float post = 1.0f, float pulseMs = 0.f) {
  const size_t n = size_t((pre + dur + post) * kFs);
  std::vector<float> x(n);
  double phase = 0.0;
  for (size_t i = 0; i < n; ++i) {
    const float t = float(i) / kFs;
    float v = 40.f * 1.732f * r.uni();
    if (t >= pre && t < pre + dur) {
      const float u = (t - pre) / dur;
      phase += 2.0 * 3.14159265358979 * double(f0 + (f1 - f0) * u) / double(kFs);
      const float env = (t - pre) < 0.3f ? (t - pre) / 0.3f : 1.f;
      const bool on = pulseMs <= 0.f || (int((t - pre) * 1000.f / pulseMs) % 2) == 0;
      const float ph = float(phase);
      if (on) v += env * amp * (std::sin(ph) + 0.15f * std::sin(2.f * ph));
      v += env * steamRms * 1.732f * r.uni();
    }
    x[i] = v;
  }
  return toPcm(x, gain);
}

// Pitch moving sinusoidally between lo and hi Hz with the given period (siren wail / yelp).
std::vector<int16_t> synthSweep(float lo, float hi, float periodS, float durS, float amp) {
  const size_t n = (size_t(durS * kFs) / SoundAlertDetector::kFrameSamples) * SoundAlertDetector::kFrameSamples;
  std::vector<int16_t> out(n);
  double phase = 0.0;
  for (size_t i = 0; i < n; ++i) {
    const float t = float(i) / kFs;
    const float f = 0.5f * (lo + hi) + 0.5f * (hi - lo) * std::sin(2.f * kPi * t / periodS);
    phase += 2.0 * 3.14159265358979 * double(f) / double(kFs);
    out[i] = int16_t(amp * std::sin(float(phase)));
  }
  return out;
}

// First Kettle alert time (ms) and number of Kettle alerts over a buffer.
int kettleAlerts(const std::vector<int16_t>& pcm, uint32_t& firstAt, bool speakerActive = false,
                 SoundAlertDetector* reuse = nullptr) {
  SoundAlertDetector local;
  SoundAlertDetector& det = reuse ? *reuse : local;
  uint32_t now = 0;
  int n = 0;
  for (size_t f = 0; f < pcm.size() / SoundAlertDetector::kFrameSamples; ++f) {
    const auto res = det.processFrame(pcm.data() + f * SoundAlertDetector::kFrameSamples,
                                      SoundAlertDetector::kFrameSamples, now, speakerActive);
    if (res.alert == SoundAlert::Kettle) {
      assert(res.tacton == TactonId::SoundHeard);
      if (n++ == 0) firstAt = now;
    }
    now += SoundAlertDetector::kFrameMs;
  }
  return n;
}

}  // namespace

int main() {
  // 0. Hardware profile sanity check (v83 shared-clock ICS-43434 + VM3011 low-power)
  {
    constexpr auto p1 = MemsMicHardwareProfile::v83Ics43434();
    constexpr auto p2 = MemsMicHardwareProfile::v83Vm3011LowPower();
    static_assert(p1.gpioDin == 8 && p1.ramOnlyPrivacy && p1.muteDuringSpeakerOut);
    static_assert(p2.bus == MicBusType::PdmZeroPower && p2.gpioWakeInt == 46);
  }

  // 1. UL 217 Smoke / Fire Alarm (3150 Hz T3 pulsed: 400 ms ON, 400 ms OFF, 400 ms ON)
  {
    SoundAlertDetector det;
    uint32_t now = 0;
    auto beep = synthTone(3150.f, 4500.f, 20);      // 400 ms ON
    std::vector<int16_t> gap(20 * 320, 0);           // 400 ms OFF
    assert(runBuffer(det, beep, now) == SoundAlert::None);
    assert(runBuffer(det, gap, now) == SoundAlert::None);
    assert(runBuffer(det, beep, now) == SoundAlert::SmokeAlarm);
    assert(std::strstr(soundAlertTurkishMessage(SoundAlert::SmokeAlarm), "alarm") != nullptr);
    assert(soundAlertTacton(SoundAlert::SmokeAlarm) == TactonId::AlarmSmoke);
  }

  // 2. Emergency Siren (sweeping 700 Hz -> 1450 Hz -> 700 Hz -> 1450 Hz over 1.6 s)
  {
    SoundAlertDetector det;
    uint32_t now = 0;
    const size_t totalSamples = 80 * 320;  // 1.6 s
    std::vector<int16_t> pcm(totalSamples);
    double phase = 0.0;
    for (size_t i = 0; i < totalSamples; ++i) {
      const float t = float(i) / 16000.f;
      const float freq = 1075.f + 375.f * std::sin(2.0f * kPi * 1.1f * t);
      phase += 2.0 * kPi * freq / 16000.0;
      pcm[i] = int16_t(3200.f * std::sin(phase));
    }
    assert(runBuffer(det, pcm, now) == SoundAlert::Siren);
  }

  // 3. Vehicle Horn (sustained 420 Hz + 840 Hz loud harmonic blast for 460 ms)
  {
    SoundAlertDetector det;
    uint32_t now = 0;
    auto horn = synthTone(420.f, 4200.f, 23, 840.f, 2200.f);
    assert(runBuffer(det, horn, now) == SoundAlert::CarHorn);
  }

  // 4. Residential Doorbell (clean E5 660 Hz -> C5 523 Hz ding-dong chime)
  {
    SoundAlertDetector det;
    uint32_t now = 0;
    auto ding = synthTone(660.f, 2400.f, 12);   // 240 ms
    auto dong = synthTone(523.f, 2400.f, 14);   // 280 ms
    const std::vector<int16_t> quiet(10 * 320, 0);
    assert(runBuffer(det, ding, now) == SoundAlert::None);
    assert(runBuffer(det, dong, now) == SoundAlert::None);      // two notes so far; a slow siren does that too
    assert(runBuffer(det, quiet, now) == SoundAlert::Doorbell);  // ... but a chime dies away: 100 ms later
    // A struck chime that rings out (tau 0.4 s) instead of stopping.
    SoundAlertDetector ring;
    now = 0;
    std::vector<int16_t> x(100 * 320);
    for (size_t i = 0; i < x.size(); ++i) {
      const float t = float(i) / kFs, u = t - 0.4f;
      float v = 6000.f * std::exp(-t / 0.4f) * std::sin(2.f * kPi * 784.f * t);
      if (u >= 0.f) v += 6000.f * std::exp(-u / 0.4f) * std::sin(2.f * kPi * 660.f * u);
      x[i] = int16_t(v);
    }
    ring.setHornRule(false);
    assert(runBuffer(ring, x, now) == SoundAlert::Doorbell);
  }

  // 4b. A slow siren (one sweep every 3-8 s) is never called a doorbell, not even when it stops. It used to be
  //     in about half of these scenes, and that false doorbell also held the siren alert back for 4 s.
  {
    for (float period : {3.f, 4.f, 5.f, 8.f}) {
      for (float lo : {450.f, 550.f}) {
        SoundAlertDetector det;
        det.setHornRule(false);
        auto pcm = synthSweep(lo, 1300.f, period, 10.f, 4000.f);
        pcm.insert(pcm.end(), 50 * 320, 0);
        uint32_t now = 0;
        assert(countAlerts(det, pcm, now, SoundAlert::Doorbell) == 0);
      }
    }
  }

  // 4c. A notice does not hold a danger back: a siren 1 s after the doorbell is raised at once (it used to wait
  //     for the end of the 4 s cooldown).
  {
    SoundAlertDetector det;
    det.setHornRule(false);
    uint32_t now = 0;
    auto bell = synthTone(660.f, 2400.f, 12);
    const auto dong = synthTone(523.f, 2400.f, 14);
    bell.insert(bell.end(), dong.begin(), dong.end());
    bell.insert(bell.end(), 20 * 320, 0);
    assert(runBuffer(det, bell, now) == SoundAlert::Doorbell);
    assert(runBuffer(det, synthSweep(650.f, 1500.f, 0.9f, 2.f, 4000.f), now) == SoundAlert::Siren);
  }

  // 4d. The horn rule can be switched off, and then it does not hide the siren behind its cooldown.
  {
    auto horn = synthTone(420.f, 4200.f, 23, 840.f, 2200.f);
    const auto siren = synthSweep(650.f, 1500.f, 0.9f, 2.f, 4000.f);
    for (bool rule : {true, false}) {
      SoundAlertDetector det;
      det.setHornRule(rule);
      uint32_t now = 0;
      assert(runBuffer(det, horn, now) == (rule ? SoundAlert::CarHorn : SoundAlert::None));
      assert(runBuffer(det, siren, now) == (rule ? SoundAlert::None : SoundAlert::Siren));
    }
  }

  // 5. Negative tests: broadband speech-like noise + speaker self-mute -> ZERO false alarms!
  {
    SoundAlertDetector det;
    uint32_t now = 0;
    std::vector<int16_t> noise(120 * 320);  // 2.4 s pseudo-random broadband noise
    uint32_t rng = 0x12345678u;
    for (auto& s : noise) {
      rng = rng * 1664525u + 1013904223u;
      s = int16_t(int32_t(rng >> 16) % 1600 - 800);
    }
    assert(runBuffer(det, noise, now) == SoundAlert::None);

    // Speaker playback active -> even a loud 3150 Hz tone must be muted (no self-trigger!)
    auto beep = synthTone(3150.f, 5000.f, 20);
    std::vector<int16_t> gap(20 * 320, 0);
    assert(runBuffer(det, beep, now, true) == SoundAlert::None);
    assert(runBuffer(det, gap, now, true) == SoundAlert::None);
    assert(runBuffer(det, beep, now, true) == SoundAlert::None);
  }

  // 6. All 4 new sound-alert tactons execute cleanly on TactonPlayer
  {
    struct Out final : TactonOutput {
      uint16_t d = 0;
      bool setDrive(uint16_t p) override { d = p; return true; }
    } out;
    TactonPlayer player(out);
    player.begin(0);
    for (TactonId id : {TactonId::AlarmSmoke, TactonId::AlertSiren,
                        TactonId::AlertHorn, TactonId::AlertDoorbell}) {
      assert(player.play(id, 0));
      uint32_t t = 0;
      while (player.busy() && t < 1500) {
        t += 10;
        player.poll(t);
      }
      assert(!player.busy() && out.d == 0);
    }
  }

  // 7. GlassBreak: appended alert (numbering of the others stable), message, tacton.
  {
    static_assert(uint8_t(SoundAlert::None) == 0 && uint8_t(SoundAlert::SmokeAlarm) == 1 &&
                  uint8_t(SoundAlert::Siren) == 2 && uint8_t(SoundAlert::CarHorn) == 3 &&
                  uint8_t(SoundAlert::Doorbell) == 4 && uint8_t(SoundAlert::GlassBreak) == 5);
    const char* msg = soundAlertTurkishMessage(SoundAlert::GlassBreak);
    assert(std::strstr(msg, "Cam kırılma") != nullptr && std::strstr(msg, "dur") != nullptr);
    assert(std::strstr(msg, "güvenli") == nullptr && std::strstr(msg, "temiz") == nullptr);
    assert(soundAlertTacton(SoundAlert::GlassBreak) == TactonId::AlertGlass);
    static_assert(isSafetyAlarmTacton(TactonId::AlertGlass));
  }

  // 8. Synthetic glass break (thud + decaying broadband shatter + random tinkles) after a quiet
  //    room -> GlassBreak with the AlertGlass tacton, within 1.6 s, at -20 / 0 / +12 dB.
  {
    for (uint32_t seed = 1; seed <= 5; ++seed) {
      for (float gain : {0.1f, 1.f, 4.f}) {
        Rng r{seed};
        const auto pcm = scene(r, synthGlassBreak(r, 9000.f), 40.f, gain);
        SoundAlertDetector det;
        uint32_t now = 0;
        int hits = 0;
        uint32_t firstAt = 0;
        for (size_t f = 0; f < pcm.size() / SoundAlertDetector::kFrameSamples; ++f) {
          const auto res = det.processFrame(pcm.data() + f * SoundAlertDetector::kFrameSamples,
                                            SoundAlertDetector::kFrameSamples, now);
          if (res.alert == SoundAlert::GlassBreak) {
            assert(res.tacton == TactonId::AlertGlass);
            if (hits++ == 0) firstAt = now;
          }
          assert(res.alert == SoundAlert::None || res.alert == SoundAlert::GlassBreak);
          now += SoundAlertDetector::kFrameMs;
        }
        assert(hits == 1);
        assert(firstAt >= 600 && firstAt <= 600 + 1600);  // the break starts at 600 ms
        const GlassBreakEvent& e = det.lastGlassEvent();
        assert(e.decayed && e.gates && e.score >= GlassBreakTracker::kScoreThreshold);
      }
    }
  }

  // 9. Sustained broadband hiss at the shatter's level (bus air brake, rain, vacuum, water): it
  //    starts as sharply but never dies away -> no GlassBreak. A 0.8 s burst that stops dead (a
  //    short "pssht") is vetoed by the envelope test (a shatter fades, it does not stop).
  {
    for (uint32_t seed = 1; seed <= 3; ++seed) {
      Rng r{seed};
      SoundAlertDetector det;
      uint32_t now = 0;
      assert(runBuffer(det, scene(r, hfNoise(r, size_t(3.0f * kFs), 9000.f), 40.f), now) == SoundAlert::None);
      assert(!det.lastGlassEvent().decayed);
      SoundAlertDetector det2;
      now = 0;
      assert(runBuffer(det2, scene(r, hfNoise(r, size_t(0.8f * kFs), 9000.f), 40.f), now) == SoundAlert::None);
      assert(det2.lastGlassEvent().tailDropDb < GlassBreakTracker::kMinTailDropDb);
    }
  }

  // 10. A single click (2 ms broadband) and a single knock (300 Hz, 12 ms ring + click) -> none.
  {
    for (uint32_t seed = 1; seed <= 3; ++seed) {
      Rng r{seed};
      std::vector<float> click(size_t(0.05f * kFs), 0.f);
      const auto h = hfNoise(r, 32, 12000.f);
      for (size_t i = 0; i < h.size(); ++i) click[i] = h[i];
      SoundAlertDetector det;
      uint32_t now = 0;
      assert(runBuffer(det, scene(r, click, 40.f), now) == SoundAlert::None);
      assert(det.lastGlassEvent().activeFrames < GlassBreakTracker::kMinActiveFrames);

      std::vector<float> knock(size_t(0.1f * kFs), 0.f);
      for (size_t i = 0; i < knock.size(); ++i) {
        const float t = float(i) / kFs;
        knock[i] = 9000.f * std::exp(-t / 0.012f) * std::sin(2.f * kPi * 300.f * t);
      }
      const auto k = hfNoise(r, 24, 8000.f);
      for (size_t i = 0; i < k.size(); ++i) knock[i] += k[i];
      SoundAlertDetector det2;
      now = 0;
      assert(runBuffer(det2, scene(r, knock, 40.f), now) == SoundAlert::None);
    }
  }

  // 11. The 3.1 kHz Temporal-3 smoke pattern (sharp tonal onsets that die away) stays SmokeAlarm and
  //     never becomes GlassBreak (the tonality gates see the tone).
  {
    SoundAlertDetector det;
    uint32_t now = 0;
    std::vector<int16_t> gap(20 * 320, 0);
    std::vector<int16_t> t3;
    for (int cycle = 0; cycle < 2; ++cycle) {
      for (int b = 0; b < 3; ++b) {
        auto beep = synthTone(3150.f, 4500.f, 25);  // 500 ms
        t3.insert(t3.end(), beep.begin(), beep.end());
        t3.insert(t3.end(), gap.begin(), gap.end());
      }
      std::vector<int16_t> pause(75 * 320, 0);  // 1.5 s
      t3.insert(t3.end(), pause.begin(), pause.end());
    }
    assert(countAlerts(det, t3, now, SoundAlert::GlassBreak) == 0);
    SoundAlertDetector det2;
    now = 0;
    assert(runBuffer(det2, t3, now) == SoundAlert::SmokeAlarm);
    assert(det2.lastGlassEvent().seq == 0 || !det2.lastGlassEvent().gates);
  }

  // 12. Speaker playing (REHBER's own voice / sounds) mutes the glass detector like the others.
  {
    Rng r{3};
    const auto pcm = scene(r, synthGlassBreak(r, 9000.f), 40.f);
    SoundAlertDetector det;
    uint32_t now = 0;
    assert(runBuffer(det, pcm, now, true) == SoundAlert::None);
    // ... and a glass event cut by the speaker is dropped, not judged on half the data.
    SoundAlertDetector det2;
    now = 0;
    const size_t half = (size_t(0.6f * kFs) / 320 + 8) * 320;  // speaker starts 160 ms into it
    std::vector<int16_t> a(pcm.begin(), pcm.begin() + long(half)), b(pcm.begin() + long(half), pcm.end());
    assert(runBuffer(det2, a, now) == SoundAlert::None);
    assert(runBuffer(det2, b, now, true) == SoundAlert::None);
  }

  // 13. Cooldown: two breaks 2 s apart -> one alert; a third 5 s later -> a second alert.
  {
    Rng r{4};
    const auto g = synthGlassBreak(r, 9000.f);
    std::vector<float> x = background(r, size_t(10.f * kFs), 40.f);
    addClip(x, size_t(0.6f * kFs), g);
    addClip(x, size_t(2.6f * kFs), g);
    addClip(x, size_t(7.6f * kFs), g);
    SoundAlertDetector det;
    uint32_t now = 0xFFFFF000u;  // and across the 32-bit millis wrap
    assert(countAlerts(det, toPcm(x), now, SoundAlert::GlassBreak) == 2);
  }

  // 14. Glass over a steady background ~25 dB below the shatter (a quiet room with a fan, an
  //     idling engine far away) that was already there for 2 s -> still detected.
  {
    for (uint32_t seed = 1; seed <= 3; ++seed) {
      Rng r{seed};
      const auto g = synthGlassBreak(r, 9000.f);
      const size_t pre = size_t(2.0f * kFs);
      std::vector<float> x = background(r, pre + g.size() + size_t(1.6f * kFs), 200.f);
      addClip(x, pre, g);
      SoundAlertDetector det;
      uint32_t now = 0;
      assert(runBuffer(det, toPcm(x), now) == SoundAlert::GlassBreak);
    }
  }

  // 15. The glass tacton plays to completion (pattern owned by TactonHaptic.h).
  {
    struct Out final : TactonOutput {
      uint16_t d = 0;
      bool setDrive(uint16_t p) override { d = p; return true; }
    } out;
    TactonPlayer player(out);
    player.begin(0);
    assert(player.play(TactonId::AlertGlass, 0));
    uint32_t t = 0;
    while (player.busy() && t < 5000) {
      t += 10;
      player.poll(t);
    }
    assert(!player.busy() && out.d == 0);
  }


  // 16. Kettle (rule, synthetic only): a held 2.2 kHz whistle over steam hiss 17 / 10 dB down, at
  //     -10 / 0 / +10 dB -> exactly one Kettle, 1.5-2.2 s after the whistle starts (600 ms).
  {
    static_assert(uint8_t(SoundAlert::Kettle) == 13 && kSoundAlertCount == 13);
    assert(std::strstr(soundAlertTurkishMessage(SoundAlert::Kettle), "Çaydanlık") != nullptr);
    assert(soundAlertTacton(SoundAlert::Kettle) == TactonId::SoundHeard);
    for (uint32_t seed = 1; seed <= 3; ++seed) {
      for (float steam : {300.f, 700.f}) {
        for (float gain : {0.316f, 1.f, 3.16f}) {
          Rng r{seed};
          uint32_t at = 0;
          assert(kettleAlerts(synthKettle(r, 2200.f, 2200.f, 3.f, 3000.f, steam, gain), at) == 1);
          assert(at >= 600 + 1500 && at <= 600 + 2200);
        }
      }
    }
    // Pitch slowly rising (1.6 -> 2.0 kHz over 4 s), low (1.2 kHz) and high (3.8 kHz) whistles.
    const float pitch[3][2] = {{1600.f, 2000.f}, {1200.f, 1200.f}, {3800.f, 3800.f}};
    for (const auto& f : pitch) {
      Rng r{7};
      uint32_t at = 0;
      assert(kettleAlerts(synthKettle(r, f[0], f[1], 4.f, 3000.f, 300.f), at) == 1);
    }
  }

  // 17. A whistle that goes on for 10 s is announced once; after it stops and starts again, once more.
  {
    Rng r{8};
    auto a = synthKettle(r, 2000.f, 2100.f, 10.f, 3000.f, 300.f, 1.f, 0.6f, 1.0f);
    const auto b = synthKettle(r, 2000.f, 2100.f, 3.f, 3000.f, 300.f, 1.f, 0.6f, 1.0f);
    a.insert(a.end(), b.begin(), b.end());
    uint32_t at = 0;
    assert(kettleAlerts(a, at) == 2);
  }

  // 18. Not a kettle: too short (1.0 / 1.4 s), falling pitch, a fast sweep, short appliance beeps,
  //     a pulsed (cricket-like) tone, loud broadband hiss.
  {
    Rng r{9};
    uint32_t at = 0;
    assert(kettleAlerts(synthKettle(r, 2200.f, 2200.f, 1.0f, 3000.f, 300.f), at) == 0);
    assert(kettleAlerts(synthKettle(r, 2200.f, 2200.f, 1.4f, 3000.f, 300.f), at) == 0);
    assert(kettleAlerts(synthKettle(r, 2400.f, 2000.f, 3.f, 3000.f, 300.f), at) == 0);
    assert(kettleAlerts(synthKettle(r, 1000.f, 3000.f, 1.f, 3000.f, 300.f), at) == 0);
    assert(kettleAlerts(synthKettle(r, 2400.f, 2400.f, 5.f, 3000.f, 100.f, 1.f, 0.6f, 1.f, 200.f), at) == 0);
    assert(kettleAlerts(synthKettle(r, 2800.f, 2800.f, 5.f, 3000.f, 100.f, 1.f, 0.6f, 1.f, 8.f), at) == 0);
    assert(kettleAlerts(synthKettle(r, 2200.f, 2200.f, 4.f, 0.f, 3000.f), at) == 0);
  }

  // 19. Sirens are not kettles: a slow wail (650-1500 Hz, 4 s) and a yelp (0.3 s) for 10 s. (Other
  //     rule alerts may fire; only Kettle is checked here.)
  {
    uint32_t at = 0;
    assert(kettleAlerts(synthSweep(650.f, 1500.f, 4.f, 10.f, 3200.f), at) == 0);
    assert(kettleAlerts(synthSweep(800.f, 1700.f, 5.f, 10.f, 3200.f), at) == 0);
    assert(kettleAlerts(synthSweep(650.f, 1500.f, 0.3f, 6.f, 3200.f), at) == 0);
  }

  // 20. Smoke alarm first: T3 stays SmokeAlarm and is never a kettle; a steady 3.1 kHz tone within 10 s
  //     of the smoke alarm is not announced as a kettle either (the alarm owns that tone).
  {
    std::vector<int16_t> gap(20 * 320, 0);
    std::vector<int16_t> t3;
    for (int b = 0; b < 3; ++b) {
      auto beep = synthTone(3150.f, 4500.f, 25);
      t3.insert(t3.end(), beep.begin(), beep.end());
      t3.insert(t3.end(), gap.begin(), gap.end());
    }
    SoundAlertDetector det;
    uint32_t now = 0;
    assert(runBuffer(det, t3, now) == SoundAlert::SmokeAlarm);
    auto held = synthTone(3100.f, 4000.f, 150);  // 3 s right after
    uint32_t n = 0;
    for (size_t f = 0; f < held.size() / 320; ++f) {
      if (det.processFrame(held.data() + f * 320, 320, now).alert == SoundAlert::Kettle) ++n;
      now += 20;
    }
    assert(n == 0);
  }

  // 21. Speaker playing (REHBER's own voice or sounds) mutes the kettle too; a run cut by the speaker
  //     starts again from zero.
  {
    Rng r{10};
    const auto k = synthKettle(r, 2200.f, 2200.f, 3.f, 3000.f, 300.f);
    uint32_t at = 0;
    assert(kettleAlerts(k, at, true) == 0);
    SoundAlertDetector det;
    uint32_t now = 0;
    int hits = 0;
    for (size_t f = 0; f < k.size() / 320; ++f) {
      const bool spk = now >= 600 + 1000 && now < 600 + 1100;  // 100 ms of speaker 1 s into the whistle
      if (det.processFrame(k.data() + f * 320, 320, now, spk).alert == SoundAlert::Kettle) {
        ++hits;
        assert(now >= 600 + 1100 + 1500);  // a new 1.5 s run after the speaker (and its echo tail)
      }
      now += 20;
    }
    assert(hits == 1);
  }

  std::printf("sound_alert_detector_test: PASS\n");
  return 0;
}
