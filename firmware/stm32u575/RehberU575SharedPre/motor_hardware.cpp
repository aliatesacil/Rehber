#include "BoardPins.h"
#include "MotorHardware.h"
static TIM_HandleTypeDef motor_timer;
static bool motor_initialized=false;
static bool gpio_mode(RehberPin p,unsigned mode){return p.mask&&((p.port->MODER>>(2U*unsigned(__builtin_ctz(unsigned(p.mask)))))&3U)==mode;}
static bool timer_configuration(){
 const uint32_t forbidden=TIM_CR1_UDIS|TIM_CR1_DIR|TIM_CR1_CMS|TIM_CR1_ARPE;
 return SystemCoreClock==160000000U&&HAL_RCC_GetPCLK1Freq()==160000000U&&__HAL_RCC_TIM4_IS_CLK_ENABLED()&&(RCC->APB1SMENR1&RCC_APB1SMENR1_TIM4SMEN)&&
  (TIM4->CR1&TIM_CR1_OPM)&&!(TIM4->CR1&forbidden)&&TIM4->SMCR==0&&TIM4->DIER==0&&TIM4->PSC==15999&&TIM4->ARR==2200&&TIM4->CCR3==1&&TIM4->CCR4==1&&
  !(TIM4->CCMR2&(TIM_CCMR2_CC3S|TIM_CCMR2_CC4S))&&
  (TIM4->CCMR2&TIM_CCMR2_OC3M)==TIM_OCMODE_PWM2&&(TIM4->CCMR2&TIM_CCMR2_OC4M)==(TIM_OCMODE_PWM2<<8);
}
static bool gpio_low(RehberPin p){
 HAL_GPIO_WritePin(p.port,p.mask,GPIO_PIN_RESET);
 GPIO_InitTypeDef c={};c.Pin=p.mask;c.Mode=GPIO_MODE_OUTPUT_PP;c.Pull=GPIO_NOPULL;c.Speed=GPIO_SPEED_FREQ_LOW;HAL_GPIO_Init(p.port,&c);
 const bool ok=HAL_GPIO_ReadPin(p.port,p.mask)==GPIO_PIN_RESET&&gpio_mode(p,1);
 if(!ok){c.Mode=GPIO_MODE_INPUT;HAL_GPIO_Init(p.port,&c);} // Gate has external30.1k pulldown.
 return ok;
}
extern "C" bool Rehber_MotorsAllOff(void){
 // Disconnect PWM mux before stopping a counter whose current PWM2 level could be HIGH.
 const bool left=gpio_low(REHBER_MOTOR_L_PWM),right=gpio_low(REHBER_MOTOR_R_PWM);
 bool timer=true;
 if(motor_initialized){const bool a=HAL_TIM_PWM_Stop(&motor_timer,TIM_CHANNEL_3)==HAL_OK;const bool b=HAL_TIM_PWM_Stop(&motor_timer,TIM_CHANNEL_4)==HAL_OK;timer=a&&b;}
 return left&&right&&timer;
}
extern "C" bool Rehber_MotorBegin(void){
 if(motor_initialized||SystemCoreClock!=160000000U||HAL_RCC_GetPCLK1Freq()!=160000000U||!Rehber_MotorsAllOff())return false;
 __HAL_RCC_TIM4_CLK_ENABLE();__HAL_RCC_TIM4_CLK_SLEEP_ENABLE();motor_timer.Instance=TIM4;
 motor_timer.Init.Prescaler=15999;motor_timer.Init.CounterMode=TIM_COUNTERMODE_UP;motor_timer.Init.Period=2200;motor_timer.Init.ClockDivision=TIM_CLOCKDIVISION_DIV1;motor_timer.Init.AutoReloadPreload=TIM_AUTORELOAD_PRELOAD_DISABLE;
 if(HAL_TIM_PWM_Init(&motor_timer)!=HAL_OK)return false;
 TIM_OC_InitTypeDef oc={};oc.OCMode=TIM_OCMODE_PWM2;oc.Pulse=1;oc.OCPolarity=TIM_OCPOLARITY_HIGH;oc.OCFastMode=TIM_OCFAST_DISABLE;
 if(HAL_TIM_PWM_ConfigChannel(&motor_timer,&oc,TIM_CHANNEL_3)!=HAL_OK||HAL_TIM_PWM_ConfigChannel(&motor_timer,&oc,TIM_CHANNEL_4)!=HAL_OK)return false;
 TIM4->SMCR=0;TIM4->DIER=0;TIM4->CCER=0;SET_BIT(TIM4->CR1,TIM_CR1_OPM);CLEAR_BIT(TIM4->CR1,TIM_CR1_CEN|TIM_CR1_UDIS|TIM_CR1_DIR|TIM_CR1_CMS|TIM_CR1_ARPE);
 motor_initialized=true;return Rehber_MotorsAllOff()&&timer_configuration();
}
extern "C" bool Rehber_MotorDrive(unsigned side){
 if(!motor_initialized||side>1||!Rehber_MotorsAllOff()||!timer_configuration()||TIM4->CCER!=0)return false;
 TIM4->CNT=0;TIM4->EGR=TIM_EGR_UG;TIM4->SR=0;
 RehberPin p=side?REHBER_MOTOR_R_PWM:REHBER_MOTOR_L_PWM;
 GPIO_InitTypeDef c={};c.Pin=p.mask;c.Mode=GPIO_MODE_AF_PP;c.Pull=GPIO_NOPULL;c.Speed=GPIO_SPEED_FREQ_LOW;c.Alternate=p.af;HAL_GPIO_Init(p.port,&c);
 if(!gpio_mode(p,2)){Rehber_MotorsAllOff();return false;}
 if(HAL_TIM_PWM_Start(&motor_timer,side?TIM_CHANNEL_4:TIM_CHANNEL_3)!=HAL_OK){Rehber_MotorsAllOff();return false;}
 if(!timer_configuration()||TIM4->CCER!=(side?TIM_CCER_CC4E:TIM_CCER_CC3E)){Rehber_MotorsAllOff();return false;}
 return true;
}
