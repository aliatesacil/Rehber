#pragma once
#include <cstddef>
#include <cstdint>
#include "LogMel.h"
// "Is there anything to classify?" in front of the sound classifier (C++17, header-only, zero heap).
// The classifier costs ~1.5 M MACs per 1 s window; in a quiet room every one of them answers "Other".
//
// The gate works on the log-mel frame the front end has already computed (no second analysis, no raw level:
// below 60 Hz the microphone only hears the building). It keeps a slow background level per mel band and
// looks at the spectral flux against it, i.e. how far the frame rises above the background:
//   mean excess over all bands >= kMeanExcess   something broadband (glass, knock, water, speech)
//   or one band's excess       >= kBandExcess   something narrow (beep, whistle, distant siren)
// A frame like that is active; the front end classifies every window with an active frame in it.
// What keeps it safe for the sounds that matter:
//   - the background rises slowly (1 ln unit = 4.3 dB per second) and never above kMaxBackground: only a
//     room's own hum is learned. A running tap, a siren or an alarm stays active for as long as it sounds.
//   - after a reset nothing is learned yet, so an unknown room is classified, not skipped.
//   - it only skips the classifier. The rule detectors (smoke alarm, siren, doorbell, glass, kettle) see
//     every frame.
// A skipped window is a "nothing heard" vote, not a gap (SoundRecognizer::onQuietWindow).
// Cost: ~4 operations per band and frame, state 160 B.
namespace rehber::sensors {

class SoundActivityGate {
 public:
  static constexpr float kMeanExcess = 1.0f;      // ln units of mel power (1.0 = 4.3 dB)
  static constexpr float kBandExcess = 4.0f;
  static constexpr float kRisePerFrame = 0.02f;   // ln units per 20 ms
  static constexpr float kFall = 0.1f;            // share of the way down per frame
  static constexpr float kMaxBackground = -7.5f;  // 17 dB over LogMel's floor (-11.5)

  SoundActivityGate() { reset(); }

  void reset() {
    for (float& b : background_) b = kFloor;
  }

  // One log-mel frame. learn = false while REHBER itself makes noise: our own sound is not background.
  bool push(const float* mel, bool learn = true) {
    float sum = 0.f, top = 0.f;
    for (size_t b = 0; b < LogMel::kMels; ++b) {
      const float e = mel[b] - background_[b];
      if (e > 0.f) {
        sum += e;
        if (e > top) top = e;
        if (learn && background_[b] < kMaxBackground) background_[b] += e < kRisePerFrame ? e : kRisePerFrame;
      } else if (learn) {
        background_[b] += kFall * e;
      }
    }
    return sum >= kMeanExcess * float(LogMel::kMels) || top >= kBandExcess;
  }

  float background(size_t band) const { return background_[band]; }

 private:
  static constexpr float kFloor = -11.5129255f;   // ln(LogMel::kLogFloor): digital silence
  float background_[LogMel::kMels];
};

}  // namespace rehber::sensors
