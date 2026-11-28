#include "BridgeMeasurement.h"
#include "InputRawPolicy.h"
#include "InputHallParkPolicy.h"
#include "BoardPins.h"
#include "TransportHardware.h"
#include "RailConversion.h"
#include "CameraControlHardware.h"
#include "LidHardware.h"
#include "LidCircuitPins.h"
#include "stm32u5xx_ll_adc.h"
#include "MotionHardware.h"
#include "HealthAdcHardware.h"
#include "BoardStartup.h"
#include "VitalsHardware.h"
static I2C_HandleTypeDef bus;
static ADC_HandleTypeDef adc;
static UART_HandleTypeDef uart;
static bool initialized=false,uart_active=false,transportAttempted=false;
static bool motionTransaction=false,adcTransaction=false,adcPoisoned=false;
static bool cameraTransaction=false,lidTransaction=false,lidAuthorized=false,inputRawAuthorized=false;

static void af(RehberPin p,uint32_t mode){GPIO_InitTypeDef c={};c.Pin=p.mask;c.Mode=mode;c.Pull=GPIO_NOPULL;c.Speed=GPIO_SPEED_FREQ_LOW;c.Alternate=p.af;HAL_GPIO_Init(p.port,&c);}
static bool low(RehberPin p){HAL_GPIO_WritePin(p.port,p.mask,GPIO_PIN_RESET);GPIO_InitTypeDef c={};c.Pin=p.mask;c.Mode=GPIO_MODE_OUTPUT_PP;c.Pull=GPIO_NOPULL;c.Speed=GPIO_SPEED_FREQ_LOW;HAL_GPIO_Init(p.port,&c);return HAL_GPIO_ReadPin(p.port,p.mask)==GPIO_PIN_RESET;}
struct AdcLegacyLease {
 AdcLegacyLease(){adcTransaction=true;}
 ~AdcLegacyLease(){adcTransaction=false;}
};
static bool adc_sample(uint32_t channel,uint16_t& raw){
 if(__get_IPSR()!=0||adcTransaction||adcPoisoned)return false;
 AdcLegacyLease lease;

 ADC_ChannelConfTypeDef c={};c.Channel=channel;c.Rank=ADC_REGULAR_RANK_1;c.SamplingTime=ADC_SAMPLETIME_814CYCLES;c.SingleDiff=ADC_SINGLE_ENDED;c.OffsetNumber=ADC_OFFSET_NONE;
 if(HAL_ADC_ConfigChannel(&adc,&c)!=HAL_OK)return false;
 uint32_t sum=0;
 for(unsigned i=0;i<4;++i){
  if(HAL_ADC_Start(&adc)!=HAL_OK){if(HAL_ADC_Stop(&adc)!=HAL_OK||(adc.Instance->CR&(ADC_CR_ADSTART|ADC_CR_JADSTART)))adcPoisoned=true;return false;}
  bool ok=HAL_ADC_PollForConversion(&adc,2)==HAL_OK;uint32_t v=ok?HAL_ADC_GetValue(&adc):16383;
  const bool stopped=HAL_ADC_Stop(&adc)==HAL_OK&&!(adc.Instance->CR&(ADC_CR_ADSTART|ADC_CR_JADSTART));if(!stopped)adcPoisoned=true;
  if(!stopped||!ok||v>=16383)return false;
  sum+=v;
 }
 raw=uint16_t((sum+2)/4);return true;
}
extern "C" uint32_t Rehber_TransportNow(void){return HAL_GetTick();}
extern "C" bool Rehber_TransportBegin(void){
 if(initialized||transportAttempted||__get_IPSR()!=0||SystemCoreClock!=160000000U||!Rehber_BoardStartupReady())return false;
 transportAttempted=true;
 RCC_PeriphCLKInitTypeDef clock={};clock.PeriphClockSelection=RCC_PERIPHCLK_I2C1|RCC_PERIPHCLK_USART2|RCC_PERIPHCLK_ADCDAC;
 clock.I2c1ClockSelection=RCC_I2C1CLKSOURCE_PCLK1;clock.Usart2ClockSelection=RCC_USART2CLKSOURCE_PCLK1;clock.AdcDacClockSelection=RCC_ADCDACCLKSOURCE_SYSCLK;
 if(HAL_RCCEx_PeriphCLKConfig(&clock)!=HAL_OK)return false;
 __HAL_RCC_I2C1_CLK_ENABLE();__HAL_RCC_ADC12_CLK_ENABLE();
 af(REHBER_PWR_SCL,GPIO_MODE_AF_OD);af(REHBER_PWR_SDA,GPIO_MODE_AF_OD);
 bus.Instance=I2C1;bus.Init.Timing=0xF0F8313BU; /* PCLK160MHz,PRESC16,6us low/5us high,1.6us setup/0.8us hold. */
 bus.Init.AddressingMode=I2C_ADDRESSINGMODE_7BIT;bus.Init.DualAddressMode=I2C_DUALADDRESS_DISABLE;
 bus.Init.OwnAddress2Masks=I2C_OA2_NOMASK;bus.Init.GeneralCallMode=I2C_GENERALCALL_DISABLE;bus.Init.NoStretchMode=I2C_NOSTRETCH_DISABLE;
 if(HAL_I2C_Init(&bus)!=HAL_OK||HAL_I2CEx_ConfigAnalogFilter(&bus,I2C_ANALOGFILTER_ENABLE)!=HAL_OK||HAL_I2CEx_ConfigDigitalFilter(&bus,0)!=HAL_OK)return false;
 adc.Instance=ADC1;adc.Init.ClockPrescaler=ADC_CLOCK_ASYNC_DIV8;adc.Init.Resolution=ADC_RESOLUTION_14B;
 adc.Init.ScanConvMode=ADC_SCAN_DISABLE;adc.Init.EOCSelection=ADC_EOC_SINGLE_CONV;adc.Init.NbrOfConversion=1;
 adc.Init.ExternalTrigConv=ADC_SOFTWARE_START;adc.Init.ExternalTrigConvEdge=ADC_EXTERNALTRIGCONVEDGE_NONE;
 adc.Init.ConversionDataManagement=ADC_CONVERSIONDATA_DR;adc.Init.Overrun=ADC_OVR_DATA_PRESERVED;
 if(HAL_ADC_Init(&adc)!=HAL_OK||HAL_ADCEx_Calibration_Start(&adc,ADC_CALIB_OFFSET_LINEARITY,ADC_SINGLE_ENDED)!=HAL_OK)return false;
 initialized=true;return true;
}
extern "C" bool Rehber_EndpointOutput(RehberEndpoint ep,bool high){
 if(!initialized)return false;
 RehberPin pin;
 switch(ep){case REHBER_EP_BUCK:pin=REHBER_BB_EN;break;case REHBER_EP_MAIN:pin=REHBER_NRF_MAIN_REQ;break;case REHBER_EP_IOX_RESET:pin=REHBER_IOX_RESET_N;break;default:return false;}
 HAL_GPIO_WritePin(pin.port,pin.mask,high?GPIO_PIN_SET:GPIO_PIN_RESET);
 const uint32_t at=HAL_GetTick();
 for(unsigned i=0;i<10000;++i){if((HAL_GPIO_ReadPin(pin.port,pin.mask)==GPIO_PIN_SET)==high)return true;if(uint32_t(HAL_GetTick()-at)>=2)break;}
 return false; /* Leave power state to the controller; never cut other rails. */
}
extern "C" bool Rehber_EndpointInput(RehberEndpoint ep,bool*out){if(!initialized||!out||ep!=REHBER_EP_MAIN_PG)return false;*out=HAL_GPIO_ReadPin(REHBER_NRF_MAIN_PG.port,REHBER_NRF_MAIN_PG.mask)==GPIO_PIN_SET;return true;}
extern "C" bool Rehber_RegisterWrite(uint8_t address,uint8_t reg,uint8_t value){return !inputRawAuthorized&&initialized&&__get_IPSR()==0&&!motionTransaction&&!cameraTransaction&&!lidTransaction&&(address==0x20||address==0x75)&&HAL_I2C_Mem_Write(&bus,uint16_t(address)<<1,reg,I2C_MEMADD_SIZE_8BIT,&value,1,2)==HAL_OK;}
extern "C" bool Rehber_RegisterRead(uint8_t address,uint8_t reg,uint8_t*out){return !inputRawAuthorized&&initialized&&out&&__get_IPSR()==0&&!motionTransaction&&!cameraTransaction&&!lidTransaction&&(address==0x20||address==0x75)&&HAL_I2C_Mem_Read(&bus,uint16_t(address)<<1,reg,I2C_MEMADD_SIZE_8BIT,out,1,2)==HAL_OK;}
extern "C" bool Rehber_CameraRegisterRead16(uint16_t reg,uint8_t*out){
 if(inputRawAuthorized||!initialized||!out||motionTransaction||cameraTransaction||lidTransaction||!Rehber_CameraControlAuthorized())return false;
 if(HAL_I2C_GetState(&bus)!=HAL_I2C_STATE_READY||__HAL_I2C_GET_FLAG(&bus,I2C_FLAG_BUSY)){Rehber_CameraControlFailed();return false;}
 cameraTransaction=true;uint8_t value=0;
 const bool ok=HAL_I2C_Mem_Read(&bus,0x3c<<1,reg,I2C_MEMADD_SIZE_16BIT,&value,1,5)==HAL_OK;
 cameraTransaction=false;
 if(!ok){Rehber_CameraControlFailed();return false;}
 if(!Rehber_CameraControlAuthorized())return false;
 *out=value;return true;
}
extern "C" bool Rehber_CameraRegisterWrite16(uint16_t reg,uint8_t value){
 if(inputRawAuthorized||!initialized||motionTransaction||cameraTransaction||lidTransaction||!Rehber_CameraControlAuthorized())return false;
 if(HAL_I2C_GetState(&bus)!=HAL_I2C_STATE_READY||__HAL_I2C_GET_FLAG(&bus,I2C_FLAG_BUSY)){Rehber_CameraControlFailed();return false;}
 cameraTransaction=true;
 const bool ok=HAL_I2C_Mem_Write(&bus,0x3c<<1,reg,I2C_MEMADD_SIZE_16BIT,&value,1,5)==HAL_OK;
 cameraTransaction=false;
 if(!ok)Rehber_CameraControlFailed();
 return ok&&Rehber_CameraControlAuthorized();
}
extern "C" bool Rehber_RailMillivolts(unsigned channel,uint16_t*out){
 if(!initialized||!out||(channel!=15&&channel!=16&&channel!=17))return false;
 uint16_t reference=0,signal=0;uint32_t at=HAL_GetTick();
 uint32_t ch=channel==15?ADC_CHANNEL_15:channel==16?ADC_CHANNEL_16:ADC_CHANNEL_17;
 if(!adc_sample(ADC_CHANNEL_VREFINT,reference)||!adc_sample(ch,signal)||uint32_t(HAL_GetTick()-at)>5)return false;
 return Rehber_ConvertRail14(rehber::health::readFactoryReference14(reinterpret_cast<const volatile uint8_t*>(VREFINT_CAL_ADDR)),reference,signal,out);
}
extern "C" bool Rehber_UartLow(void){
 if(!initialized)return false;
 bool ok=true;
 if(uart_active){ok=HAL_UART_DeInit(&uart)==HAL_OK;uart_active=false;}
 __HAL_RCC_USART2_CLK_DISABLE();bool tx=low(REHBER_HOST_TX),rts=low(REHBER_HOST_RTS);
 GPIO_InitTypeDef c={};c.Mode=GPIO_MODE_INPUT;c.Pull=GPIO_NOPULL;
 c.Pin=REHBER_HOST_RX.mask;HAL_GPIO_Init(REHBER_HOST_RX.port,&c);c.Pin=REHBER_HOST_CTS.mask;HAL_GPIO_Init(REHBER_HOST_CTS.port,&c);
 return ok&&tx&&rts;
}
extern "C" bool Rehber_UartBegin(void){
 if(!initialized||uart_active)return false;
 __HAL_RCC_USART2_CLK_ENABLE();
 af(REHBER_HOST_TX,GPIO_MODE_AF_PP);af(REHBER_HOST_RX,GPIO_MODE_AF_PP);af(REHBER_HOST_CTS,GPIO_MODE_AF_PP);af(REHBER_HOST_RTS,GPIO_MODE_AF_PP);
 uart.Instance=USART2;uart.Init.BaudRate=115200;uart.Init.WordLength=UART_WORDLENGTH_8B;uart.Init.StopBits=UART_STOPBITS_1;uart.Init.Parity=UART_PARITY_NONE;
 uart.Init.Mode=UART_MODE_TX_RX;uart.Init.HwFlowCtl=UART_HWCONTROL_RTS_CTS;uart.Init.OverSampling=UART_OVERSAMPLING_16;uart.Init.OneBitSampling=UART_ONE_BIT_SAMPLE_DISABLE;uart.Init.ClockPrescaler=UART_PRESCALER_DIV1;
 if(HAL_UART_Init(&uart)!=HAL_OK){HAL_UART_DeInit(&uart);Rehber_UartLow();return false;}
 uart_active=true;
 if(HAL_UARTEx_SetTxFifoThreshold(&uart,UART_TXFIFO_THRESHOLD_1_4)!=HAL_OK||HAL_UARTEx_SetRxFifoThreshold(&uart,UART_RXFIFO_THRESHOLD_1_4)!=HAL_OK||HAL_UARTEx_EnableFifoMode(&uart)!=HAL_OK||!Rehber_UartClearRx()){Rehber_UartLow();return false;}
 return true;
}
static bool uart_error(void){return (USART2->ISR&(USART_ISR_ORE|USART_ISR_NE|USART_ISR_FE|USART_ISR_PE))!=0;}
extern "C" bool Rehber_UartClearRx(void){
 if(!initialized||!uart_active)return false;
 USART2->RQR=USART_RQR_RXFRQ;USART2->ICR=USART_ICR_ORECF|USART_ICR_NECF|USART_ICR_FECF|USART_ICR_PECF;
 return !(USART2->ISR&USART_ISR_RXNE_RXFNE)&&!uart_error();
}
extern "C" int Rehber_UartTransmit(const uint8_t*p,size_t n){
 if(!initialized||!uart_active||!p||!n||n>96||uart_error())return -1;
 size_t sent=0;while(sent<n&&(USART2->ISR&USART_ISR_TXE_TXFNF))USART2->TDR=p[sent++];return int(sent);
}
extern "C" int Rehber_UartReceive(uint8_t*p,size_t n){
 if(!initialized||!uart_active||!p||!n||n>128||uart_error())return -1;
 size_t used=0;while(used<n&&(USART2->ISR&USART_ISR_RXNE_RXFNE)){p[used++]=uint8_t(USART2->RDR);if(uart_error())return -1;}return int(used);
}

