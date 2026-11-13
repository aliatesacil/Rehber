#pragma once
#include <cstdint>
#include <cstddef>
using std::size_t;
constexpr int LOW=0,HIGH=1,OUTPUT=1,INPUT=0;
inline uint32_t ticks=0;
inline int modes[16]={},levels[16]={};
inline bool clockHeld=false,dataHeld=false;
inline uint32_t micros(){return ticks++;}
inline void delayMicroseconds(uint32_t t){ticks+=t;}
inline void digitalWrite(int p,int v){levels[p]=v;}
inline void pinMode(int p,int mode){modes[p]=mode;}
inline int digitalRead(int p){return (p==5&&clockHeld)||(p==4&&dataHeld)?LOW:HIGH;}
