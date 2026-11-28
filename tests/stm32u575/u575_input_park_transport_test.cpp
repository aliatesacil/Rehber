// Actual transport implementation, with HAL/register effects simulated.
#include <cassert>
#include <cstring>
#include <iostream>
#include "../../firmware/stm32u575/RehberU575InputPark/transport_hardware.cpp"
#include "../../firmware/stm32u575/RehberU575InputPark/camera_control_hardware.cpp"
GPIO_TypeDef test_ports[8]={};USART_TypeDef test_usart={};
uint32_t SystemCoreClock=160000000,test_now=0;uint16_t test_factory14=8000;
TIM_TypeDef test_tim1={};RCC_ControlTest test_rcc={};
static bool modelInputs=false,missingFirst=false,badFirst=false,badOutput=false,inputSleeping[2]{true,true};static uint8_t inputRegs[2][16]{};
static uint32_t testPrimask=0,testBasepri=0,testFaultmask=0;
uint32_t __get_PRIMASK(){return testPrimask;}
uint32_t __get_BASEPRI(){return testBasepri;}
uint32_t __get_FAULTMASK(){return testFaultmask;}
static bool quietInput=true,revokeInput=false;static unsigned inputReads=0,inputWrites=0;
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
HAL_StatusTypeDef HAL_I2C_Mem_Write(I2C_HandleTypeDef*h,uint16_t a,uint16_t reg,uint16_t kind,uint8_t*v,uint16_t n,uint32_t timeout){if(a==0x68||a==0x6e){CHECK(kind==I2C_MEMADD_SIZE_8BIT&&n==1&&timeout==2);inputWrites++;if(modelInputs){unsigned slot=a==0x68?0:1;CHECK(!inputSleeping[slot]);if(missingFirst&&slot==0)return HAL_ERROR;inputRegs[slot][reg]=*v;if(reg==1&&*v==1)inputSleeping[slot]=true;return result();}if(reenter){unsigned before=calls;CHECK(!Rehber_InputHallParkWrite(0x37,1,1)&&calls==before);CHECK(!Rehber_RegisterWrite(0x75,3,1)&&calls==before);}if(revokeInput)lidAuthorized=true;return result();}CHECK(h==&bus);if(a==0x6A){CHECK(kind==I2C_MEMADD_SIZE_8BIT&&n>=1&&n<=7&&timeout==2);if(reenter){uint8_t b=44;unsigned before=calls;CHECK(!Rehber_LidRegisterRead(0x18,&b,1)&&calls==before);CHECK(!Rehber_RegisterWrite(0x20,3,1)&&calls==before);}CHECK(n==1);return result();}if(a==0x78){CHECK(kind==I2C_MEMADD_SIZE_16BIT&&reg==expectedReg&&n==1&&timeout==5);++cameraWrites;cameraValue=*v;return result();}CHECK((a==0x40||a==0xEA)&&reg==3&&kind==I2C_MEMADD_SIZE_8BIT&&n==1&&timeout==2);memory=*v;return result();}
HAL_StatusTypeDef HAL_I2C_Mem_Read(I2C_HandleTypeDef*h,uint16_t a,uint16_t reg,uint16_t kind,uint8_t*v,uint16_t n,uint32_t timeout){if(a==0x68||a==0x6e){CHECK(kind==I2C_MEMADD_SIZE_8BIT&&n<=3&&timeout==2);inputReads++;if(modelInputs){unsigned slot=a==0x68?0:1;if(missingFirst&&slot==0)return HAL_ERROR;if(inputSleeping[slot]){inputSleeping[slot]=false;return HAL_ERROR;}for(unsigned j=0;j<n;j++)v[j]=reg==13?(j==0?uint8_t(badFirst&&slot==0?8:0):j==1?0x49:0x54):inputRegs[slot][reg+j];return result();}if(reenter){uint8_t b=99;unsigned before=calls;CHECK(!Rehber_InputHallParkRead(0x34,0,&b,1)&&b==99&&calls==before);CHECK(!Rehber_RegisterWrite(0x20,3,1)&&calls==before);CHECK(!Rehber_LidRegisterRead(0x18,&b,1)&&calls==before);}for(unsigned j=0;j<n;j++)v[j]=uint8_t(0x40+j);if(revokeInput)lidAuthorized=true;return result();}CHECK(h==&bus);if(a==0x6A){if(modelInputs&&reg==13&&n==3){v[0]=badOutput?0:1;v[1]=0x49;v[2]=0x54;return result();}CHECK(kind==I2C_MEMADD_SIZE_8BIT&&n>=1&&n<=7&&timeout==2);if(reenter){uint8_t b=44;unsigned before=calls;CHECK(!Rehber_LidRegisterRead(0x18,&b,1)&&calls==before);CHECK(!Rehber_RegisterWrite(0x20,3,1)&&calls==before);}for(unsigned i=0;i<n;i++)v[i]=uint8_t(reg+i);return result();}if(a==0x78){CHECK(kind==I2C_MEMADD_SIZE_16BIT&&n==1&&timeout==5);++cameraReads;if(reenter){uint8_t other=44;const unsigned before=calls;CHECK(!Rehber_CameraRegisterRead16(0x1111,&other)&&other==44&&calls==before);}if(cancelInRead)Rehber_CameraControlCancel();*v=reg==0x300a?0x36:reg==0x300b?cameraValue:cameraValue;return result();}CHECK((a==0x40||a==0xEA)&&reg==3&&kind==I2C_MEMADD_SIZE_8BIT&&n==1&&timeout==2);*v=memory;return result();}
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

