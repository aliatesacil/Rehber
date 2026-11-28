#include "../../firmware/esp32/RehberV10/ModemNetwork.h"
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
#include <algorithm>
using namespace rehber_v10;
struct Io:ModemCommandIo {
 std::string input;std::vector<std::string> commands;
 bool flushOk=true,sendOk=true,readOk=true;size_t chunk=128;
 bool discardInput()override{input.clear();return flushOk;}
 bool sendAttention()override{assert(false);return false;}
 bool sendCommand(const char*c,size_t n)override{commands.emplace_back(c,n);return sendOk;}
 int read(uint8_t*b,size_t cap)override{if(!readOk)return -1;size_t n=std::min({cap,input.size(),chunk});memcpy(b,input.data(),n);input.erase(0,n);return int(n);}
};
struct Rig {
 Io io;ModemNetwork n{io};uint32_t t=0;
 explicit Rig(uint32_t start=0):t(start){assert(n.begin(t,true));}
 void tick(uint32_t dt=1,bool allowed=true){t+=dt;n.poll(t,allowed);}
 void reply(const std::string &command,const std::string &response){assert(io.commands.back()==command);io.input=response;while(!io.input.empty()&&n.active())tick();}
 void initSim(const std::string &response="+CPIN: READY\r\nOK\r\n"){
  reply("AT+CMEE=2\r","AT+CMEE=2\r\r\nOK\r\n");tick();
  reply("AT+CEREG=0\r","OK\r\n");tick();
  reply("AT+CPIN?\r",response);
 }
 void registered(int code=1){initSim();tick();reply("AT+CEREG?\r","+CEREG: 0,"+std::to_string(code)+"\r\nOK\r\n");assert(n.registered(t));}
 void fault(NetworkFault f){assert(n.state()==NetworkState::Fault&&n.fault()==f&&!n.registered(t));}
 void advance(uint32_t ms){while(ms){const uint32_t step=std::min(ms,50u);tick(step);ms-=step;}}
};
int main(){int cases=0;
 for(size_t chunk=1;chunk<=32;++chunk){Rig r;r.io.chunk=chunk;r.registered();assert(r.n.registrationCode()==1&&r.io.commands.size()==4);assert(!r.n.begin(r.t,true));assert(!r.n.registered(r.t+5000));
  r.advance(2000);r.reply("AT+CEREG?\r","+CEREG: 0,5\r\nOK\r\n");assert(r.n.registered(r.t)&&r.n.registrationCode()==5);r.n.cancel();assert(!r.n.active()&&!r.n.registered(r.t));++cases;}
 for(const std::string code:{"SIM PIN","SIM PUK","SIM PIN2","SIM PUK2"}){Rig r;r.initSim("+CPIN: "+code+"\r\nOK\r\n");r.fault(NetworkFault::SimLocked);assert(r.io.commands.size()==3);++cases;}
 for(std::string reply:std::initializer_list<std::string>{"OK\r\n","+CPIN: READY\r\n+CPIN: READY\r\nOK\r\n"}){Rig r;r.initSim(reply);r.fault(NetworkFault::Response);++cases;}
 for(std::string reply:std::initializer_list<std::string>{"+CPIN: READYx\r\nOK\r\n","+CME ERROR: SIM not inserted\r\n","ERROR\r\n"}){Rig r;r.initSim(reply);r.fault(NetworkFault::SimUnavailable);++cases;}
 for(std::string reply:std::initializer_list<std::string>{"OK\r\n","+CEREG: 1\r\nOK\r\n","+CEREG: 0,1x\r\nOK\r\n","+CEREG: 0,6\r\nOK\r\n","+CEREG: 2,1,\"1\",\"2\"\r\nOK\r\n","+CEREG: 0,1\r\n+CEREG: 0,2\r\nOK\r\n"}){Rig r;r.initSim();r.tick();r.reply("AT+CEREG?\r",reply);r.fault(NetworkFault::Response);++cases;}
 {Rig r;r.initSim();r.tick();r.reply("AT+CEREG?\r","+CEREG: 0,3\r\nOK\r\n");r.fault(NetworkFault::RegistrationDenied);++cases;}
 for(int code:{0,2,4}){Rig r;r.registered();r.advance(2000);r.reply("AT+CEREG?\r","+CEREG: 0,"+std::to_string(code)+"\r\nOK\r\n");assert(!r.n.registered(r.t)&&r.n.state()==NetworkState::WaitingRegistration);++cases;}
 {Rig r;r.registered();for(int cycle=0;cycle<4;++cycle){r.advance(2000);if(r.io.commands.back()=="AT+CPIN?\r")break;r.reply("AT+CEREG?\r","+CEREG: 0,1\r\nOK\r\n");}assert(r.io.commands.back()=="AT+CPIN?\r");r.reply("AT+CPIN?\r","+CPIN: SIM PIN\r\nOK\r\n");r.fault(NetworkFault::SimLocked);++cases;}
 for(int f=0;f<5;++f){Rig r;if(f==0)r.io.readOk=false;if(f==1)r.tick(101);else if(f==2)r.tick(1,false);else if(f==3)r.advance(2000);else if(f==4){r.io.input=std::string(128,'X');r.tick();}else r.tick();r.fault(f==0?NetworkFault::Transport:f==1?NetworkFault::PollLate:f==2?NetworkFault::NotAllowed:f==3?NetworkFault::Timeout:NetworkFault::Response);++cases;}
 for(int f=0;f<2;++f){Io io;ModemNetwork n(io);assert(!n.begin(0,false)&&io.commands.empty());if(f==0)io.flushOk=false;else io.sendOk=false;assert(!n.begin(0,true)&&n.fault()==NetworkFault::Transport);++cases;}
 for(int step=0;step<4;++step){Rig r;if(step>0){r.reply("AT+CMEE=2\r","OK\n");r.tick();}if(step>1){r.reply("AT+CEREG=0\r","OK\n");r.tick();}if(step>2){r.reply("AT+CPIN?\r","+CPIN: READY\nOK\n");r.tick();}r.io.input="ERROR\n";r.tick();r.fault(step==2?NetworkFault::SimUnavailable:NetworkFault::Response);++cases;}
 {Rig r(0xfffffff0);r.registered(5);assert(r.n.registered(r.t));r.advance(2000);r.reply("AT+CEREG?\r","+CEREG: 0,1\r\nOK\r\n");assert(r.n.registered(r.t));++cases;}
 {Rig r;r.initSim();r.tick();r.reply("AT+CEREG?\r","+CEREG: 0,2\r\nOK\r\n");
  for(int i=0;i<1900&&r.n.active();++i){r.tick(50);if(r.n.active()&&r.io.commands.back()=="AT+CPIN?\r")r.reply("AT+CPIN?\r","+CPIN: READY\r\nOK\r\n");else if(r.n.active()&&r.io.commands.back()=="AT+CEREG?\r")r.reply("AT+CEREG?\r","+CEREG: 0,2\r\nOK\r\n");}
  r.fault(NetworkFault::RegistrationTimeout);++cases;}
 {Rig r;r.registered();r.advance(2000);r.reply("AT+CEREG?\r","+CEREG: 0,2\r\n");assert(!r.n.registered(r.t));r.advance(2000);r.fault(NetworkFault::Timeout);++cases;}
 // A forged OK after a completed reply must not satisfy the next query.
 {Rig r;r.reply("AT+CMEE=2\r","OK\r\nOK\r\n");r.tick();r.advance(2000);r.fault(NetworkFault::Timeout);++cases;}
 std::cout<<cases<<" modem SIM/EPS status scenarios PASS; simulated responses, no network connection\n";
}
