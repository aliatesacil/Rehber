#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>
// Streaming log-mel front end for the on-device sound classifier (C++17, header-only, zero heap,
// float only). Its training twin is scripts/firmware/sound_features.py (same constants, same math);
// tests/media/sound_recognizer_test.cpp checks the two agree.
//
//   input   16 kHz mono int16, pushed one 20 ms hop (320 samples) at a time
//   frame   the last 512 samples (32 ms; the first frames see zeros before the stream),
//           scaled by 1/32768, periodic Hann window
//   FFT     512-point real FFT (a 256-point complex radix-2 FFT plus the split step)
//   power   |X[k]|^2, k = 0..256 (31.25 Hz bins)
//   mel     40 triangular bands, HTK mel scale, edges 60 Hz .. 7000 Hz, triangles linear in Hz,
//           peak weight 1 (no area normalisation; the model's input scaling absorbs it)
//   log     ln(mel + 1e-5): the additive floor sits near a quiet room through the PDM mic at the PoC's
//           +12 dB gain (about -80 dBFS white noise), so digital silence in the training clips and
//           the real microphone's self-noise map to similar values.
// Why 7000 Hz: the ESC-50 resampler (scripts/tests/eval_glass_break.py) is flat only to 7.2 kHz and the
// ESP32 PDM decimator's roll-off above ~7 kHz is unknown; bands there would learn the filters, not sounds.
// Cost per hop: ~1.3k butterflies' worth (~12k flops) + 40 logf. State ~9 KB (tables, history, FFT
// buffer): keep the object static (the PoC mic reader task has a 3 KB stack). No IRAM needed.
namespace rehber::sensors {

class LogMel {
 public:
  static constexpr uint32_t kSampleRateHz = 16000;
  static constexpr size_t kHop = 320;   // 20 ms
  static constexpr size_t kWin = 512;   // 32 ms analysis window == FFT size
  static constexpr size_t kBins = kWin / 2 + 1;
  static constexpr size_t kMels = 40;
  static constexpr float kFminHz = 60.f;
  static constexpr float kFmaxHz = 7000.f;
  static constexpr float kLogFloor = 1e-5f;

  LogMel() {
    constexpr float kPi = 3.14159265358979f;
    for (size_t n = 0; n < kWin; ++n) {
      hann_[n] = 0.5f - 0.5f * std::cos(2.f * kPi * float(n) / float(kWin));
    }
    for (size_t k = 0; k < kHalf; ++k) {  // W_512^k = exp(-2 pi i k / 512)
      cos_[k] = std::cos(2.f * kPi * float(k) / float(kWin));
      sin_[k] = -std::sin(2.f * kPi * float(k) / float(kWin));
    }
    for (size_t i = 0; i < kHalf; ++i) {  // 8-bit reversal for the 256-point FFT
      size_t r = 0;
      for (size_t b = 0; b < 8; ++b) r |= ((i >> b) & 1u) << (7 - b);
      bitrev_[i] = uint8_t(r);
    }
    // Mel edges (42 points: band b spans edge b .. edge b+2 with its peak at edge b+1).
    float edge[kMels + 2];
    const float m0 = hzToMel(kFminHz), m1 = hzToMel(kFmaxHz);
    for (size_t i = 0; i < kMels + 2; ++i) {
      edge[i] = melToHz(m0 + (m1 - m0) * float(i) / float(kMels + 1));
    }
    for (size_t k = 0; k < kBins; ++k) {
      const float f = float(k) * float(kSampleRateHz) / float(kWin);
      band_[k] = -1;
      wUp_[k] = 0.f;
      for (size_t j = 0; j + 1 < kMels + 2; ++j) {
        if (f >= edge[j] && f < edge[j + 1]) {
          band_[k] = int8_t(j);  // rising edge of band j (if j < kMels), falling edge of band j - 1
          wUp_[k] = (f - edge[j]) / (edge[j + 1] - edge[j]);
          break;
        }
      }
    }
    reset();
  }

  void reset() {
    for (size_t n = 0; n < kWin; ++n) hist_[n] = 0.f;
  }

  // One 20 ms hop in, 40 log-mel values out.
  void push(const int16_t* hop320, float* outMel40) {
    constexpr float kScale = 1.f / 32768.f;
    for (size_t n = 0; n < kWin - kHop; ++n) hist_[n] = hist_[n + kHop];
    for (size_t n = 0; n < kHop; ++n) hist_[kWin - kHop + n] = float(hop320[n]) * kScale;

    // Pack the windowed real frame as 256 complex values z[n] = x[2n] + i x[2n+1], bit-reversed.
    for (size_t n = 0; n < kHalf; ++n) {
      const size_t r = bitrev_[n];
      re_[r] = hist_[2 * n] * hann_[2 * n];
      im_[r] = hist_[2 * n + 1] * hann_[2 * n + 1];
    }
    // 256-point radix-2 DIT; W_256^m = W_512^(2m).
    for (size_t len = 2; len <= kHalf; len <<= 1) {
      const size_t half = len >> 1;
      const size_t step = (kHalf / len) * 2;  // index step in the W_512 table
      for (size_t base = 0; base < kHalf; base += len) {
        for (size_t j = 0; j < half; ++j) {
          const float wr = cos_[j * step], wi = sin_[j * step];
          const size_t a = base + j, b = a + half;
          const float tr = re_[b] * wr - im_[b] * wi;
          const float ti = re_[b] * wi + im_[b] * wr;
          re_[b] = re_[a] - tr;
          im_[b] = im_[a] - ti;
          re_[a] += tr;
          im_[a] += ti;
        }
      }
    }
    // Split step: X[k] = E[k] + W_512^k O[k], E = (Z[k] + conj Z[256-k]) / 2,
    // O = (Z[k] - conj Z[256-k]) / 2i; power only.
    float mel[kMels];
    for (size_t b = 0; b < kMels; ++b) mel[b] = 0.f;
    for (size_t k = 0; k < kBins; ++k) {
      float p;
      if (k == 0 || k == kHalf) {
        const float v = k == 0 ? re_[0] + im_[0] : re_[0] - im_[0];
        p = v * v;
      } else {
        const size_t m = kHalf - k;
        const float er = 0.5f * (re_[k] + re_[m]), ei = 0.5f * (im_[k] - im_[m]);
        const float orr = 0.5f * (im_[k] + im_[m]), oi = -0.5f * (re_[k] - re_[m]);
        const float xr = er + cos_[k] * orr - sin_[k] * oi;
        const float xi = ei + cos_[k] * oi + sin_[k] * orr;
        p = xr * xr + xi * xi;
      }
      const int j = band_[k];
      if (j < 0) continue;
      const float w = wUp_[k];
      if (j < int(kMels)) mel[j] += w * p;
      if (j >= 1) mel[j - 1] += (1.f - w) * p;
    }
    for (size_t b = 0; b < kMels; ++b) outMel40[b] = std::log(mel[b] + kLogFloor);
  }

  static float hzToMel(float hz) { return 2595.f * std::log10(1.f + hz / 700.f); }
  static float melToHz(float mel) { return 700.f * (std::pow(10.f, mel / 2595.f) - 1.f); }

 private:
  static constexpr size_t kHalf = kWin / 2;  // 256
  float hist_[kWin];
  float hann_[kWin];
  float cos_[kHalf], sin_[kHalf];
  float re_[kHalf], im_[kHalf];
  float wUp_[kBins];
  int8_t band_[kBins];
  uint8_t bitrev_[kHalf];
};

}  // namespace rehber::sensors