extern "C" bool Rehber_LidTransportAuthorize(bool active){
 if(active&&inputRawAuthorized)return false;
 if(!initialized||__get_IPSR()!=0||motionTransaction||lidTransaction||cameraTransaction)return false;
 lidAuthorized=active;return true;
}
static bool lidBusReady(){return initialized&&lidAuthorized&&__get_IPSR()==0&&!motionTransaction&&!lidTransaction&&!cameraTransaction&&HAL_I2C_GetState(&bus)==HAL_I2C_STATE_READY&&!__HAL_I2C_GET_FLAG(&bus,I2C_FLAG_BUSY);}
extern "C" bool Rehber_LidRegisterRead(uint8_t reg,uint8_t* out,unsigned count){
 if(!out||count<1||count>7||reg>0x1b||reg+count>0x1c||!lidBusReady())return false;
 lidTransaction=true;bool ok=HAL_I2C_Mem_Read(&bus,0x35<<1,reg,I2C_MEMADD_SIZE_8BIT,out,uint16_t(count),2)==HAL_OK;lidTransaction=false;return ok&&lidAuthorized;
}
extern "C" bool Rehber_LidRegisterWrite(uint8_t reg,uint8_t value){
 if(!(reg<=0x0b||reg==0x81||reg==0x18)||(reg==0x81&&value!=0)||!lidBusReady())return false;
 lidTransaction=true;bool ok=HAL_I2C_Mem_Write(&bus,0x35<<1,reg,I2C_MEMADD_SIZE_8BIT,&value,1,2)==HAL_OK;lidTransaction=false;return ok&&lidAuthorized;
}
extern "C" bool Rehber_LidElectricalRead(RehberLidElectrical* out){
 if(!initialized||!lidAuthorized||__get_IPSR()!=0||!out||motionTransaction||lidTransaction||cameraTransaction||!(GPIOC->ODR&GPIO_PIN_5)||((GPIOC->MODER>>10)&3)!=1)return false;
 for(unsigned bit=0;bit<3;bit++)if(((GPIOC->MODER>>(bit*2))&3)!=3||((GPIOC->PUPDR>>(bit*2))&3))return false;
 uint16_t ref=0,current=0,pre=0,post=0;uint32_t at=HAL_GetTick();
 if(!adc_sample(ADC_CHANNEL_VREFINT,ref)||!adc_sample(ADC_CHANNEL_1,current)||!adc_sample(ADC_CHANNEL_2,pre)||!adc_sample(ADC_CHANNEL_3,post)||uint32_t(HAL_GetTick()-at)>8||!ref)return false;
 uint32_t factory=rehber::health::readFactoryReference14(reinterpret_cast<const volatile uint8_t*>(VREFINT_CAL_ADDR));if(!factory||factory>=16383)return false;
 float vdda=float(factory)*3000.f/float(ref);if(vdda<2700.f||vdda>3600.f)return false;
 float gain=rehber::lid::board::railAdcGain,igain=rehber::lid::board::currentAdcVPerA;
 float i=float(current)*vdda/16383.f/igain,p=float(pre)*vdda/16383.f/gain,q=float(post)*vdda/16383.f/gain;
 if(i>5000.f||p>6000.f||q>6000.f)return false;
 *out={uint16_t(i+.5f),uint16_t(p+.5f),uint16_t(q+.5f),at};return true;
}

