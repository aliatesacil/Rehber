#include "stm32u5xx_hal.h"
// Compile-time agreement between native SDK and the GPIO/timer host-model constants.
static_assert(GPIO_MODE_INPUT==0 && GPIO_MODE_OUTPUT_PP==1 && GPIO_MODE_AF_PP==2 && GPIO_NOPULL==0);
static_assert(GPIO_AF2_TIM3==2);
static_assert(RCC_CFGR2_PPRE1==0x70 && RCC_APB1ENR1_TIM3EN==2);
static_assert(TIM_CR1_CEN==1 && TIM_CR1_ARPE==0x80 && TIM_CCMR1_OC1PE==8);
static_assert(TIM_CCMR1_CC1S==3 && TIM_CCMR1_OC1M==0x10070 && TIM_OCMODE_PWM1==0x60);
static_assert(TIM_CCER_CC1E==1 && TIM_CCER_CC1P==2 && TIM_CCER_CC1NP==8);
