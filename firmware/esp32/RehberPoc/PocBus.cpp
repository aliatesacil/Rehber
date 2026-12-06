#include "PocBus.h"
#include <Wire.h>
#include <math.h>

namespace poc_hw {

bool busBegin(uint8_t sda, uint8_t scl, uint32_t hz) {
  if (!Wire.begin(int(sda), int(scl), hz)) return false;
  Wire.setTimeOut(20);
  return true;
}

bool present(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

bool writeReg8(uint8_t addr, uint8_t reg, uint8_t value) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

bool readReg8(uint8_t addr, uint8_t reg, uint8_t* out, size_t n) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(addr, uint8_t(n)) != n) return false;
  for (size_t i = 0; i < n; ++i) out[i] = uint8_t(Wire.read());
  return true;
}

// ---------------- ADS1115 ----------------
bool Ads1115::begin() {
  ok_ = present(kAddr);
  return ok_;
}

bool Ads1115::start(uint8_t ch) {
  if (ch > 3) return false;
  channel_ = ch;
  // OS=1 start | MUX=1xx AINch vs GND | PGA=001 +/-4.096 V | MODE=1 single | DR=111 860 SPS | comparator off
  const uint16_t cfg = uint16_t(0x8000u | ((0x4u + ch) << 12) | (0x1u << 9) | 0x0100u | (0x7u << 5) | 0x0003u);
  Wire.beginTransmission(kAddr);
  Wire.write(0x01);
  Wire.write(uint8_t(cfg >> 8));
  Wire.write(uint8_t(cfg & 0xFF));
  ok_ = Wire.endTransmission() == 0;
  return ok_;
}

bool Ads1115::result(int16_t& counts) {
  uint8_t b[2];
  if (!readReg8(kAddr, 0x01, b, 2) || !(b[0] & 0x80)) return false;   // OS=0: still converting
  if (!readReg8(kAddr, 0x00, b, 2)) {
    ok_ = false;
    return false;
  }
  counts = int16_t((uint16_t(b[0]) << 8) | b[1]);
  return true;
}

// ---------------- MPU6050 ----------------
bool Mpu6050::begin() {
  ok_ = false;
  if (!readReg8(kAddr, 0x75, &who_, 1)) return false;   // WHO_AM_I: 0x68 (clones: 0x70/0x72/0x98)
  if (who_ == 0x00 || who_ == 0xFF) return false;
  ok_ = writeReg8(kAddr, 0x6B, 0x80);                    // reset
  delay(100);
  ok_ = writeReg8(kAddr, 0x6B, 0x01) &&                  // wake, PLL from X gyro
        writeReg8(kAddr, 0x19, 19) &&                    // 1 kHz / (1 + 19) = 50 Hz
        writeReg8(kAddr, 0x1A, 0x03) &&                  // DLPF 44 Hz
        writeReg8(kAddr, 0x1B, 0x08) &&                  // +/-500 dps
        writeReg8(kAddr, 0x1C, 0x10);                    // +/-8 g: a fall impact (~3-4 g) does not clip
  return ok_;
}

bool Mpu6050::read(ImuReading& out) {
  uint8_t b[14];
  if (!readReg8(kAddr, 0x3B, b, 14)) return false;
  auto v = [&](int i) { return int16_t((uint16_t(b[i]) << 8) | b[i + 1]); };
  out.axMg = int16_t(int32_t(v(0)) * 1000 / 4096);
  out.ayMg = int16_t(int32_t(v(2)) * 1000 / 4096);
  out.azMg = int16_t(int32_t(v(4)) * 1000 / 4096);
  const float gx = v(8) / 65.5f, gy = v(10) / 65.5f, gz = v(12) / 65.5f;
  out.gyroDps = sqrtf(gx * gx + gy * gy + gz * gz);
  return true;
}

}  // namespace poc_hw
