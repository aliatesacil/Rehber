#ifndef REHBER_U575_JPEG_FRAME_H
#define REHBER_U575_JPEG_FRAME_H
#include <cstddef>
#include <cstdint>
namespace rehber_v11 {
// Structural baseline JPEG validation only; not entropy decoding or OCR quality proof.
inline size_t jpegFrameBytes(const uint8_t* p,size_t n,uint16_t w=1600,uint16_t h=1200){
 if(!p||n<4||p[0]!=0xff||p[1]!=0xd8)return 0;
 size_t i=2;bool sof=false,scan=false,qt=false,ht=false,inScan=false;
 uint8_t qmask=0,dc=0,ac=0,ids[3]={},qids[3]={};size_t entropy=0;
 while(i<n){
  if(p[i++]!=0xff){if(inScan){++entropy;continue;}return 0;}
  while(i<n&&p[i]==0xff)++i;
  if(i>=n)return 0;
  uint8_t m=p[i++];
  if(inScan&&m==0x00){++entropy;continue;}
  if(inScan&&m>=0xd0&&m<=0xd7)continue;
  if(m==0xd9){if(!sof||!scan||!qt||!ht||!entropy||n-i>3)return 0;return i;}
  if(m==0x00||m==0xd8||m==0x01||(m>=0xd0&&m<=0xd7))return 0;
  inScan=false;
  if(i+2>n)return 0;
  const size_t len=(size_t(p[i])<<8)|p[i+1];
  if(len<2||len>n-i)return 0;
  if(m==0xc0){
   if(sof||len!=17||p[i+2]!=8||p[i+7]!=3||((uint16_t(p[i+3])<<8)|p[i+4])!=h||((uint16_t(p[i+5])<<8)|p[i+6])!=w)return 0;
   for(size_t c=0;c<3;++c){ids[c]=p[i+8+c*3];qids[c]=p[i+10+c*3];const auto sv=p[i+9+c*3];if(!ids[c]||qids[c]>3||!(sv>>4)||!(sv&15)||(sv>>4)>4||(sv&15)>4)return 0;for(size_t j=0;j<c;++j)if(ids[c]==ids[j])return 0;}
   sof=true;
  }else if(m>=0xc1&&m<=0xcf&&m!=0xc4)return 0;
  if(m==0xdb){size_t k=i+2;while(k<i+len){const uint8_t t=p[k++];if((t>>4)!=0||(t&15)>3||i+len-k<64)return 0;for(size_t j=0;j<64;++j)if(!p[k+j])return 0;k+=64;qmask|=uint8_t(1U<<(t&15));}qt=qmask!=0;}
  if(m==0xc4){size_t k=i+2;while(k<i+len){const uint8_t t=p[k++];if((t>>4)>1||(t&15)>3||i+len-k<16)return 0;size_t symbols=0;int slots=1;for(size_t j=0;j<16;++j){slots=slots*2-p[k+j];if(slots<0)return 0;symbols+=p[k+j];}k+=16;if(!symbols||symbols>256||symbols>i+len-k)return 0;for(size_t j=0;j<symbols;++j){const uint8_t v=p[k+j];if((t>>4)==0){if(v>11)return 0;}else if((v&15)>10||(!(v&15)&&v!=0&&v!=0xf0))return 0;}k+=symbols;if(t>>4)ac|=uint8_t(1U<<(t&15));else dc|=uint8_t(1U<<(t&15));}ht=dc&&ac;}
  if(m==0xda){if(!sof||scan||!qt||!ht||len!=12||p[i+2]!=3||p[i+9]!=0||p[i+10]!=63||p[i+11]!=0)return 0;uint8_t seen=0;for(size_t c=0;c<3;++c){const auto id=p[i+3+c*2],t=p[i+4+c*2];if((t>>4)>3||(t&15)>3||!(dc&(1U<<(t>>4)))||!(ac&(1U<<(t&15))))return 0;size_t j=0;while(j<3&&ids[j]!=id)++j;if(j==3||(seen&(1U<<j))||!(qmask&(1U<<qids[j])))return 0;seen|=uint8_t(1U<<j);}scan=true;inScan=true;}
  i+=len;
 }
 return 0;
}
}
#endif
