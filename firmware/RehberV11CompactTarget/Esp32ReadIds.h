#ifndef REHBER_V11_COMPACT_TARGET_ESP32READIDS_H
#define REHBER_V11_COMPACT_TARGET_ESP32READIDS_H
#include <bootloader_random.h>
#include <esp_random.h>
#include <mbedtls/ctr_drbg.h>
#include "NrfCellWire.h"
namespace rehber_v11 {
// Seed before board ADC/RF/camera/audio initialization, then disable the SAR
// entropy source. Never re-enable it while the board owns the ADC. The DRBG
// only generates correlation IDs, not credentials or TLS keys.
class Esp32ReadIds {
 public:
  Esp32ReadIds(){mbedtls_ctr_drbg_init(&context_);}
  ~Esp32ReadIds(){mbedtls_ctr_drbg_free(&context_);}
  Esp32ReadIds(const Esp32ReadIds&)=delete;
  Esp32ReadIds&operator=(const Esp32ReadIds&)=delete;
  bool beginEarly(){
    if(attempted_)return false;attempted_=true;seeding_=true;
    bootloader_random_enable();
    const unsigned char personal[]="REHBER-read-ids-v1";
    int error=mbedtls_ctr_drbg_seed(&context_,entropy,this,personal,sizeof(personal)-1);
    bootloader_random_disable();seeding_=false;
    // At most4096 reads per boot; automatic reseeding must not touch live ADC.
    mbedtls_ctr_drbg_set_reseed_interval(&context_,8192);
    ready_=error==0;return ready_;
  }
  bool ready()const{return ready_&&count_<4096;}
  bool next(uint64_t& session,char id[33]){
    session=0;rc_erase(id,33);if(!ready())return false;
    uint8_t bytes[24];int result=mbedtls_ctr_drbg_random(&context_,bytes,sizeof(bytes));++count_;
    if(result||!(session=rc_u64(bytes))){rc_erase(bytes,sizeof(bytes));ready_=false;session=0;return false;}
    const char hex[]="0123456789abcdef";
    for(unsigned i=0;i<16;i++){id[i*2]=hex[bytes[8+i]>>4];id[i*2+1]=hex[bytes[8+i]&15];}
    rc_erase(bytes,sizeof(bytes));return true;
  }
 private:
  static int entropy(void* context,unsigned char* out,size_t size){
    if(!static_cast<Esp32ReadIds*>(context)->seeding_)return MBEDTLS_ERR_CTR_DRBG_ENTROPY_SOURCE_FAILED;
    esp_fill_random(out,size);return 0;
  }
  mbedtls_ctr_drbg_context context_;bool ready_=false,attempted_=false,seeding_=false;unsigned count_=0;
};
}

#endif // REHBER_V11_COMPACT_TARGET_ESP32READIDS_H
