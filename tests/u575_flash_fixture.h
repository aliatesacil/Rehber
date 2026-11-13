#pragma once
#include <array>
#include <vector>
#include <algorithm>
struct FlashModel:rehber_v11::RouteFlashIo {
 std::array<std::array<uint8_t,8192>,2> pages;
 std::array<std::array<bool,512>,2> ecc{};bool supported_=true;
 int cut=-1,partial=0,operations=0,readFail=-1,reads=0;unsigned erases=0,programs=0;
 FlashModel(){for(auto& p:pages)p.fill(255);}
 bool supported()const override{return supported_;}
 rehber_v11::FlashRead read(unsigned s,size_t o,uint8_t* p,size_t n)override{
  assert(s<2&&o<8192&&n&&n<=8192-o&&p);
  if(reads++==readFail)return rehber_v11::FlashRead::IoError;
  for(size_t q=o/16;q<=(o+n-1)/16;++q)if(ecc[s][q])return rehber_v11::FlashRead::Corrupt;
  memcpy(p,pages[s].data()+o,n);return rehber_v11::FlashRead::Ok;
 }
 bool erase(unsigned s)override{
  assert(s<2);++erases;
  if(operations++==cut){std::fill_n(pages[s].begin(),size_t(partial)*512,255);return false;}
  pages[s].fill(255);ecc[s].fill(false);return true;
 }
 bool program(unsigned s,size_t o,const uint8_t* p)override{
  assert(s<2&&o%16==0&&o+16<=8192&&p);++programs;
  // U5 ECC forbids a second programming cycle even when stored bits are all FF.
  for(size_t i=0;i<16;++i)assert(pages[s][o+i]==255);
  bool fail=operations++==cut;size_t n=fail?size_t(partial):16;
  for(size_t i=0;i<n;++i)pages[s][o+i]&=p[i];
  if(fail&&n&&n<16)ecc[s][o/16]=true;
  return !fail;
 }
 void reboot(){cut=readFail=-1;operations=reads=0;}
};
static std::vector<uint8_t> storedBlob(unsigned points=2,int32_t offset=0){
 std::vector<uint8_t> b(12+points*9);memcpy(b.data(),"RBR2",4);b[4]=uint8_t(points);b[5]=uint8_t(points>>8);
 auto put=[&](size_t at,uint32_t v){for(unsigned i=0;i<4;++i)b[at+i]=uint8_t(v>>(8*i));};
 for(unsigned i=0;i<points;++i){put(8+i*9,uint32_t(410000000+offset+int32_t(i)*3000));put(12+i*9,290000000);b[16+i*9]=i+1==points?4:3;}
 put(b.size()-4,rehber_v10::crc32(b.data(),b.size()-4));return b;
}
