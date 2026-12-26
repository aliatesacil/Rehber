// Host harness for the on-device sound alert detector (firmware/sensors/SoundAlertDetector.h).
//
// Reads a manifest on stdin, one clip per line (tab separated):
//   <id> <path to raw s16le mono 16 kHz> [gain_db] [noise path] [noise gain_db] [lead_ms]
// Each clip is fed, 20 ms at a time, to a fresh SoundAlertDetector (as if the clip followed
// silence). Optional gain and an optional noise clip (added sample by sample, looped) are applied
// in float and clipped to int16, like a saturating microphone path. With lead_ms the noise plays
// alone for that long first (the background was there before the event).
// Output (stdout, tab separated; times in ms from the start of the clip, negative = lead-in):
//   <id> <time_ms> <AlertName>              every alert the detector raises
//   #ev <id> <time_ms> <features...>        with --features: every closed glass candidate event
//   #stats frames=<n> ns_per_frame=<x>      host cost of processFrame (indicative only)
// Driven by scripts/tests/eval_glass_break.py; also usable alone:
//   g++ -std=c++17 -O2 -I. scripts/tests/glass_break_eval.cpp -o /tmp/gbe
//   printf 'x\tclip.s16\n' | /tmp/gbe
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

#include "firmware/sensors/SoundAlertDetector.h"

using rehber::sensors::GlassBreakEvent;
using rehber::sensors::SoundAlert;
using rehber::sensors::SoundAlertDetector;

namespace {

const char* alertName(SoundAlert a) {
  switch (a) {
    case SoundAlert::SmokeAlarm: return "SmokeAlarm";
    case SoundAlert::Siren: return "Siren";
    case SoundAlert::CarHorn: return "CarHorn";
    case SoundAlert::Doorbell: return "Doorbell";
    case SoundAlert::GlassBreak: return "GlassBreak";
    default: return "None";
  }
}

bool readRaw(const std::string& path, std::vector<float>& out) {
  std::ifstream f(path, std::ios::binary);
  if (!f) return false;
  std::vector<char> bytes((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
  out.resize(bytes.size() / 2);
  for (size_t i = 0; i < out.size(); ++i) {
    int16_t s;
    std::memcpy(&s, bytes.data() + 2 * i, 2);  // little-endian host assumed (x86/ARM)
    out[i] = float(s);
  }
  return true;
}

}  // namespace

int main(int argc, char** argv) {
  bool features = false;
  for (int i = 1; i < argc; ++i) {
    if (std::strcmp(argv[i], "--features") == 0) features = true;
  }
  constexpr size_t N = SoundAlertDetector::kFrameSamples;
  static SoundAlertDetector det;  // ~3 kB: static, as on the device
  uint64_t frames = 0;
  double ns = 0.0;
  std::string line;
  std::vector<float> clip, noise;
  int16_t frame[N];
  while (std::getline(std::cin, line)) {
    if (line.empty()) continue;
    std::vector<std::string> col;
    std::stringstream ss(line);
    std::string c;
    while (std::getline(ss, c, '\t')) col.push_back(c);
    if (col.size() < 2) continue;
    const std::string& id = col[0];
    if (!readRaw(col[1], clip)) {
      std::fprintf(stderr, "cannot read %s\n", col[1].c_str());
      return 2;
    }
    const float gain = col.size() > 2 ? std::pow(10.f, std::stof(col[2]) / 20.f) : 1.f;
    float ngain = 0.f;
    noise.clear();
    if (col.size() > 4) {
      if (!readRaw(col[3], noise)) {
        std::fprintf(stderr, "cannot read %s\n", col[3].c_str());
        return 2;
      }
      ngain = std::pow(10.f, std::stof(col[4]) / 20.f);
    }
    const size_t leadFrames = (!noise.empty() && col.size() > 5)
                                  ? size_t(std::stoul(col[5])) / SoundAlertDetector::kFrameMs
                                  : 0;
    det.reset();
    uint32_t seq = det.lastGlassEvent().seq;
    const uint32_t t0 = 1000;  // ms; any start works (the detector is wrap-safe)
    const size_t nFrames = leadFrames + clip.size() / N;
    const long leadMs = long(leadFrames * SoundAlertDetector::kFrameMs);
    for (size_t f = 0; f < nFrames; ++f) {
      for (size_t i = 0; i < N; ++i) {
        const size_t k = f * N + i;
        float v = f >= leadFrames ? clip[k - leadFrames * N] * gain : 0.f;
        if (!noise.empty()) v += noise[k % noise.size()] * ngain;
        v = std::nearbyint(v);
        frame[i] = int16_t(v > 32767.f ? 32767.f : (v < -32768.f ? -32768.f : v));
      }
      const uint32_t now = t0 + uint32_t(f) * SoundAlertDetector::kFrameMs;
      const auto a = std::chrono::steady_clock::now();
      const auto r = det.processFrame(frame, N, now);
      ns += double(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - a).count());
      ++frames;
      if (r.alert != SoundAlert::None) {
        std::printf("%s\t%ld\t%s\n", id.c_str(), long(now - t0) - leadMs, alertName(r.alert));
      }
      const GlassBreakEvent& e = det.lastGlassEvent();
      if (features && e.seq != seq) {
        seq = e.seq;
        std::printf("#ev\t%s\t%ld\t%.4f\t%.4f\t%.4f\t%.4f\t%.0f\t%.4f\t%.4f\t%.4f\t%.0f\t%.3f\t%d\t%d\t%.4f\t%.4f\t%.0f\t%.3f\t%.4f\n",
                    id.c_str(), long(now - t0) - leadMs, e.peakOverFloorDb, e.riseDb, e.hfCentroid, e.tonality,
                    e.activeFrames, e.fluxDb, e.crestShare, e.tinklesPerFrame, e.sinceFrames,
                    e.centroidFrames, e.decayed ? 1 : 0, e.gates ? 1 : 0, e.score, e.hfShare, e.spanFrames, e.tailDropDb, e.tonality6);
      }
    }
  }
  std::printf("#stats\tframes=%llu\tns_per_frame=%.1f\n", (unsigned long long)frames,
              frames ? ns / double(frames) : 0.0);
  return 0;
}
