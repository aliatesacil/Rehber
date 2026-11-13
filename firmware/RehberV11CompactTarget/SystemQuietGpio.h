#ifndef REHBER_V11_COMPACT_TARGET_SYSTEMQUIETGPIO_H
#define REHBER_V11_COMPACT_TARGET_SYSTEMQUIETGPIO_H
#include <driver/gpio.h>
#include <esp_rom_gpio.h>
#include <soc/gpio_sig_map.h>
namespace rehber_v11 {
// Preload LOW, remove peripheral routing, use GPIO output without pulls.
// gpio_reset_pin() enables a pull-up and is inappropriate on an off domain.
inline bool quietOutput(uint8_t pin){
  const auto gpio=static_cast<gpio_num_t>(pin);
  bool ok=gpio_set_level(gpio,0)==ESP_OK;
  esp_rom_gpio_connect_out_signal(pin,SIG_GPIO_OUT_IDX,false,false);
  gpio_config_t c{};c.pin_bit_mask=uint64_t(1)<<pin;c.mode=GPIO_MODE_OUTPUT;
  c.pull_up_en=GPIO_PULLUP_DISABLE;c.pull_down_en=GPIO_PULLDOWN_DISABLE;c.intr_type=GPIO_INTR_DISABLE;
  return (gpio_config(&c)==ESP_OK)&&ok;
}
}

#endif // REHBER_V11_COMPACT_TARGET_SYSTEMQUIETGPIO_H
