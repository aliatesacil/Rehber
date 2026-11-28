#pragma once
#include <cstddef>
#include <algorithm>
constexpr int ERR_MP3_NONE=0,MPEG2=2;
using HMP3Decoder=void*;
struct MP3FrameInfo {int layer=3,version=MPEG2,bitrate=32000,nChans=1,samprate=16000,bitsPerSample=16,outputSamps=576;};
inline HMP3Decoder MP3InitDecoder(){return reinterpret_cast<void*>(3);}
inline void MP3FreeDecoder(HMP3Decoder){}
inline int MP3GetNextFrameInfo(HMP3Decoder,MP3FrameInfo* i,unsigned char*){*i={};return 0;}
inline void MP3GetLastFrameInfo(HMP3Decoder,MP3FrameInfo* i){*i={};}
inline int MP3Decode(HMP3Decoder,unsigned char** p,int* n,int16_t* pcm,int){std::fill(pcm,pcm+576,1000);*p+=*n;*n=0;return 0;}
