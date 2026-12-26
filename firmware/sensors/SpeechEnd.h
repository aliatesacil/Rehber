#pragma once
#include <cstdint>
// The end of a spoken sentence, for a recording that no key holds open (ArmGesture.h starts it).
//
// Input: the mean absolute sample of every ~20 ms. The room's own level is the quietest 100 ms so far, so someone who
// speaks at once is heard too: levels are kept in a small histogram (1.5 dB bins) and judged again when the floor
// drops. Speech is what stands out of the floor and is not far below the voice itself. No heap, 0.4 KB.
// It hears loudness, not words: with nobody speaking, a street often passes for a sentence. The server's speech
// recogniser then finds no words. Missing a real sentence would be worse (a stricter floor did that).
//   Waiting  nobody has spoken yet      Talking  a sentence is running
//   Done     quiet after a sentence, or the time limit: send it
//   Nothing  waitMs passed without a sentence: drop the recording, nothing leaves the watch
// Measured on synthetic Turkish voices only (scripts/tests/eval_speech_end.py), not on a wrist.
namespace rehber::sensors {

class SpeechEnd {
 public:
  enum class State : uint8_t { Waiting = 0, Talking, Done, Nothing };
  static constexpr uint32_t kWaitMs = 4000, kMaxMs = 10000, kQuietMs = 1100;
  static constexpr uint16_t kMinSpeech = 10;               // frames (~200 ms): a knock is shorter
  static constexpr int kAboveFloor = 6, kBelowVoice = 12;  // bins: +9 dB, -18 dB

  void begin(uint32_t nowMs) {
    *this = SpeechEnd{};
    startMs_ = nowMs;
  }

  void level(uint32_t nowMs, uint16_t meanAbs) {
    const int b = bin(meanAbs);
    if (count_[b] < 0xFFFF) ++count_[b];
    last_[b] = nowMs;
    sum_ += meanAbs;
    if (++n_ == 5) {
      const int f = bin(uint16_t(sum_ / 5));
      if (f < floor_) floor_ = f;
      sum_ = 0;
      n_ = 0;
    }
  }

  State state(uint32_t nowMs) const {
    const uint32_t age = uint32_t(nowMs - startMs_);
    int voice = kBins - 1;                                 // the level the loudest 100 ms reached
    for (uint32_t c = count_[voice]; voice > 0 && c < 5; c += count_[voice]) --voice;
    int from = floor_ + kAboveFloor;
    if (from < voice - kBelowVoice) from = voice - kBelowVoice;
    uint32_t loud = 0, quiet = age;
    for (int b = from; b < kBins; ++b) {
      if (!count_[b]) continue;
      loud += count_[b];
      const uint32_t since = uint32_t(nowMs - last_[b]);
      if (since < quiet) quiet = since;
    }
    if (floor_ == kBins || loud < kMinSpeech) return age >= kWaitMs ? State::Nothing : State::Waiting;
    return quiet >= kQuietMs || age >= kMaxMs ? State::Done : State::Talking;
  }

 private:
  static constexpr int kBins = 64;
  static int bin(uint16_t v) {   // four per octave; everything under 32 (the microphone's own noise) is one bin
    uint32_t x = v < 32 ? 32u : v;
    int e = 0;
    while (x >= 64) { x >>= 1; ++e; }
    const uint32_t m = v < 32 ? 0u : (uint32_t(v) << 2) / (32u << e) - 4u;
    return 20 + 4 * e + int(m > 3 ? 3 : m);
  }

  uint16_t count_[kBins] = {};
  uint32_t last_[kBins] = {};
  uint32_t startMs_ = 0, sum_ = 0;
  uint8_t n_ = 0;
  int floor_ = kBins;
};

}  // namespace rehber::sensors
