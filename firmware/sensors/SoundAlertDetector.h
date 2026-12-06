#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>
#include "../haptics/TactonHaptic.h"
// On-device Apple Watch-style environmental sound recognition (C++17, zero heap, 16 kHz PCM).
// Uses a 9-bin Goertzel spectral bank + temporal pattern detectors per 20 ms frame (320 samples):
//   - SmokeAlarm: UL 217 / ISO 8201 3.0-3.3 kHz Temporal-3 pulsing alarm
//   - Siren:      Emergency vehicle sweeping tonal modulation across 660-1450 Hz
//   - CarHorn:    Loud sustained low-mid harmonic blast (420-960 Hz, >= 320 ms)
//   - Doorbell:   Distinct 2-note residential chime transition (e.g. ding-dong)
// Privacy: operates strictly in RAM on rolling 20 ms frames; zero recording or network upload.
namespace rehber::sensors {

enum class SoundAlert : uint8_t {
  None = 0,
  SmokeAlarm,
  Siren,
  CarHorn,
  Doorbell,
};

struct SoundAlertResult {
  SoundAlert alert = SoundAlert::None;
  rehber::haptics::TactonId tacton = rehber::haptics::TactonId::None;
  uint16_t rms = 0;
};

inline const char* soundAlertTurkishMessage(SoundAlert alert) {
  switch (alert) {
    case SoundAlert::SmokeAlarm:
      return "Dikkat! Duman veya yangın alarmı algılandı.";
    case SoundAlert::Siren:
      return "Dikkat! Siren sesi algılandı.";
    case SoundAlert::CarHorn:
      return "Dikkat! Yakında araç kornası algılandı.";
    case SoundAlert::Doorbell:
      return "Kapı zili algılandı.";
    default:
      return "";
  }
}

inline rehber::haptics::TactonId soundAlertTacton(SoundAlert alert) {
  using rehber::haptics::TactonId;
  switch (alert) {
    case SoundAlert::SmokeAlarm:
      return TactonId::AlarmSmoke;
    case SoundAlert::Siren:
      return TactonId::AlertSiren;
    case SoundAlert::CarHorn:
      return TactonId::AlertHorn;
    case SoundAlert::Doorbell:
      return TactonId::AlertDoorbell;
    default:
      return TactonId::None;
  }
}

class SoundAlertDetector {
 public:
  static constexpr uint32_t kSampleRateHz = 16000;
  static constexpr size_t kFrameSamples = 320;  // 20 ms @ 16 kHz
  static constexpr uint32_t kFrameMs = 20;
  static constexpr uint32_t kCooldownMs = 4000;

  SoundAlertDetector() {
    static constexpr float kFreqs[kBins] = {
        420.f, 523.f, 660.f, 784.f, 960.f, 1180.f, 1450.f, 3050.f, 3150.f, 3250.f};
    for (size_t i = 0; i < kBins; ++i) {
      const float omega = 2.0f * 3.14159265f * kFreqs[i] / float(kSampleRateHz);
      coeff_[i] = 2.0f * std::cos(omega);
    }
    for (size_t n = 0; n < kFrameSamples; ++n) {
      hann_[n] = 0.5f * (1.0f - std::cos(2.0f * 3.14159265f * float(n) / float(kFrameSamples - 1u)));
    }
    reset();
  }

  void reset() {
    noiseRms_ = 120.f;
    echoMuteActive_ = false;
    echoMuteStartMs_ = 0;
    lastAlertAtMs_ = 0;
    hasLastAlert_ = false;
    clearTrackers();
  }

