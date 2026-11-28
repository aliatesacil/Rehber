#include <Arduino.h>
#include <esp_log.h>
#include <esp32-hal-uart.h>
#include <esp_psram.h>
#include "Esp32Bringup.h"
#include "BoardMemoryProfile.h"
#include "CameraCapture.h"
// Compile the other portable drivers with the real target headers as well.
#include "ModemPower.h"
#include "ModemLifecycle.h"
#include "GnssPower.h"
#include "Esp32Gnss.h"
#include "AudioSpeech.h"
#include "Esp32AudioI2s.h"
#include "AudioPreview.h"
#include "HelixSpeechDecoder.h"
#include "SpeechExample.h"
#include "Esp32OcrAudioStorage.h"
#include "OcrReplyExample.h"
#include "HapticCues.h"
#include "Esp32Haptic.h"
#include "RouteUpload.h"
#include "RouteStart.h"
#include "Esp32RouteStorage.h"
#include "Esp32ModemPower.h"
#include "Esp32ModemUart.h"
#include "CellularConfig.h"
#include "Esp32CellularSettings.h"
#include "CellularOcrUpload.h"
#include "ReadSession.h"
#include "ReadNoticeAudio.h"
#include <esp_random.h>

#if !ARDUINO_USB_CDC_ON_BOOT || ARDUINO_USB_MODE != 1
#error Use the checked target FQBN: hardware USB CDC, not UART0 console
#endif
using namespace rehber_v10;
BoardI2c bus(Wire);
BoardExpanderIo expanderIo(bus);
ControlExpander expander(expanderIo);
ExpanderAudioIo audioIo(expander);
Esp32AudioI2s audioI2s;
AudioSpeech speech(audioIo,audioI2s);
AudioPreview audioPreview(speech);
HelixSpeechDecoder mp3Decoder;
Mp3Speech mp3Speech(speech,mp3Decoder);
ReadVoice readVoice(mp3Speech,readNoticeClip);
Esp32OcrAudioStorage ocrAudioStorage;
OcrSpeechReply ocrReply(ocrAudioStorage,mp3Speech);
OcrReplyExample ocrExample(ocrReply,speechExampleMp3,sizeof(speechExampleMp3));
Esp32ModemPowerIo modemPowerIo(bus);
ModemPower modemPower(modemPowerIo);
Esp32ModemUart modemUart;
ModemLifecycle modem(modemPower,expander,modemUart);
ModemProbe modemProbe(modemUart);
ModemNetwork modemNetwork(modemUart);
CellularOcrUpload cellularOcr(modemUart,ocrReply);
bool cellularOcrRunning=false;
SessionUtcClock utcClock;
bool modemPowerReady=false;
ExpanderGnssIo gnssPowerIo(expander);
GnssPower gnssPower(gnssPowerIo);
Esp32GnssSerial gnssSerial;
GnssReceiver gnss(gnssPower,gnssSerial);
Esp32HapticIo hapticIo;
HapticCues haptic(hapticIo);
RouteGuidance guidance(haptic);
RouteUpload routeUpload;
Esp32RouteStorage routeStorageIo;
RouteStore routeStore(routeStorageIo);
StoreResult bootRouteResult=StoreResult::IoError;
CellularSettings cellularSettings;
Esp32CellularSettings settingsStorageIo;
CellularSettingsStore settingsStore(settingsStorageIo);
CellularSettingsUpload settingsUpload;
StoreResult bootSettingsResult=StoreResult::IoError;
bool uploadPersistent=false,uploadReceipt=false;
CameraCapture capture;
CaptureCameraSignals signals(capture);
ExpanderCameraIo cameraIo(expander,signals);
CameraPower camera(cameraIo);
bool enabled=false,identityPending=false;
bool capturePending=false,captureStarted=false;
uint32_t cameraRequestedAt=0;
bool stopWasPressed=false,uploadDraining=false;
uint32_t stopReleasedAt=0,uploadQuietAt=0;

