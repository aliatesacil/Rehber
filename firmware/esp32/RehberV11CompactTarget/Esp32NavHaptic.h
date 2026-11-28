#ifndef REHBER_V11_COMPACT_TARGET_ESP32NAVHAPTIC_H
#define REHBER_V11_COMPACT_TARGET_ESP32NAVHAPTIC_H
#include <driver/gpio.h>
#include "HapticCues.h"
namespace rehber_v11 {
class Esp32NavHaptic final:public rehber_v10::HapticIo {
 public:
  void allOff()override{
    good_=true;
    for(unsigned pin=7;pin<=8;++pin){
      bool low=gpio_set_level(gpio_num_t(pin),0)==ESP_OK;
      gpio_config_t c{};c.pin_bit_mask=uint64_t(1)<<pin;c.mode=low?GPIO_MODE_OUTPUT:GPIO_MODE_INPUT;
      c.pull_up_en=GPIO_PULLUP_DISABLE;c.pull_down_en=GPIO_PULLDOWN_DISABLE;c.intr_type=GPIO_INTR_DISABLE;
      good_=(gpio_config(&c)==ESP_OK)&&low&&good_;
    }
  }
  bool drive(rehber_v10::HapticSide side)override{
    allOff();if(!good_)return false;
    if(gpio_set_level(gpio_num_t(side==rehber_v10::HapticSide::Left?7:8),1)!=ESP_OK){allOff();return false;}
    return true;
  }
 private:bool good_=false;
};
}

#endif // REHBER_V11_COMPACT_TARGET_ESP32NAVHAPTIC_H
