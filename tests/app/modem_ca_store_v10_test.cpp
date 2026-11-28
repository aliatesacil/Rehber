#include "../../firmware/esp32/RehberV10/ModemCaStore.h"
#include "modem_ca_fixture.h"
#include <vector>
#include <iostream>
using namespace rehber_v10;
struct Port:ModemDataIo {
 CaFileModel file;std::string rx;std::vector<std::string> commands;size_t chunk=128;int failCommand=-1;bool silent=false,readFail=false,sendFail=false;
 bool discardInput()override{assert(false);return false;}bool sendAttention()override{assert(false);return false;}
 bool sendCommand(const char *p,size_t n)override{
  commands.emplace_back(p,n);if(sendFail)return false;if(silent)return true;
  if(int(commands.size())==failCommand){rx+="\r\nERROR\r\n";return true;}
  assert(file.command(commands.back(),rx));return true;
 }
 int writeData(const uint8_t *p,size_t n)override{return file.write(p,n,rx);}
 int read(uint8_t *p,size_t n)override{if(readFail)return -1;size_t take=std::min({n,chunk,rx.size()});memcpy(p,rx.data(),take);rx.erase(0,take);return int(take);}
};
struct Run {
 Port io;ModemCaStore ca{io};uint32_t now=0;
 void start(const char *pem=testCaPem){assert(ca.begin(pem,now));}
 void tick(unsigned delta=1){now+=delta;ca.poll(now,true);}
 void finish(){for(unsigned i=0;i<70000&&ca.active();++i)tick();assert(!ca.active());}
 void until(CaState state){for(unsigned i=0;i<20000&&ca.active()&&ca.state()!=state;++i)tick();assert(ca.state()==state);}
};
int main(){unsigned cases=0;
 for(size_t chunk=1;chunk<=128;++chunk){
  Run r;r.io.chunk=chunk;r.start();r.finish();assert(r.ca.verified()&&!r.ca.rewritten()&&!r.io.file.writes&&r.io.file.opens==1&&r.io.file.closes==1);++cases;
  Run m;m.io.chunk=chunk;m.io.file.exists=false;m.io.file.txChunk=7;m.start();m.finish();assert(m.ca.verified()&&m.ca.rewritten()&&m.io.file.file==testCaPem&&m.io.file.writes==1&&!m.io.file.opened);++cases;
 }
 for(const std::string &bad:{std::string(),std::string(10,'x'),std::string(testCaPem).replace(40,6,"\r\nOK\r\n"),std::string(testCaPem).replace(50,1,1,'Z')}){
  Run r;r.io.file.file=bad;r.start();r.finish();assert(r.ca.verified()&&r.io.file.deletes==1&&r.io.file.writes==1&&!r.io.file.opened);++cases;
 }
 {Run r;r.io.file.overrides["AT+QFLST=\"UFS:rhbca.pem\"\r"]="\r\nOK\r\n";r.io.file.exists=false;r.start();r.until(CaState::Upload);r.io.file.overrides.clear();r.finish();assert(r.ca.verified());++cases;}
 for(bool checksum:{false,true}){Run r;r.io.file.exists=false;r.io.file.corrupt=!checksum;r.io.file.badChecksum=checksum;r.start();r.finish();assert(!r.ca.verified()&&r.ca.state()==CaState::Fault&&r.io.file.writes==1);++cases;}
 for(const char *bad:{"", "-----BEGIN PRIVATE KEY-----\nAAAA\n-----END PRIVATE KEY-----\n"}){Run r;assert(!r.ca.begin(bad,0)&&r.io.commands.empty());++cases;}
 for(const auto &bad:{std::string(testCaPem)+"x",std::string(testCaPem).replace(28,1,"!"),std::string(testCaPem).replace(28,1,"="),std::string(testCaPem).replace(28,1,"\r"),std::string(testCaPem).erase(28,1)}){Run r;assert(!r.ca.begin(bad.c_str(),0));++cases;}
 {Run r;assert(!r.ca.begin(nullptr,0));++cases;}
 {Run r;std::string big="-----BEGIN CERTIFICATE-----\n";for(int i=0;i<61;++i)big+=std::string(64,'A')+"\n";big+="-----END CERTIFICATE-----\n";r.io.file.exists=false;r.start(big.c_str());r.finish();assert(r.ca.verified()&&r.io.file.file==big);big.insert(28,std::string(200,'A'));assert(!r.ca.begin(big.c_str(),r.now));++cases;}
 for(const char *bad:{"OK\r\n","+QFLST: \"UFS:other.pem\",182\r\nOK\r\n","+QFLST: \"UFS:rhbca.pem\",4294967296\r\nOK\r\n","+QFLST: \"UFS:rhbca.pem\",182\r\n+QFLST: \"UFS:rhbca.pem\",182\r\nOK\r\n","+CME ERROR: 417\r\n"}){
  Run r;r.io.file.exists=false;r.io.file.overrides["AT+QFLST=\"UFS:rhbca.pem\"\r"]=bad;r.start();r.finish();assert(!r.ca.verified());++cases;
 }
 for(const char *bad:{"OK\r\n","+QFOPEN: -1\r\nOK\r\n","+QFOPEN: 4294967296\r\nOK\r\n","+QFOPEN: 7\r\n+QFOPEN: 7\r\nOK\r\n"}){Run r;r.io.file.overrides["AT+QFOPEN=\"UFS:rhbca.pem\",2\r"]=bad;r.start();r.finish();assert(!r.ca.verified());++cases;}
 for(const char *bad:{"CONNECT 129\r\n","CONNECT 0\r\n","CONNECT -1\r\n","CONNECT 128\r\nshort\r\nOK\r\n","OK\r\n","+CME ERROR: 411\r\n"}){Run r;r.io.file.overrides["AT+QFREAD=7,128\r"]=bad;r.start();r.finish();assert(!r.ca.verified());++cases;}
 for(auto state:{CaState::List,CaState::Open,CaState::Read,CaState::Payload,CaState::Tail,CaState::Close,CaState::Confirm,CaState::Delete,CaState::Upload,CaState::Writing,CaState::UploadTail}){
  Run r;r.io.chunk=1;if(state>=CaState::Delete)r.io.file.file="bad";r.start();r.until(state);r.ca.cancel();assert(r.ca.state()==CaState::Fault&&!r.ca.verified());++cases;
 }
 {Run r;r.io.file.overrides["AT+QFCLOSE=7\r"]="ERROR\r\n";r.start();r.finish();assert(!r.ca.verified()&&r.io.file.opened);++cases;}
 {Run r;r.start();r.until(CaState::Confirm);r.io.file.file+='x';r.finish();assert(!r.ca.verified()&&!r.io.file.writes);++cases;}
 {Run r;r.start();r.until(CaState::Confirm);r.io.file.overrides["AT+QFLST=\"UFS:rhbca.pem\"\r"]="+QFLST: \"UFS:rhbca.pem\",182\r\nOK\r\n+INCOMPLETE";r.finish();assert(!r.ca.verified());++cases;}
 for(unsigned cmd=1;cmd<=9;++cmd){Run r;r.io.file.file="bad";r.io.failCommand=int(cmd);r.start();r.finish();assert(!r.ca.verified());++cases;}
 for(unsigned mode=0;mode<5;++mode){Run r;r.io.file.exists=false;r.io.silent=mode==0;r.io.readFail=mode==1;r.io.sendFail=mode==2;r.io.file.writeFail=mode==3;r.io.file.txChunk=mode==4?0:96;r.start();r.finish();assert(!r.ca.verified());++cases;}
 {Run r;r.start();r.tick(101);assert(!r.ca.active()&&!r.ca.verified());++cases;}
 {Run r;r.start();r.ca.poll(1,false);assert(!r.ca.active()&&!r.ca.verified());++cases;}
 {Run r;r.now=0xfffffff0;r.start();r.finish();assert(r.ca.verified());++cases;}
 std::cout<<cases<<" modem CA store scenarios PASS; simulated serial/UFS only, no X.509 or physical modem qualification\n";
}
