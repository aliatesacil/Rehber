#ifndef REHBER_U575_MOTOR_HAL_TEST_H
#define REHBER_U575_MOTOR_HAL_TEST_H
#include <stdint.h>
typedef struct {unsigned id;uint32_t odr,MODER,AFR[2];} GPIO_TypeDef;
extern GPIO_TypeDef test_ports[8];
#define GPIOA (&test_ports[0])
#define GPIOB (&test_ports[1])
#define GPIOC (&test_ports[2])
#define GPIOD (&test_ports[3])
#define GPIOE (&test_ports[4])
#define GPIOF (&test_ports[5])
#define GPIOG (&test_ports[6])
#define GPIOH (&test_ports[7])
#define GPIO_PIN_0 ((uint16_t)(1U<<0))
#define GPIO_PIN_1 ((uint16_t)(1U<<1))
#define GPIO_PIN_2 ((uint16_t)(1U<<2))
#define GPIO_PIN_3 ((uint16_t)(1U<<3))
#define GPIO_PIN_4 ((uint16_t)(1U<<4))
#define GPIO_PIN_5 ((uint16_t)(1U<<5))
#define GPIO_PIN_6 ((uint16_t)(1U<<6))
#define GPIO_PIN_7 ((uint16_t)(1U<<7))
#define GPIO_PIN_8 ((uint16_t)(1U<<8))
#define GPIO_PIN_9 ((uint16_t)(1U<<9))
#define GPIO_PIN_10 ((uint16_t)(1U<<10))
#define GPIO_PIN_11 ((uint16_t)(1U<<11))
#define GPIO_PIN_12 ((uint16_t)(1U<<12))
#define GPIO_PIN_13 ((uint16_t)(1U<<13))
#define GPIO_PIN_14 ((uint16_t)(1U<<14))
#define GPIO_PIN_15 ((uint16_t)(1U<<15))
typedef struct {uint32_t Pin,Mode,Pull,Speed,Alternate;} GPIO_InitTypeDef;
typedef enum {GPIO_PIN_RESET=0,GPIO_PIN_SET=1} GPIO_PinState;
#define GPIO_MODE_INPUT 0U
#define GPIO_MODE_OUTPUT_PP 1U
#define GPIO_MODE_ANALOG 3U
#define GPIO_NOPULL 0U
#define GPIO_SPEED_FREQ_LOW 0U
void test_gpio_clock(unsigned port);
void HAL_GPIO_WritePin(GPIO_TypeDef*,uint16_t,GPIO_PinState);
void HAL_GPIO_Init(GPIO_TypeDef*,GPIO_InitTypeDef*);
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef*,uint16_t);
#define __HAL_RCC_GPIOA_CLK_ENABLE() test_gpio_clock(0)
#define __HAL_RCC_GPIOB_CLK_ENABLE() test_gpio_clock(1)
#define __HAL_RCC_GPIOC_CLK_ENABLE() test_gpio_clock(2)
#define __HAL_RCC_GPIOD_CLK_ENABLE() test_gpio_clock(3)
#define __HAL_RCC_GPIOE_CLK_ENABLE() test_gpio_clock(4)
#define __HAL_RCC_GPIOF_CLK_ENABLE() test_gpio_clock(5)
#define __HAL_RCC_GPIOG_CLK_ENABLE() test_gpio_clock(6)
#define __HAL_RCC_GPIOH_CLK_ENABLE() test_gpio_clock(7)
typedef int HAL_StatusTypeDef;
#define HAL_OK 0
#define HAL_ERROR 1
#define PWR_LDO_SUPPLY 0U
#define PWR_REGULATOR_VOLTAGE_SCALE1 1U
#define RCC_OSCILLATORTYPE_MSI 2U
#define RCC_MSI_ON 1U
#define RCC_MSICALIBRATION_DEFAULT 0U
#define RCC_MSIRANGE_4 4U
#define RCC_PLL_ON 1U
#define RCC_PLLSOURCE_MSI 1U
#define RCC_PLLMBOOST_DIV1 1U
#define RCC_PLLVCIRANGE_0 0U
#define RCC_CLOCKTYPE_HCLK 1U
#define RCC_CLOCKTYPE_SYSCLK 2U
#define RCC_CLOCKTYPE_PCLK1 4U
#define RCC_CLOCKTYPE_PCLK2 8U
#define RCC_CLOCKTYPE_PCLK3 16U
#define RCC_SYSCLKSOURCE_PLLCLK 3U
#define RCC_SYSCLK_DIV1 1U
#define RCC_HCLK_DIV1 1U
#define FLASH_LATENCY_4 4U
typedef struct {uint32_t PLLState,PLLSource,PLLMBOOST,PLLM,PLLN,PLLP,PLLQ,PLLR,PLLRGE,PLLFRACN;} RCC_PLLInitTypeDef;
typedef struct {uint32_t OscillatorType,MSIState,MSICalibrationValue,MSIClockRange;RCC_PLLInitTypeDef PLL;} RCC_OscInitTypeDef;
typedef struct {uint32_t ClockType,SYSCLKSource,AHBCLKDivider,APB1CLKDivider,APB2CLKDivider,APB3CLKDivider;} RCC_ClkInitTypeDef;
HAL_StatusTypeDef HAL_PWREx_ConfigSupply(uint32_t);
HAL_StatusTypeDef HAL_PWREx_ControlVoltageScaling(uint32_t);
HAL_StatusTypeDef HAL_RCC_OscConfig(RCC_OscInitTypeDef*);
HAL_StatusTypeDef HAL_RCC_ClockConfig(RCC_ClkInitTypeDef*,uint32_t);
extern uint32_t SystemCoreClock;
void SystemCoreClockUpdate(void);

