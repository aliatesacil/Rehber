#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
// Ultra-clear, low-latency real-time audio front-end for REHBER v83 (C++17, zero heap, 16 kHz).
// Operates on 10 ms sub-frames (160 samples) so speech onset and safety preemption stay ultra-fast:
//   1) 2nd-order Butterworth 100 Hz High-Pass Filter per mic (kills wrist bumps & wind rumble)
//   2) Dual-MEMS Delay-and-Sum Beamformer + Cross-Channel Wind-Coherence Suppressor
//      (37.3 mm MK1+MK2 array: boosts coherent mouth speech, switches away from wind-blasted port)
//   3) Adaptive Soft-Knee Noise Gate + Fast Soft-Limiting AGC (lifts quiet arm's-length speech
//      up to +18 dB without clipping loud sirens or shouts)
//   4) Ultra-Fast <= 30 ms Speech VAD + 100 ms RAM Pre-Roll Ring Buffer (never clips the first
//      syllable of "Oku!" or "Dur!", and ends speech after 240 ms silence for rapid handoff).
namespace rehber::sensors {

struct AudioFrontEndStatus {
  uint16_t rawRms = 0;
  uint16_t cleanRms = 0;
  uint16_t noiseFloorRms = 0;
  float coherence = 1.0f;       // [0..1] dual-mic signal coherence (low -> uncorrelated wind)
  float agcGain = 1.0f;         // Applied linear gain
  int8_t steerLagSamples = 0;   // -1, 0, +1 delay alignment between MK1 and MK2
  bool windSuppressed = false;
  bool speechActive = false;
  bool speechStarted = false;   // Rising edge (<= 30 ms from voice onset)
  bool speechEnded = false;     // Falling edge (240 ms trailing silence)
};

class AudioFrontEnd {
 public:
  static constexpr uint32_t kSampleRateHz = 16000;
  static constexpr size_t kSubFrameSamples = 160;   // 10 ms @ 16 kHz
  static constexpr uint32_t kSubFrameMs = 10;
  static constexpr size_t kPreRollFrames = 10;      // 100 ms RAM pre-roll buffer
  static constexpr size_t kPreRollSamples = kPreRollFrames * kSubFrameSamples;
  static constexpr uint8_t kVadOnsetFrames = 3;     // 30 ms speech start detection
  static constexpr uint8_t kVadHangoverFrames = 24; // 240 ms crisp end-of-speech

  AudioFrontEnd() {
    // Cascaded 4th-order (2x 2nd-order) Butterworth HPF @ fc = 120 Hz, fs = 16000 Hz.
    // Gives ~-48 dB rejection at 30 Hz wind/bump rumble while staying flat (<0.05 dB) on speech/alarms.
    constexpr float kPi = 3.14159265358979323846f;
    const float k = std::tan(kPi * 120.0f / float(kSampleRateHz));
    const float q1 = 0.541196100146197f;  // 4th-order Butterworth stage 1 Q
    const float q2 = 1.3065629648763766f; // 4th-order Butterworth stage 2 Q
    initHighPass(hp1a_, k, q1);
    initHighPass(hp1b_, k, q2);
    initHighPass(hp2a_, k, q1);
    initHighPass(hp2b_, k, q2);
    reset();
  }

  void reset() {
    hp1a_.clear();
    hp1b_.clear();
    hp2a_.clear();
    hp2b_.clear();
    noiseRms_ = 95.0f;
    agcGain_ = 1.0f;
    vadOnCount_ = 0;
    vadOffCount_ = 0;
    speechActive_ = false;
    echoMuteActive_ = false;
    echoMuteStartMs_ = 0;
    preRollWrite_ = 0;
    preRollCount_ = 0;
    std::memset(preRoll_, 0, sizeof(preRoll_));
  }

