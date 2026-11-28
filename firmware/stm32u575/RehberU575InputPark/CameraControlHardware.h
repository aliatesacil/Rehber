#ifndef REHBER_U575_CAMERA_CONTROL_H
#define REHBER_U575_CAMERA_CONTROL_H
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Foreground, single owner only. These primitives do not switch camera rails.
 * Caller must sequence/qualify IO->analog->core, PWDN/reset/translation first.
 * Start XCLK while reset is asserted; arm SCCB only after interface settling.
 * No sensor JPEG configuration or application READ binding is provided here. */
bool Rehber_CameraClockStart(uint32_t hz);
bool Rehber_CameraClockStop(void);
bool Rehber_CameraClockReady(void);
bool Rehber_CameraControlArm(bool interfaceReady);
void Rehber_CameraControlCancel(void);
bool Rehber_CameraRegisterRead16(uint16_t reg,uint8_t* value);
bool Rehber_CameraRegisterWrite16(uint16_t reg,uint8_t value);
bool Rehber_CameraIdentify(uint16_t* productId);
bool Rehber_CameraIdentified(void);
/* Internal transport gate. A denied/failed transaction invalidates the lease.
 * Inherited IOX/TPS63811 access remains distinct and keeps 8-bit addressing. */
bool Rehber_CameraControlAuthorized(void);
void Rehber_CameraControlFailed(void);
#ifdef __cplusplus
}
#endif
#endif
