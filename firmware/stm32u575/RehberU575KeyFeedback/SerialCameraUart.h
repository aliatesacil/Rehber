#pragma once
#include "../../protocol/CameraByteLink.h"
// This is a different wiring target. The v25 PCB still connects PB6/PB7 to
// DVP outputs. Never assert these qualifications on the unchanged board.
struct SerialUartQualification {
 bool bridgeWiringVerified=false,oldSensorDisconnected=false;
 bool baudAndIrqLatencyVerified=false,foregroundScheduleVerified=false;
 bool all()const{return bridgeWiringVerified&&oldSensorDisconnected&&baudAndIrqLatencyVerified&&foregroundScheduleVerified;}
};
struct SerialCameraCallbacks {
 void* context=nullptr;
 bool(*control)(void*,const uint8_t*,size_t,uint32_t)=nullptr;
 bool(*image)(void*,const uint8_t*,size_t,uint32_t)=nullptr;
 void(*fault)(void*)=nullptr;
 bool complete()const{return control&&image&&fault;}
};
// Callback owner must remain alive until close+unregister. Foreground only.
extern "C" {
bool Rehber_SerialUartRegister(const SerialCameraCallbacks*);
bool Rehber_SerialUartOpen(const SerialUartQualification*);
void Rehber_SerialUartClose();
bool Rehber_SerialUartActive();
bool Rehber_SerialUartQuiet();
void Rehber_SerialUartPoll(uint32_t now,bool stop);
bool Rehber_SerialUartControl(const rehber::camera::Control*);
bool Rehber_SerialUartImage(const rehber::camera::Packet*);
bool Rehber_SerialCameraAllow(); // actual main application interlocks
}
// Same SRAM3 512KiB, solely serial owner in this target; no mutable pointer API.
rehber::camera::HostFrameStore& Rehber_SerialImageStore();
rehber::camera::Receiver<rehber::camera::HostFrameStore>& Rehber_SerialImageReceiver();
