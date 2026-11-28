#pragma once
#include "../../health/MotionBusAccess.h"
// Same foreground I2C1 owner as camera/lid/power; fixed 7bit address0x19.
// Caller grant is a contract; GPIO checks alone do not measure the1.8V rail.
bool Rehber_MotionRegisterRead(const rehber::health::MotionGrant&,uint8_t reg,uint8_t* bytes,size_t count);
bool Rehber_MotionRegisterWrite(const rehber::health::MotionGrant&,uint8_t reg,uint8_t value);
