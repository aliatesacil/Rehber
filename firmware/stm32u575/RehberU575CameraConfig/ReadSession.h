#pragma once
#include <cstdint>
namespace rehber_v10 {
enum class ReadStep { Waiting, Ready, Failed };
enum class ReadState { Idle, Clock, AimPrompt, Aim, Capture, Modem, Probe, Network, Data, Exchange, Cleanup, Done, Fault };
enum class ReadFault { None, Unavailable, Clock, Capture, Modem, Probe, Network, Data, Exchange, Timeout, PollLate, Cancelled, Prompt };
// Drivers are polled separately by the single loop owner. Actions must be
// bounded; Ready from requestData/startUpload means accepted exactly once.
struct ReadSessionIo {
 virtual ~ReadSessionIo()=default;
 virtual bool canBegin()const=0;
 virtual bool startClock(uint32_t now)=0;
 virtual ReadStep clockProgress(uint32_t now)=0;
 virtual bool startAimPrompt(uint32_t now)=0;
 virtual ReadStep aimPromptProgress()const=0;
 // Recheck trusted-clock headroom after the user has finished aiming.
 virtual bool captureClockReady(uint32_t now)const=0;
 virtual bool startCapture(uint32_t now)=0;
 virtual ReadStep captureProgress()const=0;
 virtual bool startModem(uint32_t now)=0;
 virtual ReadStep modemProgress()const=0;
 virtual bool startProbe(uint32_t now)=0;
 virtual ReadStep probeProgress()const=0;
 virtual bool startNetwork(uint32_t now)=0;
 virtual ReadStep requestData(uint32_t now)=0;
 virtual ReadStep startUpload(uint32_t now)=0;
 virtual ReadStep exchangeProgress()const=0;
 virtual void cancel(uint32_t now)=0;
 // Called repeatedly after cancellation: finish async camera cleanup and
 // release its image only after the worker is quiescent. Never block for it.
 virtual bool cleanupDone(uint32_t now)=0;
};
class ReadSession {
 public:
  explicit ReadSession(ReadSessionIo &io):io_(io){}
  bool active()const{return state_>=ReadState::Clock&&state_<=ReadState::Cleanup;}
  ReadState state()const{return state_;}
  ReadFault fault()const{return fault_;}
  ReadState failedAt()const{return failedAt_;}
  bool waitingForCapture()const{return state_==ReadState::Aim;}
  bool allowsPromptAudio()const{return state_==ReadState::AimPrompt;}
  bool begin(uint32_t now){
    if(active())return false;
    if(!io_.canBegin()){failedAt_=ReadState::Idle;state_=ReadState::Fault;fault_=ReadFault::Unavailable;return false;}
    fault_=ReadFault::None;failedAt_=ReadState::Idle;last_=now;enter(ReadState::Clock,now);
    if(!io_.startClock(now)){fail(ReadFault::Clock,now);return false;}
    enter(ReadState::Clock,now);return true;
  }
  void cancel(uint32_t now){if(active()&&state_!=ReadState::Cleanup)fail(ReadFault::Cancelled,now);}
  // Caller supplies one fresh debounced release, never a queued/held press.
  // Prompt completion alone cannot start the camera or modem.
  bool confirmCapture(uint32_t now,bool inhibited=false){
    if(!waitingForCapture())return false;
    if(inhibited){fail(ReadFault::Cancelled,now);return false;}
    if(uint32_t(now-last_)>100){fail(ReadFault::PollLate,now);return false;}
    if(uint32_t(now-at_)>=30000){fail(ReadFault::Timeout,now);return false;}
    last_=now;
    if(!io_.captureClockReady(now)){fail(ReadFault::Clock,now);return false;}
    if(!io_.startCapture(now)){fail(ReadFault::Capture,now);return false;}
    enter(ReadState::Capture,now);return true;
  }
  void poll(uint32_t now,bool inhibited){
    if(!active())return;
    // Remain busy until the actual worker is quiescent, even after a deadline.
    if(state_==ReadState::Cleanup){if(io_.cleanupDone(now))state_=ReadState::Fault;return;}
    if(inhibited){fail(ReadFault::Cancelled,now);return;}
    if(uint32_t(now-last_)>100){fail(ReadFault::PollLate,now);return;}last_=now;
    const uint32_t limit=state_==ReadState::Clock?120000:(state_==ReadState::AimPrompt||state_==ReadState::Aim)?30000:state_==ReadState::Capture?10000:state_==ReadState::Modem?45000:
      state_==ReadState::Probe?3000:state_==ReadState::Network?100000:state_==ReadState::Data?160000:440000;
    if(uint32_t(now-at_)>=limit){fail(ReadFault::Timeout,now);return;}
    ReadStep step=ReadStep::Waiting;
    switch(state_){
      case ReadState::Clock:
        step=io_.clockProgress(now);
        if(step==ReadStep::Failed){fail(ReadFault::Clock,now);return;}
        if(step==ReadStep::Ready){enter(ReadState::AimPrompt,now);if(!io_.startAimPrompt(now))fail(ReadFault::Prompt,now);}break;
      case ReadState::AimPrompt:
        step=io_.aimPromptProgress();
        if(step==ReadStep::Failed)fail(ReadFault::Prompt,now);
        else if(step==ReadStep::Ready)enter(ReadState::Aim,now);
        break;
      case ReadState::Aim:break;
      case ReadState::Capture:
        step=io_.captureProgress();
        if(step==ReadStep::Failed){fail(ReadFault::Capture,now);return;}
        if(step==ReadStep::Ready){if(!io_.startModem(now))fail(ReadFault::Modem,now);else enter(ReadState::Modem,now);}break;
      case ReadState::Modem:
        step=io_.modemProgress();
        if(step==ReadStep::Failed){fail(ReadFault::Modem,now);return;}
        if(step==ReadStep::Ready){if(!io_.startProbe(now))fail(ReadFault::Probe,now);else enter(ReadState::Probe,now);}break;
      case ReadState::Probe:
        step=io_.probeProgress();
        if(step==ReadStep::Failed){fail(ReadFault::Probe,now);return;}
        if(step==ReadStep::Ready){if(!io_.startNetwork(now))fail(ReadFault::Network,now);else enter(ReadState::Network,now);}break;
      case ReadState::Network:
        step=io_.requestData(now);
        if(step==ReadStep::Failed)fail(ReadFault::Network,now);
        else if(step==ReadStep::Ready)enter(ReadState::Data,now);
        break;
      case ReadState::Data:
        step=io_.startUpload(now);
        if(step==ReadStep::Failed)fail(ReadFault::Data,now);
        else if(step==ReadStep::Ready)enter(ReadState::Exchange,now);
        break;
      case ReadState::Exchange:
        step=io_.exchangeProgress();
        if(step==ReadStep::Failed)fail(ReadFault::Exchange,now);
        else if(step==ReadStep::Ready)state_=ReadState::Done;
        break;
      default:break;
    }
  }
 private:
  void enter(ReadState state,uint32_t now){state_=state;at_=now;}
  void fail(ReadFault fault,uint32_t now){failedAt_=state_;fault_=fault;io_.cancel(now);enter(ReadState::Cleanup,now);}
  ReadSessionIo &io_;ReadState state_=ReadState::Idle,failedAt_=ReadState::Idle;ReadFault fault_=ReadFault::None;
  uint32_t last_=0,at_=0;
};
// A debounced short release starts one request. Require stable release after
// boot, inhibition, busy state or a USB modifier. No queued or held retries.
enum class ReadGesture { None, Short, Navigation };
class ReadButton {
 public:
  bool poll(uint32_t now,bool pressed,bool inhibited,bool serviceModifier){
    return gesture(now,pressed,inhibited,serviceModifier,false)==ReadGesture::Short;
  }
  ReadGesture gesture(uint32_t now,bool pressed,bool inhibited,bool serviceModifier,bool allowNavigation){
    if(!initialized_){initialized_=true;raw_=pressed;changed_=now;}
    if(pressed!=raw_){raw_=pressed;changed_=now;}
    if(!allowNavigation)navigationCandidate_=false;
    if(inhibited||serviceModifier){armed_=candidate_=navigationCandidate_=false;return ReadGesture::None;}
    if(uint32_t(now-changed_)<20)return ReadGesture::None;
    if(!pressed){
      const bool fire=candidate_&&uint32_t(now-downAt_)>=30&&uint32_t(now-downAt_)<=1500;
      armed_=true;candidate_=false;return fire?ReadGesture::Short:ReadGesture::None;
    }
    if(armed_){armed_=false;candidate_=true;navigationCandidate_=allowNavigation;downAt_=now;}
    if(candidate_&&uint32_t(now-downAt_)>=3000){
      candidate_=false; // Consume the hold once, even if navigation is unavailable.
      return allowNavigation&&navigationCandidate_?ReadGesture::Navigation:ReadGesture::None;
    }
    return ReadGesture::None;
  }
 private:
  bool initialized_=false,raw_=false,armed_=false,candidate_=false,navigationCandidate_=false;
  uint32_t changed_=0,downAt_=0;
};
enum class ReadAction { None, Started, Refused, CaptureConfirmed, CaptureRefused, NavigationRequested };
// Single owner of the physical READ gesture. Busy/voice/modifier states erase
// partial gestures, so the first release after the prompt cannot reuse a press
// made during GPS acquisition or speech.
class ReadControl {
 public:
  explicit ReadControl(ReadSession &session):session_(session){}
  ReadAction poll(uint32_t now,bool pressed,bool inhibited,bool serviceModifier,bool voiceBusy,bool allowNavigation=false){
    const bool busy=session_.active()&&!session_.waitingForCapture();
    const auto gesture=button_.gesture(now,pressed,inhibited||busy||voiceBusy,serviceModifier,allowNavigation&&!session_.active());
    if(gesture==ReadGesture::None)return ReadAction::None;
    if(gesture==ReadGesture::Navigation)return ReadAction::NavigationRequested;
    if(session_.waitingForCapture())return session_.confirmCapture(now,inhibited)?ReadAction::CaptureConfirmed:ReadAction::CaptureRefused;
    return session_.begin(now)?ReadAction::Started:ReadAction::Refused;
  }
 private:
  ReadSession &session_;ReadButton button_;
};
}
