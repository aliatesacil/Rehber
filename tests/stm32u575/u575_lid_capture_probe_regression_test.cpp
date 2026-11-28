#include "../../firmware/stm32u575/RehberU575LidCapture/NrfBoardController.h"
#include "../../firmware/stm32u575/RehberU575LidCapture/Stm32CameraPowerProbe.h"
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
#include <algorithm>
#include <array>
#include "../../firmware/stm32u575/RehberU575LidCapture/Stm32CameraConfigProbe.h"
using namespace rehber_v11;
#include "u575_nrf_host_fixture.h"
static unsigned checks=0,scenarios=0;
#define CHECK(x) do{if(!(x)){std::cerr<<"FAIL "<<__LINE__<<": "<<#x<<"\n";std::abort();}++checks;}while(0)
static Fake* hw=nullptr;static bool clockOn=false,armed=false,poison=false,clockStartFail=false,clockStopFail=false,idFail=false,armFail=false;
static unsigned clockStarts=0,clockStops=0,ids=0,cancels=0;static uint32_t clockAt=0,pwdnAt=0;
extern "C" uint32_t Rehber_TransportNow(){return hw->now;}
extern "C" void Rehber_CameraControlCancel(){armed=false;}
extern "C" void Rehber_CameraCancel(){++cancels;}
extern "C" void Rehber_CameraPoll(uint32_t){ } // inherited probes never capture; hardware DMA effects mocked
extern "C" bool Rehber_CameraQuiescent(){return !poison;}
extern "C" bool Rehber_CameraClockStop(){++clockStops;CHECK(!poison);armed=false;clockOn=false;return !clockStopFail;}
extern "C" bool Rehber_CameraClockStart(uint32_t hz){++clockStarts;CHECK(hz==20000000);CHECK((hw->reg[0][2]&0x1f)==15);CHECK(!clockOn&&!poison);clockAt=hw->now;clockOn=!clockStartFail;return clockOn;}
extern "C" bool Rehber_CameraControlArm(bool ready){CHECK(ready&&clockOn&&!poison);CHECK((hw->reg[0][2]&0x1f)==23);CHECK(uint32_t(hw->now-clockAt)>=31);armed=!armFail;return armed;}
extern "C" bool Rehber_CameraIdentify(uint16_t* id){++ids;CHECK(armed&&id);if(idFail)return false;*id=0x3660;return true;}
static std::array<uint8_t,65536> regs{};static unsigned sensorCalls=0,sensorFail=0,sensorDrop=0;
extern "C" bool Rehber_CameraControlAuthorized(){return clockOn&&armed&&!poison;}
extern "C" bool Rehber_CameraRegisterRead16(uint16_t reg,uint8_t* value){CHECK(Rehber_CameraControlAuthorized()&&value);*value=regs[reg];++sensorCalls;hw->now+=1;if(sensorCalls==sensorDrop)armed=false;return sensorCalls!=sensorFail;}
extern "C" bool Rehber_CameraRegisterWrite16(uint16_t reg,uint8_t value){CHECK(Rehber_CameraControlAuthorized()&&reg!=0&&reg!=65535);regs[reg]=value;++sensorCalls;hw->now+=1;if(sensorCalls==sensorDrop)armed=false;return sensorCalls!=sensorFail;}
struct Owner {
 NrfBoardController& c;
 bool cameraAcquire(){return c.cameraAcquire();}
 bool cameraRelease(){return c.cameraRelease();}
 bool cameraPeripheralsSafe()const{return c.peripheralsSafe();}
 bool cameraPeripheralHealthy(){return c.peripheralHealthy();}
 bool cameraPeripheralOutput(uint8_t bit,bool high){return c.peripheralOutput(bit,high);}
 void cameraPeripheralFault(){c.peripheralFault();}
};
struct Rig {
 Fake f;NrfBoardController controller;Owner owner;Stm32CameraPowerProbe<Owner> probe;
 Rig(uint32_t start=0):controller(f),owner{controller},probe(owner){hw=&f;f.now=start;clockOn=armed=poison=clockStartFail=clockStopFail=idFail=armFail=false;clockStarts=clockStops=ids=cancels=0;clockAt=pwdnAt=0;CHECK(controller.begin());for(int i=0;i<40&&controller.state()!=NrfBoardState::Off;++i){f.now+=5;controller.poll();}CHECK(controller.state()==NrfBoardState::Off);CHECK(controller.peripheralsSafe());}
 void tick(bool cancel=false){f.now+=5;probe.poll(cancel);controller.poll();}
 void done(){for(int i=0;i<250&&probe.busy();++i)tick();CHECK(!probe.busy());}
};
int main(){
 {++scenarios;Rig r;CHECK(r.probe.result()==CameraProbeResult::Idle&&!r.probe.busy());CHECK(clockStarts==0&&ids==0);CHECK(r.probe.begin());CHECK(!r.probe.begin());CHECK(!r.controller.start());bool sawReady=false;while(r.probe.busy()){sawReady|=r.probe.state()==rehber_v10::CameraPowerState::ResetReleased;CHECK(r.probe.productId()==0);r.tick();}CHECK(sawReady);CHECK(r.probe.result()==CameraProbeResult::Identified&&r.probe.productId()==0x3660);CHECK(r.controller.peripheralsSafe()&&!clockOn&&!armed);CHECK(ids==1&&clockStarts==1);CHECK(r.controller.start());CHECK(!r.controller.peripheralOutput(0,true));}
 {++scenarios;Rig r;CHECK(r.controller.peripheralOutput(6,true));CHECK(!r.probe.begin());CHECK(!r.controller.peripheralOutput(0,true));CHECK(!r.controller.start());CHECK(r.controller.peripheralOutput(6,false));CHECK(r.probe.begin());CHECK(!r.controller.peripheralOutput(6,true));r.done();}
 {++scenarios;Rig r;for(uint8_t bit:{uint8_t(5),uint8_t(7),uint8_t(8),uint8_t(9),uint8_t(10),uint8_t(11),uint8_t(14),uint8_t(15),uint8_t(16)})CHECK(!r.controller.peripheralOutput(bit,true));CHECK(r.controller.peripheralsSafe());}
 {++scenarios;Rig r;CHECK(r.probe.begin());r.probe.stop();r.done();CHECK(r.probe.result()==CameraProbeResult::Cancelled&&r.probe.productId()==0);CHECK(ids==0&&clockStarts==0&&r.controller.peripheralsSafe());}
 {++scenarios;Rig r;CHECK(r.probe.begin());while(r.probe.state()!=rehber_v10::CameraPowerState::ClockSettling)r.tick();r.probe.poll(true);r.done();CHECK(r.probe.result()==CameraProbeResult::Cancelled&&ids==0&&!clockOn&&r.controller.peripheralsSafe());}
 {++scenarios;Rig r;idFail=true;CHECK(r.probe.begin());r.done();CHECK(ids==1&&r.probe.result()==CameraProbeResult::Failed&&r.probe.productId()==0&&!clockOn);CHECK(r.controller.peripheralsSafe());}
 {++scenarios;Rig r;armFail=true;CHECK(r.probe.begin());r.done();CHECK(ids==0&&r.probe.result()==CameraProbeResult::Failed&&r.controller.peripheralsSafe());}
 {++scenarios;Rig r;clockStartFail=true;CHECK(r.probe.begin());r.done();CHECK(r.probe.fault()==rehber_v10::CameraPowerFault::Signals&&r.controller.state()==NrfBoardState::Held);CHECK(!r.probe.begin()&&!r.controller.start());}
 {++scenarios;Rig r;poison=true;CHECK(!r.probe.begin());CHECK(clockStops==0&&clockStarts==0&&r.controller.state()==NrfBoardState::Held);CHECK(!r.controller.peripheralsSafe());}
 {++scenarios;Rig r;clockStopFail=true;CHECK(!r.probe.begin());CHECK(r.probe.result()==CameraProbeResult::Failed&&r.controller.state()==NrfBoardState::Held&&!r.probe.begin());}
 {++scenarios;Rig r;CHECK(r.probe.begin());r.f.now+=101;r.probe.poll();CHECK(r.probe.fault()==rehber_v10::CameraPowerFault::ServiceGap&&r.controller.state()==NrfBoardState::Held&&!r.probe.busy());}
 {++scenarios;Rig r;CHECK(r.probe.begin());r.f.reg[0][2]^=1;for(int i=0;i<8&&r.probe.busy();++i)r.tick();CHECK(r.probe.result()==CameraProbeResult::Failed&&r.controller.state()==NrfBoardState::Held&&ids==0);}
 {++scenarios;Rig r;r.f.stuckMain=true;CHECK(!r.probe.begin());CHECK(r.controller.state()==NrfBoardState::Held&&clockStarts==0&&ids==0);}
 {++scenarios;Rig r;r.f.forcedPg=true;CHECK(!r.probe.begin());CHECK(r.controller.state()==NrfBoardState::Held);}
 {++scenarios;Rig r(0xfffffe00U);CHECK(r.probe.begin());r.done();CHECK(r.probe.result()==CameraProbeResult::Identified&&r.probe.productId()==0x3660&&r.controller.peripheralsSafe());}
 {++scenarios;Rig r;CHECK(r.probe.begin());while(r.probe.state()!=rehber_v10::CameraPowerState::StartIo)r.tick();r.f.ignoreWrite=true;for(unsigned i=0;i<10&&r.probe.busy();i++)r.tick();CHECK(r.controller.state()==NrfBoardState::Held&&r.probe.result()==CameraProbeResult::Failed);}
 {++scenarios;Rig r;CHECK(r.probe.begin());r.done();CHECK(r.probe.begin());r.done();CHECK(r.probe.result()==CameraProbeResult::Identified&&ids==2&&clockStarts==2);}
 {++scenarios;Rig r;r.f.latency=0;CHECK(r.probe.begin());for(int i=0;i<100&&r.probe.busy();++i){r.f.now+=100;r.probe.poll();}CHECK(!r.probe.busy()&&r.probe.result()==CameraProbeResult::Failed&&r.probe.productId()==0);CHECK(r.probe.fault()==rehber_v10::CameraPowerFault::None&&r.controller.peripheralsSafe());}
 // Fail each acknowledged I/O opportunity during a representative whole probe.
 unsigned total=0;{Rig r;const int start=r.f.calls;CHECK(r.probe.begin());r.done();total=r.f.calls-start;}
 for(unsigned n=1;n<=total;++n){++scenarios;Rig r;r.f.failAt=r.f.calls+int(n);const bool started=r.probe.begin();if(started)r.done();CHECK(r.probe.productId()==0);CHECK(r.probe.result()!=CameraProbeResult::Identified);CHECK(!clockOn);CHECK(r.controller.state()==NrfBoardState::Held||r.controller.state()==NrfBoardState::Off);}
 unsigned sensorTotal=0;
 auto initSensor=[](){regs.fill(0);regs[0x300a]=0x36;regs[0x300b]=0x60;sensorCalls=sensorFail=sensorDrop=0;};
 auto finishConfig=[](Rig& r,Stm32CameraConfigProbe<Owner>& c){for(int i=0;i<2000&&c.busy();++i){r.f.now+=5;c.poll();r.controller.poll();}CHECK(!c.busy());};
 {++scenarios;Rig r;initSensor();Stm32CameraConfigProbe<Owner> c(r.owner);CHECK(sensorCalls==0&&c.result()==CameraConfigProbeResult::Idle);CHECK(c.begin());CHECK(!r.probe.begin()&&!r.controller.start());finishConfig(r,c);CHECK(c.result()==CameraConfigProbeResult::RegistersVerified&&!clockOn&&!armed&&r.controller.peripheralsSafe());sensorTotal=sensorCalls;CHECK(sensorTotal==264);CHECK(r.probe.begin());r.done();}
 for(unsigned at=1;at<=sensorTotal;++at){++scenarios;Rig r;initSensor();sensorFail=at;Stm32CameraConfigProbe<Owner> c(r.owner);CHECK(c.begin());finishConfig(r,c);CHECK(c.result()==CameraConfigProbeResult::Failed&&!clockOn&&r.controller.peripheralsSafe());CHECK(sensorCalls==at);}
 for(unsigned at=1;at<=sensorTotal;++at){++scenarios;Rig r;initSensor();sensorDrop=at;Stm32CameraConfigProbe<Owner> c(r.owner);CHECK(c.begin());finishConfig(r,c);CHECK(c.result()==CameraConfigProbeResult::Failed&&!clockOn&&r.controller.peripheralsSafe());CHECK(sensorCalls==at);}
 {++scenarios;Rig r;initSensor();Stm32CameraConfigProbe<Owner> c(r.owner);CHECK(c.begin());for(int i=0;i<2000&&c.configState()!=SensorConfigState::MaskWrite&&c.busy();++i){r.f.now+=5;c.poll();}CHECK(c.configState()==SensorConfigState::MaskWrite);auto before=sensorCalls;c.stop();finishConfig(r,c);CHECK(sensorCalls==before&&c.result()==CameraConfigProbeResult::Cancelled&&!clockOn&&r.controller.peripheralsSafe());}
 {++scenarios;Rig r;initSensor();regs[0x300a]=0;Stm32CameraConfigProbe<Owner> c(r.owner);CHECK(c.begin());finishConfig(r,c);CHECK(c.result()==CameraConfigProbeResult::Failed&&c.configFault()==SensorConfigFault::Readback&&!clockOn&&r.controller.peripheralsSafe());}
 {++scenarios;Rig r;initSensor();Stm32CameraConfigProbe<Owner> c(r.owner);CHECK(c.begin());c.poll(true);finishConfig(r,c);CHECK(c.result()==CameraConfigProbeResult::Cancelled&&sensorCalls==0&&!clockOn&&r.controller.peripheralsSafe());}
 {++scenarios;Rig r;initSensor();poison=true;Stm32CameraConfigProbe<Owner> c(r.owner);CHECK(!c.begin());CHECK(sensorCalls==0&&r.controller.state()==NrfBoardState::Held&&!r.probe.begin());}
 std::cout<<"config integration bus points="<<sensorTotal<<"\n";
 std::cout<<scenarios<<" actual single-owner camera power/probe scenarios; "<<checks<<" assertions; "<<total<<" I/O fail points; hardware effects mocked\n";
}
