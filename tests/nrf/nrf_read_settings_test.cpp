#include "../../firmware/esp32/RehberV11Read/Esp32NrfSettings.h"
#include "modem_ca_fixture.h"
#include <iostream>
#include <vector>
using namespace rehber_v11;
static std::vector<uint8_t> disk,staged;
static int fault=0,opens=0,closes=0,writes=0;
esp_err_t nvs_flash_init_partition(const char *p){assert(!strcmp(p,"routes"));return fault==1?ESP_FAIL:ESP_OK;}
esp_err_t nvs_open_from_partition(const char *p,const char *ns,int mode,nvs_handle_t *h){
 assert(!strcmp(p,"routes")&&!strcmp(ns,"nrfcell")); // Navigation must never be opened or erased.
 if(fault==2)return ESP_FAIL;
 if(mode==NVS_READONLY&&disk.empty())return ESP_ERR_NVS_NOT_FOUND;
 *h=42;++opens;return ESP_OK;
}
esp_err_t nvs_get_blob(nvs_handle_t h,const char *key,void *out,size_t *n){
 assert(h==42&&!strcmp(key,"rcf1"));if(fault==3)return ESP_FAIL;
 if(fault==9)return ESP_ERR_NVS_NOT_FOUND;
 if(!out){*n=disk.size();return ESP_OK;}if(fault==4)return ESP_FAIL;
 assert(*n>=disk.size());memcpy(out,disk.data(),disk.size());*n=disk.size();if(fault==5)--*n;return ESP_OK;
}
esp_err_t nvs_set_blob(nvs_handle_t h,const char *key,const void *p,size_t n){
 assert(h==42&&!strcmp(key,"rcf1"));++writes;if(fault==6)return ESP_FAIL;
 staged.assign(static_cast<const uint8_t*>(p),static_cast<const uint8_t*>(p)+n);return ESP_OK;
}
esp_err_t nvs_commit(nvs_handle_t h){assert(h==42);if(fault==7)return ESP_FAIL;disk=staged;if(fault==8)disk.back()^=1;return ESP_OK;}
void nvs_close(nvs_handle_t h){assert(h==42);++closes;}
void put16(std::vector<uint8_t>& b,size_t at,unsigned n){b[at]=uint8_t(n);b[at+1]=uint8_t(n>>8);}
void crc(std::vector<uint8_t>& b){auto c=crc32(b.data(),b.size()-4);for(unsigned i=0;i<4;++i)b[b.size()-4+i]=uint8_t(c>>(8*i));}
std::vector<uint8_t> record(std::string a="internet",std::string h="reader.example",std::string t=std::string(64,'a'),std::string p=testCaPem){
 std::vector<uint8_t>b(16+a.size()+h.size()+t.size()+p.size());memcpy(b.data(),"RCF1",4);b[4]=uint8_t(a.size());b[5]=uint8_t(h.size());put16(b,6,t.size());put16(b,8,p.size());
 size_t at=12;for(auto s:{a,h,t,p}){memcpy(b.data()+at,s.data(),s.size());at+=s.size();}crc(b);return b;
}
int main(){unsigned cases=0;const auto good=record();NrfCellularSettings settings;
 Esp32NrfSettings io;NrfCellularSettingsStore store(io);
 assert(store.restore(settings)==StoreResult::IoError);assert(io.begin());assert(store.restore(settings)==StoreResult::Missing);++cases;
 assert(store.save(good.data(),good.size(),settings)&&settings.ready());NrfCellularSettings fresh;
 assert(store.restore(fresh)==StoreResult::Ok&&fresh.ready()&&!strcmp(fresh.apn,"internet"));++cases;
 // Every single-byte corruption and every truncation rejected, no writes.
 const int before=writes;
 for(size_t i=0;i<good.size();++i){auto b=good;b[i]^=1;assert(!store.save(b.data(),b.size(),settings)&&settings.ready());++cases;}
 for(size_t n=0;n<good.size();++n){assert(!NrfCellularSettings::decode(good.data(),n,fresh)&&!fresh.ready());++cases;}
 assert(writes==before);
 for(auto b:{record("a\"AT+X"),record(".bad"),record("internet","evil.example\rAT"),record("internet","192.0.2.1"),record("internet","a.b","short"),record("internet","a.b",std::string(32,'x'),"bad")}){
   assert(!NrfCellularSettings::decode(b.data(),b.size(),fresh));++cases;
 }
 std::string maxPem="-----BEGIN CERTIFICATE-----\n"+std::string(RC_CA_MAX-55,'A')+"\n-----END CERTIFICATE-----\n";
 assert(maxPem.size()==RC_CA_MAX);
 auto tooLarge=record("internet","ocr.example.com",std::string(64,'a'),maxPem+"\n");
 assert(!NrfCellularSettings::decode(tooLarge.data(),tooLarge.size(),fresh));++cases;
 auto largest=record(std::string(63,'a'),std::string(59,'a')+".com",std::string(128,'t'),maxPem);
 assert(largest.size()==3854&&NrfCellularSettings::decode(largest.data(),largest.size(),fresh));++cases;
 for(int f=1;f<=9;++f){fault=0;disk=good;Esp32NrfSettings backend;assert(backend.begin());NrfCellularSettingsStore s(backend);assert(s.restore(settings)==StoreResult::Ok);
   fault=f;if(f==1)assert(!backend.begin());
   assert(!s.save(good.data(),good.size(),settings)&&!settings.ready());assert(opens==closes);++cases;
 }
 fault=0;disk=good;
 for(size_t cut=0;cut<good.size()+2;++cut){NrfCellularSettingsUpload u;assert(u.begin(0xfffffff0));
   int result=0;for(size_t i=0;i<cut;++i){uint8_t b=i==0?uint8_t(good.size()):i==1?uint8_t(good.size()>>8):good[i-2];result=u.feed(b,3,store,settings);}
   assert(result==0);const int n=writes;u.cancel();assert(!u.active()&&u.feed('P',4,store,settings)==-1&&writes==n);++cases;
 }
 for(uint16_t size:{uint16_t(0),uint16_t(15),uint16_t(4367),uint16_t(65535)}){NrfCellularSettingsUpload u;assert(u.begin(0));assert(u.feed(uint8_t(size),1,store,settings)==0);assert(u.feed(uint8_t(size>>8),1,store,settings)==-1&&!u.active());++cases;}
 {NrfCellularSettingsUpload u;assert(u.begin(0xfffffff0));assert(u.expired(uint32_t(0xfffffff0+15000u)));assert(u.feed(0,uint32_t(0xfffffff0+15000u),store,settings)==-1);++cases;}
 for(const auto &b:{good,largest}){NrfCellularSettingsUpload u;assert(u.begin(0));assert(!u.begin(1));u.feed(uint8_t(b.size()),1,store,settings);u.feed(uint8_t(b.size()>>8),1,store,settings);int result=0;
  for(auto x:b)result=u.feed(x,2,store,settings);
  assert(result==1&&settings.ready()&&u.receipt()==u32(b.data()+b.size()-4));++cases;}
 std::vector<uint8_t> clear(16);memcpy(clear.data(),"RCF1",4);clear[10]=1;crc(clear);
 assert(store.save(clear.data(),clear.size(),settings)&&!settings.ready());assert(store.restore(fresh)==StoreResult::Ok&&!fresh.ready());++cases;
 for(size_t n:{size_t(15),size_t(4367)}){disk.assign(n,0);assert(store.restore(fresh)==StoreResult::Corrupt&&!fresh.ready());++cases;}
 assert(opens==closes);
 std::cout<<cases<<" settings Nordic storage/upload scenarios PASS; mocked NVS, no physical power cuts\n";
}