namespace {
class Stm32MotionBus final:public rehber::health::MotionBusBackend {
 public:
 bool ready()const override{return !inputRawAuthorized&&initialized&&__get_IPSR()==0&&!motionTransaction&&!lidTransaction&&!cameraTransaction&&HAL_I2C_GetState(&bus)==HAL_I2C_STATE_READY&&!__HAL_I2C_GET_FLAG(&bus,I2C_FLAG_BUSY);}
 uint32_t nowMs()const override{return HAL_GetTick();}
 bool read(uint8_t reg,uint8_t* bytes,size_t count)override{
  if(!ready())return false;
  motionTransaction=true;
  const bool ok=HAL_I2C_Mem_Read(&bus,0x19<<1,reg,I2C_MEMADD_SIZE_8BIT,bytes,uint16_t(count),2)==HAL_OK;
  motionTransaction=false;return ok;
 }
 bool write(uint8_t reg,uint8_t value)override{
  if(!ready())return false;
  motionTransaction=true;
  const bool ok=HAL_I2C_Mem_Write(&bus,0x19<<1,reg,I2C_MEMADD_SIZE_8BIT,&value,1,2)==HAL_OK;
  motionTransaction=false;return ok;
 }
};
Stm32MotionBus motionBusBackend;
rehber::health::MotionBusAccess motionBus(motionBusBackend);
}
bool Rehber_MotionRegisterRead(const rehber::health::MotionGrant& grant,uint8_t reg,uint8_t* bytes,size_t count){return motionBus.read(grant,reg,bytes,count);}
bool Rehber_MotionRegisterWrite(const rehber::health::MotionGrant& grant,uint8_t reg,uint8_t value){return motionBus.write(grant,reg,value);}

