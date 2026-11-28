#include "../../firmware/esp32/RehberV10/BoardMemoryProfile.h"
#include <cassert>
#include <cstdio>
using namespace rehber_v10;
int main() {
  constexpr uint32_t MiB = 1024u * 1024u;
  const uint32_t flash = REHBER_PICO1_N8R2 ? 8u * MiB : 4u * MiB;
  assert(memory_profile::flashBytes == flash);
  assert(memory_profile::psramBytes == 2u * MiB);
  assert(memory_profile::matches(flash, true, 2u * MiB));
  assert(!memory_profile::matches(flash, false, 2u * MiB));
  assert(!memory_profile::matches(flash, true, 0));
  assert(!memory_profile::matches(flash, true, MiB));
  assert(!memory_profile::matches(flash, true, 8u * MiB));
  assert(!memory_profile::matches(0, true, 2u * MiB));
  assert(!memory_profile::matches(16u * MiB, true, 2u * MiB));
  assert(!memory_profile::matches(REHBER_PICO1_N8R2 ? 4u * MiB : 8u * MiB,
                                  true, 2u * MiB));
  assert(!memory_profile::matches(flash - 1, true, 2u * MiB));
  assert(!memory_profile::matches(flash, true, 2u * MiB - 1));
  std::printf("12 memory profile cases PASS; PICO1=%d\n",REHBER_PICO1_N8R2);
}