  // Feed one 20 ms PCM frame (320 mono 16 kHz int16 samples).
  // Set speakerActive=true while REHBER is playing TTS so self-speech never triggers alerts.
  SoundAlertResult processFrame(const int16_t* samples, size_t count, uint32_t nowMs,
                                bool speakerActive = false) {
    SoundAlertResult out{};
    if (!samples || count < kFrameSamples) return out;

    if (speakerActive) {
      echoMuteActive_ = true;
      echoMuteStartMs_ = nowMs;
      clearTrackers();
      return out;
    }
    if (echoMuteActive_) {
      if (uint32_t(nowMs - echoMuteStartMs_) < kEchoTailMuteMs) {
        clearTrackers();
        return out;
      }
      echoMuteActive_ = false;
    }
    if (hasLastAlert_ && uint32_t(nowMs - lastAlertAtMs_) >= kCooldownMs) {
      hasLastAlert_ = false;
    }

    // 1. Frame energy & Hann-windowed Goertzel 10-bin spectrum (low leakage, smooth inter-bin gain).
    float totalPower = 0.f;
    float s1[kBins]{}, s2[kBins]{};
    for (size_t n = 0; n < kFrameSamples; ++n) {
      const float x = float(samples[n]);
      totalPower += x * x;
      const float xw = x * hann_[n];
      for (size_t b = 0; b < kBins; ++b) {
        const float s0 = xw + coeff_[b] * s1[b] - s2[b];
        s2[b] = s1[b];
        s1[b] = s0;
      }
    }
    const float meanPower = totalPower / float(kFrameSamples);
    const float rms = std::sqrt(meanPower);
    out.rms = rms > 65535.f ? 65535u : uint16_t(rms);

    if (meanPower < 1e-3f) {
      updateNoiseFloor(rms);
      advanceSilence();
      return out;
    }

    float binPower[kBins]{};
    // Exact Hann-window Parseval normalization: 8 * |X_w(k)|^2 / N^2 ~= A^2 / 2 = meanPower.
    const float invN2 = 8.0f / (float(kFrameSamples) * float(kFrameSamples));
    for (size_t b = 0; b < kBins; ++b) {
      const float p = (s1[b] * s1[b] + s2[b] * s2[b] - coeff_[b] * s1[b] * s2[b]) * invN2;
      binPower[b] = p > 0.f ? p : 0.f;
    }

    const float smokeRatio = (binPower[7] + binPower[8] + binPower[9]) / meanPower;
    const float hornRatio = (binPower[0] + binPower[1] + binPower[3] + binPower[4]) / meanPower;

    // Dominant mid-band tonal bin (bins 1..6: 523..1450 Hz)
    int bestMidBin = -1;
    float bestMidPower = 0.f;
    for (int b = 1; b <= 6; ++b) {
      if (binPower[b] > bestMidPower) {
        bestMidPower = binPower[b];
        bestMidBin = b;
      }
    }
    const float midTonalRatio = bestMidPower / meanPower;

    // Update adaptive ambient noise floor slowly when frame is not strongly tonal/loud
    if (rms < noiseRms_ * 2.5f && smokeRatio < 0.30f && midTonalRatio < 0.30f) {
      updateNoiseFloor(rms);
    }

    SoundAlert detected = SoundAlert::None;

    // 2. UL 217 / ISO 8201 Smoke/Fire Alarm (3.0-3.3 kHz pulsing Temporal-3 cadence)
    const bool smokeActive = smokeRatio >= 0.40f && rms >= 550.f && rms >= noiseRms_ * 1.8f;
    if (smokeActive) {
      if (!smokeInOn_) {
        if (smokeOffFrames_ >= 8 && smokeOffFrames_ <= 45 && smokePulses_ > 0) {
          // Valid gap before next beep!
        } else if (smokeOffFrames_ > 45) {
          smokePulses_ = 0;
        }
        smokeInOn_ = true;
        smokeOnFrames_ = 1;
        smokeOffFrames_ = 0;
      } else {
        ++smokeOnFrames_;
        if (smokeOnFrames_ == 10) {  // 200 ms sustained beep
          ++smokePulses_;
          if (smokePulses_ >= 2) {
            detected = SoundAlert::SmokeAlarm;
            smokePulses_ = 0;
          }
        } else if (smokeOnFrames_ > 45) {  // >900 ms steady tone -> not pulsed T3
          smokePulses_ = 0;
        }
      }
    } else {
      if (smokeInOn_) {
        if (smokeOnFrames_ < 8) {
          // Too short click, ignore
          if (smokePulses_ > 0) --smokePulses_;
        }
        smokeInOn_ = false;
        smokeOnFrames_ = 0;
      }
      if (++smokeOffFrames_ > 60) smokePulses_ = 0;
    }

    // 3. Emergency Siren (sweeping tonal pitch across 660..1450 Hz, bins 2..6)
    const bool sirenTone =
        bestMidBin >= 2 && bestMidBin <= 6 && midTonalRatio >= 0.32f && rms >= 450.f;
    if (sirenTone) {
      ++sirenFrames_;
      sirenQuietFrames_ = 0;
      if (sirenLastBin_ != -1 && bestMidBin != sirenLastBin_) {
        ++sirenTransitions_;
      }
      sirenLastBin_ = bestMidBin;
      if (detected == SoundAlert::None && sirenFrames_ >= 35 && sirenTransitions_ >= 3) {
        detected = SoundAlert::Siren;
        sirenFrames_ = 0;
        sirenTransitions_ = 0;
      }
    } else {
      if (++sirenQuietFrames_ > 10) {
        sirenFrames_ = 0;
        sirenTransitions_ = 0;
        sirenLastBin_ = -1;
      }
    }

    // 4. Doorbell (clean 2-note chime transition: stable note A -> distinct stable note B)
    const bool chimeTone =
        bestMidBin >= 1 && bestMidBin <= 5 && midTonalRatio >= 0.48f && rms >= 420.f &&
        smokeRatio < 0.15f;
    if (chimeTone) {
      if (doorStage_ == 0) {
        if (doorNote1Bin_ == bestMidBin) {
          if (++doorNote1Frames_ >= 6) doorStage_ = 1;  // >=120 ms clean first note
        } else {
          doorNote1Bin_ = bestMidBin;
          doorNote1Frames_ = 1;
        }
      } else if (doorStage_ == 1) {
        if (bestMidBin == doorNote1Bin_) {
          if (++doorNote1Frames_ > 35) {  // Too long -> steady tone, not chime
            doorStage_ = 0;
            doorNote1Frames_ = 0;
          }
          doorGapFrames_ = 0;
        } else {
          // Pitch transitioned to note 2!
          doorNote2Bin_ = bestMidBin;
          doorNote2Frames_ = 1;
          doorStage_ = 2;
        }
      } else if (doorStage_ == 2) {
        if (bestMidBin == doorNote2Bin_) {
          if (++doorNote2Frames_ >= 6 && sirenTransitions_ < 3) {
            if (detected == SoundAlert::None) detected = SoundAlert::Doorbell;
            doorStage_ = 0;
            doorNote1Frames_ = doorNote2Frames_ = doorGapFrames_ = 0;
          }
        } else {
          doorStage_ = 0;
          doorNote1Frames_ = doorNote2Frames_ = 0;
        }
      }
    } else {
      if (doorStage_ == 1) {
        if (++doorGapFrames_ > 15) {  // >300 ms silence resets chime wait
          doorStage_ = 0;
          doorNote1Frames_ = doorGapFrames_ = 0;
        }
      } else {
        doorStage_ = 0;
        doorNote1Frames_ = doorNote2Frames_ = doorGapFrames_ = 0;
      }
    }

    // 5. Vehicle Horn (loud sustained low-mid harmonic blast, steady without siren sweeps)
    const bool hornActive =
        hornRatio >= 0.42f && rms >= 1300.f && rms >= noiseRms_ * 2.5f &&
        smokeRatio < 0.15f && sirenTransitions_ < 2;
    if (hornActive) {
      if (++hornFrames_ >= 16) {  // >=320 ms sustained blast
        if (detected == SoundAlert::None) detected = SoundAlert::CarHorn;
        hornFrames_ = 0;
      }
    } else {
      hornFrames_ = 0;
    }

    // Apply cooldown (higher-priority SmokeAlarm may override recent lower alerts)
    if (detected != SoundAlert::None) {
      const bool inCooldown =
          hasLastAlert_ && uint32_t(nowMs - lastAlertAtMs_) < kCooldownMs;
      if (!inCooldown || (detected == SoundAlert::SmokeAlarm && lastAlertType_ != SoundAlert::SmokeAlarm)) {
        hasLastAlert_ = true;
        lastAlertAtMs_ = nowMs;
        lastAlertType_ = detected;
        out.alert = detected;
        out.tacton = soundAlertTacton(detected);
      }
    }
    return out;
  }

