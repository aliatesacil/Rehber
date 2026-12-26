// firmware/poc/LinkCheck.h: how soon the wristband leaves a network that is not there. (The spoken link check is tested in
// poc_runtime_test.cpp.)
#include "../../firmware/poc/LinkCheck.h"
#include <cstdio>
#include <cstdlib>
#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #x); std::exit(1); } } while (0)

using rehber::poc::link::tryNextNetwork;

// Stored networks where only `present` is in range: how long until the wristband sits on it? A missing network answers
// NO_AP_FOUND after 2.4 s (measured, firmware/esp32/RehberBaglantiTest); one in range is taken to connect in 1.5 s.
static uint32_t msToConnect(uint8_t count, uint8_t start, uint8_t present) {
  uint8_t i = start;
  uint32_t tried = 0;
  for (uint32_t now = 0; now < 120000; now += 50) {
    const uint32_t t = now - tried;
    if (i == present && t >= 1500) return now;
    if (tryNextNetwork(t, i != present && t >= 2400, count)) {
      i = uint8_t((i + 1u) % count);
      tried = now;
    }
  }
  return 120000;
}

int main() {
  // Home, school and a pocket modem are stored; the wearer leaves home and only the modem is in range.
  CHECK(msToConnect(3, 0, 2) < 8000);
  CHECK(msToConnect(2, 0, 1) < 5000);
  CHECK(msToConnect(1, 0, 0) < 2000);
  // A network that is there but slow (busy router, long handshake) keeps its 12 s.
  CHECK(!tryNextNetwork(11999, false, 3) && tryNextNetwork(12000, false, 3));
  // With one stored network there is nothing to move to; the core keeps trying it.
  CHECK(!tryNextNetwork(2400, true, 1) && tryNextNetwork(12000, true, 1));
  // A late "not found" of the network just left must not skip the new one before it was looked for.
  CHECK(!tryNextNetwork(300, true, 3));
  std::puts("link_check_test: ok");
}
