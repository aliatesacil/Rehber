#pragma once
#include "../../health/LogicPowerSequence.h"
extern "C" bool Rehber_LogicPowerConfigure(const rehber::health::LogicPowerProfile*);
extern "C" bool Rehber_LogicPowerBegin();
extern "C" void Rehber_LogicPowerStop();
extern "C" bool Rehber_LogicPowerReady();