// Health monitoring is a separate client of the SAME ADC1 handle. Each poll
// holds one lease across a dummy+retained conversion pair, with finite polls
// and STOP even on failed start. Other clients may switch channels between polls.
bool Rehber_HealthAdcAvailable(){
 return initialized&&__get_IPSR()==0&&!adcTransaction&&!adcPoisoned&&__HAL_RCC_ADC12_IS_CLK_ENABLED()&&Rehber_HealthAdcPinsReady()&&
  !(adc.Instance->CR&(ADC_CR_ADSTART|ADC_CR_JADSTART))&&
  !(HAL_ADC_GetState(&adc)&(HAL_ADC_STATE_REG_BUSY|HAL_ADC_STATE_INJ_BUSY|HAL_ADC_STATE_ERROR_INTERNAL|HAL_ADC_STATE_ERROR_CONFIG|HAL_ADC_STATE_ERROR_DMA));
}
uint16_t Rehber_HealthAdcFactory14(){return initialized&&__get_IPSR()==0?uint16_t(rehber::health::readFactoryReference14(reinterpret_cast<const volatile uint8_t*>(VREFINT_CAL_ADDR))):0;}
namespace {
class HealthAdcOps {
 public:
 bool lock(){if(!Rehber_HealthAdcAvailable())return false;adcTransaction=true;return true;}
 void unlock(){adcTransaction=false;}
 void poison(){adcPoisoned=true;}
 uint32_t nowMs()const{return HAL_GetTick();}
 bool configure(rehber::health::RailInput input){
  ADC_ChannelConfTypeDef c={};
  c.Channel=input==rehber::health::RailInput::Reference?ADC_CHANNEL_VREFINT:input==rehber::health::RailInput::Logic?ADC_CHANNEL_10:ADC_CHANNEL_12;
  c.Rank=ADC_REGULAR_RANK_1;c.SamplingTime=ADC_SAMPLETIME_814CYCLES;c.SingleDiff=ADC_SINGLE_ENDED;c.OffsetNumber=ADC_OFFSET_NONE;
  return HAL_ADC_ConfigChannel(&adc,&c)==HAL_OK;
 }
 bool start(){return HAL_ADC_Start(&adc)==HAL_OK;}
 bool wait(){return HAL_ADC_PollForConversion(&adc,2)==HAL_OK;}
 uint32_t value(){return HAL_ADC_GetValue(&adc);}
 bool stop(){return HAL_ADC_Stop(&adc)==HAL_OK&&!(adc.Instance->CR&(ADC_CR_ADSTART|ADC_CR_JADSTART));}
 bool stillValid()const{return initialized&&__get_IPSR()==0&&!adcPoisoned&&__HAL_RCC_ADC12_IS_CLK_ENABLED()&&Rehber_HealthAdcPinsReady()&&!(HAL_ADC_GetState(&adc)&(HAL_ADC_STATE_REG_BUSY|HAL_ADC_STATE_INJ_BUSY|HAL_ADC_STATE_ERROR_INTERNAL|HAL_ADC_STATE_ERROR_CONFIG|HAL_ADC_STATE_ERROR_DMA));}
};
}
bool Rehber_HealthAdcSample(rehber::health::RailInput input,uint16_t& raw){HealthAdcOps ops;return rehber::health::singleHealthAdc(ops,input,raw);}

