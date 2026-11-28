// One internal ERM driven by the existing HapticCues scheduler: left/right become low/high tones,
// rhythms unchanged, motor off between pulses, battery and PWM faults reported.
#include "../../firmware/haptics/SingleErmHaptic.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <initializer_list>
#include <vector>
using namespace rehber::haptics;using rehber_v10::HapticCue;using rehber_v10::HapticCues;using rehber_v10::HapticState;using rehber_v10::HapticFault;
static unsigned checks=0,cases=0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line%d %s\n",__LINE__,#v);assert(v);}}while(0)
struct Motor{float k,v0,tau,hz=0;void step(float v,float dt){float ss=v<=v0?0:k*(v-v0);hz+=(ss-hz)*(1-std::exp(-dt/tau));}};
struct Pwm:ErmPwm{uint16_t mv=3800,duty=0;bool fail=false;bool setDuty(uint16_t d)override{if(fail)return false;duty=d;return true;}uint16_t batteryMv()override{return mv;}};
struct Pulse{uint32_t on,off;float hz;};
// Runs one cue to completion; returns the pulses seen (tone = motor speed averaged over the last 60 ms of each pulse).
static std::vector<Pulse> play(HapticCue cue,Motor mot,Pwm& pwm,float* maxV=nullptr,ErmModel model={}){
 SingleErmHaptic io(pwm,model);HapticCues c(io);c.begin(0);CHECK(c.request(cue,0));std::vector<Pulse> p;std::vector<float> tr;bool was=false;
 for(uint32_t now=1;now<2000&&c.state()!=HapticState::Idle;now++){c.poll(now);io.poll(now);float v=pwm.duty*1e-3f*pwm.mv*1e-3f;if(maxV)*maxV=std::fmax(*maxV,v);mot.step(v,1);
  bool on=pwm.duty>0;tr.push_back(mot.hz);
  if(on&&!was)p.push_back({now,0,0});
  if(!on&&was){p.back().off=now;float a=0;int n=0;for(uint32_t t=now-60;t<now;t++){a+=tr[t-1];n++;}p.back().hz=a/n;}
  was=on;}
 CHECK(c.state()==HapticState::Idle&&c.fault()==HapticFault::None);return p;}
int main(){
 Motor nominal{105.9f,.8f,32};float maxV=0,worstErr=0;
 for(uint16_t mv:{3400,3800,4350}){
  {++cases;Pwm pwm;pwm.mv=mv;auto p=play(HapticCue::Left,nominal,pwm,&maxV);CHECK(p.size()==1&&p[0].off-p[0].on>=195);
   float e=std::fabs(p[0].hz-100)/100;worstErr=std::fmax(worstErr,e);CHECK(e<=.03f);}
  {++cases;Pwm pwm;pwm.mv=mv;auto p=play(HapticCue::Right,nominal,pwm,&maxV);CHECK(p.size()==1);
   float e=std::fabs(p[0].hz-210)/210;worstErr=std::fmax(worstErr,e);CHECK(e<=.03f);}
  {++cases;Pwm pwm;pwm.mv=mv;auto p=play(HapticCue::Straight,nominal,pwm,&maxV);CHECK(p.size()==2&&p[0].hz<130&&p[1].hz>180);}   // low then high
  {++cases;Pwm pwm;pwm.mv=mv;auto p=play(HapticCue::Arrived,nominal,pwm,&maxV);CHECK(p.size()==4);
   for(int i=0;i<4;i++)CHECK(i%2?p[i].hz>180:p[i].hz<130);
   for(int i=1;i<4;i++)CHECK(p[i].on-p[i-1].off>=99);}                // 100 ms gaps with the motor off
  {++cases;Pwm pwm;pwm.mv=mv;auto p=play(HapticCue::ReadFailed,nominal,pwm,&maxV);CHECK(p.size()==3);for(auto&q:p)CHECK(q.off-q.on>=79&&q.hz>150);}
  {++cases;Pwm pwm;pwm.mv=mv;auto p=play(HapticCue::ReadAccepted,nominal,pwm,&maxV);CHECK(p.size()==2);for(auto&q:p)CHECK(q.off-q.on>=49&&q.hz>70);}}
 CHECK(maxV<=3.6f+1e-3f);
 // Tolerance motor with its one-time calibration (ErmCalibrator) stays on tone.
 {++cases;Motor m{105.9f*1.1f,.65f,45};ErmModel cal;CHECK(ErmCalibrator::fit(1.8f,m.k*(1.8f-m.v0),2.8f,m.k*(2.8f-m.v0),cal));
  Pwm pwm;auto l=play(HapticCue::Left,m,pwm,nullptr,cal),r=play(HapticCue::Right,m,pwm,nullptr,cal);
  CHECK(std::fabs(l[0].hz-100)<=4&&std::fabs(r[0].hz-210)<=8);}
 // STOP mid-pulse: duty 0 on the next tick.
 {++cases;Pwm pwm;SingleErmHaptic io(pwm);HapticCues c(io);c.begin(0);CHECK(c.request(HapticCue::Left,0));
  for(uint32_t n=1;n<=150;n++){c.poll(n);io.poll(n);}CHECK(pwm.duty>0);c.stop();io.poll(151);CHECK(pwm.duty==0&&c.state()==HapticState::Idle);}
 // Low battery: the cue is refused as an output fault instead of a weak buzz.
 {++cases;Pwm pwm;pwm.mv=1700;SingleErmHaptic io(pwm);HapticCues c(io);c.begin(0);CHECK(c.request(HapticCue::Right,0));
  for(uint32_t n=1;n<=150;n++){c.poll(n);io.poll(n);}CHECK(c.state()==HapticState::Fault&&c.fault()==HapticFault::Output&&pwm.duty==0);}
 // PWM write failure: unhealthy, motor commanded off, cue faults.
 {++cases;Pwm pwm;SingleErmHaptic io(pwm);HapticCues c(io);c.begin(0);pwm.fail=true;CHECK(c.request(HapticCue::Left,0));
  for(uint32_t n=1;n<=150;n++){c.poll(n);io.poll(n);}CHECK(!io.healthy()&&c.state()==HapticState::Fault);}
 std::printf("{\"left_hz\":%.0f,\"right_hz\":%.0f,\"worst_tone_error_pct\":%.1f,\"max_avg_motor_V\":%.2f,\"scenarios\":%u,\"assertions\":%u}\n",
  SingleErmHaptic::leftHz,SingleErmHaptic::rightHz,worstErr*100,maxV,cases,checks);
}
