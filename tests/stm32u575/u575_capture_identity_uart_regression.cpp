// Compile the ACTUAL target .cpp against register/HAL doubles. Genuine ST HAL
// headers and addresses are separately checked by the native M33 build.
#define REHBER_U575_BOARD_PINS_H
#include <cstdint>
#include <cstddef>
#include <vector>
#include <deque>
#include <cassert>
#include <iostream>
#include <algorithm>
#include <thread>
struct GPIO_TypeDef {uint32_t MODER=0,IDR=0;};static GPIO_TypeDef gpio;static GPIO_TypeDef* GPIOB=&gpio;
struct RCC_TypeDef {uint32_t AHB1ENR=0,APB2ENR=0;};static RCC_TypeDef rcc;static RCC_TypeDef* RCC=&rcc;
struct Flash {uint32_t OPTR=0;};static Flash fl;static Flash* FLASH=&fl;
struct Cache {uint32_t CR=0;};static Cache cache;static Cache* DCACHE1=&cache;
struct Dma {uint32_t CCR=0;};static Dma dma;static Dma* GPDMA1_Channel0=&dma;
static uint32_t tick=100,pclk=160000000;uint32_t SystemCoreClock=160000000;static unsigned ipsr=0,irqPrio=99;static bool allow=true,configOK=true,pinHigh=false;static std::deque<uint8_t> incoming;static std::vector<uint8_t> sent;static bool irqEnabled=false;
constexpr uint32_t USART_ISR_PE=1,USART_ISR_FE=2,USART_ISR_NE=4,USART_ISR_ORE=8,USART_ISR_RXNE_RXFNE=16,USART_ISR_TXE_TXFNF=32,USART_ISR_TEACK=64,USART_ISR_REACK=128;
constexpr uint32_t USART_CR1_UE=1,USART_CR1_TE=2,USART_CR1_RE=4,USART_CR1_RXNEIE_RXFNEIE=8,USART_CR1_PEIE=16,USART_CR1_TXEIE_TXFNFIE=32;
constexpr uint32_t USART_CR3_EIE=1,USART_CR3_DMAR=2,USART_CR3_DMAT=4;
constexpr uint32_t USART_ICR_PECF=1,USART_ICR_FECF=2,USART_ICR_NECF=4,USART_ICR_ORECF=8,USART_ICR_TCCF=256;
struct Rdr {operator uint32_t();};struct Tdr {void operator=(uint32_t v);};struct Icr {void operator=(uint32_t v);};
struct Usart {uint32_t CR1=0,CR2=0,CR3=0,PRESC=0,BRR=0,ISR=USART_ISR_TEACK|USART_ISR_REACK|USART_ISR_TXE_TXFNF;Rdr RDR;Tdr TDR;Icr ICR;};static Usart uart;static Usart* USART1=&uart;
Rdr::operator uint32_t(){assert(!incoming.empty());uint8_t b=incoming.front();incoming.pop_front();if(incoming.empty())uart.ISR&=~USART_ISR_RXNE_RXFNE;return b;}
void Tdr::operator=(uint32_t b){sent.push_back(b);uart.ISR&=~USART_ISR_TXE_TXFNF;}
void Icr::operator=(uint32_t v){uart.ISR&=~(v&15);}
constexpr uintptr_t SRAM3_BASE=0x20040000;constexpr uint32_t SRAM3_SIZE=524288,FLASH_OPTR_TZEN=1,DCACHE_CR_EN=1,DMA_CCR_EN=1,RCC_AHB1ENR_GPDMA1EN=1;
constexpr unsigned USART1_IRQn=61,DCMI_PSSI_IRQn=2,GPDMA1_Channel0_IRQn=3,GPIO_PIN_6=64,GPIO_PIN_7=128,GPIO_MODE_OUTPUT_PP=1,GPIO_MODE_ANALOG=3,GPIO_MODE_AF_PP=2,GPIO_NOPULL=0,GPIO_SPEED_FREQ_LOW=0,GPIO_SPEED_FREQ_HIGH=1,GPIO_AF7_USART1=7,GPIO_PIN_RESET=0,GPIO_PIN_SET=1,HAL_OK=0;
constexpr uint32_t RCC_PERIPHCLK_USART1=1,RCC_USART1CLKSOURCE_PCLK2=0;
struct GPIO_InitTypeDef {uint32_t Pin=0,Mode=0,Pull=0,Speed=0,Alternate=0;};struct RCC_PeriphCLKInitTypeDef {uint32_t PeriphClockSelection=0,Usart1ClockSelection=0;};
static unsigned __get_IPSR(){return ipsr;}static void __DSB(){}static void __ISB(){}static uint32_t HAL_GetTick(){return tick;}static uint32_t HAL_RCC_GetPCLK2Freq(){return pclk;}
static void HAL_GPIO_WritePin(GPIO_TypeDef* p,uint32_t mask,unsigned b){pinHigh=b;if(b)p->IDR|=mask;else p->IDR&=~mask;}
static unsigned HAL_GPIO_ReadPin(GPIO_TypeDef*,uint32_t){return pinHigh?GPIO_PIN_SET:GPIO_PIN_RESET;}
static void HAL_GPIO_Init(GPIO_TypeDef* p,const GPIO_InitTypeDef* c){for(unsigned i=0;i<16;++i)if(c->Pin&(1u<<i))p->MODER=(p->MODER&~(3u<<(i*2)))|((c->Mode&3)<<(i*2));}
static void HAL_NVIC_DisableIRQ(unsigned n){if(n==USART1_IRQn)irqEnabled=false;}static void HAL_NVIC_EnableIRQ(unsigned n){if(n==USART1_IRQn)irqEnabled=true;}static void HAL_NVIC_ClearPendingIRQ(unsigned){}static void HAL_NVIC_SetPriority(unsigned n,unsigned prio,unsigned){if(n==USART1_IRQn)irqPrio=prio;}
static unsigned HAL_RCCEx_PeriphCLKConfig(const RCC_PeriphCLKInitTypeDef*){return configOK?HAL_OK:1;}
#define __HAL_RCC_GPIOB_CLK_ENABLE() ((void)0)
#define __HAL_RCC_SRAM3_CLK_ENABLE() ((void)0)
#define __HAL_RCC_GPDMA1_CLK_ENABLE() (rcc.AHB1ENR|=1)
#define __HAL_RCC_GPDMA1_CLK_DISABLE() (rcc.AHB1ENR&=~1u)
#define __HAL_RCC_DCMI_PSSI_CLK_ENABLE() ((void)0)
#define __HAL_RCC_DCMI_PSSI_CLK_DISABLE() ((void)0)
#define __HAL_RCC_DCMI_PSSI_FORCE_RESET() ((void)0)
#define __HAL_RCC_DCMI_PSSI_RELEASE_RESET() ((void)0)
#define RCC_APB2ENR_USART1EN 1U
#define __HAL_RCC_USART1_CLK_ENABLE() (rcc.APB2ENR|=1)
#define __HAL_RCC_USART1_CLK_DISABLE() (rcc.APB2ENR&=~1u)
#define __HAL_RCC_USART1_FORCE_RESET() (uart=Usart{},incoming.clear())
#define __HAL_RCC_USART1_RELEASE_RESET() ((void)0)
#include "../../firmware/stm32u575/RehberU575CaptureIdentity/serial_uart_hardware.cpp"
#include "../../firmware/stm32u575/RehberU575CaptureIdentity/camera_dma_hardware.cpp"
#include "../../firmware/stm32u575/RehberU575CaptureIdentity/camera_control_hardware.cpp"
extern "C" bool Rehber_SerialCameraAllow(){return allow;}
static unsigned controls=0,images=0,faults=0,cases=0;static bool reentrantClose=false;
static bool ctrl(void*,const uint8_t* b,size_t n,uint32_t){Control c;if(!decodeControl(b,n,c))return false;++controls;return true;}
static bool img(void*,const uint8_t* b,size_t n,uint32_t){Packet p;if(!decode(b,n,p))return false;++images;return true;}
static void fault(void*){++faults;if(reentrantClose)Rehber_SerialUartClose();}
static SerialUartQualification qualified(){return {true,true,true,true};}
static void reset(){Rehber_SerialUartClose();callbacks={};initialized=false;active.store(0);clocked=closing=false;parser.resetQuiesced();store.cancelAll();receiver.cancel();controls=images=faults=0;allow=configOK=true;ipsr=0;irqPrio=99;fl.OPTR=cache.CR=dma.CCR=rcc.AHB1ENR=rcc.APB2ENR=0;SystemCoreClock=pclk=160000000;tick=100;sent.clear();incoming.clear();reentrantClose=false;}
static void begin(){reset();assert(Rehber_CameraBegin());SerialCameraCallbacks c{nullptr,ctrl,img,fault};assert(Rehber_SerialUartRegister(&c));}
static void open(){auto q=qualified();assert(Rehber_SerialUartOpen(&q)&&Rehber_SerialUartActive()&&irqEnabled&&irqPrio==5&&USART1->BRR==80);}
static std::vector<uint8_t> control(){std::vector<uint8_t> b(32);assert(encodeControl({ControlOp::Request,3,5,0,0},b.data(),b.size()));return b;}
static void receive(const std::vector<uint8_t>& b){incoming.insert(incoming.end(),b.begin(),b.end());uart.ISR|=USART_ISR_RXNE_RXFNE;}
int main(){
 for(unsigned mask=0;mask<16;++mask){begin();SerialUartQualification q{bool(mask&1),bool(mask&2),bool(mask&4),bool(mask&8)};assert(Rehber_SerialUartOpen(&q)==(mask==15));if(mask!=15)assert(!Rehber_SerialUartActive()&&!irqEnabled);++cases;}
 for(unsigned mode=0;mode<8;++mode){begin();auto q=qualified();if(mode==0)allow=false;if(mode==1)ipsr=1;if(mode==2)pclk=80000000;if(mode==3)SystemCoreClock=80000000;if(mode==4)fl.OPTR=1;if(mode==5)cache.CR=1;if(mode==6)configOK=false;if(mode==7)assert(Rehber_SerialUartRegister(nullptr));assert(!Rehber_SerialUartOpen(&q)&&!Rehber_SerialUartActive());ipsr=0;++cases;}
 for(unsigned mode=0;mode<3;++mode){reset();if(mode==0)fl.OPTR=1;if(mode==1)cache.CR=1;if(mode==2)dma.CCR=1;assert(!Rehber_CameraBegin());++cases;}
 {begin();open();assert(!Rehber_CameraRequest(100,true)&&!Rehber_CameraRelease()&&!Rehber_CameraClockStart(20000000)&&!Rehber_CameraControlArm(true)&&!Rehber_CameraControlAuthorized());size_t n=22;assert(!Rehber_CameraData(&n)&&n==0&&!Rehber_CameraQuiescent());Rehber_SerialUartClose();assert(Rehber_CameraQuiescent()&&!irqEnabled&&!pinHigh);++cases;}
 // Exact native ISR consumes at most16 RX bytes/entry and retains actual bytes.
 {begin();open();receive(control());USART1_IRQHandler();assert(incoming.size()==16);USART1_IRQHandler();assert(incoming.empty());Rehber_SerialUartPoll(tick,false);assert(controls==1&&Rehber_SerialUartActive());++cases;}
 for(unsigned flag:{USART_ISR_PE,USART_ISR_FE,USART_ISR_NE,USART_ISR_ORE}){begin();open();uart.ISR|=flag;USART1_IRQHandler();assert(ingress.failed()&&!(uart.ISR&(USART_ISR_PE|USART_ISR_FE|USART_ISR_NE|USART_ISR_ORE))&&!(uart.CR3&USART_CR3_EIE)&&!(uart.CR1&(USART_CR1_RXNEIE_RXFNEIE|USART_CR1_PEIE|USART_CR1_TXEIE_TXFNFIE)));Rehber_SerialUartPoll(tick,false);assert(faults==1&&!Rehber_SerialUartActive()&&!irqEnabled);++cases;}
 {begin();open();for(unsigned k=0;k<4096&&ingress.pushFromIsr(0,tick);++k){}receive({'Z'});USART1_IRQHandler();assert(ingress.failed()&&!(uart.CR3&USART_CR3_EIE)&&!(uart.CR1&(USART_CR1_RXNEIE_RXFNEIE|USART_CR1_PEIE|USART_CR1_TXEIE_TXFNFIE)));Rehber_SerialUartPoll(tick,false);assert(faults==1&&!Rehber_SerialUartActive());++cases;}
 {begin();open();auto c=Control{ControlOp::Request,3,5,0,0};assert(Rehber_SerialUartControl(&c));uart.CR3&=~USART_CR3_EIE;Rehber_SerialUartPoll(tick,false);assert(stage.busy()&&!(uart.CR1&USART_CR1_TXEIE_TXFNFIE));++cases;}
 for(unsigned mode=0;mode<5;++mode){begin();open();if(mode==0)tick+=3;if(mode==1)allow=false;if(mode==2)ingress.reportFault();if(mode==3)receive({'X'});if(mode==4)reentrantClose=true;if(mode==3)USART1_IRQHandler();Rehber_SerialUartPoll(tick,mode==4);assert(!Rehber_SerialUartActive()&&faults==1&&!irqEnabled);++cases;}
 // 2ms conservative ISR timestamp bias: a 2ms foreground delay is accepted,
 // whereas an old event cannot become fresh just because it is dequeued now.
 {begin();open();receive(control());USART1_IRQHandler();USART1_IRQHandler();tick+=2;Rehber_SerialUartPoll(tick,false);assert(controls==1&&Rehber_SerialUartActive());++cases;}
 // TX bytes survive stage copying and ISR/foreground ownership changes.
 {begin();open();auto c=Control{ControlOp::Request,3,5,0,0};assert(Rehber_SerialUartControl(&c));Rehber_SerialUartPoll(tick,false);for(unsigned i=0;i<40&&stage.busy();++i){uart.ISR|=USART_ISR_TXE_TXFNF;USART1_IRQHandler();}assert(sent==control()&&!stage.busy());++cases;}
 {begin();open();auto c=Control{ControlOp::Request,3,5,0,0};for(unsigned i=0;i<4;++i)assert(Rehber_SerialUartControl(&c));assert(!Rehber_SerialUartControl(&c));Rehber_SerialUartPoll(tick,false);assert(!Rehber_SerialUartActive()&&faults==1&&sent.empty());++cases;}
 // Callback owner cannot be replaced while ISR link active; close flushes old
 // RX/TX/staging before explicit reopen and parser reset.
 {begin();open();assert(!Rehber_SerialUartRegister(nullptr));receive(control());auto c=Control{ControlOp::Request,3,5,0,0};assert(Rehber_SerialUartControl(&c));Rehber_SerialUartClose();assert(incoming.empty()&&!stage.busy()&&tx.empty());open();Rehber_SerialUartPoll(tick,false);assert(!controls&&sent.empty());++cases;}
 // A sealed host job survives ordinary transport close, but not user STOP.
 {begin();const uint8_t b[]={255,216,255,217};assert(store.reserve(123,1,tick)&&store.begin(4)&&store.write(0,b,4)&&store.commit(123,1,4,crc32(b,4)));OcrJobInfo j;assert(store.seal(tick,j));Rehber_SerialUartClose();assert(store.matches(j.token,tick));Rehber_SerialUartPoll(tick,true);assert(!store.matches(j.token,tick));++cases;}
 // Native256-byte stage handles arbitrary frame boundaries/4x64-byte copies.
 {CameraTxQueue<> q;SerialTxStage s;Packet p;p.epoch=3;p.ticket=5;p.total=512;p.length=512;for(unsigned i=0;i<512;++i)p.data[i]=uint8_t(i);std::vector<uint8_t> expected(552),actual;assert(encode(p,expected.data(),552));assert(q.sendImage(p));while(!q.empty()||s.busy()){if(!s.busy())assert(s.fill(q));uint8_t b;while(s.nextFromIsr(b))actual.push_back(b);}assert(actual==expected);++cases;}
 // Concurrent stage producer/consumer copy; allocation only in test harness.
 {CameraTxQueue<> q;SerialTxStage s;std::atomic<unsigned> chunks{0};std::vector<uint8_t> got;constexpr unsigned count=1000;std::thread consumer([&]{while(chunks.load(std::memory_order_acquire)<count||s.busy()){uint8_t b;if(s.nextFromIsr(b))got.push_back(b);else std::this_thread::yield();}});for(unsigned i=0;i<count;++i){while(s.busy())std::this_thread::yield();assert(q.sendControl({ControlOp::Request,3,5,0,0}));assert(s.fill(q));chunks.store(i+1,std::memory_order_release);}consumer.join();assert(got.size()==count*32);auto expected=control();for(unsigned i=0;i<count;++i)assert(std::equal(expected.begin(),expected.end(),got.begin()+i*32));++cases;}
 for(unsigned mode=0;mode<7;++mode){begin();assert(Rehber_SerialUartQuiet());if(mode==0)open();if(mode==1)GPIOB->IDR|=GPIO_PIN_6;if(mode==2)GPIOB->MODER&=~(3u<<12);if(mode==3)GPIOB->MODER&=~(3u<<14);if(mode==4)rcc.APB2ENR|=RCC_APB2ENR_USART1EN;if(mode==5)assert(tx.sendControl({ControlOp::Request,3,5,0,0}));if(mode==6){assert(tx.sendControl({ControlOp::Request,3,5,0,0}));assert(stage.fill(tx));}assert(!Rehber_SerialUartQuiet());++cases;}
 reset();std::cout<<"{\"native_register_mock_cases\":"<<cases<<",\"concurrent_TX_stage_frames\":1000,\"actual_target_cpp_compiled_under_mocks\":true,\"physical_test\":false}\n";
}
