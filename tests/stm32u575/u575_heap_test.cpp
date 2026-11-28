#include "../../firmware/stm32u575/RehberU575NrfHost/HeapBounds.h"
#include <cassert>
#include <limits>
#include <iostream>
int main(){unsigned checks=0;
 for(uintptr_t base:{uintptr_t(0),uintptr_t(0x20000000),UINTPTR_MAX-1024}){
  uintptr_t cursor=base,previous=123;
  auto request=[&](ptrdiff_t delta,bool accepted){uintptr_t before=cursor,oldPrevious=previous;bool ok=Rehber_HeapAdjust(base,base+1024,cursor,delta,previous);assert(ok==accepted);assert(ok?previous==before:cursor==before&&previous==oldPrevious);++checks;};
  request(0,true);request(-1,false);request(1024,true);request(1,false);request(std::numeric_limits<ptrdiff_t>::max(),false);
  request(std::numeric_limits<ptrdiff_t>::min(),false);request(-1024,true);request(1025,false);request(100,true);request(-99,true);request(-2,false);request(-1,true);
 }
 uintptr_t cursor=100,previous=123;assert(!Rehber_HeapAdjust(200,100,cursor,0,previous)&&cursor==100&&previous==123);++checks;
 assert(!Rehber_HeapAdjust(0,99,cursor,0,previous)&&cursor==100&&previous==123);++checks;
 std::cout<<"PASS: "<<checks<<" heap bounds/overflow/shrink checks; cursor helper tested, libc allocation and physical stack use untested\n";
}
