// "practice" action (TELEFONSUZ_AJAN.md section 4.22): the wearer tries the keys, the watch says what each one does and does
// none of it. Only the SOS chord is real, and then with the countdown that STOP cancels.
//   g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/practice_flow_test.cpp -o /tmp/t && /tmp/t
#include "../../firmware/poc/PocRuntime.h"
#include <cstdio>
#include <string>
#include <vector>
using namespace rehber; using namespace rehber::poc;
static unsigned checks=0,bad=0;
static constexpr uint32_t kMonday=20794u*1440u;   // local minutes, 00:00
#define CHECK(v) do{++checks;if(!(v)){++bad;std::printf("FAIL line %d: %s\n",__LINE__,#v);}}while(0)
struct Io:PocIo{std::vector<Prompt> p;std::vector<uint16_t> drive;unsigned previews=0,captures=0,answers=0,listens=0,volumes=0,silences=0,sos=0,texts=0;
 agent::SosKind kind=agent::SosKind::Voice;
 void motor(uint16_t d)override{drive.push_back(d);}void requestPreview()override{++previews;}void requestCapture(const system::CapturePlan&,UploadTarget)override{++captures;}
 void cancelRead()override{}void playAnswer(bool)override{++answers;}void stopAudio()override{++silences;}void prompt(Prompt q)override{p.push_back(q);}
 void earcon(const system::EarconSpec&)override{}void setVolume(system::VolumeLevel)override{++volumes;}void drumTo(float)override{}void drumStop()override{}
 void bleEvent(const uint8_t[8])override{}bool startListening()override{++listens;return true;}void stopListening(bool)override{}
 void sendAgentText(const char*)override{++texts;}void sendSos(agent::SosKind k)override{++sos;kind=k;}void savePrefs(const PocPrefs&)override{}
 unsigned count(Prompt q,size_t from=0)const{unsigned n=0;for(size_t i=from;i<p.size();i++)n+=p[i]==q;return n;}
 // Lengths (ms) of the vibrations since `from`; one value of `drive` is 10 ms.
 std::vector<unsigned> pulses(size_t from)const{std::vector<unsigned> r;unsigned on=0;for(size_t i=from;i<drive.size();i++){if(drive[i])on+=10;else if(on){r.push_back(on);on=0;}}if(on)r.push_back(on);return r;}};
struct W{Io io;PocRuntime rt{io};PocSensors s;uint32_t t=1000;size_t from=0,felt=0;
 explicit W(PocConfig c={},bool start=true){c.micPresent=true;c.fallMode=FallMode::On;c.wifiCount=1;c.provisioned=true;s.cellMv=3900;s.keysDirect=true;s.wifiReady=true;s.clockValid=true;
  s.azMg=1000;rt.begin(t,c);run(1500);io.volumes=0;if(start)begin();}
 void run(uint32_t ms){for(uint32_t e=t+ms;t<e;t+=10){s.keyFresh=true;s.imuFresh=t%20==0;s.cellFresh=t%1000==0;rt.step(t,s);}}
 void hold(bool r,bool st,uint32_t ms){s.keys={r,st};run(ms);s.keys={false,false};}
 void tap(bool r=true){hold(r,!r,100);run(100);}
 // a question, and the reply that opens the practice while its words are still playing
 void begin(bool speech=true){hold(true,false,1300);run(100);rt.onAgentReply(ReadResult::Ok,"practice",speech,t);s.audioBusy=speech;run(300);mark();}
 void ask(const char* actions){hold(true,false,1300);run(100);rt.onAgentReply(ReadResult::Ok,actions,false,t);run(300);}
 void mark(){from=io.p.size();felt=io.drive.size();}
 void done(){s.audioBusy=false;rt.onPlaybackDone(t);run(50);}
 bool quiet()const{return !io.previews&&!io.captures&&!io.texts&&!io.volumes&&!io.sos;}};
static std::vector<unsigned> lasting(const std::vector<unsigned>& v){std::vector<unsigned> r;for(unsigned x:v)if(x>=70)r.push_back(x);return r;}   // without the key click

