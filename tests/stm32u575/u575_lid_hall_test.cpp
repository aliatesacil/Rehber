#include "../../firmware/stm32u575/RehberU575LidControl/HallOneShot.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <vector>
using namespace rehber::lid;
static unsigned cases=0,checks=0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line%d %s\n",__LINE__,#v);assert(v);}}while(0)
struct Bus:HallIo {
 uint32_t t=0,due=0;uint8_t reg[28]{},counter=0;unsigned calls=0;int failPoint=-1,corruptReg=-1;bool pending=false,never=false,skip=false,afterCopy=false,por=false,diag=false;uint16_t rawAngle=0;int16_t y=4096,z=2048;
 std::vector<uint8_t> writes;
 Bus(){reg[0xd]=1;reg[0xe]=0x49;reg[0xf]=0x54;reg[0x18]=0x10;}
 uint32_t now()const override{return t;}
 bool pass(){return int(calls++)!=failPoint;}
 void update(){if(pending&&!never&&uint32_t(t-due)<0x80000000U){pending=false;counter=(counter+(skip?2:1))&7;reg[0x18]=uint8_t(counter<<5)|1;reg[0x14]=uint16_t(y)>>8;reg[0x15]=uint16_t(y);reg[0x16]=uint16_t(z)>>8;reg[0x17]=uint16_t(z);reg[0x19]=rawAngle>>8;reg[0x1a]=rawAngle;}if(por)reg[0x18]|=0x10;if(diag)reg[0x18]|=2;}
 bool read(uint8_t r,uint8_t* out,unsigned n)override{
  if(!pass())return false;
  update();CHECK(r+n<=28);std::memcpy(out,reg+r,n);
  if(corruptReg==r)out[0]^=1;
  if(afterCopy&&r==0x14){counter=(counter+1)&7;reg[0x18]=uint8_t(counter<<5)|1;}
  return true;
 }
 bool write(uint8_t r,uint8_t v)override{
  if(!pass())return false;
  writes.push_back(r);
  if(r==0x81){CHECK(reg[1]==0);pending=true;due=t+1;reg[1]=v;return true;}
  CHECK(r<28);if(r==0x18){reg[r]&=uint8_t(~(v&0x10));return true;}reg[r]=v;return true;
 }
 void step(HallOneShot& h){unsigned before=calls;h.poll();CHECK(calls-before<=1);++t;}
};
HallCalibration qualified(){return {true,0,1,1,1000,30000};}
void wait(Bus& b,HallOneShot& h){for(unsigned i=0;i<100&&!h.value().valid&&!h.failed();i++)b.step(h);}
void good(unsigned angle,uint8_t startCounter=0,uint32_t startTime=0){
 ++cases;Bus b;b.rawAngle=angle*16;b.counter=startCounter;b.reg[0x18]=uint8_t(startCounter<<5)|0x10;b.t=startTime;HallOneShot h(b);
 CHECK(h.begin(qualified()));wait(b,h);CHECK(!h.failed()&&h.value().valid);CHECK(h.value().angle==angle);CHECK(h.value().counter==uint8_t((startCounter+1)&7));
 CHECK(b.reg[1]==0&&b.reg[0]==8&&b.reg[2]==0xa0&&b.reg[3]==8&&b.reg[8]==1);CHECK(uint32_t(b.t-h.value().at)<=20);
 auto old=h.value();for(unsigned i=0;i<30&&h.value().counter==old.counter;i++)b.step(h);CHECK(h.value().counter==uint8_t((old.counter+1)&7));CHECK(h.value().at!=old.at);
 CHECK(h.stop());CHECK(b.reg[1]==1);CHECK(!h.value().valid);
}
int main(){
 for(unsigned angle:{0,15,45})for(uint8_t counter=0;counter<8;counter++)good(angle,counter);
 good(45,7,0xfffffff0U);
 Bus trace;HallOneShot normal(trace);CHECK(normal.begin(qualified()));wait(trace,normal);unsigned calls=trace.calls;
 for(unsigned point=0;point<calls;point++){++cases;Bus b;b.failPoint=point;HallOneShot h(b);CHECK(h.begin(qualified()));wait(b,h);
  if(point==0)CHECK(h.value().valid&&!h.failed()); // Deliberate wake transaction can NACK; identity is subsequently verified.
  else CHECK(h.failed()&&!h.value().valid);
 }
 for(int r:{0,1,2,3,8,9,10,11}){++cases;Bus b;b.corruptReg=r;HallOneShot h(b);CHECK(h.begin(qualified()));wait(b,h);CHECK(h.failed());}
 for(unsigned k=0;k<8;k++){++cases;Bus b;
  switch(k){case 0:b.reg[0xd]=2;break;case 1:b.reg[0xe]=0;break;case 2:b.reg[0xf]=0;break;case 3:b.never=true;break;case 4:b.skip=true;break;case 5:b.afterCopy=true;break;case 6:b.y=0;b.z=0;break;default:b.y=-32768;}
  HallOneShot h(b);CHECK(h.begin(qualified()));wait(b,h);CHECK(h.failed()&&!h.value().valid);
 }
 for(unsigned k=0;k<5;k++){++cases;Bus b;HallOneShot h(b);CHECK(h.begin(qualified()));wait(b,h);CHECK(h.value().valid);
  switch(k){case 0:b.por=true;break;case 1:b.diag=true;break;case 2:b.rawAngle=5761;break;case 3:b.never=true;break;default:b.y=32000;b.z=32000;}
  for(unsigned i=0;i<80&&!h.failed();i++)b.step(h);
  CHECK(h.failed()&&!h.value().valid);
 }
 {++cases;Bus b;b.rawAngle=315*16;HallOneShot h(b);auto c=qualified();c.zeroDeg=350;c.direction=-1;CHECK(h.begin(c));wait(b,h);CHECK(h.value().valid&&h.value().angle==35);}
 {++cases;Bus b;HallOneShot h(b);CHECK(!h.begin({}));CHECK(b.calls==0);}
 std::printf("{\"scenarios\":%u,\"assertions\":%u,\"bus_failpoints\":%u,\"hardware_effects_mocked\":true}\n",cases,checks,calls);
}
