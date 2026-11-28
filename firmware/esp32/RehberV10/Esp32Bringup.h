#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <driver/gpio.h>
#include "CameraPower.h"

#if !defined(CONFIG_IDF_TARGET_ESP32S3)
#error This adapter is for the ESP32-S3FH4R2 board only
#endif

namespace rehber_v10 {
inline bool outputLow(uint8_t pin) {
  const auto gpio=static_cast<gpio_num_t>(pin);
  const esp_err_t latch=gpio_set_level(gpio,0);
  const esp_err_t direction=gpio_set_direction(gpio,GPIO_MODE_OUTPUT);
  return latch==ESP_OK && direction==ESP_OK;
}
inline bool safeBoardOutputs() {
  bool ok=true;
  // Do not short-circuit: every shutdown output must be attempted.
  for (const auto pin : {pins::IOX_RESET_N,pins::BB_EN,pins::LTE_CONNECT,
                         pins::CHARGE_ALLOW,pins::MOTOR_L_PWM,pins::MOTOR_R_PWM,pins::CAM_XCLK,
                         pins::I2S_BCLK,pins::I2S_LRCLK,pins::I2S_DOUT})
    ok=outputLow(pin)&&ok;
  for (const auto pin : {pins::CAM_D0,pins::CAM_D1,pins::CAM_D2,pins::CAM_D3,
                        pins::CAM_D4,pins::CAM_D5,pins::CAM_D6,pins::CAM_D7,
                        pins::CAM_PCLK,pins::CAM_VSYNC,pins::CAM_HREF,pins::GNSS_RX,pins::GNSS_TX,
                        pins::BUTTON_READ,pins::BUTTON_STOP})
    ok=(gpio_set_direction(static_cast<gpio_num_t>(pin),GPIO_MODE_INPUT)==ESP_OK)&&ok;
  return ok;
}

// One Arduino loop task owns this bus. The task check prevents another task
// from entering Wire's unbounded mutex wait. Do not access Wire elsewhere.
class BoardI2c {
 public:
  explicit BoardI2c(TwoWire &wire) : wire_(wire) {}
  bool begin() {
    owner_=xTaskGetCurrentTaskHandle();
    ready_=wire_.begin(pins::PWR_SDA,pins::PWR_SCL,100000);
    wire_.setTimeOut(5);
    return ready_;
  }
  bool write(uint8_t address,uint8_t reg,uint8_t value) {
    if (!owned() || address>0x7f) return false;
    wire_.beginTransmission(address);
    const uint8_t data[2]={reg,value};
    const bool queued=wire_.write(data,2)==2;
    const uint8_t status=wire_.endTransmission(true);
    return queued && status==0;
  }
  bool read(uint8_t address,uint8_t reg,uint8_t &value,bool sccb=false) {
    if (!owned() || address>0x7f) return false;
    wire_.beginTransmission(address);
    if (wire_.write(reg)!=1) { wire_.endTransmission(true);return false; }
    // OV2640 SCCB register-address phase ends with STOP; expander uses the
    // combined repeated-start transaction provided by Wire 3.3.2.
    if (wire_.endTransmission(sccb)!=0) return false;
    if (wire_.requestFrom(address,size_t(1),true)!=1) return false;
    const int result=wire_.read();
    if (result<0) return false;
    value=static_cast<uint8_t>(result);return true;
  }
  bool readCamera16(uint16_t reg,uint8_t &value) {
    if (!owned() || !CameraBoardProfile::ov3660) return false;
    const uint8_t address=CameraBoardProfile::address;
    wire_.beginTransmission(address);
    const uint8_t bytes[2]={uint8_t(reg>>8),uint8_t(reg)};
    const bool queued=wire_.write(bytes,2)==2;
    if (!queued) { wire_.endTransmission(true);return false; }
    if (wire_.endTransmission(false)!=0) return false;
    if (wire_.requestFrom(address,size_t(1),true)!=1) return false;
    const int result=wire_.read();if(result<0)return false;
    value=static_cast<uint8_t>(result);return true;
  }
 private:
  bool owned() const { return ready_ && owner_==xTaskGetCurrentTaskHandle(); }
  TwoWire &wire_;
  TaskHandle_t owner_=nullptr;
  bool ready_=false;
};

class BoardExpanderIo final : public ExpanderIo {
 public:
  explicit BoardExpanderIo(BoardI2c &bus) : bus_(bus) {}
  void resetAsserted(bool asserted) override {
    gpio_set_level(static_cast<gpio_num_t>(pins::IOX_RESET_N),asserted?0:1);
  }
  bool writeRegister(uint8_t a,uint8_t r,uint8_t v) override { return bus_.write(a,r,v); }
  bool readRegister(uint8_t a,uint8_t r,uint8_t &v) override { return bus_.read(a,r,v); }
 private:
  BoardI2c &bus_;
};

// Clock-only helper. It does not own DMA; capture programs must wrap it with
// CaptureCameraSignals so a running worker cannot be mistaken for quiescent DMA.
class ClockOnlyCameraSignals final : public CameraSignals {
 public:
  bool quiesce() override {
    bool ok=true;
    if (attached_) { ok=ledcDetach(pins::CAM_XCLK);attached_=false; }
    const auto pin=static_cast<gpio_num_t>(pins::CAM_XCLK);
    ok=(gpio_reset_pin(pin)==ESP_OK)&&ok;  // removes peripheral routing
    return outputLow(pins::CAM_XCLK)&&ok;
  }
  bool startClock(uint32_t hz) override {
    if (attached_ || hz!=CameraPower::clockHz) return false;
    attached_=ledcAttachChannel(pins::CAM_XCLK,hz,1,0);
    if (!attached_) return false;
    if (!ledcWrite(pins::CAM_XCLK,1) || ledcReadFreq(pins::CAM_XCLK)!=hz) {
      quiesce();return false;
    }
    return true;
  }
  uint32_t nowMs() const override { return millis(); }
 private:
  bool attached_=false;
};
struct CameraIdentity { uint8_t productHigh=0,revision=0,makerHigh=0,makerLow=0; };
inline bool readCameraIdentity(BoardI2c &bus,CameraIdentity &result) {
  CameraIdentity fresh;
  if constexpr(CameraBoardProfile::ov3660) {
    if (!bus.readCamera16(0x300a,fresh.productHigh) || !bus.readCamera16(0x300b,fresh.revision)) return false;
    result=fresh;return true;
  }
  constexpr uint8_t address=CameraBoardProfile::address;
  bool ok=bus.write(address,0xff,1);
  if (ok) ok=bus.read(address,0x0a,fresh.productHigh,true) &&
             bus.read(address,0x0b,fresh.revision,true) &&
             bus.read(address,0x1c,fresh.makerHigh,true) &&
             bus.read(address,0x1d,fresh.makerLow,true);
  // Restore DSP bank even after a read failure; never publish partial identity.
  const bool restored=bus.write(address,0xff,0);
  if (!ok || !restored) return false;
  result=fresh;return true;
}
}
