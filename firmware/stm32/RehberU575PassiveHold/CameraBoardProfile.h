#pragma once
#include <cstdint>

// A build choice tied to the populated board, never sensor auto-detection.
// The active v10 board remains OV2640 / 1.3 V. OV3660 needs a separate 1.5 V
// core supply and a qualified external-DVDD module before hardware use.
#ifndef REHBER_CAMERA_MODEL
#define REHBER_CAMERA_MODEL 2640
#endif
#ifndef REHBER_CAMERA_CORE_MV
#define REHBER_CAMERA_CORE_MV 1300
#endif
static_assert(REHBER_CAMERA_MODEL==2640 || REHBER_CAMERA_MODEL==3660,
              "Unsupported camera board profile");
static_assert(REHBER_CAMERA_CORE_MV==(REHBER_CAMERA_MODEL==3660?1500:1300),
              "Camera profile and populated core supply must match");
namespace rehber_v10 {
struct CameraBoardProfile {
  static constexpr bool ov3660=REHBER_CAMERA_MODEL==3660;
  static constexpr uint8_t address=ov3660?0x3c:0x30;
  static constexpr uint16_t productId=ov3660?0x3660:0x26;
  static constexpr uint32_t resetWaitMs=ov3660?20:3;
};
}
