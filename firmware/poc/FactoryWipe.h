#pragma once
#include <cstdint>
// The factory reset in flash (setup type 0x7F, "deletes everything first"; docs/architecture/TELEFONSUZ_AJAN.md section 3).
// Power may go at any moment: NVS keeps each key whole or not at all, but a dozen keys one after another could stop in
// the middle, with the last owner's emergency contacts or alarms beside the new owner's Wi-Fi. So a mark is written
// first and taken away last; a boot that finds it deletes everything again. Whoever was setting it up has had no answer
// then and does it once more. Tested with the cut before every single write: tests/poc/factory_wipe_test.cpp.
namespace rehber::poc {

constexpr const char* kWipeKey = "wipe";
// Everything of the wearer (PocSettings.cpp). Not here: "hcal", the calibration of the motor in this case, and "sos", an
// alarm that is on its way and ends by itself. tests/poc/firmware_wiring_test.py compares the list with the code.
constexpr const char* kWearerKeys[] = {"wifi", "url", "tok", "ca", "name", "ct", "prefs", "snd", "spd", "alm", "rem", "hthr", "sboot", "sid"};

template <class Store>
bool eraseWearerKeys(Store& p) {
  bool ok = true;
  for (const char* key : kWearerKeys) ok = (!p.isKey(key) || p.remove(key)) && ok;
  return ok;
}

// At boot, before anything is read. False: the flash refuses, what is in it must not be used.
template <class Store>
bool finishWipe(Store& p) {
  if (!p.isKey(kWipeKey)) return true;
  return eraseWearerKeys(p) && p.remove(kWipeKey);
}

// `write(p)` stores the new settings. False: not everything was deleted (the mark stays: the next save or boot goes on), or
// not everything was written. Then the old owner's data is gone all the same and the mark too: the phone hears of the failure
// and sends the settings again, which a later boot must not delete.
template <class Store, class Write>
bool wipeAndWrite(Store& p, Write write) {
  if (p.putUChar(kWipeKey, 1) != 1) return false;   // nothing deleted without the mark: the phone hears it and asks again
  if (!eraseWearerKeys(p)) return false;
  const bool written = write(p);
  return p.remove(kWipeKey) && written;
}

}  // namespace rehber::poc
