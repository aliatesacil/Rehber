#pragma once
#include <esp_err.h>
#include <cstdint>
#include <cstddef>
#include <cassert>
#include <vector>
#include "../../../firmware/esp32/RehberV10/CameraBoardProfile.h"
using i2c_master_dev_handle_t=void*;using i2c_master_bus_handle_t=void*;
constexpr int I2C_ADDR_BIT_LEN_7=7;
struct i2c_device_config_t{int dev_addr_length;int device_address;int scl_speed_hz;};
inline std::vector<uint8_t> lastBusTx;inline uint8_t busRxValue=0x26;inline int combinedCalls=0;
inline int busCalls=0,failBusAt=-1,devices=0;inline bool removeFail=false;
inline bool busFail(){return ++busCalls==failBusAt;}
inline int i2c_master_get_bus_handle(int port,void **out){assert(port==0);if(busFail())return ESP_FAIL;*out=reinterpret_cast<void*>(1);return ESP_OK;}
inline int i2c_master_bus_add_device(void*,const i2c_device_config_t *c,void **out){assert(c->device_address==rehber_v10::CameraBoardProfile::address&&c->scl_speed_hz==100000);if(busFail())return ESP_FAIL;*out=reinterpret_cast<void*>(2);++devices;return ESP_OK;}
inline int i2c_master_bus_rm_device(void*){if(removeFail)return ESP_FAIL;--devices;return ESP_OK;}
inline int i2c_master_probe(void*,uint8_t address,int timeout){assert(address==rehber_v10::CameraBoardProfile::address&&timeout==5);return busFail()?ESP_FAIL:ESP_OK;}
inline int i2c_master_transmit(void*,const uint8_t *data,size_t n,int timeout){assert(timeout==5);lastBusTx.assign(data,data+n);return busFail()?ESP_FAIL:ESP_OK;}
inline int i2c_master_receive(void*,uint8_t *out,size_t,int timeout){assert(timeout==5);if(busFail())return ESP_FAIL;*out=busRxValue;return ESP_OK;}
inline int i2c_master_transmit_receive(void*,const uint8_t *data,size_t n,uint8_t *out,size_t receiveSize,int timeout){assert(timeout==5&&receiveSize==1);lastBusTx.assign(data,data+n);++combinedCalls;if(busFail())return ESP_FAIL;*out=busRxValue;return ESP_OK;}
