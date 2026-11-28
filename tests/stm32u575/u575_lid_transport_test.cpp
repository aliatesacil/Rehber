// Actual transport implementation, with HAL/register effects simulated.
#include <cassert>
#include <cstring>
#include <iostream>
#include "../../firmware/stm32u575/RehberU575LidControl/transport_hardware.cpp"
#include "../../firmware/stm32u575/RehberU575LidControl/camera_control_hardware.cpp"
GPIO_TypeDef test_ports[8]={};USART_TypeDef test_usart={};
uint32_t SystemCoreClock=160000000,test_now=0;uint16_t test_factory14=8000;
TIM_TypeDef test_tim1={};RCC_ControlTest test_rcc={};
static uint32_t interruptMode=0,pclk2=160000000;static bool dmaQuiet=true,busy=false,reenter=false,cancelInRead=false;static uint32_t busState=HAL_I2C_STATE_READY;static unsigned cameraReads=0,cameraWrites=0,AFuses=0;static uint16_t expectedReg=0;static uint8_t cameraValue=0;
static unsigned checks=0,cases=0,calls=0,failAt=0,reads=0,deinits=0;
static bool startOK=true,stuck=false,clocks[3]={},slow=false;
static uint32_t selected=0;static uint16_t lidSamples[3]={1000,9000,0};static uint16_t sample=9000;static uint8_t memory=42;
#define CHECK(x) do{if(!(x)){std::cerr<<"FAIL "<<__LINE__<<": "<<#x<<"\n";std::abort();}++checks;}while(0)
static int result(){return ++calls==failAt?HAL_ERROR:HAL_OK;}
static void reset(){test_tim1={};test_rcc={};xclk={};clockOwned=clockFault=controlArmed=identified=cameraTransaction=lidTransaction=lidAuthorized=false;interruptMode=0;pclk2=160000000;dmaQuiet=true;busy=reenter=cancelInRead=false;busState=HAL_I2C_STATE_READY;cameraReads=cameraWrites=AFuses=0;bus={};adc={};uart={};initialized=uart_active=false;test_usart={};memset(test_ports,0,sizeof(test_ports));test_now=0;test_factory14=8000;calls=failAt=reads=deinits=0;startOK=true;stuck=slow=false;SystemCoreClock=160000000;sample=9000;memset(clocks,0,sizeof(clocks));}
extern "C" bool Rehber_BoardStartupOff(){return startOK;}
void test_peripheral_clock(unsigned i,bool on){CHECK(i<3);clocks[i]=on;}
uint32_t HAL_GetTick(){return test_now;}
void HAL_GPIO_WritePin(GPIO_TypeDef*p,uint16_t mask,GPIO_PinState v){if(!stuck){if(v==GPIO_PIN_SET)p->odr|=mask;else p->odr&=~uint32_t(mask);}}
void HAL_GPIO_Init(GPIO_TypeDef*p,GPIO_InitTypeDef*c){CHECK(c->Pull==GPIO_NOPULL);if(p==GPIOA&&c->Pin==GPIO_PIN_8&&c->Mode==GPIO_MODE_AF_PP){CHECK(c->Alternate==1&&c->Speed==GPIO_SPEED_FREQ_HIGH);++AFuses;}}
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef*p,uint16_t mask){++reads;return (p->odr&mask)?GPIO_PIN_SET:GPIO_PIN_RESET;}
HAL_StatusTypeDef HAL_RCCEx_PeriphCLKConfig(RCC_PeriphCLKInitTypeDef*c){CHECK(c->PeriphClockSelection==(RCC_PERIPHCLK_I2C1|RCC_PERIPHCLK_USART2|RCC_PERIPHCLK_ADCDAC));CHECK(c->I2c1ClockSelection==RCC_I2C1CLKSOURCE_PCLK1&&c->Usart2ClockSelection==RCC_USART2CLKSOURCE_PCLK1&&c->AdcDacClockSelection==RCC_ADCDACCLKSOURCE_SYSCLK);return result();}
HAL_StatusTypeDef HAL_I2C_Init(I2C_HandleTypeDef*p){CHECK(p->Instance==I2C1&&p->Init.Timing==0xF0F8313B&&p->Init.AddressingMode==I2C_ADDRESSINGMODE_7BIT);return result();}
HAL_StatusTypeDef HAL_I2CEx_ConfigAnalogFilter(I2C_HandleTypeDef*,uint32_t f){CHECK(f==I2C_ANALOGFILTER_ENABLE);return result();}
HAL_StatusTypeDef HAL_I2CEx_ConfigDigitalFilter(I2C_HandleTypeDef*,uint32_t f){CHECK(f==0);return result();}
HAL_StatusTypeDef HAL_I2C_Mem_Write(I2C_HandleTypeDef*h,uint16_t a,uint16_t reg,uint16_t kind,uint8_t*v,uint16_t n,uint32_t timeout){CHECK(h==&bus);if(a==0x6A){CHECK(kind==I2C_MEMADD_SIZE_8BIT&&n>=1&&n<=7&&timeout==2);if(reenter){uint8_t b=44;unsigned before=calls;CHECK(!Rehber_LidRegisterRead(0x18,&b,1)&&calls==before);CHECK(!Rehber_RegisterWrite(0x20,3,1)&&calls==before);}CHECK(n==1);return result();}if(a==0x78){CHECK(kind==I2C_MEMADD_SIZE_16BIT&&reg==expectedReg&&n==1&&timeout==5);++cameraWrites;cameraValue=*v;return result();}CHECK((a==0x40||a==0xEA)&&reg==3&&kind==I2C_MEMADD_SIZE_8BIT&&n==1&&timeout==2);memory=*v;return result();}
HAL_StatusTypeDef HAL_I2C_Mem_Read(I2C_HandleTypeDef*h,uint16_t a,uint16_t reg,uint16_t kind,uint8_t*v,uint16_t n,uint32_t timeout){CHECK(h==&bus);if(a==0x6A){CHECK(kind==I2C_MEMADD_SIZE_8BIT&&n>=1&&n<=7&&timeout==2);if(reenter){uint8_t b=44;unsigned before=calls;CHECK(!Rehber_LidRegisterRead(0x18,&b,1)&&calls==before);CHECK(!Rehber_RegisterWrite(0x20,3,1)&&calls==before);}for(unsigned i=0;i<n;i++)v[i]=uint8_t(reg+i);return result();}if(a==0x78){CHECK(kind==I2C_MEMADD_SIZE_16BIT&&n==1&&timeout==5);++cameraReads;if(reenter){uint8_t other=44;const unsigned before=calls;CHECK(!Rehber_CameraRegisterRead16(0x1111,&other)&&other==44&&calls==before);}if(cancelInRead)Rehber_CameraControlCancel();*v=reg==0x300a?0x36:reg==0x300b?cameraValue:cameraValue;return result();}CHECK((a==0x40||a==0xEA)&&reg==3&&kind==I2C_MEMADD_SIZE_8BIT&&n==1&&timeout==2);*v=memory;return result();}
uint32_t HAL_I2C_GetState(I2C_HandleTypeDef*h){CHECK(h==&bus);return busState;}
bool test_i2c_busy(){return busy;}
HAL_StatusTypeDef HAL_ADC_Init(ADC_HandleTypeDef*p){CHECK(p->Instance==ADC1&&p->Init.ClockPrescaler==ADC_CLOCK_ASYNC_DIV8&&p->Init.Resolution==ADC_RESOLUTION_14B&&p->Init.NbrOfConversion==1&&p->Init.ConversionDataManagement==ADC_CONVERSIONDATA_DR);return result();}
HAL_StatusTypeDef HAL_ADCEx_Calibration_Start(ADC_HandleTypeDef*,uint32_t c,uint32_t s){CHECK(c==ADC_CALIB_OFFSET_LINEARITY&&s==ADC_SINGLE_ENDED);return result();}
HAL_StatusTypeDef HAL_ADC_ConfigChannel(ADC_HandleTypeDef*,ADC_ChannelConfTypeDef*c){CHECK(c->Rank==ADC_REGULAR_RANK_1&&c->SamplingTime==ADC_SAMPLETIME_814CYCLES&&c->SingleDiff==ADC_SINGLE_ENDED&&c->OffsetNumber==ADC_OFFSET_NONE);selected=c->Channel;return result();}
HAL_StatusTypeDef HAL_ADC_Start(ADC_HandleTypeDef*){return result();}
HAL_StatusTypeDef HAL_ADC_PollForConversion(ADC_HandleTypeDef*,uint32_t t){CHECK(t==2);return result();}
uint32_t HAL_ADC_GetValue(ADC_HandleTypeDef*){if(slow)test_now+=2;if(selected>=ADC_CHANNEL_1&&selected<=ADC_CHANNEL_3)return lidSamples[selected-ADC_CHANNEL_1];return selected==ADC_CHANNEL_VREFINT?8000:sample;}
HAL_StatusTypeDef HAL_ADC_Stop(ADC_HandleTypeDef*){return result();}
HAL_StatusTypeDef HAL_UART_Init(UART_HandleTypeDef*p){CHECK(p->Instance==USART2&&p->Init.BaudRate==115200&&p->Init.HwFlowCtl==UART_HWCONTROL_RTS_CTS&&p->Init.WordLength==UART_WORDLENGTH_8B&&p->Init.StopBits==UART_STOPBITS_1&&p->Init.Parity==UART_PARITY_NONE);return result();}
HAL_StatusTypeDef HAL_UART_DeInit(UART_HandleTypeDef*){++deinits;return result();}
HAL_StatusTypeDef HAL_UARTEx_SetTxFifoThreshold(UART_HandleTypeDef*,uint32_t t){CHECK(t==UART_TXFIFO_THRESHOLD_1_4);return result();}
HAL_StatusTypeDef HAL_UARTEx_SetRxFifoThreshold(UART_HandleTypeDef*,uint32_t t){CHECK(t==UART_RXFIFO_THRESHOLD_1_4);return result();}
HAL_StatusTypeDef HAL_UARTEx_EnableFifoMode(UART_HandleTypeDef*){return result();}
uint32_t __get_IPSR(){return interruptMode;}
void test_gpio_clock(unsigned p){CHECK(p==0);}
extern "C" bool Rehber_CameraQuiescent(){return dmaQuiet;}
uint32_t HAL_RCC_GetPCLK2Freq(){return pclk2;}
void test_tim_reset(){test_tim1={};}
HAL_StatusTypeDef HAL_TIM_PWM_Init(TIM_HandleTypeDef*h){CHECK(h->Instance==TIM1&&h->Init.Prescaler==0&&h->Init.Period==7&&h->Init.RepetitionCounter==0&&h->Init.CounterMode==TIM_COUNTERMODE_UP&&h->Init.ClockDivision==TIM_CLOCKDIVISION_DIV1&&h->Init.AutoReloadPreload==TIM_AUTORELOAD_PRELOAD_DISABLE);test_tim1.PSC=h->Init.Prescaler;test_tim1.ARR=h->Init.Period;return result();}
HAL_StatusTypeDef HAL_TIM_PWM_ConfigChannel(TIM_HandleTypeDef*h,TIM_OC_InitTypeDef*c,uint32_t ch){CHECK(h->Instance==TIM1&&ch==TIM_CHANNEL_1&&c->Pulse==4&&c->OCMode==TIM_OCMODE_PWM1&&c->OCPolarity==TIM_OCPOLARITY_HIGH&&c->OCNPolarity==TIM_OCNPOLARITY_HIGH&&c->OCFastMode==TIM_OCFAST_DISABLE&&c->OCIdleState==TIM_OCIDLESTATE_RESET&&c->OCNIdleState==TIM_OCNIDLESTATE_RESET);test_tim1.CCR1=c->Pulse;test_tim1.CCMR1=c->OCMode;return result();}
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef*h,uint32_t ch){CHECK(h->Instance==TIM1&&ch==TIM_CHANNEL_1);test_tim1.CR1|=TIM_CR1_CEN;test_tim1.BDTR|=TIM_BDTR_MOE;test_tim1.CCER|=TIM_CCER_CC1E;return result();}
HAL_StatusTypeDef HAL_TIM_PWM_Stop(TIM_HandleTypeDef*h,uint32_t ch){CHECK(h->Instance==TIM1&&ch==TIM_CHANNEL_1);return result();}
HAL_StatusTypeDef HAL_TIM_PWM_DeInit(TIM_HandleTypeDef*h){CHECK(h->Instance==TIM1);return result();}
int main(){
 reset();bool value=false;uint16_t mv=0;uint8_t byte=0;
 CHECK(!Rehber_EndpointOutput(REHBER_EP_BUCK,true)&&!Rehber_EndpointInput(REHBER_EP_MAIN_PG,&value)&&!Rehber_UartLow()&&!Rehber_RailMillivolts(15,&mv));++cases;
 reset();SystemCoreClock=4000000;CHECK(!Rehber_TransportBegin()&&calls==0);++cases;
 reset();startOK=false;CHECK(!Rehber_TransportBegin()&&calls==0);++cases;
 reset();CHECK(Rehber_TransportBegin());const unsigned initCalls=calls;CHECK(initCalls==6&&!Rehber_TransportBegin());++cases;
 for(unsigned failure=1;failure<=initCalls;++failure){reset();failAt=failure;CHECK(!Rehber_TransportBegin()&&!initialized);++cases;}
 reset();CHECK(Rehber_TransportBegin());
 CHECK(Rehber_EndpointOutput(REHBER_EP_BUCK,true));CHECK((GPIOD->odr&GPIO_PIN_0)!=0);CHECK(Rehber_EndpointOutput(REHBER_EP_MAIN,true));CHECK((GPIOD->odr&GPIO_PIN_4)!=0);CHECK(Rehber_EndpointOutput(REHBER_EP_IOX_RESET,true));CHECK((GPIOG->odr&GPIO_PIN_11)!=0);
 CHECK(!Rehber_EndpointOutput(REHBER_EP_MAIN_PG,true));GPIOD->odr|=GPIO_PIN_5;CHECK(Rehber_EndpointInput(REHBER_EP_MAIN_PG,&value)&&value);CHECK(!Rehber_EndpointInput(REHBER_EP_MAIN,&value)&&!Rehber_EndpointInput(REHBER_EP_MAIN_PG,nullptr));++cases;
 stuck=true;reads=0;CHECK(!Rehber_EndpointOutput(REHBER_EP_BUCK,false)&&reads==10000);CHECK((GPIOD->odr&GPIO_PIN_4)!=0&&(GPIOG->odr&GPIO_PIN_11)!=0);++cases;
 const unsigned before=calls;CHECK(!Rehber_RegisterWrite(0x21,3,0)&&!Rehber_RegisterRead(0x21,3,&byte)&&!Rehber_RegisterRead(0x20,3,nullptr)&&calls==before);
 for(uint8_t address:{0x20,0x75}){CHECK(Rehber_RegisterWrite(address,3,99)&&Rehber_RegisterRead(address,3,&byte)&&byte==99);failAt=calls+1;CHECK(!Rehber_RegisterWrite(address,3,1));failAt=calls+1;CHECK(!Rehber_RegisterRead(address,3,&byte));failAt=0;++cases;}
 reset();CHECK(Rehber_TransportBegin());const unsigned adcBegin=calls;CHECK(Rehber_RailMillivolts(15,&mv)&&mv==3296);const unsigned adcCalls=calls-adcBegin;CHECK(adcCalls==26);CHECK(Rehber_RailMillivolts(16,&mv)&&Rehber_RailMillivolts(17,&mv));++cases;
 for(unsigned failure=1;failure<=adcCalls;++failure){reset();CHECK(Rehber_TransportBegin());failAt=calls+failure;mv=54321;CHECK(!Rehber_RailMillivolts(15,&mv)&&mv==54321);++cases;}
 for(unsigned mode=0;mode<4;++mode){reset();CHECK(Rehber_TransportBegin());if(mode==0)sample=16383;if(mode==1)test_factory14=0;if(mode==2)slow=true;mv=54321;CHECK(!Rehber_RailMillivolts(mode==3?18:15,&mv)&&mv==54321);++cases;}
 reset();CHECK(Rehber_TransportBegin());CHECK(Rehber_UartBegin());CHECK(uart_active&&clocks[2]&&!Rehber_UartBegin());CHECK(Rehber_UartLow()&&!uart_active&&!clocks[2]&&deinits==1);++cases;
 for(unsigned failure=1;failure<=4;++failure){reset();CHECK(Rehber_TransportBegin());failAt=calls+failure;CHECK(!Rehber_UartBegin()&&!uart_active&&!clocks[2]&&deinits==1);CHECK((GPIOA->odr&(GPIO_PIN_1|GPIO_PIN_2))==0);++cases;}
 reset();CHECK(Rehber_TransportBegin());test_usart.ISR=USART_ISR_RXNE_RXFNE;CHECK(!Rehber_UartBegin()&&!uart_active&&!clocks[2]);++cases;
 reset();CHECK(Rehber_TransportBegin()&&Rehber_UartBegin());uint8_t bytes[128]={1,2,3};CHECK(Rehber_UartTransmit(bytes,3)==0&&Rehber_UartReceive(bytes,3)==0);
 test_usart.ISR=USART_ISR_TXE_TXFNF;CHECK(Rehber_UartTransmit(bytes,3)==3&&test_usart.TDR==3); // Simulated flag remains asserted; physical FIFO capacity untested.
 CHECK(Rehber_UartTransmit(nullptr,1)==-1&&Rehber_UartTransmit(bytes,0)==-1&&Rehber_UartTransmit(bytes,97)==-1&&Rehber_UartReceive(bytes,129)==-1);
 for(uint32_t flag:{USART_ISR_ORE,USART_ISR_NE,USART_ISR_FE,USART_ISR_PE}){test_usart.ISR=flag;CHECK(!Rehber_UartClearRx()&&Rehber_UartTransmit(bytes,1)==-1&&Rehber_UartReceive(bytes,1)==-1);++cases;}
 test_usart.ISR=0;CHECK(Rehber_UartClearRx());failAt=calls+1;CHECK(!Rehber_UartLow()&&!uart_active&&!clocks[2]);++cases;
 // Actual new transport/clock source; hardware effects remain simulated.
 reset();uint16_t pid=1234;byte=0x99;CHECK(!Rehber_CameraControlArm(true)&&!Rehber_CameraRegisterRead16(0x300a,&byte)&&byte==0x99&&!Rehber_CameraIdentify(&pid)&&pid==1234);++cases;
 for(unsigned mode=0;mode<5;++mode){reset();if(mode==0)interruptMode=1;if(mode==1)dmaQuiet=false;if(mode==2)SystemCoreClock=80000000;if(mode==3)pclk2=80000000;if(mode==4)test_rcc.CFGR2=RCC_CFGR2_PPRE2;CHECK(!Rehber_CameraClockStart(20000000)&&!clockOwned&&calls==0);++cases;}
 reset();CHECK(!Rehber_CameraClockStart(10000000)&&calls==0);CHECK(Rehber_TransportBegin()&&Rehber_CameraClockStart(20000000)&&Rehber_CameraClockReady()&&AFuses==1);CHECK(!Rehber_CameraClockStart(20000000)&&!Rehber_CameraControlArm(false));CHECK(Rehber_CameraControlArm(true)&&!Rehber_CameraControlArm(true));expectedReg=0x1234;CHECK(Rehber_CameraRegisterWrite16(expectedReg,0xAB));CHECK(Rehber_CameraRegisterRead16(expectedReg,&byte)&&byte==0xAB&&cameraReads==1&&cameraWrites==1);CHECK(Rehber_RegisterWrite(0x20,3,0x55)&&Rehber_RegisterRead(0x20,3,&byte)&&byte==0x55);CHECK(Rehber_RegisterWrite(0x75,3,0xAA));CHECK(!Rehber_RegisterWrite(0x3c,3,0)&&!Rehber_RegisterRead(0x3c,3,&byte));++cases;
 cameraValue=0x60;CHECK(Rehber_CameraIdentify(&pid)&&pid==0x3660&&Rehber_CameraIdentified());Rehber_CameraControlCancel();CHECK(!Rehber_CameraIdentified()&&!Rehber_CameraRegisterRead16(0x300a,&byte));CHECK(Rehber_CameraControlArm(true));++cases;
 reenter=true;CHECK(Rehber_CameraRegisterRead16(0x1234,&byte));reenter=false;cancelInRead=true;byte=0x99;CHECK(!Rehber_CameraRegisterRead16(0x1234,&byte)&&byte==0x99&&!controlArmed);cancelInRead=false;CHECK(Rehber_CameraControlArm(true));++cases;
 cameraValue=0x40;pid=1234;CHECK(!Rehber_CameraIdentify(&pid)&&pid==1234&&!controlArmed&&!Rehber_CameraIdentified());++cases;
 for(unsigned which=0;which<2;++which){CHECK(Rehber_CameraControlArm(true));pid=1234;cameraValue=0x60;failAt=calls+1+which;CHECK(!Rehber_CameraIdentify(&pid)&&pid==1234&&!controlArmed);failAt=0;++cases;}
 for(unsigned which=0;which<2;++which){CHECK(Rehber_CameraControlArm(true));failAt=calls+1;byte=0x99;if(which==0)CHECK(!Rehber_CameraRegisterRead16(0x1234,&byte)&&byte==0x99);else CHECK(!Rehber_CameraRegisterWrite16(0x1234,1));CHECK(!controlArmed);failAt=0;++cases;}
 for(unsigned which=0;which<2;++which){CHECK(Rehber_CameraControlArm(true));const unsigned before=calls;if(which==0)busy=true;else busState=0;CHECK(!Rehber_CameraRegisterRead16(0x1234,&byte)&&!controlArmed&&calls==before);busy=false;busState=HAL_I2C_STATE_READY;++cases;}
 CHECK(Rehber_CameraControlArm(true));dmaQuiet=false;const auto cr=test_tim1.CR1;CHECK(!Rehber_CameraRegisterRead16(0x1234,&byte)&&!Rehber_CameraClockStop()&&test_tim1.CR1==cr&&clockOwned);dmaQuiet=true;CHECK(Rehber_CameraClockStop()&&!clockOwned&&!controlArmed&&!Rehber_CameraClockReady()&&(GPIOA->odr&GPIO_PIN_8)==0);++cases;
 for(unsigned failure=1;failure<=3;++failure){reset();failAt=failure;CHECK(!Rehber_CameraClockStart(20000000)&&!clockOwned&&!clockFault&&AFuses==0);failAt=0;CHECK(Rehber_CameraClockStart(20000000));CHECK(Rehber_CameraClockStop());++cases;}
 for(unsigned failure=1;failure<=2;++failure){reset();CHECK(Rehber_CameraClockStart(20000000));failAt=calls+failure;CHECK(!Rehber_CameraClockStop()&&clockFault&&!clockOwned&&(GPIOA->odr&GPIO_PIN_8)==0&&!Rehber_CameraClockStart(20000000));++cases;}
 for(unsigned mode=0;mode<8;++mode){reset();CHECK(Rehber_TransportBegin()&&Rehber_CameraClockStart(20000000)&&Rehber_CameraControlArm(true));if(mode==0)test_tim1.CCR1=3;if(mode==1)test_tim1.ARR=8;if(mode==2)test_tim1.CCER|=TIM_CCER_CC1P;if(mode==3)test_tim1.BDTR=0;if(mode==4)test_tim1.CCMR1=0;if(mode==5)test_rcc.APB2ENR=0;if(mode==6)test_tim1.PSC=1;if(mode==7)test_tim1.CR1=0;const auto before=calls;CHECK(!Rehber_CameraClockReady()&&!Rehber_CameraRegisterRead16(0x300a,&byte)&&calls==before);CHECK(Rehber_CameraClockStop());++cases;}
 reset();CHECK(Rehber_CameraClockStart(20000000));interruptMode=1;CHECK(!Rehber_CameraClockStop()&&!Rehber_CameraControlArm(true)&&clockOwned);interruptMode=0;CHECK(Rehber_CameraClockStop());++cases;
 reset();GPIOA->odr|=GPIO_PIN_8;stuck=true;CHECK(!Rehber_CameraClockStart(20000000)&&clockFault&&!clockOwned&&calls==0);++cases;
 
 reset();CHECK(Rehber_TransportBegin());uint8_t hallBytes[7]={};
 CHECK(!Rehber_LidRegisterRead(0x14,hallBytes,7));CHECK(!Rehber_LidRegisterWrite(1,0));
 CHECK(Rehber_LidTransportAuthorize(true));reenter=true;CHECK(Rehber_LidRegisterRead(0x14,hallBytes,7));CHECK(hallBytes[0]==0x14&&hallBytes[6]==0x1a);reenter=false;
 CHECK(Rehber_LidRegisterWrite(0x81,0));CHECK(!Rehber_LidRegisterWrite(0x82,0));
 CHECK(!Rehber_LidRegisterRead(0x98,hallBytes,1));CHECK(!Rehber_LidRegisterRead(0x14,hallBytes,8));++cases;
 reset();CHECK(Rehber_TransportBegin());CHECK(Rehber_LidTransportAuthorize(true));
 interruptMode=1;const unsigned idleCalls=calls;CHECK(!Rehber_LidRegisterRead(0x18,hallBytes,1)&&calls==idleCalls);CHECK(!Rehber_LidTransportAuthorize(false));interruptMode=0;
 cameraTransaction=true;CHECK(!Rehber_LidRegisterRead(0x18,hallBytes,1));CHECK(!Rehber_LidTransportAuthorize(false));cameraTransaction=false;
 CHECK(Rehber_LidTransportAuthorize(false));CHECK(!Rehber_LidRegisterRead(0x18,hallBytes,1));++cases;
 reset();CHECK(Rehber_TransportBegin());CHECK(Rehber_LidTransportAuthorize(true));RehberLidElectrical electrical{};
 CHECK(!Rehber_LidElectricalRead(&electrical));
 GPIOC->ODR|=GPIO_PIN_5;GPIOC->MODER=63U|(1U<<10);GPIOC->PUPDR=0;
 CHECK(Rehber_LidElectricalRead(&electrical));CHECK(electrical.current_mA>350&&electrical.reg_mV>3000&&electrical.post_mV==0);++cases;
 for(unsigned field=0;field<3;field++){
  reset();CHECK(Rehber_TransportBegin());CHECK(Rehber_LidTransportAuthorize(true));GPIOC->ODR|=GPIO_PIN_5;GPIOC->MODER=63U|(1U<<10);
  lidSamples[field]=16383;electrical={123,456,789,1000};CHECK(!Rehber_LidElectricalRead(&electrical));CHECK(electrical.post_mV==789);lidSamples[field]=field==0?1000:field==1?9000:0;++cases;
 }
 reset();CHECK(Rehber_TransportBegin());CHECK(Rehber_LidTransportAuthorize(true));GPIOC->ODR|=GPIO_PIN_5;GPIOC->MODER=63U|(1U<<10);slow=true;CHECK(!Rehber_LidElectricalRead(&electrical));++cases;
std::cout<<"PASS: "<<cases<<" actual transport + camera clock/control source scenarios, "<<checks<<" assertions; HAL/types/registers mocked, numeric register semantics and physical timing untested\n";
}
