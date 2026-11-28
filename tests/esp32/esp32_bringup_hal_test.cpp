#include "../../firmware/esp32/RehberV10/Esp32Bringup.h"
#include <cassert>
#include <iostream>
using namespace rehber_v10;
int main(){
 int cases=0;
 {TwoWire w;BoardI2c b(w);uint8_t v=123;assert(!b.read(0x74,0,v));assert(v==123&&w.calls==0);++cases;
  assert(b.begin()&&w.timeout==5);assert(b.write(0x74,2,8));assert((w.writes.back()==std::vector<uint8_t>{2,8}));++cases;
  w.readValue=42;assert(b.read(0x74,2,v)&&v==42&&!w.stops.back());assert(b.read(0x30,10,v,true)&&w.stops.back());++cases;
  task=reinterpret_cast<void*>(2);int count=w.calls;assert(!b.read(0x74,2,v)&&!b.write(0x74,2,0));assert(w.calls==count);task=reinterpret_cast<void*>(1);++cases;
  assert(!b.write(0x80,0,0));++cases;
  w.endError=2;v=123;assert(!b.read(0x74,2,v)&&v==123);assert(!b.write(0x74,2,0));++cases;
  w.endError=0;w.receiveCount=0;assert(!b.read(0x74,2,v)&&v==123);++cases;
  w.receiveCount=1;w.readValue=-1;assert(!b.read(0x74,2,v)&&v==123);++cases;
  w.queuedLimit=0;assert(!b.read(0x74,2,v)&&w.stops.back());assert(!b.write(0x74,2,0));++cases;}
 {TwoWire w;w.beginOk=false;BoardI2c b(w);assert(!b.begin()&&!b.write(0x74,0,0));++cases;}
 {TwoWire w;BoardI2c b(w);assert(b.begin());CameraIdentity id;id.productHigh=99;
  w.receiveCount=0;assert(!readCameraIdentity(b,id));assert(id.productHigh==99);if constexpr(CameraBoardProfile::ov3660)assert((w.writes.back()==std::vector<uint8_t>{0x30,0x0a}));else assert((w.writes.back()==std::vector<uint8_t>{255,0}));++cases;}
 {ClockOnlyCameraSignals s;assert(s.startClock(20000000)&&attached);assert(!s.startClock(20000000));assert(s.quiesce()&&!attached&&levels[11]==0);++cases;
  frequency=10000000;assert(!s.startClock(20000000)&&!attached);frequency=20000000;++cases;
  assert(s.startClock(20000000));detachOk=false;assert(!s.quiesce()&&levels[11]==0);detachOk=true;++cases;
  attachOk=false;assert(!s.startClock(20000000));attachOk=true;++cases;}
 assert(safeBoardOutputs());for(int pin:{48,41,42,45,7,8,11,38,39,40})assert(levels[pin]==0&&directions[pin]==GPIO_MODE_OUTPUT);for(int pin:{15,16,17,18,21,33,34,35,12,13,14,36,37,9,10})assert(directions[pin]==GPIO_MODE_INPUT);++cases;
 std::cout<<cases<<" ESP32 adapter scenarios PASS; mocked GPIO/Wire/LEDC only\n";
}
