#include "HeapBounds.h"
#include <errno.h>
extern "C" char _heap_start,_heap_limit;
extern "C" void* _sbrk(ptrdiff_t delta){
 static uintptr_t cursor=reinterpret_cast<uintptr_t>(&_heap_start);
 uintptr_t previous=0;
 if(!Rehber_HeapAdjust(reinterpret_cast<uintptr_t>(&_heap_start),reinterpret_cast<uintptr_t>(&_heap_limit),cursor,delta,previous)){errno=ENOMEM;return reinterpret_cast<void*>(-1);}
 return reinterpret_cast<void*>(previous);
}
