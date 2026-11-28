#ifndef REHBER_U575_TRANSPORT_HAL_TEST_H
#define REHBER_U575_TRANSPORT_HAL_TEST_H
#include <stdint.h>
typedef struct {unsigned id;uint32_t odr,IDR,MODER,OTYPER,PUPDR,ODR,AFR[2];} GPIO_TypeDef;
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
#define RCC_HCLK_DIV1 0U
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

#define GPIO_MODE_AF_OD 4U
#define GPIO_MODE_AF_PP 2U
struct USART_TypeDef {uint32_t ISR,RQR,ICR,TDR,RDR;};
extern USART_TypeDef test_usart;
#define USART2 (&test_usart)
#define I2C1 ((void*)1)
struct ADC_TypeDef {uint32_t CR=0;};
inline ADC_TypeDef input_test_adc{};
#define ADC1 (&input_test_adc)
typedef struct {uint32_t PeriphClockSelection,I2c1ClockSelection,Usart2ClockSelection,AdcDacClockSelection;} RCC_PeriphCLKInitTypeDef;
typedef struct {void* Instance;struct {uint32_t Timing,AddressingMode,DualAddressMode,OwnAddress2Masks,GeneralCallMode,NoStretchMode;} Init;} I2C_HandleTypeDef;
typedef struct {ADC_TypeDef* Instance;struct {uint32_t ClockPrescaler,Resolution,ScanConvMode,EOCSelection,NbrOfConversion,ExternalTrigConv,ExternalTrigConvEdge,ConversionDataManagement,Overrun;} Init;} ADC_HandleTypeDef;
typedef struct {USART_TypeDef* Instance;struct {uint32_t BaudRate,WordLength,StopBits,Parity,Mode,HwFlowCtl,OverSampling,OneBitSampling,ClockPrescaler;} Init;} UART_HandleTypeDef;
typedef struct {uint32_t Channel,Rank,SamplingTime,SingleDiff,OffsetNumber;} ADC_ChannelConfTypeDef;
void test_peripheral_clock(unsigned,bool);
#define __HAL_RCC_I2C1_CLK_ENABLE() test_peripheral_clock(0,true)
#define __HAL_RCC_ADC12_CLK_ENABLE() test_peripheral_clock(1,true)
#define __HAL_RCC_USART2_CLK_ENABLE() test_peripheral_clock(2,true)
#define __HAL_RCC_USART2_CLK_DISABLE() test_peripheral_clock(2,false)
uint32_t HAL_GetTick(void);
HAL_StatusTypeDef HAL_RCCEx_PeriphCLKConfig(RCC_PeriphCLKInitTypeDef*);
HAL_StatusTypeDef HAL_I2C_Init(I2C_HandleTypeDef*);
HAL_StatusTypeDef HAL_I2CEx_ConfigAnalogFilter(I2C_HandleTypeDef*,uint32_t);
HAL_StatusTypeDef HAL_I2CEx_ConfigDigitalFilter(I2C_HandleTypeDef*,uint32_t);
HAL_StatusTypeDef HAL_I2C_Mem_Write(I2C_HandleTypeDef*,uint16_t,uint16_t,uint16_t,uint8_t*,uint16_t,uint32_t);
HAL_StatusTypeDef HAL_I2C_Mem_Read(I2C_HandleTypeDef*,uint16_t,uint16_t,uint16_t,uint8_t*,uint16_t,uint32_t);
HAL_StatusTypeDef HAL_ADC_Init(ADC_HandleTypeDef*);
HAL_StatusTypeDef HAL_ADCEx_Calibration_Start(ADC_HandleTypeDef*,uint32_t,uint32_t);
HAL_StatusTypeDef HAL_ADC_ConfigChannel(ADC_HandleTypeDef*,ADC_ChannelConfTypeDef*);
HAL_StatusTypeDef HAL_ADC_Start(ADC_HandleTypeDef*);
HAL_StatusTypeDef HAL_ADC_PollForConversion(ADC_HandleTypeDef*,uint32_t);
uint32_t HAL_ADC_GetValue(ADC_HandleTypeDef*);
HAL_StatusTypeDef HAL_ADC_Stop(ADC_HandleTypeDef*);
HAL_StatusTypeDef HAL_UART_Init(UART_HandleTypeDef*);
HAL_StatusTypeDef HAL_UART_DeInit(UART_HandleTypeDef*);
HAL_StatusTypeDef HAL_UARTEx_SetTxFifoThreshold(UART_HandleTypeDef*,uint32_t);
HAL_StatusTypeDef HAL_UARTEx_SetRxFifoThreshold(UART_HandleTypeDef*,uint32_t);
HAL_StatusTypeDef HAL_UARTEx_EnableFifoMode(UART_HandleTypeDef*);

