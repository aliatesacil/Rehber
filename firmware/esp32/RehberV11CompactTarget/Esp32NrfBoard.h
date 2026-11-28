#ifndef REHBER_V11_COMPACT_TARGET_ESP32NRFBOARD_H
#define REHBER_V11_COMPACT_TARGET_ESP32NRFBOARD_H
#include <Arduino.h>
#include <Wire.h>
#include <driver/gpio.h>
#include <driver/uart.h>
#include <esp_adc/adc_oneshot.h>
#include <esp_adc/adc_cali.h>
#include <esp_adc/adc_cali_scheme.h>
#include "NrfBoardController.h"
#include "NrfModelProbe.h"
#if !defined(CONFIG_IDF_TARGET_ESP32S3)
#error REHBER nRF host adapter requires ESP32-S3
#endif
namespace rehber_v11 {
// USB CDC owns diagnostics. UART0 must never be used by Serial0 or another task.
// Errors return without an automatic main-supply shutdown. No destructor cuts
// power; controller.poll() is responsible for every normal/fault transition.
class Esp32NrfBoard final:public NrfBoardHal,public NrfSerialIo {
 public:
  explicit Esp32NrfBoard(TwoWire& wire):wire_(wire){}
  bool begin() {
    if (owner_) return false;
    owner_=xTaskGetCurrentTaskHandle();
    const bool reset=output(pins::IOX_RESET_N,false),low=uartLow();
    if (!(reset&&low)) return false;
    // Main/buck GPIOs are untouched until the controller acknowledges GPIO off.
    for (uint8_t pin : {pins::NRF_MAIN_PG,uint8_t(9),uint8_t(10)})
      if (!inputMode(pin)) return false;
    // Other power-domain outputs remain inactive during board bring-up.
    for (uint8_t pin : {uint8_t(7),uint8_t(8),uint8_t(11),uint8_t(38),uint8_t(39),uint8_t(40),uint8_t(45)})
      if (!output(pin,false)) return false;
    if (!wire_.begin(pins::PWR_SDA,pins::PWR_SCL,100000)) return false;
    wire_.setTimeOut(5);bus_=true;
    adc_oneshot_unit_init_cfg_t c={};c.unit_id=ADC_UNIT_1;c.ulp_mode=ADC_ULP_MODE_DISABLE;
    if (adc_oneshot_new_unit(&c,&adc_)!=ESP_OK) return false;
    for (unsigned i=0;i<3;++i) {
      adc_oneshot_chan_cfg_t cfg={};cfg.atten=ADC_ATTEN_DB_12;cfg.bitwidth=ADC_BITWIDTH_12;
      adc_cali_curve_fitting_config_t cal={};cal.unit_id=ADC_UNIT_1;cal.chan=channels_[i];
      cal.atten=ADC_ATTEN_DB_12;cal.bitwidth=ADC_BITWIDTH_12;
      if (adc_oneshot_config_channel(adc_,channels_[i],&cfg)!=ESP_OK||
          adc_cali_create_scheme_curve_fitting(&cal,&cali_[i])!=ESP_OK) {releaseAdc();return false;}
    }
    initialized_=true;return true;
  }
  uint32_t nowMs() const override {return millis();}
  bool output(uint8_t pin,bool high) override {
    if (!owned()) return false;
    const auto gpio=static_cast<gpio_num_t>(pin);
    // Enable the input buffer too, so level readback is meaningful on outputs.
    if (gpio_set_level(gpio,high?1:0)!=ESP_OK||gpio_set_direction(gpio,GPIO_MODE_INPUT_OUTPUT)!=ESP_OK) return false;
    // Allow capacitive control nodes to settle; never wait indefinitely for a
    // shorted/floating pin. This is a prototype1ms bound, not a board RC proof.
    for (unsigned attempt=0;attempt<100;++attempt) {
      if (gpio_get_level(gpio)==(high?1:0)) return true;
      delayMicroseconds(10);
    }
    return false;
  }
  bool input(uint8_t pin,bool& high) override {
    if (!owned()) return false;
    high=gpio_get_level(static_cast<gpio_num_t>(pin))!=0;return true;
  }
  bool writeRegister(uint8_t address,uint8_t reg,uint8_t value) override {
    if (!owned()||!bus_||(address!=pins::iox::ADDRESS&&address!=0x75)) return false;
    wire_.beginTransmission(address);const uint8_t bytes[2]={reg,value};
    const bool queued=wire_.write(bytes,2)==2;const auto status=wire_.endTransmission(true);
    return queued&&status==0;
  }
  bool readRegister(uint8_t address,uint8_t reg,uint8_t& value) override {
    if (!owned()||!bus_||(address!=pins::iox::ADDRESS&&address!=0x75)) return false;
    wire_.beginTransmission(address);
    if (wire_.write(reg)!=1) {wire_.endTransmission(true);return false;}
    if (wire_.endTransmission(false)!=0||wire_.requestFrom(address,size_t(1),true)!=1) return false;
    const int v=wire_.read();if(v<0) return false;value=uint8_t(v);return true;
  }
  bool millivolts(NrfRail rail,uint16_t& value) override {
    if (!owned()||!initialized_||!adc_) return false;
    const unsigned i=rail==NrfRail::System?0:rail==NrfRail::BeforeSwitch?1:rail==NrfRail::Main?2:3;
    if (i==3) return false;
    uint32_t sum=0;
    for (int j=0;j<4;++j) {
      int raw=0,mv=0;
      if (adc_oneshot_read(adc_,channels_[i],&raw)!=ESP_OK||raw<0||raw>=4095||
          adc_cali_raw_to_voltage(cali_[i],raw,&mv)!=ESP_OK||mv<0||mv>3100) return false;
      sum+=unsigned(mv);
    }
    value=uint16_t((sum+1)/2); // four calibrated ADC samples, nominal47k/47k x2
    return true; // Not assembled-divider calibration or a voltage error bound.
  }
  bool uartLow() override {
    if (!owned()) return false;
    bool ok=true;
    if (uartOwned_) {
      if (uart_driver_delete(port)!=ESP_OK) ok=false;
      else {uartOwned_=false;events_=nullptr;}
    } else if (uart_is_driver_installed(port)) return false;
    // Disconnect peripheral routing before driving TX and RTS LOW.
    for (uint8_t pin : {pins::NRF_UART_TX,pins::NRF_UART_RTS}) {
      ok=(gpio_reset_pin(static_cast<gpio_num_t>(pin))==ESP_OK)&&ok;
      ok=output(pin,false)&&ok;
    }
    for (uint8_t pin : {pins::NRF_UART_RX,pins::NRF_UART_CTS}) ok=inputMode(pin)&&ok;
    return ok;
  }
  bool uartBegin() override {
    if (!owned()||!initialized_||uartOwned_||uart_is_driver_installed(port)) return false;
    uart_config_t c={};c.baud_rate=115200;c.data_bits=UART_DATA_8_BITS;
    c.parity=UART_PARITY_DISABLE;c.stop_bits=UART_STOP_BITS_1;
    c.flow_ctrl=UART_HW_FLOWCTRL_CTS_RTS;c.rx_flow_ctrl_thresh=64;c.source_clk=UART_SCLK_DEFAULT;
    if (uart_param_config(port,&c)!=ESP_OK||
        uart_set_pin(port,pins::NRF_UART_TX,pins::NRF_UART_RX,pins::NRF_UART_RTS,pins::NRF_UART_CTS)!=ESP_OK) {uartLow();return false;}
    if (uart_driver_install(port,1024,0,16,&events_,0)!=ESP_OK) {uartLow();return false;}
    uartOwned_=true;
    // No TX was requested: a stale ROM TX that cannot drain is a setup error.
    if (uart_wait_tx_done(port,0)!=ESP_OK||!clearRx()) {uartLow();return false;}
    return true;
  }
  bool clearRx() override {
    if (!serialReady()||uart_flush_input(port)!=ESP_OK) return false;
    uart_event_t e;for(unsigned i=0;i<16&&xQueueReceive(events_,&e,0)==pdTRUE;++i){}
    return true;
  }
  int transmit(const uint8_t* bytes,size_t length) override {
    if (!serialReady()||!bytes||!length||length>96) return -1;
    const int n=uart_tx_chars(port,reinterpret_cast<const char*>(bytes),length);
    return n<0||n>int(length)?-1:n; // FIFO-only, no blocking CTS wait.
  }
  int receive(uint8_t* bytes,size_t capacity) override {
    if (!serialReady()||!bytes||!capacity||capacity>128) return -1;
    uart_event_t e;
    for (unsigned i=0;i<16&&xQueueReceive(events_,&e,0)==pdTRUE;++i)
      if (e.type==UART_FIFO_OVF||e.type==UART_BUFFER_FULL||e.type==UART_PARITY_ERR||e.type==UART_FRAME_ERR||e.type==UART_BREAK) return -1;
    size_t waiting=0;if (uart_get_buffered_data_len(port,&waiting)!=ESP_OK||waiting>512) return -1;
    return uart_read_bytes(port,bytes,capacity,0);
  }
 private:
  TwoWire& wire_;TaskHandle_t owner_=nullptr;bool bus_=false,initialized_=false,uartOwned_=false;
  adc_oneshot_unit_handle_t adc_=nullptr;adc_cali_handle_t cali_[3]={};QueueHandle_t events_=nullptr;
  inline static constexpr adc_channel_t channels_[3]={ADC_CHANNEL_3,ADC_CHANNEL_0,ADC_CHANNEL_1};
  static constexpr uart_port_t port=UART_NUM_0;
  bool owned() const {return owner_&&owner_==xTaskGetCurrentTaskHandle();}
  bool serialReady() const {return owned()&&uartOwned_;}
  bool inputMode(uint8_t pin) {
    gpio_config_t c={};c.pin_bit_mask=uint64_t(1)<<pin;c.mode=GPIO_MODE_INPUT;
    c.pull_up_en=GPIO_PULLUP_DISABLE;c.pull_down_en=GPIO_PULLDOWN_DISABLE;c.intr_type=GPIO_INTR_DISABLE;
    return gpio_config(&c)==ESP_OK;
  }
  void releaseAdc() {
    for(auto& c:cali_) if(c){adc_cali_delete_scheme_curve_fitting(c);c=nullptr;}
    if(adc_){adc_oneshot_del_unit(adc_);adc_=nullptr;}
  }
};
}

#endif // REHBER_V11_COMPACT_TARGET_ESP32NRFBOARD_H
