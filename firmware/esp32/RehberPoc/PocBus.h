#pragma once
#include <Arduino.h>
// Shared I2C bus of the PoC (GPIO14 SDA, GPIO15 SCL, Wire = I2C port 0; the camera's SCCB uses
// port 1): ADS1115 0x48, MPU6050 0x68, MAX30102 0x57 (presence only), VL53L1X 0x29 (optional).
// Register-level code for exactly what the PoC uses; no third-party libraries.
namespace poc_hw {

bool busBegin(uint8_t sda, uint8_t scl, uint32_t hz);
bool present(uint8_t addr);
bool writeReg8(uint8_t addr, uint8_t reg, uint8_t value);
bool readReg8(uint8_t addr, uint8_t reg, uint8_t* out, size_t n);

// ADS1115, single-shot, PGA +/-4.096 V (125 uV/count), 860 SPS (~1.2 ms per conversion).
// start() then, at least 1.5 ms later, result(). One conversion at a time.
class Ads1115 {
 public:
  static constexpr uint8_t kAddr = 0x48;
  bool begin();
  bool start(uint8_t channel);
  bool result(int16_t& counts);
  uint8_t channel() const { return channel_; }
  bool ok() const { return ok_; }

 private:
  uint8_t channel_ = 0;
  bool ok_ = false;
};

// MPU6050: +/-8 g (4096 LSB/g), +/-500 dps (65.5 LSB/dps), 50 Hz, DLPF 44 Hz.
struct ImuReading {
  int16_t axMg = 0, ayMg = 0, azMg = 1000;
  float gyroDps = 0.0f;   // |omega|
};
class Mpu6050 {
 public:
  static constexpr uint8_t kAddr = 0x68;
  bool begin();
  bool read(ImuReading& out);
  bool ok() const { return ok_; }
  uint8_t whoAmI() const { return who_; }

 private:
  bool ok_ = false;
  uint8_t who_ = 0;
};

}  // namespace poc_hw
