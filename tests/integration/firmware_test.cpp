#include <cassert>
#include <cstdio>
#include <cstdint>
#include "../../firmware/nrf52/RehberBileklik/Protocol.h"
using namespace rehber;
bool send(Controller& c,uint8_t cmd,uint8_t seq,uint32_t now) {
 uint8_t p[]={1,cmd,seq,0}; p[3]=checksum(p,3); return c.accept(p,4,now);
}
int main(){
 Controller c; assert(!send(c,LEFT,0,0)); c.connect(0);
 assert(send(c,LEFT,0,10)); assert(c.haptic.mask==1);
 c.tick(230); assert(c.haptic.mask==0);
 assert(!send(c,LEFT,0,3000)); // replay
 assert(send(c,RIGHT,1,3000)); assert(c.haptic.mask==2);
 assert(send(c,STOP,2,3001)); assert(c.haptic.mask==0);
 assert(!send(c,FIND,3,3100)); // rate limit
 assert(send(c,FIND,4,6000));
 for(uint32_t t=6000;t<8000;t++){c.tick(t);assert(c.haptic.mask!=3);}
 assert(c.haptic.mask==0);
 c.tick(13001); assert(c.timedOut); assert(c.haptic.mask==0);
 uint8_t bad[]={1,1,8,0}; assert(!c.accept(bad,4,14000));
 assert(!c.accept(bad,3,14000));
 assert(send(c,HEARTBEAT,5,15000)); assert(!c.timedOut);
 c.permitted=false; assert(!send(c,RIGHT,6,18000)); assert(c.haptic.mask==0);
 c.permitted=true; c.connect(UINT32_MAX-100);
 assert(send(c,LEFT,255,UINT32_MAX-99)); c.tick(200); assert(c.haptic.mask==0);
 assert(send(c,HEARTBEAT,0,300)); c.tick(7301); assert(c.timedOut);
 c.disconnect(); assert(c.haptic.mask==0);
 puts("PASS: protocol, replay, rate limit, motor timing, timeout, interlock, rollover");
}
