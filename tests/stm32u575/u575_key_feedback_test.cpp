// STOP acknowledgement for blind users: a busy READ session that is stopped emits one
// long haptic pulse; idle/held/cable stops stay silent; old cue patterns are unchanged.
#include "../../firmware/stm32u575/RehberU575KeyFeedback/LidReadControl.h"
#include "../../firmware/stm32u575/RehberU575KeyFeedback/HapticCues.h"
#include <cassert>
#include <cstdio>
#include <vector>
using namespace rehber_v11;
static unsigned checks=0,cases=0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line%d %s\n",__LINE__,#v);assert(v);}}while(0)
struct Io:LidReadIo {
 uint32_t t=0;bool ready=false,moving=false,capturing=false,alive=false,hardHeld=false,failCue=false;
 unsigned moves=0,stops=0;std::vector<LidReadCue> cues;
 uint32_t now()const override{return t;}
 bool externalBusy()const override{return false;}
 bool feedbackBusy()const override{return false;}
 bool move(float)override{if(moving||capturing||alive)return false;++moves;moving=true;ready=false;return true;}
 bool motionReady()const override{return ready;}
 bool motionFault()const override{return false;}
 bool captureBegin()override{if(!ready)return false;capturing=true;return true;}
 bool captureFault()const override{return false;}
 bool image(LidImageView& v)const override{if(!alive)return false;v={nullptr,0,0,t};return false;}
 bool releaseImage(uint32_t)override{alive=false;return true;}
 void stopMotion()override{++stops;moving=ready=false;}
 void cancelCapture()override{capturing=alive=false;}
 bool clean()const override{return !moving&&!ready&&!capturing&&!alive&&!hardHeld;}
 bool held()const override{return hardHeld;}
 bool cue(LidReadCue c)override{cues.push_back(c);return !failCue;}
 void quietCue()override{}
 bool navigation()override{return true;}
};
struct Rig {
 Io io;LidReadControl ui;Rig():ui(io){}
 void tick(bool read=false,bool stop=false,bool cable=false){io.t+=5;ui.poll(read,stop,cable);}
 void wait(unsigned n,bool r=false,bool s=false,bool c=false){for(unsigned i=0;i<n;i++)tick(r,s,c);}
 void start(){wait(6);wait(25,true);wait(6);CHECK(ui.phase()==LidReadPhase::Moving);}
};
static unsigned stopped(const Io& io){unsigned n=0;for(auto c:io.cues)n+=c==LidReadCue::Stopped;return n;}
struct Pins:rehber_v10::HapticIo {
 std::vector<std::pair<uint32_t,int>> on;uint32_t*clock;int side=-1;
 void allOff()override{side=-1;}
 bool drive(rehber_v10::HapticSide s)override{side=int(s);on.push_back({*clock,side});return true;}
};
// Total ON time and pulse count of one cue, sampled every 5 ms.
static void pattern(rehber_v10::HapticCue cue,unsigned& pulses,unsigned& onMs){
 uint32_t t=0;Pins p;p.clock=&t;rehber_v10::HapticCues h(p);h.begin(t);CHECK(h.request(cue,t));
 pulses=onMs=0;int last=-1;
 for(unsigned i=0;i<800;i++){t+=5;h.poll(t);if(p.side>=0){onMs+=5;if(last<0)++pulses;}last=p.side;}
 CHECK(h.state()==rehber_v10::HapticState::Idle);
}
int main(){
 {++cases;Rig r;r.start();r.tick(false,true);CHECK(r.ui.cancelled()&&r.io.stops==1);CHECK(stopped(r.io)==1&&r.io.cues.back()==LidReadCue::Stopped);}
 {++cases;Rig r;r.start();r.io.moving=false;r.io.ready=true;r.tick();CHECK(r.ui.phase()==LidReadPhase::Aim);r.tick(false,true);CHECK(stopped(r.io)==1);}
 {++cases;Rig r;r.wait(10);r.tick(false,true);CHECK(stopped(r.io)==0&&r.io.cues.empty());}                  // idle STOP: silent
 {++cases;Rig r;r.start();r.tick(false,true);r.wait(5,false,true);CHECK(stopped(r.io)==1);}                  // held STOP: one cue only
 {++cases;Rig r;r.start();r.tick(false,false,true);CHECK(r.ui.cancelled()&&stopped(r.io)==0);}              // cable stop: silent
 {++cases;Rig r;r.start();r.io.failCue=true;r.tick(false,true);CHECK(r.ui.cancelled()&&r.io.stops==1&&r.ui.fault()==LidReadFault::Cancelled);} // failed cue never blocks STOP
 {++cases;Rig r;r.start();r.tick(false,true);r.wait(4);r.start();r.tick(false,true);CHECK(stopped(r.io)==2);} // a new session acknowledges again
 {++cases;unsigned n,ms;pattern(rehber_v10::HapticCue::Stopped,n,ms);CHECK(n==1&&ms>=395&&ms<=405);}
 {++cases;unsigned n,ms;pattern(rehber_v10::HapticCue::ReadAccepted,n,ms);CHECK(n==2&&ms<=110);}
 {++cases;unsigned n,ms;pattern(rehber_v10::HapticCue::ReadFailed,n,ms);CHECK(n==3&&ms<=250);}
 {++cases;unsigned n,ms;pattern(rehber_v10::HapticCue::Arrived,n,ms);CHECK(n==4);}
 {++cases;unsigned n,ms;pattern(rehber_v10::HapticCue::Left,n,ms);CHECK(n==1&&ms<=205);}
 std::printf("PASS: %u key-feedback scenarios, %u assertions\n",cases,checks);
}
