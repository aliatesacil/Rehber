#include "../../firmware/esp32/RehberV10/Esp32RouteStorage.h"
#include "../../firmware/esp32/RehberV10/RouteUpload.h"
#include <cassert>
#include <iostream>
#include <vector>
using namespace rehber_v10;
static std::vector<uint8_t> disk,staged;
static int fault=0,opens=0,closes=0,writes=0,commits=0;
esp_err_t nvs_flash_init_partition(const char *p){assert(!strcmp(p,"routes"));return fault==1?ESP_FAIL:ESP_OK;}
esp_err_t nvs_open_from_partition(const char *p,const char *n,int mode,nvs_handle_t *h){
 assert(!strcmp(p,"routes")&&!strcmp(n,"navigation"));
 if(fault==2)return ESP_FAIL;
 if(mode==NVS_READONLY&&disk.empty())return ESP_ERR_NVS_NOT_FOUND;
 *h=42;++opens;return ESP_OK;
}
esp_err_t nvs_get_blob(nvs_handle_t h,const char *key,void *out,size_t *n){
 assert(h==42&&!strcmp(key,"rbr2"));
 if(fault==3)return ESP_FAIL;
 if(fault==9)return ESP_ERR_NVS_NOT_FOUND;
 if(!out){*n=disk.size();return ESP_OK;}
 if(fault==4)return ESP_FAIL;
 assert(*n>=disk.size());memcpy(out,disk.data(),disk.size());*n=disk.size();
 if(fault==5)--*n;
 return ESP_OK;
}
esp_err_t nvs_set_blob(nvs_handle_t h,const char *key,const void *p,size_t n){
 assert(h==42&&!strcmp(key,"rbr2"));++writes;
 if(fault==6)return ESP_FAIL;
 staged.assign(static_cast<const uint8_t*>(p),static_cast<const uint8_t*>(p)+n);return ESP_OK;
}
esp_err_t nvs_commit(nvs_handle_t h){assert(h==42);++commits;if(fault==7)return ESP_FAIL;disk=staged;if(fault==8)disk.back()^=1;return ESP_OK;}
void nvs_close(nvs_handle_t h){assert(h==42);++closes;}
void put(std::vector<uint8_t>& b,size_t at,uint32_t v){for(int j=0;j<4;++j)b[at+j]=uint8_t(v>>(8*j));}
std::vector<uint8_t> blob(){std::vector<uint8_t>b(30);memcpy(b.data(),"RBR2",4);b[4]=2;put(b,8,410000000);put(b,12,290000000);b[16]=3;put(b,17,410005000);put(b,21,290000000);b[25]=4;put(b,26,crc32(b.data(),26));return b;}
struct Motor:HapticIo{int starts=0;void allOff()override{}bool drive(HapticSide)override{++starts;return true;}};
int main(){int cases=0;const auto good=blob();
 {Esp32RouteStorage io;RouteStore store(io);Motor m;HapticCues h(m);RouteGuidance g(h);
 assert(store.restore(g)==StoreResult::IoError);assert(!store.save(good.data(),good.size()));++cases;
 assert(io.begin());assert(store.restore(g)==StoreResult::Missing&&!g.active()&&!g.count());++cases;
 assert(store.save(good.data(),good.size()));assert(store.restore(g)==StoreResult::Ok&&g.count()==2&&!g.active()&&!m.starts);++cases;
 g.start(0);assert(store.restore(g)==StoreResult::Ok&&!g.active()&&g.state()==GuidanceState::Stopped);++cases;
 auto bad=good;bad.back()^=1;const int oldWrites=writes;assert(!store.save(bad.data(),bad.size())&&writes==oldWrites);++cases;}
 for(int f=1;f<=9;++f){fault=0;disk=good;Esp32RouteStorage io;RouteStore store(io);Motor m;HapticCues h(m);RouteGuidance g(h);g.load(good.data(),good.size());g.start(0);
 fault=f;const bool ready=io.begin();assert(ready==(f!=1));
 if(f<=5||f==9){assert(store.restore(g)!=StoreResult::Ok&&!g.active());++cases;}
 if(f<=8){assert(!store.save(good.data(),good.size()));++cases;}
 assert(opens==closes);
 }
 fault=0;
 // Every truncated route simulates a partial result exposed by a failed write.
 for(size_t cut=0;cut<good.size();++cut){disk.assign(good.begin(),good.begin()+cut);Esp32RouteStorage io;assert(io.begin());RouteStore store(io);Motor m;HapticCues h(m);RouteGuidance g(h);assert(store.restore(g)!=StoreResult::Ok&&!g.count()&&!g.active()&&!m.starts);++cases;}
 for(size_t size:{size_t(913),size_t(4096)}){disk.assign(size,0);Esp32RouteStorage io;assert(io.begin());RouteStore store(io);Motor m;HapticCues h(m);RouteGuidance g(h);assert(store.restore(g)==StoreResult::Corrupt&&!g.count());++cases;}
 // Full-size corrupt data must also be rejected at boot.
 disk=good;disk[16]=4;put(disk,26,crc32(disk.data(),26));
 {Esp32RouteStorage io;assert(io.begin());RouteStore store(io);Motor m;HapticCues h(m);RouteGuidance g(h);assert(store.restore(g)==StoreResult::Corrupt&&!g.active());++cases;}
 for(int f:{0,6,7,8}){fault=0;disk=good;Esp32RouteStorage io;assert(io.begin());RouteStore store(io);Motor m;HapticCues h(m);RouteGuidance g(h);assert(g.load(good.data(),good.size()));auto next=good;next.resize(39);next[4]=3;next[25]=3;put(next,26,410010000);put(next,30,290000000);next[34]=4;put(next,35,crc32(next.data(),35));
 RouteUpload u;assert(u.begin(0));u.feed(uint8_t(next.size()),1,g,&store);u.feed(0,1,g,&store);fault=f;int result=0;for(auto b:next)result=u.feed(b,1,g,&store);
 assert(result==(f?-1:1)&&!g.active()&&g.count()==(f?2:3));assert(opens==closes);++cases;
 // A fresh boot accepts only a validated saved route, and never starts it.
 fault=0;Motor m2;HapticCues h2(m2);RouteGuidance fresh(h2);const auto status=store.restore(fresh);
 assert(status==(f==8?StoreResult::Corrupt:StoreResult::Ok)&&!fresh.active()&&!m2.starts);++cases;
 }
 std::cout<<cases<<" route storage/NVS scenarios PASS; simulated I/O failures, not physical power cuts\n";
}