// Never waits for a USB host while sequencing rails. Protocol replies are queued whole and drained as the USB CDC buffer frees up. Never blocks the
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
bool audioActive(){return audioPreview.active() || ocrReply.active() || readVoice.busy();}
bool modemActive(){return modem.state()!=ModemState::Off && modem.state()!=ModemState::Fault;}
void abortModem(){utcClock.clear();cellularOcr.cancel();modemNetwork.cancel();modemProbe.cancel();if(modemActive())modem.abort();}
bool readConfigurationReady(){
  return cellularSettings.ready();
}
// Used by both the physical READ workflow and the explicit service command.
bool startCellularOcr(){
  const OcrEndpoint endpoint=cellularSettings.endpoint();
  int64_t utc=0;if(!utcClock.estimate(millis(),utc))return false;
  if(audioActive() || cellularOcr.active() || !expander.ready() || capture.busy() ||
     capture.result()!=CaptureResult::Ok || camera.state()!=CameraPowerState::Off ||
     !modem.atProbeAllowed() || !CellularOcrUpload::configured(endpoint) || !modemNetwork.takeDataContext(millis()))return false;
  uint8_t random[16];esp_fill_random(random,sizeof(random));char requestId[33];
  constexpr char hex[]="0123456789abcdef";
  for(unsigned i=0;i<16;++i){requestId[2*i]=hex[random[i]>>4];requestId[2*i+1]=hex[random[i]&15];}requestId[32]=0;
  modemProbe.cancel();
  cellularOcrRunning=cellularOcr.begin(endpoint,requestId,capture.jpeg(),capture.bytes(),millis(),true,utcClock);
  if(!cellularOcrRunning){capture.release();abortModem();}
  return cellularOcrRunning;
}
class BoardReadSession final:public ReadSessionIo {
 public:
  bool canBegin()const override{
    return !audioActive() && !modemActive() && !cellularOcrRunning && !capture.busy() &&
      !capturePending && !identityPending && !gnss.active() && !guidance.active() &&
      !routeUpload.active() && !settingsUpload.active() && !uploadDraining && expander.ready() && modemPowerReady && modemPowerIo.ready() &&
      (camera.state()==CameraPowerState::Off || camera.state()==CameraPowerState::Fault) &&
      readConfigurationReady();
  }
  bool startClock(uint32_t now)override{
    clockCached_=utcClock.reusable(now);
    if(clockCached_)return true;
    utcClock.clear();return gnss.begin(now);
  }
  ReadStep clockProgress(uint32_t now)override{
    if(clockCached_){int64_t utc=0;return utcClock.estimate(now,utc)?ReadStep::Ready:ReadStep::Failed;}
    if(!gnss.active() || gnss.fault()!=GnssReceiverFault::None)return ReadStep::Failed;
    GnssUtcSample utc;
    if(!gnss.utc(now,utc))return ReadStep::Waiting;
    const bool accepted=utcClock.capture(utc,now);gnss.stop();
    return accepted?ReadStep::Ready:ReadStep::Failed;
  }
  bool startAimPrompt(uint32_t now)override{return readVoice.request(ReadNotice::AimReady,now);}
  ReadStep aimPromptProgress()const override{
    if(readVoice.notice()!=ReadNotice::AimReady)return ReadStep::Failed;
    if(readVoice.state()==ReadVoiceState::Done)return ReadStep::Ready;
    return readVoice.busy()?ReadStep::Waiting:ReadStep::Failed;
  }
  bool captureClockReady(uint32_t now)const override{return utcClock.reusable(now);}
  bool startCapture(uint32_t now)override{
    capture.release();captureStarted=false;identityPending=false;
    if(!camera.begin(now))return false;
    cameraRequestedAt=now;capturePending=true;return true;
  }
  ReadStep captureProgress()const override{
    if(camera.state()==CameraPowerState::Fault)return ReadStep::Failed;
    if(capturePending || capture.busy() || captureStarted)return ReadStep::Waiting;
    if(capture.result()!=CaptureResult::Ok)return ReadStep::Failed;
    return camera.state()==CameraPowerState::Off?ReadStep::Ready:ReadStep::Waiting;
  }
  bool startModem(uint32_t now)override{modemProbe.cancel();modemNetwork.cancel();return modem.begin(now);}
  ReadStep modemProgress()const override{
    if(modem.state()==ModemState::Fault || modem.state()==ModemState::Off)return ReadStep::Failed;
    return modem.atProbeAllowed()?ReadStep::Ready:ReadStep::Waiting;
  }
  bool startProbe(uint32_t now)override{return modemProbe.begin(now,modem.atProbeAllowed());}
  ReadStep probeProgress()const override{
    if(modemProbe.state()==ProbeState::Fault || !modem.atProbeAllowed())return ReadStep::Failed;
    return modemProbe.state()==ProbeState::Responded?ReadStep::Ready:ReadStep::Waiting;
  }
  bool startNetwork(uint32_t now)override{return modemNetwork.begin(now,modem.atProbeAllowed());}
  ReadStep requestData(uint32_t now)override{
    if(modemNetwork.state()==NetworkState::Fault || !modem.atProbeAllowed())return ReadStep::Failed;
    return modemNetwork.requestData(cellularSettings.apn,now)?ReadStep::Ready:ReadStep::Waiting;
  }
  ReadStep startUpload(uint32_t now)override{
    int64_t utc=0;if(!utcClock.estimate(now,utc))return ReadStep::Failed;
    if(modemNetwork.state()==NetworkState::Fault || !modem.atProbeAllowed())return ReadStep::Failed;
    if(!modemNetwork.dataContextReady(now))return ReadStep::Waiting;
    if(startCellularOcr())return ReadStep::Ready;
    return modemNetwork.active()?ReadStep::Waiting:ReadStep::Failed;
  }
  ReadStep exchangeProgress()const override{
    if(cellularOcr.state()==UploadState::Fault ||
       (cellularOcr.state()==UploadState::Done && ocrReply.state()==OcrReplyState::Fault) || modem.state()==ModemState::Fault || !expander.ready())return ReadStep::Failed;
    return cellularOcr.state()==UploadState::Done && !cellularOcrRunning &&
      ocrReply.state()==OcrReplyState::Done && modem.state()==ModemState::Off?ReadStep::Ready:ReadStep::Waiting;
  }
  void cancel(uint32_t now)override{
    gnss.stop();utcClock.clear();
    readVoice.stop();audioPreview.stop();ocrReply.stop();abortModem();haptic.stop();identityPending=capturePending=false;capture.cancel();
    if(!capture.busy()){captureStarted=false;capture.release();camera.stop(now);}
  }
  bool cleanupDone(uint32_t now)override{
    if(capture.busy())return false;
    captureStarted=capturePending=false;capture.release();camera.stop(now);
    // A pending failure notice waits for this cleanup; it must not keep the
    // session busy itself. Only actual playback owns the shared audio path.
    return (camera.state()==CameraPowerState::Off || camera.state()==CameraPowerState::Fault) && !modemActive() &&
      !audioPreview.active() && !ocrReply.active() && !readVoice.speaking();
  }
 private:
  bool clockCached_=false;
};
BoardReadSession readIo;
ReadSession readSession(readIo);
ReadControl readControl(readSession);
ReadFault reportedReadFault=ReadFault::None;
void readFeedback(HapticCue cue){haptic.begin(millis());haptic.request(cue,millis());}
bool routeResourcesReady(bool reuseReceiver=false){
  return enabled && expander.ready() && !readSession.active() && !audioActive() &&
    !modemActive() && !cellularOcrRunning && !capture.busy() && !capturePending &&
    !identityPending && !routeUpload.active() && !settingsUpload.active() && !uploadDraining &&
    !guidance.active() && (reuseReceiver||!gnss.active()) &&
    (camera.state()==CameraPowerState::Off || camera.state()==CameraPowerState::Fault);
}
int discardSdkLog(const char *,va_list){return 0;}
void setup() {
  // UART0 belongs to the modem; suppress SDK/Arduino diagnostic output there.
  uartSetDebug(nullptr);esp_log_set_vprintf(discardSdkLog);
  const bool gpioOk=safeBoardOutputs();
  Serial.begin(115200);
  Serial.setTxTimeoutMs(0);
  const bool memoryOk=memory_profile::matches(ESP.getFlashChipSize(),
                                             psramFound(),esp_psram_get_size());
  enabled=gpioOk && memoryOk && bus.begin() && capture.beginWorker();
  if (enabled) {
    modemPowerReady=modemPowerIo.begin();
    if(routeStorageIo.begin())bootRouteResult=routeStore.restore(guidance);
    if(settingsStorageIo.begin())bootSettingsResult=settingsStore.restore(cellularSettings);
    // A deliberate clear, corrupt record or I/O failure must never fall back to
    // compiled credentials. Defaults are only for a genuinely missing record.
    if(bootSettingsResult==StoreResult::Missing && !strcmp(ocrCaFile,ModemCaStore::filename))
      cellularSettings.defaults(cellularApn,ocrHost,ocrToken,ocrCaPem);
    expander.begin(millis());
  }
}
void loop() {
  drainSerial();
  if (!enabled) { message("Board init failed; outputs held off.\n");delay(1000);return; }
  const uint32_t now=millis();
  utcClock.expire(now);
  const bool stopPressed=gpio_get_level(static_cast<gpio_num_t>(pins::BUTTON_STOP))==0;
  const bool serviceModifier=Serial.available()>0 || routeUpload.active() || settingsUpload.active() || uploadDraining;
  const bool readPressed=gpio_get_level(static_cast<gpio_num_t>(pins::BUTTON_READ))==0;
  if(stopPressed)stopReleasedAt=now;
  const bool stopInhibit=stopPressed || uint32_t(now-stopReleasedAt)<20;
  if(stopPressed && !stopWasPressed){
    readSession.cancel(millis());
    readVoice.stop();audioPreview.stop();ocrReply.stop();
    abortModem();guidance.stop();gnss.stop();identityPending=false;capture.cancel();
    if(!capture.busy()){capturePending=false;camera.stop(millis());}
    if(routeUpload.active()){routeUpload.cancel();uploadDraining=true;uploadQuietAt=now;}
    if(settingsUpload.active()){settingsUpload.cancel();uploadDraining=true;uploadQuietAt=now;}
    message("Physical STOP: modem aborted, guidance/GNSS off; camera stopping.\n");
  }
  stopWasPressed=stopPressed;
  // Camera owns its register audit while active. Avoid an extra expander bus
  // audit between the service timestamp and camera state transition.
  if (expander.state()==ExpanderState::ResetWait || expander.state()==ExpanderState::ReleaseWait)
    expander.poll(millis());
  modem.poll(millis());
  modemNetwork.poll(millis(),modem.atProbeAllowed());
  if(modemNetwork.state()==NetworkState::Fault && modem.atProbeAllowed())modem.shutdown(millis());
  modemProbe.poll(millis(),modem.atProbeAllowed());
  if(modemProbe.state()==ProbeState::Fault && modemActive())modem.abort();
  cellularOcr.poll(millis(),!stopInhibit && modem.atProbeAllowed() && expander.ready());
  if(cellularOcrRunning && !cellularOcr.borrowsImage())capture.release();
  if(cellularOcrRunning && !cellularOcr.active()){
    cellularOcrRunning=false;
    if(cellularOcr.state()==UploadState::Done){
      if(!modem.shutdown(millis()))modem.abort();
      message("OCR response received; socket closed, speech requested. Physical TLS/OCR still requires validation.\n");
    }else{abortModem();message("Cellular OCR failed/cancelled; image released, modem aborted.\n");}
  }
  gnss.poll(millis());
  GnssUtcSample freshUtc;
  if(gnss.utc(millis(),freshUtc))utcClock.capture(freshUtc,millis());
  camera.poll(millis());
  audioPreview.poll(millis(),stopInhibit || !expander.ready());
  ocrReply.poll(millis(),stopInhibit || !expander.ready());
  ocrExample.poll(millis());
  // Either domain can physically reset the shared expander on an I2C fault.
  if (!expander.ready() && gnss.active()) gnss.stop();
  GnssFix navigationFix;
  const bool navigationFixReady=gnss.fix(millis(),navigationFix);
  const bool navigating=guidance.active();
  guidance.poll(navigationFixReady?&navigationFix:nullptr,millis(),stopInhibit||!expander.ready());
  if(navigating && (guidance.state()==GuidanceState::Arrived || guidance.state()==GuidanceState::Fault))gnss.stop();
  if(capturePending && !captureStarted && camera.interfaceReady()){
    captureStarted=capture.request();
    if(!captureStarted){capturePending=false;camera.stop(millis());message("Capture worker unavailable.\n");}
  }
  if(captureStarted && capture.phase()==CapturePhase::Done){
    char line[100];snprintf(line,sizeof(line),"Capture result=%u JPEG=%u bytes; camera closing.\n",
      unsigned(capture.result()),unsigned(capture.bytes()));
    capturePending=captureStarted=false;camera.stop(millis());message(line);
  }
  if(capturePending && (camera.state()==CameraPowerState::Fault || uint32_t(millis()-cameraRequestedAt)>8000)){
    capture.cancel();capturePending=false;camera.stop(millis());message("Capture failed/timed out; cancelling worker.\n");
  }
  if (identityPending && camera.interfaceReady()) {
    CameraIdentity id;
    const bool read=readCameraIdentity(bus,id);
    char line[100];
    if (read && CameraBoardProfile::ov3660) snprintf(line,sizeof(line),"Camera PID=%02X%02X; %s\n",
      id.productHigh,id.revision,id.productHigh==0x36&&id.revision==0x60?"OV3660":"unexpected identity");
    else if (read) snprintf(line,sizeof(line),"Camera PID=%02X REV=%02X MAKER=%02X%02X; %s\n",
      id.productHigh,id.revision,id.makerHigh,id.makerLow,
      id.productHigh==0x26&&id.makerHigh==0x7f&&id.makerLow==0xa2?"OV2640 family":"unexpected identity");
    else snprintf(line,sizeof(line),"Camera SCCB read failed.\n");
    identityPending=false;
    camera.stop(millis()); // identity probe never leaves camera running
    message(line);
  }
  if (identityPending && (camera.state()==CameraPowerState::Fault || uint32_t(millis()-cameraRequestedAt)>3000)) {
    identityPending=false;camera.stop(millis());message("Camera request failed/timed out.\n");
  }
  readSession.poll(millis(),stopInhibit || !expander.ready());
  if(readSession.fault()!=ReadFault::None && readSession.fault()!=reportedReadFault){
    reportedReadFault=readSession.fault();
    if(!stopInhibit && reportedReadFault!=ReadFault::Cancelled){
      readFeedback(HapticCue::ReadFailed);
      readVoice.request(readFailureNotice(reportedReadFault,readSession.failedAt(),cellularOcr.fault()),millis());
    }
  }
  if(!guidance.active())haptic.poll(millis());
  const bool noticeResourcesIdle=(!readSession.active() || readSession.allowsPromptAudio()) && !modemActive() && !cellularOcrRunning &&
    !capture.busy() && !capturePending && !identityPending && !gnss.active() && !guidance.active() &&
    !routeUpload.active() && !settingsUpload.active() && !uploadDraining && !audioPreview.active() && !ocrReply.active() &&
    (camera.state()==CameraPowerState::Off || camera.state()==CameraPowerState::Fault) &&
    (haptic.state()==HapticState::Idle || haptic.state()==HapticState::Off);
  readVoice.poll(millis(),noticeResourcesIdle,stopInhibit || !expander.ready());
  const ReadAction readAction=readControl.poll(millis(),readPressed,stopInhibit || !enabled || !expander.ready(),serviceModifier,readVoice.busy(),routeResourcesReady());
  if(readAction==ReadAction::NavigationRequested){
    const bool started=startStoredRoute(guidance,gnss,millis(),!stopInhibit&&routeResourcesReady());
    if(!started)readFeedback(HapticCue::ReadFailed);
    message(started?"Physical READ hold: route started; waiting for qualified fix/heading.\n":"Physical route start refused: no route or GNSS unavailable.\n");
  }else if(readAction==ReadAction::CaptureConfirmed || readAction==ReadAction::CaptureRefused){
    message(readAction==ReadAction::CaptureConfirmed?"READ: fresh press accepted; capturing now.\n":"READ: capture confirmation refused; no automatic retry.\n");
  }else if(readAction==ReadAction::Started || readAction==ReadAction::Refused){
    reportedReadFault=ReadFault::None;
    const bool accepted=readAction==ReadAction::Started;
    // Never replace active navigation cues with an OCR rejection signal.
    if(accepted)readFeedback(HapticCue::ReadAccepted);
    else {
      reportedReadFault=readSession.fault();
      // A refusal during another task must not become a stale spoken notice
      // later. Navigation/audio ownership is preserved; no queued retry.
      if(!guidance.active())readFeedback(HapticCue::ReadFailed);
      if(!guidance.active() && !gnss.active() && !modemActive() && !capture.busy() &&
         !capturePending && !identityPending && !audioActive() && !routeUpload.active() && !settingsUpload.active() && !uploadDraining)
        readVoice.request(!readConfigurationReady()?ReadNotice::Setup:
          readFailureNotice(reportedReadFault,readSession.failedAt(),cellularOcr.fault()),millis());
    }
    message(accepted?"READ: preparing clock; spoken aim prompt and another press required before capture.\n":"READ refused: configuration/resources unavailable.\n");
  }
  if(settingsUpload.active()){
    if(!readPressed || stopInhibit || settingsUpload.expired(millis())){
      settingsUpload.cancel();uploadDraining=true;uploadQuietAt=millis();message("ERR config upload cancelled\n");
    }else for(unsigned budget=0;budget<64 && Serial.available() && settingsUpload.active();++budget){
      const int result=settingsUpload.feed(uint8_t(Serial.read()),millis(),settingsStore,cellularSettings);
      if(result){
        uploadDraining=true;uploadQuietAt=millis();
        if(result>0){char receipt[40];snprintf(receipt,sizeof(receipt),"OK-V10-CONFIG1 %08lX\n",static_cast<unsigned long>(settingsUpload.receipt()));message(receipt);}
        else message("ERR config validation/storage\n");
      }
    }
  }else if(routeUpload.active()){
    if(!readPressed || stopInhibit || routeUpload.expired(millis())){
      routeUpload.cancel();uploadDraining=true;uploadQuietAt=millis();message("ERR route upload cancelled\n");
    }else for(unsigned budget=0;budget<64 && Serial.available() && routeUpload.active();++budget){
      const int result=routeUpload.feed(uint8_t(Serial.read()),millis(),guidance,uploadPersistent?&routeStore:nullptr);
      if(result){
        uploadDraining=true;uploadQuietAt=millis();
        if(result>0&&uploadReceipt){char receipt[40];snprintf(receipt,sizeof(receipt),"OK-V10-FLASH1 %08lX\n",static_cast<unsigned long>(routeUpload.receipt()));message(receipt);}
        else message(result>0?(uploadPersistent?"OK-V10-FLASH\n":"OK-V10-RAM\n"):"ERR route validation/storage\n");
      }
    }
  }else if(uploadDraining){
    for(unsigned budget=0;budget<128 && Serial.available();++budget){Serial.read();uploadQuietAt=millis();}
    if(!readPressed && !Serial.available() && uint32_t(millis()-uploadQuietAt)>=1000)uploadDraining=false;
  }else if (Serial.available()) {
    const int command=Serial.read();
    if(readSession.active() && command!='s' && command!='q' && command!='?' && command!='r'){
      message("READ sequence owns peripherals; STOP/s/q cancel.\n");
    } else if ((command=='c' || command=='p') && !stopInhibit && !audioActive() && !modemActive() && expander.ready() && !capture.busy()) {
      const uint32_t requested=millis();
      if (camera.begin(requested)) {
        capture.release();cameraRequestedAt=requested;
        identityPending=command=='c';capturePending=command=='p';
        message(identityPending?"Camera identity probe started.\n":"JPEG capture started.\n");
      } else message("Camera busy.\n");
    } else if (command=='s') {
      readSession.cancel(millis());
      readVoice.stop();audioPreview.stop();ocrReply.stop();
      abortModem();
      guidance.stop();
      gnss.stop();
      identityPending=false;capture.cancel();
      if(!capture.busy()){capturePending=false;capture.release();camera.stop(millis());}
      message("Modem aborted, GNSS stopped; camera stop requested.\n");
    } else if (command=='g') {
      message(!stopInhibit && !audioActive() && !modemActive() && expander.ready() && gnss.begin(millis())?"GNSS acquisition started.\n":"GNSS start refused/failed.\n");
    } else if (command=='x') {
      guidance.stop();
      gnss.stop();message("GNSS stopped.\n");
    } else if(command=='K'){
      message("REHBER-V10-CONFIG/1 MAX=4366\n");
    } else if(command=='P'){
      if(readPressed && !stopInhibit && routeResourcesReady() && settingsUpload.begin(millis())){
        message("READY-V10-CONFIG1\n");
      }else{
        uploadDraining=true;uploadQuietAt=millis();
        message("ERR hold READ, release STOP, stop all peripherals before config\n");
      }
    } else if(command=='H'){
      message("REHBER-V10-ROUTE/1 MAX=912\n");
    } else if(command=='u' || command=='U' || command=='F'){
      if(!stopInhibit && !audioActive() && !modemActive() && readPressed && !capture.busy() &&
          (camera.state()==CameraPowerState::Off || camera.state()==CameraPowerState::Fault)){
        guidance.stop();gnss.stop();uploadPersistent=command!='u';uploadReceipt=command=='F';routeUpload.begin(millis());
        message(uploadReceipt?"READY-V10-FLASH1\n":uploadPersistent?"READY-V10-FLASH\n":"READY-V10-RAM\n");
      }else message("ERR hold READ, release STOP, stop camera/modem before upload\n");
    } else if(command=='v'){
      message(startStoredRoute(guidance,gnss,millis(),!stopInhibit&&routeResourcesReady(true),true)?
        "Route session started; waiting for fix and motion heading.\n":"No loaded route or resources/STOP inhibit start.\n");
    } else if(command=='m'){
      if(!stopInhibit && !audioActive() && !modemActive() && modemPowerReady && modemPowerIo.ready() && expander.ready() &&
          !capture.busy() && !gnss.active() && !guidance.active() &&
          (camera.state()==CameraPowerState::Off || camera.state()==CameraPowerState::Fault)){
        modemNetwork.cancel();modemProbe.cancel();message(modem.begin(millis())?"Modem power/key sequence started.\n":"Modem start refused.\n");
      }else message("Stop camera/GNSS/route; modem ADC/init or STOP inhibits start.\n");
    } else if(command=='t' || command=='w'){
      if(!stopInhibit && !audioActive() && readPressed && !modemActive() && expander.ready() &&
         !capture.busy() && !gnss.active() && !guidance.active() &&
         (camera.state()==CameraPowerState::Off || camera.state()==CameraPowerState::Fault)){
        if(command=='t')message(audioPreview.start(millis())?"200 ms audio tone started.\n":"Audio start failed/busy.\n");
        else message(ocrExample.start(millis())?"Local HTTP/MP3 example requested; not live TLS/OCR.\n":"OCR example refused.\n");
      }else message("Hold READ, release STOP, stop camera/GNSS/modem before audio preview.\n");
    } else if(command=='o'){
      const bool started=!stopInhibit && readPressed && startCellularOcr();
      message(started?"Cellular OCR requested; verifying TLS before upload.\n":"OCR refused: hold READ, configure, capture JPEG, prepare fresh UTC and idle PDP.\n");
    } else if(command=='a'){
      message(!stopInhibit && !cellularOcr.active() && !modemNetwork.active() && modemProbe.begin(millis(),modem.atProbeAllowed())?"AT probe started.\n":"AT probe refused/failed.\n");
    } else if(command=='j'){
      message(!stopInhibit && !cellularOcr.active() && modemProbe.state()==ProbeState::Responded && modemNetwork.begin(millis(),modem.atProbeAllowed())?
        "SIM/EPS checks started; no PDP/internet claim.\n":"Network checks refused; complete AT probe first.\n");
    } else if(command=='b'){
      message(!stopInhibit && !cellularOcr.active() && modem.atProbeAllowed() && modemNetwork.requestData(cellularSettings.apn,millis())?
        "IPv4 PDP requested; APN is saved in modem; no internet/TLS proof.\n":"PDP refused: set APN, verify fresh registration, wait for idle query.\n");
    } else if(command=='q'){
      readVoice.stop();
      if(readSession.active()){readSession.cancel(millis());message("READ sequence cancelled.\n");}
      else if(cellularOcr.active()){abortModem();message("OCR cancelled; modem aborted to exit binary transfer.\n");}
      else {modemNetwork.cancel();modemProbe.cancel();message(modem.shutdown(millis())?"Modem normal shutdown requested.\n":"Modem not ready for normal shutdown; s aborts.\n");}
    } else if(command=='z'){
      uint16_t sys=0,pre=0,post=0;
      if(modemPowerIo.railMillivolts(Rail::System,sys)&&modemPowerIo.railMillivolts(Rail::BeforeSwitch,pre)&&modemPowerIo.railMillivolts(Rail::Modem,post)){
        char line[100];snprintf(line,sizeof(line),"ADC nominal-divider mV SYS=%u PRE=%u LTE=%u; hardware calibration unverified.\n",sys,pre,post);message(line);
      }else message("ADC unavailable; no old values returned.\n");
    } else if (command=='n') {
      GnssFix fix;
      if(gnss.fix(millis(),fix)) {
        char line[200];snprintf(line,sizeof(line),"GNSS latE7=%ld lonE7=%ld hAcc=%lu mm SV=%u age=%lu ms speed=%ld mm/s courseE5=%ld courseAccE5=%lu\n",
          long(fix.latitudeE7),long(fix.longitudeE7),static_cast<unsigned long>(fix.horizontalAccuracyMm),
          unsigned(fix.satellites),static_cast<unsigned long>(uint32_t(millis()-fix.receivedAtMs)),
          long(fix.speedMmS),long(fix.courseE5),static_cast<unsigned long>(fix.courseAccuracyE5));
        message(line);
      }else message("GNSS has no fresh qualified position.\n");
      GnssUtcSample utc;
      if(gnss.utc(millis(),utc)){
        char line[180];snprintf(line,sizeof(line),"GNSS UTC epochMs=%lld estimate=%lu ns age=%lu ms receiverAuthFlag=%u; RTC verified separately during OCR.\n",
          static_cast<long long>(utc.epochMs),static_cast<unsigned long>(utc.accuracyNs),
          static_cast<unsigned long>(uint32_t(millis()-utc.receivedAtMs)),unsigned(utc.receiverReportsAuthenticated));message(line);
      }else message("GNSS has no fresh qualified UTC sample.\n");
    } else if (command=='r') {
      readSession.cancel(millis());
      readVoice.stop();audioPreview.stop();ocrReply.stop();
      abortModem();
      guidance.stop();
      gnss.stop();
      identityPending=false;
      if (!capture.busy() && (camera.state()==CameraPowerState::Off || camera.state()==CameraPowerState::Fault)) {
        const bool clockOff=signals.quiesce();
        const bool gpioOk=safeBoardOutputs();
        enabled=clockOff&&gpioOk;
        if (enabled) expander.begin(millis());
        message(enabled?"Shared expander reset requested.\n":"GPIO/clock shutdown failed.\n");
      } else {
        capture.cancel();camera.stop(millis());message("Camera stopping; retry r after worker and power Off.\n");
      }
    } else if (command=='?') {
      char line[200];snprintf(line,sizeof(line),"exp=%u cam=%u gps=%u gpsFault=%u nav=%u point=%u/%u bootStore=%u; c probe,p JPEG,g GPS,n fix,u RAM,U flash,v route,x GPS off,s stop,r reset.\n",
        unsigned(expander.state()),unsigned(camera.state()),unsigned(gnss.active()),unsigned(gnss.fault()),unsigned(guidance.state()),unsigned(guidance.waypoint()),unsigned(guidance.count()),unsigned(bootRouteResult));message(line);
      snprintf(line,sizeof(line),"modem=%u fault=%u supply=%u powerFault=%u AT=%u ADC=%u; m modem,a AT,q normal off,z rails,s abort.\n",
        unsigned(modem.state()),unsigned(modem.fault()),unsigned(modemPower.state()),unsigned(modem.supplyFault()),unsigned(modemProbe.state()),unsigned(modemPowerIo.ready()));message(line);
      snprintf(line,sizeof(line),"network=%u fault=%u EPS=%u freshRegistered=%u; j SIM/EPS checks; b PDP; READ+o configured OCR upload.\n",
        unsigned(modemNetwork.state()),unsigned(modemNetwork.fault()),unsigned(modemNetwork.registrationCode()),unsigned(modemNetwork.registered(millis())));message(line);
      snprintf(line,sizeof(line),"PDP=%u freshContext=%u IPv4=%s; context is not internet reachability.\n",
        unsigned(modemNetwork.pdpState()),unsigned(modemNetwork.dataContextReady(millis())),modemNetwork.ipAddress());message(line);
      snprintf(line,sizeof(line),"audio=%u fault=%u I2Shealthy=%u preview=%u; READ+t test tone; s/STOP mute.\n",
        unsigned(speech.state()),unsigned(speech.fault()),unsigned(audioI2s.healthy()),unsigned(audioPreview.active()));message(line);
      snprintf(line,sizeof(line),"MP3=%u fault=%u; READ+w stored speech example; READ+o configured cellular OCR.\n",
        unsigned(mp3Speech.state()),unsigned(mp3Speech.fault()));message(line);
      snprintf(line,sizeof(line),"OCR reply=%u fault=%u response_fault=%u\n",
        unsigned(ocrReply.state()),unsigned(ocrReply.fault()),unsigned(ocrReply.responseFault()));message(line);
      snprintf(line,sizeof(line),"READ session=%u fault=%u failedAt=%u voice=%u notice=%u; STOP cancels.\n",unsigned(readSession.state()),unsigned(readSession.fault()),unsigned(readSession.failedAt()),unsigned(readVoice.state()),unsigned(readVoice.notice()));message(line);
      snprintf(line,sizeof(line),"OCR upload=%u fault=%u RTCverified=%u CAverified=%u; commissioning path; no physical network validation.\n",unsigned(cellularOcr.state()),unsigned(cellularOcr.fault()),unsigned(cellularOcr.clockVerified()),unsigned(cellularOcr.caVerified()));message(line);
    }
  }
  delay(1);
}
