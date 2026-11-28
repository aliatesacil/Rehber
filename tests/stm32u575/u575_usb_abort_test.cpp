#include <cassert>
#include <cstring>
#include <iostream>
#include "u575_usb_stubs/stm32u5xx_hal.h"
extern "C" {
#include "../../firmware/stm32u575/RehberU575UsbCdc/usb_abort.c"
PCD_HandleTypeDef hpcd_USB_OTG_FS{};
}
alignas(8) static unsigned char peripheral[4096];
static bool abortFail=false,flushFail=false;static unsigned calls=0;
HAL_StatusTypeDef HAL_PCD_EP_Abort(PCD_HandleTypeDef*p,uint8_t ep){assert(p==&hpcd_USB_OTG_FS&&ep==0x81);++calls;return abortFail?HAL_ERROR:HAL_OK;}
HAL_StatusTypeDef USB_FlushTxFifo(USB_OTG_GlobalTypeDef*p,uint32_t fifo){assert(p==hpcd_USB_OTG_FS.Instance&&fifo==1&&calls==1);++calls;return flushFail?HAL_ERROR:HAL_OK;}
int main(){
 for(unsigned mode=0;mode<3;++mode){memset(peripheral,0,sizeof(peripheral));hpcd_USB_OTG_FS.Instance=reinterpret_cast<USB_OTG_GlobalTypeDef*>(peripheral);const uintptr_t USBx_BASE=(uintptr_t)hpcd_USB_OTG_FS.Instance;
  USBx_DEVICE->DIEPEMPMSK=0x3f;hpcd_USB_OTG_FS.IN_ep[1].xfer_len=64;hpcd_USB_OTG_FS.IN_ep[1].xfer_count=11;
  abortFail=mode==1;flushFail=mode==2;calls=0;
  assert(Rehber_USBFlushCdcTx()==(mode==0));
  if(mode==0){assert(calls==2&&USBx_DEVICE->DIEPEMPMSK==0x3d&&USBx_INEP(1)->DIEPINT==3&&hpcd_USB_OTG_FS.IN_ep[1].xfer_len==0&&hpcd_USB_OTG_FS.IN_ep[1].xfer_count==0);}
  else{assert(USBx_INEP(1)->DIEPINT==0&&hpcd_USB_OTG_FS.IN_ep[1].xfer_len==64);assert(calls==(mode==1?1u:2u));}
 }
 std::cout<<"PASS: 3 actual USB abort source scenarios; endpoint number/abort/LL flush failure/W1C request/source counts checked. Register effects mocked; silicon FIFO clearing not proven.\n";
}
