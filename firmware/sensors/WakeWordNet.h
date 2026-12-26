#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>
#include "SoundClassifierInt8.h"
#include "WakeWordWeightsInt8.h"
// "Rehber" on the watch: a small streaming network over the log-mel frames of LogMel.h (C++17, header-only, zero heap).
//
//   input    one frame of 40 log-mels every 20 ms
//   network  3x3 conv stride 2 -> depthwise-separable blocks (3x3 + 1x1, ReLU) -> mean over frequency and the last
//            kPool columns -> one number. No padding in time: a column never changes once computed, so every layer keeps
//            its last three input rows and nothing is computed twice
//   output   a probability every kHopFrames frames (160 ms) from the last kFirstFrames frames (1.42 s)
//   numbers  int8 weights, uint8 activations, int32 sums; the arithmetic of SoundClassifierInt8.h
//   source   scripts/tests/wake_net.py trains, scripts/firmware/wake_net_quantize.py writes the tables; the same network
//            runs in numpy on the bridge (scripts/hardware/wake_word.py WakeNet)
// Speed on a board: NOT measured. kMacsPerScore says what it asks for.
namespace rehber::sensors {

template <class Kernel = SoundInt8PortableDot>
class WakeWordNetT {
  static constexpr int kMels = wake_model::kMels, kBlocks = wake_model::kNumBlocks, kPool = wake_model::kPool;

  static constexpr int bandsIn(int layer) {   // layer 0 = stem, 1.. = blocks
    int f = kMels;
    for (int i = 0; i < layer; ++i) f = (f - 1) / strideOf(i) + 1;
    return f;
  }
  static constexpr int channelsIn(int layer) {
    return layer == 0 ? 1 : (layer == 1 ? wake_model::kStem : wake_model::kBlockOut[layer - 2]);
  }
  static constexpr int strideOf(int layer) { return layer == 0 ? 2 : wake_model::kBlockStride[layer - 1]; }
  static constexpr size_t rowBytes(int layer) { return size_t(bandsIn(layer)) * size_t(channelsIn(layer)); }
  static constexpr size_t ringAt(int layer) {
    size_t n = 0;
    for (int i = 0; i < layer; ++i) n += 3u * rowBytes(i);
    return n;
  }
  static constexpr int kOutBands = bandsIn(kBlocks + 1);
  static constexpr int kOutChannels = channelsIn(kBlocks + 1);
  static constexpr int maxChannels() {
    int m = wake_model::kStem;
    for (int i = 0; i < kBlocks; ++i) m = wake_model::kBlockOut[i] > m ? wake_model::kBlockOut[i] : m;
    return m;
  }
  static constexpr size_t weightCount() {
    size_t n = 9u * size_t(wake_model::kStem);
    for (int i = 1; i <= kBlocks; ++i) n += 9u * size_t(channelsIn(i)) + size_t(channelsIn(i)) * size_t(channelsIn(i + 1));
    return n + size_t(kOutChannels);
  }
  static_assert(weightCount() == wake_model::kWeightCount, "WakeWordWeightsInt8.h does not match the architecture");

 public:
  static constexpr int kHopFrames = [] {
    int j = 1;
    for (int i = 0; i <= kBlocks; ++i) j *= strideOf(i);
    return j;
  }();
  static constexpr int kFirstFrames = [] {
    int rf = 1, j = 1;
    for (int i = 0; i <= kBlocks; ++i) {
      rf += 2 * j;
      j *= strideOf(i);
    }
    return rf + (kPool - 1) * j;
  }();
  static constexpr size_t kMacsPerScore = [] {
    size_t n = 0;
    int rows = kHopFrames;
    for (int i = 0; i <= kBlocks; ++i) {
      rows /= strideOf(i);
      const size_t f = size_t(bandsIn(i + 1)), out = size_t(channelsIn(i + 1));
      n += size_t(rows) * f * (i == 0 ? 9u * out : size_t(channelsIn(i)) * (9u + out));
    }
    return n + size_t(kOutChannels);
  }();

  void reset() {
    for (uint32_t& n : seen_) n = 0;
    columns_ = 0;
  }

  // One 20 ms frame of LogMel.h. True: a new score is ready.
  bool push(const float* mel) {
    int8_t* x = reinterpret_cast<int8_t*>(slot(0));
    for (int b = 0; b < kMels; ++b) {
      float v = (mel[b] - wake_model::kInMean[b]) * wake_model::kInScale[b];
      v = v >= 0.f ? v + 0.5f : v - 0.5f;
      x[b] = int8_t(v > 127.f ? 127.f : (v < -127.f ? -127.f : v));
    }
    const int8_t* w = wake_model::kWeights;
    size_t ch = 0;   // first channel of the layer in the bias / mult / shift tables
    for (int layer = 0; layer <= kBlocks; ++layer) {
      const uint32_t n = ++seen_[layer];
      if (n < 3u || (n - 3u) % uint32_t(strideOf(layer)) != 0u) return false;
      uint8_t* out = layer == kBlocks ? last_ : slot(layer + 1);
      if (layer == 0) {
        stem(w, out);
        w += 9 * wake_model::kStem;
        ch += size_t(wake_model::kStem);
      } else {
        block(layer, w, ch, out);
        w += 9 * channelsIn(layer) + channelsIn(layer) * channelsIn(layer + 1);
        ch += size_t(channelsIn(layer)) + size_t(channelsIn(layer + 1));
      }
    }
    int32_t* sum = sums_[columns_ % uint32_t(kPool)];
    for (int k = 0; k < kOutChannels; ++k) {
      sum[k] = 0;
      for (int f = 0; f < kOutBands; ++f) sum[k] += last_[f * kOutChannels + k];
    }
    if (++columns_ < uint32_t(kPool)) return false;
    acc_ = 0;
    for (const auto& s : sums_)
      for (int k = 0; k < kOutChannels; ++k) acc_ += int32_t(w[k]) * s[k];
    return true;
  }

