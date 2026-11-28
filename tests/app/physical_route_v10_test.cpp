#include "../../firmware/esp32/RehberV10/ReadSession.h"
#include "../../firmware/esp32/RehberV10/RouteStart.h"
#include "../../firmware/esp32/RehberV10/RouteUpload.h"
#include <cassert>
#include <iostream>
#include <vector>
using namespace rehber_v10;
struct Motor:HapticIo {int mask=0,starts=0;void allOff()override{mask=0;}bool drive(HapticSide s)override{assert(!mask);mask=s==HapticSide::Left?1:2;++starts;return true;}};
struct Receiver {bool on=false,fail=false;int begins=0,stops=0;bool active()const{return on;}bool begin(uint32_t){++begins;on=!fail;return on;}void stop(){++stops;on=false;}};
void put(std::vector<uint8_t>& b,size_t at,uint32_t x){for(int i=0;i<4;++i)b[at+i]=uint8_t(x>>(8*i));}
std::vector<uint8_t> route(){std::vector<uint8_t>b(30);memcpy(b.data(),"RBR2",4);b[4]=2;put(b,8,410000000);put(b,12,290000000);b[16]=3;put(b,17,410005000);put(b,21,290000000);b[25]=4;put(b,26,crc32(b.data(),26));return b;}
struct Store:RouteStorageIo {std::vector<uint8_t> bytes;bool corrupt=false;StoreResult read(uint8_t *p,size_t c,size_t &n)override{assert(c>=bytes.size());n=bytes.size();memcpy(p,bytes.data(),n);if(corrupt)p[n-1]^=1;return StoreResult::Ok;}bool writeCommitted(const uint8_t*p,size_t n)override{bytes.assign(p,p+n);return true;}};
int main(){unsigned cases=0;
 for(uint32_t base:{0u,0xfffff900u}){
  ReadButton b;assert(b.gesture(base,false,false,false,true)==ReadGesture::None);b.gesture(base+20,false,false,false,true);
  b.gesture(base+30,true,false,false,true);b.gesture(base+50,true,false,false,true);
  assert(b.gesture(base+3049,true,false,false,true)==ReadGesture::None);
  assert(b.gesture(base+3050,true,false,false,true)==ReadGesture::Navigation);
  assert(b.gesture(base+5000,true,false,false,true)==ReadGesture::None);
  b.gesture(base+5100,false,false,false,true);assert(b.gesture(base+5120,false,false,false,true)==ReadGesture::None);++cases;
 }
 for(unsigned mode=0;mode<4;++mode){ReadButton b;unsigned nav=0;
  for(unsigned t=0;t<6000;++t){bool pressed=t>=30&&t<5500;bool event=t==400;
   const auto g=b.gesture(t,pressed,mode==0&&event,mode==1&&event,!(mode==2&&event)&&mode!=3);
   nav+=g==ReadGesture::Navigation;
  }assert(nav==0);++cases;
 }
 {ReadButton b;for(unsigned t=0;t<6000;++t)assert(b.gesture(t,true,false,false,true)==ReadGesture::None);++cases;}
 // STOP at every millisecond before and including the trigger destroys the hold.
 for(unsigned stop=30;stop<=3050;++stop){ReadButton b;unsigned nav=0;
  for(unsigned t=0;t<3100;++t)nav+=b.gesture(t,t>=30,t>=stop,false,true)==ReadGesture::Navigation;
  assert(!nav);++cases;
 }
 auto bytes=route();
 {Motor m;HapticCues h(m);RouteGuidance g(h);Receiver r;r.on=true;g.load(bytes.data(),bytes.size());
  assert(!startStoredRoute(g,r,0,true)&&!g.active()&&!r.begins);
  assert(startStoredRoute(g,r,0,true,true)&&g.active()&&!r.begins&&r.active());++cases;
 }
 {Motor m;HapticCues h(m);RouteGuidance g(h);Receiver r;
  assert(!startStoredRoute(g,r,0,true)&&!r.begins);assert(g.load(bytes.data(),bytes.size()));
  assert(!startStoredRoute(g,r,0,false)&&!r.begins);r.fail=true;assert(!startStoredRoute(g,r,0,true)&&!g.active()&&!r.active()&&r.stops==1&&!m.mask);
  r.fail=false;assert(startStoredRoute(g,r,0,true)&&g.active());assert(!startStoredRoute(g,r,0,true)&&r.begins==2);
  for(unsigned t=1;t<500;++t){g.poll(nullptr,t);assert(m.mask!=2&&g.waypoint()==0);}
  assert(m.starts==2&&!m.mask&&g.state()==GuidanceState::WaitingFix);++cases;
 }
 for(unsigned stop=0;stop<400;++stop){Motor m;HapticCues h(m);RouteGuidance g(h);Receiver r;g.load(bytes.data(),bytes.size());assert(startStoredRoute(g,r,0,true));
  for(unsigned t=0;t<500;++t){g.poll(nullptr,t,t>=stop);if(t>=stop)assert(!m.mask&&!g.active());}++cases;
 }
 {Motor m;HapticCues h(m);RouteGuidance g(h);Receiver r;g.load(bytes.data(),bytes.size());startStoredRoute(g,r,0,true);g.poll(nullptr,100);assert(g.state()==GuidanceState::Fault&&!g.active()&&!m.mask);++cases;}
 for(bool corrupt:{false,true}){Motor m;HapticCues h(m);RouteGuidance g(h);Store disk;disk.corrupt=corrupt;RouteStore store(disk);RouteUpload u;
  assert(u.begin(0));u.feed(uint8_t(bytes.size()),1,g,&store);u.feed(0,1,g,&store);int result=0;for(auto byte:bytes)result=u.feed(byte,1,g,&store);
  assert(result==(corrupt?-1:1));assert(u.receipt()==(corrupt?0:u32(bytes.data()+bytes.size()-4)));assert(!g.active());
  assert(u.begin(2)&&u.receipt()==0);++cases;
 }
 std::cout<<cases<<" physical route gesture/start/receipt cases PASS; simulated GPIO/receiver/storage only\n";
}
