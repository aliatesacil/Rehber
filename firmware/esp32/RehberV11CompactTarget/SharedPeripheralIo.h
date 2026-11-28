#ifndef REHBER_V11_COMPACT_TARGET_SHAREDPERIPHERALIO_H
#define REHBER_V11_COMPACT_TARGET_SHAREDPERIPHERALIO_H
#include "NrfSystemController.h"
#include "CameraPower.h"
#include "AudioSpeech.h"
namespace rehber_v11 {
class SharedCameraIo final:public rehber_v10::CameraPowerIo {
 public:
  SharedCameraIo(NrfSystemController& p,rehber_v10::CameraSignals& s):power_(p),signals_(s){}
  bool rail(rehber_v10::CameraRail r,bool on)override{
    switch(r){
      case rehber_v10::CameraRail::Io:return power_.peripheralOutput(0,on);
      case rehber_v10::CameraRail::Analog:return power_.peripheralOutput(1,on);
      case rehber_v10::CameraRail::Core:return power_.peripheralOutput(2,on);
    }return false;
  }
  bool resetAsserted(bool v)override{return power_.peripheralOutput(4,!v);}
  bool powerDown(bool v)override{return power_.peripheralOutput(3,v);}
  bool healthy()override{return power_.peripheralHealthy();}
  void emergencyReset()override{power_.peripheralFault();}
  bool quiesce()override{return signals_.quiesce();}
  bool startClock(uint32_t hz)override{return signals_.startClock(hz);}
  uint32_t nowMs()const override{return signals_.nowMs();}
 private:
  NrfSystemController& power_;rehber_v10::CameraSignals& signals_;
};
class SharedAudioIo final:public rehber_v10::AudioIo {
 public:
  explicit SharedAudioIo(NrfSystemController& p):power_(p){}
  bool amplifier(bool on)override{return power_.peripheralOutput(6,on);}
  void emergencyReset()override{power_.peripheralFault();}
 private:NrfSystemController& power_;
};
}

#endif // REHBER_V11_COMPACT_TARGET_SHAREDPERIPHERALIO_H
