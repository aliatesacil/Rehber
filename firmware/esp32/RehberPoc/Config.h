#pragma once
// RehberPoc build configuration. Secrets live in ConfigPrivate.h (see ConfigPrivate.h.example).
#if __has_include("ConfigPrivate.h")
#include "ConfigPrivate.h"
#endif

#ifndef REHBER_WIFI_SSID
#define REHBER_WIFI_SSID ""
#endif
#ifndef REHBER_WIFI_PASS
#define REHBER_WIFI_PASS ""
#endif
#ifndef REHBER_URL
#define REHBER_URL ""
#endif
#ifndef REHBER_TOKEN
#define REHBER_TOKEN ""
#endif
#ifndef REHBER_ROOT_CA
#define REHBER_ROOT_CA ""
#endif

// 0 child, 1 standard, 2 senior, 3 expert (the phone can change it with PROFILE_* commands).
#ifndef REHBER_POC_PROFILE
#define REHBER_POC_PROFILE 1
#endif
// Fall detection: 0 = as the profile says (only Senior has it on), 1 = on, 2 = off.
// On for the PoC demo; the thresholds are untuned starting values (FallDetector.h).
#ifndef REHBER_POC_FALL_MODE
#define REHBER_POC_FALL_MODE 1
#endif
// Obstacle sonar when a VL53L1X answers at 0x29 at boot.
#ifndef REHBER_POC_OBSTACLE
#define REHBER_POC_OBSTACLE 1
#endif
// BLE link to the Android app (Bluedroid). Measured with core 3.3.2: 0 makes the image
// ~730 kB smaller (1.86 MB -> 1.13 MB) and frees ~15 kB of static RAM (heap use not measured).
#ifndef REHBER_POC_BLE
#define REHBER_POC_BLE 1
#endif
// Which MPU6050 axis points along the ToF beam (toward the hand), and its sign. Check once:
// with the forearm held level the serial log must show pitch ~0, aimed at the floor negative.
#ifndef REHBER_IMU_TOF_AXIS
#define REHBER_IMU_TOF_AXIS 1
#endif
#ifndef REHBER_IMU_TOF_SIGN
#define REHBER_IMU_TOF_SIGN 1
#endif
// Drum angle for reading (deg, 0 = camera looking straight out of the lid).
#ifndef REHBER_POC_READ_ANGLE
#define REHBER_POC_READ_ANGLE 0
#endif
// 1 = one status line per second on the USB serial port (115200 baud).
#ifndef REHBER_POC_LOG
#define REHBER_POC_LOG 1
#endif
