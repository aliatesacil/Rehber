// "pulse" action (v14, TELEFONSUZ_AJAN.md section 4.20): cancel, SOS first, time limit, the spoken number, no vibration or speech while measuring.
#include "../../firmware/poc/PocRuntime.h"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
using namespace rehber; using namespace rehber::poc;
static unsigned checks=0,bad=0;
#define CHECK(v) do{++checks;if(!(v)){++bad;std::printf("FAIL line %d: %s\n",__LINE__,#v);}}while(0)
struct Io:PocIo{std::vector<Prompt> p;unsigned sos=0,start=0,stop=0,cancels=0,texts=0;uint16_t drive=0;uint32_t driveSum=0;bool has=true;std::vector<uint8_t> ev;
 void motor(uint16_t d)override{drive=d;driveSum+=d;}void requestPreview()override{}void requestCapture(const system::CapturePlan&,UploadTarget)override{}
 void cancelRead()override{++cancels;}void playAnswer(bool)override{}void stopAudio()override{}void prompt(Prompt q)override{p.push_back(q);}
 void earcon(const system::EarconSpec&)override{}void setVolume(system::VolumeLevel)override{}void drumTo(float)override{}void drumStop()override{}
 void bleEvent(const uint8_t q[8])override{ev.push_back(q[1]);}bool startListening()override{return true;}void stopListening(bool)override{}
 void sendAgentText(const char*)override{++texts;}void sendSos(agent::SosKind)override{++sos;}void savePrefs(const PocPrefs&)override{}
 bool startPulse()override{++start;return has;}void stopPulse()override{++stop;}
 bool said(Prompt q)const{for(Prompt x:p)if(x==q)return true;return false;}
 std::string words(size_t from=0)const{std::string s;for(size_t i=from;i<p.size();i++){if(!s.empty())s+=" ";s+=promptText(p[i]);}return s;}};
struct W{Io io;PocRuntime rt{io};PocSensors s;uint32_t t=1000;
 explicit W(PocConfig c={},bool pulse=true){c.micPresent=true;c.pulsePresent=pulse;c.fallMode=FallMode::On;c.wifiCount=1;c.soundWatch=true;s.cellMv=3900;s.keysDirect=true;s.wifiReady=true;rt.begin(t,c);run(300);}
 void run(uint32_t ms){for(uint32_t e=t+ms;t<e;t+=10){s.keyFresh=true;s.imuFresh=t%20==0;s.cellFresh=t%1000==0;rt.step(t,s);}}
 void ask(){s.keys={true,false};run(1300);s.keys={false,false};run(100);}
 void answer(){ask();rt.onAgentReply(ReadResult::Ok,"pulse",true,t);run(50);rt.onPlaybackDone(t);run(30);}};
int main(){
 {W w;w.answer();CHECK(w.rt.readState()==ReadState::Pulse&&w.io.start==1);size_t k=w.io.p.size();w.io.driveSum=0;w.run(14000);
  CHECK(w.io.p.size()==k&&w.io.driveSum==0);                                                   // no speech, no vibration
  w.s.pulseBpm=72;w.run(20);w.s.pulseBpm=0;CHECK(w.rt.readState()==ReadState::Idle&&w.io.stop==1);
  CHECK(w.io.words(k)=="Nabzın dakikada Yetmiş. İki.");}
 {W w;w.answer();w.run(5000);w.s.keys={false,true};w.run(100);w.s.keys={};w.run(100);           // STOP
  CHECK(w.rt.readState()==ReadState::Idle&&w.io.stop==1&&w.io.cancels==0&&!w.io.said(Prompt::PulseIs));
  w.s.pulseBpm=80;w.run(500);CHECK(!w.io.said(Prompt::PulseIs));}
 {W w;w.answer();w.run(3000);w.s.keys={true,true};w.run(3300);w.s.keys={};w.run(100);           // SOS keys
  CHECK(w.io.sos==1&&w.io.stop==1&&w.rt.readState()!=ReadState::Pulse&&!w.io.said(Prompt::PulseFailed));}
 {W w;w.answer();w.run(31000);CHECK(w.io.said(Prompt::PulseFailed)&&w.io.stop==1&&w.rt.readState()==ReadState::Idle&&w.io.sos==0);}   // failed; no SOS starts
 {W w({},false);w.answer();CHECK(w.io.said(Prompt::PulseNone)&&w.io.start==0);}
 {W w;w.s.docked=true;w.run(3000);w.answer();CHECK(w.io.said(Prompt::PulseNotWorn)&&w.io.start==0);}
 {W w;w.answer();w.run(2000);w.rt.onSoundAlert(sensors::SoundAlert::SmokeAlarm,w.t);w.run(300);CHECK(w.io.said(Prompt::SoundSmoke));
  }
 {W w;w.answer();w.run(1000);const uint32_t t0=w.t;for(;w.t<t0+9000;){const uint32_t e=w.t-t0;w.s.azMg=e<320?150:e<380?3600:1010;w.run(10);}
  CHECK(w.io.said(Prompt::FallQuestion)&&w.rt.readState()!=ReadState::Pulse);}
 {static const char* ones[]={"","Bir.","İki.","Üç.","Dört.","Beş.","Altı.","Yedi.","Sekiz.","Dokuz."};static const char* tens[]={"","On.","Yirmi.","Otuz.","Kırk.","Elli.","Altmış.","Yetmiş.","Seksen.","Doksan."};
  size_t most=0;for(int n=30;n<200;n++){W w;w.answer();size_t k=w.io.p.size();w.s.pulseBpm=uint16_t(n);w.run(20);std::string e="Nabzın dakikada";if(n>=100)e+=" Yüz.";if(n/10%10)e+=std::string(" ")+tens[n/10%10];if(n%10)e+=std::string(" ")+ones[n%10];
   CHECK(w.io.words(k)==e);if(w.io.p.size()-k>most)most=w.io.p.size()-k;}CHECK(most<=12);   // the prompt queue holds 12
 }
 {W w;char out[400];w.rt.deviceState(out,sizeof out);std::string a=out;CHECK(a.find(";hr=1")!=std::string::npos);W q({},false);q.rt.deviceState(out,sizeof out);CHECK(std::string(out).find("hr=")==std::string::npos);}
 {W w;w.answer();w.run(3000);w.s.pulseLost=true;w.run(50);CHECK(w.io.said(Prompt::PulseFailed)&&w.io.stop==1&&w.rt.readState()==ReadState::Idle);}   // a dead sensor: at once, not after 30 s
 // the station of the v14 board tells when the charge has ended (AnaKart14.h DockWire): said once, not in quiet mode
 for(bool quiet:{false,true}){PocConfig c;c.quiet=quiet;W w(c);w.s.docked=true;w.run(2000);CHECK(!w.io.said(Prompt::ChargeFull));
  w.s.chargeDone=true;w.run(5000);unsigned n=0;for(Prompt p:w.io.p)n+=p==Prompt::ChargeFull;CHECK(n==(quiet?0u:1u));}
 std::printf("pulse_flow_test: %u checks, %u failed\n",checks,bad);return bad!=0;}
