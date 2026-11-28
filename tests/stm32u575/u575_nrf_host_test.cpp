#include "../../firmware/stm32u575/RehberU575NrfHost/NrfHostApplication.h"
#include "../../firmware/stm32u575/RehberU575NrfHost/RailConversion.h"
#include <cassert>
#include <cmath>
#include <iostream>
#include <string>
#include <vector>
#include <algorithm>
using namespace rehber_v11;
#include "u575_nrf_host_fixture.h"
static unsigned checks=0, scenarios=0;
#define CHECK(x) do {if(!(x)){std::cerr<<"FAIL line "<<__LINE__<<": "<<#x<<"\n";std::abort();}++checks;} while(0)
struct Peer {
 Fake hw;std::string tx,rx;bool badModel=false,drop=false,corrupt=false,stale=false,beginOk=true;
 unsigned beginCalls=0,modelRequests=0,gpsRequests=0;unsigned rxChunk=7,txChunk=3;
 uint8_t lastAddress=0;unsigned lastChannel=0;RehberEndpoint lastEndpoint=REHBER_EP_MAIN_PG;
 bool running=false;
 void sent(const uint8_t*p,size_t n){
  tx.append(reinterpret_cast<const char*>(p),n);
  if(tx.empty()||tx.back()!='\r')return;
  tx.pop_back();
  if(tx=="AT+CGMM") {++modelRequests;if(!drop)rx=(badModel?"nRF9160-SICA":"nRF9151-LACA")+std::string("\r\nOK\r\n");}
  else {uint32_t id=0;unsigned action=0;CHECK(np_request(tx.c_str(),&id,&action));++gpsRequests;if(action<2)running=action==1;
   np_frame f{};f.request=id;f.state=running?NP_FIX:NP_OFF;
   if(running){f.sequence=hw.now/1000+1;f.uptime_ms=hw.now-hw.now%1000;f.lat_e7=410000000;f.lon_e7=290000000;f.accuracy_mm=1000;f.age_ms=stale?2400:hw.now-f.uptime_ms;
    f.utc_ms=1791288000000ULL+f.uptime_ms;f.satellites=6;}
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
struct Rig {
 Peer p;Stm32NrfBoard board;NrfHostApplication app;
 Rig(bool read=false,bool stop=false,uint32_t now=0):app(board,board){peer=&p;p.hw.now=now;CHECK(board.begin());CHECK(app.begin(read,stop));}
 void run(unsigned ms,bool read=false,bool stop=false){for(unsigned i=0;i<ms;i+=5){p.hw.now+=5;app.poll(read,stop);}}
 void start(){run(100);CHECK(app.status().power==NrfBoardState::Off);run(30,true);run(2500);CHECK(app.status().power==NrfBoardState::Ready);}
};
int main(){
 {Peer p;peer=&p;Stm32NrfBoard b;bool high=false;uint16_t mv=0;uint8_t v=0;
  CHECK(!b.output(41,true)&&!b.input(47,high)&&!b.readRegister(0x20,0,v)&&!b.millivolts(NrfRail::System,mv));CHECK(!b.uartLow()&&b.transmit(&v,1)==-1&&b.receive(&v,1)==-1);
  p.beginOk=false;CHECK(!b.begin());p.beginOk=true;CHECK(b.begin());CHECK(!b.begin()&&p.beginCalls==2);
  for(unsigned pin=0;pin<256;++pin)if(pin!=41&&pin!=42&&pin!=48)CHECK(!b.output(pin,true));
  for(unsigned pin=0;pin<256;++pin)if(pin!=47)CHECK(!b.input(pin,high));
  for(unsigned a=0;a<256;++a)if(a!=0x20&&a!=0x75)CHECK(!b.readRegister(a,0,v)&&!b.writeRegister(a,0,0));
  CHECK(b.output(41,false)&&p.lastEndpoint==REHBER_EP_BUCK);CHECK(b.output(48,false)&&p.lastEndpoint==REHBER_EP_IOX_RESET);CHECK(b.input(47,high)&&p.lastEndpoint==REHBER_EP_MAIN_PG);
  CHECK(b.millivolts(NrfRail::System,mv)&&p.lastChannel==17);CHECK(b.millivolts(NrfRail::BeforeSwitch,mv)&&p.lastChannel==15);CHECK(b.millivolts(NrfRail::Main,mv)&&p.lastChannel==16);
  CHECK(!b.millivolts(static_cast<NrfRail>(255),mv));++scenarios;
 }
 for(uint32_t at:{0u,UINT32_MAX-1800u}){Rig r(false,false,at);r.start();CHECK(r.p.modelRequests==1&&r.p.gpsRequests>=2);CHECK(r.app.status().fix&&r.app.status().utcQualified);
  CHECK(r.app.status().lat_e7==410000000&&r.app.status().lon_e7==290000000&&r.app.status().accuracy_mm==1000);
  r.run(30,false,true);CHECK(!r.app.status().fix&&r.app.status().lat_e7==0&&r.app.status().accuracy_mm==0);r.run(100,false,true);CHECK(r.app.status().power==NrfBoardState::Off);++scenarios;
 }
 {Rig r(true);r.run(1000,true);CHECK(r.p.hw.uartStarts==0&&r.p.modelRequests==0&&r.app.status().power==NrfBoardState::Off);r.run(30);r.run(30,true);r.run(2500);CHECK(r.app.status().fix);++scenarios;}
 {Rig r;r.run(100);r.run(10,true);r.run(30);CHECK(r.p.hw.uartStarts==0);r.run(40,true,true);r.run(100);CHECK(r.app.status().power==NrfBoardState::Off&&r.p.hw.uartStarts==0);++scenarios;}
 {Rig r;r.p.badModel=true;r.run(100);r.run(30,true);r.run(2000);CHECK(r.p.modelRequests==1&&r.p.gpsRequests==0&&!r.app.status().fix&&r.app.status().power==NrfBoardState::Off);++scenarios;}
 for(unsigned mode=0;mode<3;++mode){Rig r;r.start();CHECK(r.app.status().fix);r.p.stale=mode==0;r.p.corrupt=mode==1;r.p.drop=mode==2;r.run(4000);
  CHECK(!r.app.status().fix&&r.app.status().lat_e7==0&&r.app.status().lon_e7==0&&!r.app.status().utcQualified);
  if(mode)CHECK(r.app.status().power==NrfBoardState::Off);else CHECK(r.app.status().power==NrfBoardState::Ready);++scenarios;
 }
 {Rig r;r.start();r.p.hw.lowVoltage=true;r.run(500);CHECK(!r.app.status().fix&&r.app.status().powerFault!=NrfBoardFault::None&&r.app.status().power!=NrfBoardState::Ready);++scenarios;}
 {Rig r;r.start();const int cuts=r.p.hw.cuts;r.p.hw.forcedPg=true;r.run(30,false,true);r.run(500,false,true);CHECK(r.app.status().power==NrfBoardState::Held&&r.p.hw.cuts==cuts&&!r.app.status().fix);++scenarios;}
 {Rig r;r.start();r.p.hw.now+=251;r.app.poll(false,false);r.run(500);CHECK(r.app.status().powerFault==NrfBoardFault::ServiceGap&&!r.app.status().fix);++scenarios;}
 // Each real HAL-boundary operation in startup/power-up/stop is failed once,
 // after possible write side effects; the fixture asserts isolation before rail cut.
 unsigned callCount=0;{Rig r;r.start();r.run(30,false,true);r.run(100,false,true);callCount=r.p.hw.calls;}
 for(unsigned failure=1;failure<=callCount;++failure){Peer p;peer=&p;p.hw.failAt=failure;Stm32NrfBoard b;NrfHostApplication a(b,b);CHECK(b.begin());a.begin(false,false);
  for(unsigned tick=0;tick<3500;tick+=5){p.hw.now+=5;a.poll(tick>=100&&tick<140,tick>=3000);}
  CHECK(!a.status().fix);if(unsigned(p.hw.calls)>=failure)CHECK(a.status().power!=NrfBoardState::Ready);++scenarios;
 }
 // Independent floating point oracle including the documented integer VDDA rounding.
 unsigned conversionCases=0;uint16_t out=0;
 for(uint16_t cal:{5000u,8000u,12000u,16000u})for(unsigned vref=4500;vref<16383;vref+=137)for(unsigned raw=0;raw<16383;raw+=251){
  const unsigned vdda=unsigned(std::floor(double(cal)*3000/vref+0.5));const unsigned expected=unsigned(std::floor(double(raw)*vdda*2/16383+0.5));
  bool valid=vdda>=2700&&vdda<=3600&&expected<=6600;out=54321;
  CHECK(Rehber_ConvertRail14(cal,vref,raw,&out)==valid);CHECK(valid?out==expected:out==54321);++conversionCases;
 }
 for(auto tuple:std::vector<std::vector<uint16_t>>{{0,8000,1},{16383,8000,1},{8000,0,1},{8000,16383,1},{8000,8000,16383},{8000,1,1}}){out=54321;CHECK(!Rehber_ConvertRail14(tuple[0],tuple[1],tuple[2],&out)&&out==54321);++conversionCases;}
 CHECK(!Rehber_ConvertRail14(8000,8000,9000,nullptr));++conversionCases;
 std::cout<<"PASS: "<<scenarios<<" host integration/boundary/fault scenarios, "<<callCount<<" operation-failure positions, "<<conversionCases<<" ADC oracle cases, "<<checks<<" assertions; HAL callbacks mocked, no physical validation\n";
}
