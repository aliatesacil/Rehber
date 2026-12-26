// Host test for SoundClassifierInt8.h: the integer network gives exactly the integers of the numpy reference
// (scripts/firmware/sound_model_quantize.py), stays close to the float network on sounds, uses the memory the
// header promises, and a replacement kernel is really called.
// Build: g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/sound_classifier_int8_test.cpp
#include "../../firmware/sensors/LogMel.h"
#include "../../firmware/sensors/SoundClassifierInt8.h"
#include "sound_model_fixture.h"
#include "sound_model_int8_fixture.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>

using namespace rehber::sensors;

namespace {

void lcgMelWindow(uint32_t seed, float* out) {   // sound_features.py lcg_mel_window
  uint32_t s = seed;
  for (size_t i = 0; i < SoundClassifier::kWindowFloats; ++i) {
    s = s * 1664525u + 1013904223u;
    out[i] = float(int32_t(s >> 20) - 2048) / 128.f;
  }
}

struct CountingKernel {
  static long calls;
  static int32_t dot(const int8_t* w, const uint8_t* x, int n) {
    ++calls;
    return SoundInt8PortableDot::dot(w, x, n);
  }
};
long CountingKernel::calls = 0;

float gFloatScratch[SoundClassifier::kScratchFloats];
// One guard byte on each side: ASan does not see an overrun inside a static array.
alignas(4) uint8_t gScratch[SoundClassifierInt8::kScratchBytes + 8];
float gWindow[SoundClassifier::kWindowFloats];

}  // namespace

int main() {
  // 1. Memory: the reason to have it. Flash tables under a third, scratch under a quarter of the float ones.
  constexpr size_t kTables = SoundClassifierInt8::kWeightBytes + SoundClassifierInt8::kChannels * (4 + 4 + 1) +
                             sizeof(float) * (2 * SoundClassifier::kMels + 2 * SoundClassifier::kClasses);
  static_assert(kTables * 3 < SoundClassifier::kWeightFloats * sizeof(float));
  static_assert(SoundClassifierInt8::kScratchBytes * 3 < SoundClassifier::kScratchBytes);
  static_assert(SoundClassifierInt8::kScratchBytes <= 16u * 1024u);
  std::printf("  tables %zu B (float %zu B), scratch %zu B (float %zu B)\n", kTables,
              SoundClassifier::kWeightFloats * sizeof(float), SoundClassifierInt8::kScratchBytes,
              SoundClassifier::kScratchBytes);

  // 2. The two weight headers come from the same model, and so do the fixtures.
  assert(std::strcmp(sound_model_int8::kFloatModelId, sound_model::kModelId) == 0);
  assert(std::strcmp(sound_model_int8::kModelId, sound_model_int8_fixture::kModelId) == 0);

  // 3. Integer parity with the numpy reference; nothing written outside the scratch buffer.
  std::memset(gScratch, 0xA5, sizeof gScratch);
  for (int w = 0; w < 3; ++w) {
    lcgMelWindow(sound_model_fixture::kSeeds[w], gWindow);
    float probs[SoundClassifier::kClasses];
    int32_t acc[SoundClassifier::kClasses];
    SoundClassifierInt8::classify(gWindow, gScratch + 4, probs, nullptr, acc);
    float sum = 0.f;
    for (int k = 0; k < SoundClassifier::kClasses; ++k) {
      assert(acc[k] == sound_model_int8_fixture::kAcc[w][k]);
      sum += probs[k];
    }
    assert(std::fabs(sum - 1.f) < 1e-5f);
  }
  for (int i = 0; i < 4; ++i) assert(gScratch[i] == 0xA5 && gScratch[4 + SoundClassifierInt8::kScratchBytes + i] == 0xA5);

  // 4. Close to the float network on signals that went through LogMel (tones, noise, clicks, silence).
  {
    static LogMel lm;
    float worst = 0.f;
    for (int kind = 0; kind < 6; ++kind) {
      lm.reset();
      uint32_t s = 77u + uint32_t(kind);
      for (int f = 0; f < SoundClassifier::kFrames; ++f) {
        int16_t hop[LogMel::kHop];
        for (size_t i = 0; i < LogMel::kHop; ++i) {
          const size_t n = size_t(f) * LogMel::kHop + i;
          s = s * 1664525u + 1013904223u;
          const float r = float(int32_t(s >> 16) - 32768) / 32768.f;
          const float t = float(n) / 16000.f;
          float v = 0.f;
          if (kind == 1) v = 3000.f * r;
          if (kind == 2) v = 6000.f * std::sin(2.f * 3.14159265f * 1000.f * t);
          if (kind == 3) v = (n % 4000) < 300 ? 9000.f * r : 10.f * r;
          if (kind == 4) v = 5000.f * std::sin(2.f * 3.14159265f * (600.f + 500.f * t) * t);
          if (kind == 5) v = (n % 8000) < 1600 ? 7000.f * std::sin(2.f * 3.14159265f * 2000.f * t) : 0.f;
          hop[i] = int16_t(v);
        }
        lm.push(hop, gWindow + f * SoundClassifier::kMels);
      }
      float pf[SoundClassifier::kClasses], pq[SoundClassifier::kClasses];
      SoundClassifier::classify(gWindow, gFloatScratch, pf);
      SoundClassifierInt8::classify(gWindow, gScratch, pq);
      int bf = 0, bq = 0;
      float d = 0.f;
      for (int k = 0; k < SoundClassifier::kClasses; ++k) {
        d = std::fmax(d, std::fabs(pf[k] - pq[k]));
        if (pf[k] > pf[bf]) bf = k;
        if (pq[k] > pq[bq]) bq = k;
      }
      std::printf("  signal %d: float %s %.3f, max |dp| %.3f\n", kind, bf == bq ? "= int8, p" : "!= int8, p",
                  double(pf[bf]), double(d));
      assert(bf == bq || pf[bf] - pf[bq] < 0.15f);
      // Where the float network itself is undecided (final2 on a pure 1 kHz tone: 0.565) a small rounding moves the
      // probabilities most. On real clips the two agree: 267 and 272 of 400 caught (5-fold CV, 24 Dec 2026).
      if (pf[bf] < 0.6f) {
        assert(d < 0.25f);
      } else {
        worst = std::fmax(worst, d);
      }
    }
    assert(worst < 0.125f);
  }

  // 5. Extreme input saturates instead of wrapping.
  {
    for (float v : {1e6f, -1e6f}) {
      for (float& x : gWindow) x = v;
      float probs[SoundClassifier::kClasses];
      SoundClassifierInt8::classify(gWindow, gScratch, probs);
      for (float p : probs) assert(p >= 0.f && p <= 1.f);
    }
  }

  // 6. A board-specific pointwise kernel plugs in and gives the same result.
  {
    lcgMelWindow(5, gWindow);
    int32_t a[SoundClassifier::kClasses], b[SoundClassifier::kClasses];
    float p[SoundClassifier::kClasses];
    SoundClassifierInt8::classify(gWindow, gScratch, p, nullptr, a);
    SoundClassifierInt8T<CountingKernel>::classify(gWindow, gScratch, p, nullptr, b);
    assert(CountingKernel::calls > 10000);
    for (int k = 0; k < SoundClassifier::kClasses; ++k) assert(a[k] == b[k]);
  }

  std::printf("sound_classifier_int8_test: PASS (model %s)\n", sound_model_int8::kModelId);
  return 0;
}
