#include "../../firmware/esp32/RehberV11CompactTarget/NrfBoardController.h"
#include "../../firmware/esp32/RehberV11CompactTarget/NrfModelProbe.h"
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
    if(address==0x20&&(r==6||r==7)) {
      assert(reg[0][2]==8&&reg[0][3]==0&&reg[0][4]==0&&reg[0][5]==0);
      for(int x:{0x40,0x41,0x42,0x43,0x48,0x49,0x4a,0x4b})assert(reg[0][x]==255);
      for(int x:{0x44,0x45,0x46,0x47,0x4f})assert(reg[0][x]==0);
    }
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
void advance(Fake& f,NrfBoardController& c,unsigned ticks=1){while(ticks--){++f.now;c.poll();}}
void off(Fake& f,NrfBoardController& c){assert(c.begin());advance(f,c,80);assert(c.state()==NrfBoardState::Off);}
void ready(Fake& f,NrfBoardController& c){off(f,c);assert(c.start());advance(f,c,160);assert(c.ready());}

struct SerialFake:NrfSerialIo {
  uint32_t now=0;std::deque<uint8_t> rx;std::string tx;int limit=96;bool bad=false;
  uint32_t nowMs()const override{return now;}
  bool clearRx()override{rx.clear();return !bad;}
  int transmit(const uint8_t* p,size_t n)override{if(bad)return -1;n=std::min(n,size_t(limit));tx.append((const char*)p,n);return int(n);}
  int receive(uint8_t* p,size_t n)override{if(bad)return -1;const size_t size=std::min(n,rx.size());for(size_t i=0;i<size;++i){p[i]=rx.front();rx.pop_front();}return int(size);}
  void feed(const std::string& s){for(char c:s)rx.push_back(uint8_t(c));}
};
int main(){int cases=0;
  const std::array<int,13> agile={0x40,0x41,0x42,0x43,0x44,0x45,0x46,0x47,0x48,0x49,0x4a,0x4b,0x4f};
  // Every static Agile bit must cause fault hold before a command/input succeeds.
  for(int reg:agile)for(int bit=0;bit<8;bit++) {
    Fake f;NrfExpander e(f);assert(e.reset(true)&&e.reset(false)&&e.configure());
    f.reg[0][reg]^=uint8_t(1u<<bit);assert(!e.set(5,true)&&!e.ready()&&!f.levels[48]);++cases;
    Fake g;NrfExpander q(g);assert(q.reset(true)&&q.reset(false));
    g.reg[0][reg]^=uint8_t(1u<<bit);assert(!q.configure()&&!q.ready()&&!g.levels[48]);++cases;
  }
  // Dynamic IRQ status is not a static configuration register.
  {Fake f;NrfExpander e(f);assert(e.reset(true)&&e.reset(false)&&e.configure());
    f.reg[0][0x4c]=255;f.reg[0][0x4d]=255;uint16_t in=0;assert(e.inputs(in)&&e.set(5,false));++cases;
  }
  for(uint32_t start:{0u,UINT32_MAX-40u}) {
    Fake f;f.now=start;NrfBoardController c(f);ready(f,c);
    assert(f.uart&&f.uartStarts==1&&f.reg[0][6]==0&&f.reg[0][7]==0xb0);
    assert(!(f.reg[0][3]&0x45));assert(f.reg[1][4]==0x50&&f.reg[1][5]==0x50);
    const int cuts=f.cuts;assert(c.stop());assert(f.cuts==cuts);c.poll();assert(f.cuts==cuts);
    advance(f,c,20);assert(c.state()==NrfBoardState::Off&&!f.levels[42]&&!f.levels[41]);
    assert(c.start());advance(f,c,160);assert(c.ready());++cases;
  }
  for(int stopAt=0;stopAt<160;++stopAt) {
    Fake f;NrfBoardController c(f);off(f,c);assert(c.start());advance(f,c,stopAt);
    assert(c.stop());advance(f,c,60);assert(c.state()==NrfBoardState::Off);++cases;
  }
  // Fault injection covers every actual HAL operation in one full cycle,
  // including errors after writes take effect and faults during isolation.
  Fake baseline;NrfBoardController reference(baseline);ready(baseline,reference);reference.stop();advance(baseline,reference,60);
  const int callCount=baseline.calls;
  for(int failure=1;failure<=callCount;++failure) {
    Fake f;f.failAt=failure;NrfBoardController c(f);c.begin();advance(f,c,80);
    if(c.state()==NrfBoardState::Off){c.start();}advance(f,c,160);
    if(c.ready()){c.stop();}advance(f,c,60);
    if(f.calls>=failure){assert(!c.ready());assert(c.fault()!=NrfBoardFault::None);assert(!c.start());}
    ++cases;
  }
  {Fake f;NrfBoardController c(f);ready(f,c);const int cuts=f.cuts;f.forcedPg=true;c.stop();advance(f,c,160);
   assert(c.state()==NrfBoardState::Held&&f.cuts==cuts&&f.levels[42]);++cases;}
  {Fake f;NrfBoardController c(f);ready(f,c);const int cuts=f.cuts;f.failAt=f.calls+1;c.stop();
   assert(c.state()==NrfBoardState::Held&&f.cuts==cuts);++cases;}
  {Fake f;NrfBoardController c(f);ready(f,c);f.lowVoltage=true;advance(f,c,80);assert(c.state()==NrfBoardState::Fault);++cases;}
  {Fake f;NrfBoardController c(f);ready(f,c);f.badStatus=true;advance(f,c,80);assert(c.state()==NrfBoardState::Fault);++cases;}
  {Fake f;NrfBoardController c(f);ready(f,c);f.now+=251;c.poll();advance(f,c,80);assert(c.fault()==NrfBoardFault::ServiceGap&&!c.ready());++cases;}
  {Fake f;NrfBoardController c(f);off(f,c);f.ignoreWrite=true;assert(c.start());advance(f,c,80);assert(c.state()==NrfBoardState::Fault||c.state()==NrfBoardState::Held);++cases;}
  {Fake f;NrfBoardController c(f);ready(f,c);f.stuckMain=true;c.stop();advance(f,c,600);assert(c.state()==NrfBoardState::Held&&c.fault()==NrfBoardFault::DischargeTimeout);++cases;}
  {Fake f;NrfBoardController c(f);ready(f,c);f.latency=4;advance(f,c,80);assert(!c.ready());++cases;}
  {Fake f;NrfBoardController c(f);ready(f,c);f.reg[0][7]^=0x40;advance(f,c,80);assert(c.state()==NrfBoardState::Held&&!f.levels[48]);++cases;}
  for(int bit:{8,10,14}) {Fake f;NrfExpander e(f);assert(e.reset(true));assert(e.reset(false));assert(e.configure());assert(!e.set(bit,true));assert(e.set(bit,false));++cases;}
  {Fake f;NrfBoardController c(f);off(f,c);assert(c.start(NrfStartMode::Programming));advance(f,c,200);
   assert(c.programming()&&!c.ready()&&!f.uart&&!f.uartStarts&&!(f.reg[0][2]&0x80)&&!(f.reg[0][3]&8));
   advance(f,c,600);assert(c.programming());assert(c.stop());advance(f,c,60);assert(c.state()==NrfBoardState::Off);++cases;}
  {Fake f;NrfBoardController c(f);off(f,c);assert(c.start(NrfStartMode::Programming));advance(f,c,200);f.lowVoltage=true;
   advance(f,c,80);assert(c.state()==NrfBoardState::Fault&&!f.uartStarts);++cases;}
  for(int chunk=1;chunk<=8;++chunk){SerialFake f;f.limit=chunk;NrfModelProbe p(f);assert(p.begin());
    for(int i=0;i<10;++i){p.poll();}assert(f.tx=="AT+CGMM\r");
    for(char c:std::string("\r\nAT+CGMM\r\nnRF9151-LACA\r\nOK\r\n")){f.feed(std::string(1,c));p.poll();}
    assert(p.state()==NrfProbeState::Matched);p.cancel();assert(p.state()==NrfProbeState::Idle);++cases;}
  for(const std::string& reply:std::vector<std::string>{"\r\nOK\r\n","nRF9160-SICA\r\nOK\r\n","ERROR\r\n","+CME ERROR: 1\r\n","INIT ERROR\r\n",std::string(100,'x')}) {
    SerialFake f;NrfModelProbe p(f);assert(p.begin());p.poll();f.feed(reply);p.poll();assert(p.state()==NrfProbeState::Failed);++cases;
  }
  {SerialFake f;f.now=UINT32_MAX-100;f.limit=0;NrfModelProbe p(f);assert(p.begin());p.poll();f.now+=5000;p.poll();assert(p.state()==NrfProbeState::Failed);++cases;}
  {SerialFake f;NrfModelProbe p(f);assert(p.begin());f.bad=true;p.poll();assert(p.state()==NrfProbeState::Failed);++cases;}
  std::cout<<cases<<" nRF board/probe scenarios PASS; "<<callCount<<" operation-failure positions; nonzero I/O latency; no physical validation\n";
}
