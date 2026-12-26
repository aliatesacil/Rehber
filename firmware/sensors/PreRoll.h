#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
// The last moments of sound before "Rehber" is recognised (WakeWordNet.h), so that a sentence said in one breath
// ("Rehber, bunu oku") is recorded whole. A ring of 20 ms frames in the caller's memory; it is overwritten all the time
// and leaves the device only as the beginning of a question that the name started. C++17, no heap.
namespace rehber::sensors {

class PreRoll {
 public:
  static constexpr size_t kFrame = 320;   // 20 ms at 16 kHz
  PreRoll() = default;
  PreRoll(int16_t* store, size_t frames) : store_(store), frames_(store ? frames : 0) {}

  void clear() { count_ = 0; }
  void push(const int16_t* frame) {
    if (!frames_) return;
    std::memcpy(store_ + (count_ % frames_) * kFrame, frame, kFrame * sizeof(int16_t));
    ++count_;
  }
  // Oldest first into `out` (room for every frame); -> samples written.
  size_t copy(int16_t* out) const {
    const size_t n = kept();
    for (size_t i = 0; i < n; ++i) std::memcpy(out + i * kFrame, at(n - 1 - i), kFrame * sizeof(int16_t));
    return n * kFrame;
  }
  // Mean |sample| of the last `max` frames, oldest first; -> how many.
  size_t levels(uint16_t* out, size_t max) const {
    const size_t n = kept() < max ? kept() : max;
    for (size_t i = 0; i < n; ++i) {
      const int16_t* f = at(n - 1 - i);
      uint32_t sum = 0;
      for (size_t k = 0; k < kFrame; ++k) sum += uint32_t(f[k] < 0 ? -int32_t(f[k]) : int32_t(f[k]));
      out[i] = uint16_t(sum / kFrame);
    }
    return n;
  }

 private:
  size_t kept() const { return !frames_ ? 0 : (count_ < frames_ ? count_ : frames_); }
  const int16_t* at(size_t age) const { return store_ + ((count_ - 1 - age) % frames_) * kFrame; }
  int16_t* store_ = nullptr;
  size_t frames_ = 0, count_ = 0;
};

}  // namespace rehber::sensors