 private:
  static constexpr size_t kBins = 10;

  void updateNoiseFloor(float rms) {
    noiseRms_ = 0.98f * noiseRms_ + 0.02f * rms;
    if (noiseRms_ < 60.f) noiseRms_ = 60.f;
  }

  void advanceSilence() {
    if (smokeInOn_) {
      smokeInOn_ = false;
      smokeOnFrames_ = 0;
    }
    if (++smokeOffFrames_ > 60) smokePulses_ = 0;
    if (++sirenQuietFrames_ > 10) {
      sirenFrames_ = 0;
      sirenTransitions_ = 0;
      sirenLastBin_ = -1;
    }
    hornFrames_ = 0;
    if (doorStage_ == 1) {
      if (++doorGapFrames_ > 15) doorStage_ = 0;
    } else {
      doorStage_ = 0;
    }
  }

  void clearTrackers() {
    smokeInOn_ = false;
    smokeOnFrames_ = smokeOffFrames_ = smokePulses_ = 0;
    sirenFrames_ = sirenQuietFrames_ = sirenTransitions_ = 0;
    sirenLastBin_ = -1;
    hornFrames_ = 0;
    doorStage_ = doorNote1Frames_ = doorNote2Frames_ = doorGapFrames_ = 0;
    doorNote1Bin_ = doorNote2Bin_ = -1;
  }

  static constexpr uint32_t kEchoTailMuteMs = 200u;
  float coeff_[kBins]{};
  float hann_[kFrameSamples]{};
  float noiseRms_ = 120.f;
  bool echoMuteActive_ = false;
  uint32_t echoMuteStartMs_ = 0;
  uint32_t lastAlertAtMs_ = 0;
  bool hasLastAlert_ = false;
  SoundAlert lastAlertType_ = SoundAlert::None;

  bool smokeInOn_ = false;
  uint16_t smokeOnFrames_ = 0, smokeOffFrames_ = 0, smokePulses_ = 0;
  uint16_t sirenFrames_ = 0, sirenQuietFrames_ = 0, sirenTransitions_ = 0;
  int sirenLastBin_ = -1;
  uint16_t hornFrames_ = 0;
  uint8_t doorStage_ = 0;
  uint16_t doorNote1Frames_ = 0, doorNote2Frames_ = 0, doorGapFrames_ = 0;
  int doorNote1Bin_ = -1, doorNote2Bin_ = -1;
};

}  // namespace rehber::sensors
