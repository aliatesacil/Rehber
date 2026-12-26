#include "PocBus.h"
#include <Wire.h>
#include <math.h>
#include "../../poc/AnaKart14.h"
#include "../../poc/ImuTemp.h"

namespace poc_hw {

namespace {
SemaphoreHandle_t busMtx_ = nullptr;   // recursive; made in busBegin(), before the other tasks touch the bus
uint8_t sda_ = 0, scl_ = 0;
uint32_t hz_ = 400000;
}  // namespace

BusGuard::BusGuard() {
  if (busMtx_) xSemaphoreTakeRecursive(busMtx_, portMAX_DELAY);
}
BusGuard::~BusGuard() {
  if (busMtx_) xSemaphoreGiveRecursive(busMtx_);
}

bool busBegin(uint8_t sda, uint8_t scl, uint32_t hz) {
  if (!busMtx_) busMtx_ = xSemaphoreCreateRecursiveMutex();
  sda_ = sda;
  scl_ = scl;
  hz_ = hz;
  if (!Wire.begin(int(sda), int(scl), hz)) return false;
  Wire.setTimeOut(20);
  return true;
}

void busSpeed(uint32_t hz) {
  BusGuard g;
  hz_ = hz;
  Wire.setClock(hz);
}

bool busRecover() {
  BusGuard g;
  Wire.end();
  pinMode(sda_, INPUT_PULLUP);
  pinMode(scl_, OUTPUT_OPEN_DRAIN | PULLUP);
  digitalWrite(scl_, HIGH);
  delayMicroseconds(10);
  for (int i = 0; i < 9 && digitalRead(sda_) == LOW; ++i) {
    digitalWrite(scl_, LOW);
    delayMicroseconds(10);
    digitalWrite(scl_, HIGH);
    delayMicroseconds(10);
  }
  const bool free = digitalRead(sda_) == HIGH;
  return busBegin(sda_, scl_, hz_) && free;
}

bool present(uint8_t addr) {
  BusGuard g;
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

bool writeReg8(uint8_t addr, uint8_t reg, uint8_t value) {
  BusGuard g;
  Wire.beginTransmission(addr);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

bool readReg8(uint8_t addr, uint8_t reg, uint8_t* out, size_t n) {
  BusGuard g;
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
  ok_ = configure();
  return ok_;
}

bool Mpu6050::configure() {
  return writeReg8(kAddr, 0x6B, 0x01) &&                 // wake, PLL from X gyro
         writeReg8(kAddr, 0x19, 19) &&                   // 1 kHz / (1 + 19) = 50 Hz
         writeReg8(kAddr, 0x1A, 0x03) &&                 // DLPF 44 Hz
         writeReg8(kAddr, 0x1B, rehber::poc::kGyroConfig) &&
         writeReg8(kAddr, 0x1C, rehber::poc::kAccelConfig) &&
         readReg8(kAddr, 0x1B, range_, 2);               // what the chip took, not what it was told (clones)
}

bool Mpu6050::read(ImuReading& out) {
  uint8_t b[14];
  if (!readReg8(kAddr, 0x3B, b, 14)) return false;
  if (rehber::poc::imuAsleep(b, sizeof b)) return false;
  if (++reads_ >= 50) {   // once a second: a supply dip puts an MPU-6500 back to +/-2 g and leaves it awake (ImuTemp.h)
    reads_ = 0;
    uint8_t now[2];
    if (!readReg8(kAddr, 0x1B, now, 2)) return false;
    if (!rehber::poc::sameRange(now, range_)) {
      configure();
      return false;
    }
  }
  auto v = [&](int i) { return int16_t((uint16_t(b[i]) << 8) | b[i + 1]); };
  out.axMg = rehber::poc::accelMg(v(0), range_[1]);
  out.ayMg = rehber::poc::accelMg(v(2), range_[1]);
  out.azMg = rehber::poc::accelMg(v(4), range_[1]);
  out.tempC = rehber::poc::imuTempC(v(6), who_);   // TEMP_OUT sits between the accelerometer and the gyro
  const float dps = rehber::poc::gyroLsbPerDps(range_[0]);
  const float gx = v(8) / dps, gy = v(10) / dps, gz = v(12) / dps;
  out.gxDps = gx;
  out.gyDps = gy;
  out.gzDps = gz;
  out.gyroDps = sqrtf(gx * gx + gy * gy + gz * gz);
  return true;
}

// ---------------- LSM6DS3TR-C ----------------
bool Lsm6ds3trc::begin() {
  ok_ = false;
  for (const uint8_t a : {uint8_t(0x6A), uint8_t(0x6B)}) {   // SA0 low / high
    addr_ = a;
    if (readReg8(addr_, 0x0F, &who_, 1) && who_ == 0x6A) break;
    who_ = 0;
  }
  if (who_ != 0x6A || !writeReg8(addr_, 0x12, 0x01)) return false;   // CTRL3_C SW_RESET
  delay(10);
  ok_ = writeReg8(addr_, 0x12, 0x44) &&   // BDU | IF_INC
        writeReg8(addr_, 0x10, 0x4C) &&   // CTRL1_XL: 104 Hz, +/-8 g
        writeReg8(addr_, 0x11, 0x44);     // CTRL2_G: 104 Hz, +/-500 dps
  delay(35);                              // turn-on time
  return ok_;
}

bool Lsm6ds3trc::read(ImuReading& out) {
  uint8_t b[12];   // OUTX_L_G 0x22 .. OUTZ_H_XL 0x2D, little endian
  if (!readReg8(addr_, 0x22, b, sizeof b)) return false;
  auto v = [&](int i) { return int16_t((uint16_t(b[i + 1]) << 8) | b[i]); };
  const auto w = rehber::poc::anakart14::toWatch(v(0) * 0.0175f, v(2) * 0.0175f, v(4) * 0.0175f);
  const auto a = rehber::poc::anakart14::toWatch(v(6) * 0.244f, v(8) * 0.244f, v(10) * 0.244f);
  out.gxDps = w.x;
  out.gyDps = w.y;
  out.gzDps = w.z;
  out.gyroDps = sqrtf(out.gxDps * out.gxDps + out.gyDps * out.gyDps + out.gzDps * out.gzDps);
  out.axMg = int16_t(a.x);
  out.ayMg = int16_t(a.y);
  out.azMg = int16_t(a.z);
  out.tempC = NAN;   // offset +/-15 degC: no use as a temperature
  return true;
}

// ---------------- MAX30102 ----------------
bool Max30102Bus::write(uint8_t reg, const uint8_t* data, size_t n) {
  BusGuard g;
  Wire.beginTransmission(kAddr);
  Wire.write(reg);
  Wire.write(data, n);
  return Wire.endTransmission() == 0;
}

bool Max30102Bus::read(uint8_t reg, uint8_t* data, size_t n) { return readReg8(kAddr, reg, data, n); }

}  // namespace poc_hw
