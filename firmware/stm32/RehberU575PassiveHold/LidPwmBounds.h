#pragma once
#include "LidHardware.h"
namespace rehber::lid {
// Period in integer microseconds.3003us is333.000333Hz, not a measurement.
// Published servo frequency is only timing evidence; endpoint/guard/clutch/Hall
// and ADC qualification remain mandatory. At least500us LOW per frame.
inline bool pwmQualified(const RehberLidPwmProfile& p) {
 const unsigned high=p.pulse_zero_us>p.pulse_nine_us?p.pulse_zero_us:p.pulse_nine_us;
 return p.verified && p.period_us>=3000 && p.period_us<=50000 &&
  p.pulse_zero_us>=500 && p.pulse_zero_us<=2500 &&
  p.pulse_nine_us>=500 && p.pulse_nine_us<=2500 &&
  p.pulse_zero_us!=p.pulse_nine_us && unsigned(p.period_us)>=high+500U;
}
inline bool pulseWithin(const RehberLidPwmProfile& p,unsigned pulse) {
 if(!pwmQualified(p))return false;
 const unsigned lo=p.pulse_zero_us<p.pulse_nine_us?p.pulse_zero_us:p.pulse_nine_us;
 const unsigned hi=p.pulse_zero_us>p.pulse_nine_us?p.pulse_zero_us:p.pulse_nine_us;
 return pulse>=lo && pulse<=hi;
}
}
