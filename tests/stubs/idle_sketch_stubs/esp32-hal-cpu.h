#pragma once
#include <cstdint>
#include <vector>
inline uint32_t cpuMockMHz=240,apbMockHz=80000000;
inline bool failSlow=false,failRestore=false,badSlowReadback=false;
inline std::vector<uint32_t> clockRequests;
inline bool setCpuFrequencyMhz(uint32_t f){
 clockRequests.push_back(f);
 if((f==80&&failSlow)||(f==240&&failRestore))return false;
 cpuMockMHz=f==80&&badSlowReadback?160:f;return true;
}
inline uint32_t getCpuFrequencyMhz(){return cpuMockMHz;}
inline uint32_t getApbFrequency(){return apbMockHz;}
