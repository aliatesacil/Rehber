#pragma once
#include <Adafruit_LittleFS.h>
#include <InternalFileSystem.h>
#include "Gnss.h"
// USB provisioning only. A verified temporary file atomically replaces the route.
class RouteStorage {
 uint8_t bytes[rehber::MAX_ROUTE_BYTES]{}; uint16_t used=0,expected=0;
 uint8_t phase=0,lengthBytes=0; char line[16]{};uint8_t lineSize=0;uint32_t touched=0;
 bool mounted=false;
 bool readFile(const char* path,rehber::Route& route){
  Adafruit_LittleFS_Namespace::File file(InternalFS);
  if(!file.open(path,Adafruit_LittleFS_Namespace::FILE_O_READ))return false;
  size_t n=file.size();if(n>sizeof(bytes)){file.close();return false;}
  bool ok=file.read(bytes,n)==int(n);file.close();return ok&&route.decode(bytes,n);
 }
 void fail(const char* why){Serial.print("ERR ");Serial.println(why);phase=0;used=expected=lengthBytes=lineSize=0;}
 public:
 rehber::Route route;
 void begin(){mounted=InternalFS.begin();if(mounted)readFile("/route.bin",route);}
 void tick(uint32_t now,bool authorized){
  if(phase && (!authorized || uint32_t(now-touched)>10000)){fail("cancelled");return;}
  for(int budget=0;budget<64 && Serial.available();budget++){
   uint8_t v=Serial.read();touched=now;
   if(!phase){
    if(v=='\n'){
     line[lineSize]=0;
     if(!strcmp(line,"RBR-UPLOAD")){
      if(!authorized || !mounted){fail("hold READ with USB connected");continue;}
      phase=1;used=expected=lengthBytes=0;Serial.println("READY");
     }
     lineSize=0;
    }else if(lineSize<sizeof(line)-1)line[lineSize++]=v;
    else lineSize=0;
   }else if(phase==1){
    expected|=uint16_t(v)<<(lengthBytes++*8);
    if(lengthBytes==2){if(expected<30 || expected>sizeof(bytes)){fail("size");return;}phase=2;}
   }else{
    bytes[used++]=v;
    if(used==expected){
     rehber::Route candidate;
     if(!candidate.decode(bytes,expected)){fail("route validation");return;}
     uint32_t digest=rehber::crc32(bytes,expected);
     InternalFS.remove("/route.tmp");
     Adafruit_LittleFS_Namespace::File file(InternalFS);
     if(!file.open("/route.tmp",Adafruit_LittleFS_Namespace::FILE_O_WRITE)){fail("flash open");return;}
     bool ok=file.write(bytes,expected)==expected;file.flush();file.close();
     if(!ok || !readFile("/route.tmp",candidate) || rehber::crc32(bytes,expected)!=digest){fail("flash verify");return;}
     if(!InternalFS.rename("/route.tmp","/route.bin")){fail("flash commit");return;}
     route=candidate;phase=0;used=expected=lengthBytes=lineSize=0;Serial.println("OK");return;
    }
   }
  }
 }
};
