#pragma once
#include <cstdint>
// Is Bluetooth started in this boot? On the ESP32-S3 the library waits for its Bluetooth host without a limit (NimBLE,
// BLEDevice::init() of core 3.3.11). A watchdog ends that wait with a restart, and flash holds how many starts in a row never
// came back (PocBle.cpp). Without the count an empty watch, which asks for Bluetooth in every boot, would restart for ever.
// Test: tests/poc/bluetooth_start_test.cpp. NOT TRIED ON A BOARD.
namespace rehber::poc {

struct BluetoothStart {
  static constexpr uint8_t kMaxHangs = 2;
  bool on = false;        // start it: setup / phone mode
  bool refused = false;   // a setup was wanted and there is none: say so, open no window; the count starts again
};

// configured: Wi-Fi and server are stored. asked: STOP held at power-on, or a setup asked for before this restart. That wish is
// forgotten as it is read, so a watch in use is back in the daily mode after one hang (and says why there was no setup).
inline BluetoothStart bluetoothStart(bool configured, bool asked, uint8_t hangs) {
  if ((!configured || asked) && hangs < BluetoothStart::kMaxHangs) return {true, false};
  return {false, hangs > 0};
}

}  // namespace rehber::poc
