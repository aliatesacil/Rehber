#pragma once
#include <cstdint>
#include <cstring>
#include <deque>
#include <vector>
#include <string>
#include <map>
using std::size_t;
constexpr uint8_t D0=0,D1=1,D2=2,D3=3,D6=6,D7=7,D8=8,D10=10;
constexpr int LOW=0,HIGH=1,OUTPUT=1,INPUT=0,INPUT_PULLUP=2,AR_INTERNAL_3_0=3;
constexpr int VBAT_ENABLE=14,PIN_VBAT=32,PIN_CHARGING_CURRENT=22,LED_RED=40,LED_GREEN=41,LED_BLUE=42;
inline uint32_t clockMs=0;inline bool mockUsb=false,mockLow=false;
inline int inputPins[64],outputPins[64],pinModes[64];
inline uint32_t millis(){return clockMs;}
inline void delay(uint32_t t){clockMs+=t;}
inline void pinMode(int p,int mode){pinModes[p]=mode;}
inline int digitalRead(int p){return inputPins[p];}
inline void digitalWrite(int p,int v){outputPins[p]=v;}
inline void analogReference(int){} inline void analogReadResolution(int){} inline void analogSampleTime(int){}
inline int analogRead(int p){return p==D3?(mockUsb?2048:0):(mockLow?1400:1706);}
inline void noInterrupts(){} inline void interrupts(){}
struct Watchdog {uint32_t CONFIG=0,CRV=0,RREN=0,TASKS_START=0,RR[1]{};};
inline Watchdog watchdog;inline Watchdog* NRF_WDT=&watchdog;
struct MockSerial {
 std::deque<uint8_t> rx;std::vector<uint8_t> tx;bool enabled=false;
 void begin(int){enabled=true;}void end(){enabled=false;rx.clear();}
 int available(){return int(rx.size());}int read(){auto v=rx.front();rx.pop_front();return v;}
 void write(uint8_t v){tx.push_back(v);}void print(const char* s){for(;*s;s++)write(*s);}
 void println(const char* s){print(s);write('\n');}
 void inject(const std::vector<uint8_t>& b){rx.insert(rx.end(),b.begin(),b.end());}
};
inline MockSerial Serial,Serial1;