// Timer fields/flags emulate register configuration, not silicon peripheral physics.
struct TIM_TypeDef {uint32_t CR1,SMCR,DIER,CCER,CCMR2,PSC,ARR,CCR3,CCR4,CNT,EGR,SR;};
extern TIM_TypeDef test_tim;
#define TIM4 (&test_tim)
typedef struct {TIM_TypeDef* Instance;struct {uint32_t Prescaler,CounterMode,Period,ClockDivision,AutoReloadPreload;} Init;} TIM_HandleTypeDef;
typedef struct {uint32_t OCMode,Pulse,OCPolarity,OCFastMode;} TIM_OC_InitTypeDef;
extern bool timer_clock;
struct RCC_TestType {uint32_t APB1SMENR1;};
extern RCC_TestType test_rcc;
#define RCC (&test_rcc)
#define RCC_APB1SMENR1_TIM4SMEN 4U
#define __HAL_RCC_TIM4_CLK_SLEEP_ENABLE() (RCC->APB1SMENR1|=RCC_APB1SMENR1_TIM4SMEN)
#define __HAL_RCC_TIM4_CLK_ENABLE() (timer_clock=true)
#define __HAL_RCC_TIM4_IS_CLK_ENABLED() timer_clock
#define TIM_CHANNEL_3 8U
#define TIM_CHANNEL_4 12U
#define TIM_COUNTERMODE_UP 0U
#define TIM_CLOCKDIVISION_DIV1 0U
#define TIM_AUTORELOAD_PRELOAD_DISABLE 0U
#define TIM_OCMODE_PWM2 0x70U
#define TIM_OCPOLARITY_HIGH 0U
#define TIM_OCFAST_DISABLE 0U
#define GPIO_MODE_AF_PP 2U
#define TIM_CR1_CEN 1U
#define TIM_CR1_UDIS 2U
#define TIM_CR1_OPM 8U
#define TIM_CR1_DIR 16U
#define TIM_CR1_CMS 96U
#define TIM_CR1_ARPE 128U
#define TIM_EGR_UG 1U
#define TIM_CCER_CC3E 0x100U
#define TIM_CCER_CC4E 0x1000U
#define TIM_CCMR2_CC3S 3U
#define TIM_CCMR2_CC4S 0x300U
#define TIM_CCMR2_OC3M 0x10070U
#define TIM_CCMR2_OC4M 0x1007000U
#define SET_BIT(reg,bit) ((reg)|=(bit))
#define CLEAR_BIT(reg,bit) ((reg)&=~(bit))
uint32_t HAL_RCC_GetPCLK1Freq(void);
HAL_StatusTypeDef HAL_TIM_PWM_Init(TIM_HandleTypeDef*);
HAL_StatusTypeDef HAL_TIM_PWM_ConfigChannel(TIM_HandleTypeDef*,TIM_OC_InitTypeDef*,uint32_t);
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef*,uint32_t);
HAL_StatusTypeDef HAL_TIM_PWM_Stop(TIM_HandleTypeDef*,uint32_t);
#endif
