#include "../../firmware/esp32/RehberV11CompactTarget/Esp32NrfBoard.h"
#include <cassert>
#include <iostream>
using namespace rehber_v11;
void reset(){task=reinterpret_cast<void*>(1);adc_mock::reset();uart_mock::reset();gpio_mock::calls=gpio_mock::failAt=0;forcedGpioRead=-1;delayedMicros=0;touched.clear();pullupEnabledPins.clear();highLatchWrites.clear();for(auto& v:levels)v=0;}
int main(){int cases=0;
  {reset();TwoWire w;Esp32NrfBoard b(w);assert(b.begin());uint8_t v=0;
   assert(b.writeRegister(0x20,0x4f,0)&&w.address==0x20);
   assert(b.readRegister(0x20,0x4b,v)&&w.address==0x20);
   assert(b.writeRegister(0x75,4,0x50)&&w.address==0x75);
   for(uint8_t a:{uint8_t(0x21),uint8_t(0x74),uint8_t(0x76)}){
     int calls=w.calls;assert(!b.readRegister(a,0,v)&&!b.writeRegister(a,0,0)&&w.calls==calls);
   }++cases;
  }
  {reset();TwoWire w;Esp32NrfBoard b(w);assert(b.begin());assert(w.timeout==5);
   assert(std::find(touched.begin(),touched.end(),41)==touched.end()&&std::find(touched.begin(),touched.end(),42)==touched.end());
   assert(levels[48]==0&&levels[43]==0&&levels[37]==0&&directions[43]==GPIO_MODE_INPUT_OUTPUT);
   assert(!pullups[44]&&!pullups[36]);assert(!b.begin());++cases;
   uint16_t mv=0;for(NrfRail rail:{NrfRail::System,NrfRail::BeforeSwitch,NrfRail::Main})assert(b.millivolts(rail,mv)&&mv==3800);
   assert(adc_mock::channels==std::vector<int>({3,3,3,3,0,0,0,0,1,1,1,1}));++cases;
   adc_mock::raw=4095;assert(!b.millivolts(NrfRail::Main,mv));adc_mock::raw=2000;
   adc_mock::mv=3101;assert(!b.millivolts(NrfRail::Main,mv));adc_mock::mv=1900;++cases;
   assert(b.writeRegister(0x75,4,0x50)&&w.stops.back()&&w.writes.back()==std::vector<uint8_t>({4,0x50}));
   uint8_t v=0;w.readValue=0x50;assert(b.readRegister(0x75,4,v)&&v==0x50&&!w.stops.back());assert(!b.writeRegister(0x76,1,0));++cases;
   assert(b.uartBegin());assert(uart_mock::config.flow_ctrl==UART_HW_FLOWCTRL_CTS_RTS&&uart_mock::config.rx_flow_ctrl_thresh==64);
   assert(uart_mock::tx==43&&uart_mock::rx==44&&uart_mock::rts==37&&uart_mock::cts==36&&uart_mock::sent.empty());++cases;
   const uint8_t command[]={'A','T','\r'};uart_mock::txResult=3;assert(b.transmit(command,3)==3);
   uint8_t bytes[128];uart_mock::bytes={'O','K','\r','\n'};assert(b.receive(bytes,128)==4&&uart_mock::readTimeout==0);++cases;
   task=reinterpret_cast<void*>(2);assert(!b.output(41,false)&&!b.readRegister(0x75,1,v)&&!b.millivolts(NrfRail::Main,mv)&&b.receive(bytes,128)==-1&&!b.uartLow());task=reinterpret_cast<void*>(1);++cases;
   for(int event:{UART_FIFO_OVF,UART_BUFFER_FULL,UART_FRAME_ERR,UART_PARITY_ERR,UART_BREAK}) {uart_mock::events={event};assert(b.receive(bytes,128)==-1);++cases;}
   uart_mock::bytes.resize(513);assert(b.receive(bytes,128)==-1);assert(b.clearRx());++cases;
   levels[41]=levels[42]=1;assert(b.uartLow());assert(levels[41]&&levels[42]&&!uart_mock::installed&&levels[43]==0&&levels[37]==0);++cases;
  }
  for(int fail=1;fail<=7;++fail){reset();TwoWire w;Esp32NrfBoard b(w);adc_mock::failAt=fail;assert(!b.begin());assert(adc_mock::units==0&&adc_mock::calis==0);assert(!levels[48]);++cases;}
  for(int fail=1;fail<=5;++fail){reset();TwoWire w;Esp32NrfBoard b(w);assert(b.begin());levels[41]=levels[42]=1;uart_mock::errorAt=fail;assert(!b.uartBegin());assert(!uart_mock::installed&&levels[41]&&levels[42]);++cases;}
  {reset();TwoWire w;Esp32NrfBoard b(w);uart_mock::installed=true;assert(!b.begin()&&uart_mock::installed&&!uart_mock::deletes);++cases;}
  {reset();TwoWire w;Esp32NrfBoard b(w);assert(b.begin());levels[41]=levels[42]=1;w.endError=4;assert(!b.writeRegister(0x20,2,0)&&levels[41]&&levels[42]);++cases;}
  {reset();TwoWire w;Esp32NrfBoard b(w);assert(b.begin());forcedGpioRead=0;assert(!b.output(41,true)&&delayedMicros==1000);forcedGpioRead=-1;++cases;}
  std::cout<<cases<<" ESP32 nRF HAL scenarios PASS; mocked IDF/Wire, no hardware execution\n";
}
