#ifndef REHBER_V11_COMPACT_TARGET_SYSTEMAUDIOI2S_H
#define REHBER_V11_COMPACT_TARGET_SYSTEMAUDIOI2S_H
#include <Arduino.h>
#include <driver/i2s_std.h>
#include <driver/gpio.h>
#include "AudioSpeech.h"
#include "SystemQuietGpio.h"

#if !defined(CONFIG_IDF_TARGET_ESP32S3)
#error This I2S adapter is for the ESP32-S3 board only
#endif

namespace rehber_v10 {
// Only the Arduino loop task may use this object. Amplifier shutdown belongs to
// AudioSpeech and MUST precede stopAndClear. No callbacks or background writers.
class SystemAudioI2s final : public AudioI2s {
 public:
  bool start16kStereo16() override {
    if (owner_ && owner_!=xTaskGetCurrentTaskHandle()) return false;
    owner_=xTaskGetCurrentTaskHandle();
    stopAndClear();
    if (failed_ || channel_) return false;
    i2s_chan_config_t channel=I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_1,I2S_ROLE_MASTER);
    channel.dma_desc_num=4;
    channel.dma_frame_num=128; // 8 ms each, at most 32 ms DMA capacity.
    channel.auto_clear_after_cb=true; // Never replay an old DMA buffer on starvation.
    channel.auto_clear_before_cb=false;
    if (i2s_new_channel(&channel,&channel_,nullptr)!=ESP_OK) return false;
    i2s_std_config_t standard{};
    standard.clk_cfg=I2S_STD_CLK_DEFAULT_CONFIG(16000);
    standard.slot_cfg=I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT,I2S_SLOT_MODE_STEREO);
    standard.slot_cfg.slot_bit_width=I2S_SLOT_BIT_WIDTH_16BIT;
    standard.gpio_cfg.mclk=I2S_GPIO_UNUSED;
    standard.gpio_cfg.bclk=static_cast<gpio_num_t>(pins::I2S_BCLK);
    standard.gpio_cfg.ws=static_cast<gpio_num_t>(pins::I2S_LRCLK);
    standard.gpio_cfg.dout=static_cast<gpio_num_t>(pins::I2S_DOUT);
    standard.gpio_cfg.din=I2S_GPIO_UNUSED;
    if (i2s_channel_init_std_mode(channel_,&standard)!=ESP_OK) { stopAndClear();return false; }
    if (i2s_channel_enable(channel_)!=ESP_OK) { stopAndClear();return false; }
    running_=true;
    return true;
  }
  bool write(const int16_t *pcm,size_t frames,size_t &accepted) override {
    accepted=0;
    if (owner_!=xTaskGetCurrentTaskHandle() || !running_ || failed_ || !channel_) return false;
    if (!frames) return true;
    if (!pcm) return false;
    const size_t n=frames>128?128:frames;
    size_t bytes=0;
    const esp_err_t status=i2s_channel_write(channel_,pcm,n*4,&bytes,0);
    // IDF may copy whole frames and then time out. Report those frames exactly;
    // callers retry only the unconsumed tail. A timeout with zero bytes is normal.
    if ((status!=ESP_OK && status!=ESP_ERR_TIMEOUT) || bytes>n*4 || bytes%4) return false;
    accepted=bytes/4;
    return true;
  }
  void stopAndClear() override {
    if (owner_ && owner_!=xTaskGetCurrentTaskHandle()) return;
    if (channel_) {
      // Preserve a failed handle and latch the error: never allocate a second
      // channel while the state of the first is uncertain.
      if (running_) {
        if (i2s_channel_disable(channel_)==ESP_OK) running_=false;
        else failed_=true;
      }
      if (!running_) {
        if (i2s_del_channel(channel_)==ESP_OK) channel_=nullptr;
        else failed_=true;
      }
    }
    // Detach peripheral routing even if cleanup failed; attempt all three pins.
    for (uint8_t pin : {pins::I2S_BCLK,pins::I2S_LRCLK,pins::I2S_DOUT}) {
      if (!rehber_v11::quietOutput(pin)) failed_=true;
    }
  }
  bool healthy() const { return !failed_; }
  bool quiescent() const {return !failed_ && !channel_ && !running_;}
 private:
  i2s_chan_handle_t channel_=nullptr;
  TaskHandle_t owner_=nullptr;
  bool running_=false,failed_=false;
};
}

#endif // REHBER_V11_COMPACT_TARGET_SYSTEMAUDIOI2S_H
