#include "../../firmware/stm32u575/RehberU575InputPark/InputHallPark.h"
#include "../../firmware/stm32u575/RehberU575InputPark/InputHallParkPolicy.h"
#include <array>
#include <vector>
#include <set>
#include <tuple>
#include <cstdio>
#include <cstdlib>
using namespace rehber::lid;
static unsigned cases=0,checks=0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line%d:%s\n",__LINE__,#v);std::abort();}}while(0)
struct Transaction{uint8_t address,reg,value;unsigned count;bool write,ok;};
struct Fake:InputHallParkIo {
 uint32_t t=0;bool bus=true,asleep[2]{true,true};uint8_t regs[2][16]{};
 int failAt=-1,corruptAt=-1;unsigned operations=0;uint32_t wokeAt[2]{};
 uint8_t id[2][3]{{0,0x49,0x54},{0,0x49,0x54}};std::vector<Transaction> trace;
 uint32_t now()const override{return t;}bool available()const override{return bus;}
 unsigned slot(uint8_t a){CHECK(a==0x34||a==0x37);return a==0x34?0:1;}
 bool read(uint8_t a,uint8_t r,uint8_t* out,unsigned n)override{
  CHECK(bus);CHECK(inputParkReadAllowed(a,r,n));unsigned s=slot(a);bool ok=int(operations)!=failAt;
  bool corrupt=int(operations)==corruptAt;++operations;
  if(asleep[s]){asleep[s]=false;wokeAt[s]=t;ok=false;}
  if(uint32_t(t-wokeAt[s])<1)ok=false;
  trace.push_back({a,r,0,n,false,ok});
  if(!ok){out[0]=0xee;return false;} // Failed partial data must never be used.
  for(unsigned j=0;j<n;j++)out[j]=r==13?id[s][j]:regs[s][r+j];
  if(corrupt){out[0]^=0x80;}
  return true;
 }
 bool write(uint8_t a,uint8_t r,uint8_t v)override{
  CHECK(bus);CHECK(inputParkWriteAllowed(a,r,v));unsigned s=slot(a);CHECK(!asleep[s]);CHECK(uint32_t(t-wokeAt[s])>=1);
  bool ok=int(operations)!=failAt;++operations;trace.push_back({a,r,v,1,true,ok});
  if(ok){regs[s][r]=v;if(r==1&&v==1)asleep[s]=true;}return ok;
 }
};
void run(Fake& io,InputHallPark& park,unsigned limit=1000){
 for(unsigned n=0;n<limit&&!park.done();n++){unsigned before=io.operations;park.poll();CHECK(io.operations-before<=1);io.t++;}
 CHECK(park.done());
}
int main(){
 // Happy path, address latching before sleep, no readback that wakes a chip,
 // and monotonically one transfer per foreground poll, including tick wrap.
 unsigned successfulOperations=0;
 for(uint32_t start:{0U,0xfffffff0U}){
  ++cases;Fake io;io.t=start;InputHallPark p(io);p.poll();CHECK(io.operations==0);CHECK(p.begin());CHECK(!p.begin());run(io,p);
  CHECK(p.allCommandsAcked()&&p.attemptedMask()==3&&p.sleepCommandMask()==3);CHECK(io.asleep[0]&&io.asleep[1]);
  CHECK(io.regs[0][12]==0x69&&io.regs[1][12]==0x6f&&io.regs[0][8]==1&&io.regs[1][8]==1);
  CHECK(io.trace.size()==22);successfulOperations=io.operations;
  for(unsigned s=0;s<2;s++){
   uint8_t a=s==0?0x34:0x37;unsigned base=s*11;
   CHECK(!io.trace[base].ok&&!io.trace[base].write&&io.trace[base].reg==13);
   const auto& last=io.trace[base+10];CHECK(last.address==a&&last.write&&last.reg==1&&last.value==1&&last.ok);
   CHECK(p.error(s)==InputHallPark::Error::None);
  }
  auto count=io.operations;for(unsigned n=0;n<100;n++){io.t++;p.poll();}CHECK(io.operations==count);CHECK(!p.begin());
 }
 // Every acknowledged operation can fail: the other sensor is still tried.
 // Wake's initial NACK is expected, not a retry loop or valid identity.
 for(unsigned fail=0;fail<successfulOperations;fail++){
  ++cases;Fake io;io.failAt=int(fail);InputHallPark p(io);CHECK(p.begin());run(io,p);CHECK(p.attemptedMask()==3);
  if(fail==0||fail==11)CHECK(p.allCommandsAcked());
  else {CHECK(!p.allCommandsAcked());CHECK(p.sleepCommandMask()!=0);}
  auto ops=io.operations;for(unsigned n=0;n<300;n++){io.t++;p.poll();}CHECK(io.operations==ops);
 }
 // Corrupt every read after wake: identity/readback/framing must reject it.
 for(unsigned at:{1U,2U,5U,7U,9U,12U,13U,16U,18U,20U}){
  ++cases;Fake io;io.corruptAt=int(at);InputHallPark p(io);CHECK(p.begin());run(io,p);CHECK(!p.allCommandsAcked());CHECK(p.attemptedMask()==3&&p.sleepCommandMask()!=0);
 }
 for(unsigned s=0;s<2;s++)for(unsigned byte=0;byte<3;byte++)for(uint8_t value:{uint8_t(0),uint8_t(1),uint8_t(8),uint8_t(0xff)}){
  Fake io;if(io.id[s][byte]==value)continue;++cases;io.id[s][byte]=value;InputHallPark p(io);CHECK(p.begin());run(io,p);CHECK(!p.allCommandsAcked());CHECK(p.error(s)==InputHallPark::Error::Identity);
  for(const auto& tr:io.trace)if(tr.address==(s==0?0x34:0x37))CHECK(!tr.write);
 }
 // CRC-on or alternate read framing cannot be normalized by blindly writing.
 for(uint8_t value:{uint8_t(0x80),uint8_t(1),uint8_t(2),uint8_t(3),uint8_t(0xff)})for(unsigned s=0;s<2;s++){
  ++cases;Fake io;io.regs[s][0]=value;InputHallPark p(io);CHECK(p.begin());run(io,p);CHECK(p.error(s)==InputHallPark::Error::Framing);
  for(const auto& tr:io.trace)if(tr.address==(s==0?0x34:0x37))CHECK(!tr.write);
 }
 // Busy shared bus yields without touching it; deadline is bounded and not a
 // global power reset. Each device receives its own finite attempt budget.
 {++cases;Fake io;io.bus=false;InputHallPark p(io);CHECK(p.begin());run(io,p,600);CHECK(io.operations==0&&p.sleepCommandMask()==0&&p.attemptedMask()==3);CHECK(p.error(0)==InputHallPark::Error::Deadline&&p.error(1)==InputHallPark::Error::Deadline);}
 {++cases;Fake io;io.bus=false;InputHallPark p(io);CHECK(p.begin());for(unsigned n=0;n<220;n++){io.t++;p.poll();}io.bus=true;run(io,p);CHECK(p.allCommandsAcked());}
 {++cases;Fake io;InputHallPark p(io);CHECK(p.begin());io.t=251;p.poll();CHECK(p.attemptedMask()==1&&io.operations==0);run(io,p);CHECK(p.sleepCommandMask()==2&&p.error(0)==InputHallPark::Error::Deadline);}
 // Restrict all addresses/registers at boundary lengths; no converter trigger,
 // camera, GPIO expander, charger, voltage regulator or other sensor writes.
 const std::set<std::tuple<unsigned,unsigned,unsigned>> readCommands={
  {0x34,0x0d,3},{0x34,0,1},{0x34,0,2},{0x34,8,1},{0x34,12,1},
  {0x37,0x0d,3},{0x37,0,1},{0x37,0,2},{0x37,8,1},{0x37,12,1}};
 const std::set<std::tuple<unsigned,unsigned,unsigned>> writeCommands={
  {0x34,0,0},{0x34,1,0},{0x34,1,1},{0x34,8,1},{0x34,12,0x69},
  {0x37,0,0},{0x37,1,0},{0x37,1,1},{0x37,8,1},{0x37,12,0x6f}};
 unsigned policyInputs=0;
 for(unsigned a=0;a<256;a++)for(unsigned r=0;r<256;r++)for(unsigned n:{0U,1U,2U,3U,4U,7U,256U}){
  bool want=readCommands.count({a,r,n})!=0;CHECK(inputParkReadAllowed(uint8_t(a),uint8_t(r),n)==want);policyInputs++;
 }
 for(unsigned a=0;a<256;a++)for(unsigned r=0;r<256;r++)for(unsigned v:{0U,1U,0x69U,0x6fU,0x81U,255U}){
  bool want=writeCommands.count({a,r,v})!=0;CHECK(inputParkWriteAllowed(uint8_t(a),uint8_t(r),uint8_t(v))==want);policyInputs++;
 }
 std::printf("{\"lifecycle_scenarios\":%u,\"assertions\":%u,\"policy_boundary_combinations\":%u,\"success_transfer_count\":%u,\"I2C_and_device_effects_mocked\":true}\n",cases,checks,policyInputs,successfulOperations);
}
