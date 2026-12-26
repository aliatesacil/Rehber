// Module watch (v13): XiaoS3Board.h pins against the module's own, its ADC reading, amplifier timing and the way the motion
// sensor lies in the drawn case.
#include "../../firmware/poc/XiaoS3Board.h"
#include "../../firmware/poc/AssemblyCheck.h"
#include <cassert>
#include <cstdio>
using namespace rehber::poc::xiaos3;
static unsigned checks=0,cases=0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);assert(v);}}while(0)
int main(){
 {++cases;CHECK(allFreeAndDistinct());
  for(uint8_t p:USED){CHECK(p==1||p==2||p==4||p==5||p==6||p==7||p==8||p==9||p==43||p==44);   // only what the header brings out
   CHECK(p!=MIC_CLK&&p!=MIC_DATA);
   for(uint8_t c:CAMERA_PINS)CHECK(p!=c);}
  CHECK(!pinFree(3)&&!pinFree(19)&&!pinFree(33)&&!pinFree(0));   // strapping, USB, PSRAM, BOOT
  CHECK(wakes(KEY_READ)&&wakes(KEY_STOP)&&wakes(DOCK)&&!wakes(AMP_ON));
  CHECK(onAdc1(CELL)&&!onAdc1(AUDIO));}
 {++cases;  // the Sense board ties GPIO8 and 9 to 3.3 V through 4.7 k: a dock sense there reads "in the dock" for ever
  CHECK(pulledUp(8)&&pulledUp(9)&&!pulledUp(1)&&!pulledUp(7));
  CHECK(!pulledUp(DOCK)&&!pulledUp(LIGHT)&&!pulledUp(MOTOR)&&!pulledUp(AMP_ON)&&!pulledUp(CELL)&&!pulledUp(AUDIO));
  CHECK(pulledUpPadsRestHigh());}
 {++cases;CHECK(cellMilliVolts(2100)==4200&&cellMilliVolts(0)==0&&cellMilliVolts(1750)==3500);}
 {++cases;  // amplifier: on before the first sample, off only after a silence; survives the millis() wrap
  AmpPower a;CHECK(!a.on(false,0));CHECK(a.on(true,1000)&&!a.ready(1000)&&a.ready(1000+AMP_WAKE_MS));
  a.on(true,1500);CHECK(a.on(false,1501)&&a.on(false,1500+AMP_HOLD_MS-1)&&!a.on(false,1500+AMP_HOLD_MS));
  CHECK(!a.ready(5000));AmpPower w;w.on(true,0xFFFFFFF0u);CHECK(w.on(true,0xFFFFFFF0u)&&w.ready(uint32_t(0xFFFFFFF0u+AMP_WAKE_MS)));
  w.on(true,5);CHECK(w.on(false,6)&&!w.on(false,5+AMP_HOLD_MS));}
 {++cases;  // the sensor as drawn: arm level, then the hand at the floor. "turned" = the board the other way round
  namespace ac=rehber::poc::assembly;
  for(int turned=0;turned<2;++turned){const float s=turned?-1.0f:1.0f;
   auto chip=[&](float toHand,float out,float*a){for(int i=0;i<3;++i)a[i]=s*toHand*IMU_TO_HAND[i]+out*IMU_OUT_OF_LID[i];};   // which way is up
   float level[3],down[3];chip(0,1,level);chip(-1,0,down);
   ac::TiltProbe t;t.start(level[0],level[1],level[2]);
   for(uint32_t ms=0;ms<=ac::TiltProbe::kHoldMs+50;ms+=50)t.update(down[0],down[1],down[2],ms);
   CHECK(t.done()&&t.axis()==imuHandAxis()&&t.sign()==(turned?-imuHandSign():imuHandSign()));
   CHECK(ac::judgeTilt(t,imuHandAxis(),imuHandSign()).verdict==(turned?ac::Verdict::Warn:ac::Verdict::Pass));}
  CHECK(imuHandAxis()==1&&imuHandSign()==1);}
 std::printf("xiao_s3_board_test: %u scenarios, %u checks passed\n",cases,checks);
}
