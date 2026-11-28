#ifndef REHBER_U575_BOARD_PINS_H
#define REHBER_U575_BOARD_PINS_H
#include "stm32u5xx_hal.h"
typedef struct {GPIO_TypeDef *port; uint16_t mask; uint8_t af;} RehberPin;
static const RehberPin REHBER_CAM_D0 = {GPIOC,GPIO_PIN_6,10}; /* G7 / PC6 / DCMI_D0 */
static const RehberPin REHBER_CAM_D1 = {GPIOC,GPIO_PIN_7,10}; /* F4 / PC7 / DCMI_D1 */
static const RehberPin REHBER_CAM_D2 = {GPIOC,GPIO_PIN_8,10}; /* F2 / PC8 / DCMI_D2 */
static const RehberPin REHBER_CAM_D3 = {GPIOC,GPIO_PIN_9,4}; /* F6 / PC9 / DCMI_D3 */
static const RehberPin REHBER_CAM_D4 = {GPIOE,GPIO_PIN_4,10}; /* D14 / PE4 / DCMI_D4 */
static const RehberPin REHBER_CAM_D5 = {GPIOB,GPIO_PIN_6,10}; /* A13 / PB6 / DCMI_D5 */
static const RehberPin REHBER_CAM_D6 = {GPIOE,GPIO_PIN_5,10}; /* E13 / PE5 / DCMI_D6 */
static const RehberPin REHBER_CAM_D7 = {GPIOE,GPIO_PIN_6,10}; /* D16 / PE6 / DCMI_D7 */
static const RehberPin REHBER_CAM_PCLK = {GPIOA,GPIO_PIN_6,4}; /* F10 / PA6 / DCMI_PIXCLK */
static const RehberPin REHBER_CAM_HREF = {GPIOA,GPIO_PIN_4,10}; /* H14 / PA4 / DCMI_HSYNC */
static const RehberPin REHBER_CAM_VSYNC = {GPIOB,GPIO_PIN_7,10}; /* B12 / PB7 / DCMI_VSYNC */
static const RehberPin REHBER_CAM_XCLK = {GPIOA,GPIO_PIN_8,1}; /* F8 / PA8 / TIM1_CH1 */
static const RehberPin REHBER_HOST_TX = {GPIOA,GPIO_PIN_2,7}; /* J15 / PA2 / USART2_TX */
static const RehberPin REHBER_HOST_RX = {GPIOA,GPIO_PIN_3,7}; /* H10 / PA3 / USART2_RX */
static const RehberPin REHBER_HOST_CTS = {GPIOA,GPIO_PIN_0,7}; /* G11 / PA0 / USART2_CTS */
static const RehberPin REHBER_HOST_RTS = {GPIOA,GPIO_PIN_1,7}; /* J13 / PA1 / USART2_RTS */
static const RehberPin REHBER_I2S_BCLK = {GPIOG,GPIO_PIN_9,13}; /* C7 / PG9 / SAI2_SCK_A */
static const RehberPin REHBER_I2S_LRCLK = {GPIOG,GPIO_PIN_10,13}; /* A7 / PG10 / SAI2_FS_A */
static const RehberPin REHBER_I2S_DOUT = {GPIOG,GPIO_PIN_12,13}; /* B8 / PG12 / SAI2_SD_A */
static const RehberPin REHBER_PWR_SCL = {GPIOG,GPIO_PIN_14,4}; /* A9 / PG14 / I2C1_SCL */
static const RehberPin REHBER_PWR_SDA = {GPIOG,GPIO_PIN_13,4}; /* C9 / PG13 / I2C1_SDA */
static const RehberPin REHBER_IOX_RESET_N = {GPIOG,GPIO_PIN_11,255}; /* E9 / PG11 / GPIO */
static const RehberPin REHBER_MOTOR_L_PWM = {GPIOB,GPIO_PIN_8,2}; /* B14 / PB8 / TIM4_CH3 */
static const RehberPin REHBER_MOTOR_R_PWM = {GPIOB,GPIO_PIN_9,2}; /* A15 / PB9 / TIM4_CH4 */
static const RehberPin REHBER_BB_EN = {GPIOD,GPIO_PIN_0,255}; /* C5 / PD0 / GPIO */
static const RehberPin REHBER_CHARGE_ALLOW = {GPIOD,GPIO_PIN_1,255}; /* D6 / PD1 / GPIO */
static const RehberPin REHBER_NRF_MAIN_REQ = {GPIOD,GPIO_PIN_4,255}; /* D8 / PD4 / GPIO */
static const RehberPin REHBER_NRF_MAIN_PG = {GPIOD,GPIO_PIN_5,255}; /* B6 / PD5 / GPIO */
static const RehberPin REHBER_BUTTON_READ = {GPIOD,GPIO_PIN_14,255}; /* G1 / PD14 / GPIO */
static const RehberPin REHBER_BUTTON_STOP = {GPIOD,GPIO_PIN_15,255}; /* G3 / PD15 / GPIO */
static const RehberPin REHBER_ADC_PRE = {GPIOB,GPIO_PIN_0,255}; /* K12 / PB0 / ADC1_IN15 */
static const RehberPin REHBER_ADC_NRF_VDD = {GPIOB,GPIO_PIN_1,255}; /* J11 / PB1 / ADC1_IN16 */
static const RehberPin REHBER_ADC_SYS = {GPIOB,GPIO_PIN_2,255}; /* K10 / PB2 / ADC1_IN17 */
static const RehberPin REHBER_USB_DM = {GPIOA,GPIO_PIN_11,255}; /* E3 / PA11 / OTG_FS_DM */
static const RehberPin REHBER_USB_DP = {GPIOA,GPIO_PIN_12,255}; /* D2 / PA12 / OTG_FS_DP */
static const RehberPin REHBER_HOST_SWDIO = {GPIOA,GPIO_PIN_13,0}; /* D4 / PA13 / JTMS/SWDIO */
static const RehberPin REHBER_HOST_SWCLK = {GPIOA,GPIO_PIN_14,0}; /* C3 / PA14 / JTCK/SWCLK */
static const RehberPin REHBER_MCU_BOOT0 = {GPIOH,GPIO_PIN_3,255}; /* C13 / PH3 / GPIO */
static const RehberPin REHBER_USB_VBUS_N = {GPIOA,GPIO_PIN_9,255}; /* E11 / PA9 / active-low GPIO detector */
/* MCU_EN is hardware NRST G17, never a writable GPIO. */
static const RehberPin REHBER_LID_PWM = {GPIOB,GPIO_PIN_4,2}; /* C11 / TIM3_CH1 */
static const RehberPin REHBER_LID_REG = {GPIOB,GPIO_PIN_3,255}; /* D10 */
static const RehberPin REHBER_LID_RUN = {GPIOB,GPIO_PIN_5,255}; /* D12 */
static const RehberPin REHBER_LID_ARM = {GPIOC,GPIO_PIN_10,255}; /* E7 */
static const RehberPin REHBER_LID_WDI = {GPIOC,GPIO_PIN_11,255}; /* A3 */
static const RehberPin REHBER_LID_HEALTH = {GPIOC,GPIO_PIN_12,255}; /* B4 */
static const RehberPin REHBER_LID_Q = {GPIOD,GPIO_PIN_2,255}; /* A5 */
static const RehberPin REHBER_LID_EDGE = {GPIOC,GPIO_PIN_3,255}; /* G13 */
static const RehberPin REHBER_LID_CURRENT = {GPIOC,GPIO_PIN_0,255}; /* F14 / ADC1_IN1 */
static const RehberPin REHBER_LID_REG_SENSE = {GPIOC,GPIO_PIN_1,255}; /* G15 / ADC1_IN2 */
static const RehberPin REHBER_LID_POST_SENSE = {GPIOC,GPIO_PIN_2,255}; /* F12 / ADC1_IN3 */
static const RehberPin REHBER_LID_ADC_EN = {GPIOC,GPIO_PIN_5,255}; /* G9 */
static const RehberPin REHBER_VITALS_LED_EN = {GPIOE,GPIO_PIN_3,255}; /* C15 / PE3 / VITALS_LED_EN_3V3 */
static const RehberPin REHBER_VITALS_RESET_RELEASE = {GPIOE,GPIO_PIN_7,255}; /* H8 / PE7 / VITALS_RESET_RELEASE_3V3 */
static const RehberPin REHBER_VITALS_MFIO = {GPIOE,GPIO_PIN_8,255}; /* J9 / PE8 / VITALS_MFIO_3V3 */
static const RehberPin REHBER_VITALS_IO_EN = {GPIOE,GPIO_PIN_9,255}; /* K8 / PE9 / VITALS_IO_ENABLE_3V3 */
static const RehberPin REHBER_VITALS_LOGIC_EN = {GPIOE,GPIO_PIN_10,255}; /* J7 / PE10 / VITALS_LOGIC_EN_3V3 */
static const RehberPin REHBER_VITALS_LOGIC_SENSE = {GPIOA,GPIO_PIN_5,255}; /* H12 / PA5 / ADC1_IN10 */
static const RehberPin REHBER_VITALS_LED_SENSE = {GPIOA,GPIO_PIN_7,255}; /* K14 / PA7 / ADC1_IN12 */
#endif
