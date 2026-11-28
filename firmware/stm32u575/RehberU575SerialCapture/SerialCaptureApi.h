#pragma once
#include "SerialCameraUart.h"
#include "../../protocol/HostFrameStore.h"
extern "C" {
// Manual foreground entry points; no default profile/unique persistent IDs.
bool Rehber_SerialCaptureConfigure(const SerialUartQualification*);
bool Rehber_SerialCaptureRequest(uint64_t epoch,uint32_t ticket);
void Rehber_SerialCaptureStop();
bool Rehber_SerialCaptureJob(rehber::camera::OcrJobInfo*);
rehber::camera::FrameRead Rehber_SerialCaptureRead(const rehber::camera::OcrToken*,uint32_t offset,uint8_t*,size_t capacity,size_t* copied);
bool Rehber_SerialCaptureMatches(const rehber::camera::OcrToken*);
bool Rehber_SerialCaptureRelease(const rehber::camera::OcrToken*);
}
