#include "../../firmware/esp32/RehberV10/ReadVoice.h"
#include <algorithm>
#include <cassert>
#include <iostream>
#include <vector>
using namespace rehber_v10;
std::vector<uint8_t> bytes(144*4,0);
ReadClip clips(ReadNotice){return {bytes.data(),bytes.size()};}
ReadClip invalid(ReadNotice){return {nullptr,100};}
struct Audio:AudioIo,AudioI2s,SpeechMp3Decoder {
 bool amp=false,running=false,fail=false;size_t samples=0,budget=512;unsigned starts=0,decodes=0,ends=0;
 bool amplifier(bool on)override{amp=on;return true;}
 void emergencyReset()override{amp=false;}
 bool start16kStereo16()override{running=true;++starts;return true;}
 bool write(const int16_t *p,size_t n,size_t &accepted)override{assert(amp&&running);accepted=std::min(n,budget);budget-=accepted;for(size_t i=0;i<accepted;++i)assert(p[2*i]==p[2*i+1]);samples+=accepted;return true;}
 void stopAndClear()override{assert(!amp);running=false;}
 bool begin()override{return !fail;}
 bool decode(const uint8_t*,size_t,int16_t *p,size_t &n)override{++decodes;n=576;std::fill(p,p+n,1000);return !fail;}
 void end()override{++ends;}
};
struct Run {
 Audio a;AudioSpeech speech{a,a};Mp3Speech player{speech,a};ReadVoice voice{player,clips};uint32_t now=0;
 void tick(bool idle=true,bool inhibited=false,unsigned delta=1){now+=delta;a.budget=std::min(size_t(512),a.budget+16);voice.poll(now,idle,inhibited);}
 void finish(){for(unsigned i=0;i<20000&&voice.busy();++i)tick();assert(!voice.busy());}
};
struct SessionIo:ReadSessionIo {
 ReadVoice &voice;bool settled=false;unsigned cancellations=0;
 explicit SessionIo(ReadVoice &v):voice(v){}
 bool canBegin()const override{return !voice.busy();}
 bool startClock(uint32_t)override{return true;}
 ReadStep clockProgress(uint32_t)override{return ReadStep::Failed;}
 bool startAimPrompt(uint32_t)override{assert(false);return false;}
 ReadStep aimPromptProgress()const override{return ReadStep::Failed;}
 bool captureClockReady(uint32_t)const override{return false;}
 bool startCapture(uint32_t)override{assert(false);return false;}
 ReadStep captureProgress()const override{return ReadStep::Failed;}
 bool startModem(uint32_t)override{assert(false);return false;}
 ReadStep modemProgress()const override{return ReadStep::Failed;}
 bool startProbe(uint32_t)override{assert(false);return false;}
 ReadStep probeProgress()const override{return ReadStep::Failed;}
 bool startNetwork(uint32_t)override{assert(false);return false;}
 ReadStep requestData(uint32_t)override{return ReadStep::Failed;}
 ReadStep startUpload(uint32_t)override{return ReadStep::Failed;}
 ReadStep exchangeProgress()const override{return ReadStep::Failed;}
 void cancel(uint32_t)override{++cancellations;voice.stop();}
 bool cleanupDone(uint32_t)override{return settled&&!voice.speaking();}
};
int main(){unsigned cases=0;
 for(size_t i=0;i<bytes.size();i+=144){bytes[i]=255;bytes[i+1]=0xf3;bytes[i+2]=0x48;bytes[i+3]=0xc4;}
 for(int notice=int(ReadNotice::Unavailable);notice<int(ReadNotice::Count);++notice){Run r;assert(r.voice.request(ReadNotice(notice),0));r.finish();assert(r.voice.state()==ReadVoiceState::Done&&r.a.starts==1&&r.a.samples==4*576&&!r.a.amp&&!r.player.active());++cases;}
 {Run r;assert(!r.voice.request(ReadNotice::None,0)&&!r.voice.request(ReadNotice::Count,0)&&!r.voice.request(ReadNotice(-1),0));assert(!r.a.starts);++cases;}
 {Run r;assert(r.voice.request(ReadNotice::Setup,0));assert(!r.voice.request(ReadNotice::Clock,1));for(int i=0;i<100;++i)r.tick(false);assert(!r.a.starts&&r.voice.notice()==ReadNotice::Setup);r.finish();assert(r.voice.state()==ReadVoiceState::Done);++cases;}
 {Run r;assert(r.voice.request(ReadNotice::Clock,0));for(int i=0;i<30000;++i)r.tick(false);assert(r.voice.state()==ReadVoiceState::Dropped&&!r.a.starts);for(int i=0;i<100;++i)r.tick();assert(!r.a.starts);++cases;}
 for(bool speaking:{false,true})for(bool physical:{false,true}){Run r;assert(r.voice.request(ReadNotice::Setup,0));if(speaking){for(int i=0;i<50;++i)r.tick();assert(r.a.amp);}if(physical)r.tick(true,true);else r.voice.stop();assert(r.voice.state()==ReadVoiceState::Cancelled&&!r.voice.busy()&&!r.a.amp&&!r.player.active());r.finish();assert(r.voice.request(ReadNotice::Clock,r.now));r.finish();assert(r.voice.state()==ReadVoiceState::Done);++cases;}
 for(bool speaking:{false,true}){Run r;assert(r.voice.request(ReadNotice::Setup,0));if(speaking){for(int i=0;i<50;++i)r.tick();}r.tick(true,false,101);assert(r.voice.state()==ReadVoiceState::Cancelled&&!r.a.amp);++cases;}
 {Run r;assert(r.player.start(bytes.data(),bytes.size(),0));assert(r.voice.request(ReadNotice::Setup,0));for(int i=0;i<30;++i)r.tick();assert(r.voice.state()==ReadVoiceState::Pending&&r.player.active()&&!r.a.starts);r.voice.stop();assert(r.player.active());r.player.stop();++cases;}
 {Run r;assert(r.voice.request(ReadNotice::Setup,0));for(int i=0;i<50;++i)r.tick();assert(r.a.amp);r.tick(false);assert(!r.a.amp&&r.voice.state()==ReadVoiceState::Cancelled);++cases;}
 {Run r;r.a.fail=true;assert(r.voice.request(ReadNotice::Device,0));r.finish();assert(r.voice.state()==ReadVoiceState::Fault&&!r.a.amp);unsigned starts=r.a.starts;for(int i=0;i<100;++i)r.tick();assert(r.a.starts==starts);++cases;}
 {Run r;ReadVoice voice(r.player,invalid);assert(voice.request(ReadNotice::Setup,0));voice.poll(1,true,false);assert(voice.state()==ReadVoiceState::Fault&&!r.player.active());++cases;}
 {Run r;ReadVoice voice(r.player,nullptr);assert(voice.request(ReadNotice::Setup,0));voice.poll(1,true,false);assert(voice.state()==ReadVoiceState::Fault&&!r.player.active());++cases;}
 {Run r;r.now=0xfffffff0;assert(r.voice.request(ReadNotice::Setup,r.now));r.finish();assert(r.voice.state()==ReadVoiceState::Done);++cases;}
 {Run r;assert(r.voice.request(ReadNotice::Camera,0));for(int i=0;i<50;++i)r.tick();assert(!r.voice.request(ReadNotice::Setup,r.now)&&r.voice.notice()==ReadNotice::Camera);r.finish();assert(r.voice.state()==ReadVoiceState::Done);++cases;}
 {Run r;const uint8_t first=bytes[0];bytes[0]=0;assert(r.voice.request(ReadNotice::Device,0));r.finish();assert(r.voice.state()==ReadVoiceState::Fault&&!r.a.starts);bytes[0]=first;++cases;}
 {Run r;const auto saved=bytes;bytes.resize(32001);assert(r.voice.request(ReadNotice::Device,0));r.finish();assert(r.voice.state()==ReadVoiceState::Fault&&!r.player.active()&&!r.a.starts);bytes=saved;++cases;}
 // A sink that accepts only one frame each millisecond still makes progress,
 // so AudioSpeech does not time out; the notice's own 15 s cap must stop it.
 {Run r;const auto saved=bytes;bytes.resize(144*200);for(size_t i=0;i<bytes.size();i+=144){bytes[i]=255;bytes[i+1]=0xf3;bytes[i+2]=0x48;bytes[i+3]=0xc4;}
  assert(r.voice.request(ReadNotice::Device,0));
  while(r.voice.busy()&&r.now<16000){r.a.budget=1;r.voice.poll(++r.now,true,false);}
  assert(r.voice.state()==ReadVoiceState::Cancelled&&r.now==15001&&!r.a.amp&&!r.player.active());bytes=saved;++cases;}
 // The actual portable session and voice controllers together: a pending
 // notice must wait for async cleanup without preventing it from completing.
 {Run r;SessionIo io(r.voice);ReadSession session(io);assert(session.begin(0));session.poll(1,false);
  assert(session.state()==ReadState::Cleanup&&session.failedAt()==ReadState::Clock);
  assert(r.voice.request(readFailureNotice(session.fault(),session.failedAt(),UploadFault::None),1));
  for(uint32_t now=2;now<100;++now){session.poll(now,false);r.voice.poll(now,!session.active(),false);}
  assert(session.active()&&r.voice.state()==ReadVoiceState::Pending&&!r.a.starts);
  io.settled=true;session.poll(100,false);assert(!session.active()&&io.cancellations==1);
  r.now=99;r.finish();assert(r.voice.state()==ReadVoiceState::Done&&r.a.starts==1);++cases;}
 assert(readFailureNotice(ReadFault::None,ReadState::Idle,UploadFault::None)==ReadNotice::None);++cases;
 assert(readFailureNotice(ReadFault::Cancelled,ReadState::Exchange,UploadFault::Certificate)==ReadNotice::None);++cases;
 for(auto pair:{std::pair<ReadFault,ReadNotice>{ReadFault::Unavailable,ReadNotice::Unavailable},{ReadFault::Clock,ReadNotice::Clock},{ReadFault::Capture,ReadNotice::Camera},{ReadFault::Modem,ReadNotice::Connection},{ReadFault::Probe,ReadNotice::Connection},{ReadFault::Network,ReadNotice::Connection},{ReadFault::Data,ReadNotice::Connection},{ReadFault::PollLate,ReadNotice::Device},{ReadFault::Prompt,ReadNotice::Device}}){assert(readFailureNotice(pair.first,ReadState::Idle,UploadFault::None)==pair.second);++cases;}
 for(auto pair:{std::pair<ReadState,ReadNotice>{ReadState::Clock,ReadNotice::Clock},{ReadState::AimPrompt,ReadNotice::Timeout},{ReadState::Aim,ReadNotice::Timeout},{ReadState::Capture,ReadNotice::Camera},{ReadState::Modem,ReadNotice::Connection},{ReadState::Probe,ReadNotice::Connection},{ReadState::Network,ReadNotice::Connection},{ReadState::Data,ReadNotice::Connection},{ReadState::Exchange,ReadNotice::Timeout}}){assert(readFailureNotice(ReadFault::Timeout,pair.first,UploadFault::None)==pair.second);++cases;}
 for(auto pair:{std::pair<UploadFault,ReadNotice>{UploadFault::Clock,ReadNotice::Clock},{UploadFault::Certificate,ReadNotice::SecureConnection},{UploadFault::Tls,ReadNotice::SecureConnection},{UploadFault::Configuration,ReadNotice::Setup},{UploadFault::Image,ReadNotice::Camera},{UploadFault::PdpLost,ReadNotice::Connection},{UploadFault::Transport,ReadNotice::Connection},{UploadFault::Response,ReadNotice::Service},{UploadFault::Timeout,ReadNotice::Timeout},{UploadFault::None,ReadNotice::Device},{UploadFault::PollLate,ReadNotice::Device},{UploadFault::Protocol,ReadNotice::Device}}){assert(readFailureNotice(ReadFault::Exchange,ReadState::Exchange,pair.first)==pair.second);++cases;}
 std::cout<<cases<<" offline READ voice scenarios PASS; shared-player ownership, cleanup gating, bounded notices and STOP; simulated audio only\n";
}
