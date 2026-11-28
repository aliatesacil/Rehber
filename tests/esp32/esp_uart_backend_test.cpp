#include "../../firmware/esp32/RehberSerialBridge/EspUart.h"
#include <cassert>
#include <iostream>
using namespace rehber::bridge;
struct Sink:UartSink {
 unsigned received=0,transmitted=0,faults=0;bool accept=true,tx=true;std::vector<uint8_t> bytes;uint32_t at=0;
 bool rxFromIsr(uint8_t b,uint32_t t)override{++received;bytes.push_back(b);at=t;return accept;}
 bool txFromIsr(uint8_t& b)override{b=uint8_t(transmitted++);return tx;}
 void faultFromIsr()override{++faults;}
};
void reset(){registers={};driverInstalled=interruptEnabled=false;core=1;failAt=calls=paramCalls=pinCalls=gpioCalls=0;fakeBaud=2000000;timeUs=100000;handler=nullptr;arg=nullptr;config={};allocationFlags=0;}
int main(){unsigned cases=0;
 {reset();EspUart h;Sink s;assert(h.open(s));assert(config.baud_rate==2000000&&config.data_bits==8&&config.parity==0&&config.stop_bits==1&&config.flow_ctrl==0&&config.source_clk==40);assert(registers.rxThr==1&&registers.txThr==64&&allocationFlags==(ESP_INTR_FLAG_LEVEL1|ESP_INTR_FLAG_INTRDISABLED));assert(!registers.enabled&&!interruptEnabled);assert(h.enableRx()&&interruptEnabled);h.close();assert(!registers.enabled&&!interruptEnabled&&gpioCalls>0);++cases;}
 for(unsigned mode=0;mode<2;++mode){reset();if(mode)driverInstalled=true;else core=0;EspUart h;Sink s;assert(!h.open(s));h.close();assert(!paramCalls&&!gpioCalls);++cases;}
 for(int failure=1;failure<=5;++failure){reset();failAt=failure;EspUart h;Sink s;bool open=h.open(s);assert(open==(failure==5));if(open)assert(!h.enableRx()&&s.faults==1);h.close();assert(!registers.enabled&&!interruptEnabled);++cases;}
 {reset();fakeBaud=1999999;EspUart h;Sink s;assert(!h.open(s)&&pinCalls==0);h.close();++cases;}
 for(unsigned n:{0u,1u,31u,32u,33u,128u}){reset();EspUart h;Sink s;assert(h.open(s)&&h.enableRx());for(unsigned i=0;i<n;++i)registers.rx.push_back(uint8_t(i));registers.raw=UART_RXFIFO_FULL_INT_ENA_M;handler(arg);assert(s.received==std::min(n,32u)&&registers.rx.size()==n-std::min(n,32u));if(n)assert(s.at==98);h.close();++cases;}
 for(uint32_t flag:{UART_RXFIFO_OVF_INT_ENA_M,UART_PARITY_ERR_INT_ENA_M,UART_FRM_ERR_INT_ENA_M,UART_BRK_DET_INT_ENA_M}){reset();EspUart h;Sink s;assert(h.open(s)&&h.enableRx());registers.rx.push_back(1);registers.raw=flag|UART_RXFIFO_FULL_INT_ENA_M;handler(arg);assert(s.faults==1&&s.received==0&&!registers.enabled);h.close();++cases;}
 {reset();EspUart h;Sink s;s.accept=false;assert(h.open(s)&&h.enableRx());registers.rx={1,2};registers.raw=UART_RXFIFO_FULL_INT_ENA_M;handler(arg);assert(s.received==1&&s.faults==1&&!registers.enabled);h.close();++cases;}
 for(unsigned full:{0u,1u,96u,100u,127u,128u}){reset();EspUart h;Sink s;assert(h.open(s)&&h.enableRx());h.enableTx();registers.tx.resize(full);registers.raw=UART_TXFIFO_EMPTY_INT_ENA_M;handler(arg);assert(registers.tx.size()==full+std::min(32u,128-full));h.close();++cases;}
 {reset();EspUart h;Sink s;s.tx=false;assert(h.open(s)&&h.enableRx());h.enableTx();registers.raw=UART_TXFIFO_EMPTY_INT_ENA_M;handler(arg);assert(registers.tx.empty()&&!(registers.enabled&UART_TXFIFO_EMPTY_INT_ENA_M));assert(h.txIdle());registers.idle=false;assert(!h.txIdle());h.close();++cases;}
 {reset();EspUart h;Sink s;assert(h.open(s)&&h.enableRx());h.close();registers.raw=UINT32_MAX;handler(arg);assert(!s.received&&!s.transmitted);assert(!h.open(s));++cases;}
 std::cout<<"{\"actual_EspUart_mock_scenarios\":"<<cases<<",\"SDK_and_MMIO_mocked\":true,\"physical_IRQ_latency\":false}\n";
}
