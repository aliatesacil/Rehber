#include "../../firmware/stm32u575/RehberU575UsbCdc/UsbRouteService.h"
#include "../../firmware/stm32u575/RehberU575UsbCdc/FlashRouteJournal.h"
#include <cassert>
#include <iostream>
#include <sstream>
#include <string>
#include "u575_flash_fixture.h"
using namespace rehber_v11;
struct Motor:rehber_v10::HapticIo {void allOff()override{}bool drive(rehber_v10::HapticSide)override{return true;}};
struct Peer:UsbRouteIo {
 FlashModel flash;FlashRouteJournal journal{flash};rehber_v10::RouteStore store{journal};Motor motor;
 rehber_v10::HapticCues haptic{motor};rehber_v10::RouteGuidance route{haptic};
 std::string rx,tx;bool readHeld=true,stopHeld=false;uint32_t generation=1;unsigned saves=0;
 bool ready()const override{return true;}uint32_t epoch()const override{return generation;}
 bool overflow()const override{return false;}bool serviceReady()const override{return true;}
 int read(uint8_t*p,size_t)override{if(rx.empty())return 0;*p=uint8_t(rx[0]);rx.erase(0,1);return 1;}
 int write(const uint8_t*p,size_t n)override{tx.append(reinterpret_cast<const char*>(p),n);return int(n);}
 bool save(const uint8_t*p,size_t n)override{++saves;return store.save(p,n)&&route.load(p,n);}
};
int main(){const auto reference=storedBlob();assert(rehber_v10::RouteGuidance::validate(reference.data(),reference.size()));Peer io;UsbRouteService service(io);uint32_t now=0;service.poll(now,true,false);std::string line;
 while(std::getline(std::cin,line)){std::istringstream in(line);uint32_t dt;std::string hex;in>>dt>>hex;now+=dt;
  if(hex=="RESET")++io.generation;
  else if(hex=="STOP")io.stopHeld=true;
  else if(hex=="RELEASE")io.readHeld=false;
  else if(hex!="-")for(size_t i=0;i<hex.size();i+=2)io.rx+=char(std::stoi(hex.substr(i,2),nullptr,16));
  service.poll(now,io.readHeld,io.stopHeld);service.poll(now,io.readHeld,io.stopHeld);
  const char* digits="0123456789ABCDEF";std::string out;for(uint8_t b:io.tx){out+=digits[b>>4];out+=digits[b&15];}io.tx.clear();
  std::cout<<(out.empty()?"-":out)<<" "<<io.saves<<" "<<io.route.count()<<std::endl;
 }
}
