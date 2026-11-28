#ifndef REHBER_U575_RAIL_CONVERSION_H
#define REHBER_U575_RAIL_CONVERSION_H
#include <stdint.h>
/* ADC1 and factoryVREFINT calibration are14bit. Each divided rail is47k/47k.
 * Nominal divider ratio only, not a calibrated resistor/error bound.
 */
static inline bool Rehber_ConvertRail14(uint16_t factory14,uint16_t vref14,uint16_t rail14,uint16_t*out){
 if(!out||!factory14||factory14>=16383||!vref14||vref14>=16383||rail14>=16383)return false;
 uint32_t vdda=((uint32_t)factory14*3000U+vref14/2U)/vref14;
 if(vdda<2700||vdda>3600)return false;
 uint32_t mv=((uint32_t)rail14*vdda*2U+8191U)/16383U;
 if(mv>6600)return false;
 *out=(uint16_t)mv;return true;
}
#endif
