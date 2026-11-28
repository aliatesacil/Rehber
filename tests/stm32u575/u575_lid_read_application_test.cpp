#include "../../firmware/stm32u575/RehberU575LidReadControl/NrfHostApplication.h"
#include "../../firmware/stm32u575/RehberU575LidReadControl/RailConversion.h"
#include <cassert>
#include <cmath>
#include <iostream>
#include <string>
#include <vector>
#include <algorithm>
#include "../../firmware/stm32u575/RehberU575LidReadControl/FlashRouteJournal.h"
#include "u575_flash_fixture.h"
using namespace rehber_v11;
#include "u575_nrf_host_fixture.h"
static unsigned checks=0, scenarios=0;
#define CHECK(x) do {if(!(x)){std::cerr<<"FAIL line "<<__LINE__<<": "<<#x<<"\n";std::abort();}++checks;} while(0)
struct Peer {
 Fake hw;std::string tx,rx;bool badModel=false,drop=false,corrupt=false,stale=false,beginOk=true;
 unsigned beginCalls=0,modelRequests=0,gpsRequests=0;unsigned rxChunk=7,txChunk=3;
 uint8_t lastAddress=0;unsigned lastChannel=0;RehberEndpoint lastEndpoint=REHBER_EP_MAIN_PG;
 bool running=false,motion=true;int32_t lat=410000000,lon=290000000;uint32_t course=0;
 void sent(const uint8_t*p,size_t n){
  tx.append(reinterpret_cast<const char*>(p),n);
  if(tx.empty()||tx.back()!='\r')return;
  tx.pop_back();
  if(tx=="AT+CGMM") {++modelRequests;if(!drop)rx=(badModel?"nRF9160-SICA":"nRF9151-LACA")+std::string("\r\nOK\r\n");}
  else {uint32_t id=0;unsigned action=0;CHECK(np_request(tx.c_str(),&id,&action));++gpsRequests;if(action<2)running=action==1;
   np_frame f{};f.request=id;f.state=running?NP_FIX:NP_OFF;
   if(running){f.sequence=hw.now/1000+1;f.uptime_ms=hw.now-hw.now%1000;f.lat_e7=lat;f.lon_e7=lon;f.accuracy_mm=1000;f.age_ms=stale?2400:hw.now-f.uptime_ms;
    f.utc_ms=1791288000000ULL+f.uptime_ms;f.satellites=6;f.motion_valid=motion;
    if(motion){f.speed_mm_s=1000;f.speed_accuracy_mm_s=100;f.course_e5=course;f.course_accuracy_e5=100000;}}
   char line[256];CHECK(np_encode(line,sizeof(line),&f)>0);if(corrupt)line[12]^=1;
   if(!drop)rx=std::string(line)+"\r\nOK\r\n";
  }tx.clear();
 }
};
static Peer* peer=nullptr;
extern "C" bool Rehber_TransportBegin(){++peer->beginCalls;return peer->beginOk;}
extern "C" uint32_t Rehber_TransportNow(){return peer->hw.now;}
extern "C" bool Rehber_EndpointOutput(RehberEndpoint ep,bool high){peer->lastEndpoint=ep;const unsigned pins[]={41,42,48};CHECK(unsigned(ep)<3);return peer->hw.output(pins[ep],high);}
extern "C" bool Rehber_EndpointInput(RehberEndpoint ep,bool*out){peer->lastEndpoint=ep;CHECK(ep==REHBER_EP_MAIN_PG&&out);return peer->hw.input(47,*out);}
extern "C" bool Rehber_RegisterWrite(uint8_t a,uint8_t r,uint8_t v){peer->lastAddress=a;return peer->hw.writeRegister(a,r,v);}
extern "C" bool Rehber_RegisterRead(uint8_t a,uint8_t r,uint8_t*v){peer->lastAddress=a;return peer->hw.readRegister(a,r,*v);}
extern "C" bool Rehber_RailMillivolts(unsigned c,uint16_t*v){peer->lastChannel=c;CHECK(c==15||c==16||c==17);return peer->hw.millivolts(c==17?NrfRail::System:c==15?NrfRail::BeforeSwitch:NrfRail::Main,*v);}
extern "C" bool Rehber_UartLow(){peer->tx.clear();peer->rx.clear();return peer->hw.uartLow();}
extern "C" bool Rehber_UartBegin(){return peer->hw.uartBegin();}
extern "C" bool Rehber_UartClearRx(){peer->rx.clear();return peer->hw.uart;}
extern "C" int Rehber_UartTransmit(const uint8_t*p,size_t n){if(!peer->hw.uart)return -1;n=std::min(n,size_t(peer->txChunk));peer->sent(p,n);return int(n);}
extern "C" int Rehber_UartReceive(uint8_t*p,size_t n){if(!peer->hw.uart)return -1;n=std::min(n,std::min(peer->rx.size(),size_t(peer->rxChunk)));memcpy(p,peer->rx.data(),n);peer->rx.erase(0,n);return int(n);}
struct Motor:NavigationMotorIo {
 bool good=true,on=false;int failAt=-1,calls=0;std::vector<rehber_v10::HapticSide> pulses;
 bool healthy()const override{return good;}
 void allOff()override{on=false;}
 bool drive(rehber_v10::HapticSide side)override{CHECK(!on);if(++calls==failAt){good=false;return false;}on=true;pulses.push_back(side);return true;}
};
std::vector<uint8_t> routeBlob(unsigned turn=0){
 unsigned count=turn?3:2;std::vector<uint8_t>b(12+count*9);memcpy(b.data(),"RBR2",4);b[4]=count;
 auto put=[&](unsigned at,uint32_t v){for(unsigned j=0;j<4;++j)b[at+j]=uint8_t(v>>(8*j));};
 put(8,410000000);put(12,290000000);b[16]=3;put(17,410003000);put(21,290000000);b[25]=turn?turn:4;
 if(turn){put(26,410003000);put(30,turn==2?290004000:289996000);b[34]=4;}
 put(b.size()-4,rehber_v10::crc32(b.data(),b.size()-4));return b;
}
struct Rig {
 Peer p;Motor m;Stm32NrfBoard board;FlashModel flash;FlashRouteJournal journal;rehber_v10::RouteStore store;NrfHostApplication app;
 Rig(bool read=false,uint32_t now=0,const FlashModel* seed=nullptr):flash(seed?*seed:FlashModel()),journal(flash),store(journal),app(board,board,m,&store){peer=&p;p.hw.now=now;CHECK(board.begin());CHECK(app.begin(read,false));}
 void run(unsigned ms,bool read=false,bool stop=false){for(unsigned i=0;i<ms;i+=5){p.hw.now+=5;app.poll(read,stop);}}
 void runExternal(unsigned ms,bool read=false,bool stop=false){for(unsigned i=0;i<ms;i+=5){p.hw.now+=5;app.poll(read,stop,false,true);}}
 void load(unsigned turn=0){run(100);auto b=routeBlob(turn);CHECK(app.loadRoute(b.data(),b.size()));}
 void navigate(){run(3300,true);run(3500);CHECK(app.status().power==NrfBoardState::Ready&&app.status().fix);}
};
int main(){
 {Rig r;auto b=storedBlob();CHECK(!r.app.saveRoute(b.data(),b.size()));r.run(100);CHECK(r.app.status().restoreAttempted&&r.app.status().storedRoute==rehber_v10::StoreResult::Missing);CHECK(r.flash.erases==0);CHECK(r.app.saveRoute(b.data(),b.size()));r.run(10);CHECK(r.app.status().routeCount==2);FlashModel seed=r.flash;Rig reset(false,0,&seed);reset.run(100);CHECK(reset.app.status().routeCount==2&&reset.flash.erases==seed.erases);reset.navigate();CHECK(!reset.app.saveRoute(b.data(),b.size()));CHECK(reset.flash.erases==seed.erases);++scenarios;}
 {FlashModel f;FlashRouteJournal j(f);auto b=storedBlob();CHECK(j.writeCommitted(b.data(),b.size()));Rig r(true,0,&f);r.run(4000,true);r.run(100);CHECK(r.app.status().power==NrfBoardState::Off&&r.m.pulses.empty()&&r.app.status().routeCount==2);r.navigate();++scenarios;}
 {FlashModel f;f.ecc[0][0]=true;Rig r(false,0,&f);r.run(100);CHECK(r.app.status().storedRoute==rehber_v10::StoreResult::Corrupt&&r.flash.erases==0&&r.app.status().routeCount==0);auto b=storedBlob();CHECK(r.app.saveRoute(b.data(),b.size()));++scenarios;}
 {FlashModel f;f.supported_=false;Rig r(false,0,&f);r.run(100);CHECK(r.app.status().storedRoute==rehber_v10::StoreResult::IoError&&r.flash.erases==0);r.run(4000,true);r.run(100);CHECK(r.app.status().power==NrfBoardState::Off&&r.m.pulses.empty());++scenarios;}
 {Rig r;r.run(100);auto b=storedBlob();CHECK(r.app.saveRoute(b.data(),b.size()));unsigned erases=r.flash.erases;b.back()^=1;CHECK(!r.app.saveRoute(b.data(),b.size())&&r.flash.erases==erases);r.navigate();CHECK(r.app.status().routeCount==2);++scenarios;}
 {Rig r;r.run(100);auto b=storedBlob();r.m.good=false;CHECK(!r.app.saveRoute(b.data(),b.size())&&r.flash.erases==0);++scenarios;}
 using G=rehber_v10::GuidanceState;using S=rehber_v10::HapticSide;
 for(uint32_t at:{0u,UINT32_MAX-1600u}){Rig r(false,at);r.load();r.navigate();CHECK(r.app.status().waypoint==1&&r.m.pulses.size()==4);CHECK(r.m.pulses[0]==S::Left&&r.m.pulses[1]==S::Left&&r.m.pulses[2]==S::Left&&r.m.pulses[3]==S::Right);
  r.p.lat=410003000;r.run(3500);CHECK(r.app.status().routeCompleted&&r.app.status().power==NrfBoardState::Off&&!r.m.on&&!r.app.status().fix);++scenarios;
 }
 for(unsigned turn:{1u,2u}){Rig r;r.load(turn);r.navigate();CHECK(r.app.status().waypoint==1);const unsigned count=r.m.pulses.size();r.p.lat=410003000;r.run(3500);CHECK(r.app.status().waypoint==2&&r.m.pulses.size()==count+1&&r.m.pulses.back()==(turn==1?S::Left:S::Right));++scenarios;}
 {Rig r;r.run(100);r.run(3300,true);r.run(100);CHECK(r.p.hw.uartStarts==0&&r.m.pulses.empty());++scenarios;}
 {Rig r(true);r.run(100,true);auto blob=routeBlob();CHECK(r.app.loadRoute(blob.data(),blob.size()));r.run(3500,true);CHECK(r.p.hw.uartStarts==0&&r.m.pulses.empty());r.run(30);r.navigate();CHECK(r.app.status().waypoint==1);++scenarios;}
 {Rig r;r.load();r.run(10,true);r.run(50);CHECK(r.p.hw.uartStarts==0);r.run(80,true);r.run(3000);CHECK(r.app.status().fix&&r.m.pulses.empty()&&r.app.status().route==G::Stopped);++scenarios;}
 {Rig r;r.load();r.run(3300,true);r.run(5,false,true);CHECK(!r.m.on&&!r.app.status().fix);r.run(100,false,true);CHECK(r.app.status().power==NrfBoardState::Off);++scenarios;}
 {Rig r;r.load();r.p.badModel=true;r.run(3300,true);r.run(3000);CHECK(r.p.gpsRequests==0&&r.m.pulses.empty()&&r.app.status().power==NrfBoardState::Off);++scenarios;}
 for(unsigned mode=0;mode<3;++mode){Rig r;r.load();r.p.motion=mode!=0;r.p.course=mode==1?9000000:0;r.p.lon=mode==2?290020000:290000000;r.navigate();CHECK(r.m.pulses.size()==2&&!r.m.on);CHECK(r.app.status().route==(mode==0?G::WaitingFix:mode==1?G::WaitingHeading:G::OffRoute));++scenarios;}
 for(unsigned mode=0;mode<3;++mode){Rig r;r.load();r.navigate();r.p.stale=mode==0;r.p.corrupt=mode==1;r.p.drop=mode==2;r.run(4000);CHECK(!r.m.on&&!r.app.status().fix);CHECK(r.app.status().route==(mode==0?G::WaitingFix:G::Stopped));++scenarios;}
 {Rig r;r.load();r.m.failAt=1;r.run(3300,true);r.run(3000);CHECK(r.app.status().navigationFault&&!r.app.status().motorHealthy&&!r.m.on&&r.app.status().power==NrfBoardState::Off);++scenarios;}
 {Rig r;r.load();r.run(3300,true);for(unsigned i=0;i<2500&&!r.m.on;i+=5)r.run(5);CHECK(r.m.on);r.p.hw.now+=51;r.app.poll(false,false);r.run(100);CHECK(r.app.status().navigationFault&&!r.m.on);++scenarios;}
 {Rig r;r.load();auto b=routeBlob();b[12]^=1;CHECK(!r.app.loadRoute(b.data(),b.size()));r.navigate();CHECK(r.app.status().routeCount==2);CHECK(!r.app.loadRoute(b.data(),b.size()));++scenarios;}
 {Rig r;r.load();r.run(3300,true);r.run(5,false,true);const int count=r.p.hw.uartStarts;r.run(3400,true,true);CHECK(r.p.hw.uartStarts==count&&!r.m.on);r.run(100);r.navigate();CHECK(r.app.status().fix);++scenarios;}
 {Rig r;r.run(100);CHECK(r.app.serviceReady());CHECK(r.app.cameraAcquire());CHECK(!r.app.serviceReady());CHECK(!r.app.cameraAcquire());CHECK(r.app.cameraPeripheralOutput(0,true));CHECK(!r.app.cameraPeripheralOutput(6,true));CHECK(!r.app.cameraRelease());CHECK(!r.app.serviceReady());++scenarios;}
 {Rig r;r.run(100);CHECK(r.app.cameraAcquire());CHECK(r.app.cameraPeripheralOutput(0,true));CHECK(r.app.cameraPeripheralOutput(0,false));CHECK(!r.app.serviceReady());CHECK(r.app.cameraRelease());CHECK(r.app.serviceReady());++scenarios;}
 {Rig r;r.load();r.runExternal(4000,true);r.runExternal(100);CHECK(r.p.hw.uartStarts==0&&r.m.pulses.empty());CHECK(r.app.requestNavigation());r.runExternal(3500);CHECK(r.app.status().fix&&r.app.status().route==G::Tracking);++scenarios;}
 {Rig r;CHECK(!r.app.readFeedback(rehber_v10::HapticCue::ReadAccepted));r.runExternal(100);CHECK(r.app.readFeedback(rehber_v10::HapticCue::ReadAccepted));r.runExternal(500,true);CHECK(r.m.pulses.size()==2&&r.m.pulses[0]==S::Left&&r.m.pulses[1]==S::Left&&!r.app.feedbackBusy());CHECK(r.app.readFeedback(rehber_v10::HapticCue::ReadFailed));r.runExternal(800);CHECK(r.m.pulses.size()==5&&r.m.pulses.back()==S::Right);CHECK(r.app.readFeedback(rehber_v10::HapticCue::Arrived));r.runExternal(1200);CHECK(r.m.pulses.size()==9&&!r.m.on&&r.p.hw.uartStarts==0);++scenarios;}
 {Rig r;r.runExternal(100);CHECK(r.app.readFeedback(rehber_v10::HapticCue::ReadAccepted));r.runExternal(120);CHECK(r.m.on);r.runExternal(5,false,true);CHECK(!r.m.on&&!r.app.feedbackBusy());++scenarios;}
 {Rig r;r.runExternal(100);r.m.failAt=1;CHECK(r.app.readFeedback(rehber_v10::HapticCue::ReadAccepted));r.runExternal(150);CHECK(!r.m.on&&!r.app.status().motorHealthy);CHECK(!r.app.requestNavigation());++scenarios;}
 {Rig r;r.load();CHECK(r.app.requestNavigation());CHECK(!r.app.readFeedback(rehber_v10::HapticCue::ReadAccepted));r.runExternal(4000);CHECK(!r.app.readFeedback(rehber_v10::HapticCue::ReadFailed));++scenarios;}
 {Rig r;r.runExternal(100);CHECK(r.app.readFeedback(rehber_v10::HapticCue::ReadAccepted));r.p.hw.now+=51;r.app.poll(false,false,false,true);CHECK(r.app.status().haptic==rehber_v10::HapticState::Fault&&!r.m.on);CHECK(!r.app.readFeedback(rehber_v10::HapticCue::ReadAccepted));++scenarios;}
 std::cout<<"PASS: "<<scenarios<<" persistent navigation integration scenarios, "<<checks<<" assertions; actual route/gesture/GNSS/power source, motors and HAL callbacks mocked, no physical route or pulse test\n";
}
