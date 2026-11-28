// Host-only C arithmetic port for Helix's six platform primitives.
// Force-included by check_v10_mp3_host.sh; target builds use upstream Xtensa ASM.
#pragma once
#define _ASSEMBLY_H
#include <stdint.h>
typedef int64_t Word64;
static inline int MULSHIFT32(int a,int b){return (int)(((int64_t)a*b)>>32);}
static inline int FASTABS(int a){uint32_t x=(uint32_t)a;return (int)(a<0?0u-x:x);}
static inline int CLZ(int a){return a?__builtin_clz((unsigned)a):32;}
static inline Word64 MADD64(Word64 s,int a,int b){return (Word64)((uint64_t)s+(uint64_t)((int64_t)a*b));}
static inline Word64 SHL64(Word64 x,int n){return (Word64)((uint64_t)x<<n);}
static inline Word64 SAR64(Word64 x,int n){return x>>n;}
