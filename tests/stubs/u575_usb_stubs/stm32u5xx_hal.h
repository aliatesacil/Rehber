#pragma once
#include <stdint.h>
#include <string.h>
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
#define GPIO_NOPULL 0U
#define HAL_OK 0
#define HAL_ERROR 1
typedef int HAL_StatusTypeDef;
typedef struct {uint32_t PLLState;} RCC_PLLInitTypeDef;
typedef struct {uint32_t OscillatorType,HSI48State;RCC_PLLInitTypeDef PLL;} RCC_OscInitTypeDef;
typedef struct {uint64_t PeriphClockSelection;uint32_t IclkClockSelection;} RCC_PeriphCLKInitTypeDef;
typedef struct {uint32_t Prescaler,Source,Polarity,ReloadValue,ErrorLimitValue,HSI48CalibrationValue;} RCC_CRSInitTypeDef;
typedef struct {uint32_t placeholder;} USB_OTG_GlobalTypeDef;
typedef struct {uint32_t placeholder[13],DIEPEMPMSK;} USB_OTG_DeviceTypeDef;
typedef struct {uint32_t DIEPCTL,reserved,DIEPINT;} USB_OTG_INEndpointTypeDef;
typedef struct {USB_OTG_GlobalTypeDef* Instance;struct {uint32_t xfer_len,xfer_count;} IN_ep[6];} PCD_HandleTypeDef;
#define USB_OTG_DEVICE_BASE 0x800U
#define USB_OTG_IN_ENDPOINT_BASE 0x900U
#define USB_OTG_EP_REG_SIZE 0x20U
#define USB_OTG_DIEPINT_XFRC 1U
#define USB_OTG_DIEPINT_EPDISD 2U
#define USBx_DEVICE ((USB_OTG_DeviceTypeDef*)(USBx_BASE+USB_OTG_DEVICE_BASE))
#define USBx_INEP(i) ((USB_OTG_INEndpointTypeDef*)(USBx_BASE+USB_OTG_IN_ENDPOINT_BASE+(i)*USB_OTG_EP_REG_SIZE))
HAL_StatusTypeDef HAL_PCD_EP_Abort(PCD_HandleTypeDef*,uint8_t);
HAL_StatusTypeDef USB_FlushTxFifo(USB_OTG_GlobalTypeDef*,uint32_t);
#define RCC_OSCILLATORTYPE_HSI48 32U
#define RCC_HSI48_ON 4096U
#define RCC_HSI48_OFF 0U
#define RCC_PLL_NONE 0U
#define RCC_PERIPHCLK_CLK48 0x00100000U
#define RCC_CLK48CLKSOURCE_HSI48 0U
#define RCC_CRS_SYNC_DIV1 0U
#define RCC_CRS_SYNC_SOURCE_USB 0x20000000U
#define RCC_CRS_SYNC_POLARITY_RISING 0U
#define __HAL_RCC_CRS_RELOADVALUE_CALCULATE(f,s) (((f)/(s))-1U)
#define OTG_FS_IRQn 73
void usb_test_crs(bool);
#define __HAL_RCC_CRS_CLK_ENABLE() usb_test_crs(true)
#define __HAL_RCC_CRS_CLK_DISABLE() usb_test_crs(false)
uint32_t __get_PRIMASK();void __disable_irq();void __set_PRIMASK(uint32_t);void __DMB();
void HAL_NVIC_DisableIRQ(int);void HAL_NVIC_EnableIRQ(int);void HAL_NVIC_ClearPendingIRQ(int);
void HAL_GPIO_Init(GPIO_TypeDef*,GPIO_InitTypeDef*);
HAL_StatusTypeDef HAL_RCC_OscConfig(RCC_OscInitTypeDef*);
HAL_StatusTypeDef HAL_RCCEx_PeriphCLKConfig(RCC_PeriphCLKInitTypeDef*);
void HAL_RCCEx_CRSConfig(RCC_CRSInitTypeDef*);
void HAL_PWREx_DisableVddUSB();
HAL_StatusTypeDef HAL_PCD_DeInit(PCD_HandleTypeDef*);void HAL_PCD_IRQHandler(PCD_HandleTypeDef*);
#define __PACKED __attribute__((packed))
#define __IO volatile
#define __STATIC_INLINE static inline
