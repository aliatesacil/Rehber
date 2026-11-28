#ifndef REHBER_V11_COMPACT_TARGET_ASSISTIVEPERIPHERALS_H
#define REHBER_V11_COMPACT_TARGET_ASSISTIVEPERIPHERALS_H
#include "SharedResetGuard.h"
#include "SharedPeripheralIo.h"
#include "SystemCameraSignals.h"
#include "SystemAudioI2s.h"
#include "CameraSession.h"
#include "HelixSpeechDecoder.h"
#include "ReadNoticeAudio.h"
#if REHBER_CAMERA_MODEL != 3660 || REHBER_CAMERA_CORE_MV != 1500 || REHBER_AUDIO_GAIN_DB != 6
#error Assistive candidate requires OV3660 external 1.5V core and MAX98357A WLP 6dB profile
#endif
namespace rehber_v11 {
class AssistiveQuiet final:public PeripheralQuiet {
 public:
  AssistiveQuiet(SystemCameraSignals& c,rehber_v10::SystemAudioI2s& a):camera_(c),audio_(a){}
  bool quiet()override{
    // Fault-only fallback: expander may be unreachable, so first silence host
    // clocks/DMA. Normal AudioSpeech::stop still disables amplifier first.
    audio_.stopAndClear();
    const bool cameraQuiet=camera_.quiesce();
    return cameraQuiet&&audio_.quiescent();
  }
 private:SystemCameraSignals& camera_;rehber_v10::SystemAudioI2s& audio_;
};
}

#endif // REHBER_V11_COMPACT_TARGET_ASSISTIVEPERIPHERALS_H
