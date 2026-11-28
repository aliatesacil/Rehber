#include "../../firmware/esp32/RehberV10/ReadVoice.h"
#include "../../firmware/esp32/RehberV10/SessionUtcClock.h"
#include <algorithm>
#include <cassert>
#include <iostream>
#include <vector>
using namespace rehber_v10;
// Valid frame framing with a simulated decoder/sink; production session,
// button, voice, MP3 scheduler and UTC holdover run together in board order.
std::vector<uint8_t> bytes(144*4,0);
ReadClip clips(ReadNotice){return {bytes.data(),bytes.size()};}
struct Audio:AudioIo,AudioI2s,SpeechMp3Decoder {
 bool amp=false,running=false,fail=false;size_t budget=512;unsigned starts=0;
 bool amplifier(bool on)override{amp=on;return true;}
 void emergencyReset()override{amp=false;}
 bool start16kStereo16()override{running=true;++starts;return true;}
 bool write(const int16_t*,size_t n,size_t &accepted)override{assert(amp&&running);accepted=std::min(n,budget);budget-=accepted;return true;}
 void stopAndClear()override{assert(!amp);running=false;}
 bool begin()override{return !fail;}
 bool decode(const uint8_t*,size_t,int16_t *p,size_t &n)override{n=576;std::fill(p,p+n,1000);return !fail;}
 void end()override{}
};
struct Io:ReadSessionIo {
 ReadVoice &voice;SessionUtcClock &clock;Audio &audio;
 bool available=true,clockReady=false;unsigned captures=0,modems=0,cancels=0;
 Io(ReadVoice &v,SessionUtcClock &c,Audio &a):voice(v),clock(c),audio(a){}
 bool canBegin()const override{return available&&!voice.busy();}
 bool startClock(uint32_t)override{return true;}
 ReadStep clockProgress(uint32_t)override{return clockReady?ReadStep::Ready:ReadStep::Waiting;}
 bool startAimPrompt(uint32_t now)override{return voice.request(ReadNotice::AimReady,now);}
 ReadStep aimPromptProgress()const override{
  if(voice.notice()!=ReadNotice::AimReady)return ReadStep::Failed;
  if(voice.state()==ReadVoiceState::Done)return ReadStep::Ready;
  return voice.busy()?ReadStep::Waiting:ReadStep::Failed;
 }
 bool captureClockReady(uint32_t now)const override{return clock.reusable(now);}
 bool startCapture(uint32_t now)override{assert(!audio.amp&&!audio.running&&!voice.busy()&&clock.reusable(now));++captures;return true;}
 ReadStep captureProgress()const override{return ReadStep::Waiting;}
 bool startModem(uint32_t)override{++modems;return true;}
 ReadStep modemProgress()const override{return ReadStep::Waiting;}
 bool startProbe(uint32_t)override{return true;}
 ReadStep probeProgress()const override{return ReadStep::Waiting;}
 bool startNetwork(uint32_t)override{return true;}
 ReadStep requestData(uint32_t)override{return ReadStep::Waiting;}
 ReadStep startUpload(uint32_t)override{return ReadStep::Waiting;}
 ReadStep exchangeProgress()const override{return ReadStep::Waiting;}
 void cancel(uint32_t)override{++cancels;voice.stop();clock.clear();}
 bool cleanupDone(uint32_t)override{return !voice.speaking();}
};
struct Run {
 Audio audio;AudioSpeech speech{audio,audio};Mp3Speech player{speech,audio};ReadVoice voice{player,clips};
 SessionUtcClock clock;Io io{voice,clock,audio};ReadSession session{io};ReadControl control{session};
 uint32_t now=0;bool pressed=false,stop=false,modifier=false,resources=true;unsigned started=0,confirmed=0,refused=0;
 void tick(){
  ++now;clock.expire(now);session.poll(now,stop);
  audio.budget=std::min(size_t(512),audio.budget+16);
  voice.poll(now,resources&&(!session.active()||session.allowsPromptAudio()),stop);
  const auto action=control.poll(now,pressed,stop,modifier,voice.busy());
  if(action==ReadAction::Started)++started;
  if(action==ReadAction::CaptureConfirmed)++confirmed;
  if(action==ReadAction::CaptureRefused)++refused;
  if(session.state()==ReadState::Clock||session.allowsPromptAudio()||session.waitingForCapture())assert(!io.captures&&!io.modems);
 }
 void wait(unsigned ms){while(ms--)tick();}
 void gesture(){pressed=true;wait(80);pressed=false;wait(30);}
 void begin(){wait(30);gesture();assert(started==1&&(session.state()==ReadState::Clock||session.allowsPromptAudio()));}
 void ready(){GnssUtcSample s{};s.epochMs=1760000000000LL;s.receivedAtMs=now;s.accuracyNs=1000;assert(clock.capture(s,now));io.clockReady=true;}
 void aim(){ready();for(unsigned i=0;i<2000&&!session.waitingForCapture();++i)tick();assert(session.waitingForCapture()&&!voice.busy()&&!audio.amp);wait(30);}
 void failed(ReadFault f){wait(2);assert(session.state()==ReadState::Fault&&session.fault()==f&&!io.captures&&!io.modems&&!audio.amp);}
};
int main(){unsigned cases=0;
 for(size_t i=0;i<bytes.size();i+=144){bytes[i]=255;bytes[i+1]=0xf3;bytes[i+2]=0x48;bytes[i+3]=0xc4;}
 for(uint32_t start:{0u,0xffffff00u}){Run r;r.now=start;r.begin();r.aim();r.wait(500);assert(!r.io.captures);r.gesture();assert(r.confirmed==1&&r.io.captures==1&&r.session.state()==ReadState::Capture);r.gesture();assert(r.io.captures==1);++cases;}
 // A gesture during GPS, or held across prompt completion, must be discarded.
 for(bool hold:{false,true}){Run r;r.begin();if(hold){r.pressed=true;r.wait(80);}else r.gesture();r.aim();r.pressed=false;r.wait(30);assert(!r.io.captures);r.gesture();assert(r.io.captures==1);++cases;}
 {Run r;r.begin();r.ready();r.wait(5);assert(r.voice.speaking());r.gesture();r.wait(1000);assert(r.session.waitingForCapture()&&!r.io.captures);r.gesture();assert(r.io.captures==1);++cases;}
 // Resource contention leaves the prompt pending and cannot arm capture.
 {Run r;r.begin();r.resources=false;r.ready();r.wait(1000);r.gesture();assert(r.voice.state()==ReadVoiceState::Pending&&!r.audio.starts&&!r.io.captures);r.resources=true;r.wait(1000);r.gesture();assert(r.io.captures==1);++cases;}
 {Run r;r.begin();r.resources=false;r.ready();r.wait(30100);r.failed(ReadFault::Timeout);++cases;}
 {Run r;r.begin();r.audio.fail=true;r.ready();r.wait(1000);r.failed(ReadFault::Prompt);++cases;}
 // STOP during GPS, pending speech, playing speech and aim erases all work.
 for(unsigned phase=0;phase<4;++phase){Run r;r.begin();if(phase==1){r.resources=false;r.ready();r.wait(2);}if(phase==2){r.ready();r.wait(50);assert(r.audio.amp);}if(phase==3)r.aim();r.stop=true;r.wait(30);r.failed(ReadFault::Cancelled);r.pressed=true;r.stop=false;r.wait(80);r.pressed=false;r.wait(30);assert(r.started==1);++cases;}
 for(uint32_t start:{0u,0xffffff00u}){Run r;r.now=start;r.begin();r.aim();r.wait(30000);r.failed(ReadFault::Timeout);++cases;}
 {Run r;r.begin();r.aim();r.pressed=true;r.wait(40);r.modifier=true;r.wait(10);r.modifier=false;r.pressed=false;r.wait(30);assert(!r.io.captures);r.gesture();assert(r.io.captures==1);++cases;}
 // A valid cached sample can lose 60 s of headroom during the aiming wait.
 {Run r;r.ready();r.now+=239000;assert(r.clock.reusable(r.now));r.begin();r.wait(1000);assert(r.session.waitingForCapture());r.gesture();r.failed(ReadFault::Clock);assert(r.refused==1);++cases;}
 {Run r;r.begin();r.aim();assert(r.voice.request(ReadNotice::Device,r.now));r.pressed=true;r.wait(80);r.pressed=false;r.wait(30);assert(!r.io.captures);r.wait(2);r.gesture();assert(!r.io.captures);r.voice.stop();r.wait(30);r.gesture();assert(r.io.captures==1);++cases;}
 std::cout<<cases<<" integrated READ aiming scenarios PASS; actual session/button/voice/UTC controllers, simulated camera and audio only\n";
}