  // Process a 10 ms dual-MEMS stereo sub-frame (MK1 + MK2 -> clean 160-sample mono output).
  AudioFrontEndStatus processDualFrame(const int16_t* mk1, const int16_t* mk2,
                                       int16_t* cleanOut, size_t count, uint32_t nowMs,
                                       bool speakerActive = false) {
    AudioFrontEndStatus st{};
    if (!mk1 || !mk2 || !cleanOut || count < kSubFrameSamples) return st;

    float f1[kSubFrameSamples];
    float f2[kSubFrameSamples];
    float rawPow = 0.0f;
    float e1 = 0.0f;
    float e2 = 0.0f;
    for (size_t n = 0; n < kSubFrameSamples; ++n) {
      const float r1 = float(mk1[n]);
      rawPow += r1 * r1;
      f1[n] = hp1b_.step(hp1a_.step(r1));
      f2[n] = hp2b_.step(hp2a_.step(float(mk2[n])));
      e1 += f1[n] * f1[n];
      e2 += f2[n] * f2[n];
    }
    st.rawRms = clampU16(std::sqrt(rawPow / float(kSubFrameSamples)));

    // 1. Cross-channel lag search over {-1, 0, +1} samples (covers full 37.3 mm baseline @ 16 kHz).
    int bestLag = 0;
    float bestDot = -1e30f;
    for (int lag = -1; lag <= 1; ++lag) {
      float dot = 0.0f;
      for (size_t n = 1; n + 1 < kSubFrameSamples; ++n) {
        dot += f1[n] * f2[size_t(int(n) + lag)];
      }
      if (dot > bestDot) {
        bestDot = dot;
        bestLag = lag;
      }
    }
    const float denom = std::sqrt(e1 * e2) + 1e-3f;
    float coh = bestDot / denom;
    if (coh < 0.0f) coh = 0.0f;
    if (coh > 1.0f) coh = 1.0f;
    st.coherence = coh;
    st.steerLagSamples = int8_t(bestLag);

    // 2. Adaptive dual-mic combination + asymmetric wind-port dodge + coherence suppression.
    float w1 = 0.5f;
    float w2 = 0.5f;
    float windGain = 1.0f;
    const float minE = (e1 < e2 ? e1 : e2) + 1.0f;
    const float maxE = (e1 > e2 ? e1 : e2);
    const float energyRatio = maxE / minE;

    if (coh < 0.35f && energyRatio > 3.5f) {
      // Uncorrelated gust blasting one port: lean strongly onto the quieter, clean mic.
      if (e1 < e2) {
        w1 = 0.88f;
        w2 = 0.12f;
      } else {
        w1 = 0.12f;
        w2 = 0.88f;
      }
      st.windSuppressed = true;
    } else if (coh < 0.50f && (e1 + e2) > 2.0f * float(kSubFrameSamples) * 140.0f * 140.0f) {
      // Both mics hit by diffuse uncorrelated wind turbulence: smoothly attenuate.
      windGain = 0.25f + 0.75f * (coh / 0.50f);
      st.windSuppressed = true;
    }

    float beam[kSubFrameSamples];
    for (size_t n = 0; n < kSubFrameSamples; ++n) {
      int idx2 = int(n) + bestLag;
      if (idx2 < 0) idx2 = 0;
      if (idx2 >= int(kSubFrameSamples)) idx2 = int(kSubFrameSamples) - 1;
      beam[n] = (w1 * f1[n] + w2 * f2[size_t(idx2)]) * windGain;
    }

    finishCommonStage(beam, cleanOut, nowMs, speakerActive, st);
    return st;
  }

  // Process a 10 ms single-mic mono sub-frame (for single-mic hardware or Android phone mic).
  AudioFrontEndStatus processMonoFrame(const int16_t* mono, int16_t* cleanOut, size_t count,
                                       uint32_t nowMs, bool speakerActive = false) {
    AudioFrontEndStatus st{};
    if (!mono || !cleanOut || count < kSubFrameSamples) return st;

    float filtered[kSubFrameSamples];
    float rawPow = 0.0f;
    for (size_t n = 0; n < kSubFrameSamples; ++n) {
      const float r = float(mono[n]);
      rawPow += r * r;
      filtered[n] = hp1b_.step(hp1a_.step(r));
    }
    st.rawRms = clampU16(std::sqrt(rawPow / float(kSubFrameSamples)));
    st.coherence = 1.0f;
    st.steerLagSamples = 0;
    finishCommonStage(filtered, cleanOut, nowMs, speakerActive, st);
    return st;
  }

  // Copies up to 100 ms of chronological pre-roll PCM samples (oldest first) for zero-clipping ASR.
  size_t copyPreRoll(int16_t* dst, size_t maxSamples) const {
    if (!dst || maxSamples == 0 || preRollCount_ == 0) return 0;
    const size_t avail = preRollCount_;
    const size_t n = avail < maxSamples ? avail : maxSamples;
    const size_t start = (preRollWrite_ + kPreRollSamples - n) % kPreRollSamples;
    for (size_t i = 0; i < n; ++i) {
      dst[i] = preRoll_[(start + i) % kPreRollSamples];
    }
    return n;
  }

 private:
  struct Biquad {
    float b0 = 1.0f, b1 = 0.0f, b2 = 0.0f, a1 = 0.0f, a2 = 0.0f;
    float x1 = 0.0f, x2 = 0.0f, y1 = 0.0f, y2 = 0.0f;
    void clear() { x1 = x2 = y1 = y2 = 0.0f; }
    float step(float x) {
      const float y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
      x2 = x1;
      x1 = x;
      y2 = y1;
      y1 = y;
      return y;
    }
  };

  static void initHighPass(Biquad& bq, float k, float q) {
    const float kOverQ = k / q;
    const float norm = 1.0f / (1.0f + kOverQ + k * k);
    bq.b0 = norm;
    bq.b1 = -2.0f * norm;
    bq.b2 = norm;
    bq.a1 = 2.0f * (k * k - 1.0f) * norm;
    bq.a2 = (1.0f - kOverQ + k * k) * norm;
  }

  static uint16_t clampU16(float v) {
    if (v <= 0.0f) return 0u;
    if (v >= 65535.0f) return 65535u;
    return uint16_t(v);
  }