// Uses the SAME bus and existing transaction guard. Never takes lid authorization
// from a Hall/motion session, and never writes a power GPIO or servo register.
static bool inputQuietBusReady(){
 return initialized&&__get_IPSR()==0&&__get_PRIMASK()==0&&__get_BASEPRI()==0&&__get_FAULTMASK()==0&&!lidAuthorized&&!motionTransaction&&!lidTransaction&&!cameraTransaction&&
  Rehber_LidHardwareQuiet()&&HAL_I2C_GetState(&bus)==HAL_I2C_STATE_READY&&!__HAL_I2C_GET_FLAG(&bus,I2C_FLAG_BUSY);
}
extern "C" bool Rehber_InputHallParkBusReady(){return !inputRawAuthorized&&inputQuietBusReady();}
extern "C" bool Rehber_InputHallParkRead(uint8_t address,uint8_t reg,uint8_t* out,unsigned count){
 if(!out||!rehber::lid::inputParkReadAllowed(address,reg,count)||!Rehber_InputHallParkBusReady())return false;
 uint8_t value[3]{};lidTransaction=true;
 bool ok=HAL_I2C_Mem_Read(&bus,uint16_t(address)<<1,reg,I2C_MEMADD_SIZE_8BIT,value,uint16_t(count),2)==HAL_OK;
 lidTransaction=false;if(!ok||!Rehber_InputHallParkBusReady())return false;
 for(unsigned i=0;i<count;++i){out[i]=value[i];}
 return true;
}
extern "C" bool Rehber_InputHallParkWrite(uint8_t address,uint8_t reg,uint8_t value){
 if(!rehber::lid::inputParkWriteAllowed(address,reg,value)||!Rehber_InputHallParkBusReady())return false;
 lidTransaction=true;bool ok=HAL_I2C_Mem_Write(&bus,uint16_t(address)<<1,reg,I2C_MEMADD_SIZE_8BIT,&value,1,2)==HAL_OK;
 lidTransaction=false;return ok&&Rehber_InputHallParkBusReady();
}

