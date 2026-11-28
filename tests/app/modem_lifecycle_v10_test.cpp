#include "../../firmware/esp32/RehberV10/ModemLifecycle.h"
#include <array>
#include <cassert>
#include <iostream>
#include <vector>
using namespace rehber_v10;
struct Model : PowerIo,ExpanderIo,ModemUartSetup {
 std::array<uint8_t,8> e{};std::array<uint8_t,6> p{{0,0,0,4,0,0}};
 bool reset=true,en=false,connected=false,uart=false,uartFail=false,busFail=false,adcFail=false,high=true;
 uint32_t now=0;std::vector<std::pair<uint32_t,bool>> keyEvents;int powerOffCalls=0;
 bool bit(int b)const{return !reset && (e[2+b/8]&(1u<<(b%8))) && !(e[6+b/8]&(1u<<(b%8)));}
 void resetAsserted(bool x)override{reset=x;if(x){e[2]=e[3]=e[6]=e[7]=255;e[4]=e[5]=0;}}
 void converterEnable(bool x)override{en=x;}
 void modemConnect(bool x)override{connected=x;if(!x)++powerOffCalls;}
 bool writeRegister(uint8_t a,uint8_t n,uint8_t v)override{
  if(busFail)return false;
  if(a==0x75){if(!en)return false;p.at(n)=v;return true;}
  assert(a==0x74);if(reset)return false;
  bool before=bit(8);e.at(n)=v;if(before!=bit(8))keyEvents.push_back({now,bit(8)});return true;
 }
 bool readRegister(uint8_t a,uint8_t n,uint8_t &v)override{
  if(busFail)return false;
  if(a==0x75){if(!en)return false;v=p.at(n);return true;}
  assert(a==0x74);if(reset)return false;
  v=n==1?uint8_t(high?4:0):e.at(n);return true;
 }
 bool railMillivolts(Rail r,uint16_t &v)override{if(adcFail)return false;v=r==Rail::System?3800:r==Rail::BeforeSwitch?(en?3800:0):(connected?3780:0);return true;}
 bool switchPowerGood()override{return connected;}
 bool configureIdle()override{assert(!bit(7)&&!connected);uart=!uartFail;return uart;}
 void stop()override{uart=false;}
};
struct Rig {
 Model io;ModemPower power{io};ControlExpander control{io};ModemLifecycle modem{power,control,io};uint32_t t;
 explicit Rig(uint32_t start=0):t(start){control.begin(t);control.poll(t+2);control.poll(t+4);t+=5;io.now=t;assert(control.ready());}
 void tick(uint32_t dt=5){t+=dt;io.now=t;modem.poll(t);}
 void until(ModemState target,uint32_t limit=40000){for(uint32_t n=0;n<limit;n+=5){if(modem.state()==target)return;assert(modem.state()!=ModemState::Fault);tick();}assert(false);}
 void boot(){assert(modem.begin(t));until(ModemState::AtProbeAllowed);}
 void fault(ModemFault f){assert(modem.state()==ModemState::Fault&&modem.fault()==f);assert(!io.en&&!io.connected&&!io.uart&&!io.bit(7)&&!io.bit(8));}
};
int main(){int cases=0;
 {Rig r;assert(r.modem.begin(r.t));assert(!r.modem.begin(r.t));assert(!r.modem.shutdown(r.t));
  r.until(ModemState::RailSettle);uint32_t ready=r.t;r.until(ModemState::KeyOn);assert(uint32_t(r.t-ready)>=30);
  uint32_t key=r.t;assert(r.io.bit(8)&&!r.io.bit(7));r.until(ModemState::BootWait);assert(uint32_t(r.t-key)>=500&&r.io.bit(7)&&!r.io.bit(8));
  uint32_t release=r.t;r.until(ModemState::AtProbeAllowed);assert(uint32_t(r.t-release)>=10020);assert(r.modem.atProbeAllowed());
  assert(r.modem.shutdown(r.t));key=r.t;r.until(ModemState::ShutdownWait);assert(uint32_t(r.t-key)>=650&&!r.io.bit(8)&&r.io.bit(7));
  release=r.t;r.io.high=false;r.until(ModemState::Off);assert(uint32_t(r.t-release)>=2020);assert(!r.io.connected&&!r.io.en&&!r.io.uart&&!r.io.bit(7));
  assert(r.io.keyEvents.size()==4);++cases;
 }
 {Rig r;r.io.uartFail=true;assert(!r.modem.begin(r.t));r.fault(ModemFault::Uart);++cases;}
 {Rig r;r.control.stop();assert(!r.modem.begin(r.t));r.fault(ModemFault::Control);++cases;}
 {Rig r;r.io.high=false;assert(r.modem.begin(r.t));for(int i=0;i<7000&&r.modem.state()!=ModemState::Fault;i++)r.tick();r.fault(ModemFault::StartTimeout);++cases;}
 {Rig r;r.boot();assert(r.modem.shutdown(r.t));for(int i=0;i<7000&&r.modem.state()!=ModemState::Fault;i++)r.tick();r.fault(ModemFault::ShutdownTimeout);++cases;}
 {Rig r;r.boot();r.io.high=false;for(int i=0;i<10;i++)r.tick();r.fault(ModemFault::StatusLost);++cases;}
 // Stale polling, shared-control reset, bus fault, ADC failure, abort at every
 // active phase. This covers shutdown as well as the long boot wait.
 const ModemState phases[]={ModemState::RailStart,ModemState::RailSettle,ModemState::KeyOn,ModemState::BootWait,ModemState::AtProbeAllowed,ModemState::KeyOff,ModemState::ShutdownWait};
 for(auto phase:phases)for(int mode=0;mode<5;++mode){
  Rig r;assert(r.modem.begin(r.t));
  if(phase==ModemState::KeyOff||phase==ModemState::ShutdownWait){r.until(ModemState::AtProbeAllowed);assert(r.modem.shutdown(r.t));}
  r.until(phase);
  if(mode==0){r.tick(101);r.fault(ModemFault::PollLate);}
  if(mode==1){r.control.stop();r.tick();r.fault(ModemFault::Control);}
  if(mode==2){r.io.busFail=true;for(int i=0;i<12&&r.modem.state()!=ModemState::Fault;i++)r.tick();assert(r.modem.fault()==ModemFault::Control||r.modem.fault()==ModemFault::Supply);r.fault(r.modem.fault());}
  if(mode==3){r.io.adcFail=true;for(int i=0;i<40&&r.modem.state()!=ModemState::Fault;i++)r.tick();r.fault(ModemFault::Supply);assert(r.modem.supplyFault()==PowerFault::Sense);}
  if(mode==4){r.modem.abort();r.fault(ModemFault::Aborted);}
  int calls=r.io.powerOffCalls;for(int i=0;i<20;i++)r.tick();assert(r.io.powerOffCalls==calls);++cases;
 }
 {Rig r(0xfffffff0);r.boot();assert(r.modem.shutdown(r.t));r.until(ModemState::ShutdownWait);r.io.high=false;r.until(ModemState::Off);++cases;}
 // Require two low samples: a single STATUS glitch must not cut power.
 {Rig r;r.boot();assert(r.modem.shutdown(r.t));r.until(ModemState::ShutdownWait);for(int i=0;i<400;i++)r.tick();
  r.io.high=false;r.tick(20);r.io.high=true;r.tick(20);assert(r.io.connected);r.io.high=false;r.tick(20);assert(r.io.connected);r.tick(20);assert(r.modem.state()==ModemState::Off);++cases;}
 // Explicit restart after abort is supported; no automatic retry from fault.
 {Rig r;r.boot();r.modem.abort();r.fault(ModemFault::Aborted);r.boot();++cases;}
 std::cout<<cases<<" modem lifecycle scenarios PASS\n";
}
