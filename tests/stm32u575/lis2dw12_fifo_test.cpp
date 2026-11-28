#include "../../firmware/health/Lis2dw12Fifo.h"
#include <array>
#include <deque>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
using namespace rehber::health;
static unsigned checks=0,cases=0;
#define CHECK(x) do{++checks;if(!(x)){std::fprintf(stderr,"line%d %s\n",__LINE__,#x);std::abort();}}while(0)
struct Model:MotionIo {
 uint32_t t=0;bool grant=true,resetStuck=false,overrun=false,autoData=true,badData=false,overrunAfterCopy=false,corruptAfterCopy=false;
 unsigned ops=0,failAt=0,revokeAt=0,delayAt=0,badReadAt=0;uint8_t identity=0x44,corruptReg=0xff;
 std::array<uint8_t,64> regs{};std::deque<std::array<uint8_t,6>> fifo;
 uint32_t resetTime=0;unsigned produced=0,consumed=0;uint8_t statusOverride=0;
 Model(){regs[0x21]=4;}
 uint32_t nowMs()const override{return t;}
 bool authorized()const override{return grant;}
 bool op(){++ops;if(revokeAt==ops)grant=false;if(delayAt==ops)t+=6;return ops!=failAt;}
 void step(unsigned ms=1){for(unsigned i=0;i<ms;++i){++t;if(autoData&&regs[0x20]==0x53&&regs[0x2e]==0xc0&&t%10==0){push();}}}
 void push(){
  std::array<uint8_t,6> b{};int16_t vals[3]={int16_t((produced%100)*4),-16384,32764};++produced;
  for(unsigned i=0;i<3;++i){auto u=uint16_t(vals[i]);b[2*i]=uint8_t(u);b[2*i+1]=uint8_t(u>>8);}if(badData)b[0]|=1;
  if(fifo.size()==32){fifo.pop_front();overrun=true;}fifo.push_back(b);
 }
 bool read(uint8_t address,uint8_t reg,uint8_t*out,size_t n)override{
  CHECK(address==0x19);if(!op()){if(reg==0x28&&n==6){out[0]=0xfc;out[1]=0x7f;out[2]=0;}return false;}
  if(reg==0x28&&n==6){CHECK(!fifo.empty());auto b=fifo.front();fifo.pop_front();++consumed;for(unsigned i=0;i<6;++i)out[i]=b[i];if(overrunAfterCopy)overrun=true;if(corruptAfterCopy)regs[0x25]=0x10;return true;}
  CHECK(n==1&&reg<64);
  if(reg==0x0f)*out=identity;
  else if(reg==0x2f)*out=statusOverride?statusOverride:uint8_t(fifo.size()|(overrun?0x40:0));
  else{if(reg==0x21&&(regs[reg]&0x40)&&!resetStuck&&uint32_t(t-resetTime)>=2){regs.fill(0);regs[0x21]=4;}*out=regs[reg];}
  if(reg==corruptReg||ops==badReadAt)*out^=1;
  return true;
 }
 bool write(uint8_t address,uint8_t reg,uint8_t v)override{
  CHECK(address==0x19);CHECK(reg==0x20||reg==0x21||reg==0x22||reg==0x23||reg==0x24||reg==0x25||reg==0x2e);
  if(!op())return false;
  regs[reg]=v;
  if(reg==0x21&&v==0x40){resetTime=t;fifo.clear();overrun=false;}
  if(reg==0x2e&&v==0){fifo.clear();overrun=false;}return true;
 }
};
void tick(Model&m,Lis2dw12Fifo&d,unsigned ms=1){m.step(ms);unsigned before=m.ops;d.poll();CHECK(m.ops-before<=1);}
void ready(Model&m,Lis2dw12Fifo&d){CHECK(d.begin());for(unsigned i=0;i<500&&!d.running()&&!d.failed();++i)tick(m,d);CHECK(d.running());CHECK(m.regs[0x20]==0x53&&m.regs[0x21]==0x0c&&m.regs[0x22]==0&&m.regs[0x23]==0&&m.regs[0x24]==0&&m.regs[0x25]==0&&m.regs[0x2e]==0xc0);}
MotionBatch batch(Model&m,Lis2dw12Fifo&d){for(unsigned i=0;i<250&&!d.hasBatch()&&!d.failed();++i)tick(m,d);MotionBatch b{};CHECK(d.take(b));CHECK(b.count>0&&b.count<=8);return b;}
void noLeak(Lis2dw12Fifo&d){MotionBatch b{};b.count=8;b.samples[0].rawX=16000;CHECK(!d.take(b));CHECK(b.count==0&&b.samples[0].rawX==0);}
int main(){
 {++cases;Model m;Lis2dw12Fifo d(m);m.grant=false;CHECK(!d.begin());CHECK(m.ops==0);noLeak(d);}
 unsigned happyOps=0;
 {++cases;Model m;Lis2dw12Fifo d(m);ready(m,d);auto b=batch(m,d);CHECK(m.consumed>b.count);CHECK(b.samples[0].sequence==1);CHECK(b.samples[0].rawY==-16384&&b.samples[0].rawZ==32764);CHECK(b.samples[0].yMicroG()==-999424);CHECK(b.samples[0].zMicroG()==1998604);CHECK(b.session==1);auto b2=batch(m,d);CHECK(b2.samples[0].sequence==b.samples[b.count-1].sequence+1);happyOps=m.ops;d.requestStop();noLeak(d);for(unsigned i=0;i<8&&!d.stoppedVerified();++i)tick(m,d);CHECK(d.stoppedVerified()&&m.regs[0x20]==0&&m.regs[0x2e]==0);ready(m,d);auto c=batch(m,d);CHECK(c.session==2&&c.samples[0].sequence==1);}
 for(unsigned n=1;n<=happyOps;++n){++cases;Model m;m.failAt=n;Lis2dw12Fifo d(m);CHECK(d.begin());for(unsigned i=0;i<600&&!d.failed();++i){tick(m,d);if(d.hasBatch()){MotionBatch b;d.take(b);}}CHECK(d.failed()&&d.fault()==MotionFault::Transfer);noLeak(d);}
 for(unsigned n=1;n<=happyOps;++n){++cases;Model m;m.revokeAt=n;Lis2dw12Fifo d(m);CHECK(d.begin());for(unsigned i=0;i<600&&!d.failed();++i){tick(m,d);if(d.hasBatch()){MotionBatch b;d.take(b);}}CHECK(d.failed()&&d.fault()==MotionFault::Unauthorized);noLeak(d);}
 for(unsigned n=1;n<=happyOps;++n){++cases;Model m;m.delayAt=n;Lis2dw12Fifo d(m);CHECK(d.begin());for(unsigned i=0;i<600&&!d.failed();++i){tick(m,d);if(d.hasBatch()){MotionBatch b;d.take(b);}}CHECK(d.failed()&&d.fault()==MotionFault::SlowTransfer);noLeak(d);}
 {++cases;Model m;m.identity=0;Lis2dw12Fifo d(m);CHECK(d.begin());tick(m,d);CHECK(d.fault()==MotionFault::Identity);noLeak(d);}
 {++cases;Model m;m.resetStuck=true;Lis2dw12Fifo d(m);CHECK(d.begin());for(unsigned i=0;i<250&&!d.failed();++i)tick(m,d);CHECK(d.fault()==MotionFault::ResetTimeout);}
 for(uint8_t reg:{0x20,0x21,0x22,0x23,0x24,0x25,0x2e}){++cases;Model m;Lis2dw12Fifo d(m);ready(m,d);m.corruptReg=reg;for(unsigned i=0;i<150&&!d.failed();++i)tick(m,d);CHECK(d.failed()&&d.fault()==MotionFault::Configuration);noLeak(d);}
 {++cases;Model m;Lis2dw12Fifo d(m);ready(m,d);m.overrun=true;tick(m,d);CHECK(d.fault()==MotionFault::Overrun);noLeak(d);}
 {++cases;Model m;Lis2dw12Fifo d(m);ready(m,d);m.statusOverride=33;tick(m,d);CHECK(d.fault()==MotionFault::Malformed);}
 {++cases;Model m;Lis2dw12Fifo d(m);ready(m,d);m.badData=true;for(unsigned i=0;i<100&&!d.failed();++i)tick(m,d);CHECK(d.fault()==MotionFault::Malformed);noLeak(d);}
 {++cases;Model m;m.autoData=false;Lis2dw12Fifo d(m);ready(m,d);for(unsigned i=0;i<220&&!d.failed();++i)tick(m,d);CHECK(d.fault()==MotionFault::Stalled);}
 {++cases;Model m;Lis2dw12Fifo d(m);ready(m,d);tick(m,d,51);CHECK(d.fault()==MotionFault::ServiceGap);}
 {++cases;Model m;Lis2dw12Fifo d(m);ready(m,d);for(unsigned i=0;i<200&&!d.hasBatch();++i)tick(m,d);for(unsigned i=0;i<102&&!d.failed();++i)tick(m,d);CHECK(d.fault()==MotionFault::Unconsumed);noLeak(d);}
 {++cases;Model m;Lis2dw12Fifo d(m);ready(m,d);for(unsigned i=0;i<200&&!d.hasBatch();++i)tick(m,d);m.step(51);MotionBatch b;CHECK(!d.take(b)&&d.fault()==MotionFault::ServiceGap&&b.count==0);}
 {++cases;Model m;Lis2dw12Fifo d(m);ready(m,d);for(unsigned i=0;i<200&&!d.hasBatch();++i)tick(m,d);m.grant=false;noLeak(d);CHECK(d.fault()==MotionFault::Unauthorized);d.requestStop();tick(m,d);CHECK(!d.stoppedVerified());m.grant=true;d.requestStop();for(unsigned i=0;i<5;++i)tick(m,d);CHECK(d.stoppedVerified());}
 for(unsigned step:{1,5,10}){++cases;Model m;Lis2dw12Fifo d(m);ready(m,d);m.autoData=false;m.fifo.clear();for(unsigned i=0;i<8;++i)m.push();for(unsigned i=0;i<100&&!d.hasBatch()&&!d.failed();++i)tick(m,d,step);if(step==1){CHECK(d.hasBatch());auto b=batch(m,d);CHECK(b.count==7);}else{CHECK(d.failed()&&d.fault()==MotionFault::ScanTimeout);}noLeak(d);}
 for(bool overflow:{false,true}){++cases;Model m;Lis2dw12Fifo d(m);ready(m,d);m.overrunAfterCopy=overflow;m.corruptAfterCopy=!overflow;for(unsigned i=0;i<150&&!d.failed();++i)tick(m,d);CHECK(d.failed()&&d.fault()==(overflow?MotionFault::Overrun:MotionFault::Configuration));noLeak(d);auto ops=m.ops;for(unsigned i=0;i<20;++i)tick(m,d);CHECK(m.ops==ops);}
 for(uint8_t reg:{0x20,0x21,0x22,0x23,0x24,0x25,0x2e}){++cases;Model m;m.corruptReg=reg;Lis2dw12Fifo d(m);CHECK(d.begin());for(unsigned i=0;i<250&&!d.failed();++i)tick(m,d);CHECK(d.failed()&&d.fault()==MotionFault::Configuration);noLeak(d);}
 for(uint8_t reg:{0x20,0x2e}){++cases;Model m;Lis2dw12Fifo d(m);ready(m,d);m.corruptReg=reg;d.requestStop();for(unsigned i=0;i<6&&!d.failed();++i)tick(m,d);CHECK(d.failed()&&!d.stoppedVerified());noLeak(d);}
 for(unsigned cut=1;cut<=4;++cut){++cases;Model m;Lis2dw12Fifo d(m);ready(m,d);d.requestStop();m.failAt=m.ops+cut;for(unsigned i=0;i<5&&!d.failed();++i)tick(m,d);CHECK(d.failed()&&!d.stoppedVerified());}
 {++cases;Model m;m.t=UINT32_MAX-150;Lis2dw12Fifo d(m);ready(m,d);auto b=batch(m,d);CHECK(b.count>0&&!d.failed());}
 std::printf("{\"scenarios\":%u,\"assertions\":%u,\"fault_injection_operations\":%u}\n",cases,checks,happyOps);
}
