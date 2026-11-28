#pragma once
#include <stdint.h>

// Default: original 4 MB flash / 2 MB Quad PSRAM hardware.
// The separate ESP32-S3-PICO-1-N8R2 build selects this explicitly.
#ifndef REHBER_PICO1_N8R2
#define REHBER_PICO1_N8R2 0
#endif
static_assert(REHBER_PICO1_N8R2 == 0 || REHBER_PICO1_N8R2 == 1,
              "REHBER_PICO1_N8R2 must be 0 or 1");

namespace rehber_v10 {
namespace memory_profile {
constexpr uint32_t flashBytes = (REHBER_PICO1_N8R2 ? 8u : 4u) * 1024u * 1024u;
constexpr uint32_t psramBytes = 2u * 1024u * 1024u;
constexpr bool matches(uint32_t detectedFlash, bool psramAvailable,
                       uint32_t detectedPsram) {
  return detectedFlash == flashBytes && psramAvailable &&
         detectedPsram == psramBytes;
}
}  // namespace memory_profile
}  // namespace rehber_v10
