#include <Arduino.h>
#include <Adafruit_TinyUSB.h>
#include <bluefruit.h>
#include "Protocol.h"
#include "Gnss.h"
#include "RouteStorage.h"
#include "CameraSession.h"
#include "BoundedI2C.h"
BoundedI2C powerBus(D4,D5);
rehber::CameraSession cameraSession;
uint32_t lastCameraPoll=0;
// UUIDs are written little endian for Nordic. Android uses canonical strings.
const uint8_t SERVICE_UUID[]={0x00,0x10,0x9A,0x73,0x7B,0x2D,0xF5,0xA6,0xD0,0x4B,0x75,0x1E,0x00,0x00,0x7A,0xB8};
const uint8_t CMD_UUID[]={0x00,0x10,0x9A,0x73,0x7B,0x2D,0xF5,0xA6,0xD0,0x4B,0x75,0x1E,0x01,0x00,0x7A,0xB8};
const uint8_t EVT_UUID[]={0x00,0x10,0x9A,0x73,0x7B,0x2D,0xF5,0xA6,0xD0,0x4B,0x75,0x1E,0x02,0x00,0x7A,0xB8};
BLEService service(SERVICE_UUID);
BLECharacteristic command(CMD_UUID),events(EVT_UUID);
rehber::Controller controller;
RouteStorage storage;
rehber::UbxParser gnssParser;
rehber::Fix gnssFix;
rehber::OfflineNavigation navigation;
rehber::Haptics localHaptic;
bool offline=false,readConsumed=false,comboDone=false,gpsPowered=false,gnssSeen=false;
uint32_t gpsStarted=0,gpsConfigAt=0,lastTransport=0,lastGoodFix=0,lastWarning=0,arrivalAt=0,previousTow=0;
uint16_t batteryMv=0;
bool usbPresent=false,lowBattery=true,armed=false,combo=false,lossReported=false;
uint32_t comboSince=0,lastSample=0,lastStatus=0,connectedAt=0;
uint8_t eventSeq=0;
// Callbacks enqueue data; only loop owns the controller and motor GPIO.
volatile bool gotPacket=false,linkUp=false,linkDown=false;
uint8_t pending[4];
struct Button {
 explicit Button(uint8_t p):pin(p){}
 uint8_t pin; bool raw=false,down=false; uint32_t changed=0,pressed=0;
 bool update(uint32_t now) {
  bool v=digitalRead(pin)==LOW;
  if(v!=raw){raw=v;changed=now;}
  if(v!=down && uint32_t(now-changed)>=35){down=v;if(down)pressed=now;return true;}
  return false;
 }
} readButton{D2},stopButton{D8};
void publish(uint8_t event,uint8_t seq=0,uint8_t result=0) {
 uint8_t p[]={1,event,seq,uint8_t(batteryMv&255),uint8_t(batteryMv>>8),uint8_t((usbPresent?1:0)|(lowBattery?2:0)|(armed?4:0)|(gpsPowered?8:0)|((gpsPowered&&gnssFix.usable(millis())&&gnssSeen)?16:0)|(offline?32:0)|(storage.route.count?64:0)|((offline&&navigation.holding)?128:0)),result,0};
 p[7]=rehber::checksum(p,7); events.write(p,sizeof(p));
 if(Bluefruit.connected()) events.notify(p,sizeof(p));
}
void onWrite(uint16_t conn,BLECharacteristic*,uint8_t* data,uint16_t len){
 if(len!=4 || !rehber::valid(data,len))return;
 BLEConnection* c=Bluefruit.Connection(conn);if(!c || !c->secured())return;
 // Only one outstanding write is permitted by the Android client.
 noInterrupts();if(!gotPacket){memcpy(pending,data,4);gotPacket=true;}interrupts();
}
void onConnect(uint16_t){linkUp=true;}
void onDisconnect(uint16_t,uint8_t){linkDown=true;}
void samplePower(){
 uint8_t reg=2,data[2]={};
 bool measured=powerBus.transfer(0x36,&reg,1,data,2);
 batteryMv=measured?uint16_t((uint32_t(data[0])*256+data[1])*5/64):0;
 if(batteryMv<2500 || batteryMv>4500)batteryMv=0;
 analogReference(AR_INTERNAL_3_0);analogReadResolution(12);
 usbPresent=analogRead(D3)>1600 || TinyUSBDevice.mounted();
 if(batteryMv<3400)lowBattery=true;else if(batteryMv>3550)lowBattery=false;
}
void cancelCamera(){cameraSession.cancel();digitalWrite(D9,LOW);}
void tickCamera(uint32_t now){
 if(!cameraSession.active)return;
 if(usbPresent||lowBattery){cancelCamera();return;}
 if(uint32_t(now-lastCameraPoll)<100){return;}lastCameraPoll=now;
 uint8_t b[5]={};bool ok=powerBus.transfer(0x42,nullptr,0,b,5);
 uint8_t action=cameraSession.tick(now,ok?b:nullptr,ok?5:0);
 if(action==1){uint8_t cmd[4];cameraSession.command(cmd);if(powerBus.transfer(0x42,cmd,4,nullptr,0))cameraSession.sent=true;}
 if(action==2||action==3){digitalWrite(D9,LOW);publish(7,++eventSeq,cameraSession.error);if(action==3)localHaptic.start(rehber::WAIT_FIX,now);}
}
void setup(){
 pinMode(D0,OUTPUT);pinMode(D1,OUTPUT);digitalWrite(D0,LOW);digitalWrite(D1,LOW);
 pinMode(D2,INPUT_PULLUP);pinMode(D8,INPUT_PULLUP);pinMode(D3,INPUT);
 pinMode(PIN_CHARGING_CURRENT,INPUT); // XIAO BAT pads unused; external BQ24074 charges the battery
 digitalWrite(LED_RED,HIGH);digitalWrite(LED_GREEN,HIGH);digitalWrite(LED_BLUE,HIGH);
 pinMode(D10,OUTPUT);digitalWrite(D10,LOW);pinMode(D6,INPUT);pinMode(D7,INPUT);
 pinMode(D9,OUTPUT);digitalWrite(D9,LOW);powerBus.begin();
 // Keep MAX17048 voltage sampling active (disable automatic hibernate).
 const uint8_t gaugeActive[]={0x0a,0,0};powerBus.transfer(0x36,gaugeActive,3,nullptr,0);
 Serial.begin(115200);storage.begin();
 samplePower();
 Bluefruit.begin(1,0);Bluefruit.setName("Rehber v03");Bluefruit.setTxPower(0);
 Bluefruit.Security.setIOCaps(false,false,false); // bonded encrypted Just Works; no MITM claim
 Bluefruit.Periph.setConnectCallback(onConnect);Bluefruit.Periph.setDisconnectCallback(onDisconnect);
 Bluefruit.Periph.setConnIntervalMS(100,200);Bluefruit.Periph.setConnSlaveLatency(4);
 service.begin();command.setProperties(CHR_PROPS_WRITE);
 command.setPermission(SECMODE_NO_ACCESS,SECMODE_ENC_NO_MITM);command.setFixedLen(4);command.setWriteCallback(onWrite);command.begin();
 events.setProperties(CHR_PROPS_READ|CHR_PROPS_NOTIFY);events.setPermission(SECMODE_ENC_NO_MITM,SECMODE_NO_ACCESS);events.setFixedLen(8);events.begin();
 publish(rehber::STATUS);
 Bluefruit.Advertising.addFlags(BLE_GAP_ADV_FLAGS_LE_ONLY_GENERAL_DISC_MODE);
 Bluefruit.Advertising.addService(service);Bluefruit.ScanResponse.addName();
 Bluefruit.Advertising.restartOnDisconnect(true);Bluefruit.Advertising.setInterval(160,1600);Bluefruit.Advertising.setFastTimeout(30);Bluefruit.Advertising.start(0);
 // Hardware watchdog: reboot to motor-off state if scheduler stops running.
 NRF_WDT->CONFIG=1;NRF_WDT->CRV=8*32768;NRF_WDT->RREN=1;NRF_WDT->TASKS_START=1;
}
void gpsPower(bool on){
 if(on==gpsPowered)return;
 if(on){
  digitalWrite(D10,HIGH);delay(20);Serial1.begin(9600);
  gpsStarted=millis();gpsConfigAt=gpsStarted;lastGoodFix=gpsStarted;lastWarning=gpsStarted;
  lastTransport=0;gnssSeen=false;gnssFix=rehber::Fix{};gnssParser.reset();
 }else{
  Serial1.end();pinMode(D6,INPUT);pinMode(D7,INPUT); // no back-power through UART
  digitalWrite(D10,LOW);gnssFix.valid=false;gnssSeen=false;
 }
 gpsPowered=on;
}
void stopOffline(){offline=false;navigation.stop();localHaptic.stop();gpsPower(false);}
void stopEverything(){cancelCamera();armed=false;controller.haptic.stop();stopOffline();}
void configureGps(){
 // CFG-VALSET: RAM only; UBX on, NMEA off, NAV-PVT on UART1 every epoch.
 // Default rate: 1 Hz, default baud: 9600. No OTP/BBR writes.
 const uint8_t p[]={0x06,0x8a,19,0,0,1,0,0,
  0x01,0x00,0x74,0x10,1,0x02,0x00,0x74,0x10,0,0x07,0x00,0x91,0x20,1};
 uint8_t a=0,b=0;Serial1.write(0xb5);Serial1.write(0x62);
 for(uint8_t v:p){Serial1.write(v);a+=v;b+=a;}Serial1.write(a);Serial1.write(b);
}
void tickGps(uint32_t now){
 if(!offline)return;
 if(usbPresent || lowBattery){stopOffline();return;}
 if(uint32_t(now-gpsStarted)>=1000 && uint32_t(now-gpsConfigAt)>=1000 &&
     (!lastTransport || uint32_t(now-lastTransport)>5000)){
  configureGps();gpsConfigAt=now;
 }
 for(int budget=0;budget<192 && Serial1.available();budget++){
  rehber::Fix next;
  if(gnssParser.feed(Serial1.read(),now,next)){
   lastTransport=now;
   // Repeated/replayed epochs cannot refresh the age of a position.
   bool fresh=!gnssSeen || (next.tow!=previousTow && (next.tow+604800000-previousTow)%604800000<=10000);
   if(!fresh){
    if(!next.valid || next.tow!=previousTow){gnssFix.valid=false;navigation.invalidate();localHaptic.stop();previousTow=next.tow;}
    continue;
   }
   previousTow=next.tow;gnssSeen=true;gnssFix=next;
   if(next.usable(now))lastGoodFix=now;
   bool wasHolding=navigation.holding;
   uint8_t cue=navigation.update(next,now);
   if(cue){localHaptic.start(cue,now);if(navigation.arrived)arrivalAt=now;}
   else if(navigation.holding && !wasHolding){localHaptic.stop();lastWarning=now-15000;}
  }
 }
 bool wasHolding=navigation.holding;navigation.tick(now);
 if(navigation.holding&&!wasHolding){localHaptic.stop();lastWarning=now-15000;}
 if(navigation.arrived){if(uint32_t(now-arrivalAt)>2000)stopOffline();}
 else if(uint32_t(now-lastGoodFix)>180000){stopOffline();localHaptic.start(rehber::WAIT_FIX,now);}
 else if(navigation.holding && uint32_t(now-lastWarning)>=15000){localHaptic.start(rehber::WAIT_FIX,now);lastWarning=now;}
 localHaptic.tick(now);
}
void loop(){
 uint32_t now=millis();NRF_WDT->RR[0]=0x6E524635;
 if(linkDown){linkDown=false;armed=false;controller.disconnect();} // offline mode is independent
 if(linkUp){linkUp=false;armed=false;controller.connect(now);connectedAt=now;lossReported=false;}
 if(uint32_t(now-lastSample)>=1000){lastSample=now;samplePower();}
 bool readChange=readButton.update(now),stopChange=stopButton.update(now);
 if(readButton.down && stopButton.down){
  if(!combo){combo=true;comboSince=now;comboDone=false;}
  if(!comboDone && uint32_t(now-comboSince)>1500 && Bluefruit.connected() && !usbPresent && !lowBattery){
   cancelCamera();stopOffline();armed=true;comboDone=true;publish(rehber::STATUS,++eventSeq);
  }
 } else if(!readButton.down && !stopButton.down && combo){combo=false;readChange=false;stopChange=false;readConsumed=false;}
 if(stopChange && stopButton.down){stopEverything();publish(rehber::STOPPED,++eventSeq);}
 // READ alone for three seconds always selects autonomous GNSS mode, even with a phone connected.
 if(readButton.down && !stopButton.down && !combo && !readConsumed && uint32_t(now-readButton.pressed)>=3000 && !usbPresent){
  readConsumed=true;stopEverything();
  if(storage.route.count>=2 && !lowBattery){offline=true;navigation.start(storage.route);gpsPower(true);}
  if(!lowBattery)localHaptic.start(rehber::WAIT_FIX,now);
  publish(rehber::STATUS,++eventSeq);
 }
 if(readChange && !readButton.down && !combo){
  if(!readConsumed && !usbPresent){
   if(uint32_t(now-readButton.pressed)<1000){
    stopEverything();
    if(cameraSession.start(now,!lowBattery && batteryMv>=3650)){digitalWrite(D9,HIGH);lastCameraPoll=now;}
    else if(!lowBattery)localHaptic.start(rehber::WAIT_FIX,now);
   }else if(offline){if(!navigation.holding && navigation.lastCue)localHaptic.start(navigation.lastCue,now);}
   else publish(rehber::REPEAT,++eventSeq);
  }
  readConsumed=false;
 }
 storage.tick(now,usbPresent && readButton.down && !offline);
 controller.permitted=armed&&!cameraSession.active&&!offline&&!usbPresent&&!lowBattery;
 if(!controller.permitted)controller.haptic.stop();
 bool packet=false;uint8_t data[4];noInterrupts();if(gotPacket){memcpy(data,pending,4);gotPacket=false;packet=true;}interrupts();
 if(packet){
  bool ok=false;
  if(data[1]==rehber::STOP_ALL){stopEverything();ok=true;}
  else if(!offline || data[1]==rehber::HEARTBEAT || data[1]==rehber::STOP)ok=controller.accept(data,4,now);
  publish(rehber::ACK,data[2],ok?0:1);
 }
 controller.tick(now);
 if(controller.timedOut&&!lossReported){lossReported=true;armed=false;if(!offline)publish(rehber::LINK_LOST,++eventSeq);}
 if(!controller.timedOut)lossReported=false;
 now=millis(); // power-on / ADC setup may advance the clock during this loop
 tickGps(now);tickCamera(now);localHaptic.tick(now);
 if(usbPresent||lowBattery){stopEverything();}
 uint8_t mask=offline||!armed?localHaptic.mask:controller.haptic.mask;
 digitalWrite(D0,mask&1?HIGH:LOW);digitalWrite(D1,mask&2?HIGH:LOW);
 if(uint32_t(now-lastStatus)>=5000){lastStatus=now;publish(rehber::STATUS,++eventSeq);}
 delay(10);
}
