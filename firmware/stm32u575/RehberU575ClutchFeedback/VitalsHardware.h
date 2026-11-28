#pragma once
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Foreground owner only. Startup OFF initialization, never live reconfiguration.
 * Successful GPIO readback does not prove rail discharge or switch isolation. */
bool Rehber_VitalsPinsBegin(void);
bool Rehber_VitalsLedOff(void);
/* GPIO-only isolate request/readback; not analog rail discharge proof. */
bool Rehber_VitalsIsolate(void);
/* Read-only pin mode/latch/pad check; does not turn on any rail. */
bool Rehber_VitalsMotionPinsReady(void);
bool Rehber_HealthAdcPinsReady(void);
bool Rehber_VitalsStartupReady(void);
void Rehber_VitalsInvalidate(void);
/* Epoch changes on power-owner invalidation; saturation forbids a new grant. */
uint32_t Rehber_VitalsMotionEpoch(void);
/* Reading-only invalidation must not revoke an authorized register STOP. */
void Rehber_VitalsInvalidateReading(void);
#ifdef __cplusplus
}
#include "../../health/VitalReadingGate.h"
/* Sole future hub-driver owner; default unqualified. Qualification is a caller
 * contract requiring real optical/algorithm validation, not a sensor test. */
rehber::health::VitalReadingGate& Rehber_VitalsGate();
#endif
