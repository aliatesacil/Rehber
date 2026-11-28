#pragma once
#include <cstdint>

// Original TQFN boards use 100k to VDD (3 dB). The WLP candidate ties
// GAIN_SLOT directly to VDD (6 dB); its build must select this explicitly.
#ifndef REHBER_AUDIO_GAIN_DB
#define REHBER_AUDIO_GAIN_DB 3
#endif
static_assert(REHBER_AUDIO_GAIN_DB == 3 || REHBER_AUDIO_GAIN_DB == 6,
              "REHBER_AUDIO_GAIN_DB must match the 3 or 6 dB hardware strap");

namespace rehber_v10 {
namespace audio_profile {
// floor(32768 * 10^(-3/20)); downward rounding avoids increasing the
// nominal analogue amplitude over the original 3 dB board's ceiling.
constexpr int32_t compensationQ15 = REHBER_AUDIO_GAIN_DB == 6 ? 23197 : 32768;
constexpr int16_t compensate(int16_t sample) {
  return static_cast<int16_t>((int32_t(sample) * compensationQ15) / 32768);
}
}  // namespace audio_profile
}  // namespace rehber_v10
