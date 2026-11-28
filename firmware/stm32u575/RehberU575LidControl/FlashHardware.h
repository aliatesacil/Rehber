#pragma once
#include "FlashRouteJournal.h"
extern "C" bool Rehber_FlashSupported(void);
extern "C" uint32_t Rehber_FlashEccCorrectedElsewhere(void); // corrected ECC outside storage, counted then cleared
extern "C" int Rehber_FlashRead(unsigned slot,size_t offset,uint8_t* out,size_t size);
extern "C" bool Rehber_FlashErase(unsigned slot);
extern "C" bool Rehber_FlashProgram(unsigned slot,size_t offset,const uint8_t* quad);
namespace rehber_v11 {
class Stm32RouteFlash final:public RouteFlashIo {
 bool supported()const override{return Rehber_FlashSupported();}
 FlashRead read(unsigned s,size_t o,uint8_t* p,size_t n)override{return FlashRead(Rehber_FlashRead(s,o,p,n));}
 bool erase(unsigned s)override{return Rehber_FlashErase(s);}
 bool program(unsigned s,size_t o,const uint8_t* p)override{return Rehber_FlashProgram(s,o,p);}
};
}
