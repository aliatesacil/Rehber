#include "../../firmware/esp32/RehberV10/ModemNetwork.h"
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
#include <algorithm>
using namespace rehber_v10;
struct Port:ModemCommandIo {
 std::vector<std::string> sent;std::string input;size_t chunk=128;bool sendOk=true;int flushes=0;
 bool discardInput()override{++flushes;input.clear();return true;}
 bool sendAttention()override{return false;}
 bool sendCommand(const char *s,size_t n)override{sent.emplace_back(s,n);return sendOk;}
 int read(uint8_t *b,size_t capacity)override{size_t n=std::min({chunk,capacity,input.size()});memcpy(b,input.data(),n);input.erase(0,n);return int(n);}
};
struct Session {
 Port io;ModemNetwork n{io};uint32_t t=0;
 explicit Session(uint32_t start=0):t(start){assert(n.begin(t,true));}
 void tick(uint32_t dt=1){t+=dt;n.poll(t,true);}
 void reply(const char *command,const std::string &s){assert(io.sent.back()==command);io.input=s;while(!io.input.empty()&&n.active())tick();}
 void registerSim(){reply("AT+CMEE=2\r","OK\r\n");tick();reply("AT+CEREG=0\r","OK\r\n");tick();reply("AT+CPIN?\r","+CPIN: READY\r\nOK\r\n");tick();reply("AT+CEREG?\r","+CEREG: 0,1\r\nOK\r\n");assert(n.registered(t));}
 void activate(){registerSim();assert(n.requestData("test.apn",t));tick();reply("AT+IFC=0,0\r","OK\r\n");tick();reply("AT+QICSGP=1,1,\"test.apn\",\"\",\"\",0\r","OK\r\n");tick();assert(io.sent.back()=="AT+QIACT=1\r");}
 void address(const std::string &response="+QIACT: 1,1,1,\"10.2.3.4\"\r\nOK\r\n"){
  reply("AT+QIACT=1\r","OK\r\n");tick();reply("AT+QIACT?\r",response);
 }
 void refresh(){tick();reply("AT+CPIN?\r","+CPIN: READY\r\nOK\r\n");tick();reply("AT+CEREG?\r","+CEREG: 0,1\r\nOK\r\n");}
 void advance(uint32_t ms){while(ms&&n.active()){uint32_t dt=std::min(ms,50u);tick(dt);ms-=dt;}}
};
int main(){int cases=0;char cmd[97],ip[16];
 for(std::string apn:std::initializer_list<std::string>{"", ".apn","apn.","bad\"apn","bad\rapn","bad\napn","bad apn",std::string(64,'a')}){assert(!pdpConfigCommand(apn.c_str(),cmd,sizeof(cmd)));++cases;}
 for(std::string apn:std::initializer_list<std::string>{"internet","iot.test-apn",std::string(63,'a')}){assert(pdpConfigCommand(apn.c_str(),cmd,sizeof(cmd))&&strlen(cmd)<=96&&cmd[strlen(cmd)-1]=='\r');++cases;}
 assert(!pdpConfigCommand(nullptr,cmd,sizeof(cmd))&&!pdpConfigCommand("internet",cmd,5));++cases;
 for(const char *addr:{"10.1.2.3","100.64.0.1","192.168.1.1","8.8.8.8"}){assert(ipv4Unicast(addr));++cases;}
 for(const char *addr:{"","0.0.0.0","0.1.2.3","127.0.0.1","224.0.0.1","255.255.255.255","169.254.1.2","1.2.3","1.2.3.4.5","1.2.3.256","1000.2.3.4","1.2.3.-1","::1"}){assert(!ipv4Unicast(addr));++cases;}
 for(size_t chunk=1;chunk<=24;++chunk){Session s;s.io.chunk=chunk;s.activate();assert(!s.n.dataContextReady(s.t));s.address();assert(!s.n.dataContextReady(s.t));s.refresh();assert(s.n.dataContextReady(s.t)&&!strcmp(s.n.ipAddress(),"10.2.3.4")&&s.io.flushes==1);assert(!s.n.requestData("another.apn",s.t));s.n.cancel();assert(!s.n.dataContextReady(s.t)&&s.n.pdpState()==PdpState::Off&&!s.n.ipAddress()[0]);++cases;}
 for(const char *line:{"+QIACT: 1,0,1","+QIACT: 1,1,2,\"::1\"","+QIACT: 1,1,1,\"0.0.0.0\"","+QIACT: 1,1,1,\"10.2.3.4\"junk","+QIACT: 1,1,1,\"10.2.3.4","+QIACT: 11111,1,1,\"10.2.3.4\""}){assert(parsePdpContext(line,ip)<0);Session s;s.activate();s.address(std::string(line)+"\r\nOK\r\n");assert(s.n.state()==NetworkState::Fault&&!s.n.dataContextReady(s.t));++cases;}
 for(std::string response:std::initializer_list<std::string>{"OK\r\n","+QIACT: 2,1,1,\"10.2.3.4\"\r\nOK\r\n","+QIACT: 1,1,1,\"10.2.3.4\"\r\n+QIACT: 1,1,1,\"10.2.3.5\"\r\nOK\r\n"}){Session s;s.activate();s.address(response);assert(s.n.state()==NetworkState::Fault);++cases;}
 for(int phase=0;phase<4;++phase){Session s;s.activate();if(phase>=1)s.address();if(phase>=2)s.refresh();if(phase==3)s.advance(2000);s.io.input="+QIURC: \"pdpdeact\",1\r\n";s.tick();assert(s.n.fault()==NetworkFault::PdpLost&&!s.n.dataContextReady(s.t)&&!s.n.ipAddress()[0]);++cases;}
 {Session s;s.activate();s.address("+QIACT: 1,1,1,\"10.2.3.4\"\r\nOK\r\n+QIURC: \"pdpdeact\",1\r\n");assert(s.n.fault()==NetworkFault::PdpLost);++cases;}
 {Session s;s.activate();const auto sent=s.io.sent.size();s.advance(149000);assert(s.io.sent.size()==sent&&s.n.active()&&!s.n.registered(s.t));s.address();s.refresh();assert(s.n.dataContextReady(s.t));++cases;}
 {Session s;s.activate();s.advance(150000);assert(s.n.fault()==NetworkFault::Timeout&&!s.n.dataContextReady(s.t));++cases;}
 {Session s(0xfffffff0);s.activate();s.address();s.refresh();assert(s.n.dataContextReady(s.t));++cases;}
 {Session s;s.registerSim();assert(!s.n.requestData("bad\"apn",s.t));assert(!s.n.requestData("internet",s.t+5000));assert(s.io.sent.size()==4);++cases;}
 // Exercise periodic CEREG/CPIN/IP refresh and ensure no second activation.
 {Session s;s.activate();s.address();s.refresh();size_t handled=s.io.sent.size();
  for(int tick=0;tick<900;++tick){s.tick(50);if(s.io.sent.size()!=handled){handled=s.io.sent.size();const auto &c=s.io.sent.back();
    if(c=="AT+CEREG?\r")s.reply(c.c_str(),"+CEREG: 0,1\r\nOK\r\n");
    else if(c=="AT+CPIN?\r")s.reply(c.c_str(),"+CPIN: READY\r\nOK\r\n");
    else {assert(c=="AT+QIACT?\r");s.reply(c.c_str(),"+QIACT: 1,1,1,\"10.2.3.4\"\r\nOK\r\n");}}
    assert(s.n.dataContextReady(s.t));}
  assert(std::count(s.io.sent.begin(),s.io.sent.end(),"AT+QIACT=1\r")==1);++cases;}
 for(const char *urc:{"+QIURC: \"pdpdeact\", 1","+QIURC: \"pdpdeact\",1 ","+QIURC: \"pdpdeact\",99","+QIURC: \"pdpdeact\",1x"}){Session s;s.activate();s.address();s.refresh();s.io.input=std::string(urc)+"\r\n";s.tick();assert(s.n.state()==NetworkState::Fault&&!s.n.dataContextReady(s.t));++cases;}
 {Session s;s.activate();s.address();s.refresh();s.io.input="+QIURC: \"pdpdeact\",2\r\n";s.tick();assert(s.n.dataContextReady(s.t));++cases;}
 {Session s;s.registerSim();assert(s.n.requestData("test.apn",s.t));for(int i=0;i<110&&s.n.active();++i){s.io.input="RDY\r\n";s.tick(50);}assert(s.n.fault()==NetworkFault::Timeout);++cases;}
 for(int phase=0;phase<4;++phase){Session s;s.registerSim();assert(s.n.requestData("test.apn",s.t));s.tick();
  if(phase>=1){s.reply("AT+IFC=0,0\r","OK\r\n");s.tick();}
  if(phase>=2){s.reply("AT+QICSGP=1,1,\"test.apn\",\"\",\"\",0\r","OK\r\n");s.tick();}
  if(phase>=3){s.reply("AT+QIACT=1\r","OK\r\n");s.tick();}
  s.io.input="ERROR\r\n";s.tick();assert(s.n.state()==NetworkState::Fault&&!s.n.dataContextReady(s.t));++cases;}
 {Session s;assert(!s.n.takeDataContext(s.t));s.activate();s.address();s.refresh();const auto sent=s.io.sent.size();const auto flushes=s.io.flushes;s.io.input="+QIURC: \"pdpdeact\",1\r\n";assert(s.n.takeDataContext(s.t)&&!s.n.active()&&!s.n.dataContextReady(s.t));s.tick();assert(s.io.sent.size()==sent&&s.io.flushes==flushes&&!s.io.input.empty()&&!s.n.takeDataContext(s.t));++cases;}
 {Session s;s.activate();s.address();s.refresh();assert(!s.n.takeDataContext(s.t+7000)&&s.n.active());++cases;}
 {Session s;s.activate();s.address();s.refresh();s.io.input="+QI";s.tick();assert(!s.n.takeDataContext(s.t));++cases;}
 {Session s;s.activate();s.address();s.refresh();s.advance(2000);assert(!s.n.takeDataContext(s.t));++cases;}
 std::cout<<cases<<" IPv4 PDP/configuration scenarios PASS; mocked serial, no APN written or packet data used\n";
}
