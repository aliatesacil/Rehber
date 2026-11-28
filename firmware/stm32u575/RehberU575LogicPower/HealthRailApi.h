#pragma once
#include "../../health/HealthRailMonitor.h"
// Manual nominal DC diagnostics only. No rail enable/clinical/ready qualification.
extern "C" bool Rehber_HealthRailsBegin();
extern "C" bool Rehber_HealthRailsTake(rehber::health::HealthRailSnapshot*);
extern "C" void Rehber_HealthRailsCancel();
