// v61 drum drive: speed targets, smoothness (no velocity/acceleration jumps), smooth STOP,
// range and missed-step checks. Optional argv[1]: CSV of the -45 -> +45 sweep (t_us, microsteps)
// for the wrist-vibration model (scripts/hardware/drum_vibration_v61.py).
#include "../../firmware/mechanics/DrumMotion.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>
using namespace rehber::mechanics;
static unsigned checks=0,cases=0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line%d %s\n",__LINE__,#v);assert(v);}}while(0)
struct Run{std::vector<int32_t> p;float seconds=0;};
static Run run(DrumMotion& m,float to,uint32_t t0=1000,int stopAtMs=-1){
 Run r;CHECK(m.moveTo(to,t0));uint32_t t=t0;
 for(int ms=0;ms<2000&&m.moving();ms++){if(ms==stopAtMs)m.stop(t);r.p.push_back(m.poll(t));t+=1000;}
 r.p.push_back(m.poll(t));r.seconds=(r.p.size()-1)*1e-3f;return r;}
// Velocity (full steps/s) and acceleration from 1 ms samples, smoothed over 5 ms to remove
// microstep rounding (16 microsteps = one full step).
static void kinematics(const Run& r,float& vmax,float& amax,float& dvmax,bool& monotone,int sign){
 vmax=amax=dvmax=0;monotone=true;std::vector<float> v;
 for(size_t i=5;i<r.p.size();i++)v.push_back((r.p[i]-r.p[i-5])/16.f/5e-3f);
 for(size_t i=1;i<r.p.size();i++)if((r.p[i]-r.p[i-1])*sign<0)monotone=false;
 for(size_t i=0;i<v.size();i++){vmax=std::fmax(vmax,std::fabs(v[i]));if(i>=5){float a=(v[i]-v[i-5])/5e-3f;amax=std::fmax(amax,std::fabs(a));}
  if(i)dvmax=std::fmax(dvmax,std::fabs(v[i]-v[i-1]));}
}
int main(int argc,char**argv){
 DrumGeometry g;DrumLimits l;
 {++cases;DrumMotion m;CHECK(std::fabs(g.microstepsPerDeg()-35.5556f)<1e-3f);CHECK(m.moveTo(-45,0));while(m.moving())m.poll(1000000);CHECK(m.position()==-1600);
  Run r=run(m,45);float vmax,amax,dv;bool mono;kinematics(r,vmax,amax,dv,mono,1);
  CHECK(r.p.back()==1600);CHECK(r.seconds<=.45f);CHECK(mono);
  CHECK(vmax<=l.maxFullStepsPerS*1.03f);CHECK(amax<=l.maxFullStepsPerS2*1.10f);
  CHECK(dv<=25&&r.seconds<=.45f);   // full steps/s change per 1 ms: no velocity jump anywhere
  CHECK(std::fabs(r.p[1]-r.p[0])<=2&&std::fabs(r.p[r.p.size()-1]-r.p[r.p.size()-2])<=2);   // starts and ends at rest
  if(argc>1){FILE*f=std::fopen(argv[1],"w");CHECK(f);std::fprintf(f,"t_ms,microsteps\n");for(size_t i=0;i<r.p.size();i++)std::fprintf(f,"%zu,%d\n",i,r.p[i]);std::fclose(f);}
  std::printf("{\"sweep_m45_p45_s\":%.3f,\"peak_fullsteps_s\":%.0f,\"peak_fullsteps_s2\":%.0f,",r.seconds,vmax,amax);}
 {++cases;DrumMotion m;Run r=run(m,45);float vmax,amax,dv;bool mono;kinematics(r,vmax,amax,dv,mono,1);
  CHECK(r.p.back()==1600&&r.seconds<=.35f&&mono);std::printf("\"up_0_p45_s\":%.3f,",r.seconds);}
 {++cases;DrumMotion m;Run r=run(m,-30);bool mono;float a,b,c;kinematics(r,a,b,c,mono,-1);CHECK(mono&&r.p.back()==int32_t(std::lround(-30*g.microstepsPerDeg())));}
 // STOP in the middle of a full sweep: rest within 150 ms, no reversal, no velocity jump,
 // deceleration inside the limit, inside range.
 for(int at:{20,100,200,300}){++cases;DrumMotion m;CHECK(m.moveTo(-45,0));while(m.moving())m.poll(1000000);
  Run r=run(m,45,1000,at);float vmax,amax,dv;bool mono;kinematics(r,vmax,amax,dv,mono,1);
  CHECK(mono&&dv<=25&&!m.moving()&&amax<=l.maxStopFullStepsPerS2*1.15f);CHECK(r.p.back()<=1600&&r.p.back()>=-1600);
  float stopMs=(r.seconds-at*1e-3f)*1e3f,overrun=(r.p.back()-r.p[at])/g.microstepsPerDeg();
  CHECK(stopMs<=112&&overrun<=18);   // STOP: rest within 110 ms (+2 bookkeeping samples), at most 18 deg further
  if(at==200)std::printf("\"stop_time_from_full_speed_ms\":%.0f,",stopMs);
  if(at==200)std::printf("\"stop_from_mid_sweep_overrun_deg\":%.1f,",(r.p.back()-r.p[at])/g.microstepsPerDeg());}
 {++cases;DrumMotion m;CHECK(!m.moveTo(60,0)&&m.fault()==DrumFault::Range);CHECK(!m.moving());}
 {++cases;DrumMotion m;Run r=run(m,30);CHECK(m.verify(29));CHECK(!m.verify(25)&&m.fault()==DrumFault::MissedSteps);m.rehome(25);CHECK(m.fault()==DrumFault::None&&std::fabs(m.angleDeg()-25)<.05f);}
 {++cases;DrumMotion m;CHECK(m.moveTo(10,0));CHECK(!m.moveTo(20,500));}   // no queued moves
 std::printf("\"scenarios\":%u,\"assertions\":%u}\n",cases,checks);
}
