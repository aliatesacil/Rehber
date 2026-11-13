#ifndef REHBER_NRF_CELL_WIRE_H
#define REHBER_NRF_CELL_WIRE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
/* Internal point-to-point framing. CRC detects corruption, not authentication.
 * First zero byte enters binary mode until Nordic power cycle; GNSS must be off.
 * Each COBS frame ends with zero. Exactly one normal RPC may be outstanding. */
#define RC_PAYLOAD 768u
#define RC_RAW (20u+RC_PAYLOAD+4u)
#define RC_ENCODED (RC_RAW+RC_RAW/254u+2u)
#define RC_CA_MAX 3584u
#define RC_TX_MAX (512u*1024u+640u)
#define RC_RX_MAX (256000u+4096u)
enum rc_op {RC_CONFIG=1,RC_CA=2,RC_OPEN=3,RC_SEND=4,RC_RECV=5,RC_CLOSE=6,RC_ABORT=7};
enum rc_status {RC_OK=0,RC_AGAIN=1,RC_EOF=2,RC_CONFIG_ERROR=16,RC_STATE_ERROR=17,
 RC_CLOCK_ERROR=18,RC_CERT_ERROR=19,RC_NETWORK_ERROR=20,RC_DNS_ERROR=21,RC_TLS_ERROR=22,
 RC_IO_ERROR=23,RC_TIMEOUT=24,RC_CANCELLED=25,RC_PROTOCOL_ERROR=26,RC_LIMIT=27};
struct rc_frame {uint64_t session;uint32_t id;uint16_t status,length;uint8_t op;uint8_t data[RC_PAYLOAD];};
static inline uint16_t rc_u16(const uint8_t*p){return (uint16_t)(p[0]|(uint16_t)p[1]<<8);}
static inline uint32_t rc_u32(const uint8_t*p){return (uint32_t)p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24;}
static inline uint64_t rc_u64(const uint8_t*p){return rc_u32(p)|(uint64_t)rc_u32(p+4)<<32;}
static inline void rc_p16(uint8_t*p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static inline void rc_p32(uint8_t*p,uint32_t v){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(v>>(8*i));}
static inline void rc_p64(uint8_t*p,uint64_t v){rc_p32(p,(uint32_t)v);rc_p32(p+4,(uint32_t)(v>>32));}
static inline void rc_erase(void*p,size_t n){volatile uint8_t*q=(volatile uint8_t*)p;while(n--)*q++=0;}
static inline uint32_t rc_crc(const uint8_t*p,size_t n){uint32_t c=~0u;while(n--){c^=*p++;for(unsigned i=0;i<8;i++)c=(c>>1)^(0xedb88320u&(0u-(c&1u)));}return ~c;}
static inline size_t rc_pack(const struct rc_frame*f,uint8_t*out,size_t cap){
 if(!f||!out||!f->session||!f->id||f->length>RC_PAYLOAD||f->op<RC_CONFIG||f->op>RC_ABORT||cap<RC_ENCODED)return 0;
 uint8_t raw[RC_RAW];raw[0]='R';raw[1]='C';raw[2]=1;raw[3]=f->op;
 rc_p64(raw+4,f->session);rc_p32(raw+12,f->id);rc_p16(raw+16,f->status);rc_p16(raw+18,f->length);
 memcpy(raw+20,f->data,f->length);size_t n=20+f->length;rc_p32(raw+n,rc_crc(raw,n));n+=4;
 size_t at=1,code_at=0;uint8_t code=1;
 for(size_t i=0;i<n;i++){
  if(!raw[i]){out[code_at]=code;code_at=at++;code=1;}
  else{out[at++]=raw[i];if(++code==255){out[code_at]=code;code_at=at++;code=1;}}
 }
 out[code_at]=code;out[at++]=0;rc_erase(raw,sizeof(raw));return at;
}
/* Input excludes delimiter. On any failure caller discards the whole session. */
static inline bool rc_unpack(const uint8_t*in,size_t n,struct rc_frame*f){
 if(!in||!f||!n||n>=RC_ENCODED)return false;
 uint8_t raw[RC_RAW];size_t i=0,j=0;bool ok=false;
 while(i<n){
  uint8_t code=in[i++];if(!code||i+(size_t)code-1>n)goto done;
  for(unsigned k=1;k<code;k++){if(!in[i]||j>=sizeof(raw))goto done;raw[j++]=in[i++];}
  if(code<255&&i<n){if(j>=sizeof(raw))goto done;raw[j++]=0;}
 }
 if(j<24||raw[0]!='R'||raw[1]!='C'||raw[2]!=1||raw[3]<RC_CONFIG||raw[3]>RC_ABORT)goto done;
 if(rc_u16(raw+18)>RC_PAYLOAD||j!=24u+rc_u16(raw+18)||rc_u32(raw+j-4)!=rc_crc(raw,j-4)||!rc_u64(raw+4)||!rc_u32(raw+12))goto done;
 memset(f,0,sizeof(*f));f->op=raw[3];f->session=rc_u64(raw+4);f->id=rc_u32(raw+12);f->status=rc_u16(raw+16);f->length=rc_u16(raw+18);memcpy(f->data,raw+20,f->length);ok=true;
 done:rc_erase(raw,sizeof(raw));return ok;
}
#endif
