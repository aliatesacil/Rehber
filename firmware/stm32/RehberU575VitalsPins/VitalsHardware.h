#pragma once
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Foreground owner only. Startup OFF initialization, never live reconfiguration.
 * Successful GPIO readback does not prove rail discharge or switch isolation. */
bool Rehber_VitalsPinsBegin(void);
bool Rehber_VitalsLedOff(void);
void Rehber_VitalsInvalidate(void);
#ifdef __cplusplus
}
#include "../../health/VitalReadingGate.h"
/* Sole future hub-driver owner; default unqualified. Qualification is a caller
 * contract requiring real optical/algorithm validation, not a sensor test. */
rehber::health::VitalReadingGate& Rehber_VitalsGate();
#endif
