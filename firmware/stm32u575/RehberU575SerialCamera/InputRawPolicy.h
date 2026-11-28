#pragma once
#include <stdint.h>
namespace rehber::sensor {
inline bool inputRawAddress(uint8_t a){return a==0x34||a==0x37;}
inline bool inputRawReadAllowed(uint8_t a,uint8_t r,unsigned n){
 return inputRawAddress(a)&&((r==13&&n==3)||(r==18&&n==7)||((r<=3||r==7||r==8||r==9||r==10||r==11||r==12||r==24||r==28)&&n==1));
}
inline bool inputRawWriteAllowed(uint8_t a,uint8_t r,uint8_t v){
 return inputRawAddress(a)&&((r==0&&v==0x14)||(r==1&&(v==0x10||v==0x11))||(r==2&&v==0x50)||((r==3||r==7||r==9||r==10||r==11)&&v==0)||(r==8&&v==1)||(r==12&&v==uint8_t((a<<1)|1))||(r==24&&v==0x10)||(r==0x81&&v==0x10));
}
}
