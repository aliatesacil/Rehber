#include "../../firmware/protocol/BridgePowerGuard.h"
#include "../../firmware/protocol/CameraTransfer.h"
#include <cassert>
#include <iostream>
#include <vector>
#include <string>
#include <algorithm>
using namespace rehber::camera;
struct Store {
 bool staged=false,published=false;
 void invalidate(){staged=published=false;}
 bool begin(uint32_t){staged=true;return true;}
 bool write(uint32_t,const uint8_t*,size_t){return staged;}
 bool commit(uint64_t,uint32_t,uint32_t,uint32_t){published=true;return true;}
};
struct IO {
 Store store;Receiver<Store> rx{store};std::string calls;
 bool mr=false,pwr=false,quiet=true,failMr=false,failPower=false,failQuiet=false;
 void invalidateAcquisition(){calls+='I';rx.powerLost();}
 bool request(bool b){calls+=b?'H':'L';if(failMr)return false;mr=b;return true;}
 bool power(bool b){calls+=b?'1':'0';if(failPower)return false;pwr=b;return true;}
 bool quietUart(){calls+='Q';if(failQuiet)return false;quiet=true;return true;}
};
using Guard=BridgePowerGuard<IO>;
struct Rig {
 IO io;Guard guard{io};uint32_t now=100,id=0;unsigned delay=0;BridgePowerSample sample{};
 Rig(){sample.valid=true;sample.hostMv=3300;sample.faultN=true;sample.uartQuiet=true;guard.begin(now);assert(io.calls=="LQ0I");}
 static PowerQualification qualified(){return {true,true,true,true,true};}
 void send(){sample.at=now-delay;sample.id=++id;guard.poll(now,sample);}
 void advance(unsigned ms=1){now+=ms;send();}
 void off(){sample.powerHigh=sample.requestHigh=sample.ready=false;sample.bridgeMv=0;sample.uartQuiet=sample.faultN=true;send();for(unsigned i=0;i<20;++i)advance();}
 void arm(){guard.qualify(qualified());off();assert(guard.clearFault(now));assert(guard.state()==PowerState::Off);}
 void start(){arm();io.calls.clear();assert(guard.requestOn(now));assert(io.calls=="LQI1");assert(guard.state()==PowerState::Rising);}
 void rise(){sample.powerHigh=true;sample.bridgeMv=3300;for(unsigned i=0;i<6;++i)advance();assert(guard.state()==PowerState::ReadyWait);assert(io.mr);}
 void online(){start();rise();sample.requestHigh=true;for(unsigned i=0;i<6;++i)advance();sample.ready=true;advance();assert(guard.state()==PowerState::Online);assert(guard.canAcquire(now,true,true));}
 void cut(){assert(guard.state()==PowerState::Latched);assert(!io.mr&&!io.pwr);assert(!guard.canAcquire(now,true,true));assert(io.calls.size()>=4&&io.calls.substr(io.calls.size()-4)=="LQ0I");assert(!io.store.published&&!io.store.staged);}
 void publish(){assert(guard.canAcquire(now,true,true));assert(io.rx.arm(33,9,now));const uint8_t image[]={255,216,255,217};Packet p;p.epoch=33;p.ticket=9;p.total=4;p.imageCrc=crc32(image,4);uint8_t bytes[packetBytes];auto transmit=[&](){auto n=encode(p,bytes,sizeof(bytes));assert(io.rx.accept(bytes,n,now)==Result::Ack);};transmit();p.op=Op::Data;p.sequence=1;p.length=4;std::copy(image,image+4,p.data);transmit();p.op=Op::End;p.sequence=2;p.offset=4;p.length=0;transmit();assert(io.rx.ready(now)&&io.store.published);}
};
unsigned cases=0;
int main(){
 {IO io;{Guard g(io);assert(!g.requestOn(0));}assert(io.calls.empty());++cases;}
 {Rig r;r.off();assert(r.guard.clearFault(r.now));assert(!r.guard.requestOn(r.now));assert(!r.io.pwr);++cases;}
 // Every missing qualification flag rejects ON; runtime revocation cuts.
 for(unsigned bit=0;bit<5;++bit){Rig r;r.arm();auto q=Rig::qualified();bool* flags[]={&q.pins,&q.analog,&q.supplyProfile,&q.scheduler,&q.faultThermal};*flags[bit]=false;r.guard.qualify(q);assert(!r.guard.requestOn(r.now));++cases;
  Rig s;s.online();s.guard.qualify(q);s.cut();++cases;}
 {Rig r;r.online();assert(!r.guard.canAcquire(r.now,false,true));r.publish();r.guard.finish();r.cut();r.off();assert(r.guard.clearFault(r.now));assert(r.guard.requestOn(r.now));++cases;}
 // Main/bridge analog, READY, FLT and actual pad readback failures.
 for(unsigned variant=0;variant<10;++variant){Rig r;r.online();r.publish();switch(variant){
 case 0:r.sample.hostMv=3199;break;case 1:r.sample.hostMv=3401;break;case 2:r.sample.bridgeMv=3209;break;case 3:r.sample.bridgeMv=3401;break;
 case 4:r.sample.bridgeMv=3501;break;case 5:r.sample.ready=false;break;case 6:r.sample.faultN=false;break;case 7:r.sample.powerHigh=false;break;
 case 8:r.sample.requestHigh=false;break;case 9:r.sample.bridgeMv=65535;break;}
 r.advance();r.cut();assert(!r.io.rx.ready(r.now));assert(!r.guard.requestOn(r.now));++cases;}
 // Each shutdown action still attempted after prior error; no false OFF clear.
 for(unsigned fail=1;fail<8;++fail){Rig r;r.online();r.publish();r.io.calls.clear();r.io.failMr=bool(fail&1);r.io.failQuiet=bool(fail&2);r.io.failPower=bool(fail&4);r.guard.cancel();
  assert(r.io.calls=="LQ0I"&&r.guard.state()==PowerState::Latched&&!r.guard.shutdownAcknowledged());assert(r.guard.fault()==PowerFault::Shutdown);assert(!r.io.store.published);
  r.off();assert(!r.guard.clearFault(r.now));r.io.failMr=r.io.failQuiet=r.io.failPower=false;r.guard.retryShutdown();r.off();assert(r.guard.clearFault(r.now));++cases;
 }
 // Failed power-on/MR transitions do not leave the source grant active.
 for(unsigned variant=0;variant<4;++variant){Rig r;r.arm();r.io.calls.clear();
  if(variant==0)r.io.failMr=true;
  if(variant==1)r.io.failQuiet=true;
  if(variant==2)r.io.failPower=true;
  if(variant<3){assert(!r.guard.requestOn(r.now));assert(r.guard.state()==PowerState::Latched);assert(r.io.calls.back()=='I');}
  else {assert(r.guard.requestOn(r.now));r.sample.powerHigh=true;r.sample.bridgeMv=3300;r.io.failMr=true;for(unsigned i=0;i<6;++i)r.advance();assert(r.guard.state()==PowerState::Latched&&r.io.calls.back()=='I');}
  ++cases;
 }
 // Every state: explicit cancel/power loss invalidates, never auto-restarts.
 for(unsigned state=0;state<5;++state)for(unsigned mode=0;mode<2;++mode){Rig r;if(state==0)r.arm();if(state>=1)r.start();if(state>=2)r.rise();if(state>=3){r.sample.requestHigh=true;for(unsigned i=0;i<6;++i)r.advance();r.sample.ready=true;r.advance();}if(state==4)r.publish();
  if(mode)r.guard.powerLost();else r.guard.cancel();r.cut();assert(!r.guard.requestOn(r.now));++cases;
 }
 // READY must first be observed LOW; premature/stuck-high READY is rejected.
 {Rig r;r.start();r.sample.powerHigh=true;r.sample.bridgeMv=3300;r.sample.ready=true;r.advance();r.cut();++cases;}
 for(unsigned early=1;early<7;++early){Rig r;r.start();r.rise();r.sample.requestHigh=true;for(unsigned i=1;i<early;++i)r.advance();r.sample.ready=true;r.advance();r.cut();++cases;}
 {Rig r;r.start();r.rise();r.sample.requestHigh=true;for(unsigned i=0;i<40;++i)r.advance();r.cut();assert(r.guard.fault()==PowerFault::Startup);++cases;}
 {Rig r;r.start();r.sample.powerHigh=true;r.sample.bridgeMv=2000;for(unsigned i=0;i<100;++i)r.advance();r.cut();assert(r.guard.fault()==PowerFault::Startup);++cases;}
 // Startup readback deadline and a lost ON readback after first observation.
 {Rig r;r.start();r.sample.bridgeMv=3300;for(unsigned i=0;i<5;++i)r.advance();r.cut();++cases;}
 {Rig r;r.start();r.sample.powerHigh=true;r.sample.bridgeMv=3300;r.advance();r.sample.powerHigh=false;r.advance();r.cut();++cases;}
 {Rig r;r.start();r.sample.requestHigh=true;r.advance();r.cut();++cases;}
 // Coherent sample freshness, counter reuse, age/future and ordering checks.
 for(unsigned variant=0;variant<8;++variant){Rig r;r.online();r.publish();++r.now;auto s=r.sample;s.at=r.now;s.id=r.id+1;
  if(variant==0)s.valid=false;
  if(variant==1)s.at=r.now-6;
  if(variant==2)s.at=r.now+1;
  if(variant==3){s.id=r.id;s.bridgeMv=3400;}if(variant==4)s.id=r.id-1;
  if(variant==5)s.id=r.id+17;
  if(variant==6)s.at=r.sample.at-1;
  if(variant==7){s.id=r.id;s.at=r.sample.at;s.powerHigh=false;}
  r.guard.poll(r.now,s);r.cut();++cases;
 }
 {Rig r;r.online();auto same=r.sample;for(unsigned i=1;i<=5;++i)r.guard.poll(r.now+i,same);assert(r.guard.state()==PowerState::Online);r.guard.poll(r.now+6,same);r.cut();++cases;}
 // A fresh late sample cannot excuse a foreground stall. Acquisition check cuts too.
 {Rig r;r.online();r.publish();r.now+=6;r.send();r.cut();++cases;}
 {Rig r;r.online();r.publish();r.now+=6;assert(!r.guard.canAcquire(r.now,true,true));r.cut();++cases;}
 // UART can carry data online; the quiet requirement belongs to OFF/startup.
 {Rig r;r.online();r.sample.uartQuiet=false;r.advance();assert(r.guard.canAcquire(r.now,true,true));r.guard.finish();r.cut();++cases;}
 {Rig r;r.start();r.sample.uartQuiet=false;r.advance();r.cut();++cases;}
 // Reset/clear cannot use stale OFF, high residual rail, fakeREADY or duplicates.
 for(unsigned variant=0;variant<8;++variant){Rig r;r.guard.qualify(Rig::qualified());
  if(variant==0)r.sample.bridgeMv=51;
  if(variant==1)r.sample.powerHigh=true;
  if(variant==2)r.sample.requestHigh=true;
  if(variant==3)r.sample.ready=true;
  if(variant==4)r.sample.uartQuiet=false;
  if(variant==5)r.sample.faultN=false;
  if(variant==6)r.sample.hostMv=3199;
  r.send();
  if(variant==7){auto same=r.sample;for(unsigned i=0;i<21;++i)r.guard.poll(r.now+i,same);}else for(unsigned i=0;i<20;++i)r.advance();
  assert(!r.guard.clearFault(r.now));assert(!r.guard.requestOn(r.now));++cases;
 }
 {Rig r;r.off();assert(!r.guard.clearFault(r.now+6));++cases;}
 {Rig r;r.send();for(unsigned i=0;i<4;++i)r.advance(6);assert(!r.guard.clearFault(r.now));++cases;}
 // Clock and ID wrap with real state transitions and fixed ON lifetime.
 for(uint32_t start:{100u,UINT32_MAX-10u}){Rig r;r.now=start;r.id=UINT32_MAX-10;r.guard.begin(r.now);r.online();
  uint32_t poweredAt=start+20;while(r.now-poweredAt<9999)r.advance();assert(r.guard.state()==PowerState::Online);r.advance();r.cut();assert(r.guard.fault()==PowerFault::Lifetime);++cases;
 }
 {IO io;{Guard g(io);g.begin(0);assert(g.shutdownAcknowledged());io.calls.clear();}assert(io.calls=="LQ0I");++cases;}
 // An explicit buffer-lease denial cannot grant image acquisition.
 {Rig r;r.online();assert(!r.guard.canAcquire(r.now,true,false));++cases;}
 // No code execution means no software cut. Verify this material limitation.
 {Rig r;r.online();r.now+=100;assert(r.io.pwr);r.guard.tick(r.now);r.cut();++cases;}
 // Repeated requests cannot replace an active power session.
 {Rig r;r.online();auto before=r.io.calls;assert(!r.guard.requestOn(r.now));assert(r.io.calls==before);++cases;}
 // Coherent1..5ms-delayed snapshots: pre-command pin values cannot create
 // false transition failures or count toward the new phase stability interval.
 for(unsigned lag=1;lag<=5;++lag){Rig r;r.delay=lag;r.arm();assert(r.guard.requestOn(r.now));unsigned elapsed=0;
  while(r.guard.state()==PowerState::Rising&&elapsed<100){++elapsed;r.sample.powerHigh=elapsed>=lag;r.sample.bridgeMv=r.sample.powerHigh?3300:0;r.advance();}
  assert(r.guard.state()==PowerState::ReadyWait);
  for(unsigned i=1;i<=lag+7;++i){r.sample.requestHigh=i>=lag;r.sample.ready=i>=lag+7;r.advance();}
  assert(r.guard.state()==PowerState::Online&&r.guard.canAcquire(r.now,true,true));++cases;
 }
 // A frozen time base is another real limitation, not hidden by a call counter.
 {Rig r;r.start();r.sample.powerHigh=true;r.sample.bridgeMv=3300;for(unsigned i=0;i<200;++i)r.send();assert(r.io.pwr&&r.guard.state()==PowerState::Rising);r.guard.cancel();r.cut();++cases;}
 // A successful write acknowledgement never substitutes for MR pad readback.
 {Rig r;r.start();r.rise();for(unsigned i=0;i<5;++i)r.advance();r.cut();assert(r.guard.fault()==PowerFault::Pin);++cases;}
 // Warm initialization cannot inherit an online grant or published frame.
 {Rig r;r.online();r.publish();r.guard.begin(r.now);r.cut();assert(!r.guard.requestOn(r.now));r.off();assert(r.guard.clearFault(r.now));++cases;}
 std::cout<<"{\"synthetic_cases\":"<<cases<<",\"host_guard_bytes\":"<<sizeof(Guard)<<",\"physical_test\":false}\n";
}