// Raw acquisition shares the existing I2C1 object and lidTransaction flag.
// Quiet diagnostic grant only: it cannot overlap a live lid motion lease.
extern "C" bool Rehber_InputRawAuthorize(bool enabled){
 if(__get_IPSR()!=0)return false;
 if(!enabled){if(lidTransaction)return false;inputRawAuthorized=false;return true;}
 if(inputRawAuthorized||!Rehber_InputHallParkBusReady())return false;
 inputRawAuthorized=true;return true;
}
extern "C" bool Rehber_InputRawBusReady(){return inputRawAuthorized&&inputQuietBusReady();}
extern "C" bool Rehber_InputRawRead(uint8_t address,uint8_t reg,uint8_t* out,unsigned count){
 if(!out||!rehber::sensor::inputRawReadAllowed(address,reg,count)||!Rehber_InputRawBusReady())return false;
 uint8_t bytes[7]{};lidTransaction=true;
 bool ok=HAL_I2C_Mem_Read(&bus,uint16_t(address)<<1,reg,I2C_MEMADD_SIZE_8BIT,bytes,uint16_t(count),2)==HAL_OK;
 lidTransaction=false;if(!ok||!Rehber_InputRawBusReady())return false;
 for(unsigned i=0;i<count;++i)out[i]=bytes[i];
 return true;
}
extern "C" bool Rehber_InputRawWrite(uint8_t address,uint8_t reg,uint8_t value){
 if(!rehber::sensor::inputRawWriteAllowed(address,reg,value)||!Rehber_InputRawBusReady())return false;
 lidTransaction=true;bool ok=HAL_I2C_Mem_Write(&bus,uint16_t(address)<<1,reg,I2C_MEMADD_SIZE_8BIT,&value,1,2)==HAL_OK;
 lidTransaction=false;return ok&&Rehber_InputRawBusReady();
}

