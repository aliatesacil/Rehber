#pragma once
#include <stdint.h>
#include <stddef.h>
namespace rehber {
// Pure state machine, independent of Arduino. A stale/invalid reply cannot complete a new request.
class CameraSession {
public:
 bool active=false, sent=false; uint8_t seq=0,error=0; uint32_t since=0;
 bool start(uint32_t now,bool permitted){if(active||!permitted)return false;active=true;sent=false;error=0;seq++;since=now;return true;}
 void cancel(){active=false;sent=false;error=0;}
 static uint8_t crc(const uint8_t* b,size_t n){uint8_t c=0xa5;while(n--)c^=*b++;return c;}
 void command(uint8_t* b){b[0]=3;b[1]=1;b[2]=seq;b[3]=crc(b,3);}
 // 0=keep waiting, 1=send READ, 2=completed, 3=failed.
 uint8_t tick(uint32_t now,const uint8_t* b=nullptr,size_t size=0){
  if(!active)return 0;
  if(uint32_t(now-since)>(sent?180000u:10000u)){active=false;error=sent?11:10;return 3;}
  if(size!=5||!b||b[0]!=3||b[4]!=crc(b,4))return 0;
  if(!sent && b[2]==1)return 1;
  if(b[1]!=seq)return 0;
  if(b[2]==2){sent=true;return 0;}
  if(!sent)return 0;
  if(b[2]==3){active=false;return 2;}
  if(b[2]==4){active=false;error=b[3]?b[3]:12;return 3;}
  return 0;
 }
};
}
