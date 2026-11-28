#pragma once
#include "bootloader_random.h"
#include <cstdint>
#include <cstddef>
inline void esp_fill_random(void*p,size_t n){assert(entropyEnabled);auto*b=(uint8_t*)p;for(size_t i=0;i<n;i++)b[i]=uint8_t(i+1);}
