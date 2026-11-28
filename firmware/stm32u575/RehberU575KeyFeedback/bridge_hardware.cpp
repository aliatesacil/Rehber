#include "BoardPins.h"
#include "BoardStartup.h"
#include "BridgeHardware.h"
#include "SerialCameraUart.h"
static bool bridgePins=false;
static uint32_t mode(GPIO_TypeDef* p,unsigned bit){return (p->MODER>>(2*bit))&3;}
extern "C" bool Rehber_BridgePinsBegin(){
 if(__get_IPSR()!=0||bridgePins)return false;
 GPIO_InitTypeDef c={};c.Pull=GPIO_NOPULL;c.Speed=GPIO_SPEED_FREQ_LOW;c.Pin=GPIO_PIN_6|GPIO_PIN_7;c.Mode=GPIO_MODE_OUTPUT_PP;
 HAL_GPIO_WritePin(GPIOC,c.Pin,GPIO_PIN_RESET);HAL_GPIO_Init(GPIOC,&c);c.Pin=GPIO_PIN_8|GPIO_PIN_9;c.Mode=GPIO_MODE_INPUT;HAL_GPIO_Init(GPIOC,&c);
 c.Pin=GPIO_PIN_4|GPIO_PIN_6;c.Mode=GPIO_MODE_ANALOG;HAL_GPIO_Init(GPIOA,&c);
 bridgePins=mode(GPIOC,6)==1&&mode(GPIOC,7)==1&&mode(GPIOC,8)==0&&mode(GPIOC,9)==0&&mode(GPIOA,4)==3&&mode(GPIOA,6)==3&&!(GPIOC->IDR&(GPIO_PIN_6|GPIO_PIN_7));return bridgePins;
}
extern "C" bool Rehber_BridgePinsReady(){return __get_IPSR()==0&&bridgePins&&Rehber_BoardStartupReady()&&mode(GPIOC,6)==1&&mode(GPIOC,7)==1&&mode(GPIOC,8)==0&&mode(GPIOC,9)==0&&mode(GPIOA,4)==3&&mode(GPIOA,6)==3;}
extern "C" bool Rehber_BridgeReadPins(BridgePins* out){
 if(!out)return false;
 *out={};if(!Rehber_BridgePinsReady())return false;
 uint32_t p=GPIOC->IDR;out->at=HAL_GetTick();out->powerHigh=p&GPIO_PIN_6;out->requestHigh=p&GPIO_PIN_7;out->faultN=p&GPIO_PIN_8;out->ready=p&GPIO_PIN_9;out->uartQuiet=Rehber_SerialUartQuiet();return true;
}
extern "C" bool Rehber_BridgeOutput(unsigned output,bool high){
 if(__get_IPSR()!=0||!bridgePins||output>1)return false;
 if(high&&(!Rehber_BridgePinsReady()||!Rehber_BridgeCommandAuthorized()))return false;
 uint16_t pin=output?GPIO_PIN_7:GPIO_PIN_6;HAL_GPIO_WritePin(GPIOC,pin,high?GPIO_PIN_SET:GPIO_PIN_RESET);
 if(!high){GPIO_InitTypeDef c={};c.Pin=pin;c.Mode=GPIO_MODE_OUTPUT_PP;c.Pull=GPIO_NOPULL;c.Speed=GPIO_SPEED_FREQ_LOW;HAL_GPIO_Init(GPIOC,&c);}
 return (HAL_GPIO_ReadPin(GPIOC,pin)==GPIO_PIN_SET)==high; // actual pad IDR readback, not ODR
}
