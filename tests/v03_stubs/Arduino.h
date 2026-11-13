#pragma once
#include "../stubs/Arduino.h"
constexpr uint8_t D4=4,D5=5,D9=9;
inline uint32_t microClock=0;
inline uint32_t micros(){return microClock++;}
inline void delayMicroseconds(uint32_t t){microClock+=t;}
