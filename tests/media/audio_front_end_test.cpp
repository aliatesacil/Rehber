// Host tests for AudioFrontEnd.h beyond multimodal_runtime_test.cpp:
//   1. no gain step: the gate (0.35 <-> 1) and the AGC are ramped, a 9 dB jump at a 10 ms boundary is a click
//   2. steering covers the whole 37.3 mm baseline (1.74 samples at 16 kHz)
//   3. linearOut: the beam / high-pass without gate and AGC, for the sound recognizer
//   4. SpeechConditioner: high-pass, exact gain below the limit, no flat-topped clipping above it
// Build: g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/audio_front_end_test.cpp
#include "../../firmware/sensors/AudioFrontEnd.h"
#include "../../firmware/sensors/MemsMicProfile.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>

using namespace rehber::sensors;

namespace {

constexpr double kPi = 3.14159265358979323846;
constexpr double kFs = AudioFrontEnd::kSampleRateHz;
constexpr size_t kN = AudioFrontEnd::kSubFrameSamples;

std::vector<int16_t> tone(double hz, double amp, size_t n, double delaySamples = 0.0) {
  std::vector<int16_t> x(n);
  for (size_t i = 0; i < n; ++i) {
    x[i] = int16_t(std::lround(amp * std::sin(2.0 * kPi * hz * (double(i) - delaySamples) / kFs)));
  }
  return x;
}

double rms(const int16_t* x, size_t n) {
  double s = 0.0;
  for (size_t i = 0; i < n; ++i) s += double(x[i]) * double(x[i]);
  return std::sqrt(s / double(n));
}

// Part of x that is not a sinusoid at hz (least squares), relative to the whole: distortion + clicks.
double residual(const std::vector<int16_t>& x, size_t from, double hz) {
  double ss = 0, cc = 0, sc = 0, xs = 0, xc = 0, xx = 0;
  for (size_t i = from; i < x.size(); ++i) {
    const double w = 2.0 * kPi * hz * double(i) / kFs, s = std::sin(w), c = std::cos(w), v = x[i];
    ss += s * s; cc += c * c; sc += s * c; xs += v * s; xc += v * c; xx += v * v;
  }
  const double det = ss * cc - sc * sc;
  const double a = (xs * cc - xc * sc) / det, b = (xc * ss - xs * sc) / det;
  const double err = xx - a * xs - b * xc;
  return std::sqrt(std::max(err, 0.0) / xx);
}

}  // namespace