int main(){
 // each key: its own sentence and its own number of vibrations, and nothing is done; also while the introduction still plays
 {W w;CHECK(w.rt.practising());const unsigned listens=w.io.listens,answers=w.io.answers,silences=w.io.silences;
  w.tap();w.run(1200);CHECK(w.io.count(Prompt::GuideRead,w.from)==1&&w.io.silences>silences);w.s.audioBusy=false;w.run(400);
  CHECK(lasting(w.io.pulses(w.felt)).size()==1);
  w.mark();w.tap();w.tap();w.run(1500);CHECK(w.io.count(Prompt::GuideRead,w.from)==1);CHECK(lasting(w.io.pulses(w.felt)).size()==2);
  w.mark();w.hold(true,false,1000);w.run(1000);CHECK(w.io.count(Prompt::GuideTalk,w.from)==1);
  {const auto v=lasting(w.io.pulses(w.felt));CHECK(v.size()==1&&v[0]>=300);}
  w.mark();w.tap(false);w.run(800);CHECK(w.io.count(Prompt::GuideStop,w.from)==1&&w.rt.practising());
  w.mark();w.hold(false,true,1800);w.run(900);CHECK(w.rt.practising()==false||w.io.count(Prompt::GuideStop,w.from)==1);
  CHECK(w.quiet()&&w.io.listens==listens&&w.io.answers==answers&&w.rt.readState()==ReadState::Idle);}
 // STOP twice ends it; a READ between them does not count; afterwards the keys work again
 {W w;w.done();w.tap(false);w.run(600);w.tap();w.run(1200);w.tap(false);w.run(600);CHECK(w.rt.practising());
  w.mark();w.tap(false);w.run(600);CHECK(!w.rt.practising()&&w.io.count(Prompt::Ready,w.from)==1);
  CHECK(w.quiet());w.tap();w.run(1500);CHECK(w.io.previews+w.io.captures>0);}
 // the introduction is not "the last answer": repeating after the practice has nothing to say
 {W w;w.done();w.tap(false);w.run(600);w.tap(false);w.run(600);const unsigned a=w.io.answers;w.mark();w.tap();w.tap();w.run(1500);
  CHECK(w.io.answers==a&&w.io.count(Prompt::NothingToRepeat,w.from)==1);}
 // the volume key: held STOP is explained too and changes nothing
 {W w;w.done();w.mark();w.hold(false,true,1800);w.run(900);CHECK(w.rt.practising()&&w.io.volumes==0&&w.io.count(Prompt::GuideStop,w.from)==1);
  const auto v=lasting(w.io.pulses(w.felt));CHECK(v.size()==1&&v[0]>=300);}
 // ... also over the watch's own words: held is not taken for two short presses
 {W w;for(int i=0;i<2;i++){w.mark();w.s.audioBusy=true;w.hold(false,true,1800);w.run(900);const auto v=lasting(w.io.pulses(w.felt));
   CHECK(w.rt.practising()&&v.size()==1&&v[0]>=300);}}
 // SOS keys: real, but with the countdown. STOP cancels it ...
 {W w;w.done();w.mark();w.hold(true,true,3300);w.run(500);CHECK(!w.rt.practising()&&w.io.sos==0&&w.io.count(Prompt::SosCountdown,w.from)==1);
  w.tap(false);w.run(8000);CHECK(w.io.sos==0&&w.io.count(Prompt::SosCancelled,w.from)==1);}
 // ... and without STOP it goes out as the keys' own alarm
 {W w;w.done();w.hold(true,true,3300);w.run(7000);CHECK(w.io.sos==1&&w.io.kind==agent::SosKind::Manual);}
 // 30 s without a key: over, and said; a long introduction does not use them up
 {W w;w.run(40000);CHECK(w.rt.practising());w.done();w.run(25000);CHECK(w.rt.practising());w.mark();w.run(7000);
  CHECK(!w.rt.practising()&&w.io.count(Prompt::Ready,w.from)==1);}
 // a fall: its question, at once, and STOP answers that question
 {W w;w.done();w.mark();const uint32_t t0=w.t;while(w.t<t0+9000){const uint32_t e=w.t-t0;w.s.azMg=e<320?150:e<380?3600:1010;w.run(10);}
  CHECK(!w.rt.practising()&&w.io.count(Prompt::FallQuestion,w.from)>=1&&w.io.count(Prompt::Ready,w.from)==0);
  w.tap(false);w.run(300);CHECK(w.io.count(Prompt::FallCancelled,w.from)==1);}
 // an alarm that comes due rings at once, however busily the keys are tried; the tap that was on its way does not close it
 {W w({},false);w.s.clockValid=true;w.s.localMin=kMonday+449;w.run(100);w.ask("alarm=184770");CHECK(w.rt.alarmCount()==1);w.begin(false);CHECK(w.rt.practising());
  w.tap(false);w.run(600);w.tap();w.run(1000);w.s.localMin=kMonday+450;w.hold(false,true,60);w.run(400);
  CHECK(w.rt.alarmRinging()&&!w.rt.practising()&&w.io.count(Prompt::AlarmOff)==0);w.run(1500);CHECK(w.io.count(Prompt::AlarmRinging)>=1);
  w.tap(false);w.run(600);CHECK(!w.rt.alarmPending()&&w.io.count(Prompt::AlarmOff)==1);}
 // a reminder does not wait for the practice either
 {W w({},false);w.ask("remind=1");w.begin(false);for(int i=0;i<8;i++){w.tap();w.run(9800);}
  CHECK(!w.rt.practising()&&w.io.count(Prompt::ReminderDue)==1);}
 // smoke alarm heard meanwhile: said as always
 {PocConfig c;c.soundWatch=true;W w(c);w.done();w.rt.onSoundAlert(sensors::SoundAlert::SmokeAlarm,w.t);w.run(500);CHECK(w.io.count(Prompt::SoundSmoke)==1);}
 // the server learns from the state line that this watch can do it; only with a microphone, and never instead of the position
 {W w({},false);char out[agent::kStateCap];w.rt.deviceState(out,sizeof out);CHECK(std::string(out).find(";prac=1")!=std::string::npos);}
 {agent::DeviceState d;d.mic=true;d.practice=true;d.locValid=true;d.latE7=410123456;d.lonE7=289765432;char out[agent::kStateCap];
  agent::formatDeviceState(d,out,sizeof out);const std::string all=out;CHECK(all.find(";loc=")<all.find(";prac=1")&&all.find(";prac=1")!=std::string::npos);
  CHECK(agent::formatDeviceState(d,out,all.size()-2)>0&&std::string(out).find(";loc=")!=std::string::npos&&std::string(out).find("prac")==std::string::npos);}
 // a failed reply or an unknown value starts nothing
 {W w({},false);w.hold(true,false,1300);w.run(100);w.rt.onAgentReply(ReadResult::Ok,"practice=1",true,w.t);CHECK(!w.rt.practising());}
 {W w({},false);w.hold(true,false,1300);w.run(100);w.rt.onAgentReply(ReadResult::Network,"practice",false,w.t);CHECK(!w.rt.practising());}
 std::printf("practice_flow_test: %u checks, %u failed\n",checks,bad);return bad!=0;}
