#include "BoardPins.h"
#include "SerialCameraUart.h"
#include "SerialTxStage.h"
using namespace rehber::camera;
static_assert(USART1_IRQn==61&&GPIO_AF7_USART1==7,"UART1 SDK mapping");
static_assert(SRAM3_BASE==0x20040000UL&&SRAM3_SIZE==512*1024UL,"SRAM3 map");
extern "C" {alignas(32) uint8_t rehber_camera_image[imageLimit] __attribute__((section(".camera_dma"),used));}
static HostFrameStore store(rehber_camera_image,sizeof(rehber_camera_image));
static Receiver<HostFrameStore> receiver(store);
static CameraIngress<> ingress;static CameraTxQueue<> tx;static SerialTxStage stage;
static SerialCameraCallbacks callbacks;static bool initialized=false,clocked=false,closing=false;
static std::atomic<uint32_t> active{0};static uint32_t lastPoll=0;
static bool foreground(){return __get_IPSR()==0;}
struct Endpoint {
 bool control(const uint8_t* b,size_t n,uint32_t now){return callbacks.control&&callbacks.control(callbacks.context,b,n,now);}
 bool image(const uint8_t* b,size_t n,uint32_t now){return callbacks.image&&callbacks.image(callbacks.context,b,n,now);}
 void transportFault(){receiver.transportFault();if(callbacks.fault)callbacks.fault(callbacks.context);}
};
static Endpoint endpoint;static CameraDispatcher<Endpoint> parser(endpoint);
__attribute__((section(".text.Rehber_SerialStoreAccess"))) HostFrameStore& Rehber_SerialImageStore(){return store;}
__attribute__((section(".text.Rehber_SerialReceiverAccess"))) Receiver<HostFrameStore>& Rehber_SerialImageReceiver(){return receiver;}
static bool pinsOff(){
 GPIO_InitTypeDef p={};p.Pin=GPIO_PIN_6;p.Mode=GPIO_MODE_OUTPUT_PP;p.Pull=GPIO_NOPULL;p.Speed=GPIO_SPEED_FREQ_LOW;
 HAL_GPIO_WritePin(GPIOB,GPIO_PIN_6,GPIO_PIN_RESET);HAL_GPIO_Init(GPIOB,&p);p.Pin=GPIO_PIN_7;p.Mode=GPIO_MODE_ANALOG;HAL_GPIO_Init(GPIOB,&p);
 return HAL_GPIO_ReadPin(GPIOB,GPIO_PIN_6)==GPIO_PIN_RESET;
}
extern "C" bool Rehber_SerialUartQuiet(){
 return foreground()&&initialized&&!clocked&&!Rehber_SerialUartActive()&&!(RCC->APB2ENR&RCC_APB2ENR_USART1EN)&&
  ((GPIOB->MODER>>(2*6))&3)==1&&((GPIOB->MODER>>(2*7))&3)==3&&!(GPIOB->IDR&GPIO_PIN_6)&&!stage.busy()&&tx.empty();
}
extern "C" bool Rehber_SerialUartActive(){return active.load(std::memory_order_acquire)!=0;}
extern "C" void Rehber_SerialUartClose(){
 if(!foreground()||closing)return;
 closing=true;HAL_NVIC_DisableIRQ(USART1_IRQn);active.store(0,std::memory_order_release);
 if(clocked){USART1->CR1=0;USART1->CR3=0;__DSB();__HAL_RCC_USART1_FORCE_RESET();__HAL_RCC_USART1_RELEASE_RESET();__HAL_RCC_USART1_CLK_DISABLE();clocked=false;}
 HAL_NVIC_ClearPendingIRQ(USART1_IRQn);__DSB();
 stage.resetQuiesced();ingress.resetQuiesced();tx.resetQuiesced();receiver.powerLost();
 // Source cancellation preserves an already sealed host OCR job. User STOP
 // below additionally revokes it. No parser reset until explicit new open.
 if(initialized)pinsOff();
 closing=false;
}
extern "C" bool Rehber_SerialCameraBegin(){
 if(!foreground()||initialized||(FLASH->OPTR&FLASH_OPTR_TZEN)||(DCACHE1->CR&DCACHE_CR_EN))return false;
 __HAL_RCC_GPIOB_CLK_ENABLE();__HAL_RCC_SRAM3_CLK_ENABLE();
 HAL_NVIC_DisableIRQ(DCMI_PSSI_IRQn);HAL_NVIC_DisableIRQ(GPDMA1_Channel0_IRQn);
 // Cold-boot target only: no previous DMA owner is silently aborted/adopted.
 bool dmaClock=(RCC->AHB1ENR&RCC_AHB1ENR_GPDMA1EN)!=0;__HAL_RCC_GPDMA1_CLK_ENABLE();bool free=(GPDMA1_Channel0->CCR&DMA_CCR_EN)==0;
 if(!dmaClock)__HAL_RCC_GPDMA1_CLK_DISABLE();
 if(!free)return false;
 __HAL_RCC_DCMI_PSSI_CLK_ENABLE();__HAL_RCC_DCMI_PSSI_FORCE_RESET();__HAL_RCC_DCMI_PSSI_RELEASE_RESET();__HAL_RCC_DCMI_PSSI_CLK_DISABLE();
 HAL_NVIC_ClearPendingIRQ(DCMI_PSSI_IRQn);HAL_NVIC_ClearPendingIRQ(GPDMA1_Channel0_IRQn);
 initialized=true;Rehber_SerialUartClose();return pinsOff();
}
extern "C" bool Rehber_SerialUartRegister(const SerialCameraCallbacks* c){
 if(!foreground()||Rehber_SerialUartActive())return false;
 if(!c){callbacks={};return true;}if(!c->complete())return false;callbacks=*c;return true;
}
extern "C" bool Rehber_SerialUartOpen(const SerialUartQualification* q){
 if(!foreground()||!initialized||Rehber_SerialUartActive()||!q||!q->all()||!callbacks.complete()||!Rehber_SerialCameraAllow()||!store.available())return false;
 Rehber_SerialUartClose();parser.resetQuiesced();
 if((FLASH->OPTR&FLASH_OPTR_TZEN)||(DCACHE1->CR&DCACHE_CR_EN)||SystemCoreClock!=160000000U||HAL_RCC_GetPCLK2Freq()!=160000000U)return false;
 RCC_PeriphCLKInitTypeDef c={};c.PeriphClockSelection=RCC_PERIPHCLK_USART1;c.Usart1ClockSelection=RCC_USART1CLKSOURCE_PCLK2;
 if(HAL_RCCEx_PeriphCLKConfig(&c)!=HAL_OK)return false;
 __HAL_RCC_USART1_CLK_ENABLE();clocked=true;__HAL_RCC_USART1_FORCE_RESET();__HAL_RCC_USART1_RELEASE_RESET();
 USART1->CR1=0;USART1->CR2=0;USART1->CR3=0;USART1->PRESC=0;USART1->BRR=80; // PCLK2=160MHz, oversampling16 => 2Mbaud 8N1, FIFO off
 USART1->ICR=USART_ICR_PECF|USART_ICR_FECF|USART_ICR_NECF|USART_ICR_ORECF|USART_ICR_TCCF;
 GPIO_InitTypeDef p={};p.Pin=GPIO_PIN_6|GPIO_PIN_7;p.Mode=GPIO_MODE_AF_PP;p.Pull=GPIO_NOPULL;p.Speed=GPIO_SPEED_FREQ_HIGH;p.Alternate=GPIO_AF7_USART1;HAL_GPIO_Init(GPIOB,&p);
 USART1->CR1=USART_CR1_UE|USART_CR1_TE|USART_CR1_RE;
 unsigned i=0;while(i<1000&&(USART1->ISR&(USART_ISR_TEACK|USART_ISR_REACK))!=(USART_ISR_TEACK|USART_ISR_REACK))++i;
 if(i==1000||USART1->BRR!=80||USART1->PRESC!=0||(USART1->CR3&(USART_CR3_DMAR|USART_CR3_DMAT))){Rehber_SerialUartClose();return false;}
 lastPoll=HAL_GetTick();active.store(1,std::memory_order_release);USART1->CR3=USART_CR3_EIE;USART1->CR1|=USART_CR1_RXNEIE_RXFNEIE|USART_CR1_PEIE;
 HAL_NVIC_ClearPendingIRQ(USART1_IRQn);HAL_NVIC_SetPriority(USART1_IRQn,5,0);HAL_NVIC_EnableIRQ(USART1_IRQn);return true; // USART1 above OTG_FS (6): 2 Mbaud, FIFO off => ~5 us per byte
}
static void irqFault(){ingress.reportFault();USART1->CR1&=~(USART_CR1_RXNEIE_RXFNEIE|USART_CR1_PEIE|USART_CR1_TXEIE_TXFNFIE);USART1->CR3&=~USART_CR3_EIE;}
extern "C" void USART1_IRQHandler(){
 if(!Rehber_SerialUartActive())return;
 constexpr uint32_t errors=USART_ISR_PE|USART_ISR_FE|USART_ISR_NE|USART_ISR_ORE;
 if(USART1->ISR&errors){USART1->ICR=USART_ICR_PECF|USART_ICR_FECF|USART_ICR_NECF|USART_ICR_ORECF;irqFault();return;}
 for(unsigned i=0;i<16&&(USART1->ISR&USART_ISR_RXNE_RXFNE);++i){uint8_t byte=uint8_t(USART1->RDR);
  // Two-ms conservative bias requires separately qualified IRQ latency and
  // SysTick accuracy. Readout time alone is NOT hardware arrival evidence.
  if(!ingress.pushFromIsr(byte,HAL_GetTick()-2)){irqFault();return;}
  if(USART1->ISR&errors){USART1->ICR=USART_ICR_PECF|USART_ICR_FECF|USART_ICR_NECF|USART_ICR_ORECF;irqFault();return;}
 }
 for(unsigned i=0;i<16&&(USART1->CR1&USART_CR1_TXEIE_TXFNFIE)&&(USART1->ISR&USART_ISR_TXE_TXFNF);++i){uint8_t b=0;if(!stage.nextFromIsr(b)){USART1->CR1&=~USART_CR1_TXEIE_TXFNFIE;break;}USART1->TDR=b;}
 if(!stage.busy())USART1->CR1&=~USART_CR1_TXEIE_TXFNFIE;
}
extern "C" void Rehber_SerialUartPoll(uint32_t now,bool stop){
 if(!foreground())return;
 store.poll(now);
 if(stop){store.cancelAll();parser.fault();Rehber_SerialUartClose();return;}
 if(!Rehber_SerialUartActive())return;
 if(uint32_t(now-lastPoll)>2||!Rehber_SerialCameraAllow()){parser.fault();Rehber_SerialUartClose();return;}lastPoll=now;
 serviceCameraIngress(ingress,parser,now);
 if(tx.failed())parser.fault();
 if(parser.failed()||ingress.failed()||tx.failed()){Rehber_SerialUartClose();return;}
 // CR1 read-modify-write must not race irqFault(): mask USART1 and never re-arm TX after a fault.
 if(!stage.busy()&&stage.fill(tx)){HAL_NVIC_DisableIRQ(USART1_IRQn);__DSB();__ISB();if(USART1->CR3&USART_CR3_EIE)USART1->CR1|=USART_CR1_TXEIE_TXFNFIE;HAL_NVIC_EnableIRQ(USART1_IRQn);}
 if(tx.failed()){parser.fault();Rehber_SerialUartClose();}
}
extern "C" bool Rehber_SerialUartControl(const Control* c){return foreground()&&c&&Rehber_SerialUartActive()&&tx.sendControl(*c);}
extern "C" bool Rehber_SerialUartImage(const Packet* p){return foreground()&&p&&Rehber_SerialUartActive()&&tx.sendImage(*p);}
