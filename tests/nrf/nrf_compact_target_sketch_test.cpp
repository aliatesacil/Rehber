#include <cassert>
#include <vector>
#include <map>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include "../../firmware/esp32/RehberV11CompactTarget/RehberV11CompactTarget.ino"
#include "modem_ca_fixture.h"
using rehber_v10::ReadState;
std::map<int,std::vector<uint8_t>> saved,pending;
unsigned commits=0,checks=0,workerRuns=0;
unsigned acceptedPulses=0;bool lastLeft=false;
#define CHECK(x) do{assert(x);++checks;}while(0)
esp_err_t nvs_flash_init_partition(const char*p){assert(!strcmp(p,"routes"));return ESP_OK;}
esp_err_t nvs_open_from_partition(const char*p,const char*ns,int,nvs_handle_t*h){assert(!strcmp(p,"routes"));assert(!strcmp(ns,"navigation")||!strcmp(ns,"nrfcell"));*h=!strcmp(ns,"navigation")?1:2;return ESP_OK;}
esp_err_t nvs_get_blob(nvs_handle_t h,const char*key,void*p,size_t*n){assert(!strcmp(key,h==1?"rbr2":"rcf1"));auto&b=saved[h];if(b.empty())return ESP_ERR_NVS_NOT_FOUND;if(!p){*n=b.size();return ESP_OK;}if(*n<b.size())return ESP_FAIL;memcpy(p,b.data(),b.size());*n=b.size();return ESP_OK;}
esp_err_t nvs_set_blob(nvs_handle_t h,const char*,const void*p,size_t n){pending[h].assign((const uint8_t*)p,(const uint8_t*)p+n);return ESP_OK;}
esp_err_t nvs_commit(nvs_handle_t h){saved[h]=pending[h];++commits;return ESP_OK;}
void nvs_close(nvs_handle_t){}
void step(bool worker=true){
 loop();
 CHECK(cpuMockMHz==240||!idlePower.healthy());
 if(levels[7]&&!lastLeft&&readSession.state()==ReadState::Clock)++acceptedPulses;
 lastLeft=levels[7];
 // Physical domains may never overlap, including power transitions.
 const uint8_t driven=board.levels[48]?uint8_t(board.reg[0][2]&~board.reg[0][6]):0;
 const bool amp=driven&0x40,cam=(driven&7)!=0;
 assert(!(amp&&cam));if(amp||cam)assert(power.state()==NrfBoardState::Off||power.state()==NrfBoardState::Held);
 if(worker&&capture.busy()){runWorkerStep();++workerRuns;}
}
void run(unsigned ms,bool worker=true){uint32_t until=ticks+ms;while(int32_t(until-ticks)>0)step(worker);}
template<class F>void until(F predicate,unsigned timeout=30000,bool worker=true){uint32_t at=ticks;while(!predicate()&&uint32_t(ticks-at)<timeout)step(worker);if(!predicate())fprintf(stderr,"timeout state=%u fault=%u shot=%u transfer=%u power=%u probe=%u gps=%u voice=%u t=%u\n",unsigned(readSession.state()),unsigned(readSession.fault()),unsigned(shot.state()),unsigned(transfer.state()),unsigned(power.state()),unsigned(probe.state()),unsigned(gps.state()),unsigned(voice.state()),ticks);CHECK(predicate());}
void press(){board.readHigh=false;run(80);board.readHigh=true;run(30);}
void put(std::vector<uint8_t>&b,size_t at,uint32_t v,unsigned n){for(unsigned i=0;i<n;i++)b[at+i]=uint8_t(v>>(8*i));}
std::vector<uint8_t> configRecord(){
 std::string a="internet",h="ocr.example.com",t(64,'a'),ca=testCaPem;
 std::vector<uint8_t>b(16+a.size()+h.size()+t.size()+ca.size());memcpy(b.data(),"RCF1",4);b[4]=a.size();b[5]=h.size();put(b,6,t.size(),2);put(b,8,ca.size(),2);
 size_t at=12;for(auto s:{a,h,t,ca}){memcpy(b.data()+at,s.data(),s.size());at+=s.size();}put(b,b.size()-4,rc_crc(b.data(),b.size()-4),4);return b;
}
std::vector<uint8_t> routeRecord(){std::vector<uint8_t>b(30);memcpy(b.data(),"RBR2",4);b[4]=2;put(b,8,410000000,4);put(b,12,290000000,4);b[16]=3;put(b,17,410003000,4);put(b,21,290000000,4);b[25]=4;put(b,26,rc_crc(b.data(),26),4);return b;}
void usb(char command,const std::vector<uint8_t>&b){
 board.readHigh=false;Serial.input=std::string(1,command);run(2);CHECK(command=='P'?settingsUpload.active():upload.active());
 Serial.input=std::string(1,char(b.size()))+std::string(1,char(b.size()>>8))+std::string((const char*)b.data(),b.size());run(400);
 board.readHigh=true;run(50);
}
void ready(){setup();run(100);CHECK(initialized&&power.state()==NrfBoardState::Off&&readIds.ready());usb('P',configRecord());CHECK(settings.ready()&&commits==1);CHECK(Serial.output.find("OK-V10-CONFIG1 ")!=std::string::npos);CHECK(Serial.output.find(std::string(32,'a'))==std::string::npos);}
void aim(){unsigned opened=board.opens;press();until([]{return readSession.state()==ReadState::Aim;});CHECK(power.state()==NrfBoardState::Off&&!capture.busy()&&board.opens==opened);}
#include "compact_io_idle_scenarios.h"
int main(int argc,char**argv){
 std::string mode=argc>1?argv[1]:"happy";ready();
 if(mode=="idle_agile"){CHECK(argc==3);agileFaultRegister=std::strtoul(argv[2],nullptr,16);}
 if(mode=="happy"){
  usb('F',routeRecord());CHECK(route.count()==2&&commits==2&&saved[1]!=saved[2]);
  press();board.readHigh=false;until([]{return readSession.state()==ReadState::Aim;});
  CHECK(!capture.busy()&&!workerRuns&&board.opens==0&&power.state()==NrfBoardState::Off);
  CHECK(acceptedPulses==2);
  board.readHigh=true;run(50);CHECK(readSession.state()==ReadState::Aim&&!workerRuns);
  press();until([]{return readSession.state()==ReadState::Done;});
  CHECK(workerRuns==1&&board.opens==1&&board.sends>=2&&mock_closed());
  CHECK(power.state()==NrfBoardState::Off&&power.peripheralsSafe()&&!mp3.active()&&!capture.bytes()&&!responseStorage.size());
  CHECK(!transfer.active()&&cellClient.state()==CellClientState::Idle&&Serial.output.find("Read completed")!=std::string::npos);
  // A fresh read reacquires UTC and performs a new radio boot/identity handover.
  aim();press();until([]{return readSession.state()==ReadState::Done;});CHECK(workerRuns==2&&board.opens==2);
  board.readHigh=false;run(3100);board.readHigh=true;run(6500);CHECK(gps.active()&&route.waypoint()==1);
  board.latitude=410003000;run(5000);CHECK(!route.active()&&!gps.active()&&power.state()==NrfBoardState::Off);
 }else if(mode=="no_utc"){
  board.noUtc=true;press();until([]{return readSession.state()==ReadState::Fault;},125000);CHECK(readSession.fault()==rehber_v10::ReadFault::Timeout&&!workerRuns&&!board.opens&&power.state()==NrfBoardState::Off);
 }else if(mode=="corrupt_gps"){
  board.corrupt=true;press();until([]{return readSession.state()==ReadState::Fault;});CHECK(!workerRuns&&!board.opens&&power.state()==NrfBoardState::Off);
 }else if(mode=="bad_id"||mode=="bad_http"||mode=="close_fail"||mode=="tls_fail"){
  board.badResponseId=mode=="bad_id";board.badHttp=mode=="bad_http";board.failClose=mode=="close_fail";board.remoteFailure=mode=="tls_fail"?RC_TLS_ERROR:0;
  aim();press();until([]{return readSession.state()==ReadState::Fault;});CHECK(!responseStorage.size()&&!capture.bytes()&&!transfer.active()&&power.state()==NrfBoardState::Off);CHECK(readSession.fault()==rehber_v10::ReadFault::Exchange);
 }else if(mode=="late_poll"){
  aim();ticks+=101;loop();until([]{return readSession.state()==ReadState::Fault;});CHECK(readSession.fault()==rehber_v10::ReadFault::PollLate&&!workerRuns);
 }else if(mode=="aim_timeout"){
  aim();until([]{return readSession.state()==ReadState::Fault;},31000);CHECK(!workerRuns&&!board.opens);
 }else if(mode=="camera_bus_fault"||mode=="camera_agile_fault"){
  aim();press();until([]{return capture.busy();},3000,false);
  if(mode=="camera_agile_fault")board.reg[0][0x4f]=1;else board.reg[0][2]^=1;run(50,false);
  CHECK(resetGuard.pending()&&power.state()==NrfBoardState::Held&&board.levels[48]&&capture.busy());
  CHECK(readSession.state()==ReadState::Cleanup&&!board.opens&&!mp3.active());
  runWorkerStep();run(100);CHECK(!resetGuard.pending()&&!board.levels[48]&&capture.quiescent());
  Serial.input="r";run(150);CHECK(power.state()==NrfBoardState::Off&&!readSession.active()&&!capture.bytes());
 }else if(mode=="audio_bus_fault"||mode=="audio_agile_fault"){
  aim();press();until([]{return transfer.state()==NrfOcrState::Done&&i2s_mock::handle.running;});
  if(mode=="audio_agile_fault")board.reg[0][0x46]=1;else board.reg[0][2]^=0x40;run(25);CHECK(!mp3.active()&&!i2s_mock::handle.running&&power.state()==NrfBoardState::Held);
  CHECK(readSession.state()==ReadState::Cleanup&&!responseStorage.size());
  Serial.input="r";run(150);CHECK(power.state()==NrfBoardState::Off&&!readSession.active());
  CHECK(voice.notice()==rehber_v10::ReadNotice::Device);
 }else if(mode=="input_fault"){
  press();until([]{return gps.active();});board.inputOk=false;run(100);
  CHECK(!gps.active()&&!mp3.active()&&!workerRuns&&!board.opens&&power.state()==NrfBoardState::Off);
 }else if(mode=="startup_fault"){
  board.lowVoltage=true;press();run(300);
  CHECK(readSession.state()==ReadState::Cleanup&&!levels[7]&&!levels[8]&&!readHaptic&&!gps.active()&&!workerRuns);
  board.lowVoltage=false;Serial.input="r";run(200);CHECK(power.state()==NrfBoardState::Off&&!readSession.active());
 }else if(mode=="upload_busy"){
  aim();const auto old=saved[2];board.readHigh=false;Serial.input="P";run(2);
  CHECK(!settingsUpload.active()&&saved[2]==old&&readSession.state()==ReadState::Aim);
  board.readHigh=true;run(400);CHECK(!workerRuns);
 }else if(mode=="stop"){
  assert(argc==3);std::string stage=argv[2];press();
  if(stage=="clock")until([]{return gps.active();});
  else if(stage=="prompt")until([]{return voice.speaking();});
  else{
   until([]{return readSession.state()==ReadState::Aim;});
   if(stage!="aim"){
    press();
    if(stage=="capture")until([]{return capture.busy();},3000,false);
    else if(stage=="modem")until([]{return readSession.state()==ReadState::Modem;});
    else if(stage=="probe")until([]{return readSession.state()==ReadState::Probe;});
    else if(stage=="open")until([]{return transfer.state()==NrfOcrState::Open;});
    else if(stage=="image")until([]{return transfer.state()==NrfOcrState::Image;});
    else if(stage=="receive")until([]{return transfer.state()==NrfOcrState::Receive;});
    else if(stage=="close")until([]{return transfer.state()==NrfOcrState::Close;});
    else if(stage=="speech")until([]{return transfer.state()==NrfOcrState::Done&&mp3.active();});
    else assert(false);
   }
  }
  const bool working=capture.busy();board.stopHigh=false;step(false);CHECK(!mp3.active()&&!voice.busy()&&!gps.active());
  if(working){CHECK(capture.busy()&&(board.reg[0][2]&0x1f)==0x17);run(50,false);CHECK(capture.busy());runWorkerStep();}
  until([]{return readSession.state()==ReadState::Fault;},3000);
  CHECK(readSession.fault()==rehber_v10::ReadFault::Cancelled&&power.state()==NrfBoardState::Off&&power.peripheralsSafe()&&!responseStorage.size()&&!capture.bytes());
  unsigned prior=board.cellCommands;run(50);CHECK(board.cellCommands==prior&&!mp3.active());
  board.stopHigh=true;board.readHigh=true;run(50);CHECK(!readSession.active());
 }else if(mode.rfind("idle_",0)==0){idleScenario(mode);}
 else assert(false);
 printf("PASS: %u idle profile actual READ sketch assertions (%s%s%s); actual Nordic backend; GPIO/network/decoder mocked, no hardware execution\n",checks,mode.c_str(),argc>2?"/":"",argc>2?argv[2]:"");
}