// Semantic tokens only; native ARM build independently uses official ST numeric definitions.
#define RCC_PERIPHCLK_I2C1 1U
#define RCC_PERIPHCLK_USART2 2U
#define RCC_PERIPHCLK_ADCDAC 4U
#define RCC_I2C1CLKSOURCE_PCLK1 13U
#define RCC_USART2CLKSOURCE_PCLK1 14U
#define RCC_ADCDACCLKSOURCE_SYSCLK 15U
#define I2C_ADDRESSINGMODE_7BIT 16U
#define I2C_DUALADDRESS_DISABLE 17U
#define I2C_OA2_NOMASK 18U
#define I2C_GENERALCALL_DISABLE 19U
#define I2C_NOSTRETCH_DISABLE 20U
#define I2C_ANALOGFILTER_ENABLE 21U
#define I2C_MEMADD_SIZE_8BIT 22U
#define ADC_CLOCK_ASYNC_DIV8 23U
#define ADC_RESOLUTION_14B 24U
#define ADC_SCAN_DISABLE 25U
#define ADC_EOC_SINGLE_CONV 26U
#define ADC_SOFTWARE_START 27U
#define ADC_EXTERNALTRIGCONVEDGE_NONE 28U
#define ADC_CONVERSIONDATA_DR 29U
#define ADC_OVR_DATA_PRESERVED 30U
#define ADC_CALIB_OFFSET_LINEARITY 31U
#define ADC_SINGLE_ENDED 32U
#define ADC_REGULAR_RANK_1 33U
#define ADC_SAMPLETIME_814CYCLES 34U
#define ADC_OFFSET_NONE 35U
#define ADC_CHANNEL_15 36U
#define ADC_CHANNEL_16 37U
#define ADC_CHANNEL_17 38U
#define ADC_CHANNEL_VREFINT 39U
#define UART_WORDLENGTH_8B 40U
#define UART_STOPBITS_1 41U
#define UART_PARITY_NONE 42U
#define UART_MODE_TX_RX 43U
#define UART_HWCONTROL_RTS_CTS 44U
#define UART_OVERSAMPLING_16 45U
#define UART_ONE_BIT_SAMPLE_DISABLE 46U
#define UART_PRESCALER_DIV1 47U
#define UART_TXFIFO_THRESHOLD_1_4 48U
#define UART_RXFIFO_THRESHOLD_1_4 49U
#define USART_ISR_ORE 4096U
#define USART_ISR_NE 8192U
#define USART_ISR_FE 16384U
#define USART_ISR_PE 32768U
#define USART_RQR_RXFRQ 65536U
#define USART_ICR_ORECF 131072U
#define USART_ICR_NECF 262144U
#define USART_ICR_FECF 524288U
#define USART_ICR_PECF 1048576U
#define USART_ISR_RXNE_RXFNE 2097152U
#define USART_ISR_TXE_TXFNF 4194304U

