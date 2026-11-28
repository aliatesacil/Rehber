#include <cstdint>
#include <cstring>
#include <iostream>
#include <vector>
#include <algorithm>
#include "../../firmware/stm32u575/RehberU575HealthIsolate/Stm32HealthRailIo.h"
using namespace rehber::health;
static unsigned cases=0,checks=0;
#define CHECK(v) do{++checks;if(!(v)){std::cerr<<__LINE__<<": "<<#v<<"\n";std::abort();}}while(0)
struct Fake {
 uint32_t now=0,generation=1;uint16_t factory=6000;bool enabled=true,locked=false,poisoned=false;
 unsigned conversions=0,starts=0,waits=0,stops=0,invalidations=0,unlocks=0,configurations=0;
 unsigned at=0,pass=0,delayEach=0;int fault=0;bool reenter=false,faultSecond=false,shiftedDummy=false;
 std::vector<uint16_t> values;std::vector<RailInput> inputs;RailInput current{};
 Fake(){for(auto v:{6000,4915,10376,6000})for(unsigned i=0;i<5;++i)values.push_back(uint16_t(v));}
 bool activeFault()const{return at==conversions&&(!faultSecond||pass==2);}
 bool available()const{return enabled&&!locked&&!poisoned;}
 bool lock(){if(!available())return false;++conversions;pass=0;if(activeFault()&&fault==1)return false;locked=true;return true;}
 void unlock(){++unlocks;locked=false;}
 void poison(){poisoned=true;}
 uint32_t nowMs()const{return now;}
 bool configure(RailInput in){++configurations;current=in;inputs.push_back(in);return !(activeFault()&&fault==2);}
 bool start(){++starts;++pass;return !(activeFault()&&fault==3);}
 bool wait();
 uint32_t value(){if(shiftedDummy&&pass==1)return 16382;return activeFault()&&fault==8?16383:values[(conversions-1)%20];}
 bool stop(){++stops;return !(activeFault()&&fault==5);}
 bool stillValid()const{return enabled&&!poisoned&&!(activeFault()&&fault==6);}
};
static Fake* backend=nullptr;
bool Rehber_HealthAdcAvailable(){return backend->available();}
uint16_t Rehber_HealthAdcFactory14(){return backend->factory;}
bool Rehber_HealthAdcSample(RailInput in,uint16_t& raw){return singleHealthAdc(*backend,in,raw);}
extern "C" uint32_t Rehber_TransportNow(){return backend->now;}
extern "C" uint32_t Rehber_VitalsMotionEpoch(){return backend->generation;}
extern "C" void Rehber_VitalsInvalidateReading(){++backend->invalidations;}
bool Fake::wait(){
 ++waits;now+=delayEach;
 if(reenter){uint16_t nested=999;CHECK(!Rehber_HealthAdcSample(RailInput::Logic,nested));CHECK(nested==0);}
 if(activeFault()){
  if(fault==7)now+=6;
  if(fault==9)enabled=false;
  if(fault==10)++generation;
 }
 return !(activeFault()&&fault==4);
}
struct Fixture {
 Fake f;Stm32HealthRailIo io;HealthRailMonitor monitor{io};
 Fixture(){++cases;backend=&f;}
 void poll(unsigned dt=1){auto n=f.conversions;f.now+=dt;monitor.poll();CHECK(f.conversions<=n+1);}
 void finish(){for(unsigned i=0;i<20&&!monitor.failed();++i)poll();}
};
static void empty(const HealthRailSnapshot& s){CHECK(s.nominalLogicMv==0&&s.nominalLedMv==0&&s.nominalVddaMv==0&&s.epoch==0&&s.sequence==0&&s.scanStartedAtMs==0&&s.publishedAtMs==0&&s.rawLogic==0&&s.rawLed==0&&s.rawReferenceBefore==0&&s.rawReferenceAfter==0);}
int main(){
 {++cases;alignas(2) volatile uint8_t bytes[4]={0,0x70,0x17,0};CHECK(readFactoryReference14(bytes+1)==6000);CHECK(readFactoryReference14(nullptr)==0);bytes[1]=255;bytes[2]=255;CHECK(readFactoryReference14(bytes+1)==65535);}

 {Fixture q;for(unsigned i=0;i<4;++i)q.poll();CHECK(q.f.conversions==0);HealthRailSnapshot s;s.sequence=12;CHECK(!q.monitor.take(s));empty(s);}
 {Fixture q;CHECK(q.monitor.begin());CHECK(!q.monitor.begin());q.finish();CHECK(q.monitor.pending()&&!q.monitor.busy());CHECK(q.f.conversions==20&&q.f.starts==40&&q.f.stops==40&&q.f.unlocks==20);
  std::vector<RailInput> expected;for(auto in:{RailInput::Reference,RailInput::Logic,RailInput::Led,RailInput::Reference})for(unsigned i=0;i<5;++i)expected.push_back(in);CHECK(q.f.inputs==expected);
  HealthRailSnapshot s;CHECK(q.monitor.take(s));CHECK(s.nominalLogicMv==1800&&s.nominalLedMv==3800&&s.nominalVddaMv==3000);CHECK(s.rawLogic==4915&&s.rawLed==10376&&s.epoch==1&&s.sequence==1&&s.scanStartedAtMs==0&&s.publishedAtMs==20);
  CHECK(!q.monitor.take(s));empty(s);CHECK(q.monitor.begin());q.finish();CHECK(q.monitor.take(s));CHECK(s.sequence==2);}
 // Every conversion, including dummy/discarded ones, may fail: no partial result.
 for(unsigned at=1;at<=20;++at)for(int fault=1;fault<=10;++fault){
  Fixture q;q.f.at=at;q.f.fault=fault;CHECK(q.monitor.begin());q.finish();CHECK(q.monitor.failed());CHECK(q.f.invalidations>0);CHECK(!q.f.locked);
  if(fault==5)CHECK(q.f.poisoned);
  HealthRailSnapshot s;s.sequence=999;CHECK(!q.monitor.take(s));empty(s);auto n=q.f.conversions;for(unsigned i=0;i<3;++i)q.poll();CHECK(q.f.conversions==n);CHECK(!q.monitor.begin());
 }
 // The retained conversion must fail just as strictly as the discarded one.
 for(unsigned at=1;at<=20;++at)for(int fault=3;fault<=10;++fault){Fixture q;q.f.at=at;q.f.fault=fault;q.f.faultSecond=true;CHECK(q.monitor.begin());q.finish();CHECK(q.monitor.failed());CHECK(!q.f.locked);HealthRailSnapshot s;CHECK(!q.monitor.take(s));empty(s);if(fault==5)CHECK(q.f.poisoned);}
 {Fixture q;q.f.shiftedDummy=true;CHECK(q.monitor.begin());q.finish();HealthRailSnapshot s;CHECK(q.monitor.take(s));CHECK(s.nominalLogicMv==1800&&s.nominalLedMv==3800);}
 {Fixture q;q.f.delayEach=3;uint16_t raw=999;CHECK(!Rehber_HealthAdcSample(RailInput::Logic,raw));CHECK(raw==0&&q.f.stops==2&&!q.f.locked);}
 {Fixture q;q.f.now=UINT32_MAX-2;q.f.delayEach=2;uint16_t raw=999;CHECK(Rehber_HealthAdcSample(RailInput::Reference,raw));CHECK(raw==6000&&q.f.stops==2&&!q.f.locked);}
 for(int fault:{2,3,4,5,6,7,8}){Fixture q;q.f.at=1;q.f.fault=fault;uint16_t raw=99;CHECK(!Rehber_HealthAdcSample(RailInput::Logic,raw));CHECK(raw==0&&!q.f.locked);CHECK(q.f.stops==unsigned(fault!=2));CHECK(q.f.waits==unsigned(fault!=2&&fault!=3));if(fault==5){CHECK(q.f.poisoned);auto n=q.f.conversions;CHECK(!Rehber_HealthAdcSample(RailInput::Logic,raw));CHECK(q.f.conversions==n);}}
 for(unsigned bad:{0u,16383u,65535u}){Fixture q;q.f.factory=uint16_t(bad);CHECK(!q.monitor.begin());CHECK(q.monitor.fault()==RailAdcFault::Factory);CHECK(q.f.conversions==0);}
 for(uint32_t bad:{0u,UINT32_MAX}){Fixture q;q.f.generation=bad;CHECK(!q.monitor.begin());CHECK(q.monitor.fault()==RailAdcFault::Epoch);CHECK(q.f.conversions==0);}
 {Fixture q;q.f.enabled=false;CHECK(!q.monitor.begin());CHECK(q.monitor.fault()==RailAdcFault::Unavailable);}
 {Fixture q;CHECK(q.monitor.begin());q.poll(11);CHECK(q.monitor.fault()==RailAdcFault::ServiceGap);CHECK(q.f.conversions==0);}
 {Fixture q;CHECK(q.monitor.begin());for(unsigned i=0;i<6;++i)q.poll(10);CHECK(q.monitor.fault()==RailAdcFault::ScanTimeout);CHECK(q.f.conversions==5);}
 {Fixture q;CHECK(q.monitor.begin());q.f.reenter=true;q.finish();CHECK(q.monitor.pending());CHECK(q.f.conversions==20);}
 {Fixture q;q.f.now=UINT32_MAX-10;CHECK(q.monitor.begin());q.finish();HealthRailSnapshot s;CHECK(q.monitor.take(s));CHECK(uint32_t(s.publishedAtMs-s.scanStartedAtMs)==20);}
 {Fixture q;CHECK(q.monitor.begin());q.finish();q.f.now+=26;HealthRailSnapshot s;CHECK(!q.monitor.take(s));empty(s);CHECK(q.monitor.fault()==RailAdcFault::Stale);}
 {Fixture q;CHECK(q.monitor.begin());q.finish();q.f.now+=26;q.monitor.poll();CHECK(q.monitor.fault()==RailAdcFault::Stale);}
 {Fixture q;CHECK(q.monitor.begin());q.finish();++q.f.generation;HealthRailSnapshot s;CHECK(!q.monitor.take(s));empty(s);CHECK(q.monitor.fault()==RailAdcFault::Epoch);}
 {Fixture q;CHECK(q.monitor.begin());for(unsigned i=0;i<7;++i)q.poll();q.monitor.cancel();CHECK(!q.monitor.busy()&&!q.monitor.pending());auto n=q.f.conversions;q.poll();CHECK(q.f.conversions==n);CHECK(q.monitor.begin());}
 {Fixture q;CHECK(q.monitor.begin());q.finish();q.monitor.cancel();HealthRailSnapshot s;s.sequence=999;CHECK(!q.monitor.take(s));empty(s);}
 for(unsigned difference:{16u,17u}){Fixture q;q.f.values[2]=uint16_t(6000+difference);CHECK(q.monitor.begin());q.finish();CHECK(q.monitor.failed()==(difference==17));if(difference==17)CHECK(q.monitor.fault()==RailAdcFault::Spread);}
 for(unsigned difference:{60u,61u}){Fixture q;for(unsigned i=15;i<20;++i)q.f.values[i]=uint16_t(6000+difference);CHECK(q.monitor.begin());q.finish();CHECK(q.monitor.failed()==(difference==61));if(difference==61)CHECK(q.monitor.fault()==RailAdcFault::ReferenceDrift);}
 for(unsigned ref:{0u,1u,4999u,7000u}){Fixture q;for(unsigned i=0;i<5;++i)q.f.values[i]=uint16_t(ref);for(unsigned i=15;i<20;++i)q.f.values[i]=uint16_t(ref);CHECK(q.monitor.begin());q.finish();CHECK(q.monitor.fault()==RailAdcFault::ReferenceRange);}
 {Fixture q;for(unsigned i=0;i<5;++i)q.f.values[i]=4999;for(unsigned i=15;i<20;++i)q.f.values[i]=5001;CHECK(q.monitor.begin());q.finish();CHECK(q.monitor.fault()==RailAdcFault::ReferenceRange);}
 {Fixture q;for(unsigned i=5;i<15;++i)q.f.values[i]=0;CHECK(q.monitor.begin());q.finish();HealthRailSnapshot s;CHECK(q.monitor.take(s));CHECK(s.nominalLogicMv==0&&s.nominalLedMv==0);}
 {Fixture q;for(unsigned i=0;i<20;++i)if(i%5==0)q.f.values[i]=100;CHECK(q.monitor.begin());q.finish();HealthRailSnapshot s;CHECK(q.monitor.take(s));CHECK(s.nominalLogicMv==1800&&s.nominalLedMv==3800);}
 {Fixture q;uint16_t raw=999;CHECK(!Rehber_HealthAdcSample(static_cast<RailInput>(99),raw));CHECK(raw==0&&q.f.conversions==0);}
 std::cout<<"{\"scenarios\":"<<cases<<",\"assertions\":"<<checks<<",\"conversion_failpoints\":20,\"HAL_effects_mocked\":true}\n";
}
