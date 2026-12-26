// Host harness for the whole on-device sound path (firmware/sensors/SoundRecognizer.h: rule detectors +
// LogMel + SoundClassifier + decision logic), driven by scripts/firmware/sound_model_eval.py.
//
// Options:
//   --weights <file>   raw float32 blob with the same layout as SoundModelWeights.h (CV models);
//                      default: the compiled-in weights
//   --policy t1,k1,t2,k2,...   threshold and k (of SoundModelWeights.h's kConfirmN) per model output 1..10
//   --fusion either|rule|model glass / siren / horn source (default either)
//   --int8 <file>      run the integer network (SoundClassifierInt8.h) with a table file written by
//                      sound_model_quantize.py --blob
//   --gate on|off      SoundActivityGate in front of the classifier (default on, as on the device)
//   --afe off|linear|clean  run the samples through AudioFrontEnd (mono) first: its high-pass only, or with
//                      the voice gate and AGC (why MultimodalRuntime must not feed the recognizer that output)
//   --probs            also print every classified window: #w <id> <time_ms> <p0> ... <p10>
// Manifest on stdin, one clip per line (tab separated), as in scripts/tests/glass_break_eval.cpp:
//   <id> <s16 path> [gain_db] [noise path] [noise gain_db] [lead_ms]
// Each clip runs through a fresh SoundPipeline (as if it followed silence). Gain and noise are applied in
// float, then rounded and clipped to int16 like a saturating microphone path. Output (times in ms from
// the clip start; negative = during the noise lead-in):
//   <id> <time_ms> <AlertName> <rule|model>
//   #stats frames=<n> windows=<n> ns_per_frame=<x> ns_per_window=<x> due=<n>
//   (windows = classified ones, due = classified + skipped by the gate)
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

#include "firmware/sensors/AudioFrontEnd.h"
#include "firmware/sensors/SoundClassifierInt8.h"
#include "firmware/sensors/SoundRecognizer.h"

using namespace rehber::sensors;

namespace {

const char* alertName(SoundAlert a) {
  switch (a) {
    case SoundAlert::SmokeAlarm: return "SmokeAlarm";
    case SoundAlert::Siren: return "Siren";
    case SoundAlert::CarHorn: return "CarHorn";
    case SoundAlert::Doorbell: return "Doorbell";
    case SoundAlert::GlassBreak: return "GlassBreak";
    case SoundAlert::DoorKnock: return "DoorKnock";
    case SoundAlert::Cough: return "Cough";
    case SoundAlert::BabyCry: return "BabyCry";
    case SoundAlert::Dog: return "Dog";
    case SoundAlert::Cat: return "Cat";
    case SoundAlert::WaterRunning: return "WaterRunning";
    case SoundAlert::Beep: return "Beep";
    case SoundAlert::Kettle: return "Kettle";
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
    std::memcpy(&s, bytes.data() + 2 * i, 2);
    out[i] = float(s);
  }
  return true;
}

std::vector<std::string> split(const std::string& s, char sep) {
  std::vector<std::string> out;
  std::stringstream ss(s);
  std::string c;
  while (std::getline(ss, c, sep)) out.push_back(c);
  return out;
}

// Tables of one integer model read from a file (layout: sound_model_quantize.py write_blob).
struct Int8File {
  std::vector<float> f;
  std::vector<int32_t> i;
  std::vector<uint8_t> shift;
  std::vector<int8_t> w;
  SoundInt8Weights view;

  bool load(const char* path) {
    constexpr size_t kM = size_t(SoundClassifier::kMels), kK = size_t(SoundClassifier::kClasses);
    constexpr size_t kCh = SoundClassifierInt8::kChannels, kW = SoundClassifierInt8::kWeightBytes;
    std::ifstream in(path, std::ios::binary);
    uint32_t head[3] = {};
    in.read(reinterpret_cast<char*>(head), sizeof head);
    if (!in || head[0] != 0x38514E53u || head[1] != kW || head[2] != kCh) return false;
    f.resize(2 * kM + 2 * kK);
    i.resize(2 * kCh);
    shift.resize(kCh);
    w.resize(kW);
    in.read(reinterpret_cast<char*>(f.data()), std::streamsize(f.size() * sizeof(float)));
    in.read(reinterpret_cast<char*>(i.data()), std::streamsize(i.size() * sizeof(int32_t)));
    in.read(reinterpret_cast<char*>(shift.data()), std::streamsize(shift.size()));
    in.read(reinterpret_cast<char*>(w.data()), std::streamsize(w.size()));
    view = SoundInt8Weights{f.data(), f.data() + kM, f.data() + 2 * kM, f.data() + 2 * kM + kK,
                            i.data(), i.data() + kCh, shift.data(), w.data()};
    return bool(in) && in.peek() == EOF;
  }
};
Int8File gInt8;
void classifyInt8(const float* mel, float* probs) {
  static uint8_t scratch[SoundClassifierInt8::kScratchBytes];
  SoundClassifierInt8::classify(mel, scratch, probs, nullptr, nullptr, gInt8.view);
}

}  // namespace

