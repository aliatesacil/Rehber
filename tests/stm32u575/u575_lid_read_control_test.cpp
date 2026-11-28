#include "../../firmware/stm32u575/RehberU575LidReadControl/LidReadControl.h"
#include <cassert>
#include <cstdio>
#include <vector>
using namespace rehber_v11;
static unsigned checks=0,cases=0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line%d %s\n",__LINE__,#v);assert(v);}}while(0)
struct Io:LidReadIo {
 uint32_t t=0;bool qualified=true,external=false,feedback=false,ready=false,moving=false,capturing=false,alive=false,hardHeld=false,failRelease=false,failCue=false,failCapture=false,failMotion=false;
 unsigned moves=0,captures=0,stops=0,cancels=0,releases=0,navs=0;uint32_t epoch=0;
 uint8_t bytes[4]={1,2,3,4};std::vector<float> angles;std::vector<LidReadCue> cues;
 uint32_t now()const override{return t;}
 bool externalBusy()const override{return external;}
 bool feedbackBusy()const override{return feedback;}
 bool move(float a)override{if(!qualified||external||moving||capturing||alive)return false;++moves;angles.push_back(a);moving=true;ready=false;return true;}
 bool motionReady()const override{return ready;}
 bool motionFault()const override{return failMotion;}
 bool captureBegin()override{if(!ready||failCapture||moving||alive||external)return false;++captures;capturing=true;return true;}
 bool captureFault()const override{return failCapture;}
 bool image(LidImageView& v)const override{if(!alive)return false;v={bytes,4,epoch,t};return true;}
 bool releaseImage(uint32_t ticket)override{if(!alive||ticket!=epoch||failRelease)return false;++releases;alive=false;return true;}
 void stopMotion()override{++stops;moving=ready=false;}
 void cancelCapture()override{++cancels;capturing=alive=false;}
 bool clean()const override{return !moving&&!ready&&!capturing&&!alive&&!hardHeld;}
 bool held()const override{return hardHeld;}
 bool cue(LidReadCue c)override{cues.push_back(c);return !failCue;}
 void quietCue()override{feedback=false;}
 bool navigation()override{++navs;return !external;}
};
struct Rig {
 Io io;LidReadControl ui;Rig(uint32_t at=0):ui(io){io.t=at;}
 void tick(bool read=false,bool stop=false,bool cable=false,unsigned ms=5){io.t+=ms;ui.poll(read,stop,cable);}
 void wait(unsigned n,bool r=false,bool s=false,bool c=false){for(unsigned i=0;i<n;i++)tick(r,s,c);}
 void arm(){wait(6);}
 void click(){wait(25,true);wait(6);}
 void aim(){arm();click();CHECK(ui.phase()==LidReadPhase::Moving);io.moving=false;io.ready=true;tick();CHECK(ui.phase()==LidReadPhase::Aim);wait(6);}
 void frame(){aim();click();CHECK(ui.phase()==LidReadPhase::Capturing);io.capturing=false;io.alive=true;++io.epoch;tick();CHECK(ui.phase()==LidReadPhase::Image);wait(6);}
};
int main(){
 {++cases;Rig r;r.wait(900,true);r.wait(6);CHECK(r.io.moves==0&&r.io.navs==0);r.click();CHECK(r.io.moves==1&&r.io.angles[0]==30);}
 {++cases;Rig r;r.io.qualified=false;r.arm();r.click();r.wait(4);CHECK(!r.io.moves&&!r.io.captures&&!r.io.navs);CHECK(r.ui.phase()==LidReadPhase::Idle);CHECK(r.io.cues.back()==LidReadCue::Refused);}
 {++cases;Rig r;r.arm();r.wait(700,true);CHECK(r.io.navs==1&&!r.io.moves);r.wait(900,true);r.wait(6);CHECK(r.io.navs==1&&!r.io.moves);}
 {++cases;Rig r;r.aim();CHECK(r.io.cues.back()==LidReadCue::Ready);r.wait(700,true);CHECK(r.io.moves==1&&r.io.navs==0);r.wait(6);CHECK(r.io.moves==2&&r.io.angles.back()==45);}
 for(float expected:{45.f,0.f,15.f,30.f}){++cases;Rig r;r.aim();unsigned steps=expected==45?1:expected==0?2:expected==15?3:4;for(unsigned i=0;i<steps;i++){r.wait(700,true);r.wait(6);r.io.moving=false;r.io.ready=true;r.tick();r.wait(6);}CHECK(r.io.angles.back()==expected&&r.io.navs==0);}
 {++cases;Rig r;r.aim();r.click();CHECK(r.io.captures==1&&r.ui.phase()==LidReadPhase::Capturing);r.io.alive=true;r.io.capturing=false;r.io.epoch=1;r.tick();CHECK(r.ui.phase()==LidReadPhase::Image&&r.io.cues.back()==LidReadCue::Image);}
 for(unsigned held:{1u,3u,5u,350u,599u,2100u}){++cases;Rig r;r.aim();r.wait(held,true);r.wait(6);CHECK(r.io.moves==1&&r.io.captures==0&&r.io.navs==0);}
 for(unsigned mode=0;mode<4;mode++)for(unsigned phase=0;phase<4;phase++){
  ++cases;Rig r;
  if(phase==0){r.arm();r.click();}else if(phase==1)r.aim();else if(phase==2){r.aim();r.click();}else r.frame();
  if(mode==0)r.tick(false,true);
  if(mode==1)r.tick(false,false,true);
  if(mode==2){r.io.external=true;r.tick();}
  if(mode==3)r.tick(false,false,false,51);
  CHECK(!r.io.moving&&!r.io.capturing&&!r.io.alive);CHECK(r.io.stops==1&&r.io.cancels==1);CHECK(r.ui.phase()==LidReadPhase::Stopping);
  r.wait(10,false,mode==0,mode==1);CHECK(r.io.stops==1&&r.io.cancels==1);r.io.external=false;r.wait(10);CHECK(r.ui.phase()==LidReadPhase::Idle);
  CHECK(r.io.angles.size()==1&&r.io.angles.front()==30); // STOP/expiry never requests closing0deg.
 }
 for(unsigned mode=0;mode<3;mode++){
  ++cases;Rig r;r.frame();LidImageView v{};CHECK(r.ui.borrowImage(v));LidImageView second{};CHECK(!r.ui.borrowImage(second));CHECK(v.ticket==1&&v.data==r.io.bytes);
  if(mode==0)r.tick(false,true);
  if(mode==1)r.tick(false,false,true);
  if(mode==2)r.tick(false,false,false,51);
  CHECK(r.ui.cancelled()&&r.ui.borrowed()&&r.io.alive&&r.io.cancels==0&&r.io.releases==0);CHECK(r.ui.frameCancelled(v.ticket));
  r.wait(800,true);CHECK(r.io.moves==1&&r.io.alive);CHECK(v.data[0]==1&&v.data[3]==4);CHECK(!r.ui.finishImage(v.ticket+1));CHECK(r.ui.finishImage(v.ticket));CHECK(!r.io.alive&&r.io.releases==1);r.wait(10);CHECK(r.ui.phase()==LidReadPhase::Idle);
 }
 {++cases;Rig r;r.frame();LidImageView v{};CHECK(r.ui.borrowImage(v));r.wait(7000);CHECK(r.io.alive&&!r.ui.cancelled());CHECK(!r.ui.frameCancelled(v.ticket));r.wait(700,true);r.wait(6);CHECK(r.io.moves==1&&r.io.alive);CHECK(r.ui.finishImage(v.ticket));r.wait(8);CHECK(r.ui.phase()==LidReadPhase::Idle);CHECK(r.io.cues.back()==LidReadCue::Image);}
 {++cases;Rig r;r.frame();LidImageView v{};CHECK(r.ui.borrowImage(v));r.io.failRelease=true;CHECK(!r.ui.finishImage(v.ticket));CHECK(r.io.alive&&r.ui.borrowed()&&r.ui.cancelled());CHECK(r.ui.fault()==LidReadFault::Cleanup);}
 {++cases;Rig r;r.frame();LidImageView v{};CHECK(r.ui.borrowImage(v));r.io.external=true;r.wait(1000,true);CHECK(r.io.alive&&r.ui.borrowed()&&!r.ui.cancelled());CHECK(r.io.moves==1&&r.io.captures==1);CHECK(r.ui.finishImage(v.ticket));r.wait(8);CHECK(r.ui.phase()==LidReadPhase::Idle);}
 {++cases;Rig r;r.frame();r.click();CHECK(r.io.releases==1&&r.io.moves==2&&r.ui.phase()==LidReadPhase::Moving);}
 {++cases;Rig r;r.aim();r.wait(6001);r.wait(8);CHECK(r.ui.phase()==LidReadPhase::Idle&&r.ui.fault()==LidReadFault::Expired);CHECK(r.io.moves==1&&r.io.angles.back()==30);}
 {++cases;Rig r;r.frame();r.wait(6001);r.wait(8);CHECK(!r.io.alive&&r.ui.phase()==LidReadPhase::Idle);CHECK(r.io.moves==1);}
 {++cases;Rig r;r.arm();r.click();r.io.hardHeld=true;r.tick(false,true);r.tick();CHECK(r.ui.phase()==LidReadPhase::Held);r.wait(1000,true);CHECK(r.io.moves==1);}
 {++cases;Rig r;r.arm();r.click();r.io.failMotion=true;r.tick();CHECK(r.ui.fault()==LidReadFault::Motion&&!r.io.moving);}
 {++cases;Rig r;r.aim();r.io.failCapture=true;r.click();CHECK(r.ui.phase()==LidReadPhase::Idle&&r.io.captures==0&&r.ui.fault()==LidReadFault::Capture&&r.io.cues.back()==LidReadCue::Refused);}
 {++cases;Rig r;r.io.failCue=true;r.arm();r.click();r.io.moving=false;r.io.ready=true;r.tick();CHECK(r.ui.phase()==LidReadPhase::Stopping&&r.ui.fault()==LidReadFault::Feedback&&!r.io.ready);}
 {++cases;Rig r(UINT32_MAX-4000);r.frame();LidImageView v{};CHECK(r.ui.borrowImage(v));CHECK(r.ui.finishImage(v.ticket));r.wait(8);CHECK(r.ui.phase()==LidReadPhase::Idle);}
 // Press made during motion/feedback/USB can never become a queued camera action.
 for(unsigned mode=0;mode<3;mode++){++cases;Rig r;r.arm();r.click();r.io.feedback=mode==0;r.io.moving=mode==1;r.wait(100,true,false,mode==2);r.io.feedback=r.io.moving=false;r.io.ready=true;r.tick(true);r.wait(6);r.wait(20);CHECK(r.io.captures==0);}
 std::printf("{\"scenarios\":%u,\"assertions\":%u,\"READ_STOP_USB_and_consumer_effects_mocked\":true,\"actual_control_header\":true}\n",cases,checks);
}
