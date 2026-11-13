#ifndef REHBER_CELL_POLICY_H
#define REHBER_CELL_POLICY_H
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdio.h>
/* UTC 2020..2099, not authenticated time. GNSS source must be qualified by host. */
static inline bool cell_utc_valid(uint64_t s){return s>=1577836800ULL&&s<4102444800ULL;}
static inline bool cell_label(const char*s,size_t n,bool host){
 if(!s||!n||n>63)return false;
 size_t label=0;bool letter=false,dot=false;
 for(size_t i=0;i<n;i++){unsigned char c=(unsigned char)s[i];
  if(c=='.'){if(!label||s[i-1]=='-')return false;label=0;dot=true;continue;}
  bool alpha=(c>='a'&&c<='z')||(c>='A'&&c<='Z');letter|=alpha;
  if((!alpha&&(c<'0'||c>'9')&&c!='-')||(!label&&c=='-'))return false;
  label++;
 }
 return label&&s[n-1]!='-'&&(!host||(dot&&letter));
}
static inline bool cell_pem(const char*p,size_t n){
 static const char begin[]="-----BEGIN CERTIFICATE-----\n",end[]="-----END CERTIFICATE-----\n";
 if(!p||n<128||n<sizeof(begin)+sizeof(end)||memcmp(p,begin,sizeof(begin)-1)||memcmp(p+n-(sizeof(end)-1),end,sizeof(end)-1))return false;
 /* One LF PEM certificate. No AT quotes/control injection, multiple certs or keys. */
 for(size_t i=sizeof(begin)-1;i<n-(sizeof(end)-1);i++){
  unsigned char c=(unsigned char)p[i];if(!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='+'||c=='/'||c=='='||c=='\n'))return false;
 }
 return true; /* Modem performs actual DER/certificate parsing. */
}
/* Read mode is deliberately0. Optional cell fields are not used as evidence. */
static inline int cell_registration(const char*s){
 if(!s||strlen(s)<3||s[0]!='0'||s[1]!=',')return -1;
 unsigned at=2,status=0,digits=0;
 while(s[at]>='0'&&s[at]<='9'){if(++digits>2)return -1;status=status*10+(unsigned)(s[at++]-'0');}
 if(!digits||(status>5&&status!=90)||(s[at]&&s[at]!=','))return -1;
 bool quoted=false;
 for(;s[at];at++){
  char c=s[at];if(c=='"'){quoted=!quoted;continue;}
  if(c==','&&!quoted)continue;
  if((c>='0'&&c<='9')||(quoted&&((c>='a'&&c<='f')||(c>='A'&&c<='F'))))continue;
  return -1;
 }
 return quoted?-1:(int)status;
}
static inline bool cell_calendar(uint64_t utc,char out[21]){
 if(!cell_utc_valid(utc))return false;
 unsigned year=1970,month=1,days=(unsigned)(utc/86400);
 const unsigned lengths[]={31,28,31,30,31,30,31,31,30,31,30,31};
 for(;;){unsigned n=365+(year%4==0&&(year%100!=0||year%400==0));if(days<n)break;days-=n;year++;}
 for(;;){unsigned n=lengths[month-1]+(month==2&&year%4==0&&(year%100!=0||year%400==0));if(days<n)break;days-=n;month++;}
 return snprintf(out,21,"%02u/%02u/%02u,%02u:%02u:%02u+00",year%100,month,days+1,(unsigned)(utc/3600%24),(unsigned)(utc/60%60),(unsigned)(utc%60))==20;
}
/* Strip only optional leading CRLF and exact trailing OK. No partial match. */
static inline bool cell_value(char*p,const char*prefix,char**value){
 if(p[0]=='\r'&&p[1]=='\n')p+=2;
 size_t n=strlen(prefix),len=strlen(p);if(len<n+6||memcmp(p,prefix,n)||strcmp(p+len-6,"\r\nOK\r\n"))return false;
 p[len-6]=0;*value=p+n;return true;
}
#endif
