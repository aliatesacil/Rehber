#pragma once
#include <stdint.h>
namespace rehber::lid {
// Boot parking only: no conversion trigger, data acquisition, arbitrary
// address change, actuator/expander access, or extra I2C owner is authorized.
inline bool inputParkAddress(uint8_t a){return a==0x34||a==0x37;}
inline bool inputParkReadAllowed(uint8_t a,uint8_t r,unsigned n){
 return inputParkAddress(a)&&((r==0x0d&&n==3)||(r==0&&(n==1||n==2))||((r==8||r==12)&&n==1));
}
inline bool inputParkWriteAllowed(uint8_t a,uint8_t r,uint8_t v){
 return inputParkAddress(a)&&((r==0&&v==0)||(r==1&&(v==0||v==1))||(r==8&&v==1)||(r==12&&v==uint8_t((a<<1)|1)));
}
}
