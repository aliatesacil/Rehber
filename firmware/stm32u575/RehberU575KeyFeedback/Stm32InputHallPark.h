#pragma once
#include "InputHallPark.h"
#include "TransportHardware.h"
namespace rehber::lid {
class Stm32InputHallParkIo final:public InputHallParkIo {
 public:
 uint32_t now()const override{return Rehber_TransportNow();}
 bool available()const override{return Rehber_InputHallParkBusReady();}
 bool read(uint8_t a,uint8_t r,uint8_t* p,unsigned n)override{return Rehber_InputHallParkRead(a,r,p,n);}
 bool write(uint8_t a,uint8_t r,uint8_t v)override{return Rehber_InputHallParkWrite(a,r,v);}
};
}
