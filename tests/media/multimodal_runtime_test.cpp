#include "../../firmware/sensors/AudioFrontEnd.h"
#include "../../firmware/sensors/MemsMicProfile.h"
#include "../../firmware/system/MultimodalRuntime.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>

using namespace rehber::sensors;
using namespace rehber::system;
using namespace rehber::haptics;

namespace {

constexpr float kPi = 3.14159265358979323846f;

std::vector<int16_t> synthSine(float freqHz, float amp, size_t samples, float phaseRad = 0.0f) {
  std::vector<int16_t> out(samples);
  for (size_t i = 0; i < samples; ++i) {
    const float t = float(i) / float(AudioFrontEnd::kSampleRateHz);
    float v = amp * std::sin(2.0f * kPi * freqHz * t + phaseRad);
    if (v > 32000.f) v = 32000.f;
    if (v < -32000.f) v = -32000.f;
    out[i] = int16_t(v);
  }
  return out;
}

float rmsOf(const int16_t* data, size_t n) {
  double s = 0.0;
  for (size_t i = 0; i < n; ++i) s += double(data[i]) * double(data[i]);
  return float(std::sqrt(s / double(n)));
}

}  // namespace

int main() {
  // 0. Dual-MEMS profile sanity check (0 extra GPIOs, 37.3 mm baseline, Core 1 audio / Core 0 vision)
  {
    constexpr auto prof = MemsMicHardwareProfile::v83DualMemsBeamform();
    static_assert(prof.bus == MicBusType::I2sStereoDualMems);
    static_assert(prof.channelCount == 2 && prof.gpioBclk == 38 && prof.gpioLrclk == 39 &&
                  prof.gpioDin == 8);
    static_assert(prof.dmaFrameSamples == 160 && prof.nominalSnrDba == 69);
    static_assert(prof.baselineMmTenths == 373 && prof.audioCoreId != prof.visionCoreId);
  }

  // 1. 100 Hz Butterworth HPF strongly rejects 30 Hz wind/bump rumble while passing 1 kHz voice
  {
    AudioFrontEnd afe;
    auto rumble = synthSine(30.0f, 12000.0f, 30 * AudioFrontEnd::kSubFrameSamples);
    int16_t out[AudioFrontEnd::kSubFrameSamples]{};
    float lastRumbleRms = 0.0f;
    uint32_t now = 0;
    for (size_t f = 0; f < 30; ++f) {
      afe.processMonoFrame(rumble.data() + f * 160, out, 160, now);
      now += 10;
      lastRumbleRms = rmsOf(out, 160);
    }
    const float rawRumbleRms = rmsOf(rumble.data() + 29 * 160, 160);
    // > 14 dB rejection even after AGC settles on tiny residual
    assert(lastRumbleRms < rawRumbleRms * 0.20f);

    afe.reset();
    auto voice = synthSine(1000.0f, 3500.0f, 20 * AudioFrontEnd::kSubFrameSamples);
    float lastVoiceRms = 0.0f;
    for (size_t f = 0; f < 20; ++f) {
      afe.processMonoFrame(voice.data() + f * 160, out, 160, now);
      now += 10;
      lastVoiceRms = rmsOf(out, 160);
    }
    assert(lastVoiceRms > 2800.0f && lastVoiceRms < 6000.0f);
  }

  // 2. Dual-MEMS Beamformer: dodges one-sided wind blast and preserves coherent speech
  {
    AudioFrontEnd afe;
    uint32_t rng = 0xCAFEBABEu;
    const size_t nFrames = 25;
    std::vector<int16_t> speech = synthSine(700.0f, 1800.0f, nFrames * 160);
    std::vector<int16_t> mk1(nFrames * 160);
    std::vector<int16_t> mk2(nFrames * 160);
    for (size_t i = 0; i < mk1.size(); ++i) {
      rng = rng * 1664525u + 1013904223u;
      const int16_t windBlast = int16_t(int32_t(rng >> 16) % 14000 - 7000);
      mk1[i] = speech[i];  // Clean port
      // MK2 blasted by strong uncorrelated wind gust
      int32_t v2 = int32_t(speech[i]) + windBlast;
      if (v2 > 32000) v2 = 32000;
      if (v2 < -32000) v2 = -32000;
      mk2[i] = int16_t(v2);
    }
    int16_t out[160]{};
    uint32_t now = 0;
    size_t windHits = 0;
    for (size_t f = 0; f < nFrames; ++f) {
      auto st = afe.processDualFrame(mk1.data() + f * 160, mk2.data() + f * 160, out, 160, now);
      now += 10;
      if (st.windSuppressed) ++windHits;
    }
    assert(windHits >= 15);
  }

  // 3. Fast AGC lifts faint arm's-length speech without clipping loud speech + <= 30 ms VAD + pre-roll
  {
    AudioFrontEnd afe;
    int16_t out[160]{};
    uint32_t now = 0;
    std::vector<int16_t> quiet(10 * 160, 0);
    for (size_t f = 0; f < 10; ++f) {
      auto st = afe.processMonoFrame(quiet.data() + f * 160, out, 160, now);
      now += 10;
      assert(!st.speechActive);
    }

    // Faint voice (amp=420 -> RMS ~300)
    auto faint = synthSine(600.0f, 420.0f, 25 * 160);
    uint32_t onsetAt = 0;
    bool gotOnset = false;
    for (size_t f = 0; f < 25; ++f) {
      auto st = afe.processMonoFrame(faint.data() + f * 160, out, 160, now);
      if (st.speechStarted) {
        gotOnset = true;
        onsetAt = now;
      }
      now += 10;
    }
    assert(gotOnset);
    // Started after 100 ms silence -> must trigger within <= 30 ms (at 120 ms = 3rd frame)
    assert(onsetAt <= 130u);
    // AGC must have lifted RMS well above raw ~300
    assert(rmsOf(out, 160) >= 1800.0f);

    // Pre-roll buffer must contain full 100 ms (1600 samples)
    int16_t preRoll[AudioFrontEnd::kPreRollSamples]{};
    assert(afe.copyPreRoll(preRoll, AudioFrontEnd::kPreRollSamples) ==
           AudioFrontEnd::kPreRollSamples);

    // End of speech must fire within 240-250 ms of trailing silence
    bool gotEnd = false;
    uint32_t endDelayMs = 0;
    const uint32_t silenceStart = now;
    std::vector<int16_t> trail(30 * 160, 0);
    for (size_t f = 0; f < 30; ++f) {
      auto st = afe.processMonoFrame(trail.data() + f * 160, out, 160, now);
      if (st.speechEnded) {
        gotEnd = true;
        endDelayMs = now - silenceStart;
        break;
      }
      now += 10;
    }
    assert(gotEnd && endDelayMs <= 250u);
  }

  // 4. Concurrent Vision + Audio Runtime: live audio + camera burst + UL 217 safety preemption
  {
    MultimodalRuntime rt;
    uint32_t now = 0;

    // Voice triggers live text reading
    assert(rt.onVoiceIntent(VoiceIntent::ReadText, now));
    assert(rt.visionBusy() && rt.visionMode() == VisionMode::ReadText);

    // Camera burst arrives on Core 0 and picks sharpest frame
    std::vector<uint8_t> blurry(6000, 0x11);
    blurry[0] = 0xFF; blurry[1] = 0xD8; blurry[blurry.size() - 2] = 0xFF; blurry[blurry.size() - 1] = 0xD9;
    std::vector<uint8_t> sharp(18000, 0x22);
    sharp[0] = 0xFF; sharp[1] = 0xD8; sharp[sharp.size() - 2] = 0xFF; sharp[sharp.size() - 1] = 0xD9;
    FrameCandidate burst[2] = {
        {blurry.data(), blurry.size(), 120, 1280, 960},
        {sharp.data(), sharp.size(), 132, 1280, 960},
    };
    assert(rt.onVisionBurst(burst, 2, now) == 1u);
    assert(rt.visionBusy());

    // Simultaneously on Core 1: UL 217 3150 Hz smoke alarm arrives on BOTH mics (MK1 + MK2)
    auto beep = synthSine(3150.0f, 4500.0f, 40 * 160);  // 400 ms ON (40 x 10 ms)
    std::vector<int16_t> gap(40 * 160, 0);               // 400 ms OFF
    auto feedPair = [&](const std::vector<int16_t>& buf) {
      for (size_t f = 0; f < buf.size() / 160; ++f) {
        rt.onAudioSubframe10ms(buf.data() + f * 160, buf.data() + f * 160, 160, now);
        now += 10;
      }
    };
    feedPair(beep);
    feedPair(gap);
    feedPair(beep);

    // Verify safety alarm PREEMPTED the busy Vision session immediately!
    assert(!rt.visionBusy());
    assert(rt.stats().safetyPreemptions == 1u);
    assert(rt.stats().audioSubframesProcessed == 120u);
    assert(rt.stats().visionBurstsEvaluated == 1u);

    bool sawVisionAccept = false;
    bool sawSafetyPreempt = false;
    MultimodalEvent ev{};
    while (rt.popEvent(ev)) {
      if (ev.kind == MultimodalEventKind::VisionAccepted) sawVisionAccept = true;
      if (ev.kind == MultimodalEventKind::SafetyPreempt &&
          ev.soundAlert == SoundAlert::SmokeAlarm && ev.tacton == TactonId::AlarmSmoke) {
        sawSafetyPreempt = true;
      }
    }
    assert(sawVisionAccept && sawSafetyPreempt);

    // Voice StopAll aborts an active color detection session immediately
    assert(rt.onVoiceIntent(VoiceIntent::DetectColor, now));
    assert(rt.visionBusy() && rt.visionMode() == VisionMode::DetectColor);
    assert(rt.onVoiceIntent(VoiceIntent::StopAll, now));
    assert(!rt.visionBusy() && rt.visionMode() == VisionMode::Idle);
    assert(rt.popEvent(ev) && ev.kind == MultimodalEventKind::VisionCancelled &&
           ev.tacton == TactonId::Stopped);
  }

  // 5. Sound alerts go through SoundRecognizer: the rule detector's horn (2/40 caught, 39 false clips on ESC-50)
  //    no longer preempts anything, the classifier's result arrives on the next audio tick.
  {
    static MultimodalRuntime rt;
    static float scratch[SoundClassifier::kScratchFloats];
    uint32_t now = 0;
    auto feed = [&](const std::vector<int16_t>& x, bool classifierTask) {
      std::vector<MultimodalEvent> got;
      for (size_t f = 0; f < x.size() / 160; ++f) {
        rt.onAudioSubframe10ms(x.data() + f * 160, nullptr, 160, now);
        now += 10;
        if (classifierTask && rt.soundWindowReady()) assert(rt.classifySound(scratch));
        MultimodalEvent e{};
        while (rt.popEvent(e)) {
          if (e.soundAlert != SoundAlert::None) got.push_back(e);
        }
      }
      return got;
    };
    // 420 + 840 Hz blast: the horn rule fires on it (sound_alert_detector_test.cpp, scene 3).
    auto horn = synthSine(420.0f, 4200.0f, 90 * 160);
    const auto h2 = synthSine(840.0f, 2200.0f, 90 * 160);
    for (size_t i = 0; i < horn.size(); ++i) horn[i] = int16_t(horn[i] + h2[i]);
    SoundAlertDetector rule;
    bool ruleHorn = false;
    for (size_t f = 0; f < horn.size() / 320; ++f) {
      ruleHorn |= rule.processFrame(horn.data() + f * 320, 320, uint32_t(f) * 20).alert == SoundAlert::CarHorn;
    }
    assert(ruleHorn);
    for (const auto& e : feed(horn, false)) assert(e.soundAlert != SoundAlert::CarHorn);
    assert(rt.stats().safetyPreemptions == 0u);

    // A window waits for the classifier task; without it nothing is lost but the model's sounds.
    feed(std::vector<int16_t>(30 * 160, 0), false);
    assert(rt.soundWindowReady() && rt.classifySound(scratch) && !rt.classifySound(scratch));

    // A 1 kHz square wave is a siren to the model (p = 0.87); the votes, the event and the preemption follow.
    rt.reset();
    assert(!rt.soundWindowReady());
    now = 0;
    rt.recognizer().policy(SoundAlert::Siren).threshold = 0.8f;
    assert(rt.onVoiceIntent(VoiceIntent::ReadText, now) && rt.visionBusy());
    std::vector<int16_t> square(250 * 160);
    for (size_t i = 0; i < square.size(); ++i) square[i] = i % 16 < 8 ? 8000 : -8000;
    const auto got = feed(square, true);
    int sirens = 0;
    for (const auto& e : got) {
      if (e.soundAlert != SoundAlert::Siren) continue;
      ++sirens;
      assert(e.kind == MultimodalEventKind::SafetyPreempt && e.tacton == TactonId::AlertSiren);
      assert(e.timestampMs >= 1490u && e.timestampMs <= 1600u);  // 2 of 3 windows: the second one, at 1.5 s
    }
    assert(sirens == 1 && !rt.visionBusy() && rt.stats().safetyPreemptions == 1u);

    // The recognizer hears the linear signal: a quiet room stays quiet although the voice AGC lifts it.
    rt.reset();
    now = 0;
    uint32_t rng = 99u;
    std::vector<int16_t> room(1000 * 160);
    for (auto& v : room) {
      rng = rng * 1664525u + 1013904223u;
      v = int16_t(int32_t(rng >> 16) % 31 - 15);
    }
    assert(feed(room, true).empty());
  }

  std::printf("multimodal_runtime_test: PASS\n");
  return 0;
}
