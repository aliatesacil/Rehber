#pragma once
#include <Arduino.h>
// Seeed nRF core 1.1.13 Wire waits indefinitely on stuck clock. This small master
// bounds every SCL release to 2ms; STOP and the main scheduler retain control.
class BoundedI2C {
 uint8_t sda,scl;
 void low(uint8_t p){digitalWrite(p,LOW);pinMode(p,OUTPUT);}
 void release(uint8_t p){pinMode(p,INPUT);}
 bool highClock(){release(scl);uint32_t t=micros();while(!digitalRead(scl)){if(uint32_t(micros()-t)>2000)return false;}delayMicroseconds(4);return true;}
 bool writeBit(bool one){if(one)release(sda);else low(sda);delayMicroseconds(4);if(!highClock())return false;low(scl);return true;}
 bool start(){release(sda);if(!highClock()||!digitalRead(sda))return false;low(sda);delayMicroseconds(4);low(scl);return true;}
 void stop(){low(sda);delayMicroseconds(4);highClock();release(sda);delayMicroseconds(4);release(scl);}
 bool put(uint8_t b){for(int i=7;i>=0;i--)if(!writeBit(b&(1<<i)))return false;release(sda);delayMicroseconds(4);if(!highClock())return false;bool ack=!digitalRead(sda);low(scl);return ack;}
 bool get(uint8_t& b,bool last){b=0;release(sda);for(int i=0;i<8;i++){delayMicroseconds(4);if(!highClock())return false;b=(b<<1)|(digitalRead(sda)?1:0);low(scl);}return writeBit(last);}
public:
 BoundedI2C(uint8_t a,uint8_t c):sda(a),scl(c){}
 void begin(){release(sda);release(scl);}
 bool transfer(uint8_t addr,const uint8_t* tx,size_t nt,uint8_t* rx,size_t nr){
  bool ok=start();
  if(ok&&nt){ok=put(addr<<1);for(size_t i=0;i<nt&&ok;i++)ok=put(tx[i]);}
  if(ok&&nr){if(nt)ok=start();if(ok)ok=put((addr<<1)|1);for(size_t i=0;i<nr&&ok;i++)ok=get(rx[i],i+1==nr);}
  stop();return ok;
 }
};
