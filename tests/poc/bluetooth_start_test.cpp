// Boots of a watch whose Bluetooth hangs while it starts (firmware/poc/BluetoothStart.h). Whatever was asked for, the restarts
// come to an end, the wearer hears why there is no setup, and a later attempt is made again.
#include <cstdio>
#include <cstdlib>
#include "firmware/poc/BluetoothStart.h"
using namespace rehber::poc;

static unsigned checks = 0, cases = 0;
#define CHECK(x) do { ++checks; if (!(x)) { std::printf("line %d: %s\n", __LINE__, #x); std::abort(); } } while (0)

// The parts of setup() (RehberPoc.ino) and PocBle.cpp that outlive a restart.
struct Watch {
  bool configured = false, stopHeld = false, askedBeforeRestart = false;
  uint8_t stored = 0;            // the count in flash
  int hangsLeft = 0;             // the next so many starts never come back
  int restarts = 0, starts = 0;
  bool bluetooth = false, setupMode = false, refused = false;

  // Power on, or a restart: runs until a boot gets through. False: it restarts for ever.
  bool boot() {
    for (int i = 0; i < 20; ++i) {
      const bool asked = stopHeld || askedBeforeRestart;
      askedBeforeRestart = false;                      // takeSetupBoot() clears it as it reads it
      const BluetoothStart p = bluetoothStart(configured, asked, stored);
      if (p.refused) stored = 0;
      bluetooth = false;
      setupMode = p.on || !configured;
      refused = p.refused;
      if (!p.on) return true;
      ++starts;
      ++stored;
      if (hangsLeft > 0) { --hangsLeft; ++restarts; continue; }   // the watchdog
      stored = 0;
      bluetooth = true;
      return true;
    }
    return false;
  }
};

int main() {
  // Nothing hangs: exactly the old rule (the ESP32-CAM, which keeps no count, always gets this one).
  for (int k = 0; k < 4; ++k) { ++cases;
    const BluetoothStart p = bluetoothStart(k & 1, k & 2, 0);
    CHECK(p.on == (!(k & 1) || (k & 2)) && !p.refused); }

  {++cases; Watch w; CHECK(w.boot() && w.bluetooth && !w.refused && w.stored == 0 && w.starts == 1);}

  // An empty watch, Bluetooth dead: a few restarts, then it runs without and says so. Switched off and on it tries again.
  {++cases; Watch w; w.hangsLeft = 1000;
   for (int power = 1; power <= 3; ++power) {
     CHECK(w.boot() && !w.bluetooth && w.refused && w.setupMode);
     CHECK(w.restarts == power * BluetoothStart::kMaxHangs && w.stored == 0); }
   w.hangsLeft = 0; CHECK(w.boot() && w.bluetooth && !w.refused);}

  // It hung only once: the second start works and nothing is said.
  {++cases; Watch w; w.hangsLeft = 1; CHECK(w.boot() && w.bluetooth && !w.refused && w.restarts == 1 && w.stored == 0);}

  // A watch in use, "kurulum kipini aç": one hang, then back to the daily mode, and it says once that there is no setup.
  {++cases; Watch w; w.configured = true; w.askedBeforeRestart = true; w.hangsLeft = 1000;
   CHECK(w.boot() && w.restarts == 1 && !w.setupMode && w.refused && w.stored == 0);
   CHECK(w.boot() && w.restarts == 1 && !w.setupMode && !w.refused);          // the next day: nothing is left of it
   w.askedBeforeRestart = true; w.hangsLeft = 0; CHECK(w.boot() && w.bluetooth && w.setupMode);}

  // The same with STOP held down all the time (or stuck): it must not restart for ever, and not stay without its camera.
  {++cases; Watch w; w.configured = w.stopHeld = true; w.hangsLeft = 1000;
   CHECK(w.boot() && w.restarts == BluetoothStart::kMaxHangs && !w.setupMode && w.refused && w.stored == 0);}

  // Any count that flash may hold.
  for (int n = 0; n < 256; ++n) { ++cases; Watch w; w.stored = uint8_t(n); w.configured = n & 1; w.stopHeld = n & 2; w.hangsLeft = 1000;
    CHECK(w.boot() && !w.bluetooth && w.restarts <= BluetoothStart::kMaxHangs); }

  std::printf("bluetooth_start_test: %u scenarios, %u checks\n", cases, checks);
}
