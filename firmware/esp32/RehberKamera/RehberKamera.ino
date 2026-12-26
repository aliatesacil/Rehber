#include <Arduino.h>
#include <Wire.h>
#include <PPP.h>
#include <NetworkClientSecure.h>
#include <HTTPClient.h>
#include <ESP_I2S.h>
#include <esp_camera.h>
#include <esp_heap_caps.h>
#include <time.h>
#include "Config.h"
#include "PreFlightGate.h"

// GPIO numbers, not connector pin numbers. No SD card or microphone use.
constexpr int LTE_EN=1, KEY=2, MODEM_ON=3, AMP=4;
constexpr int SDA_PIN=5, SCL_PIN=6, UART_TX=43, UART_RX=44;
constexpr int BCLK=7, LRCLK=8, DOUT=9;
constexpr size_t MAX_AUDIO=256000, MAX_JPEG=512*1024;
enum State:uint8_t { CAM_READY=1, CAM_BUSY=2, CAM_DONE=3, CAM_FAILED=4 };
enum Error:uint8_t { NONE=0, CONFIG=1, CAMERA=2, MODEM=3, NETWORK=4, CLOCK=5, HTTP=6, MEMORY=7, AUDIO=8, CANCELLED=9 };
portMUX_TYPE mutex=portMUX_INITIALIZER_UNLOCKED;
volatile uint8_t state=CAM_READY, sequence=0, errorCode=0;
volatile bool requested=false, cancelled=false;
bool modemStarted=false;
volatile bool credentialsValid=false;
I2SClass speaker;
uint8_t crc(const uint8_t* b,size_t n){uint8_t v=0xa5;while(n--)v^=*b++;return v;}
void status(uint8_t s,uint8_t e=0){portENTER_CRITICAL(&mutex);state=s;errorCode=e;portEXIT_CRITICAL(&mutex);}
void receive(int size){
 uint8_t b[4]={};int count=0;
 while(Wire.available()){int v=Wire.read();if(count<4)b[count]=uint8_t(v);count++;}
 if(size!=4 || count!=4 || b[0]!=3 || b[3]!=crc(b,3))return;
 portENTER_CRITICAL(&mutex);
 if(b[1]==2)cancelled=true;
 else if(b[1]==1 && state==CAM_READY && !requested){sequence=b[2];requested=true;state=CAM_BUSY;}
 portEXIT_CRITICAL(&mutex);
}
void reply(){
 uint8_t b[5];portENTER_CRITICAL(&mutex);b[0]=3;b[1]=sequence;b[2]=state;b[3]=errorCode;portEXIT_CRITICAL(&mutex);
 b[4]=crc(b,4);Wire.write(b,5);
}
bool delayCancellable(uint32_t ms){uint32_t start=millis();while(uint32_t(millis()-start)<ms){if(cancelled)return false;delay(10);}return true;}
void modemOff(){
 if(modemStarted){
  PPP.mode(ESP_MODEM_MODE_COMMAND);
  PPP.cmd("AT+QPOWD=1",3000);
  uint32_t start=millis();while(digitalRead(MODEM_ON) && uint32_t(millis()-start)<65000 && !cancelled)delay(20);
  PPP.end();modemStarted=false;
 }
 digitalWrite(LTE_EN,LOW);digitalWrite(KEY,LOW);
}
bool connectModem(){
 digitalWrite(LTE_EN,HIGH);if(!delayCancellable(100))return false;
 digitalWrite(KEY,HIGH);if(!delayCancellable(650))return false;digitalWrite(KEY,LOW);
 if(!delayCancellable(2500))return false;
 PPP.setApn(REHBER_APN);PPP.setPins(UART_TX,UART_RX,-1,-1,ESP_MODEM_FLOW_CONTROL_NONE);
 modemStarted=PPP.begin(PPP_MODEM_GENERIC,1,115200);
 if(!modemStarted)return false;
 // Factory/provisioning acceptance MUST set LTE-only on a 3 A bench supply first.
 // Read back here; do not rewrite modem NVRAM on every user request.
 if(PPP.cmd("AT+QCFG=\"nwscanmode\"",1500).indexOf("\"nwscanmode\",3")<0)return false;
 uint32_t started=millis();
 while(!PPP.attached()){
  if(cancelled || uint32_t(millis()-started)>60000)return false;
  delay(250);
 }
 if(!PPP.mode(ESP_MODEM_MODE_DATA))return false;
 started=millis();while(!PPP.connected()){
  if(cancelled || uint32_t(millis()-started)>15000)return false;
  delay(50);
 }
 return true;
}
bool initCamera(){
 camera_config_t c={};c.ledc_channel=LEDC_CHANNEL_0;c.ledc_timer=LEDC_TIMER_0;
 c.pin_d0=15;c.pin_d1=17;c.pin_d2=18;c.pin_d3=16;c.pin_d4=14;c.pin_d5=12;c.pin_d6=11;c.pin_d7=48;
 c.pin_xclk=10;c.pin_pclk=13;c.pin_vsync=38;c.pin_href=47;c.pin_sccb_sda=40;c.pin_sccb_scl=39;c.pin_pwdn=-1;c.pin_reset=-1;
 c.xclk_freq_hz=20000000;c.pixel_format=PIXFORMAT_JPEG;c.frame_size=FRAMESIZE_UXGA;c.jpeg_quality=12;
 c.fb_count=1;c.fb_location=CAMERA_FB_IN_PSRAM;c.grab_mode=CAMERA_GRAB_WHEN_EMPTY;
 if(!psramFound() || esp_camera_init(&c)!=ESP_OK)return false;
 // The OV3660's driver default is mirrored left-right (printed text comes out reversed), the OV2640's is not.
 sensor_t* s=esp_camera_sensor_get();
 if(s && s->id.PID==OV3660_PID)s->set_hmirror(s,REHBER_CAM_OV3660_HMIRROR);
 return true;
}
// Camera on -> one settled frame; nullptr when there is none. The caller returns the buffer.
camera_fb_t* settledFrame(rehber::poc::frame::FrameStats& stats){
 static rehber::poc::frame::JpegProbe probe;   // 3 kB of tables: not on the loop task's 8 kB stack
 rehber_kamera::WarmUp warm;warm.start(millis());
 while(!cancelled){
  camera_fb_t* f=esp_camera_fb_get();if(!f)return nullptr;
  const bool whole=f->format==PIXFORMAT_JPEG && rehber_kamera::acceptPreFlightJpeg(f->buf,f->len,MAX_JPEG);
  stats={};
  const int luma=whole && probe.run(f->buf,f->len,stats)?int(stats.meanLuma):-1;
  const bool done=warm.done(luma,millis());
  if(done && whole)return f;
  esp_camera_fb_return(f);
  if(done)return nullptr;
 }
 return nullptr;
}
uint8_t performRead(){
 if(!credentialsValid)return CONFIG;
 if(!initCamera())return CAMERA;
 // Frames are dropped until the exposure is steady (0.3-1.5 s). One without JPEG markers, or so dark or so bright that
 // the server would refuse it, ends here: the LTE modem is never woken for it.
 rehber::poc::frame::FrameStats stats;
 camera_fb_t* photo=settledFrame(stats);
 if(!photo || rehber_kamera::serverWouldRefuse(stats)){
  if(photo)esp_camera_fb_return(photo);
  esp_camera_deinit();return cancelled?CANCELLED:CAMERA;
 }
 // Copy JPEG and release sensor buffers before powering the transmitter.
 size_t jpegSize=photo->len;uint8_t* jpeg=(uint8_t*)heap_caps_malloc(jpegSize,MALLOC_CAP_SPIRAM);
 if(jpeg)memcpy(jpeg,photo->buf,jpegSize);esp_camera_fb_return(photo);esp_camera_deinit();
 if(!jpeg)return MEMORY;
 uint8_t result=NONE;uint8_t* audio=nullptr;int audioSize=0;
 do{
  if(cancelled){result=CANCELLED;break;}
  if(!connectModem()){result=MODEM;break;}
  configTime(0,0,"time.cloudflare.com","pool.ntp.org");uint32_t start=millis();
  while(time(nullptr)<1767225600){if(cancelled || uint32_t(millis()-start)>15000)break;delay(50);}
  if(time(nullptr)<1767225600){result=CLOCK;break;}
  if(cancelled){result=CANCELLED;break;}
  NetworkClientSecure tls;tls.setCACert(REHBER_ROOT_CA);tls.setHandshakeTimeout(15);tls.setTimeout(1000);
  HTTPClient http;http.setConnectTimeout(15000);http.setTimeout(45000);http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
  if(!http.begin(tls,REHBER_URL)){result=HTTP;break;}
  char id[33];for(int i=0;i<4;i++)snprintf(id+i*8,9,"%08lx",(unsigned long)esp_random());
  const char* names[]={"X-Audio-Format","X-Request-Id"};http.collectHeaders(names,2);
  http.addHeader("Content-Type","image/jpeg");http.addHeader("Authorization",String("Bearer ")+REHBER_TOKEN);http.addHeader("X-Request-Id",id);
  int code=http.POST(jpeg,jpegSize);audioSize=http.getSize();
  if(code!=200 || audioSize<=0 || audioSize>int(MAX_AUDIO) || http.header("X-Audio-Format")!="mp3_16000_mono" || http.header("X-Request-Id")!=id){http.end();result=HTTP;break;}
  audio=(uint8_t*)heap_caps_malloc(audioSize,MALLOC_CAP_SPIRAM);
  if(!audio){http.end();result=MEMORY;break;}
  auto* stream=http.getStreamPtr();size_t received=0;uint32_t lastByte=millis(),transferStart=millis();
  while(received<size_t(audioSize) && !cancelled && uint32_t(millis()-lastByte)<15000 && uint32_t(millis()-transferStart)<60000){
   int available=stream->available();
   if(available>0){int got=stream->read(audio+received,min(size_t(available),size_t(audioSize)-received));if(got>0){received+=got;lastByte=millis();}}
   else if(!stream->connected())break;
   delay(1);
  }
  http.end();if(received!=size_t(audioSize)){result=NETWORK;break;}
 }while(false);
 heap_caps_free(jpeg);modemOff();
 if(cancelled)result=CANCELLED;
 if(result==NONE){
  speaker.setPins(BCLK,LRCLK,DOUT);
  if(!speaker.begin(I2S_MODE_STD,16000,I2S_DATA_BIT_WIDTH_16BIT,I2S_SLOT_MODE_STEREO))result=AUDIO;
  else {digitalWrite(AMP,HIGH);if(!speaker.playMP3(audio,audioSize))result=AUDIO;digitalWrite(AMP,LOW);speaker.end();}
 }
 if(audio){memset(audio,0,audioSize);heap_caps_free(audio);}
 digitalWrite(AMP,LOW);return result;
}
void setup(){
 credentialsValid=strlen(REHBER_APN)>0 && strncmp(REHBER_URL,"https://",8)==0 && strlen(REHBER_TOKEN)>=32 && strlen(REHBER_ROOT_CA)>=128;
 pinMode(AMP,OUTPUT);digitalWrite(AMP,LOW);pinMode(LTE_EN,OUTPUT);digitalWrite(LTE_EN,LOW);pinMode(KEY,OUTPUT);digitalWrite(KEY,LOW);pinMode(MODEM_ON,INPUT_PULLDOWN);
 // No automatic capture or network traffic: wait for the nRF physical-button request.
 Wire.onReceive(receive);Wire.onRequest(reply);Wire.begin(uint8_t(0x42),SDA_PIN,SCL_PIN,100000);
}
void loop(){
 bool run=false;portENTER_CRITICAL(&mutex);if(requested){requested=false;run=true;}portEXIT_CRITICAL(&mutex);
 if(run){uint8_t result=performRead();status(result?CAM_FAILED:CAM_DONE,result);}
 delay(10);
}