uint32_t HAL_ADC_GetState(ADC_HandleTypeDef*){return 0;}
extern "C" bool Rehber_LidHardwareQuiet(){return quietInput;}
static void inputReset(){reset();testPrimask=testBasepri=testFaultmask=0;initialized=true;transportAttempted=true;motionTransaction=adcTransaction=adcPoisoned=false;quietInput=true;revokeInput=false;inputReads=inputWrites=0;modelInputs=missingFirst=badFirst=badOutput=false;inputSleeping[0]=inputSleeping[1]=true;std::memset(inputRegs,0,sizeof(inputRegs));}
#ifndef REHBER_INPUT_PARK_TRANSPORT_FIXTURE_ONLY
int main(){
 for(unsigned denied=0;denied<12;denied++){
  ++cases;inputReset();switch(denied){case 0:initialized=false;break;case 1:interruptMode=1;break;case 2:lidAuthorized=true;break;case 3:motionTransaction=true;break;case 4:lidTransaction=true;break;case 5:cameraTransaction=true;break;case 6:quietInput=false;break;case 7:busState=0;break;case 8:busy=true;break;case 9:testPrimask=1;break;case 10:testBasepri=0x10;break;case 11:testFaultmask=1;break;}
  uint8_t out=99;CHECK(!Rehber_InputHallParkBusReady());CHECK(!Rehber_InputHallParkRead(0x34,0,&out,1)&&out==99);CHECK(!Rehber_InputHallParkWrite(0x37,1,1));CHECK(inputReads==0&&inputWrites==0);
 }
 for(uint8_t a:{uint8_t(0x34),uint8_t(0x37)}){
  ++cases;inputReset();uint8_t out[4]={99,99,99,99};CHECK(Rehber_InputHallParkBusReady());CHECK(Rehber_InputHallParkRead(a,13,out,3));CHECK(out[0]==0x40&&out[1]==0x41&&out[2]==0x42&&out[3]==99);CHECK(!lidTransaction);CHECK(Rehber_InputHallParkWrite(a,12,uint8_t(a*2+1)));CHECK(inputReads==1&&inputWrites==1);
 }
 for(bool revoke:{false,true}){
  ++cases;inputReset();if(revoke)revokeInput=true;else failAt=1;uint8_t out[3]={99,99,99};CHECK(!Rehber_InputHallParkRead(0x34,13,out,3));CHECK(out[0]==99&&out[1]==99&&out[2]==99&&!lidTransaction);
  inputReset();if(revoke)revokeInput=true;else failAt=1;CHECK(!Rehber_InputHallParkWrite(0x37,1,1)&&!lidTransaction);
 }
 {++cases;inputReset();reenter=true;uint8_t out[3]{};CHECK(Rehber_InputHallParkRead(0x34,13,out,3));CHECK(Rehber_InputHallParkWrite(0x37,1,1));CHECK(inputReads==1&&inputWrites==1);}
 {++cases;inputReset();uint8_t out[4]={};CHECK(!Rehber_InputHallParkRead(0x34,13,nullptr,3));CHECK(!Rehber_InputHallParkRead(0x34,13,out,4));CHECK(!Rehber_InputHallParkWrite(0x35,1,1));CHECK(!Rehber_InputHallParkWrite(0x20,3,1));CHECK(inputReads==0&&inputWrites==0);}
 std::printf("{\"scenarios\":%u,\"assertions\":%u,\"actual_shared_transport_cpp_executed\":true,\"HAL_effects_mocked\":true}\n",cases,checks);
}

#endif
