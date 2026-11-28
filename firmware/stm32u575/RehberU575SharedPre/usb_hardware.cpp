#include "UsbHardware.h"
#include "BoardPins.h"
extern "C" {
#include "usbd_core.h"
#include "usbd_cdc.h"
#include "usbd_desc.h"
extern PCD_HandleTypeDef hpcd_USB_OTG_FS;
bool Rehber_USBFlushCdcTx(void);
}
namespace {
USBD_HandleTypeDef device{};
uint8_t rxPacket[64],txPacket[64],ring[1024];
volatile uint16_t head=0,tail=0;volatile uint32_t epoch=0;volatile bool overflow=false;
volatile bool attached=false,suspendPending=false;
bool begun=false,fault=false,teardownFault=false,seen=false;uint32_t seenAt=0;
uint32_t lock(){uint32_t p=__get_PRIMASK();__disable_irq();return p;}
void unlock(uint32_t p){__set_PRIMASK(p);}
void resetRing(){head=tail=0;overflow=false;++epoch;}
bool clockOn(){
 RCC_OscInitTypeDef o{};o.OscillatorType=RCC_OSCILLATORTYPE_HSI48;o.HSI48State=RCC_HSI48_ON;o.PLL.PLLState=RCC_PLL_NONE;
 if(HAL_RCC_OscConfig(&o)!=HAL_OK)return false;
 RCC_PeriphCLKInitTypeDef k{};k.PeriphClockSelection=RCC_PERIPHCLK_CLK48;k.IclkClockSelection=RCC_CLK48CLKSOURCE_HSI48;
 if(HAL_RCCEx_PeriphCLKConfig(&k)!=HAL_OK)return false;
 __HAL_RCC_CRS_CLK_ENABLE();RCC_CRSInitTypeDef c{};c.Prescaler=RCC_CRS_SYNC_DIV1;c.Source=RCC_CRS_SYNC_SOURCE_USB;c.Polarity=RCC_CRS_SYNC_POLARITY_RISING;c.ReloadValue=__HAL_RCC_CRS_RELOADVALUE_CALCULATE(48000000,1000);c.ErrorLimitValue=34;c.HSI48CalibrationValue=32;HAL_RCCEx_CRSConfig(&c);return true;
}
void clockOff(){
 __HAL_RCC_CRS_CLK_DISABLE();HAL_PWREx_DisableVddUSB();
 RCC_OscInitTypeDef o{};o.OscillatorType=RCC_OSCILLATORTYPE_HSI48;o.HSI48State=RCC_HSI48_OFF;o.PLL.PLLState=RCC_PLL_NONE;
 if(HAL_RCC_OscConfig(&o)!=HAL_OK){fault=true;teardownFault=true;}
}
int8_t init(){resetRing();USBD_CDC_SetRxBuffer(&device,rxPacket);USBD_CDC_SetTxBuffer(&device,txPacket,0);return USBD_OK;}
int8_t deinit(){resetRing();return USBD_OK;}
int8_t control(uint8_t cmd,uint8_t* p,uint16_t len){
 static uint8_t coding[7]={0x00,0xC2,0x01,0,0,0,8}; //1152008N1; no hardware UART reconfiguration
 if(cmd==CDC_SET_LINE_CODING||cmd==CDC_GET_LINE_CODING){if(!p||len!=7)return USBD_FAIL;if(cmd==CDC_SET_LINE_CODING)memcpy(coding,p,7);else memcpy(p,coding,7);}
 return USBD_OK;
}
int8_t receive(uint8_t* p,uint32_t* n){
 if(!p||!n||*n>64){overflow=true;return USBD_FAIL;}
 const uint16_t used=uint16_t(head-tail);
 if(*n>sizeof(ring)-used)overflow=true;
 else if(!overflow){for(uint32_t i=0;i<*n;++i)ring[(head+i)%sizeof(ring)]=p[i];__DMB();head=uint16_t(head+*n);}
 USBD_CDC_SetRxBuffer(&device,rxPacket);return int8_t(USBD_CDC_ReceivePacket(&device));
}
int8_t transmitted(uint8_t*,uint32_t*,uint8_t){return USBD_OK;}
USBD_CDC_ItfTypeDef interface{init,deinit,control,receive,transmitted};
void detach(){
 HAL_NVIC_DisableIRQ(OTG_FS_IRQn);HAL_NVIC_ClearPendingIRQ(OTG_FS_IRQn);
 if(attached){if(USBD_Stop(&device)!=USBD_OK){fault=true;teardownFault=true;}if(USBD_DeInit(&device)!=USBD_OK){fault=true;teardownFault=true;}}
 attached=false;clockOff();resetRing();
}
bool attach(){
 if(!clockOn()){clockOff();return false;}
 if(USBD_Init(&device,&CDC_Desc,DEVICE_FS)!=USBD_OK){HAL_PCD_DeInit(&hpcd_USB_OTG_FS);clockOff();return false;}
 attached=true;
 if(USBD_RegisterClass(&device,&USBD_CDC)!=USBD_OK||USBD_CDC_RegisterInterface(&device,&interface)!=USBD_OK||USBD_Start(&device)!=USBD_OK){detach();return false;}
 HAL_NVIC_ClearPendingIRQ(OTG_FS_IRQn);HAL_NVIC_EnableIRQ(OTG_FS_IRQn);return true;
}
}
extern "C" void Rehber_USBOnSuspend(){if(attached){resetRing();if(device.dev_state==USBD_STATE_CONFIGURED&&device.pClassData)suspendPending=true;}}
extern "C" void OTG_FS_IRQHandler(){if(attached)HAL_PCD_IRQHandler(&hpcd_USB_OTG_FS);}
extern "C" bool Rehber_USBBegin(){if(begun)return false;begun=true;HAL_NVIC_DisableIRQ(OTG_FS_IRQn);GPIO_InitTypeDef c{};c.Pin=REHBER_USB_VBUS_N.mask;c.Mode=GPIO_MODE_INPUT;c.Pull=GPIO_NOPULL;HAL_GPIO_Init(REHBER_USB_VBUS_N.port,&c);return true;}
extern "C" void Rehber_USBPoll(uint32_t now,bool present){
 if(!begun)return;
 // Disconnect is immediate; only attach is debounced. Unplugging clears a recoverable
 // attach or suspend-flush fault while preserving any detach/clockOff hardware teardown fault.
 if(!present){seen=false;suspendPending=false;if(attached)detach();if(!teardownFault)fault=false;return;}
 if(fault){if(attached)detach();return;}
 if(suspendPending&&attached){
  const uint32_t saved=lock();
  if(!Rehber_USBFlushCdcTx())fault=true;
  auto* c=static_cast<USBD_CDC_HandleTypeDef*>(device.pClassData);
  if(c)c->TxState=0;
  suspendPending=false;unlock(saved);
  if(fault){detach();return;}
 }
 if(!seen){seen=true;seenAt=now;return;}
 if(!attached&&uint32_t(now-seenAt)>=50&&!attach())fault=true;
}
extern "C" bool Rehber_USBReady(){const uint32_t saved=lock();const bool ready=attached&&!fault&&!suspendPending&&device.dev_state==USBD_STATE_CONFIGURED;unlock(saved);return ready;}
extern "C" bool Rehber_USBFault(){return fault;}
extern "C" uint32_t Rehber_USBEpoch(){return epoch;}
extern "C" bool Rehber_USBOverflow(){return overflow;}
extern "C" int Rehber_USBRead(uint8_t* out,size_t n){
 if(!out||!n||!Rehber_USBReady())return 0;
 const uint32_t saved=lock();size_t used=uint16_t(head-tail);if(n>used)n=used;if(n>64)n=64;
 for(size_t i=0;i<n;++i){out[i]=ring[(tail+i)%sizeof(ring)];}
 tail=uint16_t(tail+n);unlock(saved);return int(n);
}
extern "C" int Rehber_USBWrite(const uint8_t* p,size_t n){
 if(!p||!n||n>64||!Rehber_USBReady())return 0;
 const uint32_t saved=lock();auto* c=static_cast<USBD_CDC_HandleTypeDef*>(device.pClassData);
 if(!c||c->TxState){unlock(saved);return 0;}
 memcpy(txPacket,p,n);USBD_CDC_SetTxBuffer(&device,txPacket,uint32_t(n));const bool ok=USBD_CDC_TransmitPacket(&device)==USBD_OK;unlock(saved);return ok?int(n):0;
}
