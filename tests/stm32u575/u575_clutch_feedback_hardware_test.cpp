#include <cassert>
#include <cstdio>
#include <cstring>
#include <vector>
#include "../../firmware/stm32u575/RehberU575ClutchFeedback/lid_hardware.cpp"
GPIO_TypeDef test_ports[8]{};TIM_TypeDef test_tim3{},test_tim1{};RCC_ControlTest test_rcc{};
uint32_t SystemCoreClock=160000000;
static uint32_t irq=0,pclk=160000000;static unsigned cases=0,checks=0,halCalls=0,failAt=0;static bool corruptGpio=false,stuckQ=false;
static std::vector<RehberPin> writes;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line%d %s\n",__LINE__,#v);assert(v);}}while(0)
static int result(){return ++halCalls==failAt?HAL_ERROR:HAL_OK;}
static void reset(){initialized=owned=sticky=false;profile={};requestedPulse=0;pwm={};test_tim3={};test_rcc={};std::memset(test_ports,0,sizeof(test_ports));for(unsigned i=0;i<8;i++)test_ports[i].id=i;irq=0;pclk=SystemCoreClock=160000000;cases++;halCalls=failAt=0;corruptGpio=stuckQ=false;writes.clear();GPIOC->ODR=GPIO_PIN_3|GPIO_PIN_12;GPIOD->ODR=GPIO_PIN_15;}
uint32_t __get_IPSR(){return irq;}
uint32_t HAL_RCC_GetPCLK1Freq(){return pclk;}
void test_gpio_clock(unsigned p){CHECK(p==1||p==2||p==3);}
void HAL_GPIO_WritePin(GPIO_TypeDef* p,uint16_t mask,GPIO_PinState value){writes.push_back({p,mask,255});if(value==GPIO_PIN_SET)p->ODR|=mask;else p->ODR&=~mask;if(p==GPIOB&&mask==GPIO_PIN_5&&value==GPIO_PIN_RESET&&!stuckQ)GPIOD->ODR&=~GPIO_PIN_2;}
void HAL_GPIO_Init(GPIO_TypeDef* p,GPIO_InitTypeDef* c){unsigned b=__builtin_ctz(c->Pin);p->MODER=(p->MODER&~(3U<<(b*2)))|((c->Mode&3)<<(b*2));p->OTYPER&=~c->Pin;p->PUPDR&=~(3U<<(b*2));if(c->Mode==GPIO_MODE_AF_PP)p->AFR[b/8]=(p->AFR[b/8]&~(15U<<((b%8)*4)))|(c->Alternate<<((b%8)*4));if(corruptGpio)p->MODER^=1U<<(b*2);}
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef* p,uint16_t mask){return (p->ODR&mask)?GPIO_PIN_SET:GPIO_PIN_RESET;}
void test_tim3_reset(){test_tim3={};}
HAL_StatusTypeDef HAL_TIM_PWM_Init(TIM_HandleTypeDef* h){CHECK(h->Instance==TIM3&&h->Init.Prescaler==159&&h->Init.CounterMode==TIM_COUNTERMODE_UP&&h->Init.AutoReloadPreload==TIM_AUTORELOAD_PRELOAD_ENABLE);TIM3->PSC=h->Init.Prescaler;TIM3->ARR=h->Init.Period;TIM3->CR1=TIM_CR1_ARPE;return result();}
HAL_StatusTypeDef HAL_TIM_PWM_ConfigChannel(TIM_HandleTypeDef* h,TIM_OC_InitTypeDef* c,uint32_t ch){CHECK(h->Instance==TIM3&&ch==TIM_CHANNEL_1&&c->OCMode==TIM_OCMODE_PWM1);TIM3->CCMR1=c->OCMode|TIM_CCMR1_OC1PE;TIM3->CCR1=c->Pulse;return result();}
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef* h,uint32_t ch){CHECK(h->Instance==TIM3&&ch==TIM_CHANNEL_1);TIM3->CR1|=TIM_CR1_CEN;TIM3->CCER|=TIM_CCER_CC1E;return result();}
HAL_StatusTypeDef HAL_TIM_PWM_Stop(TIM_HandleTypeDef* h,uint32_t ch){CHECK(h->Instance==TIM3&&ch==TIM_CHANNEL_1);return result();}
HAL_StatusTypeDef HAL_TIM_PWM_DeInit(TIM_HandleTypeDef* h){CHECK(h->Instance==TIM3);return result();}
static RehberLidPwmProfile testProfile(){return {20000,1000,2000,true};}
static void start(){CHECK(Rehber_LidHardwareBegin());auto p=testProfile();CHECK(Rehber_LidPwmBegin(&p,1000));CHECK(Rehber_LidPwmHealthy());}
int main(){
 float missing=123;uint32_t stamp=456;CHECK(!Rehber_LidSliderRead(&missing,&stamp));CHECK(missing==123&&stamp==456);CHECK(!Rehber_LidSliderRead(nullptr,nullptr));
 reset();CHECK(Rehber_LidHardwareBegin());CHECK(Rehber_LidHardwareQuiet());CHECK(!owned&&TIM3->CR1==0);CHECK(!Rehber_LidHardwareOutput(LID_RUN,true));CHECK(!Rehber_LidHardwareOutput(LID_ARM,true));
 reset();irq=1;CHECK(!Rehber_LidHardwareBegin()&&writes.empty());
 reset();SystemCoreClock=4000000;CHECK(!Rehber_LidHardwareBegin()&&writes.empty());
 for(unsigned k=0;k<7;k++){reset();CHECK(Rehber_LidHardwareBegin());auto p=testProfile();unsigned pulse=1000;
  switch(k){case 0:p.verified=false;break;case 1:p.period_us=2999;break;case 2:p.period_us=50001;break;case 3:p.pulse_zero_us=499;break;case 4:p.pulse_nine_us=2501;break;case 5:p.pulse_nine_us=p.pulse_zero_us;break;default:pulse=2100;}
  CHECK(!Rehber_LidPwmBegin(&p,pulse));CHECK(!owned&&Rehber_LidHardwareQuiet());
 }
 for(unsigned k=0;k<14;k++){reset();start();
  switch(k){case 0:TIM3->PSC++;break;case 1:TIM3->ARR++;break;case 2:TIM3->CCR1++;break;case 3:TIM3->CR1&=~TIM_CR1_CEN;break;case 4:TIM3->CCER|=TIM_CCER_CC1P;break;case 5:TIM3->CCMR1&=~TIM_CCMR1_OC1PE;break;case 6:GPIOB->MODER^=1U<<8;break;case 7:GPIOB->AFR[0]^=1U<<16;break;case 8:GPIOB->OTYPER|=GPIO_PIN_4;break;case 9:GPIOB->PUPDR|=1U<<8;break;case 10:RCC->APB1ENR1=0;break;case 11:RCC->CFGR2=0x10;break;case 12:pclk=80000000;break;default:SystemCoreClock=80000000;}
  CHECK(!Rehber_LidPwmHealthy());CHECK(!Rehber_LidHardwareOutput(LID_RUN,true));CHECK(!Rehber_LidHardwareOutput(LID_ARM,true));CHECK(!Rehber_LidPwmPulse(1200));CHECK(Rehber_LidHardwareCut());
 }
 reset();start();CHECK(Rehber_LidPwmPulse(1262));CHECK(TIM3->CCR1==1262&&TIM3->EGR==0);CHECK(!Rehber_LidPwmPulse(2001));CHECK(Rehber_LidHardwareOutput(LID_REG,true));CHECK(Rehber_LidHardwareOutput(LID_RUN,true));CHECK(Rehber_LidHardwareOutput(LID_ARM,true));
 writes.clear();CHECK(Rehber_LidHardwareCut());CHECK(!writes.empty()&&writes[0].port==GPIOB&&writes[0].mask==GPIO_PIN_5);CHECK(Rehber_LidHardwareQuiet());CHECK(((GPIOB->MODER>>8)&3)==1&&!(GPIOB->ODR&GPIO_PIN_4));
 for(unsigned k=0;k<3;k++){reset();failAt=k+1;CHECK(Rehber_LidHardwareBegin());auto p=testProfile();CHECK(!Rehber_LidPwmBegin(&p,1000));CHECK(Rehber_LidHardwareQuiet());}
 for(unsigned k=0;k<2;k++){reset();start();failAt=halCalls+1+k;CHECK(!Rehber_LidHardwareCut());CHECK(sticky);CHECK(!Rehber_LidHardwareQuiet());CHECK(!Rehber_LidHardwareOutput(LID_REG,true));}
 reset();corruptGpio=true;CHECK(!Rehber_LidHardwareBegin());CHECK(sticky);
 reset();start();GPIOC->ODR&=~GPIO_PIN_3;CHECK(!Rehber_LidHardwareOutput(LID_RUN,true));
 reset();start();GPIOD->ODR&=~GPIO_PIN_15;CHECK(!Rehber_LidHardwareOutput(LID_RUN,true));
 reset();start();CHECK(!Rehber_LidHardwareOutput(static_cast<RehberLidOutput>(-1),true));bool value=false;CHECK(!Rehber_LidHardwareInput(static_cast<RehberLidInput>(-1),&value));
 // Documented333Hz carrier: no endpoint calibration or physical waveform claim.
 for(uint16_t period:{uint16_t(3000),uint16_t(3003),uint16_t(10000),uint16_t(20000),uint16_t(50000)}){
  reset();CHECK(Rehber_LidHardwareBegin());RehberLidPwmProfile p={period,1500,2100,true};
  CHECK(Rehber_LidPwmBegin(&p,1520));CHECK(TIM3->ARR==unsigned(period-1)&&TIM3->CCR1==1520);
  CHECK(Rehber_LidPwmPulse(2100));CHECK(TIM3->CCR1==2100&&TIM3->EGR==0);
  CHECK(period-TIM3->CCR1>=500);CHECK(Rehber_LidHardwareCut());CHECK(Rehber_LidHardwareQuiet());
 }
 for(unsigned mode=0;mode<5;mode++){
  reset();CHECK(Rehber_LidHardwareBegin());RehberLidPwmProfile p={3003,1500,2100,true};
  if(mode==0)p.period_us=2999;else if(mode==1)p.verified=false;else if(mode==2)p.pulse_nine_us=3000;
  else if(mode==3)p.pulse_zero_us=0;else p.period_us=0;
  CHECK(!Rehber_LidPwmBegin(&p,1520));CHECK(!owned&&Rehber_LidHardwareQuiet());
 }
 // A matching corrupted ARR/profile cannot bypass the shared validity policy.
 for(unsigned mode=0;mode<4;mode++){
  reset();CHECK(Rehber_LidHardwareBegin());RehberLidPwmProfile p={3003,1500,2100,true};CHECK(Rehber_LidPwmBegin(&p,1520));
  if(mode==0){profile.period_us=2999;TIM3->ARR=2998;}
  else if(mode==1)profile.verified=false;
  else if(mode==2){requestedPulse=2501;TIM3->CCR1=2501;}
  else profile.pulse_nine_us=1400;
  CHECK(!Rehber_LidPwmHealthy());CHECK(!Rehber_LidHardwareOutput(LID_RUN,true));
  CHECK(!Rehber_LidPwmPulse(1520));CHECK(Rehber_LidHardwareCut());
 }
 std::printf("{\"scenarios\":%u,\"assertions\":%u,\"HAL_GPIO_timer_effects_mocked\":true}\n",cases,checks);
}
