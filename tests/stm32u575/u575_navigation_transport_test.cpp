// Actual transport implementation, with HAL/register effects simulated.
#include <cassert>
#include <cstring>
#include <iostream>
#include "../../firmware/stm32u575/RehberU575Navigation/transport_hardware.cpp"
GPIO_TypeDef test_ports[8]={};USART_TypeDef test_usart={};
uint32_t SystemCoreClock=160000000,test_now=0;uint16_t test_factory14=8000;
static unsigned checks=0,cases=0,calls=0,failAt=0,reads=0,deinits=0;
static bool startOK=true,stuck=false,clocks[3]={},slow=false;
static uint32_t selected=0;static uint16_t sample=9000;static uint8_t memory=42;
#define CHECK(x) do{if(!(x)){std::cerr<<"FAIL "<<__LINE__<<": "<<#x<<"\n";std::abort();}++checks;}while(0)
static int result(){return ++calls==failAt?HAL_ERROR:HAL_OK;}
static void reset(){bus={};adc={};uart={};initialized=uart_active=false;test_usart={};memset(test_ports,0,sizeof(test_ports));test_now=0;test_factory14=8000;calls=failAt=reads=deinits=0;startOK=true;stuck=slow=false;SystemCoreClock=160000000;sample=9000;memset(clocks,0,sizeof(clocks));}
extern "C" bool Rehber_BoardStartupOff(){return startOK;}
void test_peripheral_clock(unsigned i,bool on){CHECK(i<3);clocks[i]=on;}
uint32_t HAL_GetTick(){return test_now;}
void HAL_GPIO_WritePin(GPIO_TypeDef*p,uint16_t mask,GPIO_PinState v){if(!stuck){if(v==GPIO_PIN_SET)p->odr|=mask;else p->odr&=~uint32_t(mask);}}
void HAL_GPIO_Init(GPIO_TypeDef*,GPIO_InitTypeDef*c){CHECK(c->Pull==GPIO_NOPULL);}
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef*p,uint16_t mask){++reads;return (p->odr&mask)?GPIO_PIN_SET:GPIO_PIN_RESET;}
HAL_StatusTypeDef HAL_RCCEx_PeriphCLKConfig(RCC_PeriphCLKInitTypeDef*c){CHECK(c->PeriphClockSelection==(RCC_PERIPHCLK_I2C1|RCC_PERIPHCLK_USART2|RCC_PERIPHCLK_ADCDAC));CHECK(c->I2c1ClockSelection==RCC_I2C1CLKSOURCE_PCLK1&&c->Usart2ClockSelection==RCC_USART2CLKSOURCE_PCLK1&&c->AdcDacClockSelection==RCC_ADCDACCLKSOURCE_SYSCLK);return result();}
HAL_StatusTypeDef HAL_I2C_Init(I2C_HandleTypeDef*p){CHECK(p->Instance==I2C1&&p->Init.Timing==0xF0F8313B&&p->Init.AddressingMode==I2C_ADDRESSINGMODE_7BIT);return result();}
HAL_StatusTypeDef HAL_I2CEx_ConfigAnalogFilter(I2C_HandleTypeDef*,uint32_t f){CHECK(f==I2C_ANALOGFILTER_ENABLE);return result();}
HAL_StatusTypeDef HAL_I2CEx_ConfigDigitalFilter(I2C_HandleTypeDef*,uint32_t f){CHECK(f==0);return result();}
HAL_StatusTypeDef HAL_I2C_Mem_Write(I2C_HandleTypeDef*,uint16_t a,uint16_t reg,uint16_t kind,uint8_t*v,uint16_t n,uint32_t timeout){CHECK((a==0x40||a==0xEA)&&reg==3&&kind==I2C_MEMADD_SIZE_8BIT&&n==1&&timeout==2);memory=*v;return result();}
HAL_StatusTypeDef HAL_I2C_Mem_Read(I2C_HandleTypeDef*,uint16_t a,uint16_t reg,uint16_t kind,uint8_t*v,uint16_t n,uint32_t timeout){CHECK((a==0x40||a==0xEA)&&reg==3&&kind==I2C_MEMADD_SIZE_8BIT&&n==1&&timeout==2);*v=memory;return result();}
HAL_StatusTypeDef HAL_ADC_Init(ADC_HandleTypeDef*p){CHECK(p->Instance==ADC1&&p->Init.ClockPrescaler==ADC_CLOCK_ASYNC_DIV8&&p->Init.Resolution==ADC_RESOLUTION_14B&&p->Init.NbrOfConversion==1&&p->Init.ConversionDataManagement==ADC_CONVERSIONDATA_DR);return result();}
HAL_StatusTypeDef HAL_ADCEx_Calibration_Start(ADC_HandleTypeDef*,uint32_t c,uint32_t s){CHECK(c==ADC_CALIB_OFFSET_LINEARITY&&s==ADC_SINGLE_ENDED);return result();}
HAL_StatusTypeDef HAL_ADC_ConfigChannel(ADC_HandleTypeDef*,ADC_ChannelConfTypeDef*c){CHECK(c->Rank==ADC_REGULAR_RANK_1&&c->SamplingTime==ADC_SAMPLETIME_814CYCLES&&c->SingleDiff==ADC_SINGLE_ENDED&&c->OffsetNumber==ADC_OFFSET_NONE);selected=c->Channel;return result();}
HAL_StatusTypeDef HAL_ADC_Start(ADC_HandleTypeDef*){return result();}
HAL_StatusTypeDef HAL_ADC_PollForConversion(ADC_HandleTypeDef*,uint32_t t){CHECK(t==2);return result();}
uint32_t HAL_ADC_GetValue(ADC_HandleTypeDef*){if(slow)test_now+=2;return selected==ADC_CHANNEL_VREFINT?8000:sample;}
HAL_StatusTypeDef HAL_ADC_Stop(ADC_HandleTypeDef*){return result();}
HAL_StatusTypeDef HAL_UART_Init(UART_HandleTypeDef*p){CHECK(p->Instance==USART2&&p->Init.BaudRate==115200&&p->Init.HwFlowCtl==UART_HWCONTROL_RTS_CTS&&p->Init.WordLength==UART_WORDLENGTH_8B&&p->Init.StopBits==UART_STOPBITS_1&&p->Init.Parity==UART_PARITY_NONE);return result();}
HAL_StatusTypeDef HAL_UART_DeInit(UART_HandleTypeDef*){++deinits;return result();}
HAL_StatusTypeDef HAL_UARTEx_SetTxFifoThreshold(UART_HandleTypeDef*,uint32_t t){CHECK(t==UART_TXFIFO_THRESHOLD_1_4);return result();}
HAL_StatusTypeDef HAL_UARTEx_SetRxFifoThreshold(UART_HandleTypeDef*,uint32_t t){CHECK(t==UART_RXFIFO_THRESHOLD_1_4);return result();}
HAL_StatusTypeDef HAL_UARTEx_EnableFifoMode(UART_HandleTypeDef*){return result();}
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
 std::cout<<"PASS: "<<cases<<" real transport source scenarios, "<<checks<<" assertions; HAL/types/registers mocked, numeric register semantics and physical timing untested\n";
}
