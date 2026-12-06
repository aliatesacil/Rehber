#pragma once
#include <cstddef>
#include <cstdint>
#include "../../system/FastReadPipeline.h"
// Local pre-flight JPEG validation wrapper for RehberKamera.ino so Arduino CLI resolves
// the relative include from this header's real directory rather than its temp sketch copy.
namespace rehber_kamera {

inline bool acceptPreFlightJpeg(const uint8_t* buf, size_t len, size_t maxBytes) {
  return buf != nullptr && len >= 2500u && len <= maxBytes &&
         rehber::system::hasValidJpegMarkers(buf, len);
}

}  // namespace rehber_kamera
