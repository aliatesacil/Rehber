#include <cassert>
#include <cstdio>
#include "../../firmware/nrf52/RehberBileklikV03/BoundedI2C.h"
int main(){
 BoundedI2C bus(4,5);bus.begin();uint8_t reg=2,out[2];
 assert(!bus.transfer(0x36,&reg,1,out,2)); // no slave: NACK, never invented battery voltage
 assert(modes[4]==INPUT&&modes[5]==INPUT);
 clockHeld=true;uint32_t start=ticks;assert(!bus.transfer(0x36,&reg,1,out,2));assert(uint32_t(ticks-start)<5000);
 assert(modes[4]==INPUT&&modes[5]==INPUT);
 ticks=UINT32_MAX-100;start=ticks;assert(!bus.transfer(0x42,nullptr,0,out,2));assert(uint32_t(ticks-start)<5000);
 clockHeld=false;dataHeld=true;start=ticks;assert(!bus.transfer(0x42,nullptr,0,out,2));assert(uint32_t(ticks-start)<100);
 puts("PASS bounded I2C: absent device, stuck SCL/SDA, timer wrap, released lines after failure");
}
