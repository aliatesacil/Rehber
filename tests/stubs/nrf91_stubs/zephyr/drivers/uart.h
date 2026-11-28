#pragma once
#include <zephyr/kernel.h>
enum { UART_RX_RDY,UART_RX_BUF_REQUEST,UART_RX_BUF_RELEASED,UART_RX_STOPPED,
       UART_RX_DISABLED,UART_TX_DONE,UART_TX_ABORTED };
struct uart_event { int type; union {
 struct { uint8_t *buf; size_t offset,len; } rx;
 struct { uint8_t *buf; } rx_buf;
} data; };
int uart_rx_buf_rsp(const struct device *,uint8_t *,size_t);
int uart_rx_enable(const struct device *,uint8_t *,size_t,int);
int uart_rx_disable(const struct device *);
int uart_tx(const struct device *,const uint8_t *,size_t,int);
int uart_tx_abort(const struct device *);
int uart_callback_set(const struct device *,void (*)(const struct device *,struct uart_event *,void *),void *);