  static int16_t softLimitInt16(float x) {
    constexpr float kKnee = 26000.0f;
    constexpr float kMax = 32700.0f;
    const float ax = std::fabs(x);
    if (ax <= kKnee) return int16_t(x);
    const float over = ax - kKnee;
    const float range = kMax - kKnee;
    const float compressed = kKnee + range * (over / (over + range));
    return int16_t(x >= 0.0f ? compressed : -compressed);
  }

  void finishCommonStage(const float* buf, int16_t* cleanOut, uint32_t nowMs, bool speakerActive,
                         AudioFrontEndStatus& st) {
    float powSum = 0.0f;
    uint32_t zcrCount = 0;
    for (size_t n = 0; n < kSubFrameSamples; ++n) {
      powSum += buf[n] * buf[n];
      if (n > 0 && ((buf[n] >= 0.0f) != (buf[n - 1] >= 0.0f))) ++zcrCount;
    }
    const float preRms = std::sqrt(powSum / float(kSubFrameSamples));
    const float zcr = float(zcrCount) / float(kSubFrameSamples - 1u);

    // Update adaptive ambient noise floor when signal is quiet and not speech.
    if (!speakerActive && preRms < noiseRms_ * 2.1f) {
      const float alpha = (preRms < noiseRms_) ? 0.08f : 0.015f;
      noiseRms_ = (1.0f - alpha) * noiseRms_ + alpha * preRms;
      if (noiseRms_ < 35.0f) noiseRms_ = 35.0f;
      if (noiseRms_ > 900.0f) noiseRms_ = 900.0f;
    }
    st.noiseFloorRms = clampU16(noiseRms_);

    // Soft-knee noise gate + fast AGC (boosts faint voice cleanly, never boosts dead silence).
    constexpr float kTargetRms = 4200.0f;
    constexpr float kMinGain = 0.25f;
    constexpr float kMaxGain = 8.0f;  // +18 dB max boost for arm's-length voice
    float desiredGain = agcGain_;
    float gateScale = 1.0f;

    if (preRms < noiseRms_ * 1.45f || zcr < 0.015f) {
      gateScale = 0.35f;  // Gentle downward expansion suppresses hiss and sub-bass wind rumble
      desiredGain = 1.0f;
    } else {
      desiredGain = kTargetRms / (preRms + 1.0f);
      if (desiredGain < kMinGain) desiredGain = kMinGain;
      if (desiredGain > kMaxGain) desiredGain = kMaxGain;
    }
    const float rate = (desiredGain < agcGain_) ? 0.35f : 0.14f;
    agcGain_ += rate * (desiredGain - agcGain_);
    const float appliedGain = agcGain_ * gateScale;
    st.agcGain = appliedGain;

    float outPow = 0.0f;
    for (size_t n = 0; n < kSubFrameSamples; ++n) {
      const int16_t s = softLimitInt16(buf[n] * appliedGain);
      cleanOut[n] = s;
      outPow += float(s) * float(s);
      preRoll_[preRollWrite_] = s;
      preRollWrite_ = (preRollWrite_ + 1u) % kPreRollSamples;
      if (preRollCount_ < kPreRollSamples) ++preRollCount_;
    }
    st.cleanRms = clampU16(std::sqrt(outPow / float(kSubFrameSamples)));

    // Fast <= 30 ms Voice Activity Detection with wrap-safe self-TTS echo tail guard.
    if (speakerActive) {
      echoMuteActive_ = true;
      echoMuteStartMs_ = nowMs;
    } else if (echoMuteActive_ && uint32_t(nowMs - echoMuteStartMs_) >= kEchoTailMuteMs) {
      echoMuteActive_ = false;
    }
    const bool muted = speakerActive || echoMuteActive_;

    const float vadThresh = (noiseRms_ * 2.4f > 220.0f) ? (noiseRms_ * 2.4f) : 220.0f;
    const bool frameSpeech = !muted && !st.windSuppressed && preRms >= vadThresh &&
                             zcr >= 0.015f && zcr <= 0.42f;
    if (frameSpeech) {
      vadOffCount_ = 0;
      if (!speechActive_) {
        if (++vadOnCount_ >= kVadOnsetFrames) {
          speechActive_ = true;
          st.speechStarted = true;
        }
      }
    } else {
      vadOnCount_ = 0;
      if (speechActive_) {
        if (muted || ++vadOffCount_ >= kVadHangoverFrames) {
          speechActive_ = false;
          vadOffCount_ = 0;
          st.speechEnded = true;
        }
      }
    }
    st.speechActive = speechActive_;
  }

  Biquad hp1a_{};
  Biquad hp1b_{};
  Biquad hp2a_{};
  Biquad hp2b_{};
  float noiseRms_ = 95.0f;
  float agcGain_ = 1.0f;
  uint8_t vadOnCount_ = 0;
  uint8_t vadOffCount_ = 0;
  static constexpr uint32_t kEchoTailMuteMs = 160u;
  bool speechActive_ = false;
  bool echoMuteActive_ = false;
  uint32_t echoMuteStartMs_ = 0;
  int16_t preRoll_[kPreRollSamples]{};
  size_t preRollWrite_ = 0;
  size_t preRollCount_ = 0;
};

}  // namespace rehber::sensors