// Bridge rail scan shares the sole ADC1 handle and the SAME adcTransaction /
// adcPoisoned latches with every legacy health/lid/nRF ADC client.
namespace {
class BridgeAdcOps {
 public:
 bool lock(){if(!Rehber_HealthAdcAvailable()||!Rehber_BridgePinsReady()||!Rehber_BridgeMonitorAllow())return false;adcTransaction=true;return true;}
 void unlock(){adcTransaction=false;}void poison(){adcPoisoned=true;}
 uint32_t now()const{return HAL_GetTick();}uint16_t factory(){return Rehber_HealthAdcFactory14();}
 bool configure(unsigned input){
  if(input>3)return false;
  ADC_ChannelConfTypeDef c={};c.Channel=input==0||input==3?ADC_CHANNEL_VREFINT:input==1?ADC_CHANNEL_9:ADC_CHANNEL_11;
  c.Rank=ADC_REGULAR_RANK_1;c.SamplingTime=ADC_SAMPLETIME_814CYCLES;c.SingleDiff=ADC_SINGLE_ENDED;c.OffsetNumber=ADC_OFFSET_NONE;
  return HAL_ADC_ConfigChannel(&adc,&c)==HAL_OK;
 }
 bool start(){return HAL_ADC_Start(&adc)==HAL_OK;}bool wait(){return HAL_ADC_PollForConversion(&adc,2)==HAL_OK;}uint32_t value(){return HAL_ADC_GetValue(&adc);}
 bool stop(){return HAL_ADC_Stop(&adc)==HAL_OK&&!(adc.Instance->CR&(ADC_CR_ADSTART|ADC_CR_JADSTART));}
 bool live()const{return initialized&&__get_IPSR()==0&&!adcPoisoned&&__HAL_RCC_ADC12_IS_CLK_ENABLED()&&Rehber_BridgePinsReady()&&Rehber_BridgeMonitorAllow()&&!(HAL_ADC_GetState(&adc)&(HAL_ADC_STATE_REG_BUSY|HAL_ADC_STATE_INJ_BUSY|HAL_ADC_STATE_ERROR_INTERNAL|HAL_ADC_STATE_ERROR_CONFIG|HAL_ADC_STATE_ERROR_DMA));}
};
}
extern "C" bool Rehber_BridgeAdcSnapshot(BridgeAdcRaw* out){
 if(!out)return false;
 *out={};BridgeAdcOps io;return bridgeAdcScan(io,*out);
}
