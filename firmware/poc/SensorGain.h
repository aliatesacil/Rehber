#pragma once
#include <cstdint>
// Low-light gain ceiling for the ESP32-CAM sensors, as pure C++17 (host-tested in tests/poc/sensor_gain_test.cpp).
//
// esp32-camera's set_gainceiling() does NOT mean the same thing on every sensor:
//   * OV2640 takes the gainceiling_t enum (0 = 2x, 1 = 4x, 2 = 8x, 3 = 16x, 4 = 32x, 5 = 64x, 6 = 128x).
//   * OV3660 / OV5640 write the argument straight into the 10-bit AEC gain ceiling 0x3A18/0x3A19, in 1/16 steps
//     (0x10 = 1x, 0xF8 = 15.5x = the OV3660 driver's own default; init_status() reads it back from the register).
//     See hardware/v10/research/stm32u575-camera-config/sources/ov3660.c set_gainceiling() and ov3660_settings.h.
// Passing GAINCEILING_16X (= 3) to an OV3660 therefore sets a 3/16x ceiling: the picture gets darker, not brighter.
// That was the 10 Dec 2026 bug in RehberPoc's CapturePlan path and in RehberUsbRead's NIGHT command.
namespace rehber::poc::camgain {

constexpr uint16_t kOv2640Pid = 0x26;
constexpr uint16_t kOv3660Pid = 0x3660;
constexpr uint16_t kOv5640Pid = 0x5640;

// Raw-register sensors (gain x16).
constexpr int kRawUnity = 0x10;          // 1x: anything lower starves the AEC of gain
constexpr int kRawDriverDefault = 0xF8;  // 15.5x, OV3660 driver default (used if the init read-back looks wrong)
constexpr int kRawBoost = 0x1F0;         // 31x: dim-scene ceiling (more noise, but the text is visible at all)
constexpr int kRawMax = 0x3FF;           // 10-bit register
// OV2640 enum values.
constexpr int kEnumDefault = 2;  // GAINCEILING_8X: COM9 default in esp32-camera's ov2640_settings.h (not in this repo)
constexpr int kEnumBoost = 3;    // GAINCEILING_16X

constexpr bool takesRawCeiling(uint16_t pid) { return pid == kOv3660Pid || pid == kOv5640Pid; }

// The ceiling to restore after a boosted capture. `bootValue` is sensor->status.gainceiling read right after
// esp_camera_init(): on raw sensors the driver reads it from the register, so it is the real default.
constexpr int normalCeiling(uint16_t pid, int bootValue) {
  if (takesRawCeiling(pid)) return (bootValue >= kRawUnity && bootValue <= kRawMax) ? bootValue : kRawDriverDefault;
  return kEnumDefault;
}

// The dim-scene ceiling: never below the normal one, so "night" can only add gain.
constexpr int boostCeiling(uint16_t pid, int bootValue) {
  const int base = normalCeiling(pid, bootValue);
  const int boost = takesRawCeiling(pid) ? kRawBoost : kEnumBoost;
  return boost > base ? boost : base;
}

// Extra frames to drop after switching the boost on, so the auto exposure can settle before the read frame
// (a few hundred milliseconds at UXGA). Assumption: the AEC settling time has not been measured on the board.
constexpr int kSettleFrames = 3;

}  // namespace rehber::poc::camgain