int main() {
  // 1. A 2 kHz tone that keeps crossing the gate threshold (noise floor x 1.45). The gain (output level over
  //    input level) of two neighbouring 0.5 ms periods never differs by more than ~1 dB.
  {
    AudioFrontEnd afe;
    int16_t out[kN];
    std::vector<int16_t> all, input;
    bool opened = false, closed = false;
    for (int f = 0; f < 400; ++f) {
      const double amp = (f / 20) % 2 == 1 ? 260.0 : 110.0;  // 200 ms over / 200 ms under the gate
      std::vector<int16_t> in(kN);
      for (size_t i = 0; i < kN; ++i) {
        in[i] = int16_t(std::lround(amp * std::sin(2.0 * kPi * 2000.0 * double(size_t(f) * kN + i) / kFs)));
      }
      const auto st = afe.processMonoFrame(in.data(), out, kN, uint32_t(f) * 10);
      if (f >= 60) {
        opened |= st.agcGain > 1.2f;
        closed |= st.agcGain < 0.5f;
        all.insert(all.end(), out, out + kN);
        input.insert(input.end(), in.begin(), in.end());
      }
    }
    assert(opened && closed);  // the scene really works the gate
    double worst = 0.0, prev = 0.0;
    for (size_t p = 0; p + 8 <= all.size(); p += 8) {
      const double g = rms(all.data() + p, 8) / rms(input.data() + p, 8);
      if (p) worst = std::max(worst, std::fabs(20.0 * std::log10(g / prev)));
      prev = g;
    }
    std::printf("  gate / AGC: largest gain step between neighbouring 0.5 ms periods %.2f dB\n", worst);
    assert(worst < 1.5);  // it was 14.8 dB: gate and AGC both stepped at the 10 ms boundary
  }

  // 2. Plane wave along the microphone axis: 37.3 mm -> 1.74 samples. Both directions are steered to +-2
  //    and the beam keeps the level and stays free of frame-edge glitches.
  {
    const double delay = MemsMicHardwareProfile::v83DualMemsBeamform().baselineMmTenths * 1e-4 / 343.0 * kFs;
    assert(std::fabs(delay - 1.74) < 0.01);
    for (int side = -1; side <= 1; side += 2) {
      AudioFrontEnd afe;
      const double hz = 3000.0;
      const auto a = tone(hz, 3000.0, 40 * kN), b = tone(hz, 3000.0, 40 * kN, side * delay);
      std::vector<int16_t> lin(40 * kN);
      int16_t out[kN];
      AudioFrontEndStatus st{};
      for (size_t f = 0; f < 40; ++f) {
        st = afe.processDualFrame(a.data() + f * kN, b.data() + f * kN, out, kN, uint32_t(f) * 10, false,
                                  lin.data() + f * kN);
      }
      const double level = 20.0 * std::log10(rms(lin.data() + 20 * kN, 20 * kN) / (3000.0 / std::sqrt(2.0)));
      const double bad = residual(lin, 20 * kN, hz);
      std::printf("  end-fire %+.2f samples: lag %d, coherence %.3f, beam level %.2f dB, residual %.4f\n",
                  side * delay, int(st.steerLagSamples), double(st.coherence), level, bad);
      assert(st.steerLagSamples == int8_t(2 * side));
      assert(st.coherence > 0.94f);  // 0.64 with +-1 samples: close to the "wind" limit of 0.50
      assert(level > -0.2);
      assert(bad < 0.002);
    }
    // Broadside (no delay) still steers to 0.
    AudioFrontEnd afe;
    const auto a = tone(900.0, 3000.0, 5 * kN);
    int16_t out[kN];
    AudioFrontEndStatus st{};
    for (size_t f = 0; f < 5; ++f) st = afe.processDualFrame(a.data() + f * kN, a.data() + f * kN, out, kN, 0);
    assert(st.steerLagSamples == 0);
  }

  // 3. linearOut carries the input level (no AGC): a quiet tone stays quiet there while cleanOut is lifted.
  {
    AudioFrontEnd afe;
    const auto x = tone(1000.0, 500.0, 60 * kN);
    int16_t out[kN], lin[kN];
    for (size_t f = 0; f < 60; ++f) afe.processMonoFrame(x.data() + f * kN, out, kN, uint32_t(f) * 10, false, lin);
    const double in = 500.0 / std::sqrt(2.0);
    assert(std::fabs(20.0 * std::log10(rms(lin, kN) / in)) < 0.1);
    assert(rms(out, kN) > 3.0 * in);
  }

  // 4. SpeechConditioner.
  {
    const auto run = [](double hz, double amp, float gain, size_t n = 16000) {
      SpeechConditioner c(gain);
      std::vector<int16_t> y;
      for (int16_t v : tone(hz, amp, n)) y.push_back(c.step(float(v)));
      return y;
    };
    const auto db = [&](double hz) {
      const auto y = run(hz, 4000.0, 1.0f);
      return 20.0 * std::log10(rms(y.data() + 8000, 8000) / (4000.0 / std::sqrt(2.0)));
    };
    std::printf("  speech high-pass: 30 Hz %.1f dB, 60 Hz %.1f dB, 120 Hz %.1f dB, 200 Hz %.2f dB, 1 kHz %.2f dB\n",
                db(30), db(60), db(120), db(200), db(1000));
    assert(db(30) < -40.0 && db(60) < -20.0);          // wrist movement, wind, mains hum
    assert(std::fabs(db(120) + 3.0) < 0.3);
    assert(std::fabs(db(200)) < 0.2 && std::fabs(db(1000)) < 0.05 && std::fabs(db(6000)) < 0.05);
    // Below the limit: gain * input, sample by sample (no hidden compression).
    {
      SpeechConditioner unit(1.0f), four(4.0f);
      const auto x = tone(700.0, 6500.0, 8000);
      for (int16_t v : x) {
        const int a = unit.step(float(v)), b = four.step(float(v));
        assert(std::abs(b - 4 * a) <= 3);
      }
    }
    // 12 dB too loud after the gain: the old path cut the tops flat (int16 clip), the limiter does not.
    const auto loud = run(500.0, 30000.0, 4.0f);
    std::vector<int16_t> hard;
    for (int16_t v : tone(500.0, 30000.0, 16000)) hard.push_back(int16_t(std::clamp(4 * int(v), -32768, 32767)));
    const double softBad = residual(loud, 8000, 500.0), hardBad = residual(hard, 8000, 500.0);
    const int peak = std::abs(int(*std::max_element(loud.begin(), loud.end(), [](int16_t a, int16_t b) {
      return std::abs(int(a)) < std::abs(int(b));
    })));
    std::printf("  12 dB overload: residual %.4f (int16 clip %.4f), peak %d\n", softBad, hardBad, peak);
    assert(peak <= int(SpeechConditioner::kLimit) && peak > 28000);
    assert(hardBad > 0.2 && softBad < 0.02);
    // It recovers: 0.5 s after a shout a normal word has its full gain again.
    SpeechConditioner c(4.0f);
    for (int16_t v : tone(500.0, 30000.0, 4000)) c.step(float(v));
    for (int i = 0; i < 8000; ++i) c.step(0.0f);
    std::vector<int16_t> after;
    for (int16_t v : tone(500.0, 2000.0, 4000)) after.push_back(c.step(float(v)));
    assert(std::fabs(20.0 * std::log10(rms(after.data() + 2000, 2000) / (8000.0 / std::sqrt(2.0)))) < 0.1);
  }

  std::printf("audio_front_end_test: PASS\n");
  return 0;
}
