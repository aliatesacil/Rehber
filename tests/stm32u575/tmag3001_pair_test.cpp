#include "../../firmware/sensors/Tmag3001Pair.h"
#include <array>
#include <cassert>
#include <cstring>
#include <iostream>
#include <vector>
#include <functional>
using namespace rehber::sensor;
using Driver=Tmag3001Pair;using S=Driver::State;using E=Driver::Error;
struct Op{bool write;uint8_t a,r,v;unsigned n;};
struct Fake final:TmagPairIo{
 uint32_t tick=0;bool avail=true;unsigned calls=0,failAt=0,delay=0;
 std::array<std::array<uint8_t,29>,2> regs{};std::array<bool,2> triggered{};std::array<uint32_t,2> ready{};
 int16_t xs[2]{-1234,2345},zs[2]{12345,-23456};std::vector<Op> ops;
 bool neverReady=false,badCopy=false,badDiag=false;
 Fake(){for(auto& r:regs){r[13]=0;r[14]=0x49;r[15]=0x54;r[24]=0x10;}}
 uint32_t now()const override{return tick;}bool available()const override{return avail;}
 unsigned index(uint8_t a){assert(a==0x34||a==0x37);return a==0x34?0:1;}
 bool start(Op op){ops.push_back(op);++calls;tick+=delay;return calls!=failAt;}
 void convert(unsigned i){if(triggered[i]&&!neverReady&&uint32_t(tick-ready[i])<0x80000000u){regs[i][24]=uint8_t(((((regs[i][24]>>5)+1)&7)<<5)|1);triggered[i]=false;}}
 bool read(uint8_t a,uint8_t r,uint8_t* out,unsigned n)override{
  unsigned i=index(a);assert((r==13&&n==3)||(r==0&&n==1)||(r<=12&&n==1)||(r==24&&n==1)||(r==18&&n==7)||(r==28&&n==1));
  if(!start({false,a,r,0,n})){std::memset(out,0xfa,n);return false;}
  convert(i);
  if(r==18){uint16_t x=uint16_t(xs[i]),z=uint16_t(zs[i]);uint8_t b[]={uint8_t(x>>8),uint8_t(x),0xaa,0xbb,uint8_t(z>>8),uint8_t(z),uint8_t(regs[i][24]^(badCopy?0x20:0))};std::memcpy(out,b,7);}
  else if(r==28)out[0]=badDiag?6:0x10;
  else std::memcpy(out,regs[i].data()+r,n);
  return true;
 }
 bool write(uint8_t a,uint8_t r,uint8_t v)override{
  unsigned i=index(a);assert(r<=12||r==24||r==0x81);
  if(!start({true,a,r,v,1}))return false;
  if(r==24)regs[i][24]&=uint8_t(~v);
  else if(r==0x81){assert(v==0x10);assert(regs[i][0]==0x14&&regs[i][1]==0x10&&regs[i][2]==0x50&&regs[i][3]==0&&regs[i][7]==0&&regs[i][8]==1);triggered[i]=true;ready[i]=tick+2;}
  else {regs[i][r]=v;if(r==1&&v==0x11)triggered[i]=false;}
  return true;
 }
};
unsigned groups=0;
void step(Driver& d,Fake& f,unsigned advance=1){unsigned before=f.calls;d.poll();assert(f.calls-before<=1);if(!d.terminal())assert(!d.value().valid);f.tick+=advance;}
void finish(Driver& d,Fake& f){for(unsigned i=0;i<2000&&!d.terminal();++i)step(d,f);assert(d.terminal());}
// Wait for an exact state without counting the other states as occurrences.
void until(Driver& d,Fake& f,S s){for(unsigned i=0;i<1000&&d.state()!=s;++i){step(d,f);assert(!d.terminal());}assert(d.state()==s);}
int main(){
 std::vector<Op> good;
 {Fake f;Driver d(f);assert(!d.value().valid);assert(d.begin());assert(!d.begin());finish(d,f);assert(d.state()==S::Done&&d.error()==E::None&&d.value().fresh(f.tick));assert(d.sleepAttemptedMask()==3&&d.sleepAcknowledgedMask()==3);assert(d.value().sensor[0].x==-1234&&d.value().sensor[1].z==-23456);assert(d.value().sensor[0].counter==1);assert(!d.value().fresh(d.value().sensor[0].triggerAt+21));good=f.ops;assert(d.begin()&&!d.value().valid);finish(d,f);assert(d.value().valid&&d.value().sensor[0].counter==2);++groups;}
 // Every initial conversion counter, signed raw decoding, and tick wrap.
 for(unsigned count=0;count<8;++count)for(int16_t word:{int16_t(-32767),int16_t(-1),int16_t(0),int16_t(1),int16_t(32766)}){
  Fake f;f.tick=0xffffffe0u;f.regs[0][24]=f.regs[1][24]=uint8_t(count<<5);f.xs[0]=word;f.zs[1]=word;Driver d(f);assert(d.begin());finish(d,f);assert(d.value().fresh(f.tick)&&d.value().sensor[0].counter==((count+1)&7));assert(d.value().sensor[0].x==word&&d.value().sensor[1].z==word);++groups;
 }
 // Fail every transaction along a successful path, including both cleanup writes.
 for(unsigned n=1;n<=good.size();++n){Fake f;f.failAt=n;Driver d(f);assert(d.begin());finish(d,f);bool wake=(!good[n-1].write&&good[n-1].r==13&&(n==1||good[n-2].r==24));
  if(wake)assert(d.value().valid);else assert(d.state()==S::Failed&&!d.value().valid);
  assert(d.sleepAttemptedMask()==3);++groups;
 }
 // Device identity and retained framing are rejected before conversions.
 for(unsigned device=0;device<2;++device)for(unsigned variant=0;variant<5;++variant){Fake f;if(variant<2)f.regs[device][13]=variant==0?8:1;else f.regs[device][0]=uint8_t(variant==2?0x80:variant==3?1:2);Driver d(f);assert(d.begin());finish(d,f);assert(!d.value().valid&&d.sleepAttemptedMask()==3);for(auto o:f.ops)assert(o.r!=0x81);++groups;}
 // Configuration readback mismatch, including the address latch.
 for(unsigned reg:{1u,0u,2u,3u,7u,8u,9u,10u,11u,12u}){Fake f;Driver d(f);assert(d.begin());for(unsigned i=0;i<1000;++i){if(d.state()==S::Verify&&f.ops.back().r==reg){f.regs[0][reg]^=0x40;break;}step(d,f);}finish(d,f);assert(d.error()==E::Readback&&!d.value().valid);++groups;}
 for(unsigned device=0;device<2;++device)for(int16_t word:{INT16_MIN,INT16_MAX})for(bool axis:{false,true}){Fake f;if(axis)f.xs[device]=word;else f.zs[device]=word;Driver d(f);assert(d.begin());finish(d,f);assert(d.error()==E::Overflow&&!d.value().valid&&d.sleepAttemptedMask()==3);++groups;}
 for(unsigned kind=0;kind<3;++kind){Fake f;f.neverReady=kind==0;f.badCopy=kind==1;f.badDiag=kind==2;Driver d(f);assert(d.begin());finish(d,f);assert(!d.value().valid&&d.sleepAttemptedMask()==3);++groups;}
 // Inject reset, diagnostic, reserved-bit and conversion counter drift.
 for(uint8_t flag:{uint8_t(0x10),uint8_t(2),uint8_t(4),uint8_t(8),uint8_t(0x40)}){Fake f;Driver d(f);assert(d.begin());until(d,f,S::Wait);f.triggered[0]=false;f.regs[0][24]=uint8_t(0x21|flag);finish(d,f);assert(!d.value().valid);++groups;}
 // Cancellation at every reachable phase, no published partial pair.
 std::vector<S> states={S::Wake,S::WakeWait,S::Identity,S::Framing,S::Configure,S::Verify,S::ClearPor,S::Baseline,S::Trigger,S::Wait,S::Copy,S::Audit,S::Diagnostic,S::Sleep};
 for(S state:states){Fake f;Driver d(f);assert(d.begin());until(d,f,state);d.cancel();assert(!d.value().valid);finish(d,f);assert(d.error()==E::Cancelled&&d.sleepAttemptedMask()==3&&!d.value().valid);++groups;}
 {Fake f;Driver d(f);assert(d.begin());f.avail=false;finish(d,f);assert(d.error()==E::Deadline&&d.sleepAttemptedMask()==0&&!d.value().valid);++groups;}
 {Fake f;Driver d(f);assert(d.begin());until(d,f,S::Sleep);f.avail=false;d.cancel();for(unsigned i=0;i<100;++i){d.cancel();step(d,f);}assert(d.terminal()&&!d.value().valid&&d.error()==E::Cancelled);++groups;}
 {Fake f;Driver d(f);assert(d.begin());until(d,f,S::Trigger);step(d,f);f.tick+=6;unsigned calls=f.calls;step(d,f);assert(d.state()==S::Sleep&&f.calls==calls);finish(d,f);assert(d.error()==E::Deadline);++groups;}
 {Fake f;Driver d(f);assert(d.begin());until(d,f,S::Sleep);step(d,f);f.delay=30;finish(d,f);assert(!d.value().valid&&d.error()==E::Deadline);++groups;}
 {Fake f;Driver d(f);assert(d.begin());until(d,f,S::Audit);f.tick+=21;finish(d,f);assert(!d.value().valid&&d.error()==E::Deadline);++groups;}
 // No autonomous retry, traffic, or retained publication after cancellation.
 {Fake f;Driver d(f);assert(d.begin());finish(d,f);unsigned calls=f.calls;for(unsigned i=0;i<100;++i)step(d,f);assert(f.calls==calls);d.cancel();assert(!d.value().valid&&f.calls==calls);++groups;}
 // Unavailable shared bus during the burst must expire without partial output.
 {Fake f;Driver d(f);assert(d.begin());until(d,f,S::Copy);f.avail=false;for(unsigned i=0;i<22;++i)step(d,f);assert(!d.value().valid&&d.state()==S::Sleep);f.avail=true;finish(d,f);assert(d.sleepAttemptedMask()==3);++groups;}
 // Delayed first trigger transaction cannot permit an over-skew second trigger.
 {Fake f;Driver d(f);assert(d.begin());until(d,f,S::Trigger);f.delay=6;step(d,f);unsigned calls=f.calls;f.delay=0;step(d,f);assert(f.calls==calls&&d.state()==S::Sleep);finish(d,f);assert(!d.value().valid);++groups;}
 // Successful command sequence must contain only two conversion triggers and
 // end in independent sleeps, with no sleep readback that would wake a chip.
 // Datasheet-derived on-wire oracle, independent of the driver's private table.
 std::vector<Op> expected;
 for(uint8_t a:{uint8_t(0x34),uint8_t(0x37)}){
  expected.push_back({false,a,13,0,3});expected.push_back({false,a,13,0,3});expected.push_back({false,a,0,0,1});
  const uint8_t commands[][2]={{1,16},{0,20},{2,80},{3,0},{7,0},{8,1},{9,0},{10,0},{11,0},{12,uint8_t((a<<1)|1)}};
  for(const auto& c:commands){expected.push_back({true,a,c[0],c[1],1});expected.push_back({false,a,c[0],0,1});}
  expected.push_back({true,a,24,16,1});expected.push_back({false,a,24,0,1});
 }
 expected.push_back({true,0x34,0x81,16,1});expected.push_back({true,0x37,0x81,16,1});
 for(uint8_t a:{uint8_t(0x34),uint8_t(0x37)}){expected.push_back({false,a,24,0,1});expected.push_back({false,a,18,0,7});expected.push_back({false,a,24,0,1});expected.push_back({false,a,28,0,1});}
 expected.push_back({true,0x34,1,17,1});expected.push_back({true,0x37,1,17,1});
 assert(expected.size()==good.size());for(unsigned i=0;i<good.size();++i){const auto& a=expected[i];const auto& b=good[i];assert(a.write==b.write&&a.a==b.a&&a.r==b.r&&a.v==b.v&&a.n==b.n);}++groups;
 unsigned triggers=0;for(auto o:good)if(o.r==0x81)++triggers;assert(triggers==2);
 assert(good.size()>2&&good[good.size()-2].write&&good.back().write&&good[good.size()-2].a==0x34&&good.back().a==0x37&&good.back().r==1&&good.back().v==0x11);++groups;
 std::cout<<"{\"scenarios\":"<<groups<<",\"successful_path_transactions\":"<<good.size()<<",\"physical_test\":false}\n";
}
