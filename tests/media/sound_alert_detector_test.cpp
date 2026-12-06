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
    assert(runBuffer(det, ding, now) == SoundAlert::None);
    assert(runBuffer(det, dong, now) == SoundAlert::Doorbell);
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

  std::printf("sound_alert_detector_test: PASS\n");
  return 0;
}
