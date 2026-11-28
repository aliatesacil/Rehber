#pragma once
#include <Arduino.h>
#include <esp_camera.h>
#include <esp_heap_caps.h>
#include <atomic>
#include <cstring>
#include "Esp32Bringup.h"
#include "CameraSccb.h"

namespace rehber_v10 {
enum class CapturePhase { Idle, Working, Done };
enum class CaptureResult { None, Ok, Cancelled, Init, Frame, Memory, Bus, Cleanup };
class CameraCapture {
 public:
  static constexpr size_t maximumJpeg=512*1024;
  bool beginWorker(){return xTaskCreatePinnedToCore(run,"rehber-camera",8192,this,1,&task_,0)==pdPASS;}
  // Loop task only, and only after CameraPower::interfaceReady().
  bool request(){
    if(!task_ || phase()==CapturePhase::Working || poisoned_)return false;
    release();cameraSccbBeginRequest();result_=CaptureResult::None;
    phase_.store(CapturePhase::Working,std::memory_order_release);
    xTaskNotifyGive(task_);return true;
  }
  void cancel(){cameraSccbCancel();}
  CapturePhase phase()const{return phase_.load(std::memory_order_acquire);}
  bool busy()const{return phase()==CapturePhase::Working;}
  // Result/image fields are read only after Done. Worker publishes after cleanup.
  CaptureResult result()const{return phase()==CapturePhase::Done?result_:CaptureResult::None;}
  size_t bytes()const{return phase()==CapturePhase::Done?length_:0;}
  const uint8_t *jpeg()const{return phase()==CapturePhase::Done?image_:nullptr;}
  void release(){
    if(busy())return;
    if(image_)heap_caps_free(image_);
    image_=nullptr;length_=0;phase_.store(CapturePhase::Idle);
  }
 private:
  static void run(void *context){
    auto &self=*static_cast<CameraCapture*>(context);
    for(;;){ulTaskNotifyTake(pdTRUE,portMAX_DELAY);self.capture();}
  }
  void capture(){
    camera_config_t config={};
    config.pin_d0=pins::CAM_D0;config.pin_d1=pins::CAM_D1;
    config.pin_d2=pins::CAM_D2;config.pin_d3=pins::CAM_D3;
    config.pin_d4=pins::CAM_D4;config.pin_d5=pins::CAM_D5;
    config.pin_d6=pins::CAM_D6;config.pin_d7=pins::CAM_D7;
    config.pin_pclk=pins::CAM_PCLK;config.pin_vsync=pins::CAM_VSYNC;config.pin_href=pins::CAM_HREF;
    // External LEDC clock stays owned by the loop/power controller. On S3,
    // pin_xclk=-1 prevents LCD_CAM from remapping that GPIO.
    config.pin_xclk=-1;config.xclk_freq_hz=CameraPower::clockHz;
    config.pin_sccb_sda=-1;config.pin_sccb_scl=-1;config.sccb_i2c_port=0;
    config.pin_pwdn=-1;config.pin_reset=-1;
    config.pixel_format=PIXFORMAT_JPEG;config.frame_size=FRAMESIZE_UXGA;
    config.jpeg_quality=12;config.fb_count=1;config.fb_location=CAMERA_FB_IN_PSRAM;
    config.grab_mode=CAMERA_GRAB_WHEN_EMPTY;
    const esp_err_t initialized=esp_camera_init(&config);
    result_=initialized==ESP_OK?CaptureResult::Frame:CaptureResult::Init;
    auto *sensor=initialized==ESP_OK?esp_camera_sensor_get():nullptr;
    const bool expectedSensor=sensor && sensor->id.PID==CameraBoardProfile::productId;
    if(initialized==ESP_OK && !expectedSensor)result_=CaptureResult::Init;
    if(initialized==ESP_OK && expectedSensor && !cameraSccbCancelled() && !cameraSccbFailed()){
      // Discard startup frames before OCR. Exposure/focus still need physical
      // validation; this fixed count is not proof that auto-exposure settled.
      for(int index=0;index<3 && !cameraSccbCancelled();++index){
        camera_fb_t *frame=esp_camera_fb_get();
        if(!frame)break;
        if(index==2 && frame->format==PIXFORMAT_JPEG && frame->width==1600 && frame->height==1200 &&
           frame->len>=4 && frame->len<=maximumJpeg && frame->buf &&
           frame->buf[0]==0xff && frame->buf[1]==0xd8 &&
           frame->buf[frame->len-2]==0xff && frame->buf[frame->len-1]==0xd9){
          image_=static_cast<uint8_t*>(heap_caps_malloc(frame->len,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
          if(image_){memcpy(image_,frame->buf,frame->len);length_=frame->len;result_=CaptureResult::Ok;}
          else result_=CaptureResult::Memory;
        }
        esp_camera_fb_return(frame);
      }
    }
    // A failed init may also leave partial camera HAL state. The SDK deinit
    // is the sole cleanup owner, and runs on this worker (never concurrently).
    const esp_err_t cleaned=esp_camera_deinit();
    const bool busCleaned=cameraSccbCleanup();
    if((initialized==ESP_OK && cleaned!=ESP_OK) || !busCleaned){result_=CaptureResult::Cleanup;poisoned_=true;}
    if(cameraSccbFailed())result_=CaptureResult::Bus;
    if(cameraSccbCancelled())result_=CaptureResult::Cancelled;
    if(result_!=CaptureResult::Ok && image_){heap_caps_free(image_);image_=nullptr;length_=0;}
    phase_.store(CapturePhase::Done,std::memory_order_release);
  }
  TaskHandle_t task_=nullptr;
  std::atomic<CapturePhase> phase_{CapturePhase::Idle};
  CaptureResult result_=CaptureResult::None;
  bool poisoned_=false;
  uint8_t *image_=nullptr;size_t length_=0;
};
class CaptureCameraSignals final : public CameraSignals {
 public:
  explicit CaptureCameraSignals(CameraCapture &capture):capture_(capture){}
  bool quiesce()override{
    if(capture_.busy()){
      capture_.cancel();clock_.quiesce();
      // Fault path: no false claim that DMA has already stopped. Physical
      // expander reset cuts the rails; worker must still return/clean up.
      return false;
    }
    return clock_.quiesce();
  }
  bool startClock(uint32_t hz)override{return !capture_.busy()&&clock_.startClock(hz);}
  uint32_t nowMs()const override{return millis();}
 private:
  CameraCapture &capture_;ClockOnlyCameraSignals clock_;
};
}
