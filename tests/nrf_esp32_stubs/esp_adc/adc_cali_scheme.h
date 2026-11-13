#pragma once
#include "adc_cali.h"
struct adc_cali_curve_fitting_config_t{int unit_id=0,chan=0,atten=0,bitwidth=0;};
inline int adc_cali_create_scheme_curve_fitting(const adc_cali_curve_fitting_config_t *c,adc_cali_handle_t *h){if(c->unit_id!=ADC_UNIT_1||c->atten!=ADC_ATTEN_DB_12||c->bitwidth!=ADC_BITWIDTH_12)return ESP_FAIL;const int r=adc_mock::result();if(!r){*h=reinterpret_cast<void*>(1);++adc_mock::calis;}return r;}
inline int adc_cali_delete_scheme_curve_fitting(adc_cali_handle_t){--adc_mock::calis;return ESP_OK;}