int main(int argc, char** argv) {
  static std::vector<float> blob;
  static float scratch[SoundClassifier::kScratchFloats];
  const float* weights = sound_model::kWeights;
  std::vector<float> policy;
  SoundRecognizer::Fusion fusion = SoundRecognizer::Fusion::Either;
  bool probs = false, int8 = false, gate = true;
  std::string afeMode = "off";
  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "--weights" && i + 1 < argc) {
      std::ifstream f(argv[++i], std::ios::binary);
      blob.resize(SoundClassifier::kWeightFloats);
      f.read(reinterpret_cast<char*>(blob.data()), std::streamsize(blob.size() * sizeof(float)));
      if (!f || f.peek() != EOF) {
        std::fprintf(stderr, "weights: expected exactly %zu floats\n", SoundClassifier::kWeightFloats);
        return 2;
      }
      weights = blob.data();
    } else if (a == "--policy" && i + 1 < argc) {
      for (const auto& v : split(argv[++i], ',')) policy.push_back(std::stof(v));
      if (policy.size() != 2u * (SoundClassifier::kClasses - 1)) {
        std::fprintf(stderr, "policy: need threshold,k for %d outputs\n", SoundClassifier::kClasses - 1);
        return 2;
      }
    } else if (a == "--fusion" && i + 1 < argc) {
      const std::string m = argv[++i];
      fusion = m == "rule" ? SoundRecognizer::Fusion::RuleOnly
               : m == "model" ? SoundRecognizer::Fusion::ModelOnly
                              : SoundRecognizer::Fusion::Either;
    } else if (a == "--int8" && i + 1 < argc) {
      int8 = gInt8.load(argv[++i]);
      if (!int8) {
        std::fprintf(stderr, "int8: %s does not match SoundClassifierInt8.h\n", argv[i]);
        return 2;
      }
    } else if (a == "--gate" && i + 1 < argc) {
      gate = std::string(argv[++i]) != "off";
    } else if (a == "--afe" && i + 1 < argc) {
      afeMode = argv[++i];
    } else if (a == "--probs") {
      probs = true;
    } else {
      std::fprintf(stderr, "unknown option %s\n", a.c_str());
      return 2;
    }
  }
  static SoundPipeline pipe(scratch, weights);
  pipe.recognizer().setFusion(fusion);
  pipe.frontEnd().setGate(gate);
  if (int8) pipe.setClassifier(classifyInt8);
  static AudioFrontEnd afe;
  if (!policy.empty()) {
    for (int k = 1; k < SoundClassifier::kClasses; ++k) {
      SoundClassPolicy& p = pipe.recognizer().policy(SoundAlert(sound_model::kLabelAlert[k]));
      p.threshold = policy[2 * (k - 1)];
      p.confirmK = uint8_t(policy[2 * (k - 1) + 1]);
    }
  }

  constexpr size_t N = SoundFrontEnd::kFrameSamples;
  uint64_t frames = 0, windows = 0, due = 0;
  double nsFrame = 0.0, nsWindow = 0.0;
  std::string line;
  std::vector<float> clip, noise;
  int16_t frame[N];
  while (std::getline(std::cin, line)) {
    if (line.empty()) continue;
    const auto col = split(line, '\t');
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
    const size_t leadFrames =
        (!noise.empty() && col.size() > 5) ? size_t(std::stoul(col[5])) / SoundFrontEnd::kFrameMs : 0;
    pipe.reset();
    afe.reset();
    const uint32_t t0 = 1000;
    const long leadMs = long(leadFrames * SoundFrontEnd::kFrameMs);
    const size_t nFrames = leadFrames + clip.size() / N;
    for (size_t f = 0; f < nFrames; ++f) {
      for (size_t i = 0; i < N; ++i) {
        const size_t k = f * N + i;
        float v = f >= leadFrames ? clip[k - leadFrames * N] * gain : 0.f;
        if (!noise.empty()) v += noise[k % noise.size()] * ngain;
        v = std::nearbyint(v);
        frame[i] = int16_t(v > 32767.f ? 32767.f : (v < -32768.f ? -32768.f : v));
      }
      const uint32_t now = t0 + uint32_t(f) * SoundFrontEnd::kFrameMs;
      if (afeMode != "off") {
        constexpr size_t S = AudioFrontEnd::kSubFrameSamples;
        for (size_t half = 0; half < N; half += S) {
          int16_t clean[S], linear[S];
          afe.processMonoFrame(frame + half, clean, S, now + uint32_t(half / S) * 10u, false, linear);
          std::memcpy(frame + half, afeMode == "clean" ? clean : linear, sizeof clean);
        }
      }
      const auto a = std::chrono::steady_clock::now();
      const SoundAlertResult r = pipe.processFrame(frame, now);
      const double ns =
          double(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - a).count());
      ++frames;
      due += pipe.windowThisFrame() ? 1u : 0u;
      if (pipe.classifiedThisFrame()) {
        ++windows;
        nsWindow += ns;
        if (probs) {
          std::printf("#w\t%s\t%ld", id.c_str(), long(now - t0) - leadMs);
          for (int k = 0; k < SoundClassifier::kClasses; ++k) std::printf("\t%.6f", double(pipe.lastProbs()[k]));
          std::printf("\n");
        }
      } else {
        nsFrame += ns;
      }
      if (r.alert != SoundAlert::None) {
        std::printf("%s\t%ld\t%s\t%s\n", id.c_str(), long(now - t0) - leadMs, alertName(r.alert),
                    pipe.recognizer().lastSource() == SoundSource::Model ? "model" : "rule");
      }
    }
  }
  std::printf("#stats\tframes=%llu\twindows=%llu\tns_per_frame=%.1f\tns_per_window=%.1f\tdue=%llu\n",
              (unsigned long long)frames, (unsigned long long)windows,
              frames > windows ? nsFrame / double(frames - windows) : 0.0, windows ? nsWindow / double(windows) : 0.0,
              (unsigned long long)due);
  return 0;
}
