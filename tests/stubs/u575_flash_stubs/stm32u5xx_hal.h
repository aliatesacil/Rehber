#pragma once
#include <cstdint>
struct FlashRegisters {uint32_t OPTR=0,ECCR=0;};struct CacheRegisters {uint32_t CR=0;};
extern FlashRegisters flashRegisters;extern CacheRegisters iCache,dCache;extern uint16_t flashSize;
#define FLASH (&flashRegisters)
#define ICACHE (&iCache)
#define DCACHE1 (&dCache)
#define FLASHSIZE_BASE reinterpret_cast<uintptr_t>(&flashSize)
#define FLASH_PAGE_SIZE 0x2000U
#define FLASH_ECCR_ADDR_ECC 0x000FFFFFU
#define FLASH_ECCR_BK_ECC 0x00200000U
#define FLASH_ECCR_SYSF_ECC 0x00400000U
#define FLASH_ECCR_ECCC 0x40000000U
#define FLASH_ECCR_ECCD 0x80000000U
#define FLASH_FLAG_ECCC FLASH_ECCR_ECCC
#define FLASH_FLAG_ECCD FLASH_ECCR_ECCD
#define FLASH_OPTR_TZEN 0x80000000U
#define FLASH_OPTR_SWAP_BANK 0x00100000U
#define ICACHE_CR_EN 1U
#define DCACHE_CR_EN 1U
#define FLASH_TYPEERASE_PAGES 2U
#define FLASH_BANK_2 2U
#define FLASH_TYPEPROGRAM_QUADWORD 1U
struct FLASH_EraseInitTypeDef {uint32_t TypeErase,Banks,Page,NbPages;};
enum HAL_StatusTypeDef {HAL_OK,HAL_ERROR};
void mockClearEcc(uint32_t);void __DSB();uint32_t __get_IPSR();[[noreturn]]void NVIC_SystemReset();
#define __HAL_FLASH_CLEAR_FLAG(x) mockClearEcc(x)
HAL_StatusTypeDef HAL_FLASH_Unlock();HAL_StatusTypeDef HAL_FLASH_Lock();
HAL_StatusTypeDef HAL_FLASHEx_Erase(FLASH_EraseInitTypeDef*,uint32_t*);
HAL_StatusTypeDef HAL_FLASH_Program(uint32_t,uint32_t,uint32_t);
