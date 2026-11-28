#include "../../firmware/esp32/RehberV10/Esp32Haptic.h"
#include <cassert>
#include <iostream>
using namespace rehber_v10;
void resetMock(){
  gpio_mock::calls=gpio_mock::failAt=0;pullupEnabledPins.clear();highLatchWrites.clear();
  for(int p:{7,8}){levels[p]=1;directions[p]=GPIO_MODE_OUTPUT;pullups[p]=pulldowns[p]=false;}
}
bool externallyOff(int p){return !pullups[p]&&(directions[p]==GPIO_MODE_INPUT||!levels[p]);}
int main(){Esp32HapticIo io;int cases=0;resetMock();
 levels[7]=levels[8]=1;io.allOff();assert(!levels[7]&&!levels[8]&&directions[7]==GPIO_MODE_OUTPUT&&directions[8]==GPIO_MODE_OUTPUT);++cases;
 assert(io.drive(HapticSide::Left)&&levels[7]==1&&levels[8]==0);++cases;
 assert(io.drive(HapticSide::Right)&&levels[7]==0&&levels[8]==1);++cases;
 io.allOff();io.allOff();assert(!levels[7]&&!levels[8]);++cases;
 // Every intermediate GPIO event must avoid adding a pull-up; final LOW alone
 // would miss the transient from the previous gpio_reset_pin implementation.
 assert(pullupEnabledPins.empty());++cases;
 for(int fail=0;fail<=4;++fail){
   resetMock();gpio_mock::failAt=fail;io.allOff();
   assert(externallyOff(7)&&externallyOff(8));
   assert(pullupEnabledPins.empty()&&highLatchWrites.empty());
   assert(gpio_mock::calls==4);++cases;
 }
 for(HapticSide side:{HapticSide::Left,HapticSide::Right})for(int fail=1;fail<=5;++fail){
   resetMock();gpio_mock::failAt=fail;
   assert(!io.drive(side));assert(externallyOff(7)&&externallyOff(8));
   assert(pullupEnabledPins.empty()&&highLatchWrites.empty());++cases;
   gpio_mock::failAt=0;
   assert(io.drive(side));assert(levels[side==HapticSide::Left?7:8]==1);
   assert(externallyOff(side==HapticSide::Left?8:7));++cases;
 }
 std::cout<<cases<<" ESP32 haptic GPIO scenarios PASS; mocked GPIO only\n";
}
