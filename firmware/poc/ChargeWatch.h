#pragma once
#include <cstdint>
// Does the cell fill while the module watch stands in its station? (26 Dec 2026)
// The station is seen before the thermal switch (hardware/v13-modullu, "Isı anahtarı"). When the switch opens, the watch still
// reads "in the station" and nobody would know that it does not charge. The only sign is the cell's voltage. It is read once a
// second; the mean of 5 minutes is compared with the one an hour earlier.
//   Charging: ~100 mA into 450 mAh (Seeed's Table 4-2, hardware/v13-modullu/isi.json) is 22 % an hour. On the flattest part of
//     CellGauge.h's curve that is 69 mV an hour; with 80 mA 56 mV, with 80 mA into 500 mAh 52 mV.
//   Not charging: the watch lives on the cell, which falls, or for the first hour creeps up a little after a load.
//   kRiseMv lies between the two. The error of the converter and of the divider is nearly the same in both means and drops out.
//   Lower half (below kQuickMv): there may not be an hour left. It must not fall by more than kFallMv in 15 minutes; a charge
//     raises it by 8 mV or more.
//   Near the end the charger holds 4.2 V: no rise, and nothing is wrong. Read here that is 4016 mV or more: 4.2 V - 1 % - 2 x 50 mV
//     (ESP32-S3 data sheet v2.2, Table 5-6, ATTEN3) - 1 % for two 1 % resistors. From kFlatMv up nothing is said: at worst (read
//     too high) the cell is then 58 % full, and it is seen as soon as it has fallen below.
//   Full: the charger lets go and the cell sinks back by itself, by up to about 0.1 V in some hours (auditor's case, 26 Dec
//     2026). Read too low, that falls below kFlatMv and rises no more, just like a charge that was cut. What tells it apart is
//     the flat top before it: 15 minutes at 4.2 V (kTopMv), at the highest value of this stay. A charge still rises by 8 mV in
//     that time, a cut one has dropped below its highest value. From then on something is wrong only if the cell sinks further
//     than resting explains (kSinkMv), or still sinks after three hours (kStillFallMv in an hour).
//     Left open: a full watch put back so that the charger stops within 20 minutes AND read 0.1 V or more too low still gets
//     one false warning. A shorter look closes that, but then a cut charge was found after 195 minutes instead of 65.
// The curve is a general one, the charge current comes from a document: NOT TRIED ON A BOARD. Test: tests/poc/charge_watch_test.cpp.
namespace rehber::poc {

class ChargeWatch {
 public:
  static constexpr uint32_t kSlotMs = 300000;
  static constexpr uint8_t kSlots = 13;       // the newest and the one an hour before it
  static constexpr uint8_t kQuickSlots = 4;   // the newest and the one 15 minutes before it
  static constexpr uint16_t kRiseMv = 10, kFlatMv = 4000, kQuickMv = 3800, kFallMv = 5;
  static constexpr uint16_t kTopMv = 3, kSinkMv = 105, kStillFallMv = 16;
  static constexpr uint8_t kRestSlots = 36;   // three hours

  void reset() { *this = ChargeWatch{}; }

  // One reading (mV) while the watch stands in the station; 0 and absurd values are not readings.
  void add(uint16_t mv, uint32_t nowMs) {
    if (mv < 2500 || mv > 4500) return;
    if (n_ == 0) sinceMs_ = nowMs;
    sum_ += mv;
    ++n_;
    if (uint32_t(nowMs - sinceMs_) < kSlotMs) return;
    for (uint8_t i = 1; i < kSlots; ++i) slot_[i - 1] = slot_[i];
    slot_[kSlots - 1] = uint16_t(sum_ / n_);
    sum_ = n_ = 0;
    if (count_ < kSlots) ++count_;
    const uint16_t mean = cellMv(), quarter = slot_[kSlots - kQuickSlots];
    if (mean > peak_) peak_ = mean;
    if (count_ >= kQuickSlots && mean >= kFlatMv && mean + kTopMv >= peak_ && quarter + kTopMv >= mean && mean + kTopMv >= quarter) {
      full_ = mean;
      sinceFull_ = 0;
    } else if (sinceFull_ < kRestSlots) {
      ++sinceFull_;
    }
    const bool sinks = !full_ || mean + kSinkMv < full_ || (sinceFull_ == kRestSlots && mean + kStillFallMv < slot_[0]);
    stalled_ = (count_ == kSlots && mean < kFlatMv && mean < slot_[0] + kRiseMv && sinks) ||
               (count_ >= kQuickSlots && mean < kQuickMv && mean + kFallMv < quarter);
  }

  bool stalled() const { return stalled_; }
  uint16_t cellMv() const { return slot_[kSlots - 1]; }   // the last 5 minutes; without a charge current a resting voltage

 private:
  uint16_t slot_[kSlots] = {};
  uint32_t sinceMs_ = 0, sum_ = 0, n_ = 0;
  uint16_t peak_ = 0, full_ = 0;   // of this stay: the highest mean; the mean while the charger held 4.2 V (0 = not seen)
  uint8_t count_ = 0, sinceFull_ = 0;
  bool stalled_ = false;
};

}  // namespace rehber::poc
