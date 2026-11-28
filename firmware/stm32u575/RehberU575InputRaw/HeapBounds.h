#ifndef REHBER_U575_HEAP_BOUNDS_H
#define REHBER_U575_HEAP_BOUNDS_H
#include <stddef.h>
#include <stdint.h>
/* Single foreground owner; interrupts must not call allocation functions. */
static inline bool Rehber_HeapAdjust(uintptr_t start,uintptr_t limit,uintptr_t& cursor,ptrdiff_t delta,uintptr_t& previous){
 if(start>limit||cursor<start||cursor>limit)return false;
 uintptr_t next=cursor;
 if(delta>=0){uintptr_t size=uintptr_t(delta);if(size>limit-cursor)return false;next+=size;}
 else {uintptr_t size=uintptr_t(-(delta+1))+1;if(size>cursor-start)return false;next-=size;}
 previous=cursor;cursor=next;return true;
}
#endif
