#pragma once
#include <Arduino.h>
#include "../../poc/AgentLink.h"
// BLE link to the Android app, same GATT contract as the nRF52 bracelet (Protocol.java):
// service b87a0000-1e75-4bd0-a6f5-2d7b739a1000, CMD ...0001 (write, 4 bytes), EVENT ...0002
// (read + notify, 8 bytes), and for the phone's first setup SETUP ...0003 (write with response, one
// BEGIN / DATA / COMMIT / ABORT frame of at most 243 bytes per write; docs/architecture/TELEFONSUZ_AJAN.md
// section 3). Bonded "Just Works" encryption is required on every characteristic and on the CCC
// descriptor, as the app expects (it bonds before enabling notifications). The local ATT MTU is 247 so a
// full 240-byte DATA frame fits; with the default 23 the phone sends 20-byte frames.
// Callbacks run on the Bluetooth task; commands and setup outcomes are queued for the loop task.
namespace poc_ble {

bool begin(const char* name);         // false: no Bluetooth (nothing below does anything then)
uint8_t hangs();                      // ESP32-S3: starts in a row that ended in the watchdog (BluetoothStart.h); else 0
bool keepHangs(uint8_t n);
bool connected();                     // a phone on an encrypted link that asked for the events
bool accepted();                      // the last send() left for that phone; it does not say that the phone has it
bool popCommand(uint8_t out[4]);
void send(const uint8_t packet[8]);

// First setup. Ready: a COMMIT completed a transfer whose CRC matched; the blob is read between
// lockSetupBlob() and unlockSetupBlob() (a new BEGIN from the phone waits meanwhile). Error: `code`.
enum class SetupEvent : uint8_t { None = 0, Ready, Error };
SetupEvent popSetup(rehber::poc::agent::SetupCode& code);
bool lockSetupBlob(const uint8_t*& blob, size_t& len);   // false (unlocked) when a new transfer replaced it
void unlockSetupBlob();

}  // namespace poc_ble
