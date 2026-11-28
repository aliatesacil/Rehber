#include "../../firmware/esp32/RehberV10/ReadSession.h"
#include <cassert>
#include <iostream>
#include <string>
using namespace rehber_v10;
struct Io:ReadSessionIo {
 bool available=true,settled=true,clockHeadroom=true;int cancels=0,cleans=0,failStart=0;std::string calls;
 ReadStep clock=ReadStep::Waiting,prompt=ReadStep::Waiting,capture=ReadStep::Waiting,modem=ReadStep::Waiting,probe=ReadStep::Waiting,
          network=ReadStep::Waiting,data=ReadStep::Waiting,exchange=ReadStep::Waiting;
 bool canBegin()const override{return available;}
 bool startClock(uint32_t)override{calls+='T';return failStart!=5;}
 ReadStep clockProgress(uint32_t)override{return clock;}
 bool startAimPrompt(uint32_t)override{calls+='A';return failStart!=6;}
 ReadStep aimPromptProgress()const override{return prompt;}
 bool captureClockReady(uint32_t)const override{return clockHeadroom;}
 bool startCapture(uint32_t)override{calls+='C';return failStart!=1;}
 ReadStep captureProgress()const override{return capture;}
 bool startModem(uint32_t)override{calls+='M';return failStart!=2;}
 ReadStep modemProgress()const override{return modem;}
 bool startProbe(uint32_t)override{calls+='P';return failStart!=3;}
 ReadStep probeProgress()const override{return probe;}
 bool startNetwork(uint32_t)override{calls+='N';return failStart!=4;}
 ReadStep requestData(uint32_t)override{if(network==ReadStep::Ready)calls+='D';return network;}
 ReadStep startUpload(uint32_t)override{if(data==ReadStep::Ready)calls+='U';return data;}
 ReadStep exchangeProgress()const override{return exchange;}
 void cancel(uint32_t)override{++cancels;}
 bool cleanupDone(uint32_t)override{++cleans;return settled;}
 void ready(){clock=prompt=capture=modem=probe=network=data=exchange=ReadStep::Ready;}
};
struct Run {
 Io io;ReadSession s{io};uint32_t now=0;
 void tick(uint32_t delta=1,bool inhibit=false){now+=delta;s.poll(now,inhibit);}
 void reach(ReadState target){io.ready();assert(s.begin(now));for(int i=0;i<12&&s.state()!=target;++i){tick();if(s.waitingForCapture()&&target!=ReadState::Aim)assert(s.confirmCapture(now));}assert(s.state()==target);}
};
int main(){int cases=0;
 {Run r;r.io.available=false;assert(!r.s.begin(0)&&r.s.fault()==ReadFault::Unavailable&&r.s.failedAt()==ReadState::Idle&&r.io.calls.empty()&&!r.io.cancels);++cases;}
 {Run r;assert(r.s.begin(0));for(int i=0;i<100;++i)r.tick();assert(r.io.calls=="T"&&!r.s.begin(r.now));r.io.ready();for(int i=0;i<100;++i)r.tick();assert(r.s.waitingForCapture()&&r.io.calls=="TA");assert(r.s.confirmCapture(r.now));for(int i=0;i<10;++i)r.tick();assert(r.s.state()==ReadState::Done&&r.io.calls=="TACMPNDU"&&!r.io.cancels);assert(r.s.begin(r.now));++cases;}
 for(ReadState phase:{ReadState::Clock,ReadState::AimPrompt,ReadState::Aim,ReadState::Capture,ReadState::Modem,ReadState::Probe,ReadState::Network,ReadState::Data,ReadState::Exchange}){
  for(bool inhibited:{false,true}){Run r;r.reach(phase);r.io.settled=false;auto calls=r.io.calls;
   if(inhibited)r.tick(1,true);else r.s.cancel(r.now);
   assert(r.s.state()==ReadState::Cleanup&&r.s.fault()==ReadFault::Cancelled&&r.s.failedAt()==phase&&r.io.cancels==1);
   for(int i=0;i<100;++i){r.tick();r.s.cancel(r.now);assert(!r.s.begin(r.now));}
   assert(r.io.calls==calls&&r.io.cancels==1&&r.s.active());r.io.settled=true;r.tick();assert(r.s.state()==ReadState::Fault&&!r.s.active());assert(r.s.begin(r.now));++cases;
  }
  {Run r;r.reach(phase);r.tick(101);assert(r.s.fault()==ReadFault::PollLate&&r.s.failedAt()==phase&&r.io.cancels==1);++cases;}
 }
 for(int action=1;action<=6;++action){Run r;r.io.ready();r.io.failStart=action;r.s.begin(0);for(int i=0;i<12;++i){r.tick();if(r.s.waitingForCapture())r.s.confirmCapture(r.now);}assert(r.s.state()==ReadState::Fault&&r.io.cancels==1);assert(r.io.calls.size()==size_t(action==5?1:action==6?2:action+2));const ReadState at[]={ReadState::Idle,ReadState::Aim,ReadState::Capture,ReadState::Modem,ReadState::Probe,ReadState::Clock,ReadState::AimPrompt};assert(r.s.failedAt()==at[action]);++cases;}
 for(ReadState phase:{ReadState::Clock,ReadState::AimPrompt,ReadState::Aim,ReadState::Capture,ReadState::Modem,ReadState::Probe,ReadState::Network,ReadState::Data,ReadState::Exchange}){
  if(phase!=ReadState::Aim){Run r;r.reach(phase);r.io.clock=r.io.prompt=r.io.capture=r.io.modem=r.io.probe=r.io.network=r.io.data=r.io.exchange=ReadStep::Failed;r.tick();assert(r.s.state()==ReadState::Cleanup&&r.io.cancels==1);++cases;}
  {Run r;r.reach(phase);r.io.clock=r.io.prompt=r.io.capture=r.io.modem=r.io.probe=r.io.network=r.io.data=r.io.exchange=ReadStep::Waiting;
   for(int i=0;i<9000&&r.s.state()!=ReadState::Cleanup;++i)r.tick(50);
   assert(r.s.fault()==ReadFault::Timeout&&r.s.failedAt()==phase&&r.io.cancels==1);++cases;}
 }
 {Run r;r.now=0xfffffffc;r.reach(ReadState::Exchange);r.tick();assert(r.s.state()==ReadState::Done);++cases;}
 // Confirmation is one-shot and cannot bypass any asynchronous stage.
 for(ReadState phase:{ReadState::Clock,ReadState::AimPrompt,ReadState::Capture,ReadState::Modem,ReadState::Probe,ReadState::Network,ReadState::Data,ReadState::Exchange}){
  Run r;r.reach(phase);auto calls=r.io.calls;assert(!r.s.confirmCapture(r.now)&&r.io.calls==calls&&r.s.state()==phase);++cases;
 }
 {Run r;assert(!r.s.confirmCapture(0)&&r.io.calls.empty());r.reach(ReadState::Aim);assert(r.s.confirmCapture(r.now));assert(!r.s.confirmCapture(r.now)&&r.io.calls=="TAC");++cases;}
 {Run r;r.reach(ReadState::Aim);r.io.clockHeadroom=false;assert(!r.s.confirmCapture(r.now)&&r.s.fault()==ReadFault::Clock&&r.s.failedAt()==ReadState::Aim&&r.io.calls=="TA"&&r.io.cancels==1);++cases;}
 {Run r;r.reach(ReadState::Aim);assert(!r.s.confirmCapture(r.now,true)&&r.s.fault()==ReadFault::Cancelled&&r.io.calls=="TA");++cases;}
 {Run r;r.reach(ReadState::Aim);assert(!r.s.confirmCapture(r.now+101)&&r.s.fault()==ReadFault::PollLate&&r.io.calls=="TA");++cases;}
 for(uint32_t base:{0u,0xfffffff0u})for(uint32_t age:{29999u,30000u}){
  Run r;r.now=base;r.reach(ReadState::Aim);auto at=r.now;
  while(uint32_t(r.now-at)<29900)r.tick(100);
  bool ok=r.s.confirmCapture(at+age);assert(ok==(age==29999));
  assert(r.io.calls==(ok?"TAC":"TA"));if(!ok)assert(r.s.fault()==ReadFault::Timeout);++cases;
 }
 // Physical button: stable initial release, short gesture, no repeats.
 {ReadButton b;assert(!b.poll(0,false,false,false));assert(!b.poll(20,false,false,false));assert(!b.poll(21,true,false,false));assert(!b.poll(41,true,false,false));assert(!b.poll(90,false,false,false));assert(b.poll(110,false,false,false));assert(!b.poll(150,false,false,false));++cases;}
 // Held at boot, inhibited/busy, modifier and long press all require a new press.
 for(int kind=0;kind<4;++kind){ReadButton b;b.poll(0,false,false,false);b.poll(20,false,false,false);
  if(kind==0){b=ReadButton();b.poll(0,true,false,false);}else {b.poll(21,true,false,false);b.poll(41,true,false,false);}
  b.poll(60,true,kind==1,kind==2);b.poll(80,true,false,false);
  auto release=kind==3?2000u:100u;b.poll(release,false,false,false);assert(!b.poll(release+20,false,false,false));
  b.poll(release+21,true,false,false);b.poll(release+41,true,false,false);b.poll(release+100,false,false,false);assert(b.poll(release+120,false,false,false));++cases;
 }
 {ReadButton b;b.poll(0,false,false,false);b.poll(20,false,false,false);for(uint32_t t=21;t<50;++t)assert(!b.poll(t,t%2==1,false,false));assert(!b.poll(100,false,false,false));assert(!b.poll(120,false,false,false));++cases;}
 {ReadButton b;uint32_t base=0xfffffff0;b.poll(base,false,false,false);b.poll(base+20,false,false,false);b.poll(base+21,true,false,false);b.poll(base+41,true,false,false);b.poll(base+80,false,false,false);assert(b.poll(base+100,false,false,false));++cases;}
 std::cout<<cases<<" READ session/button scenarios PASS; simulated asynchronous stages, cancellation and gesture isolation; no physical device\n";
}
