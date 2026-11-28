#include <cassert>
#include <cstdio>
#include "../../firmware/nrf52/RehberBileklikV03/RehberBileklikV03.ino"
void run(uint32_t ms){uint32_t start=millis();while(uint32_t(millis()-start)<ms)loop();}
void shortRead(){inputPins[D2]=LOW;run(80);inputPins[D2]=HIGH;run(80);}
int main(){
 for(int& v:inputPins){v=HIGH;}setup();
 assert(lowBattery&&batteryMv==0&&!outputPins[D9]); // missing MAX17048 fails closed
 shortRead();assert(!cameraSession.active&&!outputPins[D9]);
 lowBattery=false;batteryMv=4000;lastSample=millis();
 shortRead();assert(cameraSession.active&&outputPins[D9]);
 uint32_t start=millis();inputPins[D8]=LOW;run(80);
 assert(!cameraSession.active&&!outputPins[D9]&&uint32_t(millis()-start)<100);
 assert(!outputPins[D0]&&!outputPins[D1]&&!gpsPowered);
 inputPins[D8]=HIGH;run(80);shortRead();assert(cameraSession.active);
 mockUsb=true;samplePower();run(10);assert(!cameraSession.active&&!outputPins[D9]);
 mockUsb=false;lowBattery=false;usbPresent=false;batteryMv=3600;lastSample=millis();
 shortRead();assert(!cameraSession.active); // may navigate at this voltage, but no LTE capture
 batteryMv=4000;shortRead();assert(cameraSession.active);stopEverything();assert(!outputPins[D9]);
 puts("PASS actual v0.3 sketch with mock I/O: missing gauge, READ, STOP <100 ms, USB shutdown, LTE voltage gate, stopEverything");
}
