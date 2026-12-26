#pragma once
#include <Arduino.h>
#include "../../health/Max30101.h"
// Shared I2C bus of the PoC (GPIO14 SDA, GPIO15 SCL, Wire = I2C port 0; the camera's SCCB uses
// port 1): ADS1115 0x48, MPU6050 0x68, MAX30102 0x57 (wear + skin temperature, firmware/health/Max30102Wear.h, driven
// from RehberPoc.ino through Max30102Bus below), VL53L1X 0x29 (optional).
// Register-level code for exactly what the PoC uses; no third-party libraries.
namespace poc_hw {

bool busBegin(uint8_t sda, uint8_t scl, uint32_t hz);
void busSpeed(uint32_t hz);
// A part that stopped in the middle of a byte holds SDA down: up to nine clocks and a stop let it go. True: the bus is free.
bool busRecover();
// The bus belongs to one task at a time (v14: the sound task switches a line that joins a part to it).
class BusGuard {
 public:
  BusGuard();
  ~BusGuard();
  BusGuard(const BusGuard&) = delete;
  BusGuard& operator=(const BusGuard&) = delete;
};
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

// MPU6050: +/-8 g, +/-500 dps, 50 Hz, DLPF 44 Hz. The scale follows the range the chip itself tells (poc/ImuTemp.h).
struct ImuReading {
  int16_t axMg = 0, ayMg = 0, azMg = 1000;
  float gxDps = 0.0f, gyDps = 0.0f, gzDps = 0.0f;   // signed rates on the chip's axes (attitude filter)
  float gyroDps = 0.0f;                             // |omega|
  float tempC = NAN;                                // die temperature (firmware/poc/ImuTemp.h)
};
class Mpu6050 {
 public:
  static constexpr uint8_t kAddr = 0x68;
  bool begin();
  bool configure();   // the settings of begin() again, without a reset or a wait (after a supply dip the chip sleeps)
  bool read(ImuReading& out);
  bool ok() const { return ok_; }
  uint8_t whoAmI() const { return who_; }
  uint8_t accelConfig() const { return range_[1]; }

 private:
  bool ok_ = false;
  uint8_t who_ = 0, reads_ = 0;
  uint8_t range_[2] = {0, 0};   // GYRO_CONFIG, ACCEL_CONFIG as read back
};

// LSM6DS3TR-C (ST DocID030071 rev 3): +/-8 g (0.244 mg/LSB), +/-500 dps (17.5 mdps/LSB), 104 Hz inside, read at 50 Hz.
// read() gives the watch's axes (poc/AnaKart14.h toWatch: +Y towards the hand, +Z out of the face).
class Lsm6ds3trc {
 public:
  bool begin();
  bool read(ImuReading& out);
  bool ok() const { return ok_; }
  uint8_t whoAmI() const { return who_; }

 private:
  bool ok_ = false;
  uint8_t who_ = 0, addr_ = 0x6A;
};

// MAX30102 register access for firmware/health/Max30102Wear.h (same interface as Max30101.h). Loop task only, like
// every other device on this bus.
class Max30102Bus final : public rehber::health::Max30101Bus {
 public:
  static constexpr uint8_t kAddr = 0x57;
  bool write(uint8_t reg, const uint8_t* data, size_t n) override;
  bool read(uint8_t reg, uint8_t* data, size_t n) override;
  void delayMs(uint32_t ms) override { delay(ms); }
};

}  // namespace poc_hw
