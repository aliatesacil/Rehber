#ifndef REHBER_U575_CAMERA_DMA_HARDWARE_H
#define REHBER_U575_CAMERA_DMA_HARDWARE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {uint8_t phase,result;bool quiescent;size_t bytes;} RehberCameraDmaStatus;
bool Rehber_CameraStatus(RehberCameraDmaStatus* status);
bool Rehber_CameraBegin(void);
// Foreground owner must configure OV3660 JPEG, stable rails/clock and level-shifters
// first. This low-level API does not implement sensor configuration or power leases.
// This target additionally requires Rehber_LidImageAllowed() at request and each
// foreground DMA poll. Production callers use the ticketed lid-capture session;
// direct request/release/data calls must not bypass its single image owner.
bool Rehber_CameraRequest(uint32_t now,bool interfaceReady);
void Rehber_CameraCancel(void);
void Rehber_CameraPoll(uint32_t now);
bool Rehber_CameraRelease(void);
bool Rehber_CameraQuiescent(void);
const uint8_t* Rehber_CameraData(size_t* bytes);
#ifdef __cplusplus
}
#endif
#endif
