#pragma once
#include <Arduino.h>
// BLE link to the Android app, same GATT contract as the nRF52 bracelet (Protocol.java):
// service b87a0000-1e75-4bd0-a6f5-2d7b739a1000, CMD ...0001 (write, 4 bytes), EVENT ...0002
// (read + notify, 8 bytes). Bonded "Just Works" encryption is required on both characteristics
// and on the CCC descriptor, as the app expects (it bonds before enabling notifications).
// Callbacks run on the Bluetooth task; commands are queued and handled on the loop task.
namespace poc_ble {

bool begin(const char* name);
bool connected();                     // link up and notifications enabled
bool popCommand(uint8_t out[4]);
void send(const uint8_t packet[8]);

}  // namespace poc_ble
