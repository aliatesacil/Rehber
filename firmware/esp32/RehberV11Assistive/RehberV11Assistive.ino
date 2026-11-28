#include "Esp32NrfBoard.h"
#include "AssistivePeripherals.h"
#include "NrfPositionClient.h"
#include "NrfRouteAdapter.h"
#include "Esp32NavHaptic.h"
#include "RouteUpload.h"
#include "ReadSession.h"
#include "Esp32RouteStorage.h"
#if !ARDUINO_USB_CDC_ON_BOOT || ARDUINO_USB_MODE != 1
#error USB CDC must own diagnostics; UART0 belongs to nRF9151.
#endif
using namespace rehber_v11;
Esp32NrfBoard board(Wire);
rehber_v10::SystemCameraCapture capture;
SystemCameraSignals cameraSignals(capture);
rehber_v10::SystemAudioI2s audioI2s;
AssistiveQuiet quiet(cameraSignals,audioI2s);
SharedResetGuard resetGuard(board,quiet);
NrfSystemController power(resetGuard);
SharedCameraIo cameraIo(power,cameraSignals);
rehber_v10::CameraPower cameraPower(cameraIo);
CameraSession<rehber_v10::SystemCameraCapture> shot(power,cameraPower,capture);
SharedAudioIo audioIo(power);
rehber_v10::AudioSpeech speech(audioIo,audioI2s);
rehber_v10::HelixSpeechDecoder decoder;
rehber_v10::Mp3Speech mp3(speech,decoder);
rehber_v10::ReadVoice voice(mp3,rehber_v10::readNoticeClip);
bool cameraAvailable=false;
ShotState lastShot=ShotState::Idle;
bool peripheralsIdle(){return !shot.active()&&!voice.busy()&&capture.quiescent()&&!resetGuard.pending()&&audioI2s.healthy();}
NrfModelProbe probe(board);
NrfPositionClient gps(board);
Esp32NavHaptic motor;
rehber_v10::HapticCues haptic(motor);
rehber_v10::RouteGuidance route(haptic);
rehber_v10::RouteUpload upload;
rehber_v10::Esp32RouteStorage storage;
rehber_v10::RouteStore store(storage);
rehber_v10::ReadButton readButton;
bool initialized=false,probePending=false,routePending=false,draining=false;
bool persistent=false,receipt=false;
uint32_t readyAt=0,quietAt=0,lastAudioAudit=0;
NrfBoardState lastPower=NrfBoardState::Uninitialized;
NrfProbeState lastProbe=NrfProbeState::Idle;

