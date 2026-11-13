#pragma once
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <string>
#include <map>
constexpr char testCaPem[]="-----BEGIN CERTIFICATE-----\n"
 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\n"
 "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\n"
 "-----END CERTIFICATE-----\n";
// Synthetic envelope, deliberately not an X.509 certificate or trust anchor.
struct CaFileModel {
 std::string file=testCaPem,uploaded;bool exists=true,opened=false,corrupt=false,badChecksum=false,writeFail=false;
 size_t position=0,left=0,txChunk=96;unsigned writes=0,deletes=0,opens=0,closes=0;
 std::map<std::string,std::string> overrides;
 bool command(const std::string &c,std::string &rx){
  if(c.rfind("AT+QF",0)!=0)return false;
  auto it=overrides.find(c);if(it!=overrides.end()){rx+=it->second;return true;}
  if(c=="AT+QFLST=\"UFS:rhbca.pem\"\r")rx+=exists?"\r\n+QFLST: \"UFS:rhbca.pem\","+std::to_string(file.size())+"\r\nOK\r\n":"\r\n+CME ERROR: 405\r\n";
  else if(c=="AT+QFOPEN=\"UFS:rhbca.pem\",2\r"){
   assert(exists&&!opened);opened=true;++opens;position=0;rx+="\r\n+QFOPEN: 7\r\nOK\r\n";
  }else if(c.rfind("AT+QFREAD=7,",0)==0){
   assert(opened);size_t count=std::stoul(c.substr(12));count=std::min(count,file.size()-position);
   rx+="\r\nCONNECT "+std::to_string(count)+"\r\n"+file.substr(position,count)+"\r\nOK\r\n";position+=count;
  }else if(c=="AT+QFCLOSE=7\r"){assert(opened);opened=false;++closes;rx+="\r\nOK\r\n";}
  else if(c=="AT+QFDEL=\"UFS:rhbca.pem\"\r"){assert(exists&&!opened);exists=false;file.clear();++deletes;rx+="\r\nOK\r\n";}
  else if(c.rfind("AT+QFUPL=\"UFS:rhbca.pem\",",0)==0){assert(!exists&&!opened);++writes;uploaded.clear();left=std::stoul(c.substr(c.find(',')+1));assert(c.find(",5,0\r")!=std::string::npos);rx+="\r\nCONNECT\r\n";}
  else assert(false);
  return true;
 }
 int write(const uint8_t *p,size_t n,std::string &rx){
  assert(left&&n<=96);if(writeFail)return -1;
  const size_t take=std::min({n,left,txChunk});uploaded.append(reinterpret_cast<const char*>(p),take);left-=take;
  if(!left){
   exists=true;file=uploaded;if(corrupt)file[file.size()/2]^=1;
   unsigned sum=0;for(size_t i=0;i<uploaded.size();++i)sum^=unsigned(uint8_t(uploaded[i]))<<(i%2?0:8);
   if(badChecksum)sum^=1;
   char result[64];std::snprintf(result,sizeof(result),"\r\n+QFUPL: %u,%x\r\nOK\r\n",unsigned(uploaded.size()),sum);rx+=result;
  }
  return int(take);
 }
};
