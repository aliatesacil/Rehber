// Compile compatibility probe only; this is not the STM32 application's entry point.
#include "../../firmware/health/Lis2dw12Fifo.h"
using rehber::health::Lis2dw12Fifo;
using rehber::health::MotionBatch;
extern "C" bool Rehber_MotionProbeBegin(Lis2dw12Fifo* d){return d&&d->begin();}
extern "C" void Rehber_MotionProbePoll(Lis2dw12Fifo* d){if(d)d->poll();}
extern "C" bool Rehber_MotionProbeTake(Lis2dw12Fifo* d,MotionBatch* out){return d&&out&&d->take(*out);}
extern "C" void Rehber_MotionProbeStop(Lis2dw12Fifo* d){if(d)d->requestStop();}
