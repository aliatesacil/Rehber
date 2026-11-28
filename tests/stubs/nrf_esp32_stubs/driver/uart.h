#pragma once
#include <vector>
#include <deque>
#include <algorithm>
#include <esp_err.h>
using uart_port_t=int;using QueueHandle_t=void*;
constexpr int UART_NUM_0=0,UART_NUM_1=1,UART_PIN_NO_CHANGE=-1,UART_DATA_8_BITS=3,UART_PARITY_DISABLE=0,UART_STOP_BITS_1=1,UART_HW_FLOWCTRL_CTS_RTS=3,UART_HW_FLOWCTRL_DISABLE=0,UART_SCLK_DEFAULT=1;
constexpr int UART_DATA=0,UART_FIFO_OVF=1,UART_BUFFER_FULL=2,UART_PARITY_ERR=3,UART_FRAME_ERR=4,UART_BREAK=5;
struct uart_config_t{int baud_rate=0,data_bits=0,parity=0,stop_bits=0,flow_ctrl=0,rx_flow_ctrl_thresh=0,source_clk=0;};
struct uart_event_t{int type;};
namespace uart_mock {
inline bool installed=false;inline int errorAt=0,calls=0,deletes=0,flushes=0,readTimeout=-1,readCalls=0;
inline int tx=-1,rx=-1,rts=-1,cts=-1,txResult=8;inline uart_config_t config;
inline std::deque<uint8_t> bytes;inline std::deque<int> events;inline std::vector<uint8_t> sent;
inline int result(){return ++calls==errorAt?-1:ESP_OK;}
inline void reset(){installed=false;errorAt=calls=deletes=flushes=readCalls=0;readTimeout=-1;tx=rx=rts=cts=-1;txResult=8;bytes.clear();events.clear();sent.clear();}
}
inline bool uart_is_driver_installed(int){return uart_mock::installed;}
inline int uart_param_config(int,const uart_config_t *c){uart_mock::config=*c;return uart_mock::result();}
inline int uart_set_pin(int,int tx,int rx,int rts,int cts){uart_mock::rts=rts;uart_mock::cts=cts;uart_mock::tx=tx;uart_mock::rx=rx;return uart_mock::result();}
inline int uart_driver_install(int,int rx,int tx,int slots,QueueHandle_t *q,int){if(rx!=1024||tx!=0||slots!=16)return -1;int r=uart_mock::result();if(!r){uart_mock::installed=true;*q=reinterpret_cast<void*>(1);}return r;}
inline int uart_driver_delete(int){++uart_mock::deletes;uart_mock::installed=false;return 0;}
inline int uart_flush_input(int){++uart_mock::flushes;uart_mock::bytes.clear();return uart_mock::result();}
inline int xQueueReceive(QueueHandle_t,uart_event_t *e,int timeout){if(timeout||uart_mock::events.empty())return 0;e->type=uart_mock::events.front();uart_mock::events.pop_front();return 1;}
inline int uart_get_buffered_data_len(int,size_t *n){*n=uart_mock::bytes.size();return uart_mock::result();}
inline int uart_read_bytes(int,uint8_t *b,size_t capacity,int timeout){uart_mock::readTimeout=timeout;++uart_mock::readCalls;size_t n=std::min(capacity,uart_mock::bytes.size());for(size_t i=0;i<n;++i){b[i]=uart_mock::bytes.front();uart_mock::bytes.pop_front();}return int(n);}
inline int uart_tx_chars(int,const char *b,size_t n){uart_mock::sent.assign(b,b+n);return uart_mock::txResult;}

inline int uart_wait_tx_done(int,int timeout){if(timeout<0 || timeout>20)return ESP_FAIL;return uart_mock::result();}
