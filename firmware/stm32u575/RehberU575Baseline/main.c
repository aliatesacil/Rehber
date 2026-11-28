#include "stm32u5xx_hal.h"
#include <stdbool.h>
bool Rehber_BoardStartupOff(void);bool Rehber_Clock160MHz(void);
/* Debugger-visible status; this image does not perform OCR, route or networking. */
volatile struct {uint32_t signature,phase,error,clock_hz,ticks;} rehber_baseline_status;
void SysTick_Handler(void){HAL_IncTick();++rehber_baseline_status.ticks;}
static void latched_fault(uint32_t code){rehber_baseline_status.error=code;rehber_baseline_status.phase=0xFFFFFFFFU;__disable_irq();for(;;)__WFI();}
int main(void){
 rehber_baseline_status.signature=0x52553537U;rehber_baseline_status.phase=1;
 if(HAL_Init()!=HAL_OK)latched_fault(1);
 if(!Rehber_BoardStartupOff())latched_fault(2);
 rehber_baseline_status.phase=2;
 if(!Rehber_Clock160MHz())latched_fault(3);
 rehber_baseline_status.clock_hz=SystemCoreClock;rehber_baseline_status.phase=3;
 /* CPU wait-for-interrupt between1ms ticks. Not STOP mode or measured low power. */
 for(;;)__WFI();
}

/* C-only baseline has no constructors; ST startup calls newlib init arrays. */
void _init(void){}
void _fini(void){}
