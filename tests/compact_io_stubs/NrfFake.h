// Extracted board model from frozen nrf_board_controller_test.cpp; validator checks equivalence.
#include "NrfSystemController.h"
#include "NrfModelProbe.h"
#include <array>
#include <cassert>
#include <deque>
#include <iostream>
#include <string>
#include <vector>
using namespace rehber_v11;
struct Fake:NrfBoardHal {
  uint32_t now=0,requestAt=0,offAt=0;int calls=0,failAt=-1,cuts=0,uartStarts=0;
  bool levels[64]={},uart=false,forcedPg=false,lowVoltage=false,badStatus=false,stuckMain=false;
  uint8_t reg[2][0x50]={};uint32_t latency=1;bool ignoreWrite=false;
  std::vector<std::string> events;
  Fake(){resetRegs();reg[1][3]=4;}
  uint32_t nowMs()const override{return now;}
  bool result(){now+=latency;return ++calls!=failAt;}
  void resetRegs(){for(auto& v:reg[0])v=0;reg[0][2]=reg[0][3]=reg[0][6]=reg[0][7]=255;for(int r:{0x40,0x41,0x42,0x43,0x48,0x49,0x4a,0x4b})reg[0][r]=255;}
  bool request()const{return levels[48]&&!(reg[0][6]&(1u<<5))&&(reg[0][2]&(1u<<5));}
  bool pg()const{return forcedPg||(levels[42]&&levels[41]&&(request()?uint32_t(now-requestAt)>=20:uint32_t(now-offAt)<2));}
  bool output(uint8_t pin,bool high)override{
    const bool wasRequest=request();
    if(pin==42&&!high) {
      assert(!pg()&&!request()&&!uart&&!(reg[0][2]&0x80)&&!(reg[0][3]&0x08));++cuts;
    }
    levels[pin]=high;if(pin==48&&!high)resetRegs();
    if(wasRequest&&!request())offAt=now;
    events.push_back("pin"+std::to_string(pin)+"="+(high?"1":"0"));return result();
  }
  bool input(uint8_t pin,bool& high)override{assert(pin==47);high=levels[42]&&levels[41];return result();}
  bool writeRegister(uint8_t address,uint8_t r,uint8_t v)override{
    assert(((address==0x20&&r<0x50)||(address==0x75&&r<8)));const bool before=request();
    if(!ignoreWrite)reg[address==0x20?0:1][r]=v;
    if(before!=request()){if(request())requestAt=now;else offAt=now;}
    return result(); // The write may take effect even if acknowledgement fails.
  }
  bool readRegister(uint8_t a,uint8_t r,uint8_t& v)override{
    assert(((a==0x20&&r<0x50)||(a==0x75&&r<8)));v=reg[a==0x20?0:1][r];
    if(a==0x20&&r==1)v=pg()?0x80:0;
    if(a==0x75&&r==2)v=badStatus?2:0;
    return result();
  }
  bool millivolts(NrfRail rail,uint16_t& mv)override{
    const bool buck=levels[41]&&reg[1][1]==0x20&&reg[1][4]==0x50&&reg[1][5]==0x50;
    mv=rail==NrfRail::System?3900:rail==NrfRail::BeforeSwitch?(buck?3800:0):((buck&&levels[42])||stuckMain?3800:0);
    if(lowVoltage&&rail==NrfRail::Main&&mv)mv=3200;
    return result();
  }
  bool uartLow()override{uart=false;return result();}
  bool uartBegin()override{assert(pg()&&!(reg[0][2]&0x80)&&!(reg[0][3]&0x08));uart=true;++uartStarts;return result();}
};
void advance(Fake& f,NrfSystemController& c,unsigned ticks=1){while(ticks--){++f.now;c.poll();}}
void off(Fake& f,NrfSystemController& c){assert(c.begin());advance(f,c,80);assert(c.state()==NrfBoardState::Off);}
void ready(Fake& f,NrfSystemController& c){off(f,c);assert(c.start());advance(f,c,160);assert(c.ready());}

