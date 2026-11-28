#include "NrfFake.h"
#include "SharedPeripheralIo.h"
#include "SharedResetGuard.h"
#include "CameraSession.h"
using namespace rehber_v10;
unsigned checks=0;
#define CHECK(x) do{assert(x);++checks;}while(0)
struct Capture {
 bool working=false,clean=true,ok=true,cancelled=false;unsigned releases=0;
 bool busy()const{return working;}
 bool quiescent()const{return !working&&clean;}
 bool request(){if(!quiescent())return false;working=true;cancelled=false;return true;}
 void cancel(){cancelled=true;}
 bool successful()const{return ok&&!cancelled;}
 void release(){assert(!working);++releases;}
};
struct Signals:CameraSignals,PeripheralQuiet {
 Fake& f;Capture& cap;bool clock=false;
 Signals(Fake& b,Capture& c):f(b),cap(c){}
 bool quiesce()override{clock=false;if(cap.busy())cap.cancel();return cap.quiescent();}
 bool quiet()override{return quiesce();}
 bool startClock(uint32_t hz)override{clock=cap.quiescent()&&hz==20000000;return clock;}
 uint32_t nowMs()const override{return f.now;}
};
struct Rig {
 Fake f;Capture cap;Signals signals{f,cap};SharedResetGuard guard{f,signals};
 NrfSystemController power{guard};SharedCameraIo io{power,signals};CameraPower camera{io};
 CameraSession<Capture> shot{power,camera,cap};
 Rig(){off(f,power);}
 void tick(unsigned n=1){while(n--){++f.now;guard.poll();power.poll();shot.poll(f.now);}}
 void captureReady(){CHECK(shot.start(f.now));for(int i=0;i<2000&&!cap.busy();++i)tick();CHECK(cap.busy()&&signals.clock);}
};
struct Audio:AudioI2s {
 bool running=false;unsigned stops=0;
 bool start16kStereo16()override{running=true;return true;}
 bool write(const int16_t*,size_t n,size_t& a)override{a=n;return running;}
 void stopAndClear()override{running=false;++stops;}
};
int main(){
 {Rig r;CHECK(r.power.peripheralsSafe());for(uint8_t b:{5,7,8,9,10,11,12,13,14,15,16,255})CHECK(!r.power.peripheralOutput(b,true));
  CHECK(r.power.peripheralOutput(0,true));CHECK(!r.power.start());CHECK(!r.power.peripheralOutput(6,true));
  CHECK(r.power.peripheralOutput(1,true));CHECK((r.f.reg[0][2]&3)==3);CHECK(r.power.peripheralOutput(1,false));CHECK((r.f.reg[0][2]&1)==1);
  CHECK(r.power.peripheralOutput(0,false));CHECK(r.power.peripheralsSafe());CHECK(r.power.peripheralOutput(6,true));
  CHECK(!r.power.peripheralOutput(0,true));CHECK(!r.power.start());CHECK(r.power.peripheralOutput(6,false));CHECK(r.power.start());
  r.tick(200);CHECK(r.power.ready());CHECK(!r.power.peripheralOutput(0,true));r.power.stop();r.tick(100);CHECK(r.power.state()==NrfBoardState::Off);}
 {Rig r;r.captureReady();CHECK((r.f.reg[0][2]&0x1f)==0x17);CHECK(!r.power.start());
  r.cap.working=false;r.tick(1000);CHECK(r.shot.state()==ShotState::Done&&r.power.peripheralsSafe()&&!r.signals.clock);
  CHECK(r.power.start());r.tick(200);CHECK(r.power.ready());}
 // Every startup checkpoint can be cancelled; no automatic restart after STOP.
 for(unsigned at=0;at<650;at+=5){Rig r;CHECK(r.shot.start(r.f.now));r.tick(at);r.shot.cancel();
  if(r.cap.busy()){const uint8_t latch=r.f.reg[0][2];r.tick(50);CHECK(r.cap.cancelled&&r.f.reg[0][2]==latch);r.cap.working=false;}
  uint8_t before=r.f.reg[0][2]&7;
  for(unsigned i=0;i<1000;++i){r.tick();const uint8_t after=r.f.reg[0][2]&7;assert(!(after&~before));before=after;}
  CHECK(!r.shot.active()&&r.shot.state()==ShotState::Fault&&r.power.peripheralsSafe());}
 {Rig r;r.captureReady();const auto latch=r.f.reg[0][2];r.shot.cancel();r.tick(1000);
  CHECK(r.cap.cancelled&&r.cap.busy()&&r.f.reg[0][2]==latch&&!r.guard.pending());
  CHECK(!r.shot.start(r.f.now));r.cap.working=false;r.tick(1000);CHECK(r.power.peripheralsSafe()&&r.shot.fault()==ShotFault::Cancelled);}
 {Rig r;r.captureReady();r.tick(12000);CHECK(r.cap.cancelled&&r.shot.fault()==ShotFault::Timeout&&r.shot.active());
  r.cap.working=false;r.tick(1000);CHECK(!r.shot.active()&&r.power.peripheralsSafe());}
 {Rig r;r.captureReady();const auto cuts=r.f.cuts;r.f.reg[0][2]^=1;r.tick(50);
  CHECK(r.power.state()==NrfBoardState::Held&&r.guard.pending()&&r.f.levels[48]);CHECK(r.cap.cancelled&&!r.signals.clock);
  uint8_t v=0;CHECK(!r.guard.readRegister(0x74,0,v)&&!r.guard.writeRegister(0x74,2,8)&&!r.guard.uartBegin());
  CHECK(!r.guard.output(48,true));CHECK(!r.power.begin());CHECK(r.f.cuts==cuts);
  r.cap.working=false;r.tick(50);CHECK(!r.guard.pending()&&!r.f.levels[48]&&!r.shot.active());
  CHECK(r.power.begin());r.tick(100);CHECK(r.power.state()==NrfBoardState::Off);CHECK(r.shot.start(r.f.now));r.shot.cancel();r.tick(1000);}
 {Rig r;r.captureReady();r.cap.working=false;r.cap.clean=false;r.tick(1000);
  CHECK(r.shot.active()&&r.shot.fault()==ShotFault::Cleanup&&r.guard.pending()&&r.f.levels[48]);
  CHECK(!r.power.begin()&&!r.shot.start(r.f.now));r.tick(1000);CHECK(r.guard.pending());}
 {Rig r;const auto cuts=r.f.cuts;r.f.forcedPg=true;CHECK(!r.power.peripheralOutput(0,true));
  CHECK(r.power.state()==NrfBoardState::Held&&r.f.cuts==cuts);}
 {Rig r;r.f.ignoreWrite=true;CHECK(!r.power.peripheralOutput(0,true));CHECK(r.power.state()==NrfBoardState::Held&&!r.f.levels[48]);}
 {Rig r;r.f.failAt=r.f.calls+1;CHECK(!r.power.peripheralHealthy());CHECK(r.power.state()==NrfBoardState::Held);}
 {Rig r;SharedAudioIo aio(r.power);Audio i2s;AudioSpeech speech(aio,i2s);CHECK(speech.start(r.f.now));
  CHECK(i2s.running&&(r.f.reg[0][2]&0x40));CHECK(!r.power.start()&&!r.shot.start(r.f.now));
  r.f.now+=10;speech.poll(r.f.now);int16_t pcm[8]={1,2};CHECK(speech.writeMono(pcm,8,r.f.now)==8);
  CHECK(speech.stop());CHECK(!i2s.running&&r.power.peripheralsSafe());CHECK(r.power.start());}
 {Rig r;r.f.now=UINT32_MAX-100;r.captureReady();r.cap.working=false;r.tick(1000);CHECK(r.shot.state()==ShotState::Done);}
 std::cout<<"PASS: "<<checks<<" shared-owner, camera shutdown, deferred reset, overlap, timeout and audio assertions (mock hardware)\n";
}
