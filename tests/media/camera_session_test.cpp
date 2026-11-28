#include <cassert>
#include <cstdio>
#include "../../firmware/nrf52/RehberBileklikV03/CameraSession.h"
using rehber::CameraSession;
int main(){
 CameraSession c;assert(!c.start(0,false));assert(!c.active);assert(c.start(10,true));assert(!c.start(20,true));
 uint8_t b[]={3,0,1,0,0};b[4]=c.crc(b,4);assert(c.tick(30,b,5)==1);
 uint8_t cmd[4];c.command(cmd);assert(cmd[0]==3&&cmd[1]==1&&cmd[2]==c.seq&&cmd[3]==c.crc(cmd,3));
 c.sent=true;b[1]=c.seq;b[2]=3;b[4]=c.crc(b,4);b[4]^=1;assert(c.tick(40,b,5)==0&&c.active);
 b[4]^=1;b[1]++;b[4]=c.crc(b,4);assert(c.tick(50,b,5)==0&&c.active);
 b[1]=c.seq;b[4]=c.crc(b,4);assert(c.tick(60,b,5)==2&&!c.active);
 assert(c.start(100,true));assert(c.tick(120,b,5)==0&&c.active); // prior result cannot finish a new capture
 c.cancel();assert(!c.active&&c.tick(130,b,5)==0);
 assert(c.start(200,true));assert(c.tick(10201)==3&&c.error==10&&!c.active);
 assert(c.start(UINT32_MAX-100,true));c.sent=true;assert(c.tick(200)==0);assert(c.tick(180001)==3&&c.error==11);
 assert(c.start(100,true));b[1]=c.seq;b[2]=2;b[4]=c.crc(b,4);assert(c.tick(150,b,5)==0&&c.sent);
 b[2]=4;b[3]=6;b[4]=c.crc(b,4);assert(c.tick(200,b,5)==3&&c.error==6&&!c.active);
 puts("PASS camera session: command, CRC, stale reply, cancellation, boot/read timeout, timer wrap, failure");
}
