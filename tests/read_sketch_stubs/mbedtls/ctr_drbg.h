#pragma once
#include "bootloader_random.h"
#include <cstdint>
#include <cstring>
#define MBEDTLS_ERR_CTR_DRBG_ENTROPY_SOURCE_FAILED -1
inline bool randomSeedFail=false,randomGenerateFail=false,randomZero=false;
struct mbedtls_ctr_drbg_context {unsigned count=0;bool seeded=false;int interval=0;};
inline void mbedtls_ctr_drbg_init(mbedtls_ctr_drbg_context*p){*p={};}
inline void mbedtls_ctr_drbg_free(mbedtls_ctr_drbg_context*p){*p={};}
inline int mbedtls_ctr_drbg_seed(mbedtls_ctr_drbg_context*p,int(*cb)(void*,unsigned char*,size_t),void*ctx,const unsigned char*,size_t){unsigned char seed[48];assert(entropyEnabled);if(cb(ctx,seed,sizeof(seed))||randomSeedFail)return -1;p->seeded=true;return 0;}
inline void mbedtls_ctr_drbg_set_reseed_interval(mbedtls_ctr_drbg_context*p,int n){p->interval=n;}
inline int mbedtls_ctr_drbg_random(void*v,unsigned char*out,size_t n){auto*p=(mbedtls_ctr_drbg_context*)v;assert(p->seeded&&!entropyEnabled&&p->interval==8192);if(randomGenerateFail)return -1;++p->count;for(size_t i=0;i<n;i++)out[i]=randomZero?0:uint8_t((p->count>>(8*(i%4)))^uint8_t(i*17));return 0;}
