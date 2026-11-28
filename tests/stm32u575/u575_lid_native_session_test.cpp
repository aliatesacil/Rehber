#include "../../firmware/stm32u575/RehberU575LidControl/Stm32LidIo.h"
#include "../../firmware/stm32u575/RehberU575LidControl/BoardPins.h"
#include "../../firmware/stm32u575/RehberU575LidControl/LidSensorPark.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
GPIO_TypeDef test_ports[8]{};TIM_TypeDef test_tim1{},test_tim3{};RCC_ControlTest test_rcc{};USART_TypeDef test_usart{};
uint32_t SystemCoreClock=160000000,testNow=0;uint16_t test_factory14=8000;
static unsigned assertions=0;static uint32_t runAt=0,qAt=0,conversionAt=0;static bool q=false,pending=false;
static float angle=0;static uint16_t activePulse=1000;static uint8_t regs[28]{},counter=0;static uint32_t channel=0;
static I2C_HandleTypeDef* soleBus=nullptr;static ADC_HandleTypeDef* soleAdc=nullptr;
#define CHECK(x) do{++assertions;if(!(x)){std::fprintf(stderr,"line%d %s\n",__LINE__,#x);assert(x);}}while(0)
using namespace rehber::lid;
static bool run(){return GPIOB->ODR&GPIO_PIN_5;}
static bool regOn(){return GPIOB->ODR&GPIO_PIN_3;}
static bool healthy(){return regOn()&&run()&&uint32_t(testNow-runAt)>=200;}
static void tick(){
 ++testNow;if(testNow%20==0&&TIM3->CR1&TIM_CR1_CEN)activePulse=uint16_t(TIM3->CCR1);
 if(q&&testNow-qAt>=10)angle=(activePulse-1000.f)*9.f/1000.f/3.f/.017453292519943295f;
 if(pending&&uint32_t(testNow-conversionAt)>=1){pending=false;counter=(counter+1)&7;
  int16_t y=int16_t(std::lround(6000*std::cos(angle*.017453292519943295))),z=int16_t(std::lround(6000*std::sin(angle*.017453292519943295)));
  regs[0x14]=uint16_t(y)>>8;regs[0x15]=uint16_t(y);regs[0x16]=uint16_t(z)>>8;regs[0x17]=uint16_t(z);regs[0x18]=uint8_t(counter<<5)|1;
  auto raw=uint16_t(std::lround(angle*16));regs[0x19]=raw>>8;regs[0x1a]=raw;
 }
}
uint32_t __get_IPSR(){return 0;}
uint32_t HAL_GetTick(){return testNow;}
uint32_t HAL_RCC_GetPCLK1Freq(){return 160000000;}
void test_gpio_clock(unsigned){ }
void test_peripheral_clock(unsigned,bool){ }
void HAL_GPIO_WritePin(GPIO_TypeDef* p,uint16_t mask,GPIO_PinState value){
 bool was=bool(p->ODR&mask);if(value==GPIO_PIN_SET)p->ODR|=mask;else p->ODR&=~mask;
 if(p==GPIOB&&mask==GPIO_PIN_5){if(value==GPIO_PIN_SET&&!was)runAt=testNow;else if(value==GPIO_PIN_RESET)q=false;}
 if(p==GPIOC&&mask==GPIO_PIN_10&&value==GPIO_PIN_SET&&!was&&healthy()&&run()){q=true;qAt=testNow;}
}
void HAL_GPIO_Init(GPIO_TypeDef* p,GPIO_InitTypeDef* c){
 unsigned b=__builtin_ctz(c->Pin),mode=c->Mode==GPIO_MODE_AF_OD?2:c->Mode&3;
 p->MODER=(p->MODER&~(3U<<(b*2)))|(mode<<(b*2));p->OTYPER&=~c->Pin;p->PUPDR&=~(3U<<(b*2));
 if(mode==2)p->AFR[b/8]=(p->AFR[b/8]&~(15U<<((b%8)*4)))|(c->Alternate<<((b%8)*4));
}
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef* p,uint16_t mask){
 if(p==GPIOC&&mask==GPIO_PIN_12)return healthy()?GPIO_PIN_SET:GPIO_PIN_RESET;
 if(p==GPIOD&&mask==GPIO_PIN_2)return q?GPIO_PIN_SET:GPIO_PIN_RESET;
 return p->ODR&mask?GPIO_PIN_SET:GPIO_PIN_RESET;
}
extern "C" bool Rehber_BoardStartupOff(){GPIOC->MODER=63;GPIOC->PUPDR=0;GPIOC->ODR=GPIO_PIN_3;GPIOD->ODR=GPIO_PIN_15;return true;}
extern "C" bool Rehber_CameraControlAuthorized(){return false;}
extern "C" void Rehber_CameraControlFailed(){ }
HAL_StatusTypeDef HAL_RCCEx_PeriphCLKConfig(RCC_PeriphCLKInitTypeDef*){return HAL_OK;}
HAL_StatusTypeDef HAL_I2C_Init(I2C_HandleTypeDef* b){CHECK(!soleBus);soleBus=b;return HAL_OK;}
HAL_StatusTypeDef HAL_I2CEx_ConfigAnalogFilter(I2C_HandleTypeDef* b,uint32_t){CHECK(b==soleBus);return HAL_OK;}
HAL_StatusTypeDef HAL_I2CEx_ConfigDigitalFilter(I2C_HandleTypeDef* b,uint32_t){CHECK(b==soleBus);return HAL_OK;}
uint32_t HAL_I2C_GetState(I2C_HandleTypeDef* b){CHECK(b==soleBus);return HAL_I2C_STATE_READY;}
bool test_i2c_busy(){return false;}
HAL_StatusTypeDef HAL_I2C_Mem_Read(I2C_HandleTypeDef* b,uint16_t a,uint16_t r,uint16_t k,uint8_t* out,uint16_t n,uint32_t t){CHECK(b==soleBus&&a==0x6a&&k==I2C_MEMADD_SIZE_8BIT&&t==2&&r+n<=28);std::memcpy(out,regs+r,n);return HAL_OK;}
HAL_StatusTypeDef HAL_I2C_Mem_Write(I2C_HandleTypeDef* b,uint16_t a,uint16_t r,uint16_t k,uint8_t* data,uint16_t n,uint32_t t){CHECK(b==soleBus&&a==0x6a&&k==I2C_MEMADD_SIZE_8BIT&&n==1&&t==2);
 if(r==0x81){CHECK(regs[1]==0);pending=true;conversionAt=testNow;return HAL_OK;}CHECK(r<28);if(r==0x18)regs[r]&=uint8_t(~(*data&0x10));else regs[r]=*data;return HAL_OK;}
