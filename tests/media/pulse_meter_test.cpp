// The pulse sensor of the v14 board (firmware/health/PulseMeter.h) on a simulated MAX30101: light adjusted to the skin, nothing
// said without a pulse, a dead bus noticed, the light off afterwards. Synthetic signals only.
#include "../../firmware/health/PulseMeter.h"
#include <cmath>
#include <cstdio>
#include <deque>
using namespace rehber::health;
static unsigned checks=0,bad=0;
#define CHECK(v) do{++checks;if(!(v)){++bad;std::printf("FAIL line %d: %s\n",__LINE__,#v);}}while(0)
struct Chip:Max30101Bus {
 uint8_t reg[256]{};std::deque<uint32_t> fifo;uint8_t wr=0,rp=0,part=0;bool dead=false;uint32_t t=0,n=0;float bpm=72,pi=.012f,skin=1000,ph=0;uint32_t s=77;   // skin: IR counts per LED step
 Chip(){reg[0xFF]=0x15;}
 bool write(uint8_t r,const uint8_t*d,size_t k)override{if(dead)return false;for(size_t i=0;i<k;i++){uint8_t v=d[i];if(r==9&&(v&0x40))v=0;reg[uint8_t(r+i)]=v;if(r==4)wr=v;if(r==6)rp=v;}return true;}
 uint32_t cur=0;
 bool read(uint8_t r,uint8_t*d,size_t k)override{if(dead)return false;
  if(r==7){CHECK(k==6);cur=fifo.empty()?0:fifo.front();if(!fifo.empty()){fifo.pop_front();rp=(rp+1)&31;}d[0]=d[1]=d[2]=0;d[3]=uint8_t(cur>>16);d[4]=uint8_t(cur>>8);d[5]=uint8_t(cur);return true;}
  for(size_t i=0;i<k;i++)d[i]=r==4?wr:r==6?rp:r==5?0:reg[uint8_t(r+i)];
  return true;}
 void delayMs(uint32_t)override{}
 void to(uint32_t ms){for(;t<ms;t+=10){if((reg[9]&0x87)!=3)continue;ph+=bpm/6000;if(ph>=1)ph-=1;auto g=[&](float m,float w){return std::exp(-.5f*(ph-m)*(ph-m)/(w*w));};
   s=s*1664525u+1013904223u;const float noise=((s>>8)/16777216.f-.5f)*.0006f;
   float v=skin*reg[0x0D]*(1-pi*(g(.18f,.07f)+.35f*g(.45f,.08f))+noise);if(v>262143)v=262143;if(fifo.size()<31){fifo.push_back(uint32_t(v));wr=(wr+1)&31;}}}
};
struct Run{uint16_t bpm=0;uint32_t at=0;};
static Run measure(Chip&c,PulseMeter&m,uint32_t ms=30000,float motion=0){Run r;for(uint32_t t=0;t<ms&&!r.bpm;t+=20){c.to(t);m.step(t,motion);if(m.bpm())r={m.bpm(),t};}return r;}
int main(){
 for(float skin:{620.f,1200.f,2500.f,9000.f}){Chip c;c.skin=skin;PulseMeter m(c);CHECK(m.begin(0));Run r=measure(c,m);   // little to very much light comes back
  CHECK(r.bpm>=70&&r.bpm<=74);CHECK(r.at<=20000);CHECK(c.reg[0x0C]==0&&c.reg[0x0D]<=PulseMeter::kMaxLight);
  const float dc=skin*c.reg[0x0D];CHECK(dc<262143*.9f);
  m.stop();CHECK(c.reg[9]&0x80);}
 {Chip c;c.skin=60;PulseMeter m(c);CHECK(m.begin(0));Run r=measure(c,m);CHECK(!r.bpm&&!m.contact());}   // nothing in front of it
 {Chip c;c.pi=0;PulseMeter m(c);CHECK(m.begin(0));CHECK(!measure(c,m).bpm&&m.contact());}                // a table top: light comes back, no pulse
 {Chip c;PulseMeter m(c);CHECK(m.begin(0));CHECK(!measure(c,m,30000,.6f).bpm);}
 {Chip c;c.reg[0xFF]=0x11;PulseMeter m(c);CHECK(!m.begin(0));}                                            // MAX30100: other registers
 {Chip c;c.dead=true;PulseMeter m(c);CHECK(!m.begin(0)&&!m.lost());}
 {Chip c;PulseMeter m(c);CHECK(m.begin(0));measure(c,m,3000);CHECK(!m.lost());c.dead=true;for(uint32_t t=3000;t<4000;t+=20)m.step(t,0);CHECK(m.lost()&&!m.bpm());
  c.dead=false;CHECK(m.begin(4000)&&!m.lost());}
 std::printf("pulse_meter_test: %u checks, %u failed\n",checks,bad);return bad!=0;}
