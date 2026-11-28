#include <cassert>
#include <cstring>
#include <iostream>
#include <string>
#include <vector>
static bool clockE=false;
#define __HAL_RCC_GPIOE_IS_CLK_ENABLED() clockE
#define __HAL_RCC_GPIOA_IS_CLK_ENABLED() true
#include "../../firmware/stm32u575/RehberU575HealthIsolate/VitalsHardware.cpp"
#include "../../firmware/stm32u575/RehberU575HealthIsolate/NrfBoardController.h"
using namespace rehber_v11;
#include "u575_nrf_host_fixture.h"
GPIO_TypeDef test_ports[8]{};
static unsigned cases=0,checks=0,irq=0,writeFail=0,padHigh=0,initFail=0,lateCorrupt=0;
static bool requireInvalid=false;
struct Event{char kind;uint16_t pin;};static std::vector<Event> gpioEvents;
#define CHECK(v) do{++checks;if(!(v)){std::cerr<<__LINE__<<": "<<#v<<"\n";std::abort();}}while(0)
uint32_t __get_IPSR(){return irq;}
void test_gpio_clock(unsigned p){if(p==4)clockE=true;}
void HAL_GPIO_WritePin(GPIO_TypeDef*p,uint16_t mask,GPIO_PinState state){
 CHECK(state==GPIO_PIN_RESET);CHECK(p==GPIOE);if(requireInvalid)CHECK(!vitalsGate.read(100,false,false,false,true).valid());
 gpioEvents.push_back({'w',mask});if(!(writeFail&mask))p->ODR&=~mask;
}
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef*p,uint16_t m){return(p->ODR&m)||(padHigh&m)?GPIO_PIN_SET:GPIO_PIN_RESET;}
void HAL_GPIO_Init(GPIO_TypeDef*p,GPIO_InitTypeDef*c){
 gpioEvents.push_back({'i',uint16_t(c->Pin)});if(initFail&c->Pin)return;
 for(unsigned b=0;b<16;++b)if(c->Pin&(1u<<b)){
  p->MODER=(p->MODER&~(3u<<(2*b)))|((c->Mode&3u)<<(2*b));p->PUPDR=(p->PUPDR&~(3u<<(2*b)))|((c->Pull&3u)<<(2*b));p->OTYPER&=~(1u<<b);
 }
 if(c->Pin==GPIO_PIN_8&&lateCorrupt)p->PUPDR|=1u<<(2*lateCorrupt);
}
static void reset(bool begin=true){
 ++cases;clockE=false;irq=writeFail=padHigh=initFail=lateCorrupt=0;requireInvalid=false;vitalsInitialized=false;vitalsMotionEpoch=1;vitalsGate.qualify(false);gpioEvents.clear();
 for(unsigned i=0;i<8;++i){test_ports[i]={};test_ports[i].id=i;test_ports[i].MODER=0xaaaaaaaau;test_ports[i].PUPDR=0xaaaaaaaau;test_ports[i].ODR=0xffffu;test_ports[i].OTYPER=0xffffu;}
 if(begin){CHECK(Rehber_VitalsPinsBegin());}gpioEvents.clear();
}
static void energized(unsigned mask=15){
 const unsigned bits[]={3,9,7,10};for(unsigned i=0;i<4;++i)if(mask&(1u<<i))GPIOE->ODR|=1u<<bits[i];
 GPIOE->MODER=(GPIOE->MODER&~(3u<<16))|(GPIO_MODE_OUTPUT_PP<<16);GPIOE->PUPDR|=1u<<16;GPIOE->ODR|=GPIO_PIN_8;
}
static void publish(){vitalsGate.qualify(true);vitalsGate.publish({72,98,100,true,false,true});CHECK(vitalsGate.read(100,false,false,false,true).valid());requireInvalid=true;}
static void isolated(){for(auto p:vitalsOutputs)CHECK(low(p));CHECK(modeIs(REHBER_VITALS_MFIO,GPIO_MODE_INPUT));}
struct RealFake:Fake {
 unsigned isolateCalls=0;
 bool vitalsIsolate()override{++isolateCalls;return Rehber_VitalsIsolate();}
 void vitalsInvalidate()override{Rehber_VitalsInvalidate();}
 bool output(uint8_t pin,bool high)override{if(pin==41&&!high)isolated();return Fake::output(pin,high);}
};
static void until(RealFake& h,NrfBoardController& c,NrfBoardState target){for(unsigned i=0;i<180&&c.state()!=target;++i){h.now+=5;c.poll();}CHECK(c.state()==target);}
int main(){
 reset(false);publish();CHECK(!Rehber_VitalsIsolate());CHECK(gpioEvents.empty());CHECK(!vitalsGate.read(100,false,false,false,true).valid());
 for(unsigned mask=0;mask<16;++mask){
  reset();energized(mask);publish();GPIO_TypeDef before[8];std::memcpy(before,test_ports,sizeof(before));const auto epoch=vitalsMotionEpoch;
  CHECK(Rehber_VitalsIsolate());isolated();CHECK(vitalsMotionEpoch==epoch+1);CHECK(!vitalsGate.read(100,false,false,false,true).valid());
  CHECK(gpioEvents.size()==5);const unsigned expected[]={3,9,7,8,10};for(unsigned i=0;i<5;++i){CHECK(gpioEvents[i].pin==(1u<<expected[i]));CHECK(gpioEvents[i].kind==(i==3?'i':'w'));}
  constexpr unsigned outputs=GPIO_PIN_3|GPIO_PIN_7|GPIO_PIN_9|GPIO_PIN_10;
  CHECK((GPIOE->ODR&~outputs)==(before[4].ODR&~outputs));
  CHECK((GPIOE->MODER&~(3u<<16))==(before[4].MODER&~(3u<<16)));CHECK((GPIOE->PUPDR&~(3u<<16))==(before[4].PUPDR&~(3u<<16)));
  for(unsigned i=0;i<8;++i)if(i!=4)CHECK(std::memcmp(&before[i],&test_ports[i],sizeof(before[i]))==0);
 }
 for(unsigned bit:{3u,7u,9u,10u})for(unsigned fault=0;fault<5;++fault){
  reset();energized();publish();
  if(fault==0)writeFail=1u<<bit;
  if(fault==1)padHigh=1u<<bit;
  if(fault==2)GPIOE->MODER&=~(3u<<(2*bit));
  if(fault==3)GPIOE->PUPDR|=1u<<(2*bit);
  if(fault==4)GPIOE->OTYPER|=1u<<bit;
  CHECK(!Rehber_VitalsIsolate());CHECK(!vitalsGate.read(100,false,false,false,true).valid());
  // Before reaching the logic OFF step, preserve its current high request.
  if(bit!=10){CHECK(GPIOE->ODR&GPIO_PIN_10);for(auto e:gpioEvents)CHECK(e.kind!='w'||e.pin!=GPIO_PIN_10);}
  CHECK(gpioEvents.size()>=3);CHECK(gpioEvents[0].pin==GPIO_PIN_3&&gpioEvents[1].pin==GPIO_PIN_9&&gpioEvents[2].pin==GPIO_PIN_7);
  if(bit==9)for(auto e:gpioEvents)CHECK(e.kind!='i');
 }
 for(unsigned bit:{3u,7u,9u}){reset();energized();publish();lateCorrupt=bit;CHECK(!Rehber_VitalsIsolate());CHECK(GPIOE->ODR&GPIO_PIN_10);for(auto e:gpioEvents)CHECK(e.kind!='w'||e.pin!=GPIO_PIN_10);}
 {reset();energized();publish();initFail=GPIO_PIN_8;CHECK(!Rehber_VitalsIsolate());CHECK(GPIOE->ODR&GPIO_PIN_10);}
 for(bool inIrq:{false,true}){reset();energized();publish();if(inIrq)irq=1;else clockE=false;CHECK(!Rehber_VitalsIsolate());CHECK(gpioEvents.empty());CHECK(GPIOE->ODR&GPIO_PIN_10);}
 // Actual GPIO function called by actual PRE controller with modelled I2C/rails.
 {reset();RealFake h;NrfBoardController c(h);CHECK(c.begin());until(h,c,NrfBoardState::Off);CHECK(c.vitalsAcquire());until(h,c,NrfBoardState::AuxiliaryReady);energized();publish();
  writeFail=GPIO_PIN_9;const unsigned old=h.isolateCalls;CHECK(!c.vitalsRelease());CHECK(h.isolateCalls>old);CHECK(c.state()==NrfBoardState::Held&&c.vitalsLeaseActive()&&h.levels[41]);CHECK(GPIOE->ODR&GPIO_PIN_10);
  for(unsigned i=0;i<10;++i){h.now+=5;c.poll();CHECK(h.levels[41]);}writeFail=0;CHECK(c.begin());until(h,c,NrfBoardState::Off);CHECK(!h.levels[41]&&!c.vitalsLeaseActive());isolated();
 }
 {reset();RealFake h;NrfBoardController c(h);CHECK(c.begin());until(h,c,NrfBoardState::Off);CHECK(c.start());until(h,c,NrfBoardState::Ready);CHECK(c.vitalsAcquire());energized();publish();CHECK(c.vitalsRelease());CHECK(c.ready()&&h.levels[41]&&!c.vitalsLeaseActive());isolated();CHECK(c.stop());until(h,c,NrfBoardState::Off);}
 std::cout<<"{\"scenarios\":"<<cases<<",\"assertions\":"<<checks<<",\"actual_GPIO_and_PRE_controller_executed\":true,\"physical_effects_mocked\":true}\n";
}
