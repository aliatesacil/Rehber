#include "BoardPins.h"
#include "CameraControlHardware.h"
#include "CameraDmaHardware.h"
static TIM_HandleTypeDef xclk;
static bool clockOwned=false,clockFault=false,controlArmed=false,identified=false;
static bool foreground(){return __get_IPSR()==0;}
static bool pinLow(){
 HAL_GPIO_WritePin(REHBER_CAM_XCLK.port,REHBER_CAM_XCLK.mask,GPIO_PIN_RESET);
 GPIO_InitTypeDef c={};c.Pin=REHBER_CAM_XCLK.mask;c.Mode=GPIO_MODE_OUTPUT_PP;c.Pull=GPIO_NOPULL;c.Speed=GPIO_SPEED_FREQ_LOW;
 HAL_GPIO_Init(REHBER_CAM_XCLK.port,&c);
 return HAL_GPIO_ReadPin(REHBER_CAM_XCLK.port,REHBER_CAM_XCLK.mask)==GPIO_PIN_RESET;
}
static bool exactClock(){
 return clockOwned&&!clockFault&&(RCC->APB2ENR&RCC_APB2ENR_TIM1EN)&&SystemCoreClock==160000000U&&HAL_RCC_GetPCLK2Freq()==160000000U&&
  (RCC->CFGR2&RCC_CFGR2_PPRE2)==RCC_HCLK_DIV1&&TIM1->PSC==0&&TIM1->ARR==7&&TIM1->CCR1==4&&
  (TIM1->CR1&TIM_CR1_CEN)&&(TIM1->CCER&TIM_CCER_CC1E)&&(TIM1->BDTR&TIM_BDTR_MOE)&&
  (TIM1->CCMR1&(TIM_CCMR1_OC1M|TIM_CCMR1_CC1S))==TIM_OCMODE_PWM1&&
  !(TIM1->CCER&(TIM_CCER_CC1P|TIM_CCER_CC1NP));
}
extern "C" void Rehber_CameraControlCancel(void){if(foreground()){controlArmed=false;identified=false;}}
extern "C" void Rehber_CameraControlFailed(void){Rehber_CameraControlCancel();}
extern "C" bool Rehber_CameraClockReady(void){return foreground()&&exactClock();}
extern "C" bool Rehber_CameraClockStop(void){
 if(!foreground())return false;
 Rehber_CameraControlCancel();
 // An active/poisoned DMA owner must finish cleanup before clock/pin takeover.
 if(!Rehber_CameraQuiescent())return false;
 __HAL_RCC_GPIOA_CLK_ENABLE();
 bool ok=true;
 if(clockOwned){
  ok=HAL_TIM_PWM_Stop(&xclk,TIM_CHANNEL_1)==HAL_OK;
  TIM1->CCER&=~TIM_CCER_CC1E;TIM1->BDTR&=~TIM_BDTR_MOE;TIM1->CR1&=~TIM_CR1_CEN;__DSB();
  const bool quiet=!(TIM1->CCER&TIM_CCER_CC1E)&&!(TIM1->BDTR&TIM_BDTR_MOE)&&!(TIM1->CR1&TIM_CR1_CEN);
  ok=quiet&&ok;
  ok=(HAL_TIM_PWM_DeInit(&xclk)==HAL_OK)&&ok;
  if(quiet){__HAL_RCC_TIM1_CLK_DISABLE();clockOwned=false;}
 }
 const bool low=pinLow();ok=low&&ok;
 if(!ok)clockFault=true;
 return ok&&!clockFault;
}
extern "C" bool Rehber_CameraClockStart(uint32_t hz){
 if(!foreground()||clockOwned||clockFault||hz!=20000000U||!Rehber_CameraQuiescent()||
    SystemCoreClock!=160000000U||HAL_RCC_GetPCLK2Freq()!=160000000U||
    (RCC->CFGR2&RCC_CFGR2_PPRE2)!=RCC_HCLK_DIV1)return false;
 Rehber_CameraControlCancel();__HAL_RCC_GPIOA_CLK_ENABLE();if(!pinLow()){clockFault=true;return false;}
 __HAL_RCC_TIM1_CLK_ENABLE();__HAL_RCC_TIM1_FORCE_RESET();__HAL_RCC_TIM1_RELEASE_RESET();clockOwned=true;
 xclk={};xclk.Instance=TIM1;xclk.Init.Prescaler=0;xclk.Init.CounterMode=TIM_COUNTERMODE_UP;xclk.Init.Period=7;
 xclk.Init.ClockDivision=TIM_CLOCKDIVISION_DIV1;xclk.Init.RepetitionCounter=0;xclk.Init.AutoReloadPreload=TIM_AUTORELOAD_PRELOAD_DISABLE;
 TIM_OC_InitTypeDef c={};c.OCMode=TIM_OCMODE_PWM1;c.Pulse=4;c.OCPolarity=TIM_OCPOLARITY_HIGH;c.OCNPolarity=TIM_OCNPOLARITY_HIGH;
 c.OCFastMode=TIM_OCFAST_DISABLE;c.OCIdleState=TIM_OCIDLESTATE_RESET;c.OCNIdleState=TIM_OCNIDLESTATE_RESET;
 if(HAL_TIM_PWM_Init(&xclk)!=HAL_OK||HAL_TIM_PWM_ConfigChannel(&xclk,&c,TIM_CHANNEL_1)!=HAL_OK){Rehber_CameraClockStop();return false;}
 TIM1->CNT=0;TIM1->EGR=TIM_EGR_UG;
 if(HAL_TIM_PWM_Start(&xclk,TIM_CHANNEL_1)!=HAL_OK||!exactClock()){Rehber_CameraClockStop();return false;}
 // Only expose the waveform after timer configuration has been checked.
 GPIO_InitTypeDef g={};g.Pin=REHBER_CAM_XCLK.mask;g.Mode=GPIO_MODE_AF_PP;g.Pull=GPIO_NOPULL;g.Speed=GPIO_SPEED_FREQ_HIGH;g.Alternate=REHBER_CAM_XCLK.af;
 HAL_GPIO_Init(REHBER_CAM_XCLK.port,&g);return true;
}
extern "C" bool Rehber_CameraControlArm(bool ready){
 if(!foreground()||controlArmed||!ready||!Rehber_CameraClockReady()||!Rehber_CameraQuiescent())return false;
 identified=false;controlArmed=true;return true;
}
extern "C" bool Rehber_CameraControlAuthorized(void){
 return foreground()&&controlArmed&&Rehber_CameraClockReady()&&Rehber_CameraQuiescent();
}
extern "C" bool Rehber_CameraIdentify(uint16_t* out){
 if(!out||!Rehber_CameraControlAuthorized())return false;
 uint8_t hi=0,lo=0;
 if(!Rehber_CameraRegisterRead16(0x300a,&hi)||!Rehber_CameraRegisterRead16(0x300b,&lo))return false;
 const uint16_t id=uint16_t(uint16_t(hi)<<8)|lo;
 if(id!=0x3660){Rehber_CameraControlFailed();return false;}
 *out=id;identified=true;return true;
}
extern "C" bool Rehber_CameraIdentified(void){return Rehber_CameraControlAuthorized()&&identified;}
