#ifndef REHBER_U575_HAL_TEST_H
#define REHBER_U575_HAL_TEST_H
#include <stdint.h>
typedef struct {unsigned id;uint32_t odr;} GPIO_TypeDef;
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
#endif
