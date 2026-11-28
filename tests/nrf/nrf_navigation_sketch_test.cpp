#include <cassert>
#include <vector>
#include <cstring>
#include <cstdio>
#include "../../firmware/esp32/RehberV11Navigation/RehberV11Navigation.ino"
std::vector<uint8_t> saved,pending;
unsigned commits=0,checks=0;
#define CHECK(x) do{assert(x);++checks;}while(0)
esp_err_t nvs_flash_init_partition(const char*){return ESP_OK;}
esp_err_t nvs_open_from_partition(const char*,const char*,int,nvs_handle_t *h){*h=1;return ESP_OK;}
esp_err_t nvs_get_blob(nvs_handle_t,const char*,void *p,size_t *n){if(saved.empty())return ESP_ERR_NVS_NOT_FOUND;if(!p){*n=saved.size();return ESP_OK;}if(*n<saved.size())return ESP_FAIL;memcpy(p,saved.data(),saved.size());*n=saved.size();return ESP_OK;}
esp_err_t nvs_set_blob(nvs_handle_t,const char*,const void*p,size_t n){pending.assign((const uint8_t*)p,(const uint8_t*)p+n);return ESP_OK;}
esp_err_t nvs_commit(nvs_handle_t){saved=pending;++commits;return ESP_OK;}
void nvs_close(nvs_handle_t){}
void run(unsigned ms){uint32_t until=ticks+ms;while(int32_t(until-ticks)>0)loop();}
std::vector<uint8_t> blob(){std::vector<uint8_t>b(30);memcpy(b.data(),"RBR2",4);b[4]=2;
 auto put=[&](size_t at,uint32_t v){for(unsigned i=0;i<4;++i)b[at+i]=uint8_t(v>>(i*8));};
 put(8,410000000);put(12,290000000);b[16]=3;put(17,410003000);put(21,290000000);b[25]=4;put(26,rehber_v10::crc32(b.data(),26));return b;}
int main(){
 setup();run(50);CHECK(power.state()==NrfBoardState::Off);CHECK(!levels[7]&&!levels[8]);
 Serial.input="H";run(5);CHECK(Serial.output.find("REHBER-V10-ROUTE/1 MAX=912")!=std::string::npos);
 board.readHigh=false;Serial.input="F";run(2);CHECK(upload.active());CHECK(Serial.output.find("READY-V10-FLASH1")!=std::string::npos);
 auto b=blob();Serial.input=std::string(1,char(b.size()))+std::string(1,0)+std::string((char*)b.data(),b.size());run(4000);
 CHECK(commits==1&&route.count()==2);CHECK(Serial.output.find("OK-V10-FLASH1 ")!=std::string::npos);
 CHECK(power.starts==0); // Held upload modifier cannot become a route gesture later.
 board.readHigh=true;run(50);board.readHigh=false;run(3000);CHECK(power.starts==0);run(30);CHECK(power.starts==1);
 board.readHigh=true;run(6500);CHECK(gps.state()==NrfPositionState::Running);CHECK(route.waypoint()==1);
 CHECK(!highLatchWrites.empty());
 board.latitude=410003000;run(5000);CHECK(!gps.active()&&!route.active()&&power.state()==NrfBoardState::Off);
 CHECK(Serial.output.find("Route complete; sequenced power-off requested")!=std::string::npos);
 board.latitude=410000000;Serial.input="v";run(5000);CHECK(gps.active());
 board.stopHigh=false;loop();CHECK(power.state()==NrfBoardState::Off);CHECK(!gps.active()&&!route.active()&&!levels[7]&&!levels[8]);
 unsigned starts=power.starts;Serial.input="v";run(5);CHECK(power.starts==starts);
 board.stopHigh=true;run(50);Serial.input="v";run(5000);CHECK(gps.active());board.corrupt=true;run(1500);CHECK(!gps.active()&&!route.active()&&power.state()==NrfBoardState::Off&&!levels[7]&&!levels[8]);
 board.corrupt=false;Serial.input="d";run(2000);CHECK(power.programming());unsigned uart=board.uartCommands;run(1000);CHECK(board.uartCommands==uart);
 Serial.input="x";run(10);CHECK(power.state()==NrfBoardState::Off);
 board.readHigh=false;Serial.input="F";run(2);CHECK(upload.active());board.stopHigh=false;Serial.input="vvvv";run(10);CHECK(!upload.active()&&draining);CHECK(power.starts==starts+2);run(310);
 board.readHigh=true;board.stopHigh=true;run(50);Serial.input="g";run(3000);CHECK(gps.active());board.inputOk=false;loop();CHECK(!gps.active()&&!levels[7]&&!levels[8]);
 Serial.room=0;unsigned before=ticks;run(100);CHECK(ticks==before+100);
 // Verify non-blocking serialOut[512] wrap-around, whole-line overflow drop, and drain-before-enqueue.
 {Serial.room=1000;serialHead=0;serialLen=0;const std::string adv(300,'p');message(adv.c_str());CHECK(serialHead==300&&serialLen==0);
  Serial.room=0;const size_t base=Serial.output.size();const std::string wrapMsg=std::string(300,'W')+"\n";
  message(wrapMsg.c_str());CHECK(serialLen==301&&Serial.output.size()==base);
  const std::string tooBig=std::string(219,'X')+"\n";message(tooBig.c_str());CHECK(serialLen==301&&Serial.output.size()==base);
  Serial.room=16;message("TAIL\n");
  CHECK(serialLen==0&&Serial.output.substr(base)==wrapMsg+"TAIL\n");
  CHECK(Serial.output.find('X',base)==std::string::npos);Serial.room=1000;++checks;}
 printf("PASS: %u sketch orchestration assertions (mock GPIO/power/NVS/UART); upload, held buttons, GPS/route, faults and STOP\n",checks);
}
