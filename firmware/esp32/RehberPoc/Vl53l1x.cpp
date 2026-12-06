// VL53L1X minimal driver. The default configuration table (registers 0x2D..0x87), the distance
// mode and timing budget register values and the init / data-ready sequence follow ST's VL53L1X
// Ultra Lite Driver:
//
//   COPYRIGHT(c) 2018 STMicroelectronics
//   Redistribution and use in source and binary forms, with or without modification, are
//   permitted provided that the following conditions are met: 1. Redistributions of source code
//   must retain the above copyright notice, this list of conditions and the following disclaimer.
//   2. Redistributions in binary form must reproduce the above copyright notice, this list of
//   conditions and the following disclaimer in the documentation and/or other materials provided
//   with the distribution. 3. Neither the name of STMicroelectronics nor the names of its
//   contributors may be used to endorse or promote products derived from this software without
//   specific prior written permission.
//   THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR
//   IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY
//   AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR
//   CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
//   CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
//   SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
//   THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR
//   OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
//   POSSIBILITY OF SUCH DAMAGE.
#include "Vl53l1x.h"
#include <Wire.h>

namespace {
// ULD register addresses
constexpr uint16_t GPIO_HV_MUX__CTRL = 0x0030;
constexpr uint16_t GPIO__TIO_HV_STATUS = 0x0031;
constexpr uint16_t VHV_CONFIG__TIMEOUT_MACROP_LOOP_BOUND = 0x0008;
constexpr uint16_t PHASECAL_CONFIG__TIMEOUT_MACROP = 0x004B;
constexpr uint16_t RANGE_CONFIG__TIMEOUT_MACROP_A_HI = 0x005E;
constexpr uint16_t RANGE_CONFIG__VCSEL_PERIOD_A = 0x0060;
constexpr uint16_t RANGE_CONFIG__TIMEOUT_MACROP_B_HI = 0x0061;
constexpr uint16_t RANGE_CONFIG__VCSEL_PERIOD_B = 0x0063;
constexpr uint16_t RANGE_CONFIG__VALID_PHASE_HIGH = 0x0069;
constexpr uint16_t SYSTEM__INTERMEASUREMENT_PERIOD = 0x006C;
constexpr uint16_t SD_CONFIG__WOI_SD0 = 0x0078;
constexpr uint16_t SD_CONFIG__INITIAL_PHASE_SD0 = 0x007A;
constexpr uint16_t SYSTEM__INTERRUPT_CLEAR = 0x0086;
constexpr uint16_t SYSTEM__MODE_START = 0x0087;
constexpr uint16_t RESULT__RANGE_STATUS = 0x0089;
constexpr uint16_t RESULT__FINAL_RANGE_MM_SD0 = 0x0096;
constexpr uint16_t RESULT__OSC_CALIBRATE_VAL = 0x00DE;
constexpr uint16_t FIRMWARE__SYSTEM_STATUS = 0x00E5;
constexpr uint16_t IDENTIFICATION__MODEL_ID = 0x010F;

// ST ULD VL51L1X_DEFAULT_CONFIGURATION, registers 0x2D..0x87 (91 bytes).
const uint8_t kDefaultConfig[] = {
    0x00, 0x00, 0x00, 0x01, 0x02, 0x00, 0x02, 0x08, 0x00, 0x08, 0x10, 0x01, 0x01, 0x00, 0x00, 0x00,  // 0x2D..0x3C
    0x00, 0xff, 0x00, 0x0F, 0x00, 0x00, 0x00, 0x00, 0x00, 0x20, 0x0b, 0x00, 0x00, 0x02, 0x0a, 0x21,  // 0x3D..0x4C
    0x00, 0x00, 0x05, 0x00, 0x00, 0x00, 0x00, 0xc8, 0x00, 0x00, 0x38, 0xff, 0x01, 0x00, 0x08, 0x00,  // 0x4D..0x5C
    0x00, 0x01, 0xcc, 0x0f, 0x01, 0xf1, 0x0d, 0x01, 0x68, 0x00, 0x80, 0x08, 0xb8, 0x00, 0x00, 0x00,  // 0x5D..0x6C
    0x00, 0x0f, 0x89, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01, 0x0f, 0x0d, 0x0e, 0x0e, 0x00,  // 0x6D..0x7C
    0x00, 0x02, 0xc7, 0xff, 0x9B, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00,                                // 0x7D..0x87
};
static_assert(sizeof(kDefaultConfig) == 0x87 - 0x2D + 1, "ULD default configuration covers 0x2D..0x87");
}  // namespace

