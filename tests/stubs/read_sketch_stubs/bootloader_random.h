#pragma once
#include <cassert>
inline bool entropyEnabled=false;inline unsigned entropyEnables=0,entropyDisables=0;
inline void bootloader_random_enable(){assert(!entropyEnabled);entropyEnabled=true;++entropyEnables;}
inline void bootloader_random_disable(){assert(entropyEnabled);entropyEnabled=false;++entropyDisables;}
