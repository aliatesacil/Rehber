#include "../../firmware/stm32u575/RehberU575ClutchFeedback/LidMotion.h"
#include <cassert>
#include <cstdio>
#include <limits>
#include <vector>
using namespace rehber::lid;
static unsigned assertions=0,cases=0;
#define CHECK(v) do{++assertions;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);assert(v);}}while(0)
MotionProfile qualified(){MotionProfile p;p.pwm={20000,1000,2000,true};p.hall={true,0,1,1,1000,30000};p.guardVerified=p.clutchVerified=p.adcVerified=p.passiveHoldVerified=true;p.slider.verified=true;p.softwareTrip_mA=350;return p;}
struct Mock:MotionIo {
 uint32_t t=0,runAt=0,qAt=0,sensorAt=0;bool lease=false,reg=false,run=false,arm=false,pwm=false,adc=false,hb=false,q=false,sensor=false,edge=true,stopReleased=true;
 bool failCut=false,failSample=false,failSensor=false,failSleep=false,failRelease=false,staleHall=false,staleAdc=false,stuckQ=false,stuckPost=false,stuckAngle=false,forceHealthLow=false,forcePwmBad=false;
 int failCall=-1,call=0;unsigned hbEdges=0,acquires=0,releases=0;uint16_t pulse=1000,current=20;float angle=0,slider=3.5f,plantSliderOrigin=0,plantAngleOrigin=0;RehberLidPwmProfile profile{};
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
 bool pwmStart(const RehberLidPwmProfile& p,uint16_t v)override{if(!ok())return false;CHECK(!q&&!run);profile=p;pulse=v;pwm=true;plantSliderOrigin=slider;plantAngleOrigin=angle;return true;}
 bool pwmPulse(uint16_t v)override{if(!ok())return false;CHECK(pwm);pulse=v;return true;}
 bool pwmHealthy()const override{return pwm&&!forcePwmBad;}
 bool cut()override{
  operations.push_back('X');run=false;arm=false;hb=false;reg=false;pwm=false;if(!stuckQ)q=false;return !failCut&&ok();
 }
 bool quiet()const override{return !run&&!reg&&!pwm&&!q&&!failCut;}
 bool sensorBegin(const HallCalibration&)override{if(!ok())return false;sensor=true;sensorAt=t;return true;}
 void sensorPoll()override{
  if(q&&uint32_t(t-qAt)>=10){slider=(float(pulse)-profile.pulse_zero_us)*9.f/(int(profile.pulse_nine_us)-int(profile.pulse_zero_us));if(!stuckAngle)angle=plantAngleOrigin+(slider-plantSliderOrigin)/3.f/.017453292519943295f;}
 }
 bool sensorFailed()const override{return failSensor;}
 bool sensorStop()override{if(failSleep||!ok())return false;sensor=false;return true;}
 bool sample(MotionSample& s,bool electrical)override{
  if(failSample||!ok())return false;
  s={};s.slider={slider,t,true};s.valid=true;s.edge=edge;s.stopReleased=stopReleased;s.q=q;s.healthy=healthy();
  s.hall={angle,staleHall?t-61:t,uint8_t((t/10)&7),sensor&&uint32_t(t-sensorAt)>=3};
  if(electrical){CHECK(adc);s.electrical={current,uint16_t(reg?4200:0),uint16_t(stuckPost?4200:q&&uint32_t(t-qAt)>=10?4200:0),staleAdc?t-21:t};}return true;
 }
 void advance(uint32_t ms=1){t+=ms;}
};
void until(Mock& m,LidMotion& c,MotionPhase phase,unsigned limit=9000){for(unsigned i=0;i<limit&&c.phase()!=phase;i++){m.advance();c.poll();}if(c.phase()!=phase)std::fprintf(stderr,"case%u wanted%u got%u fault%u t%u angle%.5f slider%.5f pulse%u\n",cases,unsigned(phase),unsigned(c.phase()),unsigned(c.fault()),m.t,m.angle,m.slider,m.pulse);CHECK(c.phase()==phase);}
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
#ifndef REHBER_SLIDER_FIXTURE_ONLY
int main(){
 for(float from:{0.f,15.f,45.f})for(float to:{0.f,15.f,45.f})travel(from,to);
 travel(0,45,0xfffffff0U);
 for(unsigned k=0;k<8;k++){++cases;Mock m;LidMotion c(m);auto p=qualified();
  switch(k){case 0:p.pwm.verified=false;break;case 1:p.hall.verified=false;break;case 2:p.guardVerified=false;break;case 3:p.clutchVerified=false;break;case 4:p.adcVerified=false;break;case 5:p.softwareTrip_mA=0;break;case 6:p.hall.zeroDeg=std::numeric_limits<float>::quiet_NaN();break;default:p.railGain=2;}
  CHECK(!c.configure(p));CHECK(!c.begin(45));CHECK(!m.lease&&!m.run&&!m.reg&&m.hbEdges==0);
 }
 for(unsigned k=0;k<12;k++){++cases;Mock m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(45));until(m,c,MotionPhase::Moving);
  switch(k){case 0:m.edge=false;break;case 1:m.stopReleased=false;break;case 2:m.staleHall=true;break;case 3:m.staleAdc=true;break;case 4:m.forceHealthLow=true;break;case 5:m.current=351;break;case 6:m.forcePwmBad=true;break;case 7:m.failSensor=true;break;case 8:m.failSample=true;break;case 9:m.stuckQ=true;m.q=false;break;case 10:m.advance(51);break;default:m.failCut=true;c.stop();}
  m.advance();c.poll();CHECK(!m.run&&!m.reg&&!m.pwm);CHECK(!c.imageAllowed(m.t));CHECK(c.phase()==MotionPhase::Stopping||c.phase()==MotionPhase::Held);
 }
 for(auto phase:{MotionPhase::SensorInit,MotionPhase::OffCheck,MotionPhase::Preparing,MotionPhase::Arming,MotionPhase::Ramping,MotionPhase::Moving,MotionPhase::Coasting,MotionPhase::Settling,MotionPhase::Ready}){
  ++cases;Mock m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(0));until(m,c,phase);c.stop();until(m,c,MotionPhase::Disabled);CHECK(!m.run&&!m.q&&!m.reg&&!m.pwm&&!m.lease&&!m.sensor&&!m.adc);
 }
 {++cases;Mock m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(45));m.stuckPost=true;until(m,c,MotionPhase::Held);CHECK(!m.run&&!m.pwm);CHECK(m.lease);CHECK(!c.imageAllowed(m.t));}
 {++cases;Mock m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(45));until(m,c,MotionPhase::Moving);m.stuckAngle=true;until(m,c,MotionPhase::Held,13000);CHECK(c.fault()==MotionFault::CouplingSlip);CHECK(!m.run&&!m.q);}
 {++cases;Mock m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(0));until(m,c,MotionPhase::Ready);m.angle=5;m.advance();c.poll();CHECK(c.fault()==MotionFault::CouplingSlip);CHECK(!c.imageAllowed(m.t));CHECK(!m.run);}
 {++cases;Mock m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(0));until(m,c,MotionPhase::Moving);c.stop();m.staleAdc=true;until(m,c,MotionPhase::Held,600);CHECK(m.lease);CHECK(c.fault()==MotionFault::Cleanup);}
 {++cases;Mock m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(0));until(m,c,MotionPhase::Ready);float pose=m.angle;
  for(unsigned i=0;i<30002&&c.phase()!=MotionPhase::Disabled;i++){m.advance();c.poll();}
  CHECK(c.phase()==MotionPhase::Disabled&&!m.sensor&&!m.adc&&!m.run&&!m.reg);CHECK(m.angle==pose);CHECK(!c.imageAllowed(m.t));}
 {++cases;Mock m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(0));until(m,c,MotionPhase::Ready);
  CHECK(c.imageAllowed(m.t));CHECK(c.imageAllowed(m.t+20));CHECK(!c.imageAllowed(m.t+21));
  m.advance(10);c.poll();CHECK(c.imageAllowed(m.t));m.staleAdc=true;m.advance();c.poll();CHECK(!c.imageAllowed(m.t));CHECK(c.fault()==MotionFault::Stale);}
 {++cases;Mock m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(0));until(m,c,MotionPhase::Moving);
  m.stuckPost=true;c.stop();for(unsigned i=0;i<550&&c.phase()!=MotionPhase::Held;i++){m.advance();c.poll(true);}
  CHECK(c.phase()==MotionPhase::Held&&c.fault()==MotionFault::Cleanup&&m.lease);CHECK(!m.run&&!m.reg&&!m.pwm);}
 // Entire motion/settle/cancel session on the333Hz profile, effects mocked.
 for(uint16_t period:{uint16_t(3000),uint16_t(3003),uint16_t(50000)}){
  ++cases;Mock m;LidMotion c(m);auto p=qualified();p.pwm.period_us=period;
  CHECK(c.configure(p));CHECK(c.begin(45));until(m,c,MotionPhase::Ready);
  CHECK(m.profile.period_us==period&&c.imageAllowed(m.t));CHECK(!m.run&&!m.reg&&!m.pwm&&!m.lease);
  c.stop();until(m,c,MotionPhase::Disabled);CHECK(!m.sensor&&!m.adc);
 }
 for(unsigned k=0;k<4;k++){
  ++cases;Mock m;LidMotion c(m);auto p=qualified();p.pwm.period_us=3003;
  if(k==0)p.pwm.period_us=2999;else if(k==1)p.pwm.verified=false;else if(k==2)p.guardVerified=false;else p.clutchVerified=false;
  CHECK(!c.configure(p));CHECK(!c.begin(30));CHECK(!m.run&&!m.reg&&!m.pwm&&!m.lease);
 }
 // No legacy qualifiedprofile may retain motionpermission after failed requalification.
 {++cases;Mock m;LidMotion c(m);auto p=qualified();p.passiveHoldVerified=false;
  CHECK(!c.configure(p));CHECK(!c.configured());CHECK(!c.begin(30));CHECK(!m.lease&&!m.run&&!m.reg&&!m.pwm);}
 for(unsigned k=0;k<3;k++){++cases;Mock m;LidMotion c(m);CHECK(c.configure(qualified()));auto p=qualified();
  if(k==0)p.passiveHoldVerified=false;else if(k==1)p.guardVerified=false;else p.pwm.verified=false;
  CHECK(!c.configure(p));CHECK(!c.configured());CHECK(!c.begin(30));CHECK(!m.lease&&!m.run&&!m.reg&&!m.pwm);
  CHECK(c.configure(qualified()));CHECK(c.begin(30));until(m,c,MotionPhase::Ready);c.stop();until(m,c,MotionPhase::Disabled);}
 {++cases;Mock m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(30));until(m,c,MotionPhase::Moving);
  auto p=qualified();p.passiveHoldVerified=false;CHECK(!c.configure(p));CHECK(c.configured());c.stop();until(m,c,MotionPhase::Disabled);
  CHECK(!m.run&&!m.reg&&!m.pwm&&!m.lease);CHECK(!c.configure(p));CHECK(!c.begin(30));}
 // Fail each acknowledged operation through a successful session, including cleanup.
 Mock trace;LidMotion baseline(trace);CHECK(baseline.configure(qualified()));CHECK(baseline.begin(0));until(trace,baseline,MotionPhase::Ready);baseline.stop();until(trace,baseline,MotionPhase::Disabled);int ops=trace.call;
 for(int point=0;point<ops;point++){++cases;Mock m;m.failCall=point;LidMotion c(m);CHECK(c.configure(qualified()));bool begun=c.begin(0);
  if(begun){for(unsigned i=0;i<2000&&c.phase()!=MotionPhase::Held&&c.phase()!=MotionPhase::Disabled;i++){m.advance();c.poll();if(c.phase()==MotionPhase::Ready)c.stop();}}
  CHECK(!m.run&&!m.reg&&!m.pwm);CHECK(!c.imageAllowed(m.t));CHECK(c.phase()!=MotionPhase::Ready);
 }
 std::printf("{\"scenarios\":%u,\"assertions\":%u,\"operation_failpoints\":%d,\"hardware_effects_mocked\":true}\n",cases,assertions,ops);
}

#endif
