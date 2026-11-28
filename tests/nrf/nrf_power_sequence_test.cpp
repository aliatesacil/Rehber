#include "../../firmware/esp32/RehberV11/NrfPowerSequence.h"
#include <cassert>
#include <cstdint>
#include <iostream>
#include <string>
#include <vector>
using namespace rehber_v11;

struct Fake : NrfPowerIo {
  uint32_t now=0, mainAt=0, gpioAt=0;
  bool main=false, request=false, uart=false, flow=false, low=true, held=false;
  bool forcePg=false, noPg=false, stale=false, badSense=false, brownout=false;
  int calls=0, failCall=-1, mainOff=0;
  uint32_t cacheAge=0;
  std::vector<std::string> events;
  bool result(const char* name) { events.emplace_back(name); return ++calls != failCall; }
  bool hostTxRtsLow() override {low=true; return result("host-low");}
  bool uartOutputEnable(bool v) override {uart=v;return result(v?"uart-on":"uart-off");}
  bool flowOutputEnable(bool v) override {flow=v;return result(v?"flow-on":"flow-off");}
  bool gpioRequest(bool v) override {request=v;gpioAt=now;return result(v?"gpio-on":"gpio-off");}
  bool gpioPg() const {
    if(forcePg)return true;
    if(noPg)return false;
    // Stays high for2ms after disabling; this catches a main cut based only on
    // successful I2C writes rather than the observed gate-off acknowledgement.
    if(!request)return main && uint32_t(now-gpioAt)<2;
    return main && uint32_t(now-gpioAt)>=20;
  }
  bool mainPower(bool v) override {
    if(!v) {assert(!request && !uart && !flow && low && !gpioPg());++mainOff;}
    main=v;mainAt=now;return result(v?"main-on":"main-off");
  }
  bool readSupply(NrfSupplySample& s) override {
    s.sampledAt=stale?now-11:now-cacheAge;
    s.mainMillivolts=main&&!brownout&&uint32_t(now-mainAt)>=3?3800:0;
    s.mainPowerGood=s.mainMillivolts!=0;s.gpioPowerGood=gpioPg();return !badSense;
  }
  bool prepareHostUart() override {low=false;return result("prepare-uart");}
  void holdIoExpanderReset() override {held=true;uart=false;flow=false;request=false;gpioAt=now;events.emplace_back("hold-iox");}
};
void tick(Fake& f,NrfPowerSequence& c,uint32_t n=1) {
  for(uint32_t i=0;i<n;++i){++f.now;c.poll(f.now);}
}
void init(Fake& f,NrfPowerSequence& c) {
  assert(!c.start(f.now));assert(c.initialize(f.now));tick(f,c,10);
  assert(c.state()==NrfPowerState::Off);assert(c.start(f.now));
}
void ready(Fake& f,NrfPowerSequence& c) {init(f,c);tick(f,c,35);assert(c.ready());}
int main() {
  int cases=0;
  for(uint32_t start : {0u,UINT32_MAX-15u}) {
    Fake f;f.now=start;NrfPowerSequence c(f);ready(f,c);
    assert(!c.initialize(f.now));assert(!c.start(f.now));
    const int cut=f.mainOff;assert(c.stop(f.now));
    tick(f,c,9);assert(f.mainOff==cut);tick(f,c,1);
    assert(c.state()==NrfPowerState::Off && !f.main && f.low);
    assert(c.start(f.now));tick(f,c,35);assert(c.ready());++cases;
  }
  // Stop at every point of startup, including before mainPG and during the
  // hardware delay. The fake asserts the actual order at every main-off call.
  for(int stopAt=0;stopAt<80;++stopAt) {
    Fake f;NrfPowerSequence c(f);init(f,c);tick(f,c,stopAt);
    assert(c.stop(f.now));tick(f,c,15);assert(c.state()==NrfPowerState::Off);++cases;
  }
  // A write may take effect and still return an error. Inject at every output
  // operation from initialization through normal shutdown, not just before it.
  for(int fail=1;fail<=22;++fail) {
    Fake f;f.failCall=fail;NrfPowerSequence c(f);c.initialize(f.now);tick(f,c,15);
    if(c.state()==NrfPowerState::Off)c.start(f.now);
    tick(f,c,140);
    if(c.ready())c.stop(f.now);
    tick(f,c,140);
    if(f.calls>=fail) {
      assert(!c.ready());assert(c.fault()!=NrfPowerFault::None);
      assert(!c.start(f.now));
      assert(c.state()==NrfPowerState::Fault || c.state()==NrfPowerState::FaultHeld);
    }
    ++cases;
  }
  { Fake f;NrfPowerSequence c(f);ready(f,c);f.forcePg=true;
    const int cuts=f.mainOff;c.stop(f.now);tick(f,c,121);
    assert(c.state()==NrfPowerState::FaultHeld && f.main && f.mainOff==cuts);
    assert(f.held);tick(f,c,500);assert(f.mainOff==cuts);++cases; }
  for(int failure=0;failure<3;++failure) {
    Fake f;NrfPowerSequence c(f);ready(f,c);const int cuts=f.mainOff;
    if(failure==0)f.stale=true;
    if(failure==1)f.badSense=true;
    if(failure==2)f.brownout=true;
    tick(f,c,130);assert(!c.ready());assert(!c.start(f.now));
    if(failure<2)assert(c.state()==NrfPowerState::FaultHeld && f.mainOff==cuts);
    else assert(c.state()==NrfPowerState::Fault);
    ++cases;
  }
  { Fake f;NrfPowerSequence c(f);init(f,c);f.noPg=true;tick(f,c,145);
    assert(c.state()==NrfPowerState::Fault && c.fault()==NrfPowerFault::StartupTimeout);++cases; }
  { Fake f;NrfPowerSequence c(f);init(f,c);tick(f,c,10);f.forcePg=true;tick(f,c);
    assert(c.fault()==NrfPowerFault::EarlyGpio && !c.ready());++cases; }
  { Fake f;NrfPowerSequence c(f);ready(f,c);f.failCall=f.calls+1;
    assert(!c.stop(f.now));assert(c.state()==NrfPowerState::FaultHeld);
    // Explicit stop after recovery may complete isolation, but the fault stays
    // latched; a new start is refused until application initialization.
    f.failCall=-1;assert(c.stop(f.now));tick(f,c,15);
    assert(c.state()==NrfPowerState::Fault);assert(!c.start(f.now));
    assert(c.initialize(f.now));tick(f,c,15);assert(c.state()==NrfPowerState::Off);++cases; }
  { Fake f;NrfPowerSequence c(f);ready(f,c);const int cuts=f.mainOff;
    c.stop(f.now);f.cacheAge=10;tick(f,c,19);assert(f.mainOff==cuts);
    tick(f,c);assert(c.state()==NrfPowerState::Off && f.mainOff==cuts+1);++cases; }
  std::cout << cases << " nRF power sequence scenarios passed\n";
}
