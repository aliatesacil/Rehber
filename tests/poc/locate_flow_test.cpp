// "locate" action and a position found after an SOS (v14, TELEFONSUZ_AJAN.md section 4.20). The SOS never waits for a position.
#include "../../firmware/poc/PocRuntime.h"
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
using namespace rehber; using namespace rehber::poc;
static unsigned checks=0,bad=0;
#define CHECK(v) do{++checks;if(!(v)){++bad;std::printf("FAIL line %d: %s\n",__LINE__,#v);}}while(0)
struct Io:PocIo{std::vector<Prompt> p;std::vector<std::string> asked;unsigned sos=0,follow=0,start=0,stop=0,cap=0;bool has=true;
 void motor(uint16_t)override{}void requestPreview()override{}void requestCapture(const system::CapturePlan&,UploadTarget)override{++cap;}
 void cancelRead()override{}void playAnswer(bool)override{}void stopAudio()override{}void prompt(Prompt q)override{p.push_back(q);}
 void earcon(const system::EarconSpec&)override{}void setVolume(system::VolumeLevel)override{}void drumTo(float)override{}void drumStop()override{}
 void bleEvent(const uint8_t[8])override{}bool startListening()override{return true;}void stopListening(bool)override{}
 void sendAgentText(const char* t)override{asked.push_back(t);}void sendSos(agent::SosKind)override{++sos;}void followSos(agent::SosKind)override{++sos;++follow;}void savePrefs(const PocPrefs&)override{}
 bool startLocate()override{++start;return has;}void stopLocate()override{++stop;}
 unsigned said(Prompt q)const{unsigned n=0;for(Prompt x:p)n+=x==q;return n;}};
struct W{Io io;PocRuntime rt{io};PocSensors s;uint32_t t=1000;
 explicit W(bool gps=true){PocConfig c;c.micPresent=true;c.gpsPresent=gps;c.fallMode=FallMode::On;c.wifiCount=1;c.soundWatch=true;s.cellMv=3900;s.keysDirect=true;s.wifiReady=s.sosIds=true;rt.begin(t,c);run(300);}
 void run(uint32_t ms){for(uint32_t e=t+ms;t<e;t+=10){s.keyFresh=true;s.imuFresh=t%20==0;s.cellFresh=t%1000==0;rt.step(t,s);}}
 void ask(){s.keys={true,false};run(1300);s.keys={false,false};run(100);}
 void answer(const char* a){ask();rt.onAgentReply(ReadResult::Ok,a,true,t);run(50);rt.onPlaybackDone(t);run(30);}
 void fix(){s.locValid=true;s.gpsFix=true;s.latE7=410000000;s.lonE7=290000000;s.accM=8;}
 void chord(){s.keys={true,true};run(3300);s.keys={};run(200);}};
