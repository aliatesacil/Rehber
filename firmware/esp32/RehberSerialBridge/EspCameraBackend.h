#pragma once
#include <Arduino.h>
#include <esp_camera.h>
#include <esp_psram.h>
#include "CameraSource.h"
namespace rehber::bridge {
class EspCameraBackend {
 camera_fb_t* fb_=nullptr;TaskHandle_t worker_=nullptr;
 public:
 struct Frame {const uint8_t* buf=nullptr;size_t len=0;unsigned width=0,height=0;bool jpeg=false;};
 bool psramReady()const{return psramFound()&&esp_psram_get_size()==2*1024*1024;}
 uint32_t now()const{return millis();}
 void setWorker(TaskHandle_t h){worker_=h;}
 void wake(){if(worker_)xTaskNotifyGive(worker_);}
 void waitTick(){vTaskDelay(1);}
 bool init(const CameraPins& p){
  camera_config_t c={};c.pin_d0=p.data[0];c.pin_d1=p.data[1];c.pin_d2=p.data[2];c.pin_d3=p.data[3];c.pin_d4=p.data[4];c.pin_d5=p.data[5];c.pin_d6=p.data[6];c.pin_d7=p.data[7];
  c.pin_xclk=p.xclk;c.pin_pclk=p.pclk;c.pin_vsync=p.vsync;c.pin_href=p.href;c.pin_sccb_sda=p.sda;c.pin_sccb_scl=p.scl;c.pin_pwdn=p.pwdn;c.pin_reset=p.reset;
  c.ledc_timer=LEDC_TIMER_0;c.ledc_channel=LEDC_CHANNEL_0;c.xclk_freq_hz=20000000;
  c.pixel_format=PIXFORMAT_JPEG;c.frame_size=FRAMESIZE_UXGA;c.jpeg_quality=12;c.fb_count=1;c.fb_location=CAMERA_FB_IN_PSRAM;c.grab_mode=CAMERA_GRAB_WHEN_EMPTY;
  return esp_camera_init(&c)==ESP_OK;
 }
 bool sensorOk()const{auto* s=esp_camera_sensor_get();return s&&s->id.PID==0x3660;}
 bool get(Frame& out){fb_=esp_camera_fb_get();out={};if(!fb_)return false;out={fb_->buf,fb_->len,unsigned(fb_->width),unsigned(fb_->height),fb_->format==PIXFORMAT_JPEG};return true;}
 void put(Frame&){if(fb_){esp_camera_fb_return(fb_);fb_=nullptr;}}
 bool deinit(){return esp_camera_deinit()==ESP_OK;}
};
}
