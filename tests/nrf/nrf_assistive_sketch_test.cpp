#include <cassert>
#include <vector>
#include <cstring>
#include <cstdio>
#include "../../firmware/esp32/RehberV11Assistive/RehberV11Assistive.ino"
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
 setup();run(100);CHECK(power.state()==NrfBoardState::Off&&cameraAvailable&&capture.quiescent());
 CHECK(!levels[7]&&!levels[8]&&power.peripheralsSafe());
 // Capture uses the real session, worker wrapper and shared power owner.
 Serial.input="c";run(800);CHECK(shot.state()==ShotState::Capturing&&capture.busy());
 Serial.input="gac";run(10);CHECK(!gps.active()&&!voice.busy()&&power.state()==NrfBoardState::Off);
 board.stopHigh=false;run(20);CHECK(capture.busy()&&rehber_v10::cameraSccbCancelled());CHECK((board.reg[0][2]&0x1f)==0x17);
 CHECK(!requestShot()&&!requestNotice()&&!start(false));
 runWorkerStep();run(700);CHECK(!shot.active()&&power.peripheralsSafe());
 board.stopHigh=true;run(50);Serial.input="c";run(800);runWorkerStep();run(700);
 CHECK(shot.state()==ShotState::Done&&capture.bytes()==6&&power.peripheralsSafe());
 CHECK(Serial.output.find("no OCR/network performed")!=std::string::npos);
 // Short READ: explicit setup notice, no camera request/network activity.
 board.readHigh=false;run(80);board.readHigh=true;run(30);CHECK(voice.busy()&&!shot.active());
 run(300);CHECK(voice.speaking()&&i2s_mock::handle.running&&(board.reg[0][2]&0x40));
 CHECK(!requestShot()&&!start(false));
 board.stopHigh=false;loop();CHECK(!voice.busy()&&!mp3.active()&&!i2s_mock::handle.running&&power.peripheralsSafe());
 board.stopHigh=true;board.readHigh=true;run(50);
 // USB route persistence and navigation gesture still use the paired Nordic RPC.
 board.readHigh=false;Serial.input="F";run(2);CHECK(upload.active());
 auto b=blob();Serial.input=std::string(1,char(b.size()))+std::string(1,0)+std::string((char*)b.data(),b.size());run(4000);
 CHECK(commits==1&&route.count()==2&&!gps.active()&&!voice.busy());CHECK(Serial.output.find("OK-V10-FLASH1 ")!=std::string::npos);
 board.readHigh=true;run(50);board.readHigh=false;run(3100);board.readHigh=true;run(6500);
 CHECK(power.ready()&&gps.active()&&route.waypoint()==1);CHECK(!requestShot()&&!requestNotice());
 board.latitude=410003000;run(5000);CHECK(!route.active()&&!gps.active()&&power.state()==NrfBoardState::Off);
 // Shared expander corruption during capture cannot reset live DMA.
 Serial.input="c";run(800);CHECK(capture.busy());board.reg[0][2]^=1;run(50);
 CHECK(resetGuard.pending()&&power.state()==NrfBoardState::Held&&board.levels[48]);CHECK(!attached&&rehber_v10::cameraSccbCancelled());
 Serial.input="r";run(20);CHECK(resetGuard.pending()&&board.levels[48]);runWorkerStep();run(100);
 CHECK(!resetGuard.pending()&&!board.levels[48]&&!shot.active());Serial.input="r";run(100);CHECK(power.state()==NrfBoardState::Off);
 // Audio latch corruption is audited during playback and fails closed.
 Serial.input="a";run(300);CHECK(i2s_mock::handle.running);board.reg[0][2]^=0x40;run(50);
 CHECK(power.state()==NrfBoardState::Held&&!mp3.active()&&!i2s_mock::handle.running);
 Serial.input="r";run(100);CHECK(power.state()==NrfBoardState::Off);
 Serial.input="g";run(3000);CHECK(gps.active());board.inputOk=false;run(100);CHECK(!gps.active()&&!levels[7]&&!levels[8]);
 Serial.room=0;unsigned before=ticks;run(100);CHECK(ticks==before+100);
 printf("PASS: %u assistive sketch assertions; real shared controller/camera/session/audio adapters, mocked board/SDK/MP3 decode\n",checks);
}
