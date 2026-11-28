#pragma once
#include "Esp32Bringup.h"
#include "HapticCues.h"
namespace rehber_v10 {
class Esp32HapticIo final:public HapticIo {
 public:
  void allOff()override{
    offOk_=true;
    for(uint8_t p:{pins::MOTOR_L_PWM,pins::MOTOR_R_PWM}){
      // gpio_reset_pin enables a pull-up, which can raise a high-Z MOSFET
      // gate during shutdown. Preload LOW, then select plain GPIO with both
      // pulls disabled. If the latch write fails, release to the external
      // gate pulldown instead of enabling a possibly stale HIGH latch.
      const bool low=gpio_set_level(static_cast<gpio_num_t>(p),0)==ESP_OK;
      gpio_config_t config{};
      config.pin_bit_mask=uint64_t(1)<<p;
      config.mode=low?GPIO_MODE_OUTPUT:GPIO_MODE_INPUT;
      config.pull_up_en=GPIO_PULLUP_DISABLE;
      config.pull_down_en=GPIO_PULLDOWN_DISABLE;
      config.intr_type=GPIO_INTR_DISABLE;
      const bool configured=gpio_config(&config)==ESP_OK;
      offOk_=low&&configured&&offOk_;
    }
  }
  bool drive(HapticSide side)override{
    allOff();if(!offOk_)return false;
    const auto p=static_cast<gpio_num_t>(side==HapticSide::Left?pins::MOTOR_L_PWM:pins::MOTOR_R_PWM);
    if(gpio_set_level(p,1)!=ESP_OK){allOff();return false;}return true;
  }
 private:bool offOk_=false;
};
}
