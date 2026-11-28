#include "../../firmware/esp32/RehberV10/ModemPower.h"
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <string>
#include <vector>
using namespace rehber_v10;

struct Model : PowerIo {
  std::array<uint8_t,6> regs{{0,0,0,4,0x3c,0x42}};
  bool en=false, connected=false, adcFail=false, pg=true, holdStatus=false;
  int busOps=0, failOp=-1, corruptReadReg=-1, preOverride=-1, postOverride=-1;
  int sys=3800, connects=0, preReads=0;
  uint8_t status=0;
  std::vector<std::string> trace;
  void converterEnable(bool on) override { en=on; trace.push_back(on?"EN1":"EN0"); }
  void modemConnect(bool on) override {
    connected=on; trace.push_back(on?"LOAD1":"LOAD0");
    if (on) {
      ++connects;
      assert(en && regs[1]==0x20 && regs[4]==0x50 && regs[5]==0x50);
      assert(preReads>=2); // No load connection based only on register readback.
    }
  }
  bool bus(uint8_t a) { assert(a==0x75); ++busOps; return en && busOps!=failOp; }
  bool writeRegister(uint8_t a,uint8_t r,uint8_t v) override {
    trace.push_back("W"+std::to_string(r)+":"+std::to_string(v));
    if (!bus(a)) return false;
    assert(r==1 || r==4 || r==5);
    if (r==4 || r==5) assert((regs[1]&0x20)==0 && !connected);
    regs[r]=v; return true;
  }
  bool readRegister(uint8_t a,uint8_t r,uint8_t &v) override {
    trace.push_back("R"+std::to_string(r));
    if (!bus(a)) return false;
    if (r==2) { v=status; if(!holdStatus) status=0; }
    else v=regs.at(r);
    if(r==corruptReadReg) v^=1;
    return true;
  }
  int pre() const {
    if(preOverride>=0) return preOverride;
    if(!en || !(regs[1]&0x20)) return 0;
    return ((regs[1]&0x40)?2025:1800)+25*(regs[4]&0x7f);
  }
  bool railMillivolts(Rail r,uint16_t &v) override {
    if(adcFail) return false;
    if(r==Rail::System) v=static_cast<uint16_t>(sys);
    if(r==Rail::BeforeSwitch) {v=static_cast<uint16_t>(pre());++preReads;}
    if(r==Rail::Modem) v=static_cast<uint16_t>(postOverride>=0?postOverride:connected?pre()-20:0);
    return true;
  }
  bool switchPowerGood() override { return pg; }
};

uint32_t run(ModemPower &p,uint32_t start) {
  for(uint32_t step=0;step<=300;++step) {
    p.poll(start+step);
    if(p.ready() || p.state()==PowerState::Fault) return start+step;
  }
  assert(false && "bounded startup must terminate");return 0;
}
void off(const Model &m,const ModemPower &p,PowerFault f) {
  assert(!m.en && !m.connected && !p.ready() && p.state()==PowerState::Fault && p.fault()==f);
  assert(m.trace.size()>=2 && m.trace[m.trace.size()-2]=="LOAD0" && m.trace.back()=="EN0");
}

