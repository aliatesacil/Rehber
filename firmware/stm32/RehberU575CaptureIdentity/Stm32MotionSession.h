#pragma once
#include "Stm32MotionIo.h"
namespace rehber::health {
template<class Owner> class Stm32MotionSession {
 Stm32MotionIo<Owner> io_;Lis2dw12Fifo fifo_;bool active_=false,stopping_=false,cancelled_=false;
 public:
 explicit Stm32MotionSession(Owner& owner):io_(owner),fifo_(io_){}
 bool begin(){
  if(active_||!io_.arm()||!fifo_.begin())return false;
  Rehber_VitalsInvalidateReading();active_=true;stopping_=false;return true;
 }
 void stop(){
  Rehber_VitalsInvalidateReading();
  if(!stopping_&&(active_||fifo_.failed())){io_.arm();fifo_.requestStop();stopping_=true;active_=true;}
 }
 void poll(bool cancel){
  if(cancel&&!cancelled_)stop();
  cancelled_=cancel;
  fifo_.poll();
  if(fifo_.failed()){Rehber_VitalsInvalidateReading();active_=false;stopping_=false;}
  if(fifo_.stoppedVerified()){active_=false;stopping_=false;}
 }
 bool take(MotionBatch& batch){
  const bool ok=fifo_.take(batch);if(fifo_.failed())Rehber_VitalsInvalidateReading();return ok;
 }
 bool failed()const{return fifo_.failed();}
 bool stoppedVerified()const{return fifo_.stoppedVerified();}
 MotionFault fault()const{return fifo_.fault();}
};
}
