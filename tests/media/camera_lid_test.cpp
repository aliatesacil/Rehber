#include "../../firmware/mechanics/CameraLidController.h"
#include <cassert>
#include <iostream>
#include <limits>
#include <vector>
using namespace rehber::lid;
int checks=0,scenarios=0;
#define CHECK(x) do{++checks;assert(x);}while(0)
struct Mock:Io {
 bool on=false,failOn=false,failOff=false,failStroke=false;
 float mm=0; std::vector<float> moves;
 bool power(bool v)override {if((v&&failOn)||(!v&&failOff))return false;on=v;return true;}
 bool stroke(float v)override {if(failStroke)return false;mm=v;moves.push_back(v);return true;}
};
Config qualified(){return {true,true,true,.4f};} // Test values, NOT hardware calibration.
Sample good(uint32_t t,float a=0){return {t,a,4.2f,.01f,true,false};}
void travel(float from,float to,uint32_t start=0){
 ++scenarios;Mock m;Controller c(m);CHECK(c.arm(qualified()));CHECK(c.request(to,start,good(start,from)));
 float previous=m.mm;uint32_t now=start;
 for(int i=0;i<320 && c.phase()!=Phase::Ready;i++) {
  now+=40;auto s=good(now,m.mm/(3*.017453292519943295f));c.poll(now,s);
  CHECK(std::fabs(m.mm-previous)<=Controller::strokeFor(.32f)+.00001f);previous=m.mm;
  CHECK(!c.imageAllowed(now) || c.phase()==Phase::Ready);
 }
 CHECK(c.phase()==Phase::Ready);CHECK(!m.on);CHECK(c.imageAllowed(now));CHECK(!c.imageAllowed(now+51));
 CHECK(std::fabs(m.mm-Controller::strokeFor(to))<.0001f);
 c.poll(now+40,good(now+40,to<=43?to+2:to-2));CHECK(c.fault()==Fault::Drift);CHECK(!c.imageAllowed(now+40));
}
int main(){
 for(int a=0;a<=45;a+=5)for(int b=0;b<=45;b+=5)travel(a,b);
 travel(0,45,0xfffffff0U);travel(45,0,0xfffffff0U);
 for(int k=0;k<4;k++) {++scenarios;Mock m;Controller c(m);auto cfg=qualified();
  if(k==0){cfg.strokeCalibrated=false;}if(k==1)cfg.guardQualified=false;if(k==2)cfg.clutchQualified=false;if(k==3)cfg.tripCurrentA=0;
  CHECK(!c.arm(cfg));CHECK(!m.on);CHECK(!c.request(10,0,good(0)));CHECK(m.moves.empty());
 }
 for(int k=0;k<12;k++){++scenarios;Mock m;Controller c(m);CHECK(c.arm(qualified()));CHECK(c.request(45,100,good(100)));
  auto s=good(140);Fault expected=Fault::Input;
  if(k==0){s.valid=false;}if(k==1){s.angleDeg=std::numeric_limits<float>::quiet_NaN();}
  if(k==2){s.supplyV=std::numeric_limits<float>::infinity();}if(k==3){s.currentA=-1;}
  if(k==4){s.at=39;expected=Fault::Stale;}if(k==5){s.at=141;expected=Fault::Stale;}
  if(k==6){s.contact=true;expected=Fault::Contact;}if(k==7){s.supplyV=3.69f;expected=Fault::Supply;}
  if(k==8){s.supplyV=4.41f;expected=Fault::Supply;}if(k==9){s.currentA=.401f;expected=Fault::Current;}
  if(k==10){s.angleDeg=46;}if(k==11){s.currentA=std::numeric_limits<float>::quiet_NaN();}
  auto count=m.moves.size();c.poll(140,s);CHECK(c.fault()==expected);CHECK(!m.on);CHECK(m.moves.size()==count);
  CHECK(!c.request(0,180,good(180)));CHECK(!c.imageAllowed(180));
 }
 for(int k=0;k<3;k++){++scenarios;Mock m;Controller c(m);CHECK(c.arm(qualified()));
  float target=k==0?-1:k==1?46:std::numeric_limits<float>::quiet_NaN();
  CHECK(!c.request(target,0,good(0)));CHECK(c.fault()==Fault::Input);CHECK(!m.on);
 }
 for(int k=0;k<3;k++){++scenarios;Mock m;Controller c(m);CHECK(c.arm(qualified()));
  if(k==0){m.failOn=true;}if(k==1)m.failStroke=true;
  if(k<2)CHECK(!c.request(45,0,good(0)));
  else {CHECK(c.request(45,0,good(0)));m.failOff=true;c.stop();}
  CHECK(c.fault()==Fault::Output);CHECK(!c.imageAllowed(0));
 }
 {++scenarios;Mock m;Controller c(m);CHECK(c.arm(qualified()));CHECK(c.request(45,0,good(0)));
  c.poll(51,good(51));CHECK(c.fault()==Fault::ServiceGap);CHECK(!m.on);}
 {++scenarios;Mock m;Controller c(m);CHECK(c.arm(qualified()));CHECK(c.request(45,0,good(0)));
  for(uint32_t t=40;t<=12000;t+=40)c.poll(t,good(t));
  CHECK(c.fault()==Fault::Deadline);CHECK(!m.on);}
 {++scenarios;Mock m;Controller c(m);CHECK(c.arm(qualified()));CHECK(c.request(45,0,good(0)));
  c.poll(40,good(40));auto count=m.moves.size();c.stop();c.poll(80,good(80));
  CHECK(c.phase()==Phase::Disabled);CHECK(!m.on);CHECK(m.moves.size()==count);CHECK(!c.imageAllowed(80));}
 {++scenarios;Mock m;Controller c(m);CHECK(!c.request(45,0,good(0)));CHECK(!m.on);CHECK(m.moves.empty());}
 // Both motion output failures and cut failures invalidate image availability.
 for(int k=0;k<2;k++){++scenarios;Mock m;Controller c(m);CHECK(c.arm(qualified()));CHECK(c.request(k?0:45,0,good(0)));
  if(k)m.failOff=true;else m.failStroke=true;
  c.poll(40,good(40));CHECK(c.fault()==Fault::Output);CHECK(!c.imageAllowed(40));}
 for(int ready=0;ready<2;ready++){++scenarios;Mock m;Controller c(m);CHECK(c.arm(qualified()));CHECK(c.request(0,0,good(0)));
  c.poll(40,good(40));CHECK(c.phase()==Phase::Settling);CHECK(!m.on);
  uint32_t now=40;
  if(ready){for(int i=0;i<13;i++){now+=40;c.poll(now,good(now));}CHECK(c.phase()==Phase::Ready);}
  auto s=good(now+40);s.contact=true;c.poll(now+40,s);CHECK(c.fault()==Fault::Contact);CHECK(!m.on);CHECK(!c.imageAllowed(now+40));}
 std::cout<<"{\"scenarios\":"<<scenarios<<",\"assertions\":"<<checks<<",\"hardware_mocked\":true}\n";
}
