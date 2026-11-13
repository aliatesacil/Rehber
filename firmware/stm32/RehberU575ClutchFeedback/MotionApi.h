#pragma once
#include "../../health/Lis2dw12Fifo.h"
// Manual diagnostic component only: no power/OE enable, PRE acquisition, hub feed
// or clinical qualification. Foreground only. Polling lives in main.cpp.
extern "C" bool Rehber_MotionBegin(void);
extern "C" bool Rehber_MotionTake(rehber::health::MotionBatch*);
extern "C" void Rehber_MotionStop(void);
