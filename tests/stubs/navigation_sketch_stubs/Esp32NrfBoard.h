#pragma once
#include <Arduino.h>
#include <cstring>
#include <string>
#include <algorithm>
#include "NrfModelProbe.h"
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
namespace rehber_v11 {
struct Esp32NrfBoard: NrfSerialIo {
 explicit Esp32NrfBoard(int&){}
 bool readHigh=true,stopHigh=true,inputOk=true,corrupt=false;std::string tx,rx;unsigned uartCommands=0;int32_t latitude=410000000;
 bool begin(){return true;}
 bool input(uint8_t p,bool &high){high=p==9?readHigh:stopHigh;return inputOk;}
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
enum class NrfBoardState {Uninitialized,Off,Ready,Programming,Fault,Held};
enum class NrfStartMode {Serial,Programming};
struct NrfBoardController {
 explicit NrfBoardController(Esp32NrfBoard&){}
 NrfBoardState value=NrfBoardState::Uninitialized;unsigned starts=0,stops=0;
 bool begin(){if(value!=NrfBoardState::Uninitialized&&value!=NrfBoardState::Fault&&value!=NrfBoardState::Held)return false;value=NrfBoardState::Off;return true;}
 void poll(){}
 bool start(NrfStartMode m){if(value!=NrfBoardState::Off)return false;++starts;value=m==NrfStartMode::Serial?NrfBoardState::Ready:NrfBoardState::Programming;return true;}
 bool stop(){++stops;value=NrfBoardState::Off;return true;}
 NrfBoardState state()const{return value;}
 unsigned fault()const{return 0;}
 bool ready()const{return value==NrfBoardState::Ready;}
 bool programming()const{return value==NrfBoardState::Programming;}
};
}
