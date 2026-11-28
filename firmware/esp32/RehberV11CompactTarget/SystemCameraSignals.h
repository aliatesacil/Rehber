#ifndef REHBER_V11_COMPACT_TARGET_SYSTEMCAMERASIGNALS_H
#define REHBER_V11_COMPACT_TARGET_SYSTEMCAMERASIGNALS_H
#include "SystemCameraCapture.h"
#include "SystemQuietGpio.h"
namespace rehber_v11 {
class SystemCameraSignals final:public rehber_v10::CameraSignals {
 public:
  explicit SystemCameraSignals(rehber_v10::SystemCameraCapture& capture):capture_(capture){}
  bool quiesce()override{
    if(capture_.busy())capture_.cancel();
    bool ok=true;
    if(attached_){ok=ledcDetach(11);if(ok)attached_=false;}
    ok=quietOutput(11)&&ok;
    // DVP routing belongs to the camera worker until cleanup publication.
    if(!capture_.quiescent())return false;
    for(uint8_t pin:{12,13,14,15,16,17,18,21,33,34,35}){
      gpio_config_t c{};c.pin_bit_mask=uint64_t(1)<<pin;c.mode=GPIO_MODE_INPUT;
      c.pull_up_en=GPIO_PULLUP_DISABLE;c.pull_down_en=GPIO_PULLDOWN_DISABLE;c.intr_type=GPIO_INTR_DISABLE;
      ok=(gpio_config(&c)==ESP_OK)&&ok;
    }
    return ok;
  }
  bool startClock(uint32_t hz)override{
    if(attached_||!capture_.quiescent()||hz!=rehber_v10::CameraPower::clockHz)return false;
    attached_=ledcAttachChannel(11,hz,1,0);
    if(!attached_)return false;
    if(!ledcWrite(11,1)||ledcReadFreq(11)!=hz){quiesce();return false;}
    return true;
  }
  uint32_t nowMs()const override{return millis();}
 private:rehber_v10::SystemCameraCapture& capture_;bool attached_=false;
};
}

#endif // REHBER_V11_COMPACT_TARGET_SYSTEMCAMERASIGNALS_H
