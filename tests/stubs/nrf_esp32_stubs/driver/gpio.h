#pragma once
#include <cstdint>
#include <vector>
using gpio_num_t=int;
#include <esp_err.h>
constexpr int GPIO_MODE_INPUT_OUTPUT=2,GPIO_MODE_OUTPUT=1,GPIO_MODE_INPUT=0;
namespace gpio_mock {inline int calls=0,failAt=0;inline bool fail(){return ++calls==failAt;}}
inline int levels[64]={},directions[64]={};
inline bool pullups[64]={},pulldowns[64]={};
inline std::vector<int> pullupEnabledPins,highLatchWrites;
constexpr int GPIO_PULLUP_DISABLE=0,GPIO_PULLDOWN_DISABLE=0,GPIO_INTR_DISABLE=0;
struct gpio_config_t {
  uint64_t pin_bit_mask=0;
  int mode=0,pull_up_en=0,pull_down_en=0,intr_type=0;
};
inline std::vector<int> touched;
inline esp_err_t gpio_set_level(gpio_num_t pin,int level){if(gpio_mock::fail())return ESP_FAIL;levels[pin]=level;touched.push_back(pin);if(level)highLatchWrites.push_back(pin);return ESP_OK;}
inline esp_err_t gpio_set_direction(gpio_num_t pin,int mode){if(gpio_mock::fail())return ESP_FAIL;directions[pin]=mode;return ESP_OK;}
inline esp_err_t gpio_reset_pin(gpio_num_t pin){levels[pin]=0;directions[pin]=GPIO_MODE_INPUT;pullups[pin]=true;pullupEnabledPins.push_back(pin);return ESP_OK;}
inline esp_err_t gpio_config(const gpio_config_t *config){
  if(gpio_mock::fail())return ESP_FAIL;
  for(int pin=0;pin<64;++pin)if(config->pin_bit_mask&(uint64_t(1)<<pin)){
    directions[pin]=config->mode;pullups[pin]=config->pull_up_en;
    pulldowns[pin]=config->pull_down_en;
    if(pullups[pin])pullupEnabledPins.push_back(pin);
  }
  return ESP_OK;
}

inline int forcedGpioRead=-1;
inline int gpio_get_level(gpio_num_t pin){return forcedGpioRead>=0?forcedGpioRead:levels[pin];}
