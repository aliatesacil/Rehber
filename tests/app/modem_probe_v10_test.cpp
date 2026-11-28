#include "../../firmware/esp32/RehberV10/ModemProbe.h"
#include <cassert>
#include <iostream>
#include <string>
#include <algorithm>
using namespace rehber_v10;
struct Io:ModemProbeIo {
 std::string input;bool flushOk=true,sendOk=true,error=false;int sends=0;size_t chunk=128;
 bool discardInput()override{input.clear();return flushOk;}
 bool sendAttention()override{++sends;return sendOk;}
 int read(uint8_t *b,size_t capacity)override{if(error)return -1;const size_t n=std::min({chunk,capacity,input.size()});memcpy(b,input.data(),n);input.erase(0,n);return int(n);}
};
int main(){int cases=0;
 for(size_t chunk=1;chunk<=20;++chunk){Io io;io.chunk=chunk;ModemProbe p(io);io.input="OK\r\n";assert(!p.begin(0,false)&&io.sends==0);assert(p.begin(0,true)&&io.input.empty());assert(!p.begin(0,true));io.input="AT\r\r\nRDY\r\n\r\nOK\r\n";for(uint32_t t=1;t<40;++t)p.poll(t,true);assert(p.state()==ProbeState::Responded&&io.sends==1);p.cancel();assert(p.state()==ProbeState::Idle);++cases;}
 for(std::string bad:std::initializer_list<std::string>{"O\rK\n","OK\rgarbage\n","ERROR\r\n","+CME ERROR: 10\r\n",std::string(128,'x'),std::string("\0OK\n",4),std::string("\xffOK\n",4)}){Io io;ModemProbe p(io);assert(p.begin(0,true));io.input=bad;p.poll(1,true);assert(p.state()==ProbeState::Fault);++cases;}
 for(int f=0;f<5;++f){Io io;ModemProbe p(io);if(f==0)io.flushOk=false;if(f==1)io.sendOk=false;const bool begun=p.begin(0,true);if(f<2)assert(!begun);else{assert(begun);if(f==2)io.error=true;p.poll(f==3?101:1,f!=4);}assert(p.state()==ProbeState::Fault);++cases;}
 {Io io;ModemProbe p(io);assert(p.begin(0xfffffff0,true));io.input="NOTOK\n";for(unsigned t=50;t<=2000;t+=50)p.poll(uint32_t(0xfffffff0u+t),true);assert(p.state()==ProbeState::Fault&&io.sends==1);++cases;}
 std::cout<<cases<<" modem AT probe scenarios PASS; simulated serial responses only\n";
}