  int32_t accumulator() const { return acc_; }
  float probability() const {
    const float z = float(acc_) * (wake_model::kFcScale / float(kOutBands * kPool)) + wake_model::kFcBias;
    return 1.f / (1.f + std::exp(-z));
  }

 private:
  uint8_t* slot(int layer) { return ring_ + ringAt(layer) + size_t(seen_[layer] % 3u) * rowBytes(layer); }
  const uint8_t* row(int layer, int age) const {   // age 0 = the oldest of the last three
    return ring_ + ringAt(layer) + size_t((seen_[layer] + uint32_t(age)) % 3u) * rowBytes(layer);
  }
  static uint8_t requant(int32_t acc, size_t k) {
    if (acc <= 0) return 0;
    const int s = wake_model::kShift[k];
    const int64_t v = (int64_t(acc) * wake_model::kMult[k] + (int64_t(1) << (s - 1))) >> s;
    return uint8_t(v > 255 ? 255 : v);
  }

  void stem(const int8_t* w, uint8_t* out) {
    constexpr int c = wake_model::kStem;
    int32_t acc[c];
    for (int j = 0; j < bandsIn(1); ++j) {
      for (int k = 0; k < c; ++k) acc[k] = wake_model::kBias[k];
      for (int kt = 0; kt < 3; ++kt) {
        const int8_t* in = reinterpret_cast<const int8_t*>(row(0, kt));
        for (int kf = 0; kf < 3; ++kf) {
          const int f = 2 * j - 1 + kf;
          if (f < 0 || f >= kMels) continue;
          const int32_t v = in[f];
          const int8_t* wt = w + (kt * 3 + kf) * c;
          for (int k = 0; k < c; ++k) acc[k] += int32_t(wt[k]) * v;
        }
      }
      for (int k = 0; k < c; ++k) out[j * c + k] = requant(acc[k], size_t(k));
    }
  }

  void block(int layer, const int8_t* w, size_t ch, uint8_t* out) {
    const int c = channelsIn(layer), co = channelsIn(layer + 1), st = strideOf(layer), f = bandsIn(layer), fo = bandsIn(layer + 1);
    const int8_t* pw = w + 9 * c;
    int32_t acc[kMaxChannels];
    uint8_t mid[kMaxChannels];
    for (int j = 0; j < fo; ++j) {
      for (int k = 0; k < c; ++k) acc[k] = wake_model::kBias[ch + size_t(k)];
      for (int kt = 0; kt < 3; ++kt) {
        const uint8_t* in = row(layer, kt);
        for (int kf = 0; kf < 3; ++kf) {
          const int fi = st * j - 1 + kf;
          if (fi < 0 || fi >= f) continue;
          const uint8_t* src = in + fi * c;
          const int8_t* wt = w + (kt * 3 + kf) * c;
          for (int k = 0; k < c; ++k) acc[k] += int32_t(wt[k]) * int32_t(src[k]);
        }
      }
      for (int k = 0; k < c; ++k) mid[k] = requant(acc[k], ch + size_t(k));
      const size_t pc = ch + size_t(c);
      for (int o = 0; o < co; ++o)
        out[j * co + o] = requant(wake_model::kBias[pc + size_t(o)] + Kernel::dot(pw + o * c, mid, c), pc + size_t(o));
    }
  }

  static constexpr int kMaxChannels = maxChannels();
  uint32_t seen_[size_t(kBlocks) + 1u]{};
  uint32_t columns_ = 0;
  int32_t acc_ = 0;
  int32_t sums_[size_t(kPool)][size_t(kOutChannels)]{};
  uint8_t last_[size_t(kOutBands) * size_t(kOutChannels)]{};
  alignas(4) uint8_t ring_[ringAt(kBlocks + 1)]{};
};

using WakeWordNet = WakeWordNetT<>;

// Scores -> wakes: one per word, none over the watch's own voice or motor.
class WakeWordSpotter {
 public:
  explicit WakeWordSpotter(float threshold = wake_model::kThreshold) : threshold_(threshold) {}
  bool onScore(float p, uint32_t nowMs, bool selfNoise) {
    if (selfNoise) {
      hold(nowMs, kWindowMs);
      return false;
    }
    if (held_ && int32_t(nowMs - until_) < 0) return false;
    held_ = false;
    if (p < threshold_) return false;
    hold(nowMs, kRestMs);
    return true;
  }

 private:
  static constexpr uint32_t kWindowMs = WakeWordNet::kFirstFrames * 20u;   // a score still sees this much of the past
  static constexpr uint32_t kRestMs = 2000;
  void hold(uint32_t nowMs, uint32_t ms) {
    held_ = true;
    until_ = nowMs + ms;
  }
  float threshold_;
  bool held_ = false;
  uint32_t until_ = 0;
};

}  // namespace rehber::sensors
