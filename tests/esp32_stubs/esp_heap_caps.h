#pragma once
#include <cstdlib>
constexpr int MALLOC_CAP_SPIRAM=1,MALLOC_CAP_8BIT=2;
inline bool allocationFails=false;inline int liveAllocations=0;
inline void *heap_caps_malloc(size_t size,int){if(allocationFails)return nullptr;++liveAllocations;return malloc(size);}
inline void heap_caps_free(void *p){if(p){--liveAllocations;free(p);}}
