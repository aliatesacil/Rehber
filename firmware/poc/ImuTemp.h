#pragma once
#include <cstdint>
// Die temperature of the PoC's GY-521 IMU from TEMP_OUT (registers 0x41-0x42, read with the 14-byte burst at 0x3B).
//   MPU-6000 / MPU-6050 (WHO_AM_I 0x68): degC = raw / 340 + 36.53   (register map rev 4.2, section 4.18)
//   MPU-6500 family on clone boards (WHO_AM_I 0x70 MPU-6500, 0x71 MPU-9250, 0x73 MPU-9255):
//                                        degC = raw / 333.87 + 21    (MPU-6500 register map, TEMP_OUT)
// The MPU-6000/6050 data sheet (rev 3.4, table 6.2) gives 340 LSB/degC, -521 LSB at 35 degC and +/-1 degC of linearity, and
// no figure for the offset of a single part. Other identities seen on clones (0x72, 0x98) are taken as MPU-6050s: unverified,
// so only the log gets them (imuTempKnown).
//
// Uses: the log (gyro bias against temperature), and since 26 Dec 2026 the camera's rest where no MAX30102 sits against the
// skin (PocRuntime comfortStep). It is the temperature of a chip at the case floor. How far that is from the skin was never
// measured: do not call it a skin temperature.
namespace rehber::poc {

constexpr bool imuIs6500Family(uint8_t whoAmI) { return whoAmI == 0x70 || whoAmI == 0x71 || whoAmI == 0x73; }

constexpr bool imuTempKnown(uint8_t whoAmI) { return whoAmI == 0x68 || imuIs6500Family(whoAmI); }

constexpr float imuTempC(int16_t raw, uint8_t whoAmI) {
  return imuIs6500Family(whoAmI) ? float(raw) / 333.87f + 21.0f : float(raw) / 340.0f + 36.53f;
}

// Accelerometer, temperature and gyro registers all zero: the chip was reset by a supply dip and sleeps. That is no reading
// (0 g and a steady 36.53 degC would look like one, with fall detection dead behind it).
constexpr bool imuAsleep(const uint8_t* burst, unsigned n) {
  for (unsigned i = 0; i < n; ++i)
    if (burst[i]) return false;
  return true;
}

// The measuring range, read back from the chip: GYRO_CONFIG (0x1B) and ACCEL_CONFIG (0x1C), bits 4:3 = 0..3 for 250, 500,
// 1000, 2000 dps and 2, 4, 8, 16 g. A reset sets both to 0, and the MPU-6500 family then runs on at +/-2 g without a zero
// reading to show it (PWR_MGMT_1 resets to 1 = awake), where an MPU-6050 sleeps (imuAsleep). With the old scale 1 g would
// read as 4 g and no free fall, so no fall, would ever be seen. Source for the family: MPU-9250 register map rev 1.6, 4.7 and
// section 3; the MPU-6500's own map could not be opened on 26 Dec 2026. Never seen on hardware here.
constexpr uint8_t kGyroConfig = 0x08, kAccelConfig = 0x10;   // +/-500 dps, +/-8 g: a fall impact (~3-4 g) does not clip

constexpr uint8_t imuRangeBits(uint8_t config) { return uint8_t(config >> 3 & 3); }

constexpr int32_t accelLsbPerG(uint8_t config) { return 16384 >> imuRangeBits(config); }

constexpr unsigned accelRangeG(uint8_t config) { return 2u << imuRangeBits(config); }

constexpr int16_t accelMg(int16_t raw, uint8_t config) { return int16_t(int32_t(raw) * 1000 / accelLsbPerG(config)); }

constexpr float gyroLsbPerDps(uint8_t config) { return 131.0f / float(1 << imuRangeBits(config)); }

constexpr bool sameRange(const uint8_t* a, const uint8_t* b) {   // {GYRO_CONFIG, ACCEL_CONFIG}
  return imuRangeBits(a[0]) == imuRangeBits(b[0]) && imuRangeBits(a[1]) == imuRangeBits(b[1]);
}

}  // namespace rehber::poc