// Timer/register effects are simulated; native ARM compile uses actual SDK types.
typedef struct {uint32_t CR1,CCER,BDTR,CCMR1,PSC,ARR,CCR1,CNT,EGR;} TIM_TypeDef;
extern TIM_TypeDef test_tim1;
#define TIM1 (&test_tim1)
struct RCC_ControlTest {uint32_t CFGR2,APB2ENR,APB1ENR1;};
extern RCC_ControlTest test_rcc;
#define RCC (&test_rcc)
typedef struct {TIM_TypeDef* Instance;struct {uint32_t Prescaler,CounterMode,Period,ClockDivision,RepetitionCounter,AutoReloadPreload;} Init;} TIM_HandleTypeDef;
typedef struct {uint32_t OCMode,Pulse,OCPolarity,OCNPolarity,OCFastMode,OCIdleState,OCNIdleState;} TIM_OC_InitTypeDef;
#define RCC_CFGR2_PPRE2 0x700U
#define RCC_APB2ENR_TIM1EN 0x800U
#define TIM_COUNTERMODE_UP 0x0U
#define TIM_CLOCKDIVISION_DIV1 0x0U
#define TIM_AUTORELOAD_PRELOAD_DISABLE 0x0U
#define TIM_OCMODE_PWM1 0x60U
#define TIM_CHANNEL_1 0x0U
#define TIM_OCPOLARITY_HIGH 0x0U
#define TIM_OCNPOLARITY_HIGH 0x0U
#define TIM_OCFAST_DISABLE 0x0U
#define TIM_OCIDLESTATE_RESET 0x0U
#define TIM_OCNIDLESTATE_RESET 0x0U
#define TIM_CR1_CEN 0x1U
#define TIM_CCER_CC1E 0x1U
#define TIM_CCER_CC1P 0x2U
#define TIM_CCER_CC1NP 0x8U
#define TIM_BDTR_MOE 0x8000U
#define TIM_CCMR1_OC1M 0x10070U
#define TIM_CCMR1_CC1S 0x3U
#define TIM_EGR_UG 0x1U
#define GPIO_SPEED_FREQ_HIGH 0x2U
#define I2C_MEMADD_SIZE_16BIT 0x2U
#define I2C_FLAG_BUSY 0x8000U
#define HAL_I2C_STATE_READY 0x20U
void test_tim_reset(void);
#define __HAL_RCC_TIM1_CLK_ENABLE() (RCC->APB2ENR|=RCC_APB2ENR_TIM1EN)
#define __HAL_RCC_TIM1_CLK_DISABLE() (RCC->APB2ENR&=~RCC_APB2ENR_TIM1EN)
#define __HAL_RCC_TIM1_FORCE_RESET() test_tim_reset()
#define __HAL_RCC_TIM1_RELEASE_RESET() ((void)0)
uint32_t __get_IPSR(void);
#define __DSB() ((void)0)
#define __ISB() ((void)0)
uint32_t HAL_RCC_GetPCLK2Freq(void);
HAL_StatusTypeDef HAL_TIM_PWM_Init(TIM_HandleTypeDef*);
HAL_StatusTypeDef HAL_TIM_PWM_ConfigChannel(TIM_HandleTypeDef*,TIM_OC_InitTypeDef*,uint32_t);
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef*,uint32_t);
HAL_StatusTypeDef HAL_TIM_PWM_Stop(TIM_HandleTypeDef*,uint32_t);
HAL_StatusTypeDef HAL_TIM_PWM_DeInit(TIM_HandleTypeDef*);
uint32_t HAL_I2C_GetState(I2C_HandleTypeDef*);
bool test_i2c_busy(void);
#define __HAL_I2C_GET_FLAG(h,f) test_i2c_busy()

extern TIM_TypeDef test_tim3;
#define TIM3 (&test_tim3)
#define RCC_CFGR2_PPRE1 0x70U
#define RCC_APB1ENR1_TIM3EN 0x2U
#define TIM_CR1_ARPE 0x80U
#define TIM_CCMR1_OC1PE 0x8U
#define TIM_AUTORELOAD_PRELOAD_ENABLE TIM_CR1_ARPE
#define __HAL_RCC_TIM3_CLK_ENABLE() (RCC->APB1ENR1|=RCC_APB1ENR1_TIM3EN)
#define __HAL_RCC_TIM3_CLK_DISABLE() (RCC->APB1ENR1&=~RCC_APB1ENR1_TIM3EN)
#define __HAL_RCC_TIM3_FORCE_RESET() test_tim3_reset()
#define __HAL_RCC_TIM3_RELEASE_RESET() ((void)0)
void test_tim3_reset(void);
uint32_t HAL_RCC_GetPCLK1Freq(void);
#define ADC_CHANNEL_1 101U
#define ADC_CHANNEL_2 102U
#define ADC_CHANNEL_3 103U
#endif

#define ADC_CR_ADSTART 1U
#define ADC_CR_JADSTART 2U
#define ADC_CHANNEL_10 110U
#define ADC_CHANNEL_12 112U
#define ADC_CHANNEL_13 113U
#define ADC_STATE_STUB_ONLY 1
#define HAL_ADC_STATE_REG_BUSY 1U
#define HAL_ADC_STATE_INJ_BUSY 2U
#define HAL_ADC_STATE_ERROR_INTERNAL 4U
#define HAL_ADC_STATE_ERROR_CONFIG 8U
#define HAL_ADC_STATE_ERROR_DMA 16U
#define __HAL_RCC_ADC12_IS_CLK_ENABLED() true
uint32_t HAL_ADC_GetState(ADC_HandleTypeDef*);

uint32_t __get_PRIMASK();
uint32_t __get_BASEPRI();
uint32_t __get_FAULTMASK();

#define ADC_CHANNEL_9 109U
#define ADC_CHANNEL_11 111U
