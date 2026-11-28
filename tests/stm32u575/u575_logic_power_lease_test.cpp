#include "../../firmware/stm32u575/RehberU575LogicPower/NrfHostApplication.h"
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
#include <algorithm>
using namespace rehber_v11;
#include "u575_nrf_host_fixture.h"
static unsigned scenarios=0,checks=0;
#define CHECK(x) do {if(!(x)){std::cerr<<"line "<<__LINE__<<" "<<#x<<"\n";std::abort();}++checks;}while(0)
struct HealthFake:Fake {
 bool led=false,offOk=true,invalid=true,preLow=false;unsigned offCalls=0;
 bool vitalsIsolate()override {++offCalls;events.push_back("ISOLATE");if(!offOk)return false;led=false;return result();}
 void vitalsInvalidate()override {invalid=true;events.push_back("INVALIDATE");}
 bool output(uint8_t p,bool high)override {if(p==41&&!high)CHECK(!led);return Fake::output(p,high);}
 bool millivolts(NrfRail r,uint16_t&mv)override {bool ok=Fake::millivolts(r,mv);if(preLow&&r==NrfRail::BeforeSwitch)mv=3200;return ok;}
};
template<class H>void step(H&h,NrfBoardController&c){h.now+=5;c.poll();}
template<class H>void until(H&h,NrfBoardController&c,NrfBoardState s){for(int i=0;i<180&&c.state()!=s;++i)step(h,c);CHECK(c.state()==s);}
template<class H>void boot(H&h,NrfBoardController&c){CHECK(c.begin());until(h,c,NrfBoardState::Off);}
void light(HealthFake&h,NrfBoardController&c){if(!c.vitalsPreReady())step(h,c);CHECK(c.vitalsPreReady());h.led=true;h.invalid=false;}
struct Serial:NrfSerialIo {
 HealthFake&h;explicit Serial(HealthFake&h):h(h){}
 bool clearRx()override{return true;}int transmit(const uint8_t*,size_t n)override{return int(n);}int receive(uint8_t*,size_t)override{return 0;}
 uint32_t nowMs()const override{return h.now;}
};
struct Motor:NavigationMotorIo {bool healthy()const override{return true;}void allOff()override{}bool drive(rehber_v10::HapticSide)override{return true;}};
int main(){
 {++scenarios;HealthFake h;Serial serial(h);Motor motor;NrfHostApplication app(h,serial,motor);CHECK(app.begin(false,false));
  for(int i=0;i<80;++i){h.now+=5;app.poll(false,false,false,true,true);}CHECK(app.vitalsAcquire());
  for(int i=0;i<80;++i){h.now+=5;app.poll(false,false,false,true,true);}CHECK(app.vitalsPreReady());h.led=true;const auto before=h.offCalls;
  for(int i=0;i<20;++i){h.now+=5;app.poll(false,true,false,true,true);}CHECK(app.vitalsLeaseActive()&&h.levels[41]&&h.led&&h.offCalls==before);
  CHECK(app.vitalsRelease());for(int i=0;i<80;++i){h.now+=5;app.poll(false,false,false,true,false);}CHECK(!app.vitalsLeaseActive()&&!h.levels[41]&&!h.led);
 }

 {++scenarios;HealthFake h;Serial serial(h);Motor motor;NrfHostApplication app(h,serial,motor);CHECK(app.begin(false,false));
  auto poll=[&](bool read=false,bool stop=false){h.now+=5;app.poll(read,stop);};
  for(int i=0;i<80;++i){poll();}CHECK(app.serviceReady());CHECK(app.vitalsAcquire());
  for(int i=0;i<80;++i){poll();}CHECK(app.vitalsPreReady()&&app.vitalsLeaseActive());CHECK(!app.cameraAcquire());
  // READ short request starts GNSS through AuxiliaryReady rather than requiring Off.
  for(int i=0;i<25;++i){poll(true);}
  for(int i=0;i<20;++i){poll();}
  CHECK(h.levels[42]);CHECK(app.vitalsLeaseActive());app.cancel();
  for(int i=0;i<40;++i){poll();}CHECK(app.vitalsPreReady()&&h.levels[41]&&!h.levels[42]);
  h.led=true;h.invalid=false;poll(false,true);for(int i=0;i<40;++i){poll();}CHECK(!h.led&&h.invalid&&!h.levels[41]&&!app.vitalsLeaseActive());
 }

 {++scenarios;Fake h;NrfBoardController c(h);boot(h,c);int calls=h.calls;CHECK(!c.vitalsAcquire());CHECK(c.state()==NrfBoardState::Off&&!c.vitalsLeaseActive()&&!h.levels[41]);CHECK(h.calls==calls);}
 for(unsigned wrap:{0u,0xfffffff0u}){
  ++scenarios;HealthFake h;h.now=wrap;NrfBoardController c(h);boot(h,c);CHECK(c.vitalsAcquire());CHECK(!c.vitalsAcquire());CHECK(!c.cameraAcquire());CHECK(c.stop());until(h,c,NrfBoardState::AuxiliaryReady);CHECK(!h.levels[42]&&!h.uart);light(h,c);
  size_t begin=h.events.size();CHECK(c.start());until(h,c,NrfBoardState::Ready);CHECK(c.vitalsLeaseActive()&&h.led&&!h.invalid);
  for(size_t i=begin;i<h.events.size();++i)CHECK(h.events[i]!="pin41=0");
  CHECK(c.stop());until(h,c,NrfBoardState::AuxiliaryReady);CHECK(h.levels[41]&&!h.levels[42]&&h.led);CHECK(c.vitalsRelease());until(h,c,NrfBoardState::Off);CHECK(!h.levels[41]&&!h.led&&h.invalid);CHECK(!c.vitalsRelease());
 }
 {++scenarios;HealthFake h;NrfBoardController c(h);boot(h,c);CHECK(c.start());until(h,c,NrfBoardState::Ready);CHECK(c.vitalsAcquire());light(h,c);CHECK(c.vitalsRelease());CHECK(c.ready()&&h.levels[41]&&!h.led);CHECK(c.stop());until(h,c,NrfBoardState::Off);}
 for(NrfBoardState at:{NrfBoardState::BuckWait,NrfBoardState::PreRise,NrfBoardState::AuxiliaryReady}) {
  ++scenarios;HealthFake h;NrfBoardController c(h);boot(h,c);CHECK(c.vitalsAcquire());until(h,c,at);CHECK(c.vitalsRelease());until(h,c,NrfBoardState::Off);CHECK(!h.levels[41]);
 }
 // Last release at both phases of modem shutdown must eventually cut PRE.
 for(NrfBoardState at:{NrfBoardState::Disarming,NrfBoardState::Discharging}){
  ++scenarios;HealthFake h;NrfBoardController c(h);boot(h,c);CHECK(c.start());until(h,c,NrfBoardState::Ready);CHECK(c.vitalsAcquire());light(h,c);CHECK(c.stop());until(h,c,at);CHECK(c.vitalsRelease());until(h,c,NrfBoardState::Off);CHECK(!h.levels[41]&&!h.led);
 }
 {++scenarios;HealthFake h;NrfBoardController c(h);boot(h,c);CHECK(c.vitalsAcquire());until(h,c,NrfBoardState::AuxiliaryReady);light(h,c);h.offOk=false;CHECK(!c.vitalsRelease());CHECK(c.state()==NrfBoardState::Held&&c.vitalsLeaseActive()&&h.levels[41]&&h.invalid);CHECK(!c.stop());CHECK(!c.begin());CHECK(h.levels[41]);h.offOk=true;CHECK(c.begin());until(h,c,NrfBoardState::Off);CHECK(!h.levels[41]&&!h.led);}
 for(int fault=0;fault<4;++fault){
  ++scenarios;HealthFake h;NrfBoardController c(h);boot(h,c);CHECK(c.vitalsAcquire());until(h,c,NrfBoardState::AuxiliaryReady);light(h,c);
  if(fault==0)h.preLow=true;
  if(fault==1)h.badStatus=true;
  if(fault==2)h.now+=300;
  if(fault==3)h.reg[1][4]=1;
  for(int i=0;i<80&&c.vitalsLeaseActive();++i)step(h,c);
  CHECK(!c.vitalsLeaseActive()&&h.invalid&&!h.led&&!c.vitalsPreReady());
 }
 {++scenarios;HealthFake h;NrfBoardController c(h);boot(h,c);CHECK(c.vitalsAcquire());until(h,c,NrfBoardState::AuxiliaryReady);CHECK(!c.start(NrfStartMode::Programming));CHECK(c.vitalsRelease());until(h,c,NrfBoardState::Off);CHECK(c.start(NrfStartMode::Programming));until(h,c,NrfBoardState::Programming);CHECK(!c.vitalsAcquire());}
 // Inject uncertain acknowledgement at each I/O in the shared-rail lifecycle.
 HealthFake baseline;NrfBoardController bc(baseline);boot(baseline,bc);int initial=baseline.calls;CHECK(bc.vitalsAcquire());until(baseline,bc,NrfBoardState::AuxiliaryReady);CHECK(bc.start());until(baseline,bc,NrfBoardState::Ready);CHECK(bc.stop());until(baseline,bc,NrfBoardState::AuxiliaryReady);CHECK(bc.vitalsRelease());until(baseline,bc,NrfBoardState::Off);int count=baseline.calls-initial;
 for(int injected=1;injected<=count;++injected){
  ++scenarios;HealthFake h;NrfBoardController c(h);boot(h,c);h.failAt=h.calls+injected;c.vitalsAcquire();
  bool started=false,stopped=false,released=false;
  for(int i=0;i<250;++i){
   if(c.state()==NrfBoardState::AuxiliaryReady&&!started){c.start();started=true;}
   if(c.ready()&&!stopped){c.stop();stopped=true;}
   if(c.state()==NrfBoardState::AuxiliaryReady&&stopped&&!released){c.vitalsRelease();released=true;}
   step(h,c);
  }
  CHECK(c.state()==NrfBoardState::Held||c.state()==NrfBoardState::Fault||c.state()==NrfBoardState::Off);
  CHECK(!c.vitalsPreReady());
 }
 std::cout<<"{\"scenarios\":"<<scenarios<<",\"assertions\":"<<checks<<",\"effects_mocked\":true,\"shared_rail_fault_injection_points\":"<<count<<"}\n";
}