// Protocol replies are queued whole and drained as the USB CDC buffer frees up. Never blocks the
// control loop; a briefly full buffer delays a line instead of silently dropping it. Without a host,
// or when the queue itself is full, the whole line is dropped (never sent partially).
static uint8_t serialOut[512];static size_t serialHead=0,serialLen=0;
void drainSerial(){
 if(!Serial){serialHead=serialLen=0;return;}
 while(serialLen){
  const int room=Serial.availableForWrite();if(room<=0)return;
  size_t n=serialLen;if(n>size_t(room))n=size_t(room);if(n>sizeof(serialOut)-serialHead)n=sizeof(serialOut)-serialHead;
  const size_t w=Serial.write(serialOut+serialHead,n);if(!w)return;
  serialHead=(serialHead+w)%sizeof(serialOut);serialLen-=w;
 }
}
void message(const char *s){
 drainSerial();
 const size_t n=strlen(s);
 if(!Serial||n>sizeof(serialOut)-serialLen)return;
 for(size_t i=0;i<n;++i)serialOut[(serialHead+serialLen+i)%sizeof(serialOut)]=uint8_t(s[i]);
 serialLen+=n;drainSerial();
}
void stopAll(){
 route.stop();gps.cancel();probe.cancel();probePending=routePending=false;
 voice.stop();shot.cancel();
 if(upload.active()){upload.cancel();draining=true;quietAt=millis();}
 power.stop();
}
bool start(bool navigation,bool debug=false){
 bool high=false;
 if(!initialized||!peripheralsIdle()||!board.input(10,high)||!high||upload.active()||draining||power.state()!=NrfBoardState::Off||
    (navigation&&route.count()<2))return false;
 route.stop();gps.cancel();probe.cancel();
 if(!power.start(debug?NrfStartMode::Programming:NrfStartMode::Serial))return false;
 probePending=!debug;routePending=navigation;return true;
}
bool requestShot(){
 bool high=false;
 if(!initialized||!cameraAvailable||!board.input(10,high)||!high||upload.active()||draining||!peripheralsIdle())return false;
 return shot.start(millis());
}
bool requestNotice(){
 bool high=false;
 if(!initialized||!board.input(10,high)||!high||upload.active()||draining||!peripheralsIdle()||power.state()!=NrfBoardState::Off||!power.peripheralsSafe())return false;
 // Cellular OCR has not been ported to nRF yet. Never imply a photo was read.
 return voice.request(rehber_v10::ReadNotice::Setup,millis());
}
void setup(){
 Serial.begin(115200);motor.allOff();
 initialized=board.begin();
 if(initialized&&storage.begin())store.restore(route);
 if(initialized)initialized=power.begin();
 // This runs after board.begin() and the guarded reset, before any capture.
 if(initialized&&psramFound()&&ESP.getPsramSize()>=2*1024*1024)cameraAvailable=capture.beginWorker();
 message("REHBER nRF9151 navigation + camera/audio bring-up; hardware not validated\n");
 message("g GPS, v route, c JPEG diagnostic, a setup notice, x stop, d debug, r recover, ? status; H/F Android route upload\n");
}
void loop(){
 drainSerial();
 resetGuard.poll();
 if(initialized)power.poll();
 bool readHigh=true,stopHigh=false;
 bool inputs=initialized&&board.input(9,readHigh)&&board.input(10,stopHigh);
 const bool pressed=inputs&&!readHigh;
 if(!inputs||!stopHigh)stopAll();
 if(power.state()!=lastPower){
  lastPower=power.state();
  if(power.ready())readyAt=millis();
  else if(!power.programming()){route.stop();gps.cancel();}
  if(lastPower==NrfBoardState::Held||lastPower==NrfBoardState::Fault){probe.cancel();probePending=routePending=false;}
 }
 if(probePending&&power.ready()&&uint32_t(millis()-readyAt)>=500){probePending=false;probe.begin();}
 if(power.ready())probe.poll();
 if(probe.state()!=lastProbe){
  lastProbe=probe.state();
  if(lastProbe==NrfProbeState::Failed)stopAll();
  if(lastProbe==NrfProbeState::Matched && !gps.begin())stopAll();
 }
 if(power.ready()&&probe.state()==NrfProbeState::Matched)gps.poll();
 if(gps.state()==NrfPositionState::Fault)stopAll();
 if(routePending&&gps.state()==NrfPositionState::Running){
  routePending=false;if(!route.start(millis(),true))stopAll();
 }
 rehber_v10::GnssFix fix;
 const uint32_t now=millis();
 bool usable=power.ready()&&routeFix(gps,now,fix);
 route.poll(usable?&fix:nullptr,now,!inputs||!stopHigh);
 if(route.state()==rehber_v10::GuidanceState::Arrived && haptic.state()==rehber_v10::HapticState::Idle){
  stopAll();message("Route complete; sequenced power-off requested\n");
 }else if(route.state()==rehber_v10::GuidanceState::Fault){
  stopAll();message("Route output fault; sequenced stop requested\n");
 }
 shot.poll(millis());
 if(voice.busy()&&power.state()==NrfBoardState::Off&&uint32_t(millis()-lastAudioAudit)>=20){
  if(!power.peripheralHealthy())voice.stop();
  lastAudioAudit=millis();
 }
 voice.poll(millis(),power.state()==NrfBoardState::Off&&!shot.active()&&!resetGuard.pending(),!inputs||!stopHigh);
 if(voice.state()==rehber_v10::ReadVoiceState::Fault)voice.stop();
 if(shot.state()!=lastShot){
  lastShot=shot.state();
  if(lastShot==ShotState::Done){char s[90];snprintf(s,sizeof(s),"JPEG captured: %u bytes; camera off; no OCR/network performed\n",unsigned(capture.bytes()));message(s);}
  if(lastShot==ShotState::Fault)message("Camera diagnostic failed; see shot fault\n");
 }
 // Preserve the three-second route gesture. Short READ reports setup status
 // in Turkish; it does not silently substitute a JPEG test for cloud OCR.
 const auto gesture=readButton.gesture(millis(),pressed,!inputs||!stopHigh||!peripheralsIdle()||power.state()!=NrfBoardState::Off,
   Serial.available()||upload.active()||draining,power.state()==NrfBoardState::Off && route.count()>=2);
 if(gesture==rehber_v10::ReadGesture::Navigation)start(true);
 if(gesture==rehber_v10::ReadGesture::Short)requestNotice();
 if(draining){
  for(unsigned i=0;i<64&&Serial.available();++i){Serial.read();quietAt=millis();}
  if(uint32_t(millis()-quietAt)>=300)draining=false;
 }else if(upload.active()){
  if(!pressed||!stopHigh||upload.expired(millis())){upload.cancel();draining=true;quietAt=millis();message("ERR route upload cancelled\n");}
  else for(unsigned i=0;i<64&&Serial.available()&&upload.active();++i){
    int result=upload.feed(uint8_t(Serial.read()),millis(),route,persistent?&store:nullptr);
    if(result){
      if(result>0&&receipt){char s[40];snprintf(s,sizeof(s),"OK-V10-FLASH1 %08lX\n",(unsigned long)upload.receipt());message(s);}
      else message(result>0?"OK route loaded\n":"ERR route rejected\n");
      draining=true;quietAt=millis();
    }
  }
 }else for(unsigned i=0;i<16&&Serial.available()&&!upload.active()&&!draining;++i){
  int command=Serial.read();
  if(command=='x'||command=='s'){stopAll();message("Sequenced stop requested\n");}
  else if(command=='g'||command=='v'||command=='d')message(start(command=='v',command=='d')?"Start accepted\n":"Start refused\n");
  else if(command=='c')message(requestShot()?"Camera diagnostic accepted\n":"Camera diagnostic refused\n");
  else if(command=='a')message(requestNotice()?"Setup notice accepted\n":"Setup notice refused\n");
  else if(command=='r'&&initialized){stopAll();message((peripheralsIdle()&&power.begin())?"Recovery accepted\n":"Recovery refused\n");}
  else if(command=='H')message("REHBER-V10-ROUTE/1 MAX=912\n");
  else if(command=='F'||command=='U'||command=='u'){
    if(pressed&&stopHigh&&peripheralsIdle()&&power.state()==NrfBoardState::Off){
      route.stop();persistent=command!='u';receipt=command=='F';upload.begin(millis());
      message(receipt?"READY-V10-FLASH1\n":persistent?"READY-V10-FLASH\n":"READY-V10-RAM\n");
    }else {draining=true;quietAt=millis();message("ERR hold READ, release STOP, stop GPS before upload\n");}
  }else if(command=='?'){
    NrfPosition pos;bool valid=gps.fix(millis(),pos);char s[200];
    snprintf(s,sizeof(s),"power=%u fault=%u gps=%u fix=%u route=%u waypoint=%u/%u shot=%u shotFault=%u camera=%u audio=%u resetPending=%u\n",unsigned(power.state()),unsigned(power.fault()),unsigned(gps.state()),valid,unsigned(route.state()),route.waypoint(),route.count(),unsigned(shot.state()),unsigned(shot.fault()),cameraAvailable,unsigned(voice.state()),resetGuard.pending());message(s);
  }
 }
 delay(1);
}
