#include "stm32u5xx_hal.h"
#include <cassert>
#include <iostream>
#include <sys/mman.h>
#include "../../firmware/stm32u575/RehberU575CaptureIdentity/flash_hardware.cpp"
FlashRegisters flashRegisters;CacheRegisters iCache,dCache;uint16_t flashSize=2048;
static bool identityAllowed=true;
extern "C" bool Rehber_CaptureIdentityWriteAllowed(){return identityAllowed;}
static unsigned scenarios=0,unlockCalls=0,lockCalls=0,eraseCalls=0,programCalls=0,barriers=0;
static uint32_t ipsr=0,injectFlags=0;static int injectAt=-1;
static HAL_StatusTypeDef unlockStatus=HAL_OK,lockStatus=HAL_OK,eraseStatus=HAL_OK,programStatus=HAL_OK;static uint32_t pageError=UINT32_MAX;
static uint32_t lastPage=0,lastAddress=0,lastClearFlags=0;
void mockClearEcc(uint32_t flags){assert(flags==FLASH_FLAG_ECCC||flags==(FLASH_FLAG_ECCC|FLASH_FLAG_ECCD));lastClearFlags=flags;flashRegisters.ECCR&=~flags;}
void __DSB(){if(int(++barriers)==injectAt){flashRegisters.ECCR=injectFlags;if(injectFlags&FLASH_ECCR_ECCD)NMI_Handler();}}
uint32_t __get_IPSR(){return ipsr;}
struct Reset{};[[noreturn]]void NVIC_SystemReset(){throw Reset{};}
HAL_StatusTypeDef HAL_FLASH_Unlock(){++unlockCalls;return unlockStatus;}
HAL_StatusTypeDef HAL_FLASH_Lock(){++lockCalls;return lockStatus;}
HAL_StatusTypeDef HAL_FLASHEx_Erase(FLASH_EraseInitTypeDef* e,uint32_t* error){assert(e->TypeErase==FLASH_TYPEERASE_PAGES&&e->Banks==FLASH_BANK_2&&e->NbPages==1&&(e->Page==126||e->Page==127));lastPage=e->Page;++eraseCalls;*error=pageError;return eraseStatus;}
HAL_StatusTypeDef HAL_FLASH_Program(uint32_t type,uint32_t address,uint32_t data){assert(type==FLASH_TYPEPROGRAM_QUADWORD&&address%16==0&&data%4==0);lastAddress=address;++programCalls;return programStatus;}
static void clean(){identityAllowed=true;flashRegisters={};iCache={};dCache={};flashSize=2048;ipsr=0;reading=eccFault=writeFault=false;injectFlags=0;injectAt=-1;barriers=unlockCalls=lockCalls=eraseCalls=programCalls=0;lastClearFlags=0;unlockStatus=lockStatus=eraseStatus=programStatus=HAL_OK;pageError=UINT32_MAX;}
int main(){using rehber_v11::FlashRead;
 void* mapped=mmap(reinterpret_cast<void*>(0x081DC000U),147456,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);assert(mapped==reinterpret_cast<void*>(0x081DC000U));auto* storage=static_cast<uint8_t*>(mapped);std::memset(storage,255,147456);auto* bytes=storage+131072;for(unsigned i=0;i<16384;++i)bytes[i]=uint8_t(i);
 uint8_t out[64],quad[16]{};clean();assert(Rehber_FlashSupported());++scenarios;
 for(uint16_t size:{uint16_t(0),uint16_t(65535),uint16_t(1024),uint16_t(512)}){clean();flashSize=size;assert(!Rehber_FlashSupported());assert(!Rehber_FlashErase(0)&&unlockCalls==0);++scenarios;}
 for(uint32_t option:{FLASH_OPTR_TZEN,FLASH_OPTR_SWAP_BANK}){clean();flashRegisters.OPTR=option;assert(!Rehber_FlashSupported());assert(!Rehber_FlashProgram(0,0,quad)&&unlockCalls==0);++scenarios;}
 for(unsigned cache=0;cache<2;++cache){clean();(cache?dCache:iCache).CR=1;assert(!Rehber_FlashSupported());assert(Rehber_FlashRead(0,0,out,16)==int(FlashRead::IoError));++scenarios;}
 for(unsigned s=0;s<2;++s)for(size_t skip=0;skip<4;++skip){clean();assert(Rehber_FlashRead(s,skip,out,63)==int(FlashRead::Ok));for(unsigned i=0;i<63;++i)assert(out[i]==uint8_t(skip+i));++scenarios;}
 {clean();assert(Rehber_FlashRead(1,8191,out,1)==int(FlashRead::Ok)&&out[0]==255);assert(Rehber_FlashRead(2,0,out,1)==int(FlashRead::IoError));assert(Rehber_FlashRead(0,8191,out,2)==int(FlashRead::IoError));assert(Rehber_FlashRead(0,0,nullptr,1)==int(FlashRead::IoError));assert(Rehber_FlashRead(0,0,out,0)==int(FlashRead::IoError));++scenarios;}
 {clean();ipsr=1;assert(Rehber_FlashRead(0,0,out,1)==int(FlashRead::IoError));assert(!Rehber_FlashErase(0)&&!Rehber_FlashProgram(0,0,quad)&&unlockCalls==0);++scenarios;}
 // Corrected ECC outside storage (code/other data): counted, selectively cleared, the read proceeds.
 {clean();const uint32_t before=Rehber_FlashEccCorrectedElsewhere();flashRegisters.ECCR=FLASH_ECCR_ECCC;assert(Rehber_FlashRead(0,0,out,1)==int(FlashRead::Ok)&&!(flashRegisters.ECCR&FLASH_ECCR_ECCC)&&lastClearFlags==FLASH_FLAG_ECCC&&Rehber_FlashEccCorrectedElsewhere()==before+1);++scenarios;}
 // Stale uncorrectable ECC, or stale ECC inside storage: refused and left visible.
 for(uint32_t flag:{FLASH_ECCR_ECCD,FLASH_ECCR_ECCC|FLASH_ECCR_BK_ECC|0xFC000U}){clean();flashRegisters.ECCR=flag;assert(Rehber_FlashRead(0,0,out,1)==int(FlashRead::IoError)&&flashRegisters.ECCR==flag);++scenarios;}
 for(uint32_t flag:{FLASH_ECCR_ECCC,FLASH_ECCR_ECCD}){clean();injectAt=2;injectFlags=flag|FLASH_ECCR_BK_ECC|0xFC000U;assert(Rehber_FlashRead(0,0,out,16)==int(FlashRead::Corrupt));assert(!(flashRegisters.ECCR&(FLASH_ECCR_ECCC|FLASH_ECCR_ECCD)));assert(!reading);++scenarios;}
 {clean();const uint32_t before=Rehber_FlashEccCorrectedElsewhere();injectAt=2;injectFlags=FLASH_ECCR_ECCC;assert(Rehber_FlashRead(0,0,out,16)==int(FlashRead::Ok)&&!reading&&!(flashRegisters.ECCR&FLASH_ECCR_ECCC)&&lastClearFlags==FLASH_FLAG_ECCC&&Rehber_FlashEccCorrectedElsewhere()==before+1);++scenarios;}
 for(uint32_t flag:{0U,FLASH_ECCR_ECCD,FLASH_ECCR_ECCD|FLASH_ECCR_BK_ECC|0xDB000U,FLASH_ECCR_ECCD|FLASH_ECCR_BK_ECC|FLASH_ECCR_SYSF_ECC|0xFC000U}){clean();reading=true;flashRegisters.ECCR=flag;bool reset=false;try{NMI_Handler();}catch(Reset&){reset=true;}assert(reset);++scenarios;}
 for(unsigned s=0;s<2;++s){clean();assert(Rehber_FlashErase(s)&&lastPage==126+s&&lockCalls==1&&unlockCalls==1);assert(Rehber_FlashProgram(s,928,quad)&&lastAddress==0x081FC000U+s*8192+928&&lockCalls==2);++scenarios;}
 {clean();assert(!Rehber_FlashErase(2)&&!Rehber_FlashProgram(2,0,quad)&&!Rehber_FlashProgram(0,1,quad)&&!Rehber_FlashProgram(1,8192,quad)&&!Rehber_FlashProgram(0,0,nullptr)&&unlockCalls==0);++scenarios;}
 {clean();unlockStatus=HAL_ERROR;assert(!Rehber_FlashErase(0)&&eraseCalls==0);assert(!Rehber_FlashProgram(0,0,quad)&&programCalls==0&&unlockCalls==1);++scenarios;}
 {clean();eraseStatus=HAL_ERROR;assert(!Rehber_FlashErase(0)&&lockCalls==1);assert(!Rehber_FlashProgram(0,0,quad)&&programCalls==0);++scenarios;}
 {clean();pageError=126;assert(!Rehber_FlashErase(0)&&lockCalls==1);assert(!Rehber_FlashProgram(0,0,quad)&&programCalls==0);++scenarios;}
 {clean();programStatus=HAL_ERROR;assert(!Rehber_FlashProgram(0,0,quad)&&lockCalls==1);assert(!Rehber_FlashErase(0)&&eraseCalls==0);++scenarios;}
 {clean();lockStatus=HAL_ERROR;assert(!Rehber_FlashErase(0));assert(!Rehber_FlashProgram(0,0,quad));++scenarios;}

 using rehber::camera::IdentityRead;
 for(uint32_t index:{0U,8191U}){clean();assert(Rehber_CaptureIdentityRead(index,out)==int(IdentityRead::Ok));assert(Rehber_CaptureIdentityProgram(index,quad)&&lastAddress==0x081DC000U+index*16&&eraseCalls==0);++scenarios;}
 {clean();identityAllowed=false;assert(Rehber_CaptureIdentityRead(0,out)==int(IdentityRead::IoError));assert(!Rehber_CaptureIdentityProgram(0,quad)&&unlockCalls==0);++scenarios;}
 {clean();assert(Rehber_CaptureIdentityRead(8192,out)==int(IdentityRead::IoError));assert(Rehber_CaptureIdentityRead(0,nullptr)==int(IdentityRead::IoError));assert(!Rehber_CaptureIdentityProgram(8192,quad)&&!Rehber_CaptureIdentityProgram(0,nullptr)&&unlockCalls==0);++scenarios;}
 {clean();storage[0]=0;assert(!Rehber_CaptureIdentityProgram(0,quad)&&unlockCalls==0);storage[0]=255;++scenarios;}
 for(uint32_t flag:{FLASH_ECCR_ECCC,FLASH_ECCR_ECCD}){clean();injectAt=2;injectFlags=flag|FLASH_ECCR_BK_ECC|0xDC000U;assert(Rehber_CaptureIdentityRead(0,out)==int(IdentityRead::Corrupt));assert(!reading);++scenarios;}
 {clean();ipsr=1;assert(!Rehber_CaptureIdentityProgram(0,quad)&&unlockCalls==0);++scenarios;}
 {clean();programStatus=HAL_ERROR;assert(!Rehber_CaptureIdentityProgram(0,quad)&&programCalls==1);assert(!Rehber_FlashErase(0)&&eraseCalls==0);++scenarios;}
 {clean();programStatus=HAL_ERROR;assert(!Rehber_FlashProgram(0,0,quad));assert(!Rehber_CaptureIdentityProgram(0,quad)&&programCalls==1);++scenarios;}
 assert(munmap(mapped,147456)==0);std::cout<<"PASS: "<<scenarios<<" route and identity flash adapter geometry/range/HAL/ECC/NMI scenarios; MMIO and flash HAL simulated\n";
}
