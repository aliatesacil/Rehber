#include <cassert>
#include <iostream>
#include <string>
#include <vector>
#include "../../firmware/health/LogicPowerSequence.h"
using namespace rehber::health;
static unsigned cases=0,checks=0;
#define CHECK(v) do{++checks;if(!(v)){std::cerr<<__LINE__<<": "<<#v<<"\n";std::abort();}}while(0)
struct Fake:LogicPowerIo {
 uint32_t now=0,gen=1,seq=0,scanStart=0;bool lease=false,pre=true,scanActive=false,badPins=false,noSamples=false,badScan=false,failAcquire=false,acquireSideEffect=false,failRelease=false,releaseSideEffect=false,failIso=false,failLogic=false,failInterface=false;
 LogicPinState pins=LogicPinState::Isolated;unsigned acquisitions=0,releases=0,isolations=0,onCalls=0,oeCalls=0,invalidations=0,scans=0,ioCount=0;
 unsigned inject=0;int fault=0;uint32_t latency=0,scanDuration=20,fixedScan=0;bool fixedCaptured=false;int mutate=0;int lowLogic=1800,highLed=0,vdda=3300;
 std::vector<std::string> events;
 bool result(){++ioCount;now+=latency;if(ioCount==inject){if(fault==1)return false;if(fault==2)++gen;if(fault==3)badPins=true;if(fault==4)lease=false;if(fault==5)pre=false;if(fault==6)now+=60;}return true;}
 uint32_t nowMs()const override{return now;}
 bool leaseActive()const override{return lease;}
 bool preReady()const override{return lease&&pre;}
 uint32_t epoch()const override{return gen;}
 bool acquire()override{++acquisitions;events.push_back("ACQUIRE");if(!failAcquire||acquireSideEffect)lease=true;return result()&&!failAcquire;}
 bool release()override{++releases;events.push_back("RELEASE");CHECK(pins==LogicPinState::Isolated);if(!failRelease||releaseSideEffect)lease=false;return result()&&!failRelease;}
 void invalidate()override{++invalidations;++gen;}
 bool isolate()override{++isolations;events.push_back("ISOLATE");if(!failIso){pins=LogicPinState::Isolated;badPins=false;}++gen;return result()&&!failIso;}
 bool logicOn()override{++onCalls;CHECK(lease&&pre&&pins==LogicPinState::Isolated);pins=LogicPinState::LogicOnly;events.push_back("LOGIC_ON");++gen;return result()&&!failLogic;}
 bool interfaceOn()override{++oeCalls;CHECK(lease&&pre&&pins==LogicPinState::LogicOnly);pins=LogicPinState::Interface;events.push_back("OE_ON");++gen;return result()&&!failInterface;}
 bool pinsMatch(LogicPinState s)const override{return !badPins&&pins==s;}
 void discardScans()override{scanActive=false;}
 ScanResult nextScan(HealthRailSnapshot& s)override{
  ++scans;const bool ok=result();if(!ok||badScan)return ScanResult::Fault;
  if(noSamples)return ScanResult::Pending;
  if(!scanActive){scanStart=now;scanActive=true;return ScanResult::Pending;}
  if(uint32_t(now-scanStart)<scanDuration)return ScanResult::Pending;
  scanActive=false;s={};s.epoch=gen;s.sequence=++seq;s.scanStartedAtMs=scanStart;s.publishedAtMs=now;s.nominalVddaMv=uint16_t(vdda);s.nominalLogicMv=pins==LogicPinState::Isolated?0:uint16_t(lowLogic);s.nominalLedMv=uint16_t(highLed);
  if(mutate==1)--s.epoch;
  if(mutate==2)s.sequence=0;
  if(mutate==3)s.scanStartedAtMs=now-100;
  if(mutate==4)s.publishedAtMs=now+1;
  if(mutate==5)s.nominalVddaMv=2699;
  if(mutate==6)s.nominalLogicMv=65535;
  if(mutate==7)s.scanStartedAtMs=scanStart+1000;
  if(mutate==8)s.sequence=1;
  if(mutate==9)s.scanStartedAtMs=scanStart-2;
  if(mutate==10){if(!fixedCaptured){fixedCaptured=true;fixedScan=scanStart;}s.scanStartedAtMs=fixedScan;}
  return ScanResult::Sample;
 }
};
static LogicPowerProfile profile(){return {true,123,20,20,100,30};}
struct Fixture{Fake io;LogicPowerSequence core{io};Fixture(){++cases;}void tick(unsigned dt=1){io.now+=dt;core.poll();}void until(LogicPowerState state,unsigned limit=2500){for(unsigned i=0;i<limit&&core.state()!=state&&core.state()!=LogicPowerState::Held;++i)tick();CHECK(core.state()==state);}void ready(){CHECK(core.configure(profile()));CHECK(core.begin());until(LogicPowerState::Ready);CHECK(core.ready());}};
int main(){
 {Fixture q;CHECK(!q.core.begin());for(int i=0;i<20;++i)q.tick();CHECK(q.io.ioCount==0);CHECK(!q.core.ready());}
 for(unsigned bad=0;bad<11;++bad){Fixture q;auto p=profile();if(bad==0)p.measuredHardware=false;if(bad==1)p.reportId=0;if(bad==2)p.logicErrorMv=0;if(bad==3)p.logicErrorMv=81;if(bad==4)p.ledErrorMv=0;if(bad==5)p.ledErrorMv=81;if(bad==6)p.dischargedMaxMv=99;if(bad==7)p.dischargedMaxMv=201;if(bad==8){CHECK(q.core.configure(p));p={};}if(bad==9)p.vddaErrorMv=0;if(bad==10)p.vddaErrorMv=101;CHECK(!q.core.configure(p));CHECK(!q.core.begin());CHECK(q.io.ioCount==0);}
 {Fixture q;q.ready();CHECK(!q.core.configure(profile()));CHECK(!q.core.begin());CHECK(q.io.onCalls==1&&q.io.oeCalls==1&&q.io.releases==0);for(int i=0;i<100;++i)q.tick();CHECK(q.core.ready());q.core.stop();CHECK(!q.core.ready());q.until(LogicPowerState::Off);CHECK(q.core.stoppedVerified()&&!q.core.holdsLease()&&!q.io.lease&&q.io.releases==1);CHECK(q.core.begin());q.until(LogicPowerState::Ready);CHECK(q.core.ready());}
 {Fixture q;q.io.now=UINT32_MAX-100;q.ready();q.core.stop();q.until(LogicPowerState::Off);CHECK(q.core.stoppedVerified());}
 {Fixture q;CHECK(q.core.configure(profile()));q.io.lease=true;CHECK(!q.core.begin());CHECK(q.io.ioCount==0);}
 {Fixture q;CHECK(q.core.configure(profile()));CHECK(q.core.begin());q.io.lease=true;q.tick();CHECK(q.core.fault()==LogicPowerFault::Busy);CHECK(q.io.isolations==0&&q.io.onCalls==0);}
 for(bool side:{false,true}){Fixture q;q.io.failAcquire=true;q.io.acquireSideEffect=side;CHECK(q.core.configure(profile()));CHECK(q.core.begin());q.until(LogicPowerState::Held);CHECK(q.io.onCalls==0&&q.io.releases==0);CHECK(q.core.holdsLease()==side);CHECK(q.io.isolations==unsigned(side));}
 for(int f=0;f<3;++f){Fixture q;if(f==0)q.io.failIso=true;if(f==1)q.io.failLogic=true;if(f==2)q.io.failInterface=true;CHECK(q.core.configure(profile()));CHECK(q.core.begin());q.until(LogicPowerState::Held);CHECK(q.core.holdsLease()&&q.io.lease&&q.io.releases==0);auto n=q.io.ioCount;for(int i=0;i<20;++i)q.tick();CHECK(q.io.ioCount==n);}
 for(int m=1;m<=10;++m){Fixture q;q.io.mutate=m;CHECK(q.core.configure(profile()));CHECK(q.core.begin());q.until(LogicPowerState::Held);CHECK(q.io.releases==0);CHECK(q.core.fault()==LogicPowerFault::Packet);}
 {Fixture q;q.ready();q.io.pre=false;CHECK(!q.core.ready());q.tick();CHECK(q.core.fault()==LogicPowerFault::Pre&&q.io.releases==0);}
 {Fixture q;q.ready();++q.io.gen;CHECK(!q.core.ready());q.tick();CHECK(q.core.fault()==LogicPowerFault::Epoch);}
 {Fixture q;q.ready();q.io.lease=false;CHECK(!q.core.ready());q.tick();CHECK(q.core.fault()==LogicPowerFault::Lease);q.core.stop();q.until(LogicPowerState::Off);CHECK(q.core.stoppedVerified());}
 {Fixture q;q.ready();q.io.badPins=true;CHECK(!q.core.ready());q.tick();CHECK(q.core.fault()==LogicPowerFault::Pins);}
 {Fixture q;q.ready();q.io.lowLogic=1729;q.until(LogicPowerState::Held);CHECK(q.core.fault()==LogicPowerFault::Range);}
 for(unsigned v:{1730u,1880u}){Fixture q;q.io.lowLogic=int(v);q.ready();}
 {Fixture q;q.io.lowLogic=1881;CHECK(q.core.configure(profile()));CHECK(q.core.begin());q.until(LogicPowerState::Held);CHECK(q.core.fault()==LogicPowerFault::Overvoltage&&q.io.oeCalls==0);}
 {Fixture q;q.ready();q.io.highLed=81;q.until(LogicPowerState::Held);CHECK(q.core.fault()==LogicPowerFault::UnexpectedLed);}
 {Fixture q;q.io.highLed=80;q.ready();}
 {Fixture q;q.io.highLed=81;CHECK(q.core.configure(profile()));CHECK(q.core.begin());q.until(LogicPowerState::Held);CHECK(q.core.fault()==LogicPowerFault::Timeout&&q.io.onCalls==0);}
 {Fixture q;q.ready();q.io.noSamples=true;q.until(LogicPowerState::Held);CHECK(q.core.fault()==LogicPowerFault::Scan);}
 {Fixture q;q.io.pre=false;CHECK(q.core.configure(profile()));CHECK(q.core.begin());q.until(LogicPowerState::Held);CHECK(q.core.fault()==LogicPowerFault::Timeout);}
 {Fixture q;q.ready();q.io.now+=76;CHECK(!q.core.ready());q.core.poll();CHECK(q.core.state()==LogicPowerState::Held);}
 {Fixture q;q.ready();q.tick(11);CHECK(q.core.fault()==LogicPowerFault::ServiceGap);}
 {Fixture q;q.ready();q.io.badScan=true;q.until(LogicPowerState::Held);CHECK(q.core.fault()==LogicPowerFault::Scan);q.io.badScan=false;q.core.stop();q.until(LogicPowerState::Off);CHECK(q.core.stoppedVerified()&&q.io.releases==1);}
 {Fixture q;q.ready();q.io.highLed=500;q.core.stop();q.until(LogicPowerState::Held);CHECK(q.io.releases==0&&q.io.lease&&q.core.fault()==LogicPowerFault::Timeout);}
 for(bool side:{false,true}){Fixture q;q.ready();q.io.failRelease=true;q.io.releaseSideEffect=side;q.core.stop();q.until(LogicPowerState::Held);CHECK(!q.core.stoppedVerified()&&q.core.fault()==LogicPowerFault::Release);CHECK(q.io.lease==!side);}
 {Fixture q;q.io.scanDuration=1;CHECK(q.core.configure(profile()));CHECK(q.core.begin());for(int i=0;i<12;++i)q.tick();CHECK(q.io.onCalls==0);q.until(LogicPowerState::Ready);CHECK(q.core.ready());}
 for(int v:{2730,3570}){Fixture q;q.io.vdda=v;q.ready();}
 for(int v:{2729,3571}){Fixture q;q.io.vdda=v;CHECK(q.core.configure(profile()));CHECK(q.core.begin());q.until(LogicPowerState::Held);CHECK(q.core.fault()==LogicPowerFault::Packet&&q.io.onCalls==0);}
 {Fixture q;q.ready();q.core.stop();q.until(LogicPowerState::Release);q.io.inject=q.io.ioCount+1;q.io.fault=3;q.tick();CHECK(q.core.state()==LogicPowerState::Held&&!q.core.stoppedVerified()&&!q.io.lease);}
 // Explore every external operation in a complete reference cycle. Fake errors
 // may occur AFTER a side effect. Uncertain release cannot undo a prior cut;
 // it must remain unverified. Expected epoch changes at GPIO boundaries are legal.
 Fixture baseline;baseline.ready();baseline.core.stop();baseline.until(LogicPowerState::Off);const unsigned ops=baseline.io.ioCount;
 for(unsigned at=1;at<=ops;++at)for(int f=1;f<=6;++f){
  Fixture q;q.io.inject=at;q.io.fault=f;CHECK(q.core.configure(profile()));CHECK(q.core.begin());
  bool askedStop=false;for(unsigned i=0;i<2400&&q.core.state()!=LogicPowerState::Held;++i){q.tick();if(q.core.ready()&&!askedStop){q.core.stop();askedStop=true;}if(askedStop&&q.core.state()==LogicPowerState::Off)break;}
  CHECK(!q.core.ready());if(q.core.state()==LogicPowerState::Held){CHECK(!q.core.stoppedVerified());auto n=q.io.ioCount;for(int i=0;i<5;++i)q.tick();CHECK(q.io.ioCount==n);}
 }
 std::cout<<"{\"scenarios\":"<<cases<<",\"assertions\":"<<checks<<",\"reference_IO_operations\":"<<ops<<",\"effects_mocked\":true}\n";
}
