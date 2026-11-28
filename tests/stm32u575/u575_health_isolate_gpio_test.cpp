#include <cassert>
#include <cstring>
#include <iostream>
#include <vector>
static bool vitalsClockEnabled=false,adcGpioClockEnabled=false;
#define __HAL_RCC_GPIOA_IS_CLK_ENABLED() adcGpioClockEnabled
#define __HAL_RCC_GPIOE_IS_CLK_ENABLED() vitalsClockEnabled
#include "../../firmware/stm32u575/RehberU575HealthIsolate/VitalsHardware.cpp"
// Compile the unchanged C aggregate initialization as C++ for this combined fixture.
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wmissing-field-initializers"
#include "../../firmware/stm32u575/RehberU575HealthIsolate/board_init.c"
#pragma GCC diagnostic pop
#include "../../firmware/stm32u575/RehberU575HealthIsolate/Stm32NrfBoard.h"
GPIO_TypeDef test_ports[8]{};
static unsigned adcConfigFailMask=0;
static unsigned checks=0,cases=0,irq=0,configFailMask=0,writeFailMask=0,padHighMask=0;
struct Event{char kind;GPIO_TypeDef*port;uint16_t mask;};static std::vector<Event> events;
#define CHECK(x) do{if(!(x)){std::cerr<<"line "<<__LINE__<<" "<<#x<<"\n";std::abort();}++checks;}while(0)
uint32_t __get_IPSR(){return irq;}
void test_gpio_clock(unsigned p){if(p==4)vitalsClockEnabled=true;if(p==0)adcGpioClockEnabled=true;events.push_back({'c',&test_ports[p],0});}
void HAL_GPIO_WritePin(GPIO_TypeDef*p,uint16_t m,GPIO_PinState v){events.push_back({'w',p,m});if(p==GPIOE&&(writeFailMask&m))return;if(v==GPIO_PIN_SET)p->ODR|=m;else p->ODR&=~m;}
void HAL_GPIO_Init(GPIO_TypeDef*p,GPIO_InitTypeDef*c){
 events.push_back({'i',p,uint16_t(c->Pin)});if(p==GPIOA&&(adcConfigFailMask&c->Pin))return;if(p==GPIOE&&(configFailMask&c->Pin))return;
 for(unsigned b=0;b<16;++b)if(c->Pin&(1u<<b)){
  p->MODER=(p->MODER&~(3u<<(b*2)))|((c->Mode&3u)<<(b*2));p->PUPDR=(p->PUPDR&~(3u<<(b*2)))|((c->Pull&3u)<<(b*2));p->OTYPER&=~(1u<<b);
 }
}
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef*p,uint16_t m){return ((p->ODR&m)||(p==GPIOE&&(padHighMask&m)))?GPIO_PIN_SET:GPIO_PIN_RESET;}
extern "C" bool Rehber_TransportBegin(){return true;}
extern "C" uint32_t Rehber_TransportNow(){return 0;}
extern "C" bool Rehber_EndpointOutput(RehberEndpoint,bool){return false;}
extern "C" bool Rehber_EndpointInput(RehberEndpoint,bool*){return false;}
extern "C" bool Rehber_RegisterWrite(uint8_t,uint8_t,uint8_t){return false;}
extern "C" bool Rehber_RegisterRead(uint8_t,uint8_t,uint8_t*){return false;}
extern "C" bool Rehber_RailMillivolts(unsigned,uint16_t*){return false;}
extern "C" bool Rehber_UartLow(){return true;}
extern "C" bool Rehber_UartBegin(){return false;}
extern "C" bool Rehber_UartClearRx(){return true;}
extern "C" int Rehber_UartTransmit(const uint8_t*,size_t){return -1;}
extern "C" int Rehber_UartReceive(uint8_t*,size_t){return -1;}
static void reset(){++cases;vitalsClockEnabled=false;adcGpioClockEnabled=false;boardStartupCompleted=false;adcConfigFailMask=0;irq=configFailMask=writeFailMask=padHighMask=0;events.clear();vitalsInitialized=false;vitalsMotionEpoch=1;vitalsGate.qualify(false);for(unsigned i=0;i<8;++i){test_ports[i]={};test_ports[i].id=i;test_ports[i].MODER=0xaaaaaaaau;test_ports[i].PUPDR=0xaaaaaaaau;test_ports[i].ODR=0xffffu;test_ports[i].OTYPER=0xffffu;}}
static void validReading(){vitalsGate.qualify(true);vitalsGate.publish({72,98,100,true,false,true});CHECK(vitalsGate.read(100,false,false,false,true).valid());}
int main(){
 reset();CHECK(!Rehber_VitalsLedOff()&&events.empty());irq=1;CHECK(!Rehber_VitalsPinsBegin()&&events.empty());
 reset();auto before=GPIOE->MODER;CHECK(Rehber_VitalsPinsBegin());CHECK(!Rehber_VitalsPinsBegin());
 constexpr uint32_t masks=(3u<<(3*2))|(3u<<(7*2))|(3u<<(8*2))|(3u<<(9*2))|(3u<<(10*2));CHECK((GPIOE->MODER&~masks)==(before&~masks));
 CHECK((GPIOE->ODR&(GPIO_PIN_4|GPIO_PIN_5|GPIO_PIN_6))==(GPIO_PIN_4|GPIO_PIN_5|GPIO_PIN_6)); // camera unchanged
 for(auto p:vitalsOutputs){CHECK(low(p));}CHECK(modeIs(REHBER_VITALS_MFIO,GPIO_MODE_INPUT));
 CHECK(vitalsGate.read(100,false,false,false,true).reason==rehber::health::Reason::Unqualified);
 unsigned writes=0;for(auto e:events){if(e.kind=='w')++writes;if(e.kind=='i')CHECK(writes==4);}
 CHECK(writes==4);
 validReading();rehber_v11::Stm32NrfBoard board;CHECK(!board.vitalsLedOff());CHECK(board.begin());GPIOE->ODR|=GPIO_PIN_3;CHECK(board.vitalsLedOff());CHECK(!(GPIOE->ODR&GPIO_PIN_3));board.vitalsInvalidate();CHECK(vitalsGate.read(100,false,false,false,true).reason==rehber::health::Reason::Missing);
 for(unsigned b:{3u,7u,8u,9u,10u}){reset();configFailMask=1u<<b;CHECK(!Rehber_VitalsPinsBegin());CHECK(!vitalsInitialized);for(auto p:vitalsOutputs)CHECK(!(p.port->ODR&p.mask));}
 for(unsigned b:{3u,7u,9u,10u}){reset();writeFailMask=1u<<b;CHECK(!Rehber_VitalsPinsBegin());CHECK(!vitalsInitialized);}
 for(unsigned b:{3u,7u,9u,10u}){reset();padHighMask=1u<<b;CHECK(!Rehber_VitalsPinsBegin());CHECK(!vitalsInitialized);}
 for(unsigned fault=0;fault<7;++fault){reset();CHECK(Rehber_VitalsPinsBegin());GPIOE->ODR|=GPIO_PIN_3;
  if(fault==0)GPIOE->MODER^=3u<<(3*2);
  if(fault==1)GPIOE->PUPDR|=1u<<(3*2);
  if(fault==2)GPIOE->OTYPER|=GPIO_PIN_3;
  if(fault==3)writeFailMask=GPIO_PIN_3;
  if(fault==4)padHighMask=GPIO_PIN_3;
  if(fault==5)irq=1;
  if(fault==6)vitalsClockEnabled=false;
  auto mode=GPIOE->MODER;CHECK(!Rehber_VitalsLedOff());CHECK(GPIOE->MODER==mode);
 }
 reset();CHECK(Rehber_BoardStartupOff());CHECK(vitalsInitialized);for(auto p:vitalsOutputs){CHECK(low(p));}CHECK(modeIs(REHBER_VITALS_MFIO,GPIO_MODE_INPUT));
 // Read-only motion grant checks: no pin may be raised by this function.
 reset();CHECK(!Rehber_VitalsMotionPinsReady());CHECK(Rehber_VitalsPinsBegin());CHECK(!Rehber_VitalsMotionPinsReady());
 GPIOE->ODR|=GPIO_PIN_9|GPIO_PIN_10;events.clear();CHECK(Rehber_VitalsMotionPinsReady());CHECK(events.empty());
 for(unsigned bit:{9u,10u})for(unsigned fault=0;fault<6;++fault){
  reset();CHECK(Rehber_VitalsPinsBegin());GPIOE->ODR|=GPIO_PIN_9|GPIO_PIN_10;
  if(fault==0)GPIOE->MODER&=~(3u<<(2*bit));
  if(fault==1)GPIOE->PUPDR|=1u<<(2*bit);
  if(fault==2)GPIOE->OTYPER|=1u<<bit;
  if(fault==3)GPIOE->ODR&=~(1u<<bit);
  if(fault==4)irq=1;
  if(fault==5)vitalsClockEnabled=false;
  events.clear();CHECK(!Rehber_VitalsMotionPinsReady());CHECK(events.empty());
 }
 reset();CHECK(Rehber_VitalsMotionEpoch()==1);Rehber_VitalsInvalidateReading();CHECK(Rehber_VitalsMotionEpoch()==1);Rehber_VitalsInvalidate();CHECK(Rehber_VitalsMotionEpoch()==2);
 CHECK(Rehber_VitalsPinsBegin());CHECK(Rehber_VitalsLedOff());CHECK(Rehber_VitalsMotionEpoch()==3);
 vitalsMotionEpoch=UINT32_MAX-1;Rehber_VitalsInvalidate();CHECK(Rehber_VitalsMotionEpoch()==UINT32_MAX);Rehber_VitalsInvalidate();CHECK(Rehber_VitalsMotionEpoch()==UINT32_MAX);
 reset();CHECK(!Rehber_BoardStartupReady());CHECK(Rehber_BoardStartupOff());CHECK(Rehber_BoardStartupReady());events.clear();CHECK(!Rehber_BoardStartupOff());CHECK(events.empty());
 for(unsigned bit:{5u,7u})for(unsigned fault=0;fault<4;++fault){
  reset();CHECK(Rehber_BoardStartupOff());CHECK(Rehber_HealthAdcPinsReady());
  if(fault==0)GPIOA->MODER&=~(3u<<(2*bit));
  if(fault==1)GPIOA->PUPDR|=1u<<(2*bit);
  if(fault==2)adcGpioClockEnabled=false;
  if(fault==3)irq=1;
  events.clear();CHECK(!Rehber_HealthAdcPinsReady());CHECK(!Rehber_BoardStartupReady());CHECK(events.empty());
 }
 reset();CHECK(Rehber_BoardStartupOff());GPIOE->ODR|=GPIO_PIN_3;CHECK(!Rehber_BoardStartupReady());events.clear();CHECK(!Rehber_BoardStartupOff());CHECK(events.empty());
 for(unsigned bit:{5u,7u}){reset();adcConfigFailMask=1u<<bit;CHECK(!Rehber_BoardStartupOff());CHECK(!Rehber_BoardStartupReady());}
 reset();CHECK(Rehber_BoardStartupOff());rehber_v11::Stm32NrfBoard isoBoard;events.clear();CHECK(!isoBoard.vitalsIsolate());CHECK(events.empty());CHECK(isoBoard.begin());GPIOE->ODR|=GPIO_PIN_3|GPIO_PIN_7|GPIO_PIN_9|GPIO_PIN_10;const auto oldEpoch=Rehber_VitalsMotionEpoch();CHECK(isoBoard.vitalsIsolate());for(auto pin:vitalsOutputs)CHECK(low(pin));CHECK(Rehber_VitalsMotionEpoch()==oldEpoch+1);
 std::cout<<"{\"scenarios\":"<<cases<<",\"assertions\":"<<checks<<",\"actual_VitalsHardware_cpp_and_board_init_executed\":true,\"GPIO_effects_mocked\":true}\n";
}
