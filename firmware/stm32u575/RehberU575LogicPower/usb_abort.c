#include <stdbool.h>
#include <stdint.h>
#include "stm32u5xx_hal.h"
#include "usbd_cdc.h"
extern PCD_HandleTypeDef hpcd_USB_OTG_FS;
// Foreground with interrupts masked. Cancel the old CDC IN transfer before reuse.
// HAL_PCD_EP_Flush discards its LL return code; call LL flush to observe failure.
bool Rehber_USBFlushCdcTx(void){
 const uint8_t ep=CDC_IN_EP & 0x0FU;
 const uintptr_t USBx_BASE=(uintptr_t)hpcd_USB_OTG_FS.Instance;
 if(HAL_PCD_EP_Abort(&hpcd_USB_OTG_FS,CDC_IN_EP)!=HAL_OK)return false;
 USBx_DEVICE->DIEPEMPMSK &= ~(1UL<<ep);
 if(USB_FlushTxFifo(hpcd_USB_OTG_FS.Instance,ep)!=HAL_OK)return false;
 // W1C: an old completion/disable event must not clear or flush the next reply.
 USBx_INEP(ep)->DIEPINT=USB_OTG_DIEPINT_XFRC|USB_OTG_DIEPINT_EPDISD;
 hpcd_USB_OTG_FS.IN_ep[ep].xfer_len=0;
 hpcd_USB_OTG_FS.IN_ep[ep].xfer_count=0;
 return true;
}
