#include <cassert>
#include <cstdio>
#include <cstring>
#include <functional>
#include <iostream>
#include "../../firmware/stm32u575/RehberU575HealthIsolate/Stm32MotionSession.h"
using namespace rehber::health;
static unsigned checks=0,cases=0;
#define CHECK(x) do{++checks;if(!(x)){std::cerr<<__LINE__<<": "<<#x<<"\n";std::abort();}}while(0)
struct Owner {bool lease=true;bool vitalsPreReady()const{return lease;}};
static bool pins=true;static unsigned invalidations=0;static uint32_t epoch=1;
extern "C" bool Rehber_VitalsMotionPinsReady(){return pins;}
extern "C" void Rehber_VitalsInvalidateReading(){++invalidations;}
extern "C" uint32_t Rehber_VitalsMotionEpoch(){return epoch;}
struct Grant:MotionGrant{bool live=true;bool motionGranted()const override{return live;}};
struct Backend:MotionBusBackend{
 bool idle=true,ok=true,afterIdle=true;uint32_t now=0,delay=0;unsigned reads=0,writes=0;uint8_t regs[256]{};
 std::function<void()> during;
 bool ready()const override{return idle;}
 uint32_t nowMs()const override{return now;}
 bool read(uint8_t reg,uint8_t*b,size_t n)override{
  ++reads;idle=false;
  if(reg==0x21&&(regs[reg]&0x40))regs[reg]=0;
  if(reg==0x28){for(size_t i=0;i<n;++i)b[i]=(i&1)?0:4;}
  else for(size_t i=0;i<n;++i)b[i]=regs[reg+i];
  if(during){during();}now+=delay;idle=afterIdle;return ok;
 }
 bool write(uint8_t reg,uint8_t v)override{++writes;idle=false;regs[reg]=v;if(during){during();}now+=delay;idle=afterIdle;return ok;}
};
static Backend* current=nullptr;static MotionBusAccess* access=nullptr;
extern "C" uint32_t Rehber_TransportNow(){return current->now;}
bool Rehber_MotionRegisterRead(const MotionGrant& g,uint8_t r,uint8_t*b,size_t n){return access->read(g,r,b,n);}
bool Rehber_MotionRegisterWrite(const MotionGrant& g,uint8_t r,uint8_t v){return access->write(g,r,v);}
struct Fixture{
 Backend bus;MotionBusAccess port{bus};Owner owner;Stm32MotionSession<Owner> session{owner};
 Fixture(){++cases;pins=true;invalidations=0;epoch=1;current=&bus;access=&port;bus.regs[0x0f]=0x44;bus.regs[0x2f]=2;}
 void tick(bool cancel=false){auto before=bus.reads+bus.writes;++bus.now;session.poll(cancel);CHECK(bus.reads+bus.writes<=before+1);}
 void batch(){CHECK(session.begin());for(unsigned i=0;i<220;++i)tick();}
};
int main(){
 // Exhaustive register/count and write-value bounds, separately specified fixture.
 for(unsigned r=0;r<256;++r)for(unsigned n=0;n<8;++n){
  ++cases;Backend b;MotionBusAccess p(b);Grant g;uint8_t out[8];std::memset(out,0xaa,8);
  const bool want=(n==1&&(r==15||(r>=32&&r<=37)||r==46||r==47))||(n==6&&r==40);
  CHECK(p.read(g,uint8_t(r),out,n)==want);CHECK(b.reads==unsigned(want));
  if(n&&n<=6&&!want)for(unsigned i=0;i<n;++i)CHECK(out[i]==0);
  for(unsigned i=(n<=6?n:0);i<8;++i)CHECK(out[i]==0xaa);
 }
 for(unsigned r=0;r<256;++r)for(unsigned v=0;v<256;++v){
  ++cases;Backend b;MotionBusAccess p(b);Grant g;
  bool want=(r==32&&(v==0||v==83))||(r==33&&(v==64||v==12))||(r>=34&&r<=37&&v==0)||(r==46&&(v==0||v==192));
  CHECK(p.write(g,uint8_t(r),uint8_t(v))==want);CHECK(b.writes==unsigned(want));
 }
 for(unsigned fault=0;fault<7;++fault)for(bool write:{false,true}){
  ++cases;Backend b;MotionBusAccess p(b);Grant g;uint8_t out[6];std::memset(out,0xaa,6);
  if(fault==0)g.live=false;
  if(fault==1)b.idle=false;
  if(fault==2)b.ok=false; // backend may already have copied partial data
  if(fault==3)b.during=[&]{g.live=false;};
  if(fault==4)b.afterIdle=false;
  if(fault==5)b.delay=6;
  if(fault==6){b.now=UINT32_MAX-2;b.delay=6;}
  CHECK(!(write?p.write(g,0x20,0x53):p.read(g,0x28,out,6)));
  CHECK(b.reads+b.writes==(fault<2?0u:1u));
  if(!write)for(auto q:out)CHECK(q==0);
 }
 {++cases;Backend b;MotionBusAccess p(b);Grant g;uint8_t v=8;CHECK(!p.read(g,15,nullptr,1));CHECK(b.reads==0);b.now=UINT32_MAX-2;b.delay=5;CHECK(p.read(g,15,&v,1));CHECK(v==0);}
 for(bool write:{false,true}){
  ++cases;Backend b;MotionBusAccess p(b);Grant g;uint8_t out[6];unsigned nested=0;
  b.during=[&]{++nested;CHECK(!p.read(g,0x28,out,6));CHECK(!p.write(g,0x20,0));};
  CHECK(write?p.write(g,0x20,0x53):p.read(g,0x28,out,6));CHECK(nested==1);CHECK(b.reads+b.writes==1);
 }
 {Fixture f;for(unsigned i=0;i<5;++i)f.tick();CHECK(f.bus.reads+f.bus.writes==0);MotionBatch out;out.count=8;CHECK(!f.session.take(out));CHECK(out.count==0);}
 {Fixture f;f.batch();MotionBatch out;CHECK(f.session.take(out));CHECK(out.count==1&&out.session==1&&out.samples[0].sequence==1);CHECK(out.samples[0].rawX==4);CHECK(!f.session.begin());
  f.session.stop();for(unsigned i=0;i<4;++i)f.tick();CHECK(f.session.stoppedVerified());CHECK(f.bus.regs[0x20]==0&&f.bus.regs[0x2e]==0);CHECK(f.session.begin());}
 for(unsigned kind=0;kind<4;++kind){Fixture f;f.batch();unsigned old=invalidations;MotionBatch prior;CHECK(f.session.take(prior));
  if(kind==0)f.owner.lease=false;
  if(kind==1)pins=false;
  if(kind==2)f.bus.ok=false;
  if(kind==3)f.bus.regs[0x2f]=0x42;
  for(unsigned i=0;i<30&&!f.session.failed();++i)f.tick();
  CHECK(f.session.failed());CHECK(invalidations>old);MotionBatch out;out.count=8;CHECK(!f.session.take(out));CHECK(out.count==0);
  auto count=f.bus.reads+f.bus.writes;for(unsigned i=0;i<10;++i)f.tick();CHECK(f.bus.reads+f.bus.writes==count);
 }
 {Fixture f;f.batch();MotionBatch out;f.owner.lease=false;CHECK(!f.session.take(out));CHECK(out.count==0);CHECK(f.session.failed());CHECK(invalidations>1);}
 {Fixture f;f.batch();f.tick(true);for(unsigned i=0;i<9;++i)f.tick(true);CHECK(f.session.stoppedVerified());auto count=f.bus.reads+f.bus.writes;f.tick(true);CHECK(f.bus.reads+f.bus.writes==count);}
 {Fixture f;f.batch();f.owner.lease=false;f.tick(true);CHECK(f.session.failed());f.owner.lease=true;auto count=f.bus.reads+f.bus.writes;for(unsigned i=0;i<10;++i)f.tick(true);CHECK(f.bus.reads+f.bus.writes==count);CHECK(f.session.failed());f.session.stop();for(unsigned i=0;i<4;++i)f.tick(true);CHECK(f.session.stoppedVerified());}
 {Fixture f;Stm32MotionIo<Owner> io(f.owner);uint8_t out[6];std::memset(out,0xaa,6);CHECK(!io.read(0x18,0x28,out,6));for(auto v:out)CHECK(v==0);CHECK(!io.write(0x55,0x20,0));CHECK(f.bus.reads+f.bus.writes==0);CHECK(invalidations==2);}
 {Fixture f;f.batch();++epoch;MotionBatch out;CHECK(!f.session.take(out));CHECK(out.count==0);CHECK(f.session.failed());f.session.stop();for(unsigned i=0;i<4;++i)f.tick();CHECK(f.session.stoppedVerified());CHECK(f.session.begin());}
 {Fixture f;f.bus.during=[] {++epoch;};CHECK(f.session.begin());f.tick();CHECK(f.session.failed());CHECK(f.session.fault()==MotionFault::Unauthorized);}
 for(uint32_t bad:{0u,UINT32_MAX}){Fixture f;epoch=bad;CHECK(!f.session.begin());CHECK(f.bus.reads+f.bus.writes==0);}
 std::cout<<"{\"scenarios\":"<<cases<<",\"assertions\":"<<checks<<",\"HAL_effects_mocked\":true}\n";
}
