// Host test for firmware/poc/FrameSharpness.h (g++ -std=c++17 -fsanitize=address,undefined -I.). The frames come from
// the small encoder in jpeg_test_encoder.h; tests/poc/frame_sharpness_test.py repeats the main checks with PIL.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <random>
#include <vector>
#include "firmware/poc/FrameSharpness.h"
#include "firmware/system/FastReadPipeline.h"
#include "tests/poc/jpeg_test_encoder.h"

using rehber::poc::frame::FrameStats;
using rehber::poc::frame::JpegProbe;
static int checks = 0;
#define CHECK(c)                                                    \
  do {                                                              \
    ++checks;                                                       \
    if (!(c)) {                                                     \
      std::fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #c); \
      std::exit(1);                                                 \
    }                                                               \
  } while (0)

namespace {
constexpr int kW = 320, kH = 208;

// Lines of 3-5 px strokes at irregular places (a regular comb would beat against the 8 px blocks), smeared sideways by
// a box of `smear` px. The smear is computed as exact coverage, so there is no sampling error.
struct Page {
  double smear = 1, noise = 0, gain = 1, shift = 0;
  unsigned seed = 1;
  jpegtest::Picture picture() const {
    auto rng = std::make_shared<std::mt19937>(seed);
    const Page p = *this;
    return [rng, p](int x, int y) {
      double v = 70;
      if (x > 30 && x < 290 && y > 20 && y < 190) v = 210;
      const int row = (y - 40) % 40;
      if (v > 200 && y > 40 && y < 180 && row < 24 && x > 50 && x < 270) {
        double ink = 0;   // px of [a, b] covered by strokes: one per 12 px cell
        const double a = x + p.shift - p.smear / 2, b = a + p.smear;
        for (int k = int(std::floor(a / 12)); k * 12 < b; ++k) {
          const unsigned rnd = (unsigned(k + 50) * 2654435761u + unsigned((y - 40) / 40) * 40503u) >> 16;
          const double s = k * 12 + rnd % 6, e = s + 3 + (rnd >> 5) % 3;
          ink += std::max(0.0, std::min(b, e) - std::max(a, s));
        }
        v -= 170 * ink / p.smear;
      }
      v *= p.gain;
      if (p.noise > 0) v += std::normal_distribution<double>(0, p.noise)(*rng);
      return v;
    };
  }
  std::vector<uint8_t> jpeg(jpegtest::Options o = {}) const { return jpegtest::Encoder().encode(kW, kH, picture(), o); }
};

FrameStats stats(const std::vector<uint8_t>& j, bool want = true) {
  // An exact-size heap copy, so ASan sees any read past the end.
  std::vector<uint8_t> copy(j.begin(), j.end());
  copy.shrink_to_fit();
  JpegProbe p;
  FrameStats s;
  const bool ok = p.run(copy.data(), copy.size(), s);
  CHECK(ok == want);
  return s;
}
}  // namespace

