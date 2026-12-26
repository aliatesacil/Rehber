// The v14 board's own helpers (firmware/poc/AnaKart14.h): pins, battery scale, and the one wire that tells the station and the
// charger apart (R1 10k / R2 18k from 5 V, R18 22k to the charger's /CHG).
#include "../../firmware/poc/AnaKart14.h"
#include <cstdio>
#include <set>
using namespace rehber::poc::anakart14;
static unsigned checks=0,bad=0;
#define CHECK(v) do{++checks;if(!(v)){++bad;std::printf("FAIL line %d: %s\n",__LINE__,#v);}}while(0)
struct Bench{DockWire d;uint32_t t=0;void run(uint16_t mv,uint32_t ms){for(uint32_t e=t+ms;t<e;t+=20)d.sample(mv,t);}};
int main(){
 std::set<int> pins(USED,USED+sizeof USED);for(uint8_t p:CAMERA_PINS)pins.insert(p);
 CHECK(pins.size()==sizeof USED+sizeof CAMERA_PINS);CHECK(sizeof CAMERA_PINS==14);
 for(uint8_t r:{19,20,35,36,37})CHECK(!pins.count(r));
 CHECK(cellMilliVolts(1312)==4198&&cellMilliVolts(1000)==3200);
 // station voltage 4.75 .. 5.25 V, resistors 1 %: charging 2.20 .. 2.57 V, not charging 2.83 .. 3.30 V
 {Bench b;b.run(0,1000);CHECK(!b.d.docked()&&!b.d.full());
  for(uint16_t mv:{2200,2570}){b.run(mv,2000);CHECK(b.d.docked()&&!b.d.full());}
  b.run(2830,2500);CHECK(!b.d.full());b.run(3300,1500);CHECK(b.d.docked()&&b.d.full());
  b.run(2400,1000);CHECK(b.d.docked()&&!b.d.full());b.run(0,100);CHECK(!b.d.docked()&&!b.d.full());}
 {Bench b;b.run(3000,20000);CHECK(b.d.docked()&&!b.d.full());}                         // put in with a full or a missing battery: no "it is full now"
 {Bench b;b.run(2400,2000);for(int i=0;i<40;i++)b.run(i&1?2400:3000,250);CHECK(b.d.docked()&&!b.d.full());}   // /CHG blinks at 2 Hz: a fault, never "full"
 {Bench b;b.run(1400,1000);CHECK(!b.d.docked());}
 // the watch's axes: X towards the thumb, Y towards the hand, Z out of the face; right-handed
 const auto&m=pins::IMU_TO_WATCH;const int det=m[0][0]*(m[1][1]*m[2][2]-m[1][2]*m[2][1])-m[0][1]*(m[1][0]*m[2][2]-m[1][2]*m[2][0])+m[0][2]*(m[1][0]*m[2][1]-m[1][1]*m[2][0]);CHECK(det==1);
 {const Axes a=toWatch(10,20,30);CHECK(a.x==m[0][0]*10+m[0][1]*20+m[0][2]*30&&a.z==30);}
 std::printf("ana_kart14_test: %u checks, %u failed\n",checks,bad);return bad!=0;}
