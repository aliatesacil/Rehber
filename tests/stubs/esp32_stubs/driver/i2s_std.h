#pragma once
#include <driver/gpio.h>
#include <algorithm>
#include <cassert>
#include <cstring>
#include <string>
#include <vector>
constexpr int ESP_ERR_TIMEOUT=0x107;
constexpr int I2S_NUM_1=1,I2S_ROLE_MASTER=1,I2S_DATA_BIT_WIDTH_16BIT=16,I2S_SLOT_BIT_WIDTH_16BIT=16,
              I2S_SLOT_MODE_STEREO=2,I2S_GPIO_UNUSED=-1;
struct i2s_chan_config_t { int id=0,role=0;unsigned dma_desc_num=0,dma_frame_num=0;
  bool auto_clear_after_cb=false,auto_clear_before_cb=false; };
struct i2s_std_clk_config_t { unsigned sample_rate_hz=0; };
struct i2s_std_slot_config_t { int data_bit_width=0,slot_mode=0,slot_bit_width=0;bool bit_shift=false; };
struct i2s_std_gpio_config_t { gpio_num_t mclk=0,bclk=0,ws=0,dout=0,din=0; };
struct i2s_std_config_t { i2s_std_clk_config_t clk_cfg; i2s_std_slot_config_t slot_cfg; i2s_std_gpio_config_t gpio_cfg; };
#define I2S_CHANNEL_DEFAULT_CONFIG(id,role) i2s_chan_config_t{id,role,6,240,false,false}
#define I2S_STD_CLK_DEFAULT_CONFIG(rate) i2s_std_clk_config_t{rate}
#define I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(bits,mode) i2s_std_slot_config_t{bits,mode,0,true}
struct fake_i2s_channel { bool allocated=false,initialized=false,running=false; };
using i2s_chan_handle_t=fake_i2s_channel*;
namespace i2s_mock {
inline fake_i2s_channel handle;
inline i2s_chan_config_t config;
inline i2s_std_config_t standard;
inline std::string fail;
inline std::vector<std::string> trace;
inline std::vector<int16_t> copied;
inline size_t capacity=512,reported=0;
inline bool malformed=false;
inline int writeStatus=ESP_OK;
inline unsigned timeout=999,newCalls=0;
inline void reset(){handle={};config={};standard={};fail.clear();trace.clear();copied.clear();
 capacity=512;reported=0;malformed=false;writeStatus=ESP_OK;timeout=999;newCalls=0;}
}
inline esp_err_t i2s_new_channel(const i2s_chan_config_t *c,i2s_chan_handle_t *tx,i2s_chan_handle_t *rx){
 using namespace i2s_mock;trace.push_back("new");++newCalls;assert(!rx);if(fail=="new")return ESP_FAIL;
 assert(!handle.allocated);config=*c;handle.allocated=true;*tx=&handle;return ESP_OK;
}
inline esp_err_t i2s_channel_init_std_mode(i2s_chan_handle_t h,const i2s_std_config_t *c){
 using namespace i2s_mock;trace.push_back("init");assert(h&&h->allocated);if(fail=="init")return ESP_FAIL;
 standard=*c;h->initialized=true;return ESP_OK;
}
inline esp_err_t i2s_channel_enable(i2s_chan_handle_t h){
 using namespace i2s_mock;trace.push_back("enable");assert(h&&h->initialized);if(fail=="enable")return ESP_FAIL;
 h->running=true;return ESP_OK;
}
inline esp_err_t i2s_channel_write(i2s_chan_handle_t h,const void *src,size_t bytes,size_t *written,uint32_t wait){
 using namespace i2s_mock;trace.push_back("write");assert(h&&h->running&&src);timeout=wait;
 *written=malformed?reported:std::min(bytes,capacity);
 if(!malformed){const auto *s=static_cast<const int16_t*>(src);copied.insert(copied.end(),s,s+*written/2);}
 return fail=="write"?ESP_FAIL:writeStatus;
}
inline esp_err_t i2s_channel_disable(i2s_chan_handle_t h){
 using namespace i2s_mock;trace.push_back("disable");assert(h&&h->running);if(fail=="disable")return ESP_FAIL;
 h->running=false;return ESP_OK;
}
inline esp_err_t i2s_del_channel(i2s_chan_handle_t h){
 using namespace i2s_mock;trace.push_back("delete");assert(h&&h->allocated&&!h->running);if(fail=="delete")return ESP_FAIL;
 *h={};return ESP_OK;
}