int main() {
  using jpegtest::Encoder;
  using jpegtest::Options;

  // 1. Geometry and brightness: the 1/8-scale luma of every block, for each layout a camera or an encoder may use.
  {
    const int w = 203, h = 117;   // not a multiple of any MCU: padding blocks must not be counted
    const auto ramp = [](int x, int y) { return 20.0 + (x / 8) * 7 + (y / 8) * 3; };
    double mean = 0;
    const int bw = (w + 7) / 8, bh = (h + 7) / 8;
    for (int y = 0; y < bh; ++y)
      for (int x = 0; x < bw; ++x) mean += ramp(x * 8, y * 8);
    mean /= bw * bh;
    std::vector<Options> layouts(8);
    layouts[1].h = 1;
    layouts[2].v = 2;
    layouts[3].h = 1, layouts[3].v = 2;
    layouts[4].grey = true;
    layouts[5].restart = 5;
    layouts[6].restart = 1, layouts[6].v = 2;
    layouts[7].longCodesOnly = true;
    for (const Options& o : layouts) {
      const auto j = Encoder().encode(w, h, ramp, o);
      JpegProbe p;
      FrameStats s;
      std::vector<uint8_t> map(size_t(bw) * bh);
      CHECK(p.run(j.data(), j.size(), s, map.data(), map.size()));
      CHECK(s.width == w && s.height == h);
      CHECK(std::fabs(s.meanLuma - mean) <= 1.5);
      double worst = 0;
      for (int y = 0; y < bh; ++y)
        for (int x = 0; x < bw; ++x) worst = std::max(worst, std::fabs(map[size_t(y) * bw + x] - ramp(x * 8, y * 8)));
      CHECK(worst <= 1.0);
      // A map that is too small is not written to.
      std::vector<uint8_t> small(size_t(bw) * bh - 1, 0xEE);
      CHECK(p.run(j.data(), j.size(), s, small.data(), small.size()));
      CHECK(std::count(small.begin(), small.end(), 0xEE) == long(small.size()));
    }
  }

  // 2. Blown-out share: whole blocks at >= 245, not the odd white pixel or white paper.
  {
    const auto clip = [](double in, double out) {
      return stats(Encoder().encode(160, 160, [=](int x, int y) { return x < 80 && y < 80 ? in : out; })).clippedWhitePermille;
    };
    CHECK(clip(255, 100) == 250);
    CHECK(clip(255, 255) == 1000);
    CHECK(clip(235, 100) == 0);
    // 25 block columns, the last one white: the padding column that completes the 16 px MCU is not counted.
    const auto edge = Encoder().encode(197, 80, [](int x, int) { return x >= 192 ? 255.0 : 100.0; });
    CHECK(stats(edge).clippedWhitePermille == 40);
  }

  // 3. The sharper of two frames of one page wins at every noise level, also when the page moved and the light drifted.
  const double smears[] = {1, 3, 5, 8, 12};
  for (double noise : {0.0, 3.0, 7.0, 12.0}) {
    int last = 1 << 20;
    for (int i = 0; i < 5; ++i) {
      Page p;
      p.smear = smears[i];
      p.noise = noise;
      p.shift = i * 2.7;
      p.gain = i % 2 ? 1.05 : 0.96;
      p.seed = unsigned(10 * i + 1);
      const int score = stats(p.jpeg()).sharpness;
      CHECK(score < last);
      last = score;
    }
  }

  // White print on black is as sharp as black on white: negative coefficients count like positive ones.
  {
    const Page p;
    const auto pic = p.picture();
    const int a = stats(Encoder().encode(kW, kH, pic)).sharpness;
    const int b = stats(Encoder().encode(kW, kH, [pic](int x, int y) { return 255 - pic(x, y); })).sharpness;
    CHECK(std::abs(a - b) * 50 < a);
  }

  // 4. Noise is not sharpness. The smeared frame at a high gain is the bigger file, which is what the burst looked at
  // before; the measured score picks the clean one, and with it selectSharpestBurst does.
  {
    Page clean, noisy;
    clean.smear = 1;
    noisy.smear = 10;
    noisy.noise = 9;
    const auto a = noisy.jpeg(), b = clean.jpeg();
    CHECK(a.size() > b.size());
    const FrameStats sa = stats(a), sb = stats(b);
    CHECK(sb.sharpness > 2 * sa.sharpness);
    rehber::system::FrameCandidate c[2];
    c[0].jpeg = a.data(), c[0].bytes = a.size();
    c[1].jpeg = b.data(), c[1].bytes = b.size();
    CHECK(rehber::system::selectSharpestBurst(c, 2) == 0);
    c[0].sharpnessScore = sa.sharpness;
    c[1].sharpnessScore = sb.sharpness;
    CHECK(rehber::system::selectSharpestBurst(c, 2) == 1);
    // A picture without any edge: measured (>= 1), but next to nothing, with or without noise.
    Page empty;
    const auto grey = [](double noise) {
      auto rng = std::make_shared<std::mt19937>(3);
      return Encoder().encode(kW, kH, [=](int, int) { return 90 + (noise > 0 ? std::normal_distribution<double>(0, noise)(*rng) : 0); });
    };
    CHECK(stats(grey(0)).sharpness == 1);
    CHECK(stats(grey(10)).sharpness * 20 < sb.sharpness);
  }

  // 5. Damaged frames are refused, whatever is wrong with them, and never read past their end (ASan).
  {
    Page p;
    p.noise = 2;
    const auto good = Encoder().encode(160, 120, p.picture());
    for (size_t n = 0; n < good.size() - 2; n += n < 640 ? 3 : 41) {
      std::vector<uint8_t> cut(good.begin(), good.begin() + long(n));
      stats(cut, false);
      cut.push_back(0xFF);
      cut.push_back(0xD9);
      stats(cut, false);   // an end marker does not make half a picture whole
    }
    std::mt19937 rng(5);
    int refused = 0;
    for (int i = 0; i < 800; ++i) {
      auto bad = good;
      const int flips = 1 + int(rng() % 4);
      for (int k = 0; k < flips; ++k) bad[rng() % (i % 2 ? bad.size() : 640)] = uint8_t(rng());
      bad.shrink_to_fit();
      JpegProbe probe;
      FrameStats s;
      std::vector<uint8_t> map(20 * 15);
      if (!probe.run(bad.data(), bad.size(), s, map.data(), map.size())) ++refused;
    }
    CHECK(refused > 100);   // the rest only changed pixels
    JpegProbe probe;
    FrameStats s;
    s.meanLuma = 77;
    CHECK(!probe.run(nullptr, 100, s) && !probe.run(good.data(), 3, s) && s.meanLuma == 77);
  }

  std::printf("frame_sharpness_test: %d checks passed\n", checks);
  return 0;
}
