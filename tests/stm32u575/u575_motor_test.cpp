#include <cassert>
#include <cstring>
#include <iostream>
#include "../../firmware/stm32u575/RehberU575Navigation/motor_hardware.cpp"
#include "../../firmware/stm32u575/RehberU575Navigation/Stm32NavHaptic.h"
GPIO_TypeDef test_ports[8]={};TIM_TypeDef test_tim={};RCC_TestType test_rcc={};bool timer_clock=false;uint32_t SystemCoreClock=160000000;
static unsigned checks=0,cases=0,calls=0,failAt=0;static uint32_t pclk=160000000;
static uint16_t stuck=0;static bool ignoreAF=false,badStart=false;
#define CHECK(x) do{if(!(x)){std::cerr<<"FAIL "<<__LINE__<<": "<<#x<<"\n";std::abort();}++checks;}while(0)
static int result(){return ++calls==failAt?HAL_ERROR:HAL_OK;}
static void reset(){motor_timer={};motor_initialized=false;test_tim={};test_rcc={};memset(test_ports,0,sizeof(test_ports));timer_clock=false;SystemCoreClock=pclk=160000000;calls=failAt=0;stuck=0;ignoreAF=badStart=false;}
static unsigned mode(unsigned bit){return (GPIOB->MODER>>(2*bit))&3;}
static bool pin(unsigned bit){
 if(mode(bit)==1)return GPIOB->odr&(1u<<bit);
 if(mode(bit)==0)return false; // External gate pulldown modeled, no electrical qualification.
 const uint32_t enable=bit==8?TIM_CCER_CC3E:TIM_CCER_CC4E,compare=bit==8?TIM4->CCR3:TIM4->CCR4;
 return (TIM4->CCER&enable)&&TIM4->CNT>=compare;
}
static void tick(unsigned n){while(n--){if(timer_clock&&(RCC->APB1SMENR1&RCC_APB1SMENR1_TIM4SMEN)&&(TIM4->CR1&TIM_CR1_CEN)){if(++TIM4->CNT>TIM4->ARR){TIM4->CNT=0;if((TIM4->CR1&TIM_CR1_OPM)&&!(TIM4->CR1&TIM_CR1_UDIS))TIM4->CR1&=~TIM_CR1_CEN;}}}} // Emulated clock ticks while CPU sleeps, no CPU poll.
void HAL_GPIO_WritePin(GPIO_TypeDef*p,uint16_t mask,GPIO_PinState v){CHECK(p==GPIOB&&(mask==GPIO_PIN_8||mask==GPIO_PIN_9)&&v==GPIO_PIN_RESET);if(!(mask&stuck))p->odr&=~uint32_t(mask);}
void HAL_GPIO_Init(GPIO_TypeDef*p,GPIO_InitTypeDef*c){CHECK(p==GPIOB&&c->Pull==GPIO_NOPULL&&c->Speed==GPIO_SPEED_FREQ_LOW);unsigned bit=__builtin_ctz(c->Pin);if(c->Mode==GPIO_MODE_AF_PP){CHECK(c->Alternate==2);if(ignoreAF)return;}
 p->MODER=(p->MODER&~(3u<<(2*bit)))|((c->Mode&3)<<(2*bit));
 if(c->Mode==GPIO_MODE_AF_PP)p->AFR[bit/8]=(p->AFR[bit/8]&~(15u<<((bit%8)*4)))|(c->Alternate<<((bit%8)*4));
}
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef*p,uint16_t mask){CHECK(p==GPIOB);return p->odr&mask?GPIO_PIN_SET:GPIO_PIN_RESET;}
uint32_t HAL_RCC_GetPCLK1Freq(){return pclk;}
HAL_StatusTypeDef HAL_TIM_PWM_Init(TIM_HandleTypeDef*p){CHECK(p->Instance==TIM4&&p->Init.Prescaler==15999&&p->Init.Period==2200&&p->Init.CounterMode==TIM_COUNTERMODE_UP&&p->Init.AutoReloadPreload==TIM_AUTORELOAD_PRELOAD_DISABLE);TIM4->PSC=p->Init.Prescaler;TIM4->ARR=p->Init.Period;return result();}
HAL_StatusTypeDef HAL_TIM_PWM_ConfigChannel(TIM_HandleTypeDef*,TIM_OC_InitTypeDef*c,uint32_t ch){CHECK((ch==TIM_CHANNEL_3||ch==TIM_CHANNEL_4)&&c->OCMode==TIM_OCMODE_PWM2&&c->Pulse==1&&c->OCPolarity==TIM_OCPOLARITY_HIGH&&c->OCFastMode==TIM_OCFAST_DISABLE);if(ch==TIM_CHANNEL_3){TIM4->CCR3=c->Pulse;TIM4->CCMR2|=c->OCMode;}else{TIM4->CCR4=c->Pulse;TIM4->CCMR2|=c->OCMode<<8;}return result();}
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef*,uint32_t ch){CHECK(ch==TIM_CHANNEL_3||ch==TIM_CHANNEL_4);TIM4->CCER|=ch==TIM_CHANNEL_3?TIM_CCER_CC3E:TIM_CCER_CC4E;if(badStart)TIM4->CCER|=TIM_CCER_CC3E|TIM_CCER_CC4E;TIM4->CR1|=TIM_CR1_CEN;return result();}
HAL_StatusTypeDef HAL_TIM_PWM_Stop(TIM_HandleTypeDef*,uint32_t ch){CHECK(!pin(8)&&!pin(9));CHECK(ch==TIM_CHANNEL_3||ch==TIM_CHANNEL_4);TIM4->CCER&=~(ch==TIM_CHANNEL_3?TIM_CCER_CC3E:TIM_CCER_CC4E);if(!TIM4->CCER)TIM4->CR1&=~TIM_CR1_CEN;return result();}
int main(){
 reset();CHECK(Rehber_MotorsAllOff()&&!Rehber_MotorDrive(0)&&!pin(8)&&!pin(9));++cases;
 for(unsigned mode=0;mode<2;++mode){reset();if(mode)pclk=80000000;else SystemCoreClock=80000000;CHECK(!Rehber_MotorBegin()&&!pin(8)&&!pin(9));++cases;}
 for(unsigned failure=1;failure<=5;++failure){reset();failAt=failure;CHECK(!Rehber_MotorBegin()&&!pin(8)&&!pin(9));++cases;}
 for(unsigned side=0;side<2;++side){reset();CHECK(Rehber_MotorBegin()&&!Rehber_MotorBegin());CHECK(Rehber_MotorDrive(side)&&!pin(8)&&!pin(9));tick(1);CHECK(pin(8)==(side==0)&&pin(9)==(side==1));tick(2199);CHECK(pin(8)==(side==0)&&pin(9)==(side==1));tick(1);CHECK(!pin(8)&&!pin(9)&&!(TIM4->CR1&TIM_CR1_CEN));tick(10000);CHECK(!pin(8)&&!pin(9));CHECK(Rehber_MotorDrive(side));tick(1);CHECK(Rehber_MotorsAllOff()&&!pin(8)&&!pin(9));++cases;}
 for(unsigned failure=1;failure<=3;++failure){reset();CHECK(Rehber_MotorBegin());failAt=calls+failure;CHECK(!Rehber_MotorDrive(0)&&!pin(8)&&!pin(9));++cases;}
 for(unsigned fault=0;fault<19;++fault){reset();CHECK(Rehber_MotorBegin());switch(fault){
  case 0:TIM4->CR1&=~TIM_CR1_OPM;break;case 1:TIM4->CR1|=TIM_CR1_UDIS;break;case 2:TIM4->CR1|=TIM_CR1_DIR;break;case 3:TIM4->CR1|=TIM_CR1_CMS;break;case 4:TIM4->CR1|=TIM_CR1_ARPE;break;
  case 5:TIM4->SMCR=1;break;case 6:TIM4->DIER=1;break;case 7:TIM4->PSC=1;break;case 8:TIM4->ARR=65535;break;case 9:TIM4->CCR3=0;break;case 10:TIM4->CCR4=0;break;
  case 11:TIM4->CCMR2^=0x10;break;case 12:TIM4->CCMR2|=1;break;case 13:timer_clock=false;break;case 14:pclk=80000000;break;case 15:SystemCoreClock=80000000;break;case 16:ignoreAF=true;break;case 17:badStart=true;break;case 18:RCC->APB1SMENR1=0;break;
 }CHECK(!Rehber_MotorDrive(0)&&!pin(8)&&!pin(9));++cases;}
 reset();GPIOB->odr=GPIO_PIN_8|GPIO_PIN_9;stuck=GPIO_PIN_8;CHECK(!Rehber_MotorBegin()&&mode(8)==0&&mode(9)==1&&!pin(8)&&!pin(9));++cases;
 reset();CHECK(Rehber_MotorBegin());CHECK(!Rehber_MotorDrive(2)&&!pin(8)&&!pin(9));++cases;
 reset();rehber_v11::Stm32NavHaptic wrapper;CHECK(wrapper.begin());CHECK(wrapper.drive(rehber_v10::HapticSide::Left));tick(1);CHECK(pin(8)&&!pin(9));wrapper.allOff();CHECK(!pin(8)&&!pin(9)&&wrapper.healthy());TIM4->CR1|=TIM_CR1_UDIS;CHECK(!wrapper.drive(rehber_v10::HapticSide::Right)&&!wrapper.healthy()&&!pin(8)&&!pin(9));TIM4->CR1&=~TIM_CR1_UDIS;CHECK(!wrapper.drive(rehber_v10::HapticSide::Left));++cases;
 std::cout<<"PASS: "<<cases<<" real motor source/wrapper scenarios, "<<checks<<" assertions; register/GPIO effects and 220ms one-pulse counter emulated, hardware clock/waveform not physically validated\n";
}
