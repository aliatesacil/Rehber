#include "../../firmware/esp32/RehberV10/RouteUpload.h"
#include <cassert>
#include <iostream>
#include <vector>
#include <string>
using namespace rehber_v10;
struct Motor:HapticIo {void allOff()override{}bool drive(HapticSide)override{assert(false);return false;}};
struct Memory:RouteStorageIo {std::vector<uint8_t>b;StoreResult read(uint8_t*p,size_t capacity,size_t&size)override{assert(capacity>=b.size());size=b.size();memcpy(p,b.data(),size);return StoreResult::Ok;}bool writeCommitted(const uint8_t*p,size_t size)override{b.assign(p,p+size);return true;}};
int main(){std::string hex;unsigned cases=0;while(std::cin>>hex){assert(hex.size()%2==0);std::vector<uint8_t>b;for(size_t i=0;i<hex.size();i+=2)b.push_back(uint8_t(std::stoul(hex.substr(i,2),nullptr,16)));
 assert(RouteGuidance::validate(b.data(),b.size()));Motor motor;HapticCues h(motor);RouteGuidance route(h);Memory mem;RouteStore store(mem);RouteUpload upload;assert(upload.begin(0));
 upload.feed(uint8_t(b.size()),1,route,&store);upload.feed(uint8_t(b.size()>>8),1,route,&store);int result=0;for(auto byte:b)result=upload.feed(byte,2,route,&store);
 assert(result==1&&!route.active()&&mem.b==b&&upload.receipt()==u32(b.data()+b.size()-4));
 RouteGuidance reboot(h);assert(store.restore(reboot)==StoreResult::Ok&&!reboot.active()&&reboot.count()==route.count());++cases;
 }assert(cases==21);std::cout<<cases<<" Java RBR2 encodings accepted, uploaded, read-back verified and restored by production C++ route classes\n";}
