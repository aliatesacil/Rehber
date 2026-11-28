#pragma once
#include <cstdint>
#include <cstddef>
extern "C" bool Rehber_USBBegin();
extern "C" void Rehber_USBPoll(uint32_t now,bool vbusPresent);
extern "C" bool Rehber_USBReady();
extern "C" bool Rehber_USBFault();
extern "C" uint32_t Rehber_USBEpoch();
extern "C" bool Rehber_USBOverflow();
extern "C" int Rehber_USBRead(uint8_t* out,size_t size);
extern "C" int Rehber_USBWrite(const uint8_t* bytes,size_t size);
