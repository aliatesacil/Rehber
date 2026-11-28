#include "../../firmware/stm32u575/RehberU575UsbCdc/NrfHostApplication.h"
#include "../../firmware/stm32u575/RehberU575UsbCdc/RailConversion.h"
#include <cassert>
#include <cmath>
#include <iostream>
#include <string>
#include <vector>
#include <algorithm>
#include "../../firmware/stm32u575/RehberU575UsbCdc/FlashRouteJournal.h"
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
 void load(unsigned turn=0){run(100);auto b=routeBlob(turn);CHECK(app.loadRoute(b.data(),b.size()));}
 void navigate(){run(3300,true);run(3500);CHECK(app.status().power==NrfBoardState::Ready&&app.status().fix);}
};
int persistence_regression(){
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
 std::cout<<"PASS: "<<scenarios<<" persistent navigation integration scenarios, "<<checks<<" assertions; actual route/gesture/GNSS/power source, motors and HAL callbacks mocked, no physical route or pulse test\n";
 return 0;
}
#include "../../firmware/stm32u575/RehberU575UsbCdc/UsbRouteService.h"
struct Usb:UsbRouteIo {
 Rig& rig;bool connected=true,over=false,busy=false,resetOnRead=false,resetOnSave=false,failSave=false;
 uint32_t generation=1;std::string rx,tx;unsigned saves=0;
 explicit Usb(Rig& r):rig(r){}
 bool ready()const override{return connected;}
 uint32_t epoch()const override{return generation;}
 bool overflow()const override{return over;}
 bool serviceReady()const override{return rig.app.serviceReady();}
 int read(uint8_t*p,size_t)override{if(rx.empty())return 0;*p=uint8_t(rx[0]);rx.erase(0,1);if(resetOnRead){resetOnRead=false;++generation;}return 1;}
 int write(const uint8_t*p,size_t n)override{if(busy)return 0;tx.append(reinterpret_cast<const char*>(p),n);return int(n);}
 bool save(const uint8_t*p,size_t n)override{CHECK(rig.app.status().power==NrfBoardState::Off&&!rig.m.on);++saves;if(resetOnSave)++generation;return !failSave&&rig.app.saveRoute(p,n);}
};
struct UploadRig {
 Rig rig;Usb io;UsbRouteService service;uint32_t now=0;
 explicit UploadRig(uint32_t start=0):rig(false,start),io(rig),service(io),now(start){rig.run(100);tick(0);tick(301);}
 void tick(uint32_t delta=1,bool read=true,bool stop=false){now+=delta;rig.p.hw.now=now;rig.app.poll(read,stop,true);service.poll(now,read,stop);}
 void feed(const std::string& bytes){io.rx+=bytes;tick();tick();}
 void start(){feed("F");CHECK(io.tx=="READY-V10-FLASH1\n");io.tx.clear();}
 void payload(const std::vector<uint8_t>& b){std::string p;p+=char(b.size()&255);p+=char(b.size()>>8);p.append(reinterpret_cast<const char*>(b.data()),b.size());feed(p);for(unsigned i=0;i<20&&!io.rx.empty();++i)tick();tick();}
};
int main(){
 persistence_regression();unsigned usbScenarios=0;
 {UploadRig r;r.feed("H");CHECK(r.io.tx=="REHBER-V10-ROUTE/1 MAX=912\n");++usbScenarios;}
 for(unsigned n:{2u,100u})for(uint32_t at:{0u,UINT32_MAX-500u}){UploadRig r(at);r.start();auto b=storedBlob(n);r.payload(b);char receipt[40];snprintf(receipt,sizeof(receipt),"OK-V10-FLASH1 %08lX\n",(unsigned long)rehber_v10::u32(b.data()+b.size()-4));CHECK(r.io.tx==receipt&&r.io.saves==1);r.rig.run(5);CHECK(r.rig.app.status().routeCount==n);++usbScenarios;}
 for(unsigned cut=0;cut<32;++cut){UploadRig r;r.start();auto b=storedBlob();std::string p;p+=char(30);p+=char(0);p.append(reinterpret_cast<const char*>(b.data()),b.size());r.io.rx=p.substr(0,cut);r.tick();r.tick(1,false);r.io.rx=p.substr(cut)+"HF";for(unsigned i=0;i<10;++i)r.tick();CHECK(r.io.saves==0&&r.io.tx.find("OK-")==std::string::npos&&r.io.tx.find("REHBER-")==std::string::npos);++usbScenarios;}
 for(unsigned mode=0;mode<9;++mode){UploadRig r;r.start();auto b=storedBlob();
  if(mode==0)b.back()^=1;
  if(mode==1)r.io.failSave=true;
  if(mode==2){r.io.connected=false;r.tick();r.io.connected=true;}
  if(mode==3){++r.io.generation;r.tick();}
  if(mode==4)r.io.over=true;
  if(mode==5)r.tick(10000);
  if(mode==6)r.tick(1,true,true);
  if(mode==7)r.io.resetOnRead=true;
  if(mode==8)r.io.resetOnSave=true;
  r.payload(b);CHECK(r.io.tx.find("OK-")==std::string::npos);CHECK(r.io.saves==(mode==1||mode==8?1u:0u));++usbScenarios;
 }
 for(uint16_t size:{0u,29u,913u,65535u}){UploadRig r;r.start();std::string p;p+=char(size&255);p+=char(size>>8);p+="FHFH";r.feed(p);CHECK(r.io.saves==0&&r.io.tx=="ERR route length\n");++usbScenarios;}
 {UploadRig r;r.io.busy=true;r.io.rx="F";r.tick();auto b=storedBlob();std::string p;p+=char(30);p+=char(0);p.append(reinterpret_cast<const char*>(b.data()),b.size());r.io.rx+=p;for(unsigned i=0;i<5;++i)r.tick();CHECK(!r.io.saves&&r.io.tx.empty()&&!r.io.rx.empty());r.io.busy=false;r.tick();r.tick();r.tick();CHECK(r.io.saves==1&&r.io.tx.find("OK-")!=std::string::npos);++usbScenarios;}
 {UploadRig r;r.start();r.payload(storedBlob());r.io.tx.clear();r.feed("HF");CHECK(r.io.saves==1&&r.io.tx.empty());r.tick(301);r.feed("H");CHECK(r.io.tx=="REHBER-V10-ROUTE/1 MAX=912\n");++usbScenarios;}
 {UploadRig r;r.io.rx="F";r.tick(1,false);r.tick(1,false);CHECK(r.io.saves==0&&r.io.tx.find("ERR hold READ")!=std::string::npos);++usbScenarios;}
 {UploadRig r;r.start();r.payload(storedBlob());for(unsigned i=0;i<800;++i)r.tick(5);CHECK(r.rig.p.hw.uartStarts==0&&!r.rig.m.on);r.rig.app.poll(true,false,false);r.rig.run(4000,true);CHECK(r.rig.p.hw.uartStarts==0);r.rig.run(100);r.rig.navigate();CHECK(r.rig.p.hw.uartStarts==1);++usbScenarios;}
 std::cout<<"PASS: "<<usbScenarios<<" USB/persistent-app scenarios, "<<checks<<" assertions; real protocol/app/journal source, USB/HAL/motor/flash I/O mocked; no physical USB test\n";
}
