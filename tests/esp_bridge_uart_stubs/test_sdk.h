#pragma once
#include <cstdint>
#include <deque>
#include <vector>
using uart_port_t=int;using gpio_num_t=int;using intr_handle_t=void*;using portMUX_TYPE=int;
constexpr int UART_NUM_1=1,GPIO_NUM_38=38,GPIO_NUM_39=39,ESP_OK=0,UART_DATA_8_BITS=8,UART_PARITY_DISABLE=0,UART_STOP_BITS_1=1,UART_HW_FLOWCTRL_DISABLE=0,UART_SCLK_XTAL=40,UART_PIN_NO_CHANGE=-1,ESP_INTR_FLAG_LEVEL1=1,ESP_INTR_FLAG_INTRDISABLED=2,ETS_UART1_INTR_SOURCE=47,GPIO_MODE_OUTPUT=1,GPIO_MODE_INPUT=2,GPIO_FLOATING=0;
constexpr uint32_t UART_RXFIFO_FULL_INT_ENA_M=1,UART_RXFIFO_OVF_INT_ENA_M=2,UART_PARITY_ERR_INT_ENA_M=4,UART_FRM_ERR_INT_ENA_M=8,UART_BRK_DET_INT_ENA_M=16,UART_TXFIFO_EMPTY_INT_ENA_M=32;
#define portMUX_INITIALIZER_UNLOCKED 0
#define portENTER_CRITICAL(x) do{(void)(x);}while(0)
#define portEXIT_CRITICAL(x) do{(void)(x);}while(0)
struct uart_config_t {int baud_rate=0,data_bits=0,parity=0,stop_bits=0,flow_ctrl=0,source_clk=0;};
struct uart_dev_t {uint32_t enabled=0,raw=0;unsigned rxThr=0,txThr=0;bool idle=true;std::deque<uint8_t> rx;std::vector<uint8_t> tx;};
inline uart_dev_t registers;inline bool driverInstalled=false,interruptEnabled=false;inline int core=1,failAt=0,calls=0,paramCalls=0,pinCalls=0,gpioCalls=0;inline uint32_t fakeBaud=2000000;inline int64_t timeUs=100000;inline unsigned maxRxPerRead=0;inline void(*handler)(void*)=nullptr;inline void* arg=nullptr;inline uart_config_t config;inline int allocationFlags=0;
inline int next(){return ++calls==failAt?-1:ESP_OK;}
#define UART_LL_GET_HW(p) (&registers)
inline bool uart_is_driver_installed(int){return driverInstalled;}inline int xPortGetCoreID(){return core;}
inline int uart_param_config(int p,const uart_config_t* c){if(p!=1)throw 1;config=*c;++paramCalls;return next();}
inline int uart_get_baudrate(int,uint32_t* out){*out=fakeBaud;return next();}
inline int uart_set_pin(int p,int tx,int rx,int rts,int cts){if(p!=1||tx!=38||rx!=39||rts!=-1||cts!=-1)throw 2;++pinCalls;return next();}
inline int esp_intr_alloc(int source,int flags,void(*h)(void*),void* a,intr_handle_t* out){if(source!=ETS_UART1_INTR_SOURCE)throw 3;allocationFlags=flags;handler=h;arg=a;auto result=next();if(result==ESP_OK)*out=reinterpret_cast<void*>(1);return result;}
inline int esp_intr_enable(intr_handle_t){int r=next();if(r==ESP_OK)interruptEnabled=true;return r;}inline int esp_intr_disable(intr_handle_t){interruptEnabled=false;return ESP_OK;}
inline int64_t esp_timer_get_time(){return timeUs;}
inline void uart_ll_disable_intr_mask(uart_dev_t* h,uint32_t m){h->enabled&=~m;}inline void uart_ll_ena_intr_mask(uart_dev_t* h,uint32_t m){h->enabled|=m;}
inline uint32_t uart_ll_get_intsts_mask(uart_dev_t* h){return h->enabled&h->raw;}inline uint32_t uart_ll_get_intraw_mask(uart_dev_t* h){return h->raw;}
inline void uart_ll_clr_intsts_mask(uart_dev_t* h,uint32_t m){h->raw&=~m;}
inline void uart_ll_rxfifo_rst(uart_dev_t* h){h->rx.clear();}inline void uart_ll_txfifo_rst(uart_dev_t* h){h->tx.clear();}
inline uint32_t uart_ll_get_rxfifo_len(uart_dev_t* h){return h->rx.size();}inline uint32_t uart_ll_get_txfifo_len(uart_dev_t* h){return 128-h->tx.size();}
inline void uart_ll_read_rxfifo(uart_dev_t* h,uint8_t* out,uint32_t n){if(n!=1||h->rx.empty())throw 4;*out=h->rx.front();h->rx.pop_front();maxRxPerRead=n;}
inline void uart_ll_write_txfifo(uart_dev_t* h,const uint8_t* b,uint32_t n){if(n!=1||h->tx.size()>=128)throw 5;h->tx.push_back(*b);}
inline void uart_ll_set_rxfifo_full_thr(uart_dev_t* h,unsigned t){h->rxThr=t;}inline void uart_ll_set_txfifo_empty_thr(uart_dev_t* h,unsigned t){h->txThr=t;}inline bool uart_ll_is_tx_idle(uart_dev_t* h){return h->idle&&h->tx.empty();}
inline int gpio_reset_pin(int){++gpioCalls;return ESP_OK;}inline int gpio_set_level(int,int){++gpioCalls;return ESP_OK;}inline int gpio_set_direction(int,int){++gpioCalls;return ESP_OK;}inline int gpio_set_pull_mode(int,int){++gpioCalls;return ESP_OK;}
