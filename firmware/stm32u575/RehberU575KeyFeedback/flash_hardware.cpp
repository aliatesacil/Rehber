#include "FlashHardware.h"
#include "CaptureIdentityHardware.h"
#include "stm32u5xx_hal.h"
// Bank2 pages110..125: append-only identity;126/127: existing route slots.
// Only 2MiB U575, TZEN=0, unswapped banks, caches disabled are supported.
// Foreground owner only. No option-byte changes, mass erase, or bootloader.
namespace {
constexpr uint32_t base=0x081FC000U,page=8192,identityBase=0x081DC000U,identityRecords=8192;
volatile bool reading=false,eccFault=false;bool writeFault=false;
static_assert(FLASH_PAGE_SIZE==page,"Unexpected ST flash geometry");
bool range(unsigned s,size_t o,size_t n){return s<2&&o<page&&n>0&&n<=page-o;}
bool eccInStorage(uint32_t flags){return (flags&FLASH_ECCR_BK_ECC)&&!(flags&FLASH_ECCR_SYSF_ECC)&&(flags&FLASH_ECCR_ADDR_ECC)>=0xDC000U;}
void clearEcc(){__HAL_FLASH_CLEAR_FLAG(FLASH_FLAG_ECCC|FLASH_FLAG_ECCD);__DSB();}
// A corrected (ECCC) error outside the storage pages belongs to code or other data and was already
// corrected by hardware. It is counted (Rehber_FlashEccCorrectedElsewhere), never silently dropped,
// then cleared: otherwise ECCR stays latched and every later storage read fails until reset.
volatile uint32_t correctedElsewhere=0;
bool takeCorrectedElsewhere(uint32_t flags){
 if((flags&FLASH_ECCR_ECCD)||!(flags&FLASH_ECCR_ECCC)||eccInStorage(flags))return false;
 correctedElsewhere=correctedElsewhere+1;__HAL_FLASH_CLEAR_FLAG(FLASH_FLAG_ECCC);__DSB();return true;
}
}
extern "C" uint32_t Rehber_FlashEccCorrectedElsewhere(){return correctedElsewhere;}
extern "C" bool Rehber_FlashSupported(){
 return *reinterpret_cast<volatile uint16_t*>(FLASHSIZE_BASE)==2048U&&
 !(FLASH->OPTR&(FLASH_OPTR_TZEN|FLASH_OPTR_SWAP_BANK))&&
 !(ICACHE->CR&ICACHE_CR_EN)&&!(DCACHE1->CR&DCACHE_CR_EN)&&!reading;
}
extern "C" void NMI_Handler(){
 const uint32_t flags=FLASH->ECCR;
 if(reading&&(flags&FLASH_ECCR_ECCD)&&eccInStorage(flags)){
  eccFault=true;clearEcc();return;
 }
 // Unexpected NMI is never silently swallowed. Reset restores external OFF pulls.
 NVIC_SystemReset();
}
static int readStorage(uint32_t address,uint8_t* out,size_t n){
 using rehber_v11::FlashRead;
 if(!out||!n||!Rehber_FlashSupported()||__get_IPSR()!=0)return int(FlashRead::IoError);
 {const uint32_t stale=FLASH->ECCR;if((stale&(FLASH_ECCR_ECCC|FLASH_ECCR_ECCD))&&!takeCorrectedElsewhere(stale))return int(FlashRead::IoError);}
 eccFault=false;reading=true;__DSB();
 const auto* p=reinterpret_cast<volatile const uint32_t*>(address&~uint32_t(3));size_t at=0,skip=address&3;
 while(at<n){const uint32_t word=*p++;__DSB();const uint32_t flags=FLASH->ECCR;
  if((flags&(FLASH_ECCR_ECCC|FLASH_ECCR_ECCD))&&!takeCorrectedElsewhere(flags)){if(!eccInStorage(flags)){reading=false;return int(FlashRead::IoError);}eccFault=true;clearEcc();}
  if(eccFault)break;
  for(size_t j=skip;j<4&&at<n;++j)out[at++]=uint8_t(word>>(8*j));
  skip=0;
 }
 reading=false;__DSB();return int(eccFault?FlashRead::Corrupt:FlashRead::Ok);
}
extern "C" int Rehber_FlashRead(unsigned s,size_t o,uint8_t* out,size_t n){
 if(!range(s,o,n))return int(rehber_v11::FlashRead::IoError);
 return readStorage(base+s*page+uint32_t(o),out,n);
}
extern "C" int Rehber_CaptureIdentityRead(uint32_t index,uint8_t* out){
 if(index>=identityRecords||!Rehber_CaptureIdentityWriteAllowed())return int(rehber::camera::IdentityRead::IoError);
 auto r=rehber_v11::FlashRead(readStorage(identityBase+index*16,out,16));
 return int(r==rehber_v11::FlashRead::Ok?rehber::camera::IdentityRead::Ok:r==rehber_v11::FlashRead::Corrupt?rehber::camera::IdentityRead::Corrupt:rehber::camera::IdentityRead::IoError);
}
extern "C" bool Rehber_FlashErase(unsigned s){
 if(writeFault||s>=2||!Rehber_FlashSupported()||__get_IPSR()!=0)return false;
 if(HAL_FLASH_Unlock()!=HAL_OK){writeFault=true;return false;}
 FLASH_EraseInitTypeDef e{};e.TypeErase=FLASH_TYPEERASE_PAGES;e.Banks=FLASH_BANK_2;e.Page=126+s;e.NbPages=1;uint32_t error=0;
 const bool ok=HAL_FLASHEx_Erase(&e,&error)==HAL_OK&&error==0xFFFFFFFFU;
 const bool locked=HAL_FLASH_Lock()==HAL_OK;__DSB();if(!ok||!locked)writeFault=true;return ok&&locked;
}
static bool programStorage(uint32_t address,const uint8_t* q){
 if(writeFault||!q||!Rehber_FlashSupported()||__get_IPSR()!=0)return false;
 alignas(4) uint8_t data[16];memcpy(data,q,16);
 if(HAL_FLASH_Unlock()!=HAL_OK){writeFault=true;return false;}
 const bool ok=HAL_FLASH_Program(FLASH_TYPEPROGRAM_QUADWORD,address,uint32_t(reinterpret_cast<uintptr_t>(data)))==HAL_OK;
 const bool locked=HAL_FLASH_Lock()==HAL_OK;__DSB();if(!ok||!locked)writeFault=true;return ok&&locked;
}
extern "C" bool Rehber_FlashProgram(unsigned s,size_t o,const uint8_t* q){
 return range(s,o,16)&&o%16==0&&programStorage(base+s*page+uint32_t(o),q);
}
extern "C" bool Rehber_CaptureIdentityProgram(uint32_t index,const uint8_t* q){
 if(index>=identityRecords||!q||!Rehber_CaptureIdentityWriteAllowed())return false;
 uint8_t before[16];if(readStorage(identityBase+index*16,before,16)!=int(rehber_v11::FlashRead::Ok))return false;
 for(auto b:before)if(b!=255)return false;
 return programStorage(identityBase+index*16,q);
}
