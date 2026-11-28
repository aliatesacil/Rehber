#pragma once
#include "FlashHardware.h"
#include "../../protocol/CaptureIdentity.h"
extern "C" bool Rehber_CaptureIdentityWriteAllowed();
extern "C" int Rehber_CaptureIdentityRead(uint32_t index,uint8_t* record);
extern "C" bool Rehber_CaptureIdentityProgram(uint32_t index,const uint8_t* record);
struct CaptureIdentityFlash {
 uint32_t records()const{return 8192;}
 bool supported()const{return Rehber_FlashSupported()&&Rehber_CaptureIdentityWriteAllowed();}
 rehber::camera::IdentityRead read(uint32_t index,uint8_t* b){return rehber::camera::IdentityRead(Rehber_CaptureIdentityRead(index,b));}
 bool program(uint32_t index,const uint8_t* b){return Rehber_CaptureIdentityProgram(index,b);}
};
