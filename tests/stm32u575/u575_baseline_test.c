#include "stm32u5xx_hal.h"
#include <stdbool.h>
#include <assert.h>
#include <string.h>
#include <stdio.h>
bool Rehber_BoardStartupOff(void);bool Rehber_Clock160MHz(void);
GPIO_TypeDef test_ports[8];uint32_t SystemCoreClock;
static unsigned calls,fail,read_count,read_fail,clocked,outputs,analogs,inputs;
static uint32_t written[8],configured[8];
static bool bad_hz;
void test_gpio_clock(unsigned p){clocked|=1U<<p;}
void HAL_GPIO_WritePin(GPIO_TypeDef*p,uint16_t mask,GPIO_PinState level){assert(level==GPIO_PIN_RESET);assert(clocked&(1U<<p->id));written[p->id]|=mask;p->odr&=~mask;}
void HAL_GPIO_Init(GPIO_TypeDef*p,GPIO_InitTypeDef*c){
 assert(clocked&(1U<<p->id));assert(c->Pull==GPIO_NOPULL);assert(c->Alternate==0);
 configured[p->id]|=c->Pin;
 if(c->Mode==GPIO_MODE_OUTPUT_PP){assert((written[p->id]&c->Pin)==c->Pin);assert(!(p->odr&c->Pin));++outputs;}
 else if(c->Mode==GPIO_MODE_ANALOG)++analogs;else {assert(c->Mode==GPIO_MODE_INPUT);++inputs;}
}
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef*p,uint16_t mask){assert(configured[p->id]&mask);++read_count;return read_fail==read_count?GPIO_PIN_SET:GPIO_PIN_RESET;}
static HAL_StatusTypeDef stage(void){return ++calls==fail?HAL_ERROR:HAL_OK;}
HAL_StatusTypeDef HAL_PWREx_ConfigSupply(uint32_t s){assert(calls==0&&s==PWR_LDO_SUPPLY);return stage();}
HAL_StatusTypeDef HAL_PWREx_ControlVoltageScaling(uint32_t s){assert(calls==1&&s==PWR_REGULATOR_VOLTAGE_SCALE1);return stage();}
HAL_StatusTypeDef HAL_RCC_OscConfig(RCC_OscInitTypeDef*o){
 assert(calls==2&&o->OscillatorType==RCC_OSCILLATORTYPE_MSI&&o->MSIState==RCC_MSI_ON&&o->MSIClockRange==RCC_MSIRANGE_4);
 assert(o->PLL.PLLSource==RCC_PLLSOURCE_MSI&&o->PLL.PLLState==RCC_PLL_ON&&o->PLL.PLLMBOOST==RCC_PLLMBOOST_DIV1);
 assert(4000000U/o->PLL.PLLM*o->PLL.PLLN/o->PLL.PLLR==160000000U);
 assert(o->PLL.PLLFRACN==0&&o->PLL.PLLP==2&&o->PLL.PLLQ==2&&o->PLL.PLLRGE==RCC_PLLVCIRANGE_0);return stage();
}
HAL_StatusTypeDef HAL_RCC_ClockConfig(RCC_ClkInitTypeDef*c,uint32_t latency){
 assert(calls==3&&latency==FLASH_LATENCY_4&&c->SYSCLKSource==RCC_SYSCLKSOURCE_PLLCLK);
 assert(c->ClockType==31&&c->AHBCLKDivider==1&&c->APB1CLKDivider==1&&c->APB2CLKDivider==1&&c->APB3CLKDivider==1);return stage();
}
void SystemCoreClockUpdate(void){assert(calls==4);SystemCoreClock=bad_hz?4000000U:160000000U;}
int main(void){
 for(unsigned f=0;f<=4;++f){calls=0;fail=f;SystemCoreClock=0;bad_hz=false;bool ok=Rehber_Clock160MHz();assert(ok==(f==0));assert(calls==(f?f:4));}
 calls=0;fail=0;SystemCoreClock=0;bad_hz=true;assert(!Rehber_Clock160MHz());
 for(unsigned f=0;f<=12;++f){
  memset(test_ports,0,sizeof(test_ports));memset(written,0,sizeof(written));memset(configured,0,sizeof(configured));
  for(unsigned i=0;i<8;++i){test_ports[i].id=i;test_ports[i].odr=0xFFFF;}
  clocked=outputs=analogs=inputs=read_count=0;read_fail=f;
  bool ok=Rehber_BoardStartupOff();assert(ok==(f==0));assert(outputs==(f?f:12));
  assert(clocked==0x5FU); /* A/B/C/D/E/G, no F/H initialization. */
  assert(!(configured[0]&((1U<<13)|(1U<<14))));assert(configured[7]==0); /* SWD and BOOT0 untouched. */
  if(!f){assert(analogs==18&&inputs==5);assert((written[6]&(1U<<11))&&!(test_ports[6].odr&(1U<<11)));}
  else assert(analogs==0&&inputs==0);
 }
 puts("PASS:6 clock/fault cases,13 startup/readback cases;real application source with mocked HAL;no physical claim.");
}
