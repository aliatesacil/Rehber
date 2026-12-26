// Host test for WakeWordNet.h ("Rehber" on the watch): the streaming integer network gives exactly the integers of the
// numpy reference (scripts/firmware/wake_net_quantize.py) although it keeps only three rows per layer, a restart leaves
// nothing behind, and the spotter fires once per word.
// Build: g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/wake_word_net_test.cpp
#include "../../firmware/sensors/LogMel.h"
#include "../../firmware/sensors/PreRoll.h"
#include "../../firmware/sensors/WakeWordNet.h"
#include "wake_word_net_fixture.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>

using namespace rehber::sensors;
namespace fx = wake_word_net_fixture;

namespace {

std::vector<float> lcgMel(uint32_t seed, int frames) {   // sound_features.py lcg_mel_window
  std::vector<float> out(size_t(frames) * wake_model::kMels);
  uint32_t s = seed;
  for (float& v : out) {
    s = s * 1664525u + 1013904223u;
    v = float(int32_t(s >> 20) - 2048) / 128.f;
  }
  return out;
}

std::vector<int16_t> lcgSignal(int kind, int hops, uint32_t seed) {   // sound_features.py lcg_signal, kinds 0 and 1
  std::vector<int16_t> out(size_t(hops) * 320);
  uint32_t s = seed;
  for (size_t i = 0; i < out.size(); ++i) {
    s = s * 1664525u + 1013904223u;
    const int32_t r = int32_t(s >> 16) - 32768;
    const int h = int(i / 320), ph = int(i % 16);
    out[i] = int16_t(kind == 0 ? (h < 4 ? 0 : (r >> (9 - (h - 4 < 8 ? h - 4 : 8))))
                               : (ph < 8 ? ph * 16 - 64 : 192 - ph * 16) * 200 + (r >> 9));
  }
  return out;
}

int feed(WakeWordNet& net, const std::vector<float>& mel, const int32_t* want) {
  int n = 0;
  for (size_t f = 0; f * wake_model::kMels < mel.size(); ++f) {
    const bool due = int(f) + 1 >= fx::kFirst && (int(f) + 1 - fx::kFirst) % fx::kHop == 0;
    assert(net.push(mel.data() + f * wake_model::kMels) == due);
    if (due) assert(net.accumulator() == want[n++]);
  }
  return n;
}

}  // namespace

int main() {
  assert(std::strcmp(wake_model::kModelId, fx::kModelId) == 0);
  static_assert(WakeWordNet::kFirstFrames == fx::kFirst && WakeWordNet::kHopFrames == fx::kHop);
  static_assert(sizeof(WakeWordNet) <= 16u * 1024u, "fits internal RAM");
  std::printf("  state %zu bytes, %zu multiply-adds per second\n", sizeof(WakeWordNet), WakeWordNet::kMacsPerScore * 50 / fx::kHop);

  // 1. The same integers, score by score; after reset() a second stream starts clean.
  static WakeWordNet net;
  for (size_t k = 0; k < 2; ++k) {
    assert(feed(net, lcgMel(fx::kSeeds[k], fx::kFrames), fx::kAcc[k]) == fx::kScores);
    net.reset();
  }

  // 2. Sound in, probability out: LogMel and the network together.
  {
    LogMel lm;
    auto x = lcgSignal(1, 60, 5);
    const auto y = lcgSignal(0, 40, 6);
    x.insert(x.end(), y.begin(), y.end());
    int n = 0;
    for (size_t h = 0; h * 320 < x.size(); ++h) {
      float mel[wake_model::kMels];
      lm.push(x.data() + h * 320, mel);
      if (net.push(mel)) assert(std::fabs(net.probability() - fx::kE2eProbs[n++]) < 0.02f);
    }
    assert(n == fx::kE2eScores);
  }

  // 3. The spotter: one wake per word, none while the device itself makes a sound or in the second and a half after.
  {
    WakeWordSpotter sp(0.8f);
    assert(!sp.onScore(0.79f, 1000, false));
    assert(sp.onScore(0.85f, 1160, false));
    assert(!sp.onScore(0.99f, 1320, false));             // the same word, still in the window
    assert(!sp.onScore(0.99f, 2900, false));
    assert(sp.onScore(0.9f, 3200, false));               // said again
    assert(!sp.onScore(0.99f, 6000, true));              // the watch's own voice
    assert(!sp.onScore(0.99f, 7000, false));             // its echo is still in the window
    assert(sp.onScore(0.99f, 7500, false));
    WakeWordSpotter w(0.8f);
    assert(w.onScore(0.9f, 0xFFFFFF00u, false) && !w.onScore(0.9f, 100u, false) && w.onScore(0.9f, 3000u, false));   // clock wrap
  }
  // 4. The last moments before the wake, in order, and their levels: nothing from before a reset.
  {
    static int16_t store[4 * 320];
    PreRoll pre(store, 4);
    int16_t f[320], out[4 * 320];
    uint16_t lv[8];
    assert(pre.copy(out) == 0 && pre.levels(lv, 8) == 0);
    for (int k = 1; k <= 6; ++k) {
      for (int i = 0; i < 320; ++i) f[i] = int16_t(i % 2 ? k * 100 : -k * 100);
      pre.push(f);
    }
    assert(pre.copy(out) == 4 * 320 && out[1] == 300 && out[320 + 1] == 400 && out[3 * 320 + 1] == 600);
    assert(pre.levels(lv, 2) == 2 && lv[0] == 500 && lv[1] == 600);
    pre.clear();
    pre.push(f);
    assert(pre.copy(out) == 320 && out[1] == 600 && pre.levels(lv, 8) == 1);
    PreRoll none(nullptr, 4);   // no memory for it: the recording just starts at the wake
    none.push(f);
    assert(none.copy(out) == 0 && none.levels(lv, 8) == 0);
  }
  std::printf("wake_word_net_test: PASS (model %s)\n", wake_model::kModelId);
}
