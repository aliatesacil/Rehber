#include "LidHardware.h"
#include "LidPwmBounds.h"
#include "BoardPins.h"
#include <initializer_list>
static TIM_HandleTypeDef pwm;
static bool initialized=false,owned=false,sticky=false;
static RehberLidPwmProfile profile{};
static uint16_t requestedPulse=0;
static bool foreground(){return __get_IPSR()==0;}
static unsigned bit(RehberPin p){return unsigned(__builtin_ctz(unsigned(p.mask)));}
static bool outputMode(RehberPin p){unsigned b=bit(p);return ((p.port->MODER>>(b*2))&3)==1&&!(p.port->OTYPER&p.mask)&&!((p.port->PUPDR>>(b*2))&3);}
static bool drive(RehberPin p,bool high){
 HAL_GPIO_WritePin(p.port,p.mask,high?GPIO_PIN_SET:GPIO_PIN_RESET);
 GPIO_InitTypeDef c={};c.Pin=p.mask;c.Mode=GPIO_MODE_OUTPUT_PP;c.Pull=GPIO_NOPULL;c.Speed=GPIO_SPEED_FREQ_LOW;HAL_GPIO_Init(p.port,&c);
 return outputMode(p)&&((p.port->ODR&p.mask)!=0)==high&&(HAL_GPIO_ReadPin(p.port,p.mask)==GPIO_PIN_SET)==high;
}
static RehberPin outPin(RehberLidOutput o){switch(o){case LID_REG:return REHBER_LID_REG;case LID_RUN:return REHBER_LID_RUN;case LID_ARM:return REHBER_LID_ARM;case LID_HEARTBEAT:return REHBER_LID_WDI;default:return REHBER_LID_ADC_EN;}}
extern "C" bool Rehber_LidHardwareInput(RehberLidInput i,bool* value){
 if(!foreground()||!initialized||!value||unsigned(i)>unsigned(LID_STOP_RELEASED))return false;
 RehberPin p=i==LID_HEALTH?REHBER_LID_HEALTH:i==LID_Q?REHBER_LID_Q:i==LID_EDGE?REHBER_LID_EDGE:REHBER_BUTTON_STOP;
 if(((p.port->MODER>>(bit(p)*2))&3)!=0)return false;
 *value=HAL_GPIO_ReadPin(p.port,p.mask)==GPIO_PIN_SET;return true;
}
static bool timerValid(){
 const unsigned b=bit(REHBER_LID_PWM);
 return owned&&!sticky&&rehber::lid::pulseWithin(profile,requestedPulse)&&SystemCoreClock==160000000U&&HAL_RCC_GetPCLK1Freq()==160000000U&&
  (RCC->CFGR2&RCC_CFGR2_PPRE1)==RCC_HCLK_DIV1&&(RCC->APB1ENR1&RCC_APB1ENR1_TIM3EN)&&
  TIM3->PSC==159&&TIM3->ARR==uint32_t(profile.period_us-1)&&TIM3->CCR1==requestedPulse&&
  (TIM3->CR1&(TIM_CR1_CEN|TIM_CR1_ARPE))==(TIM_CR1_CEN|TIM_CR1_ARPE)&&
  (TIM3->CCER&(TIM_CCER_CC1E|TIM_CCER_CC1P|TIM_CCER_CC1NP))==TIM_CCER_CC1E&&
  (TIM3->CCMR1&(TIM_CCMR1_OC1M|TIM_CCMR1_CC1S|TIM_CCMR1_OC1PE))==(TIM_OCMODE_PWM1|TIM_CCMR1_OC1PE)&&
  ((REHBER_LID_PWM.port->MODER>>(b*2))&3)==2&&!(REHBER_LID_PWM.port->OTYPER&REHBER_LID_PWM.mask)&&
  !((REHBER_LID_PWM.port->PUPDR>>(b*2))&3)&&((REHBER_LID_PWM.port->AFR[b/8]>>((b%8)*4))&15)==2;
}
extern "C" bool Rehber_LidHardwareCut(void){
 if(!foreground())return false;
 // RUN clears the hardware latch before any HAL timer/ADC/bus cleanup.
 bool ok=drive(REHBER_LID_RUN,false);ok=drive(REHBER_LID_ARM,false)&&ok;ok=drive(REHBER_LID_WDI,false)&&ok;
 ok=drive(REHBER_LID_REG,false)&&ok;
 if(owned){TIM3->CCER&=~TIM_CCER_CC1E;TIM3->CR1&=~TIM_CR1_CEN;__DSB();
  bool quiet=!(TIM3->CCER&TIM_CCER_CC1E)&&!(TIM3->CR1&TIM_CR1_CEN);
  ok=quiet&&ok;ok=(HAL_TIM_PWM_Stop(&pwm,TIM_CHANNEL_1)==HAL_OK)&&ok;ok=(HAL_TIM_PWM_DeInit(&pwm)==HAL_OK)&&ok;
  if(quiet){__HAL_RCC_TIM3_CLK_DISABLE();owned=false;}
 }
 ok=drive(REHBER_LID_PWM,false)&&ok;if(!ok)sticky=true;return ok&&!sticky;
}
extern "C" bool Rehber_LidHardwareQuiet(void){
 if(!foreground()||!initialized||owned||sticky)return false;
 for(auto p:{REHBER_LID_RUN,REHBER_LID_ARM,REHBER_LID_WDI,REHBER_LID_REG,REHBER_LID_PWM})
  if(!outputMode(p)||(p.port->ODR&p.mask)||HAL_GPIO_ReadPin(p.port,p.mask)!=GPIO_PIN_RESET)return false;
 bool q=false;return Rehber_LidHardwareInput(LID_Q,&q)&&!q;
}
extern "C" bool Rehber_LidHardwareBegin(void){
 if(!foreground()||initialized||sticky||SystemCoreClock!=160000000U)return false;
 __HAL_RCC_GPIOB_CLK_ENABLE();__HAL_RCC_GPIOC_CLK_ENABLE();__HAL_RCC_GPIOD_CLK_ENABLE();
 if(!Rehber_LidHardwareCut()||!drive(REHBER_LID_ADC_EN,false))return false;
 GPIO_InitTypeDef c={};c.Mode=GPIO_MODE_INPUT;c.Pull=GPIO_NOPULL;
 for(auto p:{REHBER_LID_HEALTH,REHBER_LID_Q,REHBER_LID_EDGE}){c.Pin=p.mask;HAL_GPIO_Init(p.port,&c);}
 initialized=true;return Rehber_LidHardwareQuiet();
}
extern "C" bool Rehber_LidHardwareOutput(RehberLidOutput o,bool high){
 if(!foreground()||!initialized||unsigned(o)>unsigned(LID_ADC_ENABLE)||(high&&sticky))return false;
 if(high&&(o==LID_RUN||o==LID_ARM)){
  bool edge=false,stop=false;if(!timerValid()||!Rehber_LidHardwareInput(LID_EDGE,&edge)||!edge||!Rehber_LidHardwareInput(LID_STOP_RELEASED,&stop)||!stop)return false;
 }
 if(high&&o==LID_ARM){bool healthy=false,q=false;if(!Rehber_LidHardwareInput(LID_HEALTH,&healthy)||!healthy||!Rehber_LidHardwareInput(LID_Q,&q)||q||!(REHBER_LID_RUN.port->ODR&REHBER_LID_RUN.mask))return false;}
 bool ok=drive(outPin(o),high);if(!ok){sticky=true;Rehber_LidHardwareCut();}return ok;
}
extern "C" bool Rehber_LidPwmBegin(const RehberLidPwmProfile* p,uint16_t pulse){
 if(!foreground()||!initialized||sticky||owned||!p||!rehber::lid::pulseWithin(*p,pulse)||!Rehber_LidHardwareQuiet()||
  SystemCoreClock!=160000000U||HAL_RCC_GetPCLK1Freq()!=160000000U||(RCC->CFGR2&RCC_CFGR2_PPRE1)!=RCC_HCLK_DIV1)return false;
 const unsigned lo=p->pulse_zero_us<p->pulse_nine_us?p->pulse_zero_us:p->pulse_nine_us;
 const unsigned hi=p->pulse_zero_us>p->pulse_nine_us?p->pulse_zero_us:p->pulse_nine_us;
 if(pulse<lo||pulse>hi)return false;
 profile=*p;requestedPulse=pulse;__HAL_RCC_TIM3_CLK_ENABLE();__HAL_RCC_TIM3_FORCE_RESET();__HAL_RCC_TIM3_RELEASE_RESET();owned=true;
 pwm={};pwm.Instance=TIM3;pwm.Init.Prescaler=159;pwm.Init.CounterMode=TIM_COUNTERMODE_UP;pwm.Init.Period=p->period_us-1;
 pwm.Init.ClockDivision=TIM_CLOCKDIVISION_DIV1;pwm.Init.AutoReloadPreload=TIM_AUTORELOAD_PRELOAD_ENABLE;
 TIM_OC_InitTypeDef c={};c.OCMode=TIM_OCMODE_PWM1;c.Pulse=pulse;c.OCPolarity=TIM_OCPOLARITY_HIGH;c.OCFastMode=TIM_OCFAST_DISABLE;
 if(HAL_TIM_PWM_Init(&pwm)!=HAL_OK||HAL_TIM_PWM_ConfigChannel(&pwm,&c,TIM_CHANNEL_1)!=HAL_OK||HAL_TIM_PWM_Start(&pwm,TIM_CHANNEL_1)!=HAL_OK){Rehber_LidHardwareCut();return false;}
 GPIO_InitTypeDef g={};g.Pin=REHBER_LID_PWM.mask;g.Mode=GPIO_MODE_AF_PP;g.Pull=GPIO_NOPULL;g.Speed=GPIO_SPEED_FREQ_LOW;g.Alternate=2;HAL_GPIO_Init(REHBER_LID_PWM.port,&g);
 if(!timerValid()){sticky=true;Rehber_LidHardwareCut();return false;}return true;
}
extern "C" bool Rehber_LidPwmPulse(uint16_t pulse){
 if(!foreground()||pulse<500||pulse>2500||!timerValid())return false;
 const unsigned lo=profile.pulse_zero_us<profile.pulse_nine_us?profile.pulse_zero_us:profile.pulse_nine_us;
 const unsigned hi=profile.pulse_zero_us>profile.pulse_nine_us?profile.pulse_zero_us:profile.pulse_nine_us;
 if(pulse<lo||pulse>hi)return false;
 // Preload is transferred at the next natural update; no mid-period forced UG.
 TIM3->CCR1=pulse;requestedPulse=pulse;return timerValid();
}
extern "C" bool Rehber_LidPwmHealthy(void){return foreground()&&timerValid();}

// Physical slider sensor is not selected/wired/calibrated. No command-derived
// fallback is allowed. Motion waits unpowered, then faults if data is absent.
extern "C" bool Rehber_LidSliderRead(float*,uint32_t*){return false;}
