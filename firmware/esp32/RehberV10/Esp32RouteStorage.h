#pragma once
#include <nvs.h>
#include <nvs_flash.h>
#include "RouteStore.h"
namespace rehber_v10 {
// Dedicated partition: never erase automatically on init or read failure.
class Esp32RouteStorage final: public RouteStorageIo {
 public:
  bool begin(){ready_=nvs_flash_init_partition("routes")==ESP_OK;return ready_;}
  StoreResult read(uint8_t *out,size_t capacity,size_t &size) override {
    size=0;if(!ready_ || !out)return StoreResult::IoError;
    nvs_handle_t handle;
    esp_err_t err=nvs_open_from_partition("routes","navigation",NVS_READONLY,&handle);
    if(err==ESP_ERR_NVS_NOT_FOUND)return StoreResult::Missing;
    if(err!=ESP_OK)return StoreResult::IoError;
    size_t needed=0;err=nvs_get_blob(handle,"rbr2",nullptr,&needed);
    if(err==ESP_ERR_NVS_NOT_FOUND){nvs_close(handle);return StoreResult::Missing;}
    if(err!=ESP_OK){nvs_close(handle);return StoreResult::IoError;}
    if(needed>capacity || needed<30){nvs_close(handle);return StoreResult::Corrupt;}
    size_t actual=needed;err=nvs_get_blob(handle,"rbr2",out,&actual);nvs_close(handle);
    if(err!=ESP_OK || actual!=needed)return StoreResult::IoError;
    size=actual;return StoreResult::Ok;
  }
  bool writeCommitted(const uint8_t *bytes,size_t size) override {
    if(!ready_ || !bytes || size<30 || size>MAX_ROUTE_BYTES)return false;
    nvs_handle_t handle;
    if(nvs_open_from_partition("routes","navigation",NVS_READWRITE,&handle)!=ESP_OK)return false;
    const bool ok=nvs_set_blob(handle,"rbr2",bytes,size)==ESP_OK && nvs_commit(handle)==ESP_OK;
    nvs_close(handle);return ok;
  }
 private:
  bool ready_=false;
};
}
