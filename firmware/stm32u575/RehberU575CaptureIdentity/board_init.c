#include "BoardPins.h"
#include "BridgeHardware.h"
#include "VitalsHardware.h"
#include "BoardStartup.h"
#include <stdbool.h>
/* Only startup-off initialization; not a live-session emergency shutdown.
 * Keep SWD/BOOT0/NRST untouched. No alternate function is selected here.
 */
static bool boardStartupCompleted=false;
bool Rehber_BoardStartupReady(void){return __get_IPSR()==0&&boardStartupCompleted&&Rehber_VitalsStartupReady()&&Rehber_HealthAdcPinsReady();}
bool Rehber_BoardStartupOff(void) {
 if(__get_IPSR()!=0||boardStartupCompleted)return false;
 __HAL_RCC_GPIOA_CLK_ENABLE();__HAL_RCC_GPIOB_CLK_ENABLE();__HAL_RCC_GPIOC_CLK_ENABLE();
 __HAL_RCC_GPIOD_CLK_ENABLE();__HAL_RCC_GPIOE_CLK_ENABLE();__HAL_RCC_GPIOG_CLK_ENABLE();
 const RehberPin outputs[]={REHBER_IOX_RESET_N,REHBER_NRF_MAIN_REQ,REHBER_BB_EN,REHBER_CHARGE_ALLOW,
 REHBER_MOTOR_L_PWM,REHBER_MOTOR_R_PWM,REHBER_HOST_TX,REHBER_HOST_RTS,
 REHBER_LID_PWM,REHBER_LID_REG,REHBER_LID_RUN,REHBER_LID_ARM,REHBER_LID_WDI,REHBER_LID_ADC_EN,
 REHBER_CAM_XCLK,REHBER_I2S_BCLK,REHBER_I2S_LRCLK,REHBER_I2S_DOUT};
 GPIO_InitTypeDef cfg={0};cfg.Mode=GPIO_MODE_OUTPUT_PP;cfg.Pull=GPIO_NOPULL;cfg.Speed=GPIO_SPEED_FREQ_LOW;
 for(unsigned i=0;i<sizeof(outputs)/sizeof(outputs[0]);++i){
  HAL_GPIO_WritePin(outputs[i].port,outputs[i].mask,GPIO_PIN_RESET);
  cfg.Pin=outputs[i].mask;HAL_GPIO_Init(outputs[i].port,&cfg);
  if(HAL_GPIO_ReadPin(outputs[i].port,outputs[i].mask)!=GPIO_PIN_RESET)return false;
 }
 const RehberPin analog[]={REHBER_CAM_D0,REHBER_CAM_D1,REHBER_CAM_D2,REHBER_CAM_D3,REHBER_CAM_D4,REHBER_CAM_D5,REHBER_CAM_D6,REHBER_CAM_D7,
 REHBER_CAM_PCLK,REHBER_CAM_HREF,REHBER_CAM_VSYNC,REHBER_ADC_PRE,REHBER_ADC_NRF_VDD,REHBER_ADC_SYS,REHBER_USB_DM,REHBER_USB_DP,
 REHBER_PWR_SCL,REHBER_PWR_SDA,REHBER_LID_CURRENT,REHBER_LID_REG_SENSE,REHBER_LID_POST_SENSE,REHBER_VITALS_LOGIC_SENSE,REHBER_VITALS_LED_SENSE};
 cfg.Mode=GPIO_MODE_ANALOG;
 for(unsigned i=0;i<sizeof(analog)/sizeof(analog[0]);++i){cfg.Pin=analog[i].mask;HAL_GPIO_Init(analog[i].port,&cfg);}
 const RehberPin inputs[]={REHBER_HOST_RX,REHBER_HOST_CTS,REHBER_NRF_MAIN_PG,REHBER_BUTTON_READ,REHBER_BUTTON_STOP,REHBER_USB_VBUS_N,REHBER_LID_HEALTH,REHBER_LID_Q,REHBER_LID_EDGE};
 cfg.Mode=GPIO_MODE_INPUT;
 for(unsigned i=0;i<sizeof(inputs)/sizeof(inputs[0]);++i){cfg.Pin=inputs[i].mask;HAL_GPIO_Init(inputs[i].port,&cfg);}
 boardStartupCompleted=Rehber_BridgePinsBegin()&&Rehber_VitalsPinsBegin()&&Rehber_HealthAdcPinsReady();
 return boardStartupCompleted;
}
