#include "BoardPins.h"
#include "CameraControlHardware.h"
// Legacy SCCB/XCLK start is permanently denied in the serial target.
extern "C" bool Rehber_CameraClockStart(uint32_t){return false;}
extern "C" bool Rehber_CameraClockStop(){return __get_IPSR()==0;}
extern "C" bool Rehber_CameraClockReady(){return false;}
extern "C" bool Rehber_CameraControlArm(bool){return false;}
extern "C" void Rehber_CameraControlCancel(){}
extern "C" void Rehber_CameraControlFailed(){}
extern "C" bool Rehber_CameraControlAuthorized(){return false;}
extern "C" bool Rehber_CameraIdentify(uint16_t* id){if(id)*id=0;return false;}
extern "C" bool Rehber_CameraIdentified(){return false;}
