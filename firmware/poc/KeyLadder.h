#pragma once
#include <cstdint>
// PoC (v68): READ and STOP on one ADC pin. 10 k pull-up to 3.3 V; READ pulls to GND through 10 k
// (~1.65 V), STOP through 1 k (~0.3 V). With both pressed the pin is ~0.27 V, read as STOP:
// STOP always wins. Thresholds sit mid-way between levels, so +/-20 % resistor and ADC error is fine.
namespace rehber::poc {
enum class Key:uint8_t {None,Read,Stop};
class KeyLadder {
 Key stable_=Key::None,cand_=Key::None;uint32_t since_=0;
 public:
 static constexpr uint16_t stopBelow=1000,readBelow=3000;    // 12-bit ADC counts (0..4095 = 0..3.3 V)
 static constexpr uint32_t debounceMs=20;
 static Key classify(uint16_t adc){return adc<stopBelow?Key::Stop:adc<readBelow?Key::Read:Key::None;}
 Key state()const{return stable_;}
 // Feed one ADC sample; returns the newly pressed key on a debounced press edge, else None.
 Key sample(uint16_t adc,uint32_t nowMs){
  Key k=classify(adc);
  if(k!=cand_){cand_=k;since_=nowMs;return Key::None;}
  if(k==stable_||nowMs-since_<debounceMs)return Key::None;
  Key prev=stable_;stable_=k;
  // a press edge: from nothing to a key, or READ upgraded to STOP (both pressed)
  if(k!=Key::None&&(prev==Key::None||(prev==Key::Read&&k==Key::Stop)))return k;
  return Key::None;}
};
}
