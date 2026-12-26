#pragma once
// Populate a LOCAL ConfigPrivate.h. Empty defaults compile but refuse all uploads.
#if __has_include("ConfigPrivate.h")
#include "ConfigPrivate.h"
#else
#define REHBER_APN ""
#define REHBER_URL ""
#define REHBER_TOKEN ""
#define REHBER_ROOT_CA ""
#endif
// OV3660 left-right mirror (1 = on, which puts the picture right; measured on the ESP32-CAM bench board, 8 Dec 2026).
// Only used when the sensor answers as an OV3660; the OV2640 is already the right way round.
#ifndef REHBER_CAM_OV3660_HMIRROR
#define REHBER_CAM_OV3660_HMIRROR 1
#endif
