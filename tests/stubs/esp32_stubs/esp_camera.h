#pragma once
#include <esp_err.h>
#include <cstdint>
#include <cstddef>
#include <functional>
#include "../../firmware/esp32/RehberV10/CameraBoardProfile.h"
constexpr int PIXFORMAT_JPEG=1,FRAMESIZE_UXGA=2,CAMERA_FB_IN_PSRAM=1,CAMERA_GRAB_WHEN_EMPTY=0;
struct camera_config_t {int pin_d0,pin_d1,pin_d2,pin_d3,pin_d4,pin_d5,pin_d6,pin_d7,pin_pclk,pin_vsync,pin_href,pin_xclk,xclk_freq_hz,pin_sccb_sda,pin_sccb_scl,sccb_i2c_port,pin_pwdn,pin_reset,pixel_format,frame_size,jpeg_quality,fb_count,fb_location,grab_mode;};
struct camera_fb_t{uint8_t *buf;size_t len,width,height;int format;};
extern "C" int SCCB_Use_Port(int);extern "C" int SCCB_Deinit();extern "C" int SCCB_Write(uint8_t,uint8_t,uint8_t);
struct sensor_t {struct {uint16_t PID;} id;};
inline sensor_t cameraSensor={{rehber_v10::CameraBoardProfile::productId}};inline bool cameraSensorAvailable=true;
inline sensor_t *esp_camera_sensor_get(){return cameraSensorAvailable?&cameraSensor:nullptr;}
extern "C" int SCCB_Write16(uint8_t,uint16_t,uint8_t);
inline camera_config_t lastConfig={};inline int initResult=0,cleanupResult=0,getCount=0,returnCount=0,deinitCount=0;
inline bool nullFrame=false;inline std::function<void()> frameHook;
inline uint8_t sample[]={255,216,1,2,255,217};inline camera_fb_t frame={sample,6,1600,1200,1};
inline esp_err_t esp_camera_init(const camera_config_t *c){lastConfig=*c;if(SCCB_Use_Port(c->sccb_i2c_port)!=ESP_OK)return ESP_FAIL;if constexpr(rehber_v10::CameraBoardProfile::ov3660)SCCB_Write16(0x3c,0x3008,0x42);else SCCB_Write(0x30,0xff,1);return initResult;}
inline camera_fb_t *esp_camera_fb_get(){++getCount;if(frameHook)frameHook();return nullFrame?nullptr:&frame;}
inline void esp_camera_fb_return(camera_fb_t*){++returnCount;}
inline esp_err_t esp_camera_deinit(){++deinitCount;SCCB_Deinit();return cleanupResult;}
