#include "../../firmware/stm32u575/RehberU575LogicPower/LidMotion.h"
#include <cassert>
#include <cstdio>
#include <limits>
#include <vector>
using namespace rehber::lid;
static unsigned assertions=0,cases=0;
#define CHECK(v) do{++assertions;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);assert(v);}}while(0)
MotionProfile qualified(){MotionProfile p;p.pwm={20000,1000,2000,true};p.hall={true,0,1,1,1000,30000};p.guardVerified=p.clutchVerified=p.adcVerified=p.passiveHoldVerified=true;p.softwareTrip_mA=350;return p;}
struct Mock:MotionIo {
 uint32_t t=0,runAt=0,qAt=0,sensorAt=0;bool lease=false,reg=false,run=false,arm=false,pwm=false,adc=false,hb=false,q=false,sensor=false,edge=true,stopReleased=true;
 bool failCut=false,failSample=false,failSensor=false,failSleep=false,failRelease=false,staleHall=false,staleAdc=false,stuckQ=false,stuckPost=false,stuckAngle=false,forceHealthLow=false,forcePwmBad=false;
 int failCall=-1,call=0;unsigned hbEdges=0,acquires=0,releases=0;uint16_t pulse=1000,current=20;float angle=0;RehberLidPwmProfile profile{};
 std::vector<MotionPhase> phases;std::vector<char> operations;
 bool ok(){return call++!=failCall;}
 uint32_t now()const override{return t;}
 bool acquire()override{if(lease||!ok())return false;lease=true;acquires++;return true;}
 bool release()override{if(failRelease||!ok())return false;CHECK(quiet());lease=false;releases++;return true;}
 bool output(RehberLidOutput o,bool h)override{
  operations.push_back(char('a'+o));if(!ok())return false;
  if(o==LID_REG)reg=h;
  if(o==LID_RUN){if(h&&!run)runAt=t;run=h;if(!h&&!stuckQ)q=false;}
  if(o==LID_ADC_ENABLE)adc=h;
  if(o==LID_HEARTBEAT){if(hb&&!h)hbEdges++;hb=h;}
  if(o==LID_ARM){if(h&&!arm&&healthy()&&run&&edge&&stopReleased){q=true;qAt=t;}arm=h;}return true;
 }
 bool healthy()const{return reg&&run&&uint32_t(t-runAt)>=200&&!forceHealthLow;}
 bool pwmStart(const RehberLidPwmProfile& p,uint16_t v)override{if(!ok())return false;CHECK(!q&&!run);profile=p;pulse=v;pwm=true;return true;}
 bool pwmPulse(uint16_t v)override{if(!ok())return false;CHECK(pwm);pulse=v;return true;}
 bool pwmHealthy()const override{return pwm&&!forcePwmBad;}
 bool cut()override{
  operations.push_back('X');run=false;arm=false;hb=false;reg=false;pwm=false;if(!stuckQ)q=false;return !failCut&&ok();
 }
 bool quiet()const override{return !run&&!reg&&!pwm&&!q&&!failCut;}
 bool sensorBegin(const HallCalibration&)override{if(!ok())return false;sensor=true;sensorAt=t;return true;}
 void sensorPoll()override{
  if(q&&uint32_t(t-qAt)>=10&&!stuckAngle)angle=(float(pulse)-profile.pulse_zero_us)*9.f/(int(profile.pulse_nine_us)-int(profile.pulse_zero_us))/3.f/.017453292519943295f;
 }
 bool sensorFailed()const override{return failSensor;}
 bool sensorStop()override{if(failSleep||!ok())return false;sensor=false;return true;}
 bool sample(MotionSample& s,bool electrical)override{
  if(failSample||!ok())return false;
  s={};s.valid=true;s.edge=edge;s.stopReleased=stopReleased;s.q=q;s.healthy=healthy();
  s.hall={angle,staleHall?t-61:t,uint8_t((t/10)&7),sensor&&uint32_t(t-sensorAt)>=3};
  if(electrical){CHECK(adc);s.electrical={current,uint16_t(reg?4200:0),uint16_t(stuckPost?4200:q&&uint32_t(t-qAt)>=10?4200:0),staleAdc?t-21:t};}return true;
 }
 void advance(uint32_t ms=1){t+=ms;}
};
void until(Mock& m,LidMotion& c,MotionPhase phase,unsigned limit=9000){for(unsigned i=0;i<limit&&c.phase()!=phase;i++){m.advance();c.poll();}CHECK(c.phase()==phase);}
void travel(float from,float to,uint32_t start=0){
 ++cases;Mock m;m.t=start;m.angle=from;LidMotion c(m);CHECK(!c.begin(to));CHECK(c.configure(qualified()));CHECK(c.begin(to));
 uint32_t armedAt=0;unsigned oldEdges=0;
 for(unsigned i=0;i<9000&&c.phase()!=MotionPhase::Ready;i++){
  auto previous=c.phase();m.advance();c.poll();if(previous==MotionPhase::Preparing&&c.phase()==MotionPhase::Arming){armedAt=m.t;CHECK(uint32_t(m.t-m.runAt)>=200);}
  CHECK(!c.imageAllowed(m.t)||c.phase()==MotionPhase::Ready);if(m.hbEdges!=oldEdges){CHECK(previous==MotionPhase::Preparing||previous==MotionPhase::Arming||previous==MotionPhase::Ramping||previous==MotionPhase::Moving);oldEdges=m.hbEdges;}
 }
 CHECK(c.phase()==MotionPhase::Ready);CHECK(armedAt);CHECK(c.imageAllowed(m.t));CHECK(!c.imageAllowed(m.t+61));CHECK(!m.q&&!m.run&&!m.reg&&!m.pwm&&!m.lease);CHECK(m.releases==1);
 CHECK(std::fabs(m.angle-to)<=.8f);CHECK(!c.busy());
 // Explicit new motion is permitted; there is no automatic return to closed.
 CHECK(c.begin(from));until(m,c,MotionPhase::Ready);CHECK(m.releases==2);c.stop();until(m,c,MotionPhase::Disabled);CHECK(!m.sensor&&!m.adc);
}
int main(){
 ++cases;Mock m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(0));until(m,c,MotionPhase::Preparing);
 const float actualIndependentSlider=6.f;const uint16_t expectedStart=1667;
 CHECK(m.pulse==1000);CHECK(m.pulse!=expectedStart);CHECK(actualIndependentSlider==6);
 std::printf("{\"old_first_pulse_us\":%u,\"measured_start_expected_us\":%u,\"unobserved_input_mm\":6,\"wrong_start_position_command_mm\":0,\"physical_test\":false}\n",m.pulse,expectedStart);
}
