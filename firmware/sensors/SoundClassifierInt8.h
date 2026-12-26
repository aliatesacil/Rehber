#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>
#include "SoundClassifier.h"
#include "SoundModelWeightsInt8.h"
// Integer version of SoundClassifier.h: same network, same input window, same outputs, int8 weights and
// uint8 activations (C++17, header-only, zero heap). Weights and the reference implementation come from
// scripts/firmware/sound_model_quantize.py; the host test (tests/media/sound_classifier_int8_test.cpp)
// checks the integers agree exactly.
//
//   tables    ~30 KB in flash instead of 98.6 KB: int8 weights plus a bias, a multiplier and a shift per channel
//   scratch   ~16 KB instead of 63.4 KB: it fits internal RAM, the float one needs PSRAM
//   accuracy  ESC-50 5-fold CV against the float model: firmware/sensors/README.md
//   speed     NOT measured on a board. On the classic ESP32 expect no gain from the arithmetic: it has no int8
//             SIMD, and the compiler needs ~6 instructions per MAC here against 5 for the float loop. What can
//             help there is the smaller tables and scratch (32 KB cache, no PSRAM). The ESP32-S3 vector unit
//             needs its own kernel (below).
// Arithmetic per channel: acc = sum(w * x) + bias (int32); out = clamp((acc * mult + 2^(shift-1)) >> shift,
// 0, 255). ReLU outputs have zero point 0, so "clamp at 0" is the ReLU.
namespace rehber::sensors {

// Pointwise kernel (83 % of the MACs). A board with a vector unit passes its own type with the same
// function to SoundClassifierInt8T; everything else stays.
struct SoundInt8PortableDot {
  static int32_t dot(const int8_t* w, const uint8_t* x, int n) {
    int32_t acc = 0;
    int i = 0;
    for (; i + 4 <= n; i += 4, w += 4, x += 4) {   // by four: GCC spends 8 instructions per MAC otherwise
      acc += int32_t(w[0]) * x[0] + int32_t(w[1]) * x[1] + int32_t(w[2]) * x[2] + int32_t(w[3]) * x[3];
    }
    for (; i < n; ++i) acc += int32_t(*w++) * *x++;
    return acc;
  }
};

struct SoundInt8Weights {
  const float* inMean = sound_model_int8::kInMean;
  const float* inScale = sound_model_int8::kInScale;
  const float* fcScale = sound_model_int8::kFcScale;
  const float* fcBias = sound_model_int8::kFcBias;
  const int32_t* bias = sound_model_int8::kBias;     // every layer but the last, in network order
  const int32_t* mult = sound_model_int8::kMult;
  const uint8_t* shift = sound_model_int8::kShift;
  const int8_t* w = sound_model_int8::kWeights;      // stem, blocks (depthwise, pointwise), fully connected
};

template <class Kernel = SoundInt8PortableDot>
class SoundClassifierInt8T {
 public:
  static constexpr int kFrames = SoundClassifier::kFrames;
  static constexpr int kMels = SoundClassifier::kMels;
  static constexpr int kClasses = SoundClassifier::kClasses;
  static constexpr int kStem = SoundClassifier::kStem;
  static constexpr int kBlocks = SoundClassifier::kBlocks;

 private:
  static constexpr sound_classifier_detail::Shapes kShapes = sound_classifier_detail::shapes();
  static constexpr size_t kActivationBytes = kShapes.region[0] + kShapes.region[1] + kShapes.row;
  static constexpr int outDim(int n, int stride) { return sound_classifier_detail::outDim(n, stride); }

  static constexpr size_t channelCount() {
    size_t n = size_t(kStem);
    int c = kStem;
    for (int i = 0; i < kBlocks; ++i) {
      n += size_t(c) + size_t(sound_model::kBlockOut[i]);
      c = sound_model::kBlockOut[i];
    }
    return n;
  }

 public:
  static constexpr size_t kChannels = channelCount();
  static constexpr size_t kWeightBytes = SoundClassifier::kWeightFloats - 2u * size_t(kMels) - kChannels - size_t(kClasses);
  static constexpr size_t kScratchBytes = (kActivationBytes + 3u) / 4u * 4u;
  static_assert(kWeightBytes == sound_model_int8::kWeightCount && kChannels == sound_model_int8::kChannelCount,
                "SoundModelWeightsInt8.h does not match the architecture");

