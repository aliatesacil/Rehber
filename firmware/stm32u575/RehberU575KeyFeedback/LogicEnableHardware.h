#pragma once
#include "../../health/LogicPowerSequence.h"
struct RehberLogicEnableGrant {
 virtual ~RehberLogicEnableGrant()=default;
 virtual bool allowed(rehber::health::LogicPinState)const=0;
};
bool Rehber_LogicPinsMatch(rehber::health::LogicPinState);
bool Rehber_LogicEnable(const RehberLogicEnableGrant&);
bool Rehber_InterfaceEnable(const RehberLogicEnableGrant&);
