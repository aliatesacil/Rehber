#include "BoardPins.h"
#include "CameraDmaHardware.h"
#include "SerialCameraUart.h"
// This target never constructs a DMA/DCMI owner. No camera_nodes section.
// SRAM3 remains exclusively owned by HostFrameStore in serial_uart_hardware.cpp.
extern "C" bool Rehber_SerialCameraBegin();
extern "C" bool Rehber_CameraBegin(){return Rehber_SerialCameraBegin();}
extern "C" bool Rehber_CameraRequest(uint32_t,bool){return false;}
extern "C" void Rehber_CameraCancel(){}
extern "C" void Rehber_CameraPoll(uint32_t){}
extern "C" bool Rehber_CameraRelease(){return false;}
extern "C" bool Rehber_CameraQuiescent(){return !Rehber_SerialUartActive();}
extern "C" const uint8_t* Rehber_CameraData(size_t* n){if(n)*n=0;return nullptr;}
extern "C" bool Rehber_CameraStatus(RehberCameraDmaStatus* s){if(!s||__get_IPSR()!=0)return false;*s={0,0,!Rehber_SerialUartActive(),0};return true;}
