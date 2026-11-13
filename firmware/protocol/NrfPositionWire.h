#ifndef REHBER_NRF_POSITION_WIRE_H
#define REHBER_NRF_POSITION_WIRE_H
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
/* RPOS2 is ASCII + CRC32/ISO-HDLC. CRC detects corruption, not authenticity. */
enum np_state { NP_OFF=0, NP_SEARCHING=1, NP_STALE=2, NP_INVALID=3, NP_FIX=4 };
struct np_frame {
 uint32_t request, sequence, uptime_ms, state;
 int32_t lat_e7,lon_e7;
 uint32_t accuracy_mm,age_ms;
 uint64_t utc_ms; /* 0 = unknown; never invented from host wall clock. */
 uint32_t satellites,motion_valid,speed_mm_s,speed_accuracy_mm_s,course_e5,course_accuracy_e5;
};
static inline uint32_t np_crc(const char *s,size_t n) {
 uint32_t c=0xffffffffu;
 for(size_t i=0;i<n;++i){c^=(uint8_t)s[i];for(unsigned b=0;b<8;++b)c=(c>>1)^(0xedb88320u & (0u-(c&1u)));}
 return ~c;
}
static inline bool np_uint(const char *s,uint64_t max,uint64_t *out) {
 if(!*s)return false;
 uint64_t value=0;
 while(*s){if(*s<'0'||*s>'9')return false;unsigned digit=(unsigned)(*s++-'0');
  if(value>max/10 || (value==max/10 && digit>max%10))return false;
  value=value*10+digit;}
 *out=value;return true;
}
static inline bool np_int(const char *s,int32_t limit,int32_t *out) {
 bool neg=*s=='-';if(neg)++s;uint64_t value;
 if(!np_uint(s,(uint64_t)limit,&value))return false;
 *out=neg?-(int32_t)value:(int32_t)value;return true;
}
static inline bool np_valid(const struct np_frame *f) {
 if(!f->request||f->state>NP_FIX)return false;
 if(f->state!=NP_FIX)return !f->sequence&&!f->uptime_ms&&!f->lat_e7&&!f->lon_e7&&!f->accuracy_mm&&!f->age_ms&&!f->utc_ms&&!f->satellites&&!f->motion_valid&&!f->speed_mm_s&&!f->speed_accuracy_mm_s&&!f->course_e5&&!f->course_accuracy_e5;
 if(!f->sequence || f->lat_e7 < -900000000 || f->lat_e7>900000000 || f->lon_e7 < -1800000000 || f->lon_e7>1800000000 ||
    !f->accuracy_mm||f->accuracy_mm>100000000||f->age_ms>3000||f->satellites>12||f->motion_valid>1||
    (f->utc_ms && (f->utc_ms<1577836800000ULL || f->utc_ms>=4102444800000ULL)))return false;
 if(!f->motion_valid)return !f->speed_mm_s&&!f->speed_accuracy_mm_s&&!f->course_e5&&!f->course_accuracy_e5;
 return f->speed_mm_s<=1000000 && f->speed_accuracy_mm_s<=1000000 && f->course_e5<36000000 &&
        f->course_accuracy_e5>0 && f->course_accuracy_e5<=36000000;
}
static inline int np_encode(char *out,size_t n,const struct np_frame *f) {
 if(!np_valid(f))return -1;
 int size=snprintf(out,n,"#RPOS2: %lu,%lu,%lu,%lu,%ld,%ld,%lu,%lu,%llu,%lu,%lu,%lu,%lu,%lu,%lu",
 (unsigned long)f->request,(unsigned long)f->sequence,(unsigned long)f->uptime_ms,(unsigned long)f->state,
 (long)f->lat_e7,(long)f->lon_e7,(unsigned long)f->accuracy_mm,(unsigned long)f->age_ms,(unsigned long long)f->utc_ms,
 (unsigned long)f->satellites,(unsigned long)f->motion_valid,(unsigned long)f->speed_mm_s,(unsigned long)f->speed_accuracy_mm_s,
 (unsigned long)f->course_e5,(unsigned long)f->course_accuracy_e5);
 if(size<0 || (size_t)size>=n || n-(size_t)size<10)return -1;
 int tail=snprintf(out+size,n-(size_t)size,"*%08lX",(unsigned long)np_crc(out,(size_t)size));
 return tail==9 ? size+tail : -1;
}
static inline bool np_decode(const char *line,struct np_frame *out) {
 size_t n=strlen(line);if(n>=240 || n<19 || strncmp(line,"#RPOS2: ",8))return false;
 const char *star=strchr(line,'*');if(!star || strlen(star+1)!=8)return false;
 uint32_t crc=0;
 for(unsigned i=1;i<=8;++i){char c=star[i];unsigned d=c>='0'&&c<='9'?(unsigned)(c-'0'):c>='A'&&c<='F'?(unsigned)(c-'A'+10):16;
  if(d>15)return false;
  crc=(crc<<4)|d;}
 if(crc!=np_crc(line,(size_t)(star-line)))return false;
 char text[240];memcpy(text,line+8,(size_t)(star-line)-8);text[star-line-8]=0;
 char *fields[15];fields[0]=text;unsigned count=1;
 for(char *s=text;*s;++s)if(*s==','){if(count==15)return false;*s=0;fields[count++]=s+1;}
 if(count!=15)return false;
 struct np_frame f;memset(&f,0,sizeof(f));uint64_t values[15]={0};
 for(unsigned i=0;i<15;++i)if(i!=4&&i!=5 && !np_uint(fields[i],i==8?4102444799999ULL:UINT32_MAX,&values[i]))return false;
 if(!np_int(fields[4],900000000,&f.lat_e7)||!np_int(fields[5],1800000000,&f.lon_e7))return false;
 f.request=(uint32_t)values[0];f.sequence=(uint32_t)values[1];f.uptime_ms=(uint32_t)values[2];f.state=(uint32_t)values[3];
 f.accuracy_mm=(uint32_t)values[6];f.age_ms=(uint32_t)values[7];f.utc_ms=values[8];f.satellites=(uint32_t)values[9];
 f.motion_valid=(uint32_t)values[10];f.speed_mm_s=(uint32_t)values[11];f.speed_accuracy_mm_s=(uint32_t)values[12];
 f.course_e5=(uint32_t)values[13];f.course_accuracy_e5=(uint32_t)values[14];
 if(!np_valid(&f))return false;
 *out=f;return true;
}
static inline bool np_request(const char *s,uint32_t *id,unsigned *action) {
 if(strncmp(s,"AT#RPOS2=",9))return false;
 const char *p=s+9,*comma=strchr(p,',');
 if(!comma || comma-p<1 || comma-p>10 || strlen(comma+1)!=1 || comma[1]<'0'||comma[1]>'2')return false;
 char number[11];memcpy(number,p,(size_t)(comma-p));number[comma-p]=0;uint64_t value;
 if(!np_uint(number,UINT32_MAX,&value)||!value)return false;
 *id=(uint32_t)value;*action=(unsigned)(comma[1]-'0');return true;
}
#endif
