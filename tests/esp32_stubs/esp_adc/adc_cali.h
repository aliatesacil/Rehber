#pragma once
#include "adc_oneshot.h"
inline int adc_cali_raw_to_voltage(adc_cali_handle_t,int,int *mv){*mv=adc_mock::mv;return adc_mock::result();}
