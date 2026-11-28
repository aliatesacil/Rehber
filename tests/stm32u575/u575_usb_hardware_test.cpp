#include <cassert>
#include <iostream>
#include <string>
#include <vector>
#include <algorithm>
#include "../../firmware/stm32u575/RehberU575UsbCdc/usb_hardware.cpp"
GPIO_TypeDef test_ports[8]{};
extern "C" {PCD_HandleTypeDef hpcd_USB_OTG_FS{};USBD_DescriptorsTypeDef CDC_Desc{};USBD_ClassTypeDef USBD_CDC{};}
static unsigned assertions=0,scenarios=0;
#define CHECK(x) do{assert(x);++assertions;}while(0)
static bool oscillator=false,crs=false,irq=false;static uint32_t primask=0;
static unsigned calls=0,failAt=0;static std::string sent;
static USBD_CDC_ItfTypeDef* itf=nullptr;static USBD_CDC_HandleTypeDef klass{};
static bool ok(){return ++calls!=failAt;}
uint32_t __get_PRIMASK(){return primask;}void __disable_irq(){primask=1;}void __set_PRIMASK(uint32_t p){primask=p;}void __DMB(){}
void usb_test_crs(bool on){crs=on;}
void HAL_NVIC_DisableIRQ(int n){CHECK(n==OTG_FS_IRQn);irq=false;}
void HAL_NVIC_EnableIRQ(int n){CHECK(n==OTG_FS_IRQn&&attached&&itf);irq=true;}
void HAL_NVIC_ClearPendingIRQ(int n){CHECK(n==OTG_FS_IRQn);}
void HAL_GPIO_Init(GPIO_TypeDef*p,GPIO_InitTypeDef*c){CHECK(p==GPIOA&&c->Pin==GPIO_PIN_9&&c->Mode==GPIO_MODE_INPUT&&c->Pull==GPIO_NOPULL);}
HAL_StatusTypeDef HAL_RCC_OscConfig(RCC_OscInitTypeDef*p){CHECK(p->OscillatorType==RCC_OSCILLATORTYPE_HSI48&&p->PLL.PLLState==RCC_PLL_NONE);if(!ok())return HAL_ERROR;oscillator=p->HSI48State==RCC_HSI48_ON;return HAL_OK;}
HAL_StatusTypeDef HAL_RCCEx_PeriphCLKConfig(RCC_PeriphCLKInitTypeDef*p){CHECK(p->PeriphClockSelection==RCC_PERIPHCLK_CLK48&&p->IclkClockSelection==RCC_CLK48CLKSOURCE_HSI48);return ok()?HAL_OK:HAL_ERROR;}
void HAL_RCCEx_CRSConfig(RCC_CRSInitTypeDef*p){CHECK(p->Prescaler==RCC_CRS_SYNC_DIV1&&p->Source==RCC_CRS_SYNC_SOURCE_USB&&p->ReloadValue==47999&&p->ErrorLimitValue==34&&p->HSI48CalibrationValue==32);}
void HAL_PWREx_DisableVddUSB(){}
HAL_StatusTypeDef HAL_PCD_DeInit(PCD_HandleTypeDef*){return ok()?HAL_OK:HAL_ERROR;}
void HAL_PCD_IRQHandler(PCD_HandleTypeDef*){CHECK(attached&&irq);}
extern "C" {
bool Rehber_USBFlushCdcTx(){CHECK(primask==1&&attached);if(!ok())return false;sent.clear();return true;}
USBD_StatusTypeDef USBD_Init(USBD_HandleTypeDef*p,USBD_DescriptorsTypeDef*d,uint8_t){CHECK(d==&CDC_Desc&&!irq);p->dev_state=USBD_STATE_DEFAULT;return ok()?USBD_OK:USBD_FAIL;}
USBD_StatusTypeDef USBD_RegisterClass(USBD_HandleTypeDef*,USBD_ClassTypeDef*){return ok()?USBD_OK:USBD_FAIL;}
uint8_t USBD_CDC_RegisterInterface(USBD_HandleTypeDef*,USBD_CDC_ItfTypeDef*i){itf=i;return ok()?USBD_OK:USBD_FAIL;}
USBD_StatusTypeDef USBD_Start(USBD_HandleTypeDef*p){if(!ok())return USBD_FAIL;p->pClassData=&klass;p->dev_state=USBD_STATE_CONFIGURED;itf->Init();return USBD_OK;}
USBD_StatusTypeDef USBD_Stop(USBD_HandleTypeDef*){return ok()?USBD_OK:USBD_FAIL;}
USBD_StatusTypeDef USBD_DeInit(USBD_HandleTypeDef*p){if(itf)itf->DeInit();p->pClassData=nullptr;p->dev_state=USBD_STATE_DEFAULT;return ok()?USBD_OK:USBD_FAIL;}
uint8_t USBD_CDC_SetRxBuffer(USBD_HandleTypeDef*,uint8_t*){return USBD_OK;}
uint8_t USBD_CDC_SetTxBuffer(USBD_HandleTypeDef*,uint8_t*p,uint32_t n){klass.TxBuffer=p;klass.TxLength=n;return USBD_OK;}
uint8_t USBD_CDC_ReceivePacket(USBD_HandleTypeDef*){return USBD_OK;}
uint8_t USBD_CDC_TransmitPacket(USBD_HandleTypeDef*){if(!ok())return USBD_FAIL;klass.TxState=1;sent.assign(reinterpret_cast<char*>(klass.TxBuffer),klass.TxLength);return USBD_OK;}
}
static void reset(unsigned fail=0){begun=attached=suspendPending=fault=teardownFault=seen=false;device={};klass={};itf=nullptr;oscillator=crs=irq=false;primask=0;calls=0;failAt=fail;sent.clear();resetRing();}
static void connect(uint32_t at=0){CHECK(Rehber_USBBegin());Rehber_USBPoll(at,true);CHECK(!attached&&!oscillator);Rehber_USBPoll(at+49,true);CHECK(!attached);Rehber_USBPoll(at+50,true);}
int main(){
 for(uint32_t at:{0u,UINT32_MAX-20u}){reset();connect(at);CHECK(Rehber_USBReady()&&irq&&oscillator&&crs);CHECK(!Rehber_USBBegin());uint32_t old=Rehber_USBEpoch();Rehber_USBPoll(at+51,false);CHECK(!Rehber_USBReady()&&!attached&&!irq&&!oscillator&&!crs&&Rehber_USBEpoch()>old);++scenarios;}
 for(unsigned step=1;step<=6;++step){reset(step);connect();CHECK(Rehber_USBFault()&&!Rehber_USBReady()&&!irq&&!oscillator&&!crs);Rehber_USBPoll(100,true);CHECK(Rehber_USBFault()&&!attached);Rehber_USBPoll(101,false);CHECK(!irq&&!Rehber_USBFault());Rehber_USBPoll(102,true);Rehber_USBPoll(152,true);CHECK(Rehber_USBReady()&&irq&&!Rehber_USBFault());++scenarios;}
 {reset();connect();uint8_t b[64]{};for(unsigned i=0;i<64;++i)b[i]=uint8_t(i);for(unsigned batch=0;batch<2200;++batch){uint32_t n=64;CHECK(itf->Receive(b,&n)==USBD_OK);uint8_t out[65]{};CHECK(Rehber_USBRead(out,sizeof(out))==64&&memcmp(b,out,64)==0);}CHECK(!Rehber_USBOverflow());++scenarios;}
 {reset();connect();uint8_t b[64]{};for(unsigned i=0;i<17;++i){uint32_t n=64;itf->Receive(b,&n);}CHECK(Rehber_USBOverflow());uint32_t old=Rehber_USBEpoch();Rehber_USBPoll(100,false);Rehber_USBPoll(101,true);Rehber_USBPoll(151,true);CHECK(Rehber_USBReady()&&!Rehber_USBOverflow()&&Rehber_USBEpoch()>old);++scenarios;}
 {reset();connect();uint8_t b[65]{};uint32_t n=65;CHECK(itf->Receive(b,&n)==USBD_FAIL&&Rehber_USBOverflow());++scenarios;}
 {reset();connect();uint8_t b[64]{};CHECK(Rehber_USBWrite(b,64)==64&&sent.size()==64);memset(b,42,64);CHECK(sent[0]==0&&txPacket[0]==0);CHECK(Rehber_USBWrite(b,1)==0);klass.TxState=0;CHECK(Rehber_USBWrite(b,65)==0);primask=1;CHECK(Rehber_USBWrite(b,1)==1&&primask==1);++scenarios;}
 {reset();connect();uint8_t b[7]{};CHECK(itf->Control(CDC_GET_LINE_CODING,b,7)==USBD_OK&&b[6]==8);CHECK(itf->Control(CDC_SET_LINE_CODING,b,6)==USBD_FAIL);CHECK(itf->Control(CDC_GET_LINE_CODING,nullptr,7)==USBD_FAIL);++scenarios;}
 {reset();connect();uint8_t b[1]{};device.dev_state=USBD_STATE_SUSPENDED;CHECK(!Rehber_USBReady()&&Rehber_USBRead(b,1)==0&&Rehber_USBWrite(b,1)==0);device.dev_state=USBD_STATE_CONFIGURED;CHECK(Rehber_USBReady());++scenarios;}
 {reset();connect();failAt=calls+1;uint8_t b=3;CHECK(Rehber_USBWrite(&b,1)==0);CHECK(klass.TxState==0);CHECK(Rehber_USBWrite(&b,1)==1);++scenarios;}
 {reset();connect();fault=true;Rehber_USBPoll(100,true);CHECK(!attached&&!irq&&!oscillator&&!crs);++scenarios;}
 for(bool resumeEarly:{false,true}){reset();connect();uint8_t b=1;CHECK(Rehber_USBWrite(&b,1)==1);uint32_t old=Rehber_USBEpoch();Rehber_USBOnSuspend();device.dev_state=resumeEarly?USBD_STATE_CONFIGURED:USBD_STATE_SUSPENDED;CHECK(!Rehber_USBReady()&&Rehber_USBEpoch()>old);Rehber_USBPoll(100,true);CHECK(!suspendPending&&klass.TxState==0&&sent.empty());device.dev_state=USBD_STATE_CONFIGURED;CHECK(Rehber_USBReady()&&Rehber_USBWrite(&b,1)==1);++scenarios;}
 {reset();connect();Rehber_USBOnSuspend();failAt=calls+1;Rehber_USBPoll(100,true);CHECK(Rehber_USBFault()&&!attached&&!irq&&!oscillator);Rehber_USBPoll(101,false);CHECK(!Rehber_USBFault());Rehber_USBPoll(102,true);Rehber_USBPoll(152,true);CHECK(Rehber_USBReady());++scenarios;}
 for(unsigned offset:{1u,2u,3u}){reset();connect();failAt=calls+offset;Rehber_USBPoll(100,false);CHECK(Rehber_USBFault()&&!Rehber_USBReady()&&!attached&&!irq&&!crs);failAt=0;Rehber_USBPoll(101,false);CHECK(Rehber_USBFault());Rehber_USBPoll(102,true);Rehber_USBPoll(152,true);CHECK(Rehber_USBFault()&&!attached&&!Rehber_USBReady());++scenarios;}
 {reset();connect();device.dev_state=USBD_STATE_DEFAULT;device.pClassData=nullptr;Rehber_USBOnSuspend();CHECK(!suspendPending);Rehber_USBPoll(100,true);CHECK(!Rehber_USBFault()&&irq);++scenarios;}
 std::cout<<"PASS: "<<scenarios<<" actual USB hardware source scenarios, "<<assertions<<" assertions; ST middleware/HAL/IRQ effects mocked, no enumeration/silicon/clock test\n";
}
