#pragma once
#include <cstdint>
#include <cstdlib>
// When may a picture be taken after the camera sensor has started again? Exposure and white balance follow the light only while
// it streams, so frames are dropped until their mean brightness stands still. In a constant light that is three frames. The
// limit is the longest settling this project measured (0.4 to 1.4 s after a light went on, OV3660, RehberUsbRead, 10 Dec 2026);
// on the module watch nothing was measured. Test: tests/poc/closed_case_test.cpp.
namespace rehber::poc {

class ExposureSettle {
 public:
  static constexpr int kStep = 4;             // of 255: this little between two frames is standing still
  static constexpr uint32_t kMaxMs = 1400;

  // One dropped frame: its mean luma (-1 = not known) and the time since the sensor started. True: the next one counts.
  bool done(int luma, uint32_t elapsedMs) {
    still_ = luma >= 0 && last_ >= 0 && std::abs(luma - last_) <= kStep ? still_ + 1 : 0;
    last_ = luma;
    return still_ >= 2 || elapsedMs >= kMaxMs;
  }

 private:
  int last_ = -1, still_ = 0;
};

}  // namespace rehber::poc
