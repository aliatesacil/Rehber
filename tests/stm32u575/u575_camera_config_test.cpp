#include "../../firmware/stm32u575/RehberU575CameraConfig/Ov3660Config.h"
#include <cassert>
#include <algorithm>
#include <fstream>
#include <iostream>
#include <string>
#include <sstream>
#include <vector>
#include <array>
using namespace rehber_v11;
static unsigned checks=0,scenarios=0;
#define CHECK(x) do{if(!(x)){std::cerr<<"FAIL "<<__LINE__<<": "<<#x<<"\n";std::abort();}++checks;}while(0)
struct Bus:SensorConfigIo {
 std::array<uint8_t,65536> mem{};uint32_t now=0,latency=1;bool allowed=true;
 unsigned calls=0,failAt=0,dropAt=0;int corrupt=-1;bool changeScale=false;std::vector<std::string> log;
 Bus(){mem[0x300a]=0x36;mem[0x300b]=0x60;}
 uint32_t nowMs()const override{return now;}
 bool authorized()const override{return allowed;}
 bool read(uint16_t reg,uint8_t& value)override{
  CHECK(allowed);if(changeScale&&reg==0x5001){mem[reg]=0x95;changeScale=false;}
  value=mem[reg];if(int(reg)==corrupt)value^=1;
  log.push_back("R "+std::to_string(reg)+" "+std::to_string(value));return done();
 }
 bool write(uint16_t reg,uint8_t value)override{CHECK(allowed);mem[reg]=value;log.push_back("W "+std::to_string(reg)+" "+std::to_string(value));return done();}
 bool done(){++calls;now+=latency;if(calls==dropAt)allowed=false;return calls!=failAt;}
};
void run(Bus& b,Ov3660Config& c,uint32_t step=1){for(unsigned i=0;i<10000&&c.busy();++i){b.now+=step;unsigned before=b.calls;c.poll();CHECK(b.calls-before<=1);}CHECK(!c.busy());}
int main(int argc,char**argv){
 CHECK(argc==2);std::ifstream in(argv[1]);CHECK(bool(in));std::string line;std::vector<std::string> expected;while(std::getline(in,line))if(!line.empty()&&line[0]!='D')expected.push_back(line);
 unsigned total=0;
 {++scenarios;Bus b;Ov3660Config c(b);CHECK(!c.ready());CHECK(c.begin());CHECK(!c.begin());run(b,c);CHECK(c.ready()&&c.state()==SensorConfigState::Ready);CHECK(b.log.size()==expected.size()+20);CHECK(std::equal(expected.begin(),expected.end(),b.log.begin()));CHECK(b.now>=210);CHECK(b.mem[0x3808]==6&&b.mem[0x3809]==0x40&&b.mem[0x380a]==4&&b.mem[0x380b]==0xb0);total=b.calls;CHECK(total==264);b.allowed=false;CHECK(!c.ready());c.poll();CHECK(c.state()==SensorConfigState::Failed&&c.fault()==SensorConfigFault::Lease);}
 for(unsigned at=1;at<=total;++at){++scenarios;Bus b;b.failAt=at;Ov3660Config c(b);CHECK(c.begin());run(b,c);CHECK(!c.ready()&&c.fault()==SensorConfigFault::Bus&&b.calls==at);unsigned n=b.calls;c.poll();CHECK(n==b.calls);}
 for(unsigned at=1;at<=total;++at){++scenarios;Bus b;b.dropAt=at;Ov3660Config c(b);CHECK(c.begin());run(b,c);CHECK(!c.ready()&&c.fault()==SensorConfigFault::Lease&&b.calls==at);}
 for(const auto& q:ov3660Checks){++scenarios;Bus b;Ov3660Config c(b);CHECK(c.begin());while(c.state()!=SensorConfigState::Verifying){b.now+=1;c.poll();}uint8_t bit=uint8_t(q.mask&uint8_t(-q.mask));b.mem[q.reg]^=bit;run(b,c);CHECK(c.state()==SensorConfigState::Failed&&c.fault()==SensorConfigFault::Readback&&!c.ready());}
 {++scenarios;Bus b;Ov3660Config c(b);CHECK(c.begin());while(c.state()!=SensorConfigState::MaskWrite){b.now+=1;c.poll();}auto before=b.calls;c.cancel();for(int i=0;i<10;++i)c.poll();CHECK(b.calls==before&&c.state()==SensorConfigState::Cancelled&&!c.ready());}
 {++scenarios;Bus b;Ov3660Config c(b);CHECK(c.begin());while(c.state()!=SensorConfigState::Waiting){b.now+=1;c.poll();}auto before=b.calls;c.cancel();b.now+=500;c.poll();CHECK(b.calls==before&&!c.ready());}
 {++scenarios;Bus b;b.allowed=false;Ov3660Config c(b);CHECK(!c.begin()&&b.calls==0);}
 {++scenarios;Bus b;Ov3660Config c(b);CHECK(c.begin());b.now+=101;c.poll();CHECK(c.fault()==SensorConfigFault::ServiceGap&&b.calls==0);}
 {++scenarios;Bus b;b.latency=0;Ov3660Config c(b);CHECK(c.begin());run(b,c,30);CHECK(c.fault()==SensorConfigFault::Deadline&&!c.ready());}
 {++scenarios;Bus b;b.now=0xffffff80U;Ov3660Config c(b);CHECK(c.begin());run(b,c);CHECK(c.ready()&&std::equal(expected.begin(),expected.end(),b.log.begin()));}
 {++scenarios;Bus b;b.changeScale=true;Ov3660Config c(b);CHECK(c.begin());run(b,c);CHECK(c.ready()&&b.mem[0x5001]==0xb5);}
 {++scenarios;Bus b;Ov3660Config c(b);CHECK(c.begin());run(b,c);CHECK(c.ready());c.cancel();CHECK(!c.ready());CHECK(c.begin());run(b,c);CHECK(c.ready());}
 std::cout<<scenarios<<" configuration source/executor scenarios; "<<checks<<" assertions; "<<total<<" bus fail/drop positions each; hardware effects mocked\n";
}
