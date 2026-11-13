#include "BoardPins.h"
#include "CameraDmaHardware.h"
#include "CameraDmaCore.h"
#include <cstring>
using namespace rehber_v11;
extern "C" bool Rehber_LidImageAllowed(void);
static_assert(SRAM3_BASE==0x20040000UL&&SRAM3_SIZE==512*1024UL,"SRAM3 map");
static_assert(GPDMA1_REQUEST_DCMI_PSSI==86&&DCMI_PSSI_IRQn==119&&GPDMA1_Channel0_IRQn==29,"camera DMA/IRQ map");
extern "C" {alignas(32) uint8_t rehber_camera_image[CameraDmaCore::capacity] __attribute__((section(".camera_dma"),used));}
alignas(32) static DMA_NodeTypeDef nodes[16] __attribute__((section(".camera_nodes"),used));
static DMA_QListTypeDef queue;static DMA_HandleTypeDef dma;static DCMI_HandleTypeDef dcmi;
static volatile bool frameEvent=false,dmaError=false,capacityEvent=false,armed=false;
static bool clocked=false,initialized=false;
static const RehberPin inputs[]={REHBER_CAM_D0,REHBER_CAM_D1,REHBER_CAM_D2,REHBER_CAM_D3,REHBER_CAM_D4,REHBER_CAM_D5,REHBER_CAM_D6,REHBER_CAM_D7,REHBER_CAM_PCLK,REHBER_CAM_HREF,REHBER_CAM_VSYNC};
static void pins(bool af){GPIO_InitTypeDef c={};c.Mode=af?GPIO_MODE_AF_PP:GPIO_MODE_ANALOG;c.Pull=GPIO_NOPULL;c.Speed=GPIO_SPEED_FREQ_HIGH;for(auto p:inputs){c.Pin=p.mask;c.Alternate=p.af;HAL_GPIO_Init(p.port,&c);}}
static void completed(DMA_HandleTypeDef*){if(armed)capacityEvent=true;}
static void failed(DMA_HandleTypeDef*){if(armed)dmaError=true;}
class NativeCameraIo final:public CameraDmaIo {
 public:
 bool start()override{
  if(!initialized||armed||clocked||__get_IPSR()!=0)return false;
  // This prototype contract uses TZEN=0 and disabled data cache; no option bytes
  // or security attribution are changed here. A future cached target needs upkeep.
  if((FLASH->OPTR&FLASH_OPTR_TZEN)||(DCACHE1->CR&DCACHE_CR_EN))return false;
  __HAL_RCC_SRAM3_CLK_ENABLE();std::memset(rehber_camera_image,0,sizeof(rehber_camera_image));
  __HAL_RCC_GPDMA1_CLK_ENABLE();__HAL_RCC_DCMI_PSSI_CLK_ENABLE();clocked=true;
  HAL_NVIC_DisableIRQ(GPDMA1_Channel0_IRQn);HAL_NVIC_DisableIRQ(DCMI_PSSI_IRQn);
  HAL_NVIC_ClearPendingIRQ(GPDMA1_Channel0_IRQn);HAL_NVIC_ClearPendingIRQ(DCMI_PSSI_IRQn);
  __HAL_RCC_DCMI_PSSI_FORCE_RESET();__HAL_RCC_DCMI_PSSI_RELEASE_RESET();
  pins(true);std::memset(nodes,0,sizeof(nodes));std::memset(&queue,0,sizeof(queue));std::memset(&dma,0,sizeof(dma));std::memset(&dcmi,0,sizeof(dcmi));
  const uintptr_t first=reinterpret_cast<uintptr_t>(nodes),last=first+sizeof(nodes)-1;
  if((first&~uintptr_t(0xffff))!=(last&~uintptr_t(0xffff)))return false;
  DMA_NodeConfTypeDef c={};c.NodeType=DMA_GPDMA_LINEAR_NODE;c.Init.Request=GPDMA1_REQUEST_DCMI_PSSI;c.Init.BlkHWRequest=DMA_BREQ_SINGLE_BURST;
  c.Init.Direction=DMA_PERIPH_TO_MEMORY;c.Init.SrcInc=DMA_SINC_FIXED;c.Init.DestInc=DMA_DINC_INCREMENTED;c.Init.SrcDataWidth=DMA_SRC_DATAWIDTH_WORD;c.Init.DestDataWidth=DMA_DEST_DATAWIDTH_WORD;
  c.Init.SrcBurstLength=1;c.Init.DestBurstLength=1;c.Init.TransferAllocatedPort=DMA_SRC_ALLOCATED_PORT0|DMA_DEST_ALLOCATED_PORT1;
  c.Init.TransferEventMode=DMA_TCEM_LAST_LL_ITEM_TRANSFER;c.Init.Mode=DMA_NORMAL;c.TriggerConfig.TriggerPolarity=DMA_TRIG_POLARITY_MASKED;
  c.DataHandlingConfig.DataAlignment=DMA_DATA_RIGHTALIGN_ZEROPADDED;c.SrcAddress=reinterpret_cast<uintptr_t>(&DCMI->DR);c.DataSize=32768;
  for(size_t i=0;i<16;++i){c.DstAddress=reinterpret_cast<uintptr_t>(rehber_camera_image)+i*32768;
   if(HAL_DMAEx_List_BuildNode(&c,&nodes[i])!=HAL_OK||HAL_DMAEx_List_InsertNode_Tail(&queue,&nodes[i])!=HAL_OK)return false;}
  if(queue.NodeNumber!=16||queue.FirstCircularNode||queue.Head!=&nodes[0])return false;
  dma.Instance=GPDMA1_Channel0;dma.InitLinkedList.Priority=DMA_HIGH_PRIORITY;dma.InitLinkedList.LinkStepMode=DMA_LSM_FULL_EXECUTION;
  dma.InitLinkedList.LinkAllocatedPort=DMA_LINK_ALLOCATED_PORT0;dma.InitLinkedList.TransferEventMode=DMA_TCEM_LAST_LL_ITEM_TRANSFER;dma.InitLinkedList.LinkedListMode=DMA_LINKEDLIST_NORMAL;
  if(HAL_DMAEx_List_Init(&dma)!=HAL_OK||HAL_DMAEx_List_LinkQ(&dma,&queue)!=HAL_OK)return false;
  dma.XferCpltCallback=completed;dma.XferErrorCallback=failed;
  dcmi.Instance=DCMI;dcmi.Init.SynchroMode=DCMI_SYNCHRO_HARDWARE;dcmi.Init.PCKPolarity=DCMI_PCKPOLARITY_RISING;dcmi.Init.VSPolarity=DCMI_VSPOLARITY_HIGH;dcmi.Init.HSPolarity=DCMI_HSPOLARITY_LOW;
  dcmi.Init.CaptureRate=DCMI_CR_ALL_FRAME;dcmi.Init.ExtendedDataMode=DCMI_EXTEND_DATA_8B;dcmi.Init.JPEGMode=DCMI_JPEG_ENABLE;dcmi.Init.ByteSelectMode=DCMI_BSM_ALL;dcmi.Init.ByteSelectStart=DCMI_OEBS_ODD;dcmi.Init.LineSelectMode=DCMI_LSM_ALL;dcmi.Init.LineSelectStart=DCMI_OELS_ODD;
  if(HAL_DCMI_Init(&dcmi)!=HAL_OK)return false;
  // Finite16-node chain is owned here. HAL_DCMI_Start_DMA's large-buffer path
  // rewrites two descriptors while running; do not use that circular algorithm.
  DCMI->IER=0;DCMI->ICR=DCMI_ICR_FRAME_ISC|DCMI_ICR_OVR_ISC|DCMI_ICR_ERR_ISC|DCMI_ICR_VSYNC_ISC|DCMI_ICR_LINE_ISC;
  frameEvent=false;dmaError=false;capacityEvent=false;armed=true;__DMB();
  if(HAL_DMAEx_List_Start_IT(&dma)!=HAL_OK)return false;
  // Enable FRAME immediately, not only after a full-capacity DMA completion.
  DCMI->IER=DCMI_IER_FRAME_IE|DCMI_IER_OVR_IE|DCMI_IER_ERR_IE;
  DCMI->CR|=DCMI_CR_ENABLE|DCMI_CR_CM;
  HAL_NVIC_SetPriority(GPDMA1_Channel0_IRQn,6,0);HAL_NVIC_SetPriority(DCMI_PSSI_IRQn,6,0);
  HAL_NVIC_EnableIRQ(GPDMA1_Channel0_IRQn);HAL_NVIC_EnableIRQ(DCMI_PSSI_IRQn);
  __DSB();DCMI->CR|=DCMI_CR_CAPTURE;return true;
 }
 CameraDmaSample sample()override{
  if(!clocked)return {false,true,false,true,true,0};
  const uintptr_t dest=GPDMA1_Channel0->CDAR,base=reinterpret_cast<uintptr_t>(rehber_camera_image);
  const size_t n=dest>=base&&dest<=base+sizeof(rehber_camera_image)?dest-base:(dest==0&&!frameEvent?0:sizeof(rehber_camera_image)+1);
  return {frameEvent,dmaError||bool(GPDMA1_Channel0->CSR&(DMA_FLAG_DTE|DMA_FLAG_ULE|DMA_FLAG_USE|DMA_FLAG_TO)),capacityEvent,(DCMI->SR&DCMI_SR_FNE)==0,(DCMI->CR&DCMI_CR_CAPTURE)==0,n};
 }
 bool stop()override{
  if(!clocked)return !armed;
  // Leave SysTick/USB/motor interrupts available during HAL's bounded abort.
  HAL_NVIC_DisableIRQ(GPDMA1_Channel0_IRQn);HAL_NVIC_DisableIRQ(DCMI_PSSI_IRQn);
  DCMI->IER=0;DCMI->CR&=~(DCMI_CR_CAPTURE|DCMI_CR_ENABLE);
  bool ok=(DCMI->CR&DCMI_CR_CAPTURE)==0;
  const bool pendingError=(GPDMA1_Channel0->CSR&(DMA_FLAG_DTE|DMA_FLAG_ULE|DMA_FLAG_USE|DMA_FLAG_TO))||(DCMI->RISR&(DCMI_RIS_OVR_RIS|DCMI_RIS_ERR_RIS));
  if((GPDMA1_Channel0->CCR&DMA_CCR_EN)||dma.State==HAL_DMA_STATE_BUSY)ok=(HAL_DMA_Abort(&dma)==HAL_OK)&&ok;
  ok=ok&&((GPDMA1_Channel0->CCR&DMA_CCR_EN)==0);
  __DSB();if(!ok||pendingError)return false;
  armed=false;__DMB();HAL_NVIC_ClearPendingIRQ(GPDMA1_Channel0_IRQn);HAL_NVIC_ClearPendingIRQ(DCMI_PSSI_IRQn);
  DCMI->ICR=DCMI_ICR_FRAME_ISC|DCMI_ICR_OVR_ISC|DCMI_ICR_ERR_ISC|DCMI_ICR_VSYNC_ISC|DCMI_ICR_LINE_ISC;
  __HAL_RCC_DCMI_PSSI_FORCE_RESET();__HAL_RCC_DCMI_PSSI_RELEASE_RESET();__HAL_RCC_DCMI_PSSI_CLK_DISABLE();clocked=false;
  pins(false);return true;
 }
 uint8_t* buffer()override{return rehber_camera_image;}
};
static NativeCameraIo io;static CameraDmaCore camera(io);
extern "C" void GPDMA1_Channel0_IRQHandler(void){if(clocked&&armed)HAL_DMA_IRQHandler(&dma);}
extern "C" void DCMI_PSSI_IRQHandler(void){
 if(!clocked)return;
 const uint32_t f=DCMI->MISR;DCMI->ICR=f;
 if(!armed)return;
 if(f&(DCMI_MIS_OVR_MIS|DCMI_MIS_ERR_MIS))dmaError=true;
 if(f&DCMI_MIS_FRAME_MIS)frameEvent=true;
 __DMB();
}
extern "C" bool Rehber_CameraBegin(void){if(initialized||__get_IPSR()!=0)return false;initialized=true;return true;}
extern "C" bool Rehber_CameraRequest(uint32_t now,bool ready){return initialized&&__get_IPSR()==0&&Rehber_LidImageAllowed()&&camera.request(now,ready);}
extern "C" void Rehber_CameraCancel(void){if(__get_IPSR()==0)camera.cancel();}
extern "C" void Rehber_CameraPoll(uint32_t now){if(initialized&&__get_IPSR()==0){if(camera.busy()&&!Rehber_LidImageAllowed())camera.cancel();camera.poll(now);}}
extern "C" bool Rehber_CameraRelease(void){return __get_IPSR()==0&&camera.release();}
extern "C" bool Rehber_CameraQuiescent(void){return camera.quiescent();}
extern "C" const uint8_t* Rehber_CameraData(size_t* n){if(!n)return nullptr;*n=0;if(__get_IPSR()!=0)return nullptr;*n=camera.bytes();return camera.data();}

extern "C" bool Rehber_CameraStatus(RehberCameraDmaStatus* s){if(!s||!initialized||__get_IPSR()!=0)return false;*s={uint8_t(camera.phase()),uint8_t(camera.result()),camera.quiescent(),camera.bytes()};return true;}
