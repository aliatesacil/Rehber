#ifndef REHBER_V11_COMPACT_TARGET_ESP32NRFSETTINGS_H
#define REHBER_V11_COMPACT_TARGET_ESP32NRFSETTINGS_H
#include <nvs.h>
#include <nvs_flash.h>
#include "NrfCellularSettings.h"
namespace rehber_v11 {
// A separate namespace in the existing64KiB partition; no partition relocation,
// no automatic erase and no secret readback overUSB. Prototype NVS is unencrypted.
class Esp32NrfSettings final:public NrfCellularSettingsIo {
 public:
  bool begin(){ready_=nvs_flash_init_partition("routes")==ESP_OK;return ready_;}
  StoreResult read(uint8_t *out,size_t capacity,size_t &size)override{
    size=0;if(!ready_||!out)return StoreResult::IoError;nvs_handle_t handle;
    esp_err_t e=nvs_open_from_partition("routes","nrfcell",NVS_READONLY,&handle);
    if(e==ESP_ERR_NVS_NOT_FOUND)return StoreResult::Missing;
    if(e!=ESP_OK)return StoreResult::IoError;
    size_t n=0;e=nvs_get_blob(handle,"rcf1",nullptr,&n);
    if(e==ESP_ERR_NVS_NOT_FOUND){nvs_close(handle);return StoreResult::Missing;}
    if(e!=ESP_OK){nvs_close(handle);return StoreResult::IoError;}
    if(n<16||n>capacity){nvs_close(handle);return StoreResult::Corrupt;}
    size_t actual=n;e=nvs_get_blob(handle,"rcf1",out,&actual);nvs_close(handle);
    if(e!=ESP_OK||actual!=n)return StoreResult::IoError;
    size=actual;return StoreResult::Ok;
  }
  bool writeCommitted(const uint8_t *bytes,size_t size)override{
    if(!ready_||!bytes||size<16||size>MAX_CELLULAR_SETTINGS_BYTES)return false;
    nvs_handle_t handle;if(nvs_open_from_partition("routes","nrfcell",NVS_READWRITE,&handle)!=ESP_OK)return false;
    const bool ok=nvs_set_blob(handle,"rcf1",bytes,size)==ESP_OK&&nvs_commit(handle)==ESP_OK;
    nvs_close(handle);return ok;
  }
 private:bool ready_=false;
};
}

#endif // REHBER_V11_COMPACT_TARGET_ESP32NRFSETTINGS_H
