#pragma once
#include "../../health/HealthRailMonitor.h"
#include "HealthAdcHardware.h"
#include "TransportHardware.h"
#include "VitalsHardware.h"
namespace rehber::health {
class Stm32HealthRailIo final:public RailAdcIo {
 public:
 uint32_t nowMs()const override{return Rehber_TransportNow();}
 bool available()const override{return Rehber_HealthAdcAvailable();}
 uint32_t epoch()const override{return Rehber_VitalsMotionEpoch();}
 uint16_t factoryReference14()const override{return Rehber_HealthAdcFactory14();}
 bool sample(RailInput input,uint16_t& raw)override{return Rehber_HealthAdcSample(input,raw);}
 void invalidateReading()override{Rehber_VitalsInvalidateReading();}
};
}