HAL_StatusTypeDef HAL_ADC_Init(ADC_HandleTypeDef* a){CHECK(!soleAdc);soleAdc=a;return HAL_OK;}
HAL_StatusTypeDef HAL_ADCEx_Calibration_Start(ADC_HandleTypeDef* a,uint32_t,uint32_t){CHECK(a==soleAdc);return HAL_OK;}
HAL_StatusTypeDef HAL_ADC_ConfigChannel(ADC_HandleTypeDef* a,ADC_ChannelConfTypeDef* c){CHECK(a==soleAdc);channel=c->Channel;return HAL_OK;}
HAL_StatusTypeDef HAL_ADC_Start(ADC_HandleTypeDef* a){CHECK(a==soleAdc);return HAL_OK;}
HAL_StatusTypeDef HAL_ADC_PollForConversion(ADC_HandleTypeDef* a,uint32_t t){CHECK(a==soleAdc&&t==2);return HAL_OK;}
uint32_t HAL_ADC_GetValue(ADC_HandleTypeDef* a){CHECK(a==soleAdc);if(channel==ADC_CHANNEL_VREFINT)return 7288;float v=0;
 // Independent fixture values from exported circuit: gain20, shunt50mR,
 // 10k/10k loaded by1M current divider; 100k/100k loaded by1M rail dividers.
 if(channel==ADC_CHANNEL_1)v=.02f/(2.f+.01f);
 if(channel==ADC_CHANNEL_2)v=(regOn()?4.2f:0)/(2.f+.1f);
 if(channel==ADC_CHANNEL_3)v=(q&&testNow-qAt>=10?4.2f:0)/(2.f+.1f);
 return uint32_t(std::lround(v*16383.f/(8000.f*3.f/7288.f)));
}
HAL_StatusTypeDef HAL_ADC_Stop(ADC_HandleTypeDef* a){CHECK(a==soleAdc);return HAL_OK;}
HAL_StatusTypeDef HAL_UART_Init(UART_HandleTypeDef*){return HAL_OK;}
HAL_StatusTypeDef HAL_UART_DeInit(UART_HandleTypeDef*){return HAL_OK;}
HAL_StatusTypeDef HAL_UARTEx_SetTxFifoThreshold(UART_HandleTypeDef*,uint32_t){return HAL_OK;}
HAL_StatusTypeDef HAL_UARTEx_SetRxFifoThreshold(UART_HandleTypeDef*,uint32_t){return HAL_OK;}
HAL_StatusTypeDef HAL_UARTEx_EnableFifoMode(UART_HandleTypeDef*){return HAL_OK;}
void test_tim3_reset(){test_tim3={};}
HAL_StatusTypeDef HAL_TIM_PWM_Init(TIM_HandleTypeDef* h){CHECK(h->Instance==TIM3);TIM3->PSC=h->Init.Prescaler;TIM3->ARR=h->Init.Period;TIM3->CR1=TIM_CR1_ARPE;return HAL_OK;}
HAL_StatusTypeDef HAL_TIM_PWM_ConfigChannel(TIM_HandleTypeDef*,TIM_OC_InitTypeDef* c,uint32_t){TIM3->CCR1=c->Pulse;TIM3->CCMR1=c->OCMode|TIM_CCMR1_OC1PE;return HAL_OK;}
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef*,uint32_t){TIM3->CR1|=TIM_CR1_CEN;TIM3->CCER|=TIM_CCER_CC1E;return HAL_OK;}
HAL_StatusTypeDef HAL_TIM_PWM_Stop(TIM_HandleTypeDef*,uint32_t){return HAL_OK;}
HAL_StatusTypeDef HAL_TIM_PWM_DeInit(TIM_HandleTypeDef*){return HAL_OK;}
struct Owner {bool lease=false;unsigned acquisitions=0,releases=0;bool cameraAcquire(){if(lease)return false;lease=true;acquisitions++;return true;}bool cameraRelease(){CHECK(lease&&Rehber_LidHardwareQuiet()&&!q);lease=false;releases++;return true;}bool cameraLeaseActive()const{return lease;}bool cameraPeripheralsSafe()const{return true;}void cameraPeripheralFault(){CHECK(false);}};
int main(){
 regs[0xd]=1;regs[0xe]=0x49;regs[0xf]=0x54;regs[0x18]=0x10;
 CHECK(Rehber_TransportBegin());CHECK(Rehber_LidHardwareBegin());CHECK(Rehber_LidHardwareQuiet());
 LidSensorPark park;CHECK(park.begin());for(unsigned i=0;i<20&&!park.ready();i++){tick();park.poll();}CHECK(park.ready()&&regs[1]==1);CHECK(!run()&&!regOn()&&!q);
 Owner owner;Stm32LidIo<Owner> io(owner);LidMotion motion(io);CHECK(!motion.begin(45));CHECK(!motion.configure({}));
 MotionProfile p;p.pwm={20000,1000,2000,true};p.hall={true,0,1,1,1000,30000};p.guardVerified=p.clutchVerified=p.adcVerified=true;p.softwareTrip_mA=350;
 CHECK(motion.configure(p));CHECK(motion.begin(45));bool sawMoving=false;
 for(unsigned i=0;i<9000&&motion.phase()!=MotionPhase::Ready;i++){tick();motion.poll();if(motion.phase()==MotionPhase::Moving)sawMoving=true;CHECK(!motion.imageAllowed(testNow)||motion.phase()==MotionPhase::Ready);}
 CHECK(sawMoving&&motion.phase()==MotionPhase::Ready&&motion.imageAllowed(testNow));CHECK(!q&&!run()&&!regOn()&&!owner.lease);CHECK(std::fabs(angle-45)<.8f);
 // Reuse actual sleep/wake, bus authorization and single owner for explicit reverse movement.
 CHECK(motion.begin(0));for(unsigned i=0;i<9000&&motion.phase()!=MotionPhase::Ready;i++){tick();motion.poll();}
 CHECK(motion.phase()==MotionPhase::Ready&&motion.imageAllowed(testNow)&&owner.releases==2);CHECK(angle<.8f);
 motion.stop();for(unsigned i=0;i<600&&motion.phase()!=MotionPhase::Disabled;i++){tick();motion.poll();}
 CHECK(motion.phase()==MotionPhase::Disabled&&regs[1]==1&&!(GPIOC->ODR&GPIO_PIN_5));CHECK(!Rehber_LidRegisterRead(0x18,regs,1));
 std::printf("{\"native_sessions\":2,\"assertions\":%u,\"actual_GPIO_transport_Hall_motion_sources\":true,\"HAL_and_camera_owner_mocked\":true}\n",assertions);
}
