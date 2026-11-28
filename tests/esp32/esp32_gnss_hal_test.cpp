#include "../../firmware/esp32/RehberV10/Esp32Gnss.h"
#include <cassert>
#include <iostream>
using namespace rehber_v10;
int main(){int cases=0;uint8_t b[128];
 {uart_mock::reset();Esp32GnssSerial s;assert(s.read(b,128)==-1&&!s.pollPosition()&&!s.discardInput());assert(s.begin());assert(uart_mock::config.baud_rate==38400&&uart_mock::config.data_bits==UART_DATA_8_BITS&&uart_mock::config.stop_bits==UART_STOP_BITS_1);assert(uart_mock::rx==36&&uart_mock::tx==37);assert(s.pollPosition());assert((uart_mock::sent==std::vector<uint8_t>{0xb5,0x62,1,7,0,0,8,0x19}));++cases;
  uart_mock::bytes={1,2,3};assert(s.read(b,128)==3&&b[0]==1&&b[2]==3&&uart_mock::readTimeout==0);++cases;
  uart_mock::bytes.resize(200);assert(s.read(b,128)==128&&uart_mock::bytes.size()==72);++cases;
  assert(s.discardInput()&&uart_mock::bytes.empty());s.end();assert(!uart_mock::installed&&uart_mock::deletes==1&&s.read(b,128)==-1);s.end();assert(uart_mock::deletes==1);++cases;}
 for(int failure=1;failure<=3;++failure){uart_mock::reset();uart_mock::errorAt=failure;Esp32GnssSerial s;assert(!s.begin());s.end();assert(!uart_mock::installed);++cases;}
 {uart_mock::reset();uart_mock::installed=true;Esp32GnssSerial s;assert(!s.begin());s.end();assert(uart_mock::installed&&uart_mock::calls==0&&uart_mock::deletes==0);++cases;}
 for(int event:{UART_FIFO_OVF,UART_BUFFER_FULL,UART_PARITY_ERR,UART_FRAME_ERR,UART_BREAK}){uart_mock::reset();Esp32GnssSerial s;assert(s.begin());uart_mock::events={UART_DATA,event};assert(s.read(b,128)==-1&&uart_mock::readCalls==0);s.end();++cases;}
 {uart_mock::reset();Esp32GnssSerial s;assert(s.begin());uart_mock::bytes.resize(257);assert(s.read(b,128)==-1&&uart_mock::readCalls==0);s.end();++cases;}
 {uart_mock::reset();Esp32GnssSerial s;assert(s.begin());uart_mock::txResult=7;assert(!s.pollPosition());s.end();++cases;}
 {uart_mock::reset();Esp32GnssSerial s;assert(s.begin());uart_mock::errorAt=uart_mock::calls+1;assert(!s.discardInput());s.end();++cases;}
 std::cout<<cases<<" ESP32 GNSS UART adapter scenarios PASS; mocked IDF only\n";
}