  // window: SoundClassifier::kWindowFloats; scratch: kScratchBytes (caller-owned); probs: kClasses.
  // accOut (tests): the integer outputs before the float scaling.
  static void classify(const float* window, uint8_t* scratch, float* probs, float* logitsOut = nullptr,
                       int32_t* accOut = nullptr, const SoundInt8Weights& m = SoundInt8Weights{}) {
    uint8_t* region[2] = {scratch, scratch + kShapes.region[0]};
    uint8_t* row = scratch + kShapes.region[0] + kShapes.region[1];
    const int8_t* w = m.w;
    Channels ch{m.bias, m.mult, m.shift};

    // Input scaling to int8.
    {
      int8_t* x = reinterpret_cast<int8_t*>(region[0]);
      for (int i = 0; i < kFrames; ++i) {
        for (int b = 0; b < kMels; ++b) {
          float v = (window[i * kMels + b] - m.inMean[b]) * m.inScale[b];
          v = v >= 0.f ? v + 0.5f : v - 0.5f;
          x[i * kMels + b] = int8_t(v > 127.f ? 127.f : (v < -127.f ? -127.f : v));
        }
      }
    }
    int t = kFrames, f = kMels, c = kStem;
    // Stem: 3x3 conv, 1 -> kStem channels, stride 2, zero padding 1, ReLU.
    {
      const int to = outDim(t, 2), fo = outDim(f, 2);
      const int8_t* in = reinterpret_cast<const int8_t*>(region[0]);
      int32_t acc[kStem];
      for (int i = 0; i < to; ++i) {
        for (int j = 0; j < fo; ++j) {
          for (int k = 0; k < kStem; ++k) acc[k] = ch.bias[k];
          for (int kt = 0; kt < 3; ++kt) {
            const int ti = 2 * i - 1 + kt;
            if (ti < 0 || ti >= t) continue;
            for (int kf = 0; kf < 3; ++kf) {
              const int fi = 2 * j - 1 + kf;
              if (fi < 0 || fi >= f) continue;
              const int32_t v = in[ti * f + fi];
              const int8_t* wt = w + (kt * 3 + kf) * kStem;
              for (int k = 0; k < kStem; ++k) acc[k] += int32_t(wt[k]) * v;
            }
          }
          uint8_t* o = region[1] + (i * fo + j) * kStem;
          for (int k = 0; k < kStem; ++k) o[k] = ch.requant(acc[k], k);
        }
      }
      w += 9 * kStem;
      ch.advance(kStem);
      t = to;
      f = fo;
    }
    // Depthwise-separable blocks, as in SoundClassifier.h (one depthwise row at a time).
    for (int blk = 0; blk < kBlocks; ++blk) {
      const int co = sound_model::kBlockOut[blk], st = sound_model::kBlockStride[blk];
      const int to = outDim(t, st), fo = outDim(f, st);
      const int8_t* dwW = w;
      const int8_t* pwW = w + 9 * c;
      Channels pw = ch;
      pw.advance(c);
      const uint8_t* in = region[(blk + 1) % 2];
      uint8_t* out = region[blk % 2];
      int32_t acc[kMaxChannels];
      for (int i = 0; i < to; ++i) {
        for (int j = 0; j < fo; ++j) {
          for (int k = 0; k < c; ++k) acc[k] = ch.bias[k];
          for (int kt = 0; kt < 3; ++kt) {
            const int ti = st * i - 1 + kt;
            if (ti < 0 || ti >= t) continue;
            for (int kf = 0; kf < 3; ++kf) {
              const int fi = st * j - 1 + kf;
              if (fi < 0 || fi >= f) continue;
              const uint8_t* src = in + (ti * f + fi) * c;
              const int8_t* wt = dwW + (kt * 3 + kf) * c;
              for (int k = 0; k < c; ++k) acc[k] += int32_t(wt[k]) * int32_t(src[k]);
            }
          }
          uint8_t* r = row + j * c;
          for (int k = 0; k < c; ++k) r[k] = ch.requant(acc[k], k);
        }
        for (int oc = 0; oc < co; ++oc) {
          const int8_t* wr = pwW + oc * c;
          for (int j = 0; j < fo; ++j) {
            out[(i * fo + j) * co + oc] = pw.requant(pw.bias[oc] + Kernel::dot(wr, row + j * c, c), oc);
          }
        }
      }
      w = pwW + co * c;
      ch = pw;
      ch.advance(co);
      t = to;
      f = fo;
      c = co;
    }
    // Global average pool (kept as a sum), fully connected, softmax.
    const uint8_t* in = region[(kBlocks + 1) % 2];
    int32_t sum[kMaxChannels] = {};
    for (int p = 0; p < t * f; ++p) {
      const uint8_t* src = in + p * c;
      for (int k = 0; k < c; ++k) sum[k] += src[k];
    }
    const float invN = 1.f / float(t * f);
    float mx = -1e30f;
    for (int k = 0; k < kClasses; ++k) {
      const int8_t* wr = w + k * c;
      int32_t acc = 0;
      for (int i = 0; i < c; ++i) acc += int32_t(wr[i]) * sum[i];
      if (accOut) accOut[k] = acc;
      probs[k] = float(acc) * (m.fcScale[k] * invN) + m.fcBias[k];
      if (logitsOut) logitsOut[k] = probs[k];
      if (probs[k] > mx) mx = probs[k];
    }
    float total = 0.f;
    for (int k = 0; k < kClasses; ++k) {
      probs[k] = std::exp(probs[k] - mx);
      total += probs[k];
    }
    const float inv = 1.f / total;
    for (int k = 0; k < kClasses; ++k) probs[k] *= inv;
  }

 private:
  static constexpr int maxChannels() {
    int mx = kStem;
    for (int i = 0; i < kBlocks; ++i) mx = sound_model::kBlockOut[i] > mx ? sound_model::kBlockOut[i] : mx;
    return mx;
  }
  static constexpr int kMaxChannels = maxChannels();

  struct Channels {
    const int32_t* bias;
    const int32_t* mult;
    const uint8_t* shift;
    void advance(int n) {
      bias += n;
      mult += n;
      shift += n;
    }
    uint8_t requant(int32_t acc, int k) const {
      if (acc <= 0) return 0;   // ReLU; also skips the 64-bit product for about half of the outputs
      const int64_t v = (int64_t(acc) * mult[k] + (int64_t(1) << (shift[k] - 1))) >> shift[k];
      return uint8_t(v > 255 ? 255 : v);
    }
  };
};

using SoundClassifierInt8 = SoundClassifierInt8T<>;

}  // namespace rehber::sensors
