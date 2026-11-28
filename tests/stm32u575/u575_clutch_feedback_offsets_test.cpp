#define REHBER_SLIDER_FIXTURE_ONLY
#include "u575_clutch_feedback_motion_test.cpp"
struct Observed:Mock {
 int injected=0;unsigned starts=0,arms=0;uint16_t initialPulse=0;
 bool pwmStart(const RehberLidPwmProfile& p,uint16_t value)override{starts++;initialPulse=value;return Mock::pwmStart(p,value);}
 bool output(RehberLidOutput o,bool h)override{if(o==LID_ARM&&h)arms++;return Mock::output(o,h);}
 bool sample(MotionSample& s,bool electrical)override{
  if(!Mock::sample(s,electrical))return false;
  switch(injected){
   case 1:s.slider.valid=false;break;
   case 2:s.slider.at=t-21;break;
   case 3:s.slider.mm=std::numeric_limits<float>::quiet_NaN();break;
   case 4:s.slider.mm=std::numeric_limits<float>::infinity();break;
   case 5:s.slider.mm=-.001f;break;
   case 6:s.slider.mm=9.001f;break;
   case 7:s.slider.at=t+1;break;
   case 8:s.slider.at=t-11;break; // fresh alone, too far from Hall timestamp
   case 9:s.slider.mm+=.201f;break;
   case 10:s.slider.mm+=.06f;break;
   case 11:s.hall.angle+=1.2f;break; // drift before ARM, below slip threshold
  }return true;
 }
};
int main(){
 // Independent arbitrary clutch offsets, both PWM endpoint polarities, and
 // feasible/infeasible target ranges. Motion is driven by a two-body plant.
 unsigned feasible=0,rejected=0;
 for(bool reverse:{false,true})for(float input:{0.f,.5f,3.5f,6.f,8.5f,9.f})for(float angle:{0.f,15.f,45.f})for(float target:{0.f,15.f,45.f}){
  ++cases;Observed m;m.slider=input;m.angle=angle;LidMotion c(m);auto p=qualified();
  if(reverse){p.pwm.pulse_zero_us=2000;p.pwm.pulse_nine_us=1000;}
  CHECK(c.configure(p));CHECK(c.begin(target));float end=input+lidTravelMm(target-angle);
  if(end<0||end>9){until(m,c,MotionPhase::Held);CHECK(c.fault()==MotionFault::SliderRange);CHECK(m.starts==0&&m.arms==0);rejected++;}
  else{until(m,c,MotionPhase::Ready);float expected=p.pwm.pulse_zero_us+(int(p.pwm.pulse_nine_us)-int(p.pwm.pulse_zero_us))*input/9.f;
   CHECK(m.initialPulse==uint16_t(expected+.5f));CHECK(m.starts==1&&m.arms==1);CHECK(std::fabs(m.angle-target)<=.8f);CHECK(c.imageAllowed(m.t));feasible++;}
 }
 // Input-dependent camera range is rejected before PWM or servo power.
 {++cases;Observed m;m.slider=8.9f;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(45));until(m,c,MotionPhase::Held);CHECK(c.fault()==MotionFault::SliderRange&&m.starts==0&&m.arms==0&&!m.run&&!m.reg);}
 // Current input position, not camera angle or last session, seeds PWM.
 {++cases;Observed m;m.slider=6;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(45));until(m,c,MotionPhase::Ready);CHECK(m.initialPulse==1667);c.stop();until(m,c,MotionPhase::Disabled);
  m.slider=4.5f;m.angle=20;CHECK(c.begin(0));until(m,c,MotionPhase::Ready);CHECK(m.initialPulse==1500&&std::fabs(m.angle)<.8f);}
 // Invalid physical data cannot reach ARM, even with a synthetically verified
 // profile. Missing data waits boundedly while PWM/power remain off.
 for(int fault=1;fault<=8;fault++){
  ++cases;Observed m;m.injected=fault;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(20));until(m,c,MotionPhase::Held,1000);
  CHECK(m.starts==0&&m.arms==0&&!m.run&&!m.reg&&!m.pwm&&!c.imageAllowed(m.t));
 }
 // Loss/bad timestamp/invalid number in each active phase cuts in the next
 // foreground poll. Cleanup must still release a discharged rail without
 // waiting for the missing position channel.
 for(auto phase:{MotionPhase::OffCheck,MotionPhase::Preparing,MotionPhase::Arming,MotionPhase::Ramping,MotionPhase::Moving,MotionPhase::Coasting,MotionPhase::Settling,MotionPhase::Ready})for(int fault=1;fault<=8;fault++){
  ++cases;Observed m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(0));until(m,c,phase);m.injected=fault;m.advance();c.poll();CHECK(!m.run&&!m.reg&&!m.pwm&&!c.imageAllowed(m.t));CHECK(c.fault()==MotionFault::SliderFeedback);until(m,c,MotionPhase::Held);CHECK(!m.lease);
  unsigned starts=m.starts;CHECK(!c.begin(0));CHECK(m.starts==starts); // no retry/homing
 }
 for(auto phase:{MotionPhase::Preparing,MotionPhase::Arming})for(int injected:{10,11}){
  ++cases;Observed m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(0));until(m,c,phase);m.injected=injected;m.advance();c.poll();CHECK(c.fault()==MotionFault::SliderFeedback&&!m.run&&!m.reg&&!m.pwm);}
 // A blocked output lets the actual input move: detect the changing clutch
 // offset while current is below the overcurrent threshold.
 {++cases;Observed m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(45));until(m,c,MotionPhase::Moving);m.stuckAngle=true;auto began=m.t;until(m,c,MotionPhase::Held,1200);CHECK(c.fault()==MotionFault::CouplingSlip);CHECK(m.t-began<1000&&!m.run&&!m.reg&&!m.pwm);CHECK(!c.begin(45));}
 // Coupled unpowered movement preserves the input-output offset but still
 // invalidates the passive camera pose and capture permission.
 {++cases;Observed m;LidMotion c(m);CHECK(c.configure(qualified()));CHECK(c.begin(0));until(m,c,MotionPhase::Ready);m.angle+=2;m.slider+=lidTravelMm(2);m.advance();c.poll();CHECK(c.fault()==MotionFault::Drift&&!c.imageAllowed(m.t));}
 // Modulo timestamps: accepted age/skew boundaries and rejected future data.
 for(uint32_t now:{0U,5U,0xfffffff0U}){
  ++cases;auto p=qualified().slider;CHECK(sliderFresh(p,{3,now-20,true},now-10,now));CHECK(!sliderFresh(p,{3,now-21,true},now-11,now));CHECK(!sliderFresh(p,{3,now+1,true},now,now));CHECK(!sliderFresh(p,{3,now-11,true},now,now));
 }
 for(unsigned k=0;k<8;k++){
  ++cases;Observed m;LidMotion c(m);auto p=qualified();CHECK(c.configure(p));
  switch(k){case 0:p.slider.verified=false;break;case 1:p.slider.maxAgeMs=21;break;case 2:p.slider.maxAgeMs=0;break;case 3:p.slider.maxSkewMs=11;break;case 4:p.slider.maxCouplingDeltaMm=std::numeric_limits<float>::quiet_NaN();break;case 5:p.slider.maxCouplingDeltaMm=.201f;break;case 6:p.slider.maxStartDriftMm=.051f;break;case 7:p.slider.maxCouplingDeltaMm=.019f;break;}
  CHECK(!c.configure(p)&&!c.configured()&&!c.begin(0));CHECK(m.starts==0&&m.arms==0);
 }
 std::printf("{\"scenarios\":%u,\"assertions\":%u,\"feasible_offset_sessions\":%u,\"range_rejected_before_PWM\":%u,\"hardware_effects_mocked\":true}\n",cases,assertions,feasible,rejected);
}