int main() {
  int cases=0, startupOps=0;
  {
    Model m;ModemPower p(m);p.begin(0);uint32_t at=run(p,0);
    assert(p.ready() && m.connected && m.connects==1 && at>=54);
    startupOps=m.busOps;
    p.stop();assert(p.state()==PowerState::Off && !m.en && !m.connected);
    ++cases;
  }
  {
    // Warm MCU reset: EN-low does NOT erase I2C registers. Previous voltage may
    // be wrong; independent switch must remain open throughout reconfiguration.
    Model m;m.regs[1]=0x60;m.regs[4]=0x7f;m.regs[5]=0x7f;m.en=true;m.connected=true;
    ModemPower p(m);p.begin(0);assert(!m.connected && !m.en);
    assert(m.regs[1]==0x60);run(p,0);assert(p.ready() && m.pre()==3800);
    ++cases;
  }
  {
    Model m;ModemPower p(m);p.begin(0xfffffff0u);run(p,0xfffffff0u);assert(p.ready());++cases;
  }
  for(int failing=1;failing<=startupOps;++failing) {
    Model m;m.failOp=failing;ModemPower p(m);p.begin(0);uint32_t at=run(p,0);
    off(m,p,PowerFault::Bus);
    int ops=m.busOps; p.poll(at+1000);assert(m.busOps==ops); // fault is latched
    ++cases;
  }
  for(int reg : {1,4,5}) {
    Model m;m.corruptReadReg=reg;ModemPower p(m);p.begin(0);run(p,0);
    off(m,p,PowerFault::RegisterMismatch);assert(m.connects==0);++cases;
  }
  {
    Model m;m.regs[3]=0;ModemPower p(m);p.begin(0);run(p,0);
    off(m,p,PowerFault::ChipIdentity);++cases;
  }
  {
    Model m;m.status=1;ModemPower p(m);p.begin(0);run(p,0);assert(p.ready());++cases;
  }
  {
    Model m;m.status=1;m.holdStatus=true;ModemPower p(m);p.begin(0);run(p,0);
    off(m,p,PowerFault::StartupTimeout);assert(m.connects==0);++cases;
  }
  {
    Model m;m.status=2;ModemPower p(m);p.begin(0);run(p,0);
    off(m,p,PowerFault::Thermal);assert(m.connects==0);++cases;
  }
  {
    Model m;m.sys=3299;ModemPower p(m);p.begin(0);run(p,0);
    off(m,p,PowerFault::LowSupply);assert(m.connects==0);++cases;
  }
  {
    Model m;m.adcFail=true;ModemPower p(m);p.begin(0);run(p,0);
    off(m,p,PowerFault::Sense);assert(m.connects==0);++cases;
  }
  for(int high : {3951,4350,5200}) {
    Model m;m.preOverride=high;ModemPower p(m);p.begin(0);run(p,0);
    off(m,p,PowerFault::VoltageHigh);assert(m.connects==0);++cases;
  }
  {
    // Invalid PG can float high while VBIAS is absent. Measured voltage prevents
    // an unpowered switch from being mistaken for a working power rail.
    Model m;m.preOverride=0;m.pg=true;ModemPower p(m);p.begin(0);run(p,0);
    off(m,p,PowerFault::StartupTimeout);assert(m.connects==0);++cases;
  }
  {
    Model m;m.postOverride=0;m.pg=true;ModemPower p(m);p.begin(0);run(p,0);
    off(m,p,PowerFault::StartupTimeout);assert(m.connects==1);++cases;
  }
  {
    Model m;m.pg=false;ModemPower p(m);p.begin(0);run(p,0);
    off(m,p,PowerFault::StartupTimeout);++cases;
  }
  {
    Model m;m.postOverride=4000;ModemPower p(m);p.begin(0);run(p,0);
    off(m,p,PowerFault::VoltageHigh);++cases;
  }
  for(int fault=0;fault<8;++fault) {
    Model m;ModemPower p(m);p.begin(0);uint32_t at=run(p,0);assert(p.ready());
    PowerFault expected=PowerFault::PowerLost;
    if(fault==0) m.postOverride=3200;
    if(fault==1) m.pg=false;
    if(fault==2) m.status=1;
    if(fault==3) {m.status=2;expected=PowerFault::Thermal;}
    if(fault==4) {m.regs[5]=0x51;expected=PowerFault::RegisterMismatch;}
    if(fault==5) {m.failOp=m.busOps+1;expected=PowerFault::Bus;}
    if(fault==6) {m.adcFail=true;expected=PowerFault::Sense;}
    if(fault==7) {m.sys=3000;expected=PowerFault::LowSupply;}
    p.poll(at+50);off(m,p,expected);++cases;
  }
  for(uint32_t instant : {0u,2u,4u,24u,29u,49u}) {
    Model m;ModemPower p(m);p.begin(0);
    for(uint32_t at=0;at<=instant;++at) p.poll(at);
    m.failOp=m.busOps+1;int ops=m.busOps;
    p.stop();assert(!m.en && !m.connected && m.busOps==ops);
    p.poll(instant+500);assert(m.busOps==ops && !p.ready());++cases;
  }
  {
    Model m;m.adcFail=true;ModemPower p(m);p.begin(0);run(p,0);
    off(m,p,PowerFault::Sense);m.adcFail=false;p.begin(500);run(p,500);assert(p.ready());++cases;
  }
  std::cout << "PASS " << cases << " modem-power scenarios (host model, no physical hardware)\n";
}
