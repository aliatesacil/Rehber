#pragma once
#include <esp_heap_caps.h>
#include "OcrAudioResponse.h"
namespace rehber_v10 {
class Esp32OcrAudioStorage final:public OcrAudioStorage {
 public:
  Esp32OcrAudioStorage()=default;
  Esp32OcrAudioStorage(const Esp32OcrAudioStorage &)=delete;
  Esp32OcrAudioStorage &operator=(const Esp32OcrAudioStorage &)=delete;
  ~Esp32OcrAudioStorage() override { clear(); }
  bool reserve(size_t length) override {
    clear();if(length<144||length>256000)return false;
    data_=static_cast<uint8_t*>(heap_caps_malloc(length,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
    if(!data_)return false;
    capacity_=length;used_=0;return true;
  }
  bool append(const uint8_t *data,size_t length) override {
    if(!data_||(!data&&length)||length>capacity_-used_)return false;
    if(length)std::memcpy(data_+used_,data,length);
    used_+=length;return true;
  }
  const uint8_t *data() const override { return data_; }
  size_t size() const override { return used_; }
  void clear() override {
    if(data_){std::memset(data_,0,used_);heap_caps_free(data_);}
    data_=nullptr;capacity_=used_=0;
  }
 private:
  uint8_t *data_=nullptr;size_t capacity_=0,used_=0;
};
}
