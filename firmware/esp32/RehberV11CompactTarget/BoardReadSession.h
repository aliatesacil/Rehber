#ifndef REHBER_V11_COMPACT_TARGET_BOARDREADSESSION_H
#define REHBER_V11_COMPACT_TARGET_BOARDREADSESSION_H
// Application wiring: included after the single shared peripheral/UART owners.
// All actions run on the loop task. The camera worker alone owns SDK teardown.
class BoardReadSession final:public rehber_v10::ReadSessionIo {
 public:
  bool canBegin()const override{
    return initialized&&cameraAvailable&&readIds.ready()&&settings.ready()&&peripheralsIdle()&&
      !gps.active()&&!route.active()&&!probePending&&!upload.active()&&!settingsUpload.active()&&!draining&&
      !transfer.active()&&power.state()==NrfBoardState::Off&&power.peripheralsSafe();
  }
  bool startClock(uint32_t)override{
    transfer.resetAfterPowerOff();utcClock.clear();gps.cancel();probe.cancel();
    complete_=failed_=exchangeStarted_=radioStopping_=playing_=false;clockStage_=ClockStage::Boot;
    lastTransferFault=NrfOcrFault::None;lastRemoteStatus=0;
    return power.start();
  }
  rehber_v10::ReadStep clockProgress(uint32_t now)override{
    using rehber_v10::ReadStep;
    if(power.state()==NrfBoardState::Fault||power.state()==NrfBoardState::Held)return ReadStep::Failed;
    switch(clockStage_){
    case ClockStage::Boot:
      if(power.ready()&&uint32_t(now-readyAt)>=500){if(!probe.begin())return ReadStep::Failed;clockStage_=ClockStage::Probe;}break;
    case ClockStage::Probe:
      probe.poll();if(probe.state()==NrfProbeState::Failed)return ReadStep::Failed;
      if(probe.state()==NrfProbeState::Matched){if(!gps.begin())return ReadStep::Failed;clockStage_=ClockStage::Gnss;}break;
    case ClockStage::Gnss:{
      gps.poll();if(gps.state()==NrfPositionState::Fault)return ReadStep::Failed;
      NrfPosition position;
      if(gps.fix(now,position)&&utcClock.capture(position,now)&&gps.stop())clockStage_=ClockStage::Stop;
      break;}
    case ClockStage::Stop:
      gps.poll();if(gps.state()==NrfPositionState::Fault)return ReadStep::Failed;
      if(gps.state()==NrfPositionState::Idle){probe.cancel();if(!power.stop())return ReadStep::Failed;clockStage_=ClockStage::Off;}break;
    case ClockStage::Off:
      if(power.state()==NrfBoardState::Off)return utcClock.headroom(now)&&power.peripheralsSafe()?ReadStep::Ready:ReadStep::Failed;
      break;
    }
    return ReadStep::Waiting;
  }
  bool startAimPrompt(uint32_t now)override{return voice.request(rehber_v10::ReadNotice::AimReady,now);}
  rehber_v10::ReadStep aimPromptProgress()const override{
    using rehber_v10::ReadStep;
    if(voice.notice()!=rehber_v10::ReadNotice::AimReady)return ReadStep::Failed;
    return voice.state()==rehber_v10::ReadVoiceState::Done?ReadStep::Ready:voice.busy()?ReadStep::Waiting:ReadStep::Failed;
  }
  bool captureClockReady(uint32_t now)const override{return utcClock.headroom(now);}
  bool startCapture(uint32_t now)override{return shot.start(now);}
  rehber_v10::ReadStep captureProgress()const override{
    using rehber_v10::ReadStep;
    if(shot.state()==ShotState::Fault||power.state()!=NrfBoardState::Off||resetGuard.pending())return ReadStep::Failed;
    if(shot.active())return ReadStep::Waiting;
    return shot.state()==ShotState::Done&&capture.successful()&&capture.quiescent()&&power.state()==NrfBoardState::Off&&power.peripheralsSafe()?ReadStep::Ready:ReadStep::Failed;
  }
  bool startModem(uint32_t)override{probe.cancel();return power.start();}
  rehber_v10::ReadStep modemProgress()const override{
    using rehber_v10::ReadStep;
    if(power.state()==NrfBoardState::Fault||power.state()==NrfBoardState::Held)return ReadStep::Failed;
    return power.ready()&&uint32_t(millis()-readyAt)>=500?ReadStep::Ready:ReadStep::Waiting;
  }
  bool startProbe(uint32_t)override{return probe.begin();}
  rehber_v10::ReadStep probeProgress()const override{
    using rehber_v10::ReadStep;
    if(!power.ready()||probe.state()==NrfProbeState::Failed)return ReadStep::Failed;
    return probe.state()==NrfProbeState::Matched?ReadStep::Ready:ReadStep::Waiting;
  }
  // Registration and TLS belong to the worker transaction begun by startUpload.
  // These inherited interface stages only check that handover is allowed.
  bool startNetwork(uint32_t)override{return power.ready()&&probe.state()==NrfProbeState::Matched&&settings.ready();}
  rehber_v10::ReadStep requestData(uint32_t)override{return power.ready()?rehber_v10::ReadStep::Ready:rehber_v10::ReadStep::Failed;}
  rehber_v10::ReadStep startUpload(uint32_t now)override{
    using rehber_v10::ReadStep;uint64_t utc=0,session=0;char request[33];
    if(!power.ready()||gps.active()||!utcClock.headroom(now,300000)||!utcClock.estimate(now,utc)||!readIds.next(session,request))return ReadStep::Failed;
    const bool started=transfer.begin(settings.endpoint(),session,utc,request,capture.jpeg(),capture.bytes(),now);
    rc_erase(request,sizeof(request));probe.cancel();exchangeStarted_=started;
    return started?ReadStep::Ready:ReadStep::Failed;
  }
  rehber_v10::ReadStep exchangeProgress()const override{return failed_?rehber_v10::ReadStep::Failed:complete_?rehber_v10::ReadStep::Ready:rehber_v10::ReadStep::Waiting;}
  void service(uint32_t now,rehber_v10::ReadState state){
    if(state==rehber_v10::ReadState::Probe&&power.ready())probe.poll();
    if(!exchangeStarted_||state==rehber_v10::ReadState::Cleanup)return;
    if(transfer.active()){
      if(!power.ready()){failed_=true;transfer.cancel();return;}
      transfer.poll(now);
    }
    if(!transfer.borrowsInputs()&&capture.quiescent())capture.release();
    if(transfer.state()==NrfOcrState::Fault){failed_=true;return;}
    if(transfer.state()!=NrfOcrState::Done)return;
    if(!radioStopping_){radioStopping_=true;if(!power.stop())failed_=true;return;}
    if(power.state()==NrfBoardState::Held||power.state()==NrfBoardState::Fault){failed_=true;return;}
    if(power.state()!=NrfBoardState::Off)return;
    if(!playing_){
      if(!peripheralsIdle()||!power.peripheralsSafe()||!mp3.start(transfer.audio(),transfer.audioBytes(),now)){failed_=true;return;}
      playing_=true;
    }
    mp3.poll(now,false);
    if(!mp3.active()){
      complete_=mp3.state()==rehber_v10::Mp3SpeechState::Done;failed_=!complete_;
      // MP3 no longer borrows the response; only now may its storage be erased.
      transfer.resetAfterPowerOff();exchangeStarted_=false;playing_=false;
    }
  }
  void cancel(uint32_t)override{
    lastTransferFault=transfer.fault();lastRemoteStatus=transfer.remoteStatus();
    voice.stop();mp3.stop();transfer.cancel(); // Stop decoder before response release.
    haptic.stop();readHaptic=false;
    gps.cancel();probe.cancel();utcClock.clear();shot.cancel();power.stop();
    playing_=false;complete_=false;
  }
  bool cleanupDone(uint32_t)override{
    if(shot.active()||capture.busy()||!capture.quiescent()||resetGuard.pending()||mp3.active()||voice.busy()||power.state()!=NrfBoardState::Off)return false;
    capture.release();transfer.resetAfterPowerOff();exchangeStarted_=false;
    return power.peripheralsSafe()&&audioI2s.healthy();
  }
  NrfOcrFault lastTransferFault=NrfOcrFault::None;uint16_t lastRemoteStatus=0;
 private:
  enum class ClockStage {Boot,Probe,Gnss,Stop,Off};ClockStage clockStage_=ClockStage::Boot;
  bool complete_=false,failed_=false,exchangeStarted_=false,radioStopping_=false,playing_=false;
};

#endif // REHBER_V11_COMPACT_TARGET_BOARDREADSESSION_H
