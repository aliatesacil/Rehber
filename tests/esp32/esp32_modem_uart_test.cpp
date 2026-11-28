#include "../../firmware/esp32/RehberV10/Esp32ModemUart.h"
#include <cassert>
#include <iostream>
using namespace rehber_v10;
int main(){int cases=0;uint8_t bytes[128];
 {uart_mock::reset();Esp32ModemUart io;assert(!io.sendAttention()&&io.read(bytes,128)==-1);assert(io.configureIdle());assert(uart_mock::tx==43&&uart_mock::rx==44&&uart_mock::config.baud_rate==115200&&uart_mock::config.flow_ctrl==UART_HW_FLOWCTRL_DISABLE&&uart_mock::sent.empty());++cases;
 uart_mock::txResult=3;assert(io.sendAttention()&&uart_mock::sent==std::vector<uint8_t>({'A','T','\r'}));uart_mock::bytes={'O','K','\r','\n'};assert(io.read(bytes,128)==4&&uart_mock::readTimeout==0);++cases;
 uart_mock::bytes={1,2};uart_mock::events={UART_FIFO_OVF};assert(io.discardInput()&&uart_mock::bytes.empty()&&uart_mock::events.empty());io.stop();assert(!uart_mock::installed);io.stop();assert(uart_mock::deletes==1);++cases;}
 for(int f=1;f<=5;++f){uart_mock::reset();uart_mock::errorAt=f;Esp32ModemUart io;assert(!io.configureIdle()&&!uart_mock::installed);io.stop();++cases;}
 {uart_mock::reset();uart_mock::installed=true;Esp32ModemUart io;assert(!io.configureIdle());io.stop();assert(uart_mock::installed&&!uart_mock::deletes);++cases;}
 for(int event:{UART_FIFO_OVF,UART_BUFFER_FULL,UART_PARITY_ERR,UART_FRAME_ERR,UART_BREAK}){uart_mock::reset();Esp32ModemUart io;assert(io.configureIdle());uart_mock::events={event};assert(io.read(bytes,128)==-1&&!uart_mock::readCalls);io.stop();++cases;}
 {uart_mock::reset();Esp32ModemUart io;assert(io.configureIdle());uart_mock::bytes.resize(513);assert(io.read(bytes,128)==-1);io.stop();++cases;}
 {uart_mock::reset();Esp32ModemUart io;assert(io.configureIdle());task=reinterpret_cast<void*>(2);assert(!io.sendAttention()&&!io.discardInput()&&io.read(bytes,128)==-1);task=reinterpret_cast<void*>(1);io.stop();++cases;}
 for(int sent:{-1,0,1,2}){uart_mock::reset();Esp32ModemUart io;assert(io.configureIdle());uart_mock::txResult=sent;assert(!io.sendAttention());io.stop();++cases;}
 {uart_mock::reset();Esp32ModemUart io;assert(io.configureIdle());uart_mock::errorAt=uart_mock::calls+1;assert(!io.sendAttention()&&uart_mock::sent.empty());io.stop();++cases;}
 {uart_mock::reset();Esp32ModemUart io;assert(io.configureIdle());uart_mock::txResult=9;assert(io.sendCommand("AT+CPIN?\r",9));assert(!io.sendCommand(nullptr,9)&&!io.sendCommand("AT",2)&&!io.sendCommand("ATx",3));io.stop();++cases;}
 for(int sent:{-1,0,1,95,96,97}){uart_mock::reset();Esp32ModemUart io;assert(io.configureIdle());uart_mock::txResult=sent;assert(io.writeData(bytes,96)==(sent<0||sent>96?-1:sent));io.stop();++cases;}
 {uart_mock::reset();Esp32ModemUart io;assert(io.writeData(bytes,96)==-1);assert(io.configureIdle());assert(io.writeData(nullptr,96)==-1&&io.writeData(bytes,0)==-1&&io.writeData(bytes,97)==-1);task=reinterpret_cast<void*>(2);assert(io.writeData(bytes,96)==-1);task=reinterpret_cast<void*>(1);io.stop();++cases;}
 std::cout<<cases<<" ESP32 modem UART adapter scenarios PASS; mocked IDF only\n";
}
