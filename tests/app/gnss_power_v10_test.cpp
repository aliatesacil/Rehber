#include "../../firmware/esp32/RehberV10/GnssPower.h"
#include <cassert>
#include <iostream>
#include <vector>
using namespace rehber_v10;
struct Fake : GnssPowerIo {
 bool on=false,connected=false,gate=true,stuckBus=false,reset=false;
 int calls=0,failAt=-1;std::vector<int> events;
 bool fail(){return ++calls==failAt || stuckBus;}
 bool interfaceEnable(bool v) override { events.push_back(v?11:10);if(fail())return false;connected=v;return true; }
 bool receiverEnable(bool v) override {events.push_back(v?21:20);if(fail())return false;assert(!connected);on=v;return true;}
 bool switchReady(bool &v) override {if(fail())return false;v=gate;return true;}
 void emergencyReset() override {connected=false;on=false;reset=true;events.push_back(99);}
};
int cases=0;
void start(GnssPower &g,uint32_t now=0){g.begin(now);g.poll(now+1);assert(!g.interfaceReady());g.poll(now+2);g.poll(now+21);assert(!g.interfaceReady());g.poll(now+22);assert(!g.interfaceReady());g.poll(now+27);}
void fault(GnssPower &g,Fake &f,GnssPowerFault why){assert(g.state()==GnssPowerState::Fault && g.fault()==why);assert(!f.on&&!f.connected);int n=f.calls;g.poll(20000);assert(f.calls==n);++cases;}
int main(){
 {Fake f;GnssPower g(f);start(g);assert(g.interfaceReady()&&f.on&&f.connected);assert((f.events==std::vector<int>{10,20,21,11}));g.stop();assert(!f.on&&!f.connected&&g.state()==GnssPowerState::Off);++cases;}
 // Every command/read through initial ready, including transient write failure.
 for(int n=1;n<=6;++n){Fake f;f.failAt=n;GnssPower g(f);start(g);fault(g,f,GnssPowerFault::Bus);assert(f.reset);f.failAt=-1;start(g,100);assert(g.interfaceReady());++cases;}
 {Fake f;f.gate=false;GnssPower g(f);start(g);g.poll(201);assert(!g.interfaceReady());g.poll(202);fault(g,f,GnssPowerFault::StartTimeout);}
 {Fake f;GnssPower g(f);g.begin(0);g.poll(2);g.poll(22);f.gate=false;g.poll(27);f.gate=true;g.poll(32);assert(!g.interfaceReady());g.poll(37);assert(g.interfaceReady());++cases;}
 {Fake f;GnssPower g(f);start(g);f.gate=false;g.poll(76);assert(g.interfaceReady());g.poll(77);fault(g,f,GnssPowerFault::GateLost);}
 {Fake f;GnssPower g(f);start(g);f.stuckBus=true;g.poll(77);fault(g,f,GnssPowerFault::Bus);assert(f.reset);}
 for(int n=1;n<=2;++n){Fake f;GnssPower g(f);start(g);f.failAt=f.calls+n;g.stop();fault(g,f,GnssPowerFault::Bus);assert(f.reset);}
 {Fake f;GnssPower g(f);start(g,0xfffffff0);assert(g.interfaceReady());f.gate=false;g.poll(uint32_t(0xfffffff0u+77u));fault(g,f,GnssPowerFault::GateLost);}
 {Fake f;GnssPower g(f);start(g);start(g,500);assert(g.interfaceReady());++cases;}
 // Real adapter uses expander bits5/11/15, not MCU GPIO numbers.
 struct Bus : ExpanderIo {
  uint8_t r[8]={};bool reset=true;bool bad=false;
  void resetAsserted(bool v) override{reset=v;if(v){r[2]=r[3]=r[6]=r[7]=255;r[4]=r[5]=0;}}
  bool writeRegister(uint8_t a,uint8_t n,uint8_t v)override{assert(a==0x74);if(bad)return false;r[n]=v;return true;}
  bool readRegister(uint8_t a,uint8_t n,uint8_t &v)override{assert(a==0x74);if(bad)return false;v=r[n];return true;}
 } bus;
 ControlExpander exp(bus);exp.begin(0);exp.poll(2);exp.poll(4);assert(exp.ready());
 ExpanderGnssIo io(exp);GnssPower g(io);bus.r[1]=0x80;start(g,10);
 assert(g.interfaceReady()&&(bus.r[2]&0x20)&&(bus.r[3]&0x08));++cases;
 bus.bad=true;g.poll(87);assert(bus.reset&&!g.interfaceReady()&&g.fault()==GnssPowerFault::Bus);++cases;
 std::cout<<cases<<" GNSS sequencing scenarios PASS\n";
}
