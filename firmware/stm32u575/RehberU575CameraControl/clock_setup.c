#include "stm32u5xx_hal.h"
#include <stdbool.h>
/* No external crystal. MSI4MHz -> PLL160MHz, VOS1, internal LDO.
 * Parameters follow ST's U575 GPIO example; supply changed to this board's LDO.
 * No USB/camera/audio peripheral clock is enabled by this baseline.
 */
bool Rehber_Clock160MHz(void) {
  RCC_OscInitTypeDef osc={0};RCC_ClkInitTypeDef clock={0};
  if(HAL_PWREx_ConfigSupply(PWR_LDO_SUPPLY)!=HAL_OK)return false;
  if(HAL_PWREx_ControlVoltageScaling(PWR_REGULATOR_VOLTAGE_SCALE1)!=HAL_OK)return false;
  osc.OscillatorType=RCC_OSCILLATORTYPE_MSI;
  osc.MSIState=RCC_MSI_ON;osc.MSICalibrationValue=RCC_MSICALIBRATION_DEFAULT;
  osc.MSIClockRange=RCC_MSIRANGE_4;
  osc.PLL.PLLState=RCC_PLL_ON;osc.PLL.PLLSource=RCC_PLLSOURCE_MSI;
  osc.PLL.PLLMBOOST=RCC_PLLMBOOST_DIV1;osc.PLL.PLLM=1;osc.PLL.PLLN=80;
  osc.PLL.PLLP=2;osc.PLL.PLLQ=2;osc.PLL.PLLR=2;
  osc.PLL.PLLRGE=RCC_PLLVCIRANGE_0;osc.PLL.PLLFRACN=0;
  if(HAL_RCC_OscConfig(&osc)!=HAL_OK)return false;
  clock.ClockType=RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK|RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2|RCC_CLOCKTYPE_PCLK3;
  clock.SYSCLKSource=RCC_SYSCLKSOURCE_PLLCLK;clock.AHBCLKDivider=RCC_SYSCLK_DIV1;
  clock.APB1CLKDivider=RCC_HCLK_DIV1;clock.APB2CLKDivider=RCC_HCLK_DIV1;clock.APB3CLKDivider=RCC_HCLK_DIV1;
  if(HAL_RCC_ClockConfig(&clock,FLASH_LATENCY_4)!=HAL_OK)return false;
  SystemCoreClockUpdate();return SystemCoreClock==160000000U;
}
