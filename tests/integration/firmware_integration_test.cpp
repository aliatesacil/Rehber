#include <cassert>
#include <cstdio>
#include <fstream>
#include "../../firmware/nrf52/RehberBileklik/RehberBileklik.ino"
void run(uint32_t ms){uint32_t start=millis();while(uint32_t(millis()-start)<ms)loop();}
void readHold(){inputPins[D2]=LOW;run(3200);inputPins[D2]=HIGH;run(100);}
void packet(uint8_t op,uint8_t seq){uint8_t p[]={1,op,seq,0};p[3]=rehber::checksum(p,3);onWrite(0,nullptr,p,4);run(30);}
void pvt(uint32_t tow){
 std::vector<uint8_t> b(100);b[0]=0xb5;b[1]=0x62;b[2]=1;b[3]=7;b[4]=92;
 auto put=[&](size_t i,uint32_t v){for(int j=0;j<4;j++)b[i+j]=v>>(8*j);};
 put(6,tow);b[26]=3;b[27]=1;b[29]=8;put(30,290000000);put(34,410000000);put(46,4000);put(66,1000);
 uint8_t a=0,c=0;for(int i=2;i<98;i++){a+=b[i];c+=a;}b[98]=a;b[99]=c;Serial1.inject(b);run(30);
}
int main(){
 std::ifstream f("/tmp/rehber-test-route.bin",std::ios::binary);std::vector<uint8_t> blob((std::istreambuf_iterator<char>(f)),{});assert(blob.size()==39);
 InternalFS.files["/route.bin"]=blob;for(int& v:inputPins)v=HIGH;setup();
 assert(storage.route.count==3&&!gpsPowered&&!armed);
 readHold();assert(offline&&gpsPowered&&Serial1.enabled&&outputPins[D10]); // ADC / GPS power delay must not look like timer wrap
 assert(navigation.holding);run(1100); // GNSS configuration intentionally waits for power-up
 assert(Serial1.tx.size()>=27&&Serial1.tx[0]==0xb5&&Serial1.tx[1]==0x62&&Serial1.tx[7]==1);
 uint8_t ca=0,cb=0;for(size_t i=2;i<25;i++){ca+=Serial1.tx[i];cb+=ca;}assert(ca==Serial1.tx[25]&&cb==Serial1.tx[26]);
 pvt(1000);pvt(2000);assert(navigation.waypoint()==1&&!navigation.holding);
 Bluefruit.connectedFlag=true;onConnect(0);run(30);assert(offline);
 packet(rehber::STOP,0);assert(offline&&gpsPowered);
 packet(rehber::RIGHT,1);assert(offline&&events.last[6]==1);
 Bluefruit.connectedFlag=false;onDisconnect(0,0);run(8000);assert(offline&&gpsPowered&&navigation.holding);
 inputPins[D8]=LOW;run(100);assert(!offline&&!gpsPowered&&!outputPins[D0]&&!outputPins[D1]);inputPins[D8]=HIGH;run(100);
 readHold();assert(offline);Bluefruit.connectedFlag=true;onConnect(0);run(30);packet(rehber::STOP_ALL,2);assert(!offline&&!gpsPowered);
 readHold();assert(offline);mockUsb=true;run(1100);assert(!offline&&!gpsPowered&&!outputPins[D0]&&!outputPins[D1]);
 // Test actual RouteStorage transaction with mock flash; commit failure preserves old file.
 inputPins[D2]=LOW;run(100);InternalFS.failRename=true;
 std::string command="RBR-UPLOAD\n";Serial.inject(std::vector<uint8_t>(command.begin(),command.end()));run(40);
 auto replacement=blob;replacement[8]^=0x10;uint32_t crc=rehber::crc32(replacement.data(),replacement.size()-4);
 for(int i=0;i<4;i++)replacement[replacement.size()-4+i]=crc>>(8*i);
 std::vector<uint8_t> upload={uint8_t(replacement.size()),0};upload.insert(upload.end(),replacement.begin(),replacement.end());Serial.inject(upload);run(100);
 assert(InternalFS.files["/route.bin"]==blob);assert(std::string(Serial.tx.begin(),Serial.tx.end()).find("ERR flash commit")!=std::string::npos);
 InternalFS.failRename=false;Serial.tx.clear();Serial.inject(std::vector<uint8_t>(command.begin(),command.end()));run(40);Serial.inject(upload);run(100);
 assert(std::string(Serial.tx.begin(),Serial.tx.end()).find("OK\n")!=std::string::npos);
 assert(InternalFS.files["/route.bin"]==replacement&&replacement!=blob);
 Serial.inject(std::vector<uint8_t>(command.begin(),command.end()));run(40);Serial.inject({39,0,'R','B'});run(40);
 inputPins[D2]=HIGH;run(100);assert(InternalFS.files["/route.bin"]==replacement);
 assert(std::string(Serial.tx.begin(),Serial.tx.end()).find("ERR cancelled")!=std::string::npos);
 inputPins[D2]=HIGH;mockUsb=false;run(1100);readHold();assert(offline);run(181000);assert(!offline&&!gpsPowered);
 readHold();assert(offline);mockLow=true;run(1100);assert(!offline&&!gpsPowered);
 puts("PASS: actual sketch with mock I/O: GPS start/delay, fixes, BLE connect/disconnect, remote STOP isolation, STOP_ALL, physical STOP, USB, low battery, acquisition timeout, route commit/recovery");
}
