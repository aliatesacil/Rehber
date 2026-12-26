#pragma once
#include <cstdint>
// PoC battery estimate that loads cannot fool (11 Dec 2026). The 400 mAh LiPo sits behind the power switch and a
// TPS7333; the ADS1115 reads it once a second (AIN1). Under the camera (~150 mA), a Wi-Fi burst (~300 mA peaks),
// the servo (~350 mA) or the speaker the cell sags by tens to hundreds of mV and a single reading would say
// "empty" while the cell is half full. So:
//   1. PocRuntime gives a reading to the gauge only while nothing loads the cell (no camera, upload, servo,
//      speaker, motor or network job) and the last load ended at least cellSettleMs ago (LiPo relaxation);
//   2. the gauge keeps the last kWindow such readings and reports their median (one odd reading, e.g. a Wi-Fi
//      beacon wake-up during the conversion, cannot move it);
//   3. cellPercent() maps that resting voltage to a state of charge with a generic 1S LiPo curve.
// The curve is a common room-temperature open-circuit table for small LiPo pouch cells, NOT measured for this
// cell; the resting reading still carries ~40-80 mA of idle load, so it reads a few percent low. Calibrate with
// a full discharge at the Deney B bench (pil süresi) before quoting percentages.
namespace rehber::poc {

struct CellPoint {
  uint16_t mv;
  uint8_t pct;
};

// Resting voltage -> percent; descending voltage. 3.69 V ~ 10 %, 3.27 V = empty.
constexpr CellPoint kLipoCurve[] = {
    {4200, 100}, {4150, 95}, {4110, 90}, {4080, 85}, {4020, 80}, {3980, 75}, {3950, 70},
    {3910, 65},  {3870, 60}, {3850, 55}, {3840, 50}, {3820, 45}, {3800, 40}, {3790, 35},
    {3770, 30},  {3750, 25}, {3730, 20}, {3710, 15}, {3690, 10}, {3610, 5},  {3270, 0},
};
constexpr uint8_t kLipoCurvePoints = uint8_t(sizeof kLipoCurve / sizeof kLipoCurve[0]);

constexpr uint8_t cellPercent(uint16_t mv) {
  if (mv >= kLipoCurve[0].mv) return 100;
  for (uint8_t i = 1; i < kLipoCurvePoints; ++i) {
    const CellPoint hi = kLipoCurve[i - 1], lo = kLipoCurve[i];
    if (mv >= lo.mv) {
      const uint32_t span = uint32_t(hi.mv - lo.mv), above = uint32_t(mv - lo.mv);
      return uint8_t(lo.pct + (uint32_t(hi.pct - lo.pct) * above + span / 2u) / span);
    }
  }
  return 0;
}

class CellGauge {
 public:
  static constexpr uint8_t kWindow = 5;
  static constexpr uint8_t kReady = 3;   // readings before the estimate is used

  void reset() { n_ = head_ = 0; }

  // One resting reading (mV); 0 and absurd values (USB power, a dropped conversion) are not readings.
  void add(uint16_t mv) {
    if (mv < 2500 || mv > 4500) return;
    buf_[head_] = mv;
    head_ = uint8_t((head_ + 1u) % kWindow);
    if (n_ < kWindow) ++n_;
  }

  uint8_t count() const { return n_; }
  bool ready() const { return n_ >= kReady; }

  // Median of the kept readings; 0 when there are none.
  uint16_t medianMv() const {
    if (n_ == 0) return 0;
    uint16_t t[kWindow];
    for (uint8_t i = 0; i < n_; ++i) t[i] = buf_[i];
    for (uint8_t i = 1; i < n_; ++i)
      for (uint8_t j = i; j > 0 && t[j] < t[j - 1]; --j) {
        const uint16_t x = t[j];
        t[j] = t[j - 1];
        t[j - 1] = x;
      }
    return n_ % 2u ? t[n_ / 2u] : uint16_t((uint32_t(t[n_ / 2u - 1u]) + t[n_ / 2u]) / 2u);
  }

  uint8_t percent() const { return cellPercent(medianMv()); }

 private:
  uint16_t buf_[kWindow] = {};
  uint8_t n_ = 0, head_ = 0;
};

}  // namespace rehber::poc
