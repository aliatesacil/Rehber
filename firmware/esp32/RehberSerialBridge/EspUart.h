#pragma once
#include <Arduino.h>
#include <driver/uart.h>
#include <driver/gpio.h>
#include <hal/uart_ll.h>
#include <soc/interrupts.h>
#include <soc/uart_struct.h>
#include <esp_timer.h>
#include "BridgeRuntime.h"
#if defined(CONFIG_PM_ENABLE) && CONFIG_PM_ENABLE
#error "This cold UART backend has no PM locks; qualify a separate PM implementation"
#endif
namespace rehber::bridge {
class EspUart {
 static constexpr uart_port_t port=UART_NUM_1;static constexpr gpio_num_t txPin=GPIO_NUM_38,rxPin=GPIO_NUM_39;
 static constexpr uint32_t rxMask=UART_RXFIFO_FULL_INT_ENA_M;
 static constexpr uint32_t errors=UART_RXFIFO_OVF_INT_ENA_M|UART_PARITY_ERR_INT_ENA_M|UART_FRM_ERR_INT_ENA_M|UART_BRK_DET_INT_ENA_M;
 uart_dev_t* const hw_=UART_LL_GET_HW(port);intr_handle_t interrupt_=nullptr;UartSink* sink_=nullptr;bool clocked_=false;
 portMUX_TYPE mux_=portMUX_INITIALIZER_UNLOCKED;
 void irqFail(){uart_ll_disable_intr_mask(hw_,UINT32_MAX);if(sink_)sink_->faultFromIsr();}
 static void trampoline(void* p){static_cast<EspUart*>(p)->irq();}
 void irq(){
  if(!sink_)return;
  auto flags=uart_ll_get_intsts_mask(hw_);if(flags&errors){uart_ll_clr_intsts_mask(hw_,errors);irqFail();return;}
  if(flags&rxMask){
   for(unsigned i=0;i<32&&uart_ll_get_rxfifo_len(hw_);++i){uint8_t b=0;uart_ll_read_rxfifo(hw_,&b,1);
    // A conservative bias, valid ONLY after IRQ/FIFO latency <=2ms is measured.
    if(!sink_->rxFromIsr(b,uint32_t(esp_timer_get_time()/1000)-2)){irqFail();return;}
    if(uart_ll_get_intraw_mask(hw_)&errors){irqFail();return;}
   }
   uart_ll_clr_intsts_mask(hw_,rxMask);
  }
  if(flags&UART_TXFIFO_EMPTY_INT_ENA_M){
   for(unsigned i=0;i<32&&uart_ll_get_txfifo_len(hw_);++i){uint8_t b=0;if(!sink_->txFromIsr(b)){uart_ll_disable_intr_mask(hw_,UART_TXFIFO_EMPTY_INT_ENA_M);break;}uart_ll_write_txfifo(hw_,&b,1);}
   uart_ll_clr_intsts_mask(hw_,UART_TXFIFO_EMPTY_INT_ENA_M);
  }
 }
 public:
 bool open(UartSink& sink){
  if(clocked_||interrupt_||uart_is_driver_installed(port)||xPortGetCoreID()!=1)return false;
  sink_=&sink;uart_config_t c={};c.baud_rate=2000000;c.data_bits=UART_DATA_8_BITS;c.parity=UART_PARITY_DISABLE;c.stop_bits=UART_STOP_BITS_1;c.flow_ctrl=UART_HW_FLOWCTRL_DISABLE;c.source_clk=UART_SCLK_XTAL;
  // param_config owns enabling/clock-source setup even without driver_install.
  // Never call uart_disable_intr_mask here: SDK5.5.5 dereferences driver state.
  clocked_=true;if(uart_param_config(port,&c)!=ESP_OK)return false;
  uart_ll_disable_intr_mask(hw_,UINT32_MAX);uart_ll_clr_intsts_mask(hw_,UINT32_MAX);uart_ll_rxfifo_rst(hw_);uart_ll_txfifo_rst(hw_);
  uint32_t baud=0;if(uart_get_baudrate(port,&baud)!=ESP_OK||baud!=2000000)return false;
  if(uart_set_pin(port,txPin,rxPin,UART_PIN_NO_CHANGE,UART_PIN_NO_CHANGE)!=ESP_OK)return false;
  uart_ll_set_rxfifo_full_thr(hw_,1);uart_ll_set_txfifo_empty_thr(hw_,64);
  // Flash-resident bounded ISR. Cache stalls are included in external latency
  // qualification; no IRAM-safe or 2Mbaud timing claim is made by this build.
  return esp_intr_alloc(ETS_UART1_INTR_SOURCE,ESP_INTR_FLAG_LEVEL1|ESP_INTR_FLAG_INTRDISABLED,trampoline,this,&interrupt_)==ESP_OK;
 }
 bool enableRx(){uart_ll_ena_intr_mask(hw_,rxMask|errors);if(!interrupt_||esp_intr_enable(interrupt_)!=ESP_OK){irqFail();return false;}return true;}
 void enableTx(){portENTER_CRITICAL(&mux_);uart_ll_ena_intr_mask(hw_,UART_TXFIFO_EMPTY_INT_ENA_M);portEXIT_CRITICAL(&mux_);}
 void disableTx(){if(clocked_){portENTER_CRITICAL(&mux_);uart_ll_disable_intr_mask(hw_,UART_TXFIFO_EMPTY_INT_ENA_M);portEXIT_CRITICAL(&mux_);}}
 bool txIdle()const{return !clocked_||uart_ll_is_tx_idle(hw_);}
 void close(){
  if(!clocked_)return;
  if(clocked_)uart_ll_disable_intr_mask(hw_,UINT32_MAX);
  if(interrupt_)esp_intr_disable(interrupt_);
  // Same-core foreground close; ISR cannot still be running on another core.
  sink_=nullptr;
  if(clocked_){uart_ll_rxfifo_rst(hw_);uart_ll_txfifo_rst(hw_);uart_ll_clr_intsts_mask(hw_,UINT32_MAX);}
  gpio_reset_pin(txPin);gpio_set_level(txPin,0);gpio_set_direction(txPin,GPIO_MODE_OUTPUT);gpio_reset_pin(rxPin);gpio_set_direction(rxPin,GPIO_MODE_INPUT);gpio_set_pull_mode(rxPin,GPIO_FLOATING);
  // Cold one-open-per-power-cycle backend. Keep SDK clock/context and interrupt
  // allocation reserved until power loss; do not pretend driver_delete owns it.
 }
};
}
