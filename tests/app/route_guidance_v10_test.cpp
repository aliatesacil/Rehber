#include "../../firmware/esp32/RehberV10/RouteUpload.h"
#include <cassert>
#include <iostream>
#include <vector>
#include <cstring>
using namespace rehber_v10;
void put(std::vector<uint8_t>& b,size_t at,uint32_t v){for(int j=0;j<4;++j)b[at+j]=uint8_t(v>>(8*j));}
std::vector<uint8_t> blob(){std::vector<uint8_t> b(39);memcpy(b.data(),"RBR2",4);b[4]=3;put(b,8,410000000);put(b,12,290000000);b[16]=3;put(b,17,410005000);put(b,21,290000000);b[25]=2;put(b,26,410005000);put(b,30,290007000);b[34]=4;put(b,35,crc32(b.data(),35));return b;}
struct Output:HapticIo{int mask=0,starts=0;void allOff()override{mask=0;}bool drive(HapticSide side)override{assert(mask==0);mask=side==HapticSide::Left?1:2;++starts;return true;}};
GnssFix fix(int32_t lat,int32_t lon,uint32_t tow,uint32_t now,int32_t course=0){return {lat,lon,2000,tow,now,8,1000,course,100,1000000};}
void ticks(RouteGuidance &g,GnssFix &f,uint32_t from,uint32_t to){for(uint32_t t=from;t<=to;t+=10)g.poll(&f,t);}
int main(){int cases=0;auto bytes=blob();
 {Output o;HapticCues h(o);RouteGuidance g(h);assert(!g.start(0));assert(!g.load(nullptr,39));assert(g.load(bytes.data(),bytes.size())&&g.count()==3);assert(g.start(0));g.poll(nullptr,10);assert(g.state()==GuidanceState::WaitingFix&&!o.mask);++cases;
  auto a=fix(410000000,290000000,1000,100);g.poll(&a,100);g.poll(&a,110);assert(!o.starts);a.timeOfWeekMs=2000;a.receivedAtMs=1100;g.poll(&a,1100);assert(g.waypoint()==0);ticks(g,a,1110,1600);assert(g.waypoint()==1&&o.starts==2&&!o.mask);++cases;
  a=fix(410005000,290000000,3000,2100);g.poll(&a,2100);a.timeOfWeekMs=4000;a.receivedAtMs=3100;g.poll(&a,3100);ticks(g,a,3110,3250);assert(o.mask==2); // RIGHT is not cancelled by advancing target prematurely
  a.courseE5=9000000;ticks(g,a,3260,3420);assert(g.waypoint()==2&&!o.mask);++cases;
  a=fix(410005000,290007000,5000,4100,9000000);g.poll(&a,4100);a.timeOfWeekMs=6000;a.receivedAtMs=5100;g.poll(&a,5100);ticks(g,a,5110,6100);assert(g.state()==GuidanceState::Arrived&&!g.active()&&o.starts==7&&!o.mask);++cases;}
 for(int bad=0;bad<10;++bad){Output o;HapticCues h(o);RouteGuidance g(h);assert(g.load(bytes.data(),bytes.size()));g.start(0);auto a=fix(410000000,290000000,1000,100);
  switch(bad){case 0:a.horizontalAccuracyMm=5001;break;case 1:a.speedMmS=0;break;case 2:a.speedAccuracyMmS=501;break;case 3:a.courseAccuracyE5=2000001;break;case 4:a.courseE5=18000000;break;case 5:a.latitudeE7=410100000;break;case 6:a.speedMmS=3501;break;case 7:a.satellites=0;break;case 8:a.courseE5=-1;break;case 9:a.courseAccuracyE5=0;break;}
  g.poll(&a,100);a.timeOfWeekMs=2000;a.receivedAtMs=1100;g.poll(&a,1100);assert(!o.starts&&!o.mask&&g.waypoint()==0&&g.state()!=GuidanceState::Tracking);++cases;}
 {Output o;HapticCues h(o);RouteGuidance g(h);g.load(bytes.data(),bytes.size());g.start(0);auto a=fix(410000000,290000000,1000,100);g.poll(&a,100);a.timeOfWeekMs=2000;a.receivedAtMs=1100;g.poll(&a,1100);ticks(g,a,1110,1230);assert(o.mask);g.poll(nullptr,1240);assert(!o.mask&&g.waypoint()==0);g.poll(&a,1250);assert(!o.mask);++cases;}
 {Output o;HapticCues h(o);RouteGuidance g(h);g.load(bytes.data(),bytes.size());g.start(0);auto a=fix(410000000,290000000,1000,100);g.poll(&a,100);a.timeOfWeekMs=2000;a.receivedAtMs=1100;g.poll(&a,1100);ticks(g,a,1110,1230);g.poll(&a,1240,true);assert(!o.mask&&!g.active()&&g.state()==GuidanceState::Stopped);++cases;}
 {Output o;HapticCues h(o);RouteGuidance g(h);g.load(bytes.data(),bytes.size());g.start(0);auto a=fix(410000000,290000000,1000,100);g.poll(&a,100);a.timeOfWeekMs=2000;a.receivedAtMs=1100;g.poll(&a,1100);g.poll(&a,1160);assert(!g.active()&&g.state()==GuidanceState::Fault&&!o.mask);++cases;}
 for(size_t index=0;index<bytes.size();++index){auto bad=bytes;bad[index]^=1;Output o;HapticCues h(o);RouteGuidance g(h);assert(!g.load(bad.data(),bad.size()));++cases;}
 {auto bad=bytes;bad[25]=1;put(bad,35,crc32(bad.data(),35));Output o;HapticCues h(o);RouteGuidance g(h);assert(!g.load(bad.data(),bad.size()));++cases;}
 {Output o;HapticCues h(o);RouteGuidance g(h);RouteUpload u;assert(u.begin(0));assert(!u.begin(0));assert(!u.feed(uint8_t(bytes.size()),10,g));assert(!u.feed(0,10,g));for(size_t i=0;i<bytes.size();++i)assert(u.feed(bytes[i],10,g)==(i+1==bytes.size()?1:0));assert(!u.active()&&g.count()==3&&!g.active());++cases;
  u.begin(0xfffffff0);assert(!u.expired(20));assert(u.expired(uint32_t(0xfffffff0u+10000)));assert(u.feed(0,uint32_t(0xfffffff0u+10000),g)==-1&&g.count()==3);++cases;
  u.begin(0);u.feed(0xff,1,g);assert(u.feed(0xff,1,g)==-1&&!u.active());++cases;}
 {Output o;HapticCues h(o);RouteGuidance g(h);g.load(bytes.data(),bytes.size());g.start(0);auto a=fix(410000000,290000000,1000,100);g.poll(&a,100);a.timeOfWeekMs=2000;a.receivedAtMs=1100;g.poll(&a,1100);ticks(g,a,1110,1230);assert(o.mask);g.poll(&a,3600);assert(!o.mask&&g.state()==GuidanceState::WaitingFix&&g.waypoint()==0);++cases;}
 {Output o;HapticCues h(o);RouteGuidance g(h);g.load(bytes.data(),bytes.size());g.start(0);auto a=fix(410000000,290000000,GnssPosition::weekMs-1000,100);g.poll(&a,100);a.timeOfWeekMs=0;a.receivedAtMs=1100;g.poll(&a,1100);ticks(g,a,1110,1600);assert(g.waypoint()==1&&o.starts==2);++cases;}
 std::cout<<cases<<" route guidance/upload scenarios PASS; simulated positions/motors only\n";
}