bool Vl53l1x::wr8(uint16_t reg, uint8_t v) {
  Wire.beginTransmission(kAddr);
  Wire.write(uint8_t(reg >> 8));
  Wire.write(uint8_t(reg & 0xFF));
  Wire.write(v);
  return Wire.endTransmission() == 0;
}
bool Vl53l1x::wr16(uint16_t reg, uint16_t v) {
  Wire.beginTransmission(kAddr);
  Wire.write(uint8_t(reg >> 8));
  Wire.write(uint8_t(reg & 0xFF));
  Wire.write(uint8_t(v >> 8));
  Wire.write(uint8_t(v & 0xFF));
  return Wire.endTransmission() == 0;
}
bool Vl53l1x::wr32(uint16_t reg, uint32_t v) {
  Wire.beginTransmission(kAddr);
  Wire.write(uint8_t(reg >> 8));
  Wire.write(uint8_t(reg & 0xFF));
  for (int s = 24; s >= 0; s -= 8) Wire.write(uint8_t((v >> s) & 0xFF));
  return Wire.endTransmission() == 0;
}
bool Vl53l1x::rd8(uint16_t reg, uint8_t& v) {
  Wire.beginTransmission(kAddr);
  Wire.write(uint8_t(reg >> 8));
  Wire.write(uint8_t(reg & 0xFF));
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom(kAddr, uint8_t(1)) != 1) return false;
  v = uint8_t(Wire.read());
  return true;
}
bool Vl53l1x::rd16(uint16_t reg, uint16_t& v) {
  Wire.beginTransmission(kAddr);
  Wire.write(uint8_t(reg >> 8));
  Wire.write(uint8_t(reg & 0xFF));
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom(kAddr, uint8_t(2)) != 2) return false;
  const uint8_t hi = uint8_t(Wire.read());
  v = uint16_t((uint16_t(hi) << 8) | uint8_t(Wire.read()));
  return true;
}

bool Vl53l1x::begin(Mode mode, uint16_t budgetMs, uint16_t periodMs) {
  ok_ = false;
  // Probe before writing anything: the address must answer and the model id must match.
  Wire.beginTransmission(kAddr);
  if (Wire.endTransmission() != 0) return false;
  if (!rd16(IDENTIFICATION__MODEL_ID, model_) || model_ != kModelId) return false;
  // Boot: FIRMWARE__SYSTEM_STATUS becomes non-zero (ULD BootState).
  uint8_t booted = 0;
  for (int i = 0; i < 100 && booted == 0; ++i) {
    if (!rd8(FIRMWARE__SYSTEM_STATUS, booted)) return false;
    if (!booted) delay(2);
  }
  if (!booted) return false;
  // ULD SensorInit
  for (uint16_t a = 0x2D; a <= 0x87; ++a)
    if (!wr8(a, kDefaultConfig[a - 0x2D])) return false;
  uint8_t mux = 0;
  if (!rd8(GPIO_HV_MUX__CTRL, mux)) return false;
  readyLevel_ = uint8_t(!((mux & 0x10) >> 4));   // ULD GetInterruptPolarity
  if (!start()) return false;
  bool ready = false;
  for (int i = 0; i < 200 && !ready; ++i) {
    if (!dataReady(ready)) return false;
    if (!ready) delay(2);
  }
  if (!ready) return false;
  if (!clearInterrupt() || !stop()) return false;
  if (!wr8(VHV_CONFIG__TIMEOUT_MACROP_LOOP_BOUND, 0x09) || !wr8(0x000B, 0)) return false;   // two VHV bounds; start from the last temperature
  if (!setMode(mode) || !setBudget(mode, budgetMs) || !setPeriod(periodMs < budgetMs ? budgetMs : periodMs)) return false;
  ok_ = true;
  return true;
}

