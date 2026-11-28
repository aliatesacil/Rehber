#pragma once
#include <esp_err.h>
#include <vector>
using adc_oneshot_unit_handle_t=void*;using adc_cali_handle_t=void*;using adc_channel_t=int;
constexpr int ADC_UNIT_1=0,ADC_ULP_MODE_DISABLE=0,ADC_ATTEN_DB_12=3,ADC_BITWIDTH_12=12;
constexpr int ADC_CHANNEL_0=0,ADC_CHANNEL_1=1,ADC_CHANNEL_3=3;
struct adc_oneshot_unit_init_cfg_t{int unit_id=0,ulp_mode=0;};
struct adc_oneshot_chan_cfg_t{int atten=0,bitwidth=0;};
namespace adc_mock {
inline int calls=0,failAt=0,units=0,calis=0,raw=2000,mv=1900;
inline std::vector<int> channels;
inline int result(){return ++calls==failAt?ESP_FAIL:ESP_OK;}
inline void reset(){calls=failAt=units=calis=0;raw=2000;mv=1900;channels.clear();}
}
inline int adc_oneshot_new_unit(const adc_oneshot_unit_init_cfg_t *c,adc_oneshot_unit_handle_t *u){if(c->unit_id!=ADC_UNIT_1||c->ulp_mode!=ADC_ULP_MODE_DISABLE)return ESP_FAIL;const int r=adc_mock::result();if(!r){*u=reinterpret_cast<void*>(1);++adc_mock::units;}return r;}
inline int adc_oneshot_del_unit(adc_oneshot_unit_handle_t){--adc_mock::units;return ESP_OK;}
inline int adc_oneshot_config_channel(adc_oneshot_unit_handle_t,int,const adc_oneshot_chan_cfg_t*c){if(c->atten!=ADC_ATTEN_DB_12||c->bitwidth!=ADC_BITWIDTH_12)return ESP_FAIL;return adc_mock::result();}
inline int adc_oneshot_read(adc_oneshot_unit_handle_t,int channel,int *raw){adc_mock::channels.push_back(channel);*raw=adc_mock::raw;return adc_mock::result();}
