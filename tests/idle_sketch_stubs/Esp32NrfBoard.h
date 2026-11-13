#pragma once
#include <Arduino.h>
#include <esp32-hal-cpu.h>
#include <cstring>
#include <string>
#include <algorithm>
#include "NrfModelProbe.h"
#include "NrfFake.h"
#include "NrfPositionWire.h"
#include "NrfCellWire.h"
#include "bootloader_random.h"
extern "C" {
#include "../../firmware/nordic/RehberNrf91Cell/src/cell.h"
void mock_reset();void mock_advance(unsigned);uint32_t mock_time();
void mock_http(const uint8_t*,size_t,size_t,unsigned);size_t mock_sent_size();const uint8_t* mock_sent_data();
void mock_fail_close();int mock_closed();
}
#define ARDUINO_USB_CDC_ON_BOOT 1
#define ARDUINO_USB_MODE 1
inline int Wire=0;
inline void(*idleDelayHook)(unsigned)=nullptr;
inline void delay(unsigned ms){ticks+=ms;if(idleDelayHook)idleDelayHook(ms);}
struct UsbMock {
 std::string input,output;int room=1000;bool connected=true,plugged=false;
 void begin(int){}
 explicit operator bool()const{return connected;}
 bool isPlugged()const{return plugged;}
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
 bool uartBegin()override{now=ticks;binary=false;tx.clear();rx.clear();serverPrepared=false;mock_reset();backendAt=ticks;return Fake::uartBegin();}
 explicit Esp32NrfBoard(int&){latency=0;}
 bool binary=false,serverPrepared=false,noUtc=false,badResponseId=false,badHttp=false,failClose=false;uint16_t remoteFailure=0;unsigned cellCommands=0,sends=0,opens=0,backendAt=0;std::string server;
 bool readHigh=true,stopHigh=true,inputOk=true,corrupt=false;std::string tx,rx;unsigned uartCommands=0;int32_t latitude=410000000;
 bool begin(){assert(entropyEnables==1&&entropyDisables==1&&!entropyEnabled);return true;}
 bool input(uint8_t p,bool &high)override{now=ticks;if(p==47)return Fake::input(p,high);high=p==9?readHigh:stopHigh;return inputOk;}
 uint32_t nowMs()const override{return millis();}
 bool clearRx()override{rx.clear();return true;}
 int receive(uint8_t*p,size_t n)override{n=std::min(n,rx.size());memcpy(p,rx.data(),n);rx.erase(0,n);return int(n);}
 int transmit(const uint8_t*p,size_t n)override{
  assert(cpuMockMHz==240);assert(uart); // No UART operation after power.stop() isolated the host.
  for(size_t i=0;i<n;i++){
   if(!binary&&p[i]==0&&tx.empty()){binary=true;continue;}
   if(binary){
    if(p[i]){tx+=char(p[i]);continue;}if(tx.empty())continue;
    rc_frame request{},response{};assert(rc_unpack((const uint8_t*)tx.data(),tx.size(),&request));tx.clear();cellCommands++;
    mock_advance(ticks-backendAt);backendAt=ticks;
    if(request.op==RC_OPEN)opens++;
    if(request.op==RC_SEND)sends++;
    if(request.op==RC_RECV&&!serverPrepared){
      const std::string sent((const char*)mock_sent_data(),mock_sent_size());size_t start=sent.find("X-Request-Id: ");assert(start!=std::string::npos);std::string id=sent.substr(start+14,32);
      if(badResponseId)id=std::string(32,'0');
      server=std::string("HTTP/1.1 ")+(badHttp?"503 Unavailable":"200 OK")+"\r\nContent-Length: 288\r\nContent-Type: audio/mpeg\r\nX-Audio-Format: mp3_16000_mono\r\nX-Request-Id: "+id+"\r\n\r\n";
      std::string body(288,0);for(unsigned j:{0u,144u}){body[j]=char(255);body[j+1]=char(0xf3);body[j+2]=0x48;body[j+3]=char(0xc4);}server+=body;
      mock_http((const uint8_t*)server.data(),server.size(),768,0);serverPrepared=true;
    }
    if(request.op==RC_ABORT)cell_cancel();
    if(request.op==RC_CLOSE&&failClose)mock_fail_close();
    if(request.op==RC_OPEN&&remoteFailure){response=request;response.length=0;response.status=remoteFailure;}
    else cell_execute(&request,&response);
    uint8_t bytes[RC_ENCODED];size_t length=rc_pack(&response,bytes,sizeof(bytes));assert(length);rx.append((const char*)bytes,length);continue;
   }
   tx+=char(p[i]);if(p[i]!='\r')continue;
   ++uartCommands;tx.pop_back();
   if(tx=="AT+CGMM")rx="nRF9151-LACA\r\nOK\r\n";
   else{uint32_t id;unsigned action;if(!np_request(tx.c_str(),&id,&action))return -1;
    np_frame f{};f.request=id;f.state=action==0?NP_OFF:NP_FIX;
    if(f.state==NP_FIX){f.sequence=millis()/1000+1;f.uptime_ms=millis()-millis()%1000;f.age_ms=millis()%1000;
     f.lat_e7=latitude;f.lon_e7=290000000;f.accuracy_mm=1000;f.satellites=6;f.motion_valid=1;
     f.speed_mm_s=1000;f.speed_accuracy_mm_s=100;f.course_accuracy_e5=100000;
     f.utc_ms=noUtc?0:1791300000000ULL+f.uptime_ms;}
    char line[256];if(np_encode(line,sizeof(line),&f)<0)return -1;if(corrupt)line[10]^=1;
    rx=std::string(line)+"\r\nOK\r\n";
   }
   tx.clear();
  }
  return int(n);
 }
};
}