int main(){
 {W w;char o[400];w.rt.deviceState(o,sizeof o);CHECK(std::string(o).find(";gps=2;")!=std::string::npos);
  w.answer("locate");CHECK(w.rt.readState()==ReadState::Locating&&w.io.start==1&&w.io.asked.empty());
  w.run(14000);CHECK(w.io.asked.empty());w.fix();w.run(30);
  CHECK(w.io.asked.size()==1&&w.io.asked[0]=="Neredeyim?"&&w.io.stop==1&&w.rt.readState()==ReadState::AgentWait);
  w.rt.deviceState(o,sizeof o);CHECK(std::string(o).find(";loc=41.000000,29.000000,8")!=std::string::npos);
  w.rt.onAgentReply(ReadResult::Ok,"",true,w.t);w.run(50);w.rt.onPlaybackDone(w.t);w.run(5000);CHECK(w.rt.readState()==ReadState::Idle&&w.io.asked.size()==1&&w.io.start==1);}   // no loop
 {W w;w.answer("locate");w.run(61000);CHECK(w.io.said(Prompt::LocateFailed)==1&&w.io.stop==1&&w.io.asked.empty()&&w.rt.readState()==ReadState::Idle&&w.io.sos==0);}
 {W w;w.answer("locate");w.run(3000);w.s.keys={false,true};w.run(100);w.s.keys={};w.run(100);CHECK(w.rt.readState()==ReadState::Idle&&w.io.stop==1);w.fix();w.run(2000);CHECK(w.io.asked.empty());}   // STOP
 {W w;w.answer("locate");w.run(3000);w.s.keys={true,false};w.run(150);w.s.keys={};w.run(700);CHECK(w.io.stop==1&&w.rt.readState()!=ReadState::Locating);}
 {W w;w.chord();CHECK(w.io.sos==1&&w.io.start==1);w.rt.onSosResult(agent::SosResult::Sent,w.t);w.run(35000);CHECK(w.io.sos==1&&w.io.follow==0);   // the SOS did not wait
  w.fix();w.run(50);CHECK(w.io.sos==2&&w.io.follow==1&&w.io.stop==1);const size_t k=w.io.p.size();w.rt.onSosResult(agent::SosResult::Sent,w.t);w.run(120000);CHECK(w.io.sos==2&&w.io.p.size()==k);}
 {W w;w.fix();w.run(50);w.chord();CHECK(w.io.sos==1&&w.io.start==0);w.rt.onSosResult(agent::SosResult::Sent,w.t);w.run(60000);CHECK(w.io.sos==1);}
 {W w;w.chord();w.rt.onSosResult(agent::SosResult::Sent,w.t);w.run(605000);CHECK(w.io.sos==1&&w.io.stop==1);w.fix();w.run(1000);CHECK(w.io.sos==1);}
 {W w(false);w.chord();CHECK(w.io.sos==1&&w.io.start==0);w.rt.onSosResult(agent::SosResult::Sent,w.t);w.fix();w.run(5000);CHECK(w.io.sos==1);char o[400];w.rt.deviceState(o,sizeof o);CHECK(std::string(o).find("gps=2")==std::string::npos);}
 {W w;w.answer("locate");w.run(2000);w.chord();CHECK(w.io.sos==1&&w.rt.readState()!=ReadState::Locating);w.rt.onSosResult(agent::SosResult::Sent,w.t);w.fix();w.run(100);CHECK(w.io.sos==2&&w.io.asked.empty());}   // SOS while searching
 // the slow phase of an SOS (PROTOKOL.md): the position goes along with the next try, never as a message of its own
 {const auto late=[](W& w){w.chord();for(int i=0;i<1300&&!w.rt.sosLate();++i){if(w.rt.sosState()==SosState::Sending)w.rt.onSosResult(agent::SosResult::Network,w.t);w.run(100);}CHECK(w.rt.sosLate());};
  W a;late(a);unsigned n=a.io.sos;a.fix();a.run(1000);CHECK(a.io.follow==0&&a.io.sos==n&&a.io.stop==1);a.run(60000);CHECK(a.io.sos==n+1&&a.io.follow==0);
  a.rt.onSosResult(agent::SosResult::Sent,a.t);a.run(60000);CHECK(a.io.sos==n+1);
  W b;late(b);n=b.io.sos;b.run(61000);CHECK(b.io.sos==n+1);b.fix();b.run(1000);CHECK(b.io.follow==0&&b.io.stop==0);      // found while a try without it is on its way ...
  b.rt.onSosResult(agent::SosResult::Sent,b.t);b.run(100);CHECK(b.io.follow==1&&b.io.stop==1);b.rt.onSosResult(agent::SosResult::Sent,b.t);b.run(1000);CHECK(b.io.said(Prompt::SosSentServer)==1);   // ... sent after it
  W c;late(c);c.run(620000);CHECK(c.rt.sosLate()&&c.io.stop==1);                                                       // the receiver does not run for the half hour
  W d;late(d);n=d.io.sos;d.s.keys={false,true};d.run(100);d.s.keys={};d.run(100);CHECK(!d.rt.sosLate()&&d.io.stop==1);d.fix();d.run(60000);CHECK(d.io.sos==n);}   // dropped: no position after it
 {W w;w.answer("locate");w.run(2000);w.rt.onSoundAlert(sensors::SoundAlert::SmokeAlarm,w.t);w.run(300);
  CHECK(w.io.said(Prompt::SoundSmoke)==1);}
 {W w;w.answer("locate");w.run(1000);const uint32_t t0=w.t;for(;w.t<t0+9000;){const uint32_t e=w.t-t0;w.s.azMg=e<320?150:e<380?3600:1010;w.run(10);}
  CHECK(w.io.said(Prompt::FallQuestion)==1&&w.rt.readState()!=ReadState::Locating);}
 std::printf("locate_flow_test: %u checks, %u failed\n",checks,bad);return bad!=0;}
