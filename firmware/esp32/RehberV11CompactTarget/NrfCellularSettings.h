#ifndef REHBER_V11_COMPACT_TARGET_NRFCELLULARSETTINGS_H
#define REHBER_V11_COMPACT_TARGET_NRFCELLULARSETTINGS_H
#include "NrfOcrTransfer.h"
#include "RouteStore.h"
namespace rehber_v11 {
using rehber_v10::StoreResult;
using rehber_v10::crc32;
using rehber_v10::u32;
// Keep the Android RCF1 framing limit; semantic PEM limit is3584 bytes.
constexpr size_t MAX_CELLULAR_SETTINGS_BYTES=4366;
inline void eraseSettingsMemory(void *address,size_t size){
  volatile uint8_t *p=static_cast<volatile uint8_t*>(address);
  while(size--)*p++=0;
}
struct NrfCellularSettings {
  char apn[64]={},host[64]={},token[129]={},pem[RC_CA_MAX+1]={};
  void clear(){eraseSettingsMemory(apn,sizeof(apn));eraseSettingsMemory(host,sizeof(host));
    eraseSettingsMemory(token,sizeof(token));eraseSettingsMemory(pem,sizeof(pem));}
  NrfOcrEndpoint endpoint()const{return {apn,host,token,pem};}
  bool ready()const{
    const size_t a=strnlen(apn,sizeof(apn)),h=strnlen(host,sizeof(host)),t=strnlen(token,sizeof(token)),c=strnlen(pem,sizeof(pem));
    if(!cell_label(apn,a,false)||!cell_label(host,h,true)||t<32||t>128||c>RC_CA_MAX||!cell_pem(pem,c))return false;
    for(size_t i=0;i<t;i++)if(!((token[i]>='a'&&token[i]<='z')||(token[i]>='A'&&token[i]<='Z')||(token[i]>='0'&&token[i]<='9')||strchr("-._~+/=",token[i])))return false;
    return true;
  }
  // RCF1: magic4, APNlen8, hostlen8, tokenlen16, PEMlen16, flags16,
  // concatenated ASCII (no NUL), CRC32LE. flags1 with zero lengths clears.
  static bool decode(const uint8_t *p,size_t n,NrfCellularSettings &out){
    out.clear();
    if(!p||n<16||n>MAX_CELLULAR_SETTINGS_BYTES||memcmp(p,"RCF1",4)||crc32(p,n-4)!=u32(p+n-4))return false;
    const size_t a=p[4],h=p[5],t=p[6]|size_t(p[7])<<8,c=p[8]|size_t(p[9])<<8;
    const unsigned flags=p[10]|unsigned(p[11])<<8;
    if(flags==1)return n==16&&!a&&!h&&!t&&!c;
    if(flags||!a||a>63||h<3||h>63||t<32||t>128||c<128||c>RC_CA_MAX||n!=16+a+h+t+c)return false;
    for(size_t i=12;i<n-4;++i)if(!p[i]||p[i]>127)return false;
    size_t at=12;memcpy(out.apn,p+at,a);at+=a;memcpy(out.host,p+at,h);at+=h;
    memcpy(out.token,p+at,t);at+=t;memcpy(out.pem,p+at,c);
    if(out.ready())return true;
    out.clear();return false;
  }
  void defaults(const char *a,const char *h,const char *t,const char *p){
    clear();const char *from[]={a,h,t,p};char *to[]={apn,host,token,pem};
    const size_t capacities[]={sizeof(apn),sizeof(host),sizeof(token),sizeof(pem)};
    for(unsigned i=0;i<4;++i){size_t n=0;if(!from[i]){clear();return;}
      while(n<capacities[i]&&from[i][n])++n;
      if(n==capacities[i]){clear();return;}memcpy(to[i],from[i],n);
    }
    if(!ready())clear();
  }
};
class NrfCellularSettingsIo {
 public:
  virtual ~NrfCellularSettingsIo()=default;
  virtual StoreResult read(uint8_t *out,size_t capacity,size_t &size)=0;
  virtual bool writeCommitted(const uint8_t *bytes,size_t size)=0;
};
class NrfCellularSettingsStore {
 public:
  explicit NrfCellularSettingsStore(NrfCellularSettingsIo &io):io_(io){}
  ~NrfCellularSettingsStore(){clearScratch();}
  StoreResult restore(NrfCellularSettings &out){
    out.clear();size_t n=0;StoreResult result=io_.read(check_,sizeof(check_),n);
    if(result==StoreResult::Ok && (n>sizeof(check_)||!NrfCellularSettings::decode(check_,n,out)))result=StoreResult::Corrupt;
    clearScratch();return result;
  }
  bool save(const uint8_t *bytes,size_t size,NrfCellularSettings &out){
    if(!NrfCellularSettings::decode(bytes,size,candidate_)){clearScratch();return false;}
    // The caller guarantees idle consumers. A failed/uncertain write disables
    // live configuration until a verified retry or a valid record on reboot.
    out.clear();bool ok=io_.writeCommitted(bytes,size);size_t n=0;
    if(ok)ok=io_.read(check_,sizeof(check_),n)==StoreResult::Ok&&n==size&&
      memcmp(bytes,check_,size)==0&&NrfCellularSettings::decode(check_,n,out);
    if(!ok)out.clear();
    clearScratch();return ok;
  }
 private:
  void clearScratch(){eraseSettingsMemory(check_,sizeof(check_));candidate_.clear();}
  NrfCellularSettingsIo &io_;uint8_t check_[MAX_CELLULAR_SETTINGS_BYTES]={};NrfCellularSettings candidate_;
};
class NrfCellularSettingsUpload {
 public:
  ~NrfCellularSettingsUpload(){cancel();}
  bool begin(uint32_t now){if(active_)return false;cancel();receipt_=0;active_=true;at_=now;return true;}
  void cancel(){active_=false;used_=expected_=lengthBytes_=0;eraseSettingsMemory(bytes_,sizeof(bytes_));}
  bool active()const{return active_;}
  bool expired(uint32_t now)const{return active_&&uint32_t(now-at_)>=15000;}
  uint32_t receipt()const{return receipt_;}
  int feed(uint8_t b,uint32_t now,NrfCellularSettingsStore &store,NrfCellularSettings &settings){
    if(!active_||expired(now)){cancel();return -1;}
    if(lengthBytes_<2){expected_|=uint16_t(b)<<(8*lengthBytes_++);
      if(lengthBytes_==2&&(expected_<16||expected_>sizeof(bytes_))){cancel();return -1;}return 0;}
    bytes_[used_++]=b;if(used_<expected_)return 0;
    const bool ok=store.save(bytes_,used_,settings);if(ok)receipt_=u32(bytes_+used_-4);
    cancel();return ok?1:-1;
  }
 private:
  uint8_t bytes_[MAX_CELLULAR_SETTINGS_BYTES]={},lengthBytes_=0;
  uint16_t used_=0,expected_=0;uint32_t at_=0,receipt_=0;bool active_=false;
};
}

#endif // REHBER_V11_COMPACT_TARGET_NRFCELLULARSETTINGS_H
