#pragma once
#include <Arduino.h>
#include <driver/uart.h>
#include <driver/gpio.h>
#include "ModemLifecycle.h"
#include "ModemNetwork.h"
namespace rehber_v10 {
// UART0 is isolated externally until lifecycle finishes its PWRKEY pulse.
// Never use Serial0/logging on UART0 alongside this adapter. Console is USB CDC.
class Esp32ModemUart final:public ModemUartSetup,public ModemDataIo {
 public:
  bool configureIdle()override {
    if(owned_||uart_is_driver_installed(port))return false;
    owner_=xTaskGetCurrentTaskHandle();
    uart_config_t cfg={};cfg.baud_rate=115200;cfg.data_bits=UART_DATA_8_BITS;
    cfg.parity=UART_PARITY_DISABLE;cfg.stop_bits=UART_STOP_BITS_1;
    cfg.flow_ctrl=UART_HW_FLOWCTRL_DISABLE;cfg.source_clk=UART_SCLK_DEFAULT;
    if(uart_param_config(port,&cfg)!=ESP_OK)return false;
    touched_=true;
    if(uart_set_pin(port,pins::LTE_TX,pins::LTE_RX,UART_PIN_NO_CHANGE,UART_PIN_NO_CHANGE)!=ESP_OK){stop();return false;}
    if(uart_driver_install(port,1024,0,16,&events_,0)!=ESP_OK){stop();return false;}
    owned_=true;
    // Finite wait for prior ROM/log TX; nothing is transmitted by setup.
    if(uart_wait_tx_done(port,pdMS_TO_TICKS(20))!=ESP_OK||!discardInput()){stop();return false;}
    return true;
  }
  void stop()override {
    if(owned_)uart_driver_delete(port);
    owned_=false;events_=nullptr;
    if(touched_){gpio_reset_pin(static_cast<gpio_num_t>(pins::LTE_TX));gpio_reset_pin(static_cast<gpio_num_t>(pins::LTE_RX));touched_=false;}
  }
  bool discardInput()override {
    if(!ready()||uart_flush_input(port)!=ESP_OK)return false;
    // Only after RX flush: old error/events cannot describe the new transaction.
    uart_event_t event;for(unsigned i=0;i<16&&xQueueReceive(events_,&event,0)==pdTRUE;++i){}
    return true;
  }
  bool sendAttention()override {
    return sendCommand("AT\r",3);
  }
  bool sendCommand(const char *command,size_t length)override {
    if(!ready()||!command||length<3||length>96||command[length-1]!='\r')return false;
    return uart_wait_tx_done(port,0)==ESP_OK&&uart_tx_chars(port,command,length)==int(length);
  }
  int writeData(const uint8_t *bytes,size_t length)override {
    if(!ready()||!bytes||!length||length>96)return -1;
    const int sent=uart_tx_chars(port,reinterpret_cast<const char*>(bytes),length);
    return sent<0||sent>int(length)?-1:sent;
  }
  int read(uint8_t *bytes,size_t capacity)override {
    if(!ready()||!bytes||capacity>128)return -1;
    uart_event_t event;
    for(unsigned i=0;i<16&&xQueueReceive(events_,&event,0)==pdTRUE;++i)
      if(event.type==UART_FIFO_OVF||event.type==UART_BUFFER_FULL||event.type==UART_PARITY_ERR||event.type==UART_FRAME_ERR||event.type==UART_BREAK)return -1;
    size_t waiting=0;
    if(uart_get_buffered_data_len(port,&waiting)!=ESP_OK||waiting>512)return -1;
    return uart_read_bytes(port,bytes,capacity,0);
  }
 private:
  bool ready()const{return owned_&&owner_==xTaskGetCurrentTaskHandle();}
  static constexpr uart_port_t port=UART_NUM_0;
  TaskHandle_t owner_=nullptr;QueueHandle_t events_=nullptr;bool owned_=false,touched_=false;
};
}
