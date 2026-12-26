#pragma once
#include <cstddef>
#include <cstdint>
#include "../../poc/FrameSharpness.h"
#include "../../poc/UsbBenchControl.h"
#include "../../system/FastReadPipeline.h"
// Local checks before the LTE modem is woken (10-60 s of attach time and the battery's biggest load): pure C++17, host
// test tests/poc/kamera_preflight_test.cpp. It is a header of its own so Arduino CLI resolves the relative includes
// from its real directory rather than from the temporary sketch copy.
namespace rehber_kamera {

inline bool acceptPreFlightJpeg(const uint8_t* buf, size_t len, size_t maxBytes) {
  return buf != nullptr && len >= 2500u && len <= maxBytes &&
         rehber::system::hasValidJpegMarkers(buf, len);
}

// The server does not even try to read such a frame (services/ocr/app.py should_fast_reject: mean luma < 18 or > 250);
// this sketch would report its 422 as an HTTP error after the whole LTE session. Nothing else is refused here: the
// sharpness only ranks frames of one scene, it does not say "unreadable", and a frame the probe could not measure
// (sharpness 0) goes out as before.
inline bool serverWouldRefuse(const rehber::poc::frame::FrameStats& s) {
  return s.sharpness > 0u && (s.meanLuma < 18u || s.meanLuma > 250u);
}

// After a cold start the auto exposure needs 0.4-1.4 s (measured on the OV3660 bench board after a light change), not
// two frames. Steadiness comes from FlashSettle: three frames within 6 luma steps, not blown out, at most 1.5 s. Two
// things it does not know here: several frames can come before the exposure control reacts at all (kMinMs), and the
// first steps out of black are small enough to look steady (below kDimLuma only the limit ends the wait). A really dim
// room therefore costs the full 1.5 s, little next to the LTE session.
class WarmUp {
 public:
  static constexpr uint32_t kMinMs = 300;
  static constexpr int kDimLuma = 60;
  void start(uint32_t nowMs) {
    startMs_ = nowMs;
    settle_.start(nowMs);
  }
  // `luma` of the newest frame, or -1 when it could not be measured (damaged). True: use this frame. Past the limit an
  // unmeasurable one is still passed over for half a second.
  bool done(int luma, uint32_t nowMs) {
    const bool steady = settle_.settled(luma, nowMs);
    const uint32_t waited = nowMs - startMs_;
    const uint32_t limit = rehber::poc::bench::FlashSettle::kMaxMs + (luma < 0 ? 500u : 0u);
    return waited >= limit || (steady && luma >= kDimLuma && waited >= kMinMs);
  }

 private:
  uint32_t startMs_ = 0;
  rehber::poc::bench::FlashSettle settle_;
};

}  // namespace rehber_kamera
