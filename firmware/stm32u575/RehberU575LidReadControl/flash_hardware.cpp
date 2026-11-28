#include "FlashHardware.h"
#include "stm32u5xx_hal.h"
// Two last 8KiB pages of physical bank2, reserved by this target's linker.
// Only 2MiB U575, TZEN=0, unswapped banks, caches disabled are supported.
// Foreground owner only. No option-byte changes, mass erase, or bootloader.
namespace {
constexpr uint32_t base=0x081FC000U,page=8192;
volatile bool reading=false,eccFault=false;bool writeFault=false;
static_assert(FLASH_PAGE_SIZE==page,"Unexpected ST flash geometry");
bool range(unsigned s,size_t o,size_t n){return s<2&&o<page&&n>0&&n<=page-o;}
bool eccInStorage(uint32_t flags){return (flags&FLASH_ECCR_BK_ECC)&&!(flags&FLASH_ECCR_SYSF_ECC)&&(flags&FLASH_ECCR_ADDR_ECC)>=0xFC000U;}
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
extern "C" int Rehber_FlashRead(unsigned s,size_t o,uint8_t* out,size_t n){
 using rehber_v11::FlashRead;
 if(!out||!range(s,o,n)||!Rehber_FlashSupported()||__get_IPSR()!=0)return int(FlashRead::IoError);
 // Stale uncorrectable or storage ECC status: refuse, never hide it. Corrected elsewhere: counted.
 {const uint32_t stale=FLASH->ECCR;if((stale&(FLASH_ECCR_ECCC|FLASH_ECCR_ECCD))&&!takeCorrectedElsewhere(stale))return int(FlashRead::IoError);}
 eccFault=false;reading=true;__DSB();
 const auto* p=reinterpret_cast<volatile const uint32_t*>(base+s*page+(o&~size_t(3)));
 size_t at=0,skip=o&3;
 while(at<n){
  const uint32_t word=*p++;__DSB();
  const uint32_t flags=FLASH->ECCR;
  if((flags&(FLASH_ECCR_ECCC|FLASH_ECCR_ECCD))&&!takeCorrectedElsewhere(flags)){
   if(!eccInStorage(flags)){reading=false;return int(FlashRead::IoError);}
   eccFault=true;clearEcc();
  }
  if(eccFault)break;
  for(size_t j=skip;j<4&&at<n;++j)out[at++]=uint8_t(word>>(8*j));
  skip=0;
 }
 reading=false;__DSB();return int(eccFault?FlashRead::Corrupt:FlashRead::Ok);
}
extern "C" bool Rehber_FlashErase(unsigned s){
 if(writeFault||s>=2||!Rehber_FlashSupported()||__get_IPSR()!=0)return false;
 if(HAL_FLASH_Unlock()!=HAL_OK){writeFault=true;return false;}
 FLASH_EraseInitTypeDef e{};e.TypeErase=FLASH_TYPEERASE_PAGES;e.Banks=FLASH_BANK_2;e.Page=126+s;e.NbPages=1;uint32_t error=0;
 const bool ok=HAL_FLASHEx_Erase(&e,&error)==HAL_OK&&error==0xFFFFFFFFU;
 const bool locked=HAL_FLASH_Lock()==HAL_OK;__DSB();if(!ok||!locked)writeFault=true;return ok&&locked;
}
extern "C" bool Rehber_FlashProgram(unsigned s,size_t o,const uint8_t* q){
 if(writeFault||!q||!range(s,o,16)||o%16||!Rehber_FlashSupported()||__get_IPSR()!=0)return false;
 alignas(4) uint8_t data[16];memcpy(data,q,16);
 if(HAL_FLASH_Unlock()!=HAL_OK){writeFault=true;return false;}
 const bool ok=HAL_FLASH_Program(FLASH_TYPEPROGRAM_QUADWORD,base+s*page+uint32_t(o),uint32_t(reinterpret_cast<uintptr_t>(data)))==HAL_OK;
 const bool locked=HAL_FLASH_Lock()==HAL_OK;__DSB();if(!ok||!locked)writeFault=true;return ok&&locked;
}
