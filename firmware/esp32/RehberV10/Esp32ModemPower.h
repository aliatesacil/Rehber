#pragma once
#include <esp_adc/adc_oneshot.h>
#include <esp_adc/adc_cali.h>
#include <esp_adc/adc_cali_scheme.h>
#include "Esp32Bringup.h"
#include "ModemPower.h"
namespace rehber_v10 {
static_assert(pins::ADC_PRE==1 && pins::ADC_LTE==2 && pins::ADC_SYS==4,"ADC1 channel mapping must match board GPIOs");
// Single loop task owns ADC1 and the shared I2C bus. No analogRead() elsewhere.
class Esp32ModemPowerIo final:public PowerIo {
 public:
  explicit Esp32ModemPowerIo(BoardI2c &bus):bus_(bus){}
  bool begin(){
    if(unit_)return false;
    owner_=xTaskGetCurrentTaskHandle();healthy_=false;
    const bool disconnected=outputLow(pins::LTE_CONNECT);
    const bool disabled=outputLow(pins::BB_EN);
    if(!disconnected || !disabled || gpio_set_direction(static_cast<gpio_num_t>(pins::LTE_PG),GPIO_MODE_INPUT)!=ESP_OK){off();return false;}
    adc_oneshot_unit_init_cfg_t cfg={};cfg.unit_id=ADC_UNIT_1;cfg.ulp_mode=ADC_ULP_MODE_DISABLE;
    if(adc_oneshot_new_unit(&cfg,&unit_)!=ESP_OK)return false;
    for(unsigned i=0;i<3;++i){
      adc_oneshot_chan_cfg_t channel={};channel.atten=ADC_ATTEN_DB_12;channel.bitwidth=ADC_BITWIDTH_12;
      if(adc_oneshot_config_channel(unit_,channels_[i],&channel)!=ESP_OK){end();return false;}
      adc_cali_curve_fitting_config_t calibration={};calibration.unit_id=ADC_UNIT_1;
      calibration.chan=channels_[i];calibration.atten=ADC_ATTEN_DB_12;calibration.bitwidth=ADC_BITWIDTH_12;
      if(adc_cali_create_scheme_curve_fitting(&calibration,&cali_[i])!=ESP_OK){end();return false;}
    }
    healthy_=true;return true;
  }
  void end(){
    healthy_=false;off();
    for(auto &handle:cali_)if(handle){adc_cali_delete_scheme_curve_fitting(handle);handle=nullptr;}
    if(unit_){adc_oneshot_del_unit(unit_);unit_=nullptr;}
  }
  bool ready()const{return healthy_&&unit_&&owner_==xTaskGetCurrentTaskHandle();}
  void converterEnable(bool on)override{drive(pins::BB_EN,on);}
  void modemConnect(bool on)override{drive(pins::LTE_CONNECT,on);}
  bool writeRegister(uint8_t a,uint8_t r,uint8_t v)override{return ready()&&bus_.write(a,r,v);}
  bool readRegister(uint8_t a,uint8_t r,uint8_t &v)override{return ready()&&bus_.read(a,r,v);}
  bool railMillivolts(Rail rail,uint16_t &out)override {
    if(!ready())return false;
    const unsigned index=rail==Rail::BeforeSwitch?0:rail==Rail::Modem?1:rail==Rail::System?2:3;
    if(index==3)return false;
    uint32_t sum=0;
    for(unsigned sample=0;sample<4;++sample){
      int raw=0,mv=0;
      if(adc_oneshot_read(unit_,channels_[index],&raw)!=ESP_OK || raw<0 || raw>=4095 ||
         adc_cali_raw_to_voltage(cali_[index],raw,&mv)!=ESP_OK || mv<0 || mv>3100)return false;
      sum+=unsigned(mv);
    }
    // 47k/47k nominal divider: mean of four fresh eFuse-calibrated samples x2.
    // This is not calibration of the assembled divider or an error bound.
    out=uint16_t((sum+1)/2);return true;
  }
  bool switchPowerGood()override{return ready()&&gpio_get_level(static_cast<gpio_num_t>(pins::LTE_PG))==1;}
 private:
  void off(){outputLow(pins::LTE_CONNECT);outputLow(pins::BB_EN);}
  void drive(uint8_t pin,bool on){
    if(on&&!ready()){healthy_=false;off();return;}
    if(gpio_set_level(static_cast<gpio_num_t>(pin),on?1:0)!=ESP_OK){healthy_=false;off();}
  }
  BoardI2c &bus_;TaskHandle_t owner_=nullptr;
  adc_oneshot_unit_handle_t unit_=nullptr;adc_cali_handle_t cali_[3]={};
  static constexpr adc_channel_t channels_[3]={ADC_CHANNEL_0,ADC_CHANNEL_1,ADC_CHANNEL_3};
  bool healthy_=false;
};
}
