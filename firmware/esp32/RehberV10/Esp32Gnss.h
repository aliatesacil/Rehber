#pragma once
#include <Arduino.h>
#include <driver/gpio.h>
#include <driver/uart.h>
#include "GnssReceiver.h"
namespace rehber_v10 {
// UART1 is reserved for GNSS. UART0 GPIO43/44 remains available for LTE;
// diagnostics use native USB. All methods are called by the Arduino loop task.
class Esp32GnssSerial final : public GnssSerialIo {
 public:
  bool begin()override {
    if(owned_ || uart_is_driver_installed(port))return false;
    uart_config_t cfg={};cfg.baud_rate=38400;cfg.data_bits=UART_DATA_8_BITS;
    cfg.parity=UART_PARITY_DISABLE;cfg.stop_bits=UART_STOP_BITS_1;
    cfg.flow_ctrl=UART_HW_FLOWCTRL_DISABLE;cfg.source_clk=UART_SCLK_DEFAULT;
    if(uart_param_config(port,&cfg)!=ESP_OK)return false;
    touched_=true;
    if(uart_set_pin(port,pins::GNSS_TX,pins::GNSS_RX,UART_PIN_NO_CHANGE,UART_PIN_NO_CHANGE)!=ESP_OK){end();return false;}
    if(uart_driver_install(port,1024,0,16,&events_,0)!=ESP_OK){end();return false;}
    owned_=true;return true;
  }
  void end()override {
    if(owned_)uart_driver_delete(port);
    owned_=false;events_=nullptr;
    if(touched_){
      gpio_reset_pin(static_cast<gpio_num_t>(pins::GNSS_TX));
      gpio_reset_pin(static_cast<gpio_num_t>(pins::GNSS_RX));touched_=false;
    }
  }
  bool discardInput()override{return owned_ && uart_flush_input(port)==ESP_OK;}
  int read(uint8_t *bytes,size_t capacity)override {
    if(!owned_)return -1;
    uart_event_t event;
    for(unsigned i=0;i<16 && xQueueReceive(events_,&event,0)==pdTRUE;++i){
      if(event.type==UART_FIFO_OVF || event.type==UART_BUFFER_FULL ||
         event.type==UART_PARITY_ERR || event.type==UART_FRAME_ERR || event.type==UART_BREAK)return -1;
    }
    size_t waiting=0;
    if(uart_get_buffered_data_len(port,&waiting)!=ESP_OK || waiting>256)return -1;
    return uart_read_bytes(port,bytes,capacity,0);
  }
  bool pollPosition()override {
    static const char request[]={char(0xb5),0x62,0x01,0x07,0,0,0x08,0x19};
    return owned_ && uart_tx_chars(port,request,sizeof(request))==int(sizeof(request));
  }
 private:
  static constexpr uart_port_t port=UART_NUM_1;
  QueueHandle_t events_=nullptr;
  bool owned_=false,touched_=false;
};
}
