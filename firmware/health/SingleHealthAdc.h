#pragma once
#include <cstdint>
namespace rehber::health {
// STM32U575 factory reference starts at an odd address. Volatile BYTE reads
// avoid an unaligned halfword access; validation remains the caller's job.
inline uint16_t readFactoryReference14(const volatile uint8_t* bytes){
 if(!bytes)return 0;
 return uint16_t(uint16_t(bytes[0])|(uint16_t(bytes[1])<<8));
}
enum class RailInput:uint8_t {Reference,Logic,Led};
// Ops owns the existing ADC1. lock() forbids ISR/reentry and sets its shared busy
// flag. poison() must latch all future ADC use off after an uncertain STOP.
// HAL effects remain backend responsibilities. Foreground caller only.
template<class Ops> bool singleHealthAdc(Ops& io,RailInput channel,uint16_t& raw){
 raw=0;
 if(channel!=RailInput::Reference&&channel!=RailInput::Logic&&channel!=RailInput::Led)return false;
 if(!io.lock())return false;
 const uint32_t at=io.nowMs();
 if(!io.configure(channel)){io.unlock();return false;}
 // Other ADC clients may change channels BETWEEN foreground polls. Hold the
 // SAME lease across a discarded conversion and the retained one on every call.
 // Even failed start requires STOP. Total elapsed budget spans both conversions.
 uint16_t retained=0;
 for(unsigned pass=0;pass<2;++pass){
  const bool started=io.start();
  const bool done=started&&io.wait();
  const uint32_t value=done?io.value():16383;
  const bool stopped=io.stop();
  if(!stopped)io.poison();
  const bool valid=started&&done&&stopped&&value<16383&&io.stillValid()&&uint32_t(io.nowMs()-at)<=5;
  if(!valid){io.unlock();return false;}
  if(pass==1)retained=uint16_t(value);
 }
 io.unlock();raw=retained;return true;
}
}
