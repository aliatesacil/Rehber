#pragma once
#include <Arduino.h>
#include <cstring>
#include <string>
#include <algorithm>
#include "NrfModelProbe.h"
#include "NrfFake.h"
#include "NrfPositionWire.h"
#define ARDUINO_USB_CDC_ON_BOOT 1
#define ARDUINO_USB_MODE 1
inline int Wire=0;
inline void delay(unsigned ms){ticks+=ms;}
struct UsbMock {
 std::string input,output;int room=1000;
 void begin(int){}
 explicit operator bool()const{return true;}
 int available()const{return int(input.size());}
 int availableForWrite()const{return room;}
 int read(){if(input.empty())return -1;int c=(uint8_t)input[0];input.erase(0,1);return c;}
 size_t write(const uint8_t*p,size_t n){output.append(reinterpret_cast<const char*>(p),n);return n;}
};
inline UsbMock Serial;
inline bool psramFound(){return true;}
struct FakeEsp {size_t getPsramSize(){return 2*1024*1024;}};
inline FakeEsp ESP;
namespace rehber_v11 {
struct Esp32NrfBoard:Fake, NrfSerialIo {
 bool output(uint8_t p,bool v)override{now=ticks;return Fake::output(p,v);}
 bool writeRegister(uint8_t a,uint8_t r,uint8_t v)override{now=ticks;return Fake::writeRegister(a,r,v);}
 bool readRegister(uint8_t a,uint8_t r,uint8_t& v)override{now=ticks;return Fake::readRegister(a,r,v);}
 bool millivolts(NrfRail r,uint16_t& v)override{now=ticks;return Fake::millivolts(r,v);}
 bool uartLow()override{now=ticks;return Fake::uartLow();}
 bool uartBegin()override{now=ticks;return Fake::uartBegin();}
 explicit Esp32NrfBoard(int&){latency=0;}
 bool readHigh=true,stopHigh=true,inputOk=true,corrupt=false;std::string tx,rx;unsigned uartCommands=0;int32_t latitude=410000000;
 bool begin(){return true;}
 bool input(uint8_t p,bool &high)override{now=ticks;if(p==47)return Fake::input(p,high);high=p==9?readHigh:stopHigh;return inputOk;}
 uint32_t nowMs()const override{return millis();}
 bool clearRx()override{rx.clear();return true;}
 int receive(uint8_t*p,size_t n)override{n=std::min(n,rx.size());memcpy(p,rx.data(),n);rx.erase(0,n);return int(n);}
 int transmit(const uint8_t*p,size_t n)override{
  tx.append(reinterpret_cast<const char*>(p),n);
  if(!tx.empty()&&tx.back()=='\r'){
   ++uartCommands;tx.pop_back();
   if(tx=="AT+CGMM")rx="nRF9151-LACA\r\nOK\r\n";
   else {uint32_t id;unsigned action;if(!np_request(tx.c_str(),&id,&action))return -1;
    np_frame f{};f.request=id;f.state=action==0?NP_OFF:NP_FIX;
    if(f.state==NP_FIX){f.sequence=millis()/1000+1;f.uptime_ms=millis()-millis()%1000;f.age_ms=millis()%1000;
     f.lat_e7=latitude;f.lon_e7=290000000;f.accuracy_mm=1000;f.satellites=6;f.motion_valid=1;
     f.speed_mm_s=1000;f.speed_accuracy_mm_s=100;f.course_accuracy_e5=100000;}
    char line[256];if(np_encode(line,sizeof(line),&f)<0)return -1;
    if(corrupt)line[10]^=1;
    rx=std::string(line)+"\r\nOK\r\n";
   }
   tx.clear();
  }
  return int(n);
 }
};
}