bool Vl53l1x::setMode(Mode m) {
  if (m == Mode::Short)
    return wr8(PHASECAL_CONFIG__TIMEOUT_MACROP, 0x14) && wr8(RANGE_CONFIG__VCSEL_PERIOD_A, 0x07) &&
           wr8(RANGE_CONFIG__VCSEL_PERIOD_B, 0x05) && wr8(RANGE_CONFIG__VALID_PHASE_HIGH, 0x38) &&
           wr16(SD_CONFIG__WOI_SD0, 0x0705) && wr16(SD_CONFIG__INITIAL_PHASE_SD0, 0x0606);
  return wr8(PHASECAL_CONFIG__TIMEOUT_MACROP, 0x0A) && wr8(RANGE_CONFIG__VCSEL_PERIOD_A, 0x0F) &&
         wr8(RANGE_CONFIG__VCSEL_PERIOD_B, 0x0D) && wr8(RANGE_CONFIG__VALID_PHASE_HIGH, 0xB8) &&
         wr16(SD_CONFIG__WOI_SD0, 0x0F0D) && wr16(SD_CONFIG__INITIAL_PHASE_SD0, 0x0E0E);
}

bool Vl53l1x::setBudget(Mode m, uint16_t ms) {
  struct Row { uint16_t ms, a, b; };
  static const Row kShort[] = {{15, 0x001D, 0x0027}, {20, 0x0051, 0x006E}, {33, 0x00D6, 0x006E}, {50, 0x01AE, 0x01E8},
                               {100, 0x02E1, 0x0388}, {200, 0x03E1, 0x0496}, {500, 0x0591, 0x05C1}};
  static const Row kLong[] = {{20, 0x001E, 0x0022}, {33, 0x0060, 0x006E}, {50, 0x00AD, 0x00C6},
                              {100, 0x01CC, 0x01EA}, {200, 0x02D9, 0x02F8}, {500, 0x048F, 0x04A4}};
  const Row* rows = m == Mode::Short ? kShort : kLong;
  const size_t n = m == Mode::Short ? sizeof kShort / sizeof kShort[0] : sizeof kLong / sizeof kLong[0];
  for (size_t i = 0; i < n; ++i)
    if (rows[i].ms == ms) return wr16(RANGE_CONFIG__TIMEOUT_MACROP_A_HI, rows[i].a) && wr16(RANGE_CONFIG__TIMEOUT_MACROP_B_HI, rows[i].b);
  return false;   // the ULD only defines these budgets
}

bool Vl53l1x::setPeriod(uint16_t ms) {
  uint16_t pll = 0;
  if (!rd16(RESULT__OSC_CALIBRATE_VAL, pll)) return false;
  pll &= 0x3FF;
  return wr32(SYSTEM__INTERMEASUREMENT_PERIOD, uint32_t(float(pll) * float(ms) * 1.075f));
}

bool Vl53l1x::start() { return wr8(SYSTEM__MODE_START, 0x40); }
bool Vl53l1x::stop() { return wr8(SYSTEM__MODE_START, 0x00); }
bool Vl53l1x::clearInterrupt() { return wr8(SYSTEM__INTERRUPT_CLEAR, 0x01); }

bool Vl53l1x::dataReady(bool& ready) {
  uint8_t s = 0;
  if (!rd8(GPIO__TIO_HV_STATUS, s)) return false;
  ready = (s & 1u) == readyLevel_;
  return true;
}

bool Vl53l1x::read(uint16_t& mm, uint8_t& rangeStatusRegister) {
  return rd8(RESULT__RANGE_STATUS, rangeStatusRegister) && rd16(RESULT__FINAL_RANGE_MM_SD0, mm);
}
