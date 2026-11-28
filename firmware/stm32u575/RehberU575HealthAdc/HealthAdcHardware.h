#pragma once
#include "../../health/SingleHealthAdc.h"
// Existing single ADC1 owner; no rail control. All calls foreground only.
bool Rehber_HealthAdcAvailable();
uint16_t Rehber_HealthAdcFactory14();
bool Rehber_HealthAdcSample(rehber::health::RailInput,uint16_t&);
