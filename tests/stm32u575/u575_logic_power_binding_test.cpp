#include <cstdint>
#include <iostream>
static bool clockE=false,clockA=true;
#define __HAL_RCC_GPIOE_IS_CLK_ENABLED() clockE
#define __HAL_RCC_GPIOA_IS_CLK_ENABLED() clockA
#include "../../firmware/stm32u575/RehberU575LogicPower/VitalsHardware.cpp"
#include "../../firmware/stm32u575/RehberU575LogicPower/Stm32LogicPower.h"
#include "../../firmware/stm32u575/RehberU575LogicPower/Stm32MotionSession.h"
using namespace rehber::health;
GPIO_TypeDef test_ports[8]{};
static unsigned cases=0,checks=0,irq=0,adcCalls=0,highLogic=0,highOe=0;
static uint8_t motionRegs[256]{};
static uint32_t now=0;static bool adcOk=true,writeOk=true;static int overrideLogic=-1;static uint16_t revokePin=0;
#define CHECK(x) do{++checks;if(!(x)){std::cerr<<__LINE__<<": "<<#x<<"\n";std::abort();}}while(0)
uint32_t __get_IPSR(){return irq;}
void test_gpio_clock(unsigned p){if(p==4)clockE=true;}
void HAL_GPIO_WritePin(GPIO_TypeDef*p,uint16_t mask,GPIO_PinState value){
 CHECK(p==GPIOE);if(value==GPIO_PIN_SET){CHECK(mask==GPIO_PIN_9||mask==GPIO_PIN_10);if(mask==GPIO_PIN_9)++highOe;else ++highLogic;}
 if(!writeOk)return;
 if(value==GPIO_PIN_SET){p->ODR|=mask;if(mask==revokePin)adcOk=false;}else p->ODR&=~mask;
}
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef*p,uint16_t m){return p->ODR&m?GPIO_PIN_SET:GPIO_PIN_RESET;}
void HAL_GPIO_Init(GPIO_TypeDef*p,GPIO_InitTypeDef*c){for(unsigned b=0;b<16;++b)if(c->Pin&(1u<<b)){p->MODER=(p->MODER&~(3u<<(2*b)))|((c->Mode&3u)<<(2*b));p->PUPDR=(p->PUPDR&~(3u<<(2*b)))|((c->Pull&3u)<<(2*b));p->OTYPER&=~(1u<<b);}}
extern "C" uint32_t Rehber_TransportNow(){return now;}
bool Rehber_HealthAdcAvailable(){return adcOk&&clockA&&irq==0&&Rehber_HealthAdcPinsReady();}
uint16_t Rehber_HealthAdcFactory14(){return 6000;}
bool Rehber_HealthAdcSample(RailInput in,uint16_t& raw){++adcCalls;raw=0;if(!Rehber_HealthAdcAvailable())return false;if(in==RailInput::Reference)raw=6000;else if(in==RailInput::Logic)raw=overrideLogic>=0?uint16_t(overrideLogic):(GPIOE->ODR&GPIO_PIN_10?4915:0);return true;}
bool Rehber_MotionRegisterRead(const MotionGrant& grant,uint8_t reg,uint8_t* bytes,size_t count){
 if(!grant.motionGranted())return false;
 if(reg==0x0f){bytes[0]=0x44;return true;}if(reg==0x2f){bytes[0]=2;return true;}
 if(reg==0x21&&(motionRegs[reg]&0x40))motionRegs[reg]=0;
 for(size_t i=0;i<count;++i){bytes[i]=reg==0x28?uint8_t(i&1?0:4):motionRegs[reg+i];}return true;
}
bool Rehber_MotionRegisterWrite(const MotionGrant& grant,uint8_t reg,uint8_t value){if(!grant.motionGranted())return false;motionRegs[reg]=value;return true;}
struct Owner {
 bool active=false,pre=true,modem=false;unsigned acquireCalls=0,releaseCalls=0;
 bool vitalsLeaseActive()const{return active;}
 bool vitalsPreReady()const{return active&&pre;}
 bool vitalsAcquire(){++acquireCalls;if(active||!Rehber_VitalsIsolate())return false;active=true;return true;}
 bool vitalsRelease(){++releaseCalls;if(!active||!Rehber_VitalsIsolate())return false;active=false;return true;}
};
struct Fixture {
 Owner owner;Stm32HealthRailIo adcIo;HealthRailMonitor monitor{adcIo};Stm32LogicPower<Owner> power{owner,monitor};
 Fixture(){++cases;clockE=false;clockA=true;irq=adcCalls=highLogic=highOe=0;now=0;adcOk=writeOk=true;overrideLogic=-1;revokePin=0;vitalsInitialized=false;vitalsMotionEpoch=1;vitalsGate.qualify(false);for(auto& p:test_ports)p={};for(auto& v:motionRegs)v=0;GPIOA->MODER=(3u<<10)|(3u<<14);CHECK(Rehber_VitalsPinsBegin());}
 bool configure(){return power.configure({true,55,20,20,100,30});}
 void tick(bool stop=false){auto n=adcCalls;++now;power.poll(stop);CHECK(adcCalls<=n+1);}
 void until(LogicPowerState state,unsigned max=2000){for(unsigned i=0;i<max&&power.state()!=state&&power.state()!=LogicPowerState::Held;++i)tick();CHECK(power.state()==state);}
 void ready(){CHECK(configure());CHECK(power.begin());until(LogicPowerState::Ready);CHECK(power.ready());CHECK(Rehber_LogicPinsMatch(LogicPinState::Interface));}
};
int main(){
 {Fixture q;CHECK(!q.power.begin());for(int i=0;i<50;++i)q.tick();CHECK(adcCalls==0&&highLogic==0&&highOe==0&&q.owner.acquireCalls==0);}
 {Fixture q;q.ready();CHECK(highLogic==1&&highOe==1&&q.owner.active);Stm32MotionIo<Stm32LogicPower<Owner>> motion(q.power);CHECK(motion.arm()&&motion.authorized());q.power.stop();CHECK(!motion.authorized());q.until(LogicPowerState::Off);CHECK(q.power.stoppedVerified()&&!q.owner.active&&q.owner.releaseCalls==1);CHECK(Rehber_LogicPinsMatch(LogicPinState::Isolated));}
 {Fixture q;CHECK(q.configure());CHECK(q.monitor.begin());CHECK(!q.power.begin());q.monitor.cancel();CHECK(q.power.begin());CHECK(q.power.claimsAdc());q.until(LogicPowerState::Ready);}
 {Fixture q;q.owner.pre=false;CHECK(q.configure());CHECK(q.power.begin());for(int i=0;i<200;++i)q.tick();CHECK(highLogic==0&&adcCalls>100);q.owner.pre=true;q.until(LogicPowerState::Ready);CHECK(q.power.ready());}
 {Fixture q;q.ready();q.tick(true);for(int i=0;i<300;++i)q.tick(true);CHECK(q.power.state()==LogicPowerState::Off&&q.power.stoppedVerified());CHECK(q.owner.releaseCalls==1);}
 {Fixture q;q.ready();overrideLogic=4915;q.power.stop();q.until(LogicPowerState::Held);CHECK(q.owner.active&&q.owner.releaseCalls==0&&!q.power.ready());auto n=adcCalls;for(int i=0;i<20;++i)q.tick();CHECK(adcCalls==n);overrideLogic=-1;q.power.stop();q.until(LogicPowerState::Off);CHECK(q.power.stoppedVerified());}
 {Fixture q;q.ready();adcOk=false;q.until(LogicPowerState::Held);CHECK(q.owner.active&&q.owner.releaseCalls==0);}
 {Fixture q;CHECK(q.configure());writeOk=false;CHECK(q.power.begin());q.until(LogicPowerState::Held);CHECK(!q.power.ready());CHECK(highOe==0);}
 {Fixture q;q.owner.modem=true;q.ready();q.power.stop();q.until(LogicPowerState::Off);CHECK(q.owner.modem&&!q.owner.active);}
 {Fixture q;q.ready();q.owner.pre=false;CHECK(!q.power.ready());q.tick();CHECK(q.power.state()==LogicPowerState::Held);}
 {Fixture q;q.ready();Stm32MotionSession<Stm32LogicPower<Owner>> motion(q.power);CHECK(motion.begin());MotionBatch b;bool received=false;
  for(unsigned i=0;i<220&&!received;++i){q.tick();motion.poll(false);received=motion.take(b);}CHECK(received&&b.count==1&&b.samples[0].rawX==4);
  for(int i=0;i<40;++i){q.tick();motion.poll(false);}q.power.stop();b.count=8;CHECK(!motion.take(b));CHECK(b.count==0);q.until(LogicPowerState::Off);
 }
 for(uint16_t pin:{GPIO_PIN_10,GPIO_PIN_9}){Fixture q;CHECK(q.configure());revokePin=pin;CHECK(q.power.begin());q.until(LogicPowerState::Held);CHECK(!q.power.ready()&&q.owner.active&&q.owner.releaseCalls==0);CHECK(Rehber_LogicPinsMatch(LogicPinState::Isolated));}
 {Fixture q;q.owner.pre=false;CHECK(q.configure());CHECK(q.power.begin());for(int i=0;i<30;++i)q.tick();adcOk=false;q.tick();adcOk=true;q.owner.pre=true;q.until(LogicPowerState::Held);CHECK(highLogic==0&&highOe==0&&q.owner.active);q.power.stop();q.until(LogicPowerState::Off);CHECK(q.power.stoppedVerified());}
 {Fixture q;struct TestGrant:RehberLogicEnableGrant{bool allowed(LogicPinState)const override{return true;}}grant;vitalsMotionEpoch=UINT32_MAX-1;CHECK(!Rehber_LogicEnable(grant));CHECK(highLogic==0&&Rehber_LogicPinsMatch(LogicPinState::Isolated));vitalsMotionEpoch=1;CHECK(Rehber_LogicEnable(grant));vitalsMotionEpoch=UINT32_MAX-1;CHECK(!Rehber_InterfaceEnable(grant));CHECK(highOe==0&&Rehber_LogicPinsMatch(LogicPinState::Isolated));}
 std::cout<<"{\"scenarios\":"<<cases<<",\"assertions\":"<<checks<<",\"actual_GPIO_ADC_monitor_power_binding_and_motion_grant\":true,\"physical_effects_and_PRE_owner_mocked\":true}\n";
}
