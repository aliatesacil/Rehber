#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <cstdio>
namespace rehber_v10 {
enum class PdpState { Off, Configuring, Activating, Checking, Active };
// First provisioning path: IPv4 context 1, APN, no PAP/CHAP credentials.
// No default carrier/APN. Credentials/authenticated profiles need an extension.
inline bool pdpConfigCommand(const char *apn,char *out,size_t capacity){
 if(!apn||!out)return false;
 size_t length=0;
 for(;length<64&&apn[length];++length){const char c=apn[length];
  if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='-'))return false;
 }
 if(!length||length>63||apn[0]=='.'||apn[length-1]=='.')return false;
 const int size=snprintf(out,capacity,"AT+QICSGP=1,1,\"%s\",\"\",\"\",0\r",apn);
 return size>0&&size<int(capacity)&&size<=96;
}
inline bool ipv4Unicast(const char *ip){
 if(!ip)return false;
 unsigned octets[4]={};const char *p=ip;
 for(unsigned n=0;n<4;++n){unsigned digits=0,value=0;
  while(*p>='0'&&*p<='9'){if(++digits>3)return false;value=value*10+unsigned(*p++-'0');}
  if(!digits||value>255)return false;
  octets[n]=value;
  if(n<3){if(*p++!='.')return false;}else if(*p)return false;
 }
 return octets[0]>0&&octets[0]<224&&octets[0]!=127&&!(octets[0]==169&&octets[1]==254);
}
// 1 context1 deactivation, 0 unrelated, -1 malformed deactivation URC.
inline int pdpDeactivation(const char *line){
 constexpr char prefix[]="+QIURC: \"pdpdeact\",";
 if(strncmp(line,prefix,sizeof(prefix)-1))return 0;
 const char *p=line+sizeof(prefix)-1;while(*p==' ')++p;
 unsigned id=0,digits=0;while(*p>='0'&&*p<='9'){if(++digits>2)return -1;id=id*10+unsigned(*p++-'0');}
 while(*p==' ')++p;
 if(!digits||*p||id<1||id>15)return -1;
 return id==1?1:0;
}
// 0 other context; 1 active IPv4 context1; -1 malformed/inactive/unsupported context1.
inline int parsePdpContext(const char *line,char (&ip)[16]){
 constexpr char prefix[]="+QIACT: ";if(strncmp(line,prefix,sizeof(prefix)-1))return -1;
 const char *p=line+sizeof(prefix)-1;unsigned id=0,digits=0;
 while(*p>='0'&&*p<='9'){if(++digits>2)return -1;id=id*10+unsigned(*p++-'0');}
 if(!digits||id<1||id>15||*p++!=',')return -1;
 if(id!=1)return 0;
 if(strncmp(p,"1,1,\"",5))return -1;
 p+=5;size_t used=0;char candidate[16]={};
 while(*p&&*p!='"'){if(used>=15)return -1;candidate[used++]=*p++;}
 if(*p!='"'||p[1]||!ipv4Unicast(candidate))return -1;
 memcpy(ip,candidate,sizeof(ip));return 1;
}
}
