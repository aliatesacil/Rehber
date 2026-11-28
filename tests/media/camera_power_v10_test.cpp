#include "../../firmware/esp32/RehberV10/CameraPower.h"
#include <cassert>
#include <iostream>
#include <vector>
using namespace rehber_v10;
constexpr uint32_t readyAt=CameraBoardProfile::ov3660?551:533;

struct Event { int code; uint32_t at; };
struct Fake : CameraPowerIo {
  // Model retained power/capture across a controller software restart.
  bool vio=true,core=true,analog=true,clock=true,capture=true,reset=false,pwdn=false;
  bool killed=false,bad=false; uint32_t now=0,analogAt=0,clockAt=0,coreAt=0,pwdnAt=0;
  uint32_t operationDelay=0;int calls=0,failAt=-1;std::vector<Event> events;
  uint32_t nowMs() const override { return now; }
  bool ok(int code) {now+=operationDelay;events.push_back({code,now});return ++calls!=failAt && !bad;}
  bool quiesce() override {if(!ok(1))return false;clock=capture=false;return true;}
  bool startClock(uint32_t hz) override {
    assert(hz==20000000 && vio && core && analog && reset && pwdn);
    assert(uint32_t(now-analogAt)>=3);
    if(!ok(2))return false;
    clock=true;clockAt=now;return true;
  }
  bool rail(CameraRail r,bool on) override {
    assert(!capture && reset);
    const int code=10+int(r)*2+int(on);
    if(!ok(code))return false;
    if(r==CameraRail::Io){if(!on)assert(!core&&!analog&&!clock);vio=on;}
    if(r==CameraRail::Core){if(on){assert(vio&&(CameraBoardProfile::ov3660?analog:!analog));coreAt=now;}else assert(!clock&&(CameraBoardProfile::ov3660||!analog));core=on;}
    if(r==CameraRail::Analog){if(on){assert(vio&&(CameraBoardProfile::ov3660?!core:core));analogAt=now;}else assert(!clock&&(!CameraBoardProfile::ov3660||!core));analog=on;}
    return true;
  }
  bool resetAsserted(bool v) override {
    if(!v){assert(vio&&core&&analog&&clock&&!pwdn);assert(uint32_t(now-analogAt)>=3);if constexpr(CameraBoardProfile::ov3660)assert(uint32_t(now-pwdnAt)>=1);}
    if(!ok(v?20:21))return false;
    reset=v;return true;
  }
  bool powerDown(bool v) override {
    if(!v){assert(clock);assert(uint32_t(now-clockAt)>=10);if constexpr(CameraBoardProfile::ov3660)assert(uint32_t(now-coreAt)>=5);pwdnAt=now;}
    if(!ok(v?30:31))return false;
    pwdn=v;return true;
  }
  bool healthy() override {return ok(40);}
  void emergencyReset() override {vio=core=analog=clock=capture=false;reset=pwdn=killed=true;events.push_back({99,now});}
};
int cases=0;
void pump(CameraPower &c,Fake &f,uint32_t start,uint32_t count){for(uint32_t i=1;i<=count;++i){f.now=start+i;c.poll(f.now);}}
void start(CameraPower &c,Fake &f,uint32_t at=0){f.now=at;c.begin(at);pump(c,f,at,readyAt);}
void checkFault(CameraPower &c,Fake &f){
  assert(c.state()==CameraPowerState::Fault&&!c.interfaceReady()&&f.killed);
  assert(!f.vio&&!f.core&&!f.analog&&!f.clock&&!f.capture);
  const int calls=f.calls;c.poll(f.now+10000);c.stop(f.now+10000);assert(f.calls==calls);++cases;
}
int main(){
  {Fake f;CameraPower c(f);assert(!c.interfaceReady());assert(c.begin(0));
   pump(c,f,0,(readyAt-1));assert(!c.interfaceReady());pump(c,f,(readyAt-1),1);assert(c.interfaceReady());
   const std::vector<int> expected=CameraBoardProfile::ov3660?std::vector<int>{1,20,30,12,14,10,11,15,13,2,31,21}:std::vector<int>{1,20,30,14,12,10,11,13,15,2,31,21};
   std::vector<int> actual;for(auto e:f.events)if(e.code!=40)actual.push_back(e.code);assert(actual==expected);
   // Explicit dwell checks across reverse and forward rail transitions.
   std::vector<uint32_t> times;for(auto e:f.events)if(e.code>=10&&e.code<=15)times.push_back(e.at);
   assert((times==(CameraBoardProfile::ov3660?std::vector<uint32_t>{0,250,255,505,510,515}:std::vector<uint32_t>{0,5,255,505,510,515})));
   f.capture=true;f.now=(readyAt+1);c.stop((readyAt+1));assert(!c.interfaceReady()&&!f.capture&&!f.clock);
   pump(c,f,(readyAt+1),504);assert(c.state()==CameraPowerState::StopIo);pump(c,f,(readyAt+505),1);assert(c.state()==CameraPowerState::Off);++cases;}
  // STOP at every millisecond of the startup must cancel auto-restart; repeated
  // STOP cannot postpone discharge indefinitely or permit the clock to restart.
  for(uint32_t t=0;t<=readyAt;++t){Fake f;CameraPower c(f);c.begin(0);pump(c,f,0,t);f.now=t;c.stop(t);
    assert(!c.interfaceReady());for(uint32_t n=1;n<=506;++n){f.now=t+n;c.stop(f.now);c.poll(f.now);}
    assert(!f.vio&&!f.core&&!f.analog&&!f.clock);assert(c.state()==CameraPowerState::Off);}
  ++cases;
  // Every control, audit, clock and quiesce failure through ready is injected.
  Fake reference;CameraPower good(reference);start(good,reference);assert(good.interfaceReady());
  for(int n=1;n<=reference.calls;++n){Fake f;f.failAt=n;CameraPower c(f);start(c,f);checkFault(c,f);
    f.failAt=-1;f.killed=false;start(c,f,600);assert(c.interfaceReady());++cases;}
  // Failure at every operation of normal shutdown, including the final audit.
  Fake shutdown;CameraPower sc(shutdown);start(sc,shutdown);const int initial=shutdown.calls;
  shutdown.now=(readyAt+1);sc.stop((readyAt+1));pump(sc,shutdown,(readyAt+1),505);
  for(int n=1;n<=shutdown.calls-initial;++n){Fake f;CameraPower c(f);start(c,f);f.failAt=f.calls+n;f.now=(readyAt+1);c.stop((readyAt+1));pump(c,f,(readyAt+1),505);checkFault(c,f);}
  {Fake f;CameraPower c(f);start(c,f);const int before=f.calls;assert(!c.begin(readyAt));assert(f.calls==before&&c.interfaceReady());
   f.now=(readyAt+1);c.stop((readyAt+1));assert(!c.begin((readyAt+1)));pump(c,f,(readyAt+1),505);assert(c.state()==CameraPowerState::Off);++cases;}
  {Fake f;CameraPower c(f);start(c,f);f.bad=true;pump(c,f,readyAt,20);checkFault(c,f);assert(c.fault()==CameraPowerFault::Control);}
  {Fake f;CameraPower c(f);start(c,f);f.now+=101;c.poll(f.now);checkFault(c,f);assert(c.fault()==CameraPowerFault::ServiceGap);}
  {Fake f;CameraPower c(f);start(c,f,0xffffff00);assert(c.interfaceReady());f.now+=1;c.stop(f.now);auto at=f.now;pump(c,f,at,505);assert(c.state()==CameraPowerState::Off);++cases;}
  // If the application is late, no catch-up loop skips the minimum dwell.
  {Fake f;CameraPower c(f);c.begin(0);for(unsigned i=1;i<=5;++i){f.now=i*100;c.poll(f.now);assert(!c.interfaceReady());}++cases;}
  {Fake f;CameraPower c(f);c.stop(0);pump(c,f,0,505);assert(c.state()==CameraPowerState::Off&&!f.vio&&!f.core&&!f.analog);++cases;}

  // Commands can take milliseconds: each minimum dwell starts at completion,
  // and the final reset write must not consume its own 3ms settling budget.
  {Fake f;f.operationDelay=4;CameraPower c(f);assert(c.begin(f.now));
   for(int k=0;k<2000&&!c.interfaceReady();++k){++f.now;c.poll(f.now);}
   assert(c.interfaceReady());
   std::vector<Event> rails;uint32_t release=0;
   for(auto e:f.events){if(e.code>=10&&e.code<=15)rails.push_back(e);if(e.code==21)release=e.at;}
   assert(rails.size()==6);assert(uint32_t(rails[1].at-rails[0].at)>=(CameraBoardProfile::ov3660?250:5)+4);
   assert(uint32_t(rails[2].at-rails[1].at)>=(CameraBoardProfile::ov3660?5:250)+4);
   assert(uint32_t(rails[3].at-rails[2].at)>=250+4);
   assert(uint32_t(rails[4].at-rails[3].at)>=5+4);
   assert(uint32_t(rails[5].at-rails[4].at)>=5+4);
   assert(uint32_t(f.now-release)>=CameraBoardProfile::resetWaitMs);++cases;}

  struct Bus : ExpanderIo {
    uint8_t r[8]={};bool reset=true,bad=false;
    void resetAsserted(bool v)override{reset=v;if(v){r[2]=r[3]=r[6]=r[7]=255;r[4]=r[5]=0;}}
    bool writeRegister(uint8_t a,uint8_t n,uint8_t v)override{assert(a==0x74);if(bad)return false;r[n]=v;return true;}
    bool readRegister(uint8_t a,uint8_t n,uint8_t &v)override{assert(a==0x74);if(bad)return false;v=r[n];return true;}
  } bus;
  struct Signals : CameraSignals {
    uint32_t now=0;uint32_t nowMs() const override{return now;}
    bool clock=false;bool quiesce()override{clock=false;return true;}
    bool startClock(uint32_t hz)override{assert(hz==20000000);clock=true;return true;}
  } signals;
  ControlExpander exp(bus);ExpanderCameraIo io(exp,signals);CameraPower c(io);
  signals.now=0;assert(!c.begin(0));assert(bus.reset&&c.fault()==CameraPowerFault::Control);++cases;
  exp.begin(0);exp.poll(2);exp.poll(4);assert(exp.ready());
  assert(exp.setOutput(pins::iox::GNSS_EN,true));assert(exp.setOutput(pins::iox::GNSS_IO_EN,true));
  signals.now=10;assert(c.begin(10));for(uint32_t t=11;t<=(readyAt+10);++t){signals.now=t;c.poll(t);}
  assert(c.interfaceReady()&&signals.clock);assert((bus.r[2]&0x1f)==0x17);assert((bus.r[2]&0x20)&&(bus.r[3]&8));++cases;
  // Expander reset by another driver revokes camera access at the next audit.
  exp.stop();signals.now=(readyAt+30);c.poll((readyAt+30));assert(!c.interfaceReady()&&!signals.clock&&bus.reset);++cases;
  std::cout<<cases<<" camera power scenarios PASS; STOP swept across all startup instants; HOST ONLY\n";
}
