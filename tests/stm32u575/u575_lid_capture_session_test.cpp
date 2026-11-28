#include "../../firmware/stm32u575/RehberU575LidCapture/NrfBoardController.h"
#include "../../firmware/stm32u575/RehberU575LidCapture/Stm32LidCapture.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <vector>
using namespace rehber_v11;
#include "u575_nrf_host_fixture.h"
static unsigned checks=0,cases=0;
#define CHECK(x) do{++checks;if(!(x)){std::cerr<<__LINE__<<" "<<#x<<"\n";std::abort();}}while(0)
static Fake* hw=nullptr;
static CameraDmaCore* dma=nullptr;
static bool pose=true,clockOn=false,armed=false;
static unsigned sensorCalls=0,sensorFail=0,poseDrop=0,clockStops=0;
static unsigned dmaPolls=0,powerStops=0;
static std::array<uint8_t,65536> regs{};
static std::vector<uint8_t> jpeg;
extern "C" uint32_t Rehber_TransportNow(){return hw->now;}
extern "C" bool Rehber_LidImageAllowed(){return pose;}
extern "C" bool Rehber_LidCapturePoseCheck(){return pose;}
extern "C" void Rehber_CameraControlCancel(){armed=false;}
extern "C" void Rehber_CameraCancel(){dma->cancel();}
extern "C" bool Rehber_CameraQuiescent(){return dma->quiescent();}
extern "C" bool Rehber_CameraClockStop(){CHECK(dma->quiescent());clockOn=armed=false;++clockStops;return true;}
extern "C" bool Rehber_CameraClockStart(uint32_t hz){CHECK(hz==20000000&&dma->quiescent()&&!clockOn);clockOn=true;return true;}
extern "C" bool Rehber_CameraClockReady(){return clockOn;}
extern "C" bool Rehber_CameraControlAuthorized(){return clockOn&&armed&&dma->quiescent();}
extern "C" bool Rehber_CameraControlArm(bool ready){if(!ready||!clockOn||armed||!dma->quiescent())return false;armed=true;return true;}
extern "C" bool Rehber_CameraIdentify(uint16_t* id){CHECK(id&&Rehber_CameraControlAuthorized());*id=0x3660;return true;}
static bool busStep(){++sensorCalls;hw->now+=1;if(sensorCalls==poseDrop)pose=false;return sensorCalls!=sensorFail;}
extern "C" bool Rehber_CameraRegisterRead16(uint16_t reg,uint8_t* v){CHECK(v&&Rehber_CameraControlAuthorized());*v=regs[reg];return busStep();}
extern "C" bool Rehber_CameraRegisterWrite16(uint16_t reg,uint8_t v){CHECK(Rehber_CameraControlAuthorized());regs[reg]=v;return busStep();}
// These C hooks simulate the hardware effects. The actual session/power/config/
// shared controller/JPEG parser/DMA state machine sources below are executed.
extern "C" bool Rehber_CameraRequest(uint32_t t,bool ready){return pose&&dma->request(t,ready);}
extern "C" void Rehber_CameraPoll(uint32_t t){++dmaPolls;if(dma->busy()&&!pose)dma->cancel();dma->poll(t);}
extern "C" bool Rehber_CameraRelease(){return dma->release();}
extern "C" const uint8_t* Rehber_CameraData(size_t* n){CHECK(n);*n=dma->bytes();return dma->data();}
extern "C" bool Rehber_CameraStatus(RehberCameraDmaStatus* s){CHECK(s);*s={uint8_t(dma->phase()),uint8_t(dma->result()),dma->quiescent(),dma->bytes()};return true;}
struct DmaIo:CameraDmaIo {
 std::vector<uint8_t> memory=std::vector<uint8_t>(CameraDmaCore::capacity);
 uint32_t at=0;unsigned starts=0,stops=0;bool startOk=true,stopOk=true,overflow=false,bad=false,neverFrame=false,dropOnStart=false;
 bool start()override{CHECK(pose&&clockOn&&armed);++starts;at=hw->now;std::fill(memory.begin(),memory.end(),0);std::copy(jpeg.begin(),jpeg.end(),memory.begin());if(bad)memory[0]=0;if(dropOnStart)pose=false;return startOk;}
 CameraDmaSample sample()override{const bool done=!neverFrame&&uint32_t(hw->now-at)>=100;return {done,false,overflow,true,done,(jpeg.size()+3)&~size_t(3)};}
 bool stop()override{++stops;return stopOk;}
 uint8_t* buffer()override{return memory.data();}
};
struct Owner {
 NrfBoardController& c;unsigned releases=0,outputActions=0,healthCalls=0;
 bool cameraAcquire(){return c.cameraAcquire();}
 bool cameraRelease(){CHECK(dma->quiescent()&&!clockOn);++releases;return c.cameraRelease();}
 bool cameraPeripheralsSafe()const{return c.peripheralsSafe();}
 bool cameraPeripheralHealthy(){++healthCalls;return c.peripheralHealthy();}
 bool cameraPeripheralOutput(uint8_t bit,bool v){++outputActions;if(!v&&bit<=2)++powerStops;return c.peripheralOutput(bit,v);}
 void cameraPeripheralFault(){c.peripheralFault();}
};
struct Rig {
 Fake f;NrfBoardController c;Owner owner;DmaIo low;CameraDmaCore core;Stm32LidCaptureIo<Owner> io;LidCaptureSession session;
 explicit Rig(uint32_t at=0):c(f),owner{c},core(low),io(owner),session(io){
  hw=&f;dma=&core;f.now=at;pose=true;clockOn=armed=false;sensorCalls=sensorFail=poseDrop=clockStops=dmaPolls=powerStops=0;
  regs={};regs[0x300a]=0x36;regs[0x300b]=0x60;
  CHECK(c.begin());for(int i=0;i<40&&c.state()!=NrfBoardState::Off;++i){f.now+=5;c.poll();}
  CHECK(c.state()==NrfBoardState::Off&&c.peripheralsSafe());
 }
 void tick(bool cancel=false){unsigned actions=owner.outputActions;f.now+=5;session.poll(cancel);CHECK(owner.outputActions-actions<=1);c.poll();}
 void start(){CHECK(session.configure({true,2,200}));unsigned actions=owner.outputActions;CHECK(session.begin());CHECK(owner.outputActions==actions);CHECK(!session.begin());CHECK(c.cameraLeaseActive());CHECK(!c.start());}
 unsigned finish(){unsigned n=0;for(;n<6500&&session.phase()!=LidCapturePhase::Image&&session.phase()!=LidCapturePhase::Idle&&session.phase()!=LidCapturePhase::Held;++n)tick();CHECK(n<6500);return n;}
 void noImage(){LidImageView v{};CHECK(!session.image(v)&&!v.data);CHECK(session.phase()==LidCapturePhase::Idle||session.phase()==LidCapturePhase::Held);}
};
int main(int argc,char** argv){
 CHECK(argc==2);std::ifstream in(argv[1],std::ios::binary);jpeg.assign(std::istreambuf_iterator<char>(in),{});CHECK(jpeg.size()>100&&jpeg.size()<CameraDmaCore::capacity);
 unsigned timeline=0,busCount=0;
 {++cases;Rig r;CHECK(!r.session.begin());CHECK(!r.session.configure({}));CHECK(!r.session.configure({false,2,200}));CHECK(!r.session.configure({true,1,200}));CHECK(!r.session.configure({true,2,199}));pose=false;CHECK(r.session.configure({true,2,200}));CHECK(!r.session.begin()&&!r.c.cameraLeaseActive());}
 {++cases;Rig r;r.start();timeline=r.finish();busCount=sensorCalls;CHECK(r.session.phase()==LidCapturePhase::Image&&r.session.fault()==LidCaptureFault::None);CHECK(r.low.starts==3&&r.low.stops==3);CHECK(!r.c.cameraLeaseActive()&&r.c.peripheralsSafe()&&!clockOn);CHECK(r.owner.releases==1);
  LidImageView v{};CHECK(r.session.image(v)&&v.data&&v.bytes==jpeg.size()&&v.ticket==1);CHECK(std::equal(jpeg.begin(),jpeg.end(),v.data));CHECK(!r.session.begin());CHECK(!r.session.releaseImage(v.ticket+1));CHECK(!r.session.releaseImage(0));
  auto snapshot=std::vector<uint8_t>(v.data,v.data+v.bytes);pose=false;for(int i=0;i<50;++i)r.tick();LidImageView again{};CHECK(r.session.image(again)&&again.ticket==v.ticket&&std::equal(snapshot.begin(),snapshot.end(),again.data));
  CHECK(r.session.releaseImage(v.ticket));CHECK(!r.session.image(again));pose=true;CHECK(r.session.begin());r.finish();CHECK(r.session.image(again)&&again.ticket==2);CHECK(!r.session.releaseImage(v.ticket));CHECK(r.session.releaseImage(again.ticket));
 }
 CHECK(busCount==264);
 // Every foreground point in a complete physical-style sequence: STOP/cable
 // cancellation and expired/drift/contact pose proof must suppress publication.
 for(unsigned i=0;i<timeline;++i)for(unsigned mode=0;mode<2;++mode){++cases;Rig r;r.start();for(unsigned j=0;j<i&&r.session.phase()!=LidCapturePhase::Image;++j)r.tick();if(mode==0)pose=false;else r.session.cancel();r.finish();r.noImage();CHECK(r.low.stops==r.low.starts);CHECK(!r.c.cameraLeaseActive()&&r.c.peripheralsSafe()&&!clockOn);}
 // Loss during a synchronous SCCB operation must fail its post-operation gate.
 for(unsigned n=1;n<=busCount;++n)for(unsigned mode=0;mode<2;++mode){++cases;Rig r;r.start();if(mode==0)sensorFail=n;else poseDrop=n;r.finish();r.noImage();CHECK(sensorCalls==n);CHECK(!r.c.cameraLeaseActive()&&!clockOn);}
 for(unsigned mode=0;mode<5;++mode){++cases;Rig r;r.start();r.low.startOk=mode!=0;r.low.overflow=mode==1;r.low.bad=mode==2;r.low.neverFrame=mode==3;r.low.dropOnStart=mode==4;r.finish();r.noImage();CHECK(!r.c.cameraLeaseActive()&&r.c.peripheralsSafe()&&!clockOn);}
 {++cases;Rig r;r.start();while(!r.core.busy())r.tick();r.low.stopOk=false;r.session.cancel();r.finish();r.noImage();CHECK(r.session.phase()==LidCapturePhase::Held&&r.c.state()==NrfBoardState::Held);CHECK(!r.session.begin()&&!r.session.releaseImage(1));CHECK(r.core.phase()==CameraDmaPhase::Poisoned);CHECK(r.owner.releases==0);}
 {++cases;Rig r;r.start();while(r.session.phase()!=LidCapturePhase::Capturing)r.tick();r.f.now+=51;r.session.poll();r.finish();r.noImage();CHECK(r.session.fault()==LidCaptureFault::ServiceGap);}
 {++cases;Rig r(UINT32_MAX-1000);r.start();r.finish();LidImageView v{};CHECK(r.session.image(v)&&v.bytes==jpeg.size());CHECK(r.session.releaseImage(v.ticket));}
 {++cases;Rig r;r.start();r.finish();LidImageView v{};CHECK(r.session.image(v));r.session.cancel();CHECK(!r.session.image(v));r.finish();CHECK(r.session.phase()==LidCapturePhase::Idle&&!r.session.releaseImage(v.ticket));}
 std::cout<<"{\"scenarios\":"<<cases<<",\"assertions\":"<<checks<<",\"full_timeline_points\":"<<timeline<<",\"SCCB_fail_and_pose_loss_points_each\":"<<busCount<<",\"actual_shared_controller_power_config_DMA_parser_session_sources\":true,\"HAL_GPIO_Hall_ADC_sensor_DMA_effects_mocked\":true}"<<std::endl;
}
