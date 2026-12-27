#pragma once
#include <cstdint>
#include "EspCamBoard.h"
#include "KeyLadder.h"
// PoC: READ + STOP held together (the SOS chord) on the one-pin ladder.
//
// KeyLadder reads "both" as STOP on purpose: with +/-20 % resistors the absolute level of both
// keys (Rs || Rr = 0.91 k) overlaps the level of STOP alone (1 k). The chord is still visible in
// two relative ways, both independent of resistor tolerance and of the 3.3 V rail:
//   1. Order: READ is held and the level falls straight to STOP without passing through "none".
//   2. Step: adding READ to a held STOP lowers the node by Rr/(Rr+Rs+..) ~ 6..12 % (nominal 8.3 %);
//      releasing it raises it back. The ADS1115 resolves ~2,400 counts at the STOP level, so a
//      4 % step is ~100 counts against ~2 counts of noise.
// The STOP-only level of this device is learned from every plain STOP press (its highest settled
// value), so a later "READ released, STOP pressed within the debounce time" is not mistaken for
// a chord: with a learned level the step test decides, the order test is only the fallback until
// the first STOP press after boot. A rail sag while WiFi transmits (~1.5 %) stays under the 4 %.
//
// Both keys at once (within the debounce time) with no STOP press before them show neither an order nor a step. Until 27 Dec
// 2026 that level was even learned as STOP alone, and no chord, so no SOS, was seen until the next plain STOP press. Now the
// level as a share of the idle rail decides, but only after a while: STOP alone is 0.0909 of it, both 0.0833 (nominal), and a
// press that stays on the lower side of the middle is both keys. With 1 % resistors the two never meet. With worse ones STOP
// alone may sit on the lower side: then a STOP held for more than 1.2 s counts as both (0.5 s before the first short press),
// and the SOS starts after 3 s of it. lateMs(): how long both were down before it was known, so that the three seconds of
// the SOS run from the press.
//
// The rail sags for a moment when Wi-Fi, the motor or the speaker draws current, and the converter then reads less, as if a
// key had been added. It never reads more. So the level is the highest of the last three samples, the lower side counts only
// while it lasts without a break, and READ counts as let go only when the level is that of STOP alone again. The learned level
// follows the idle rail: the rail may be another one than on the day it was learned (battery, warmth).
namespace rehber::poc {

struct KeyPair {
  bool read = false;
  bool stop = false;
};

// Two keys on two pins (module watch, XiaoS3Board.h): only the contact bounce to remove, each key on its own.
class KeyPairDebounce {
 public:
  static constexpr uint32_t kDebounceMs = 20;
  KeyPair sample(KeyPair now, uint32_t nowMs) {
    settle(now.read, state_.read, readSince_, nowMs);
    settle(now.stop, state_.stop, stopSince_, nowMs);
    return state_;
  }
  KeyPair state() const { return state_; }

 private:
  static void settle(bool now, bool& stable, uint32_t& since, uint32_t nowMs) {
    if (now == stable) since = nowMs;
    else if (uint32_t(nowMs - since) >= kDebounceMs) stable = now;
  }
  KeyPair state_{};
  uint32_t readSince_ = 0, stopSince_ = 0;
};

struct KeyChordConfig {
  uint16_t dropPermille = 40;   // relative step that means "READ added to STOP"
  uint16_t backPermille = 30;   // this close to the learned level READ counts as let go (both keys are ~83 below it)
  uint32_t settleMs = 20;       // a step must hold this long (contact bounce)
  uint16_t bothPermyriad = 871;   // of the idle level: below this STOP's level is more likely both keys
  uint32_t firstLowMs = 500;    // ... and is taken for them after this long, when no short STOP press was seen at that level
  uint32_t lowMs = 1200;        // ... and after this long when one was
};

class KeyChord {
 public:
  explicit KeyChord(KeyChordConfig cfg = {}) : c_(cfg) {}

  // raw: ADS1115 AIN0 count (125 uV/count). Call at a steady rate (every 5..10 ms).
  KeyPair sample(int16_t raw, uint32_t nowMs) {
    ladder_.sample(espcam::adsToAdc12(raw), nowMs);
    const Key level = ladder_.state();
    const KeyPair prev = state_;
    lateMs_ = 0;
    if (level == Key::None) {
      if (prev.stop && !prev.read) shortSeen_ = shortSeen_ || uint32_t(nowMs - enteredMs_) < c_.firstLowMs;
      if (KeyLadder::classify(espcam::adsToAdc12(raw)) == Key::None) idle_ = raw > idle_ ? raw : int16_t(idle_ - (idle_ - raw) / 16);
      state_ = {};
      cand_ = false;
      return state_;
    }
    if (level == Key::Read) {
      state_ = {true, false};
      cand_ = false;
      return state_;
    }
    // STOP level: STOP alone, or both. While the ladder debounces a change to another level, the
    // raw samples belong to that other level and must not touch the STOP references.
    if (KeyLadder::classify(espcam::adsToAdc12(raw)) != Key::Stop) {
      cand_ = false;
      return state_;
    }
    if (!prev.stop) last_[0] = last_[1] = raw;
    const int16_t seen = raw;
    if (last_[0] > raw) raw = last_[0];
    if (last_[1] > raw) raw = last_[1];
    last_[0] = last_[1];
    last_[1] = seen;
    const bool lowerSide = int32_t(raw) * 10000 < int32_t(idle_) * c_.bothPermyriad;
    const int16_t learned = learnedRef_ > 0 ? int16_t(int32_t(learnedRef_) * idle_ / learnedIdle_) : int16_t(0);
    if (!prev.stop) {
      pressMax_ = 0;
      cand_ = false;
      if (learnedRef_ > 0) {
        state_ = {belowRef(raw, learned, c_.dropPermille), true};
      } else {
        state_ = {prev.read, true};   // fallback: READ held and STOP added
      }
      if (state_.read) chordMin_ = raw;
      else noteStopOnly(raw);
      enteredMs_ = lowSinceMs_ = nowMs;
      return state_;
    }
    if (!state_.read) {
      // STOP only: a settled step down means READ was added.
      const int16_t ref = learnedRef_ > 0 ? learned : pressMax_;
      const bool low = ref > 0 && belowRef(raw, ref, c_.dropPermille);
      if (low || !lowerSide) lowSinceMs_ = nowMs;
      if (flip(low, nowMs)) {
        state_.read = true;
        chordMin_ = raw;
      } else if (!low && uint32_t(nowMs - lowSinceMs_) >= (shortSeen_ ? c_.lowMs : c_.firstLowMs)) {
        state_.read = true;   // pressed together: what was learned from it is not STOP alone
        lateMs_ = nowMs - lowSinceMs_;
        chordMin_ = raw;
        learnedRef_ = 0;
        shortSeen_ = false;
      } else if (!low) {
        noteStopOnly(raw);
        if (uint32_t(nowMs - enteredMs_) >= c_.settleMs && pressMax_ > 0) {
          learnedRef_ = pressMax_;
          learnedIdle_ = idle_;
        }
      }
      return state_;
    }
    // Both: READ was released, STOP still held, when the level is settled near that of STOP alone. A step up that ends below it
    // is the end of a sag.
    if (raw < chordMin_) chordMin_ = raw;
    const bool high = learned > 0 ? !belowRef(raw, learned, c_.backPermille)
                                  : !lowerSide && int32_t(raw) * 1000 > int32_t(chordMin_) * int32_t(1000 + c_.dropPermille);
    if (flip(high, nowMs)) {
      state_.read = false;
      pressMax_ = raw;
      enteredMs_ = lowSinceMs_ = nowMs;
    }
    return state_;
  }

  KeyPair state() const { return state_; }
  uint32_t lateMs() const { return lateMs_; }   // not 0 only in the sample that found both
  int16_t learnedStopLevel() const { return learnedRef_; }
  const KeyLadder& ladder() const { return ladder_; }

 private:
  static bool belowRef(int16_t raw, int16_t ref, uint16_t dropPermille) {
    return int32_t(raw) * 1000 < int32_t(ref) * int32_t(1000 - dropPermille);
  }
  void noteStopOnly(int16_t raw) {
    if (raw > pressMax_) pressMax_ = raw;
  }
  // True once a condition has held for settleMs.
  bool flip(bool cond, uint32_t nowMs) {
    if (!cond) {
      cand_ = false;
      return false;
    }
    if (!cand_) {
      cand_ = true;
      candSince_ = nowMs;
      return false;
    }
    if (uint32_t(nowMs - candSince_) < c_.settleMs) return false;
    cand_ = false;
    return true;
  }

  KeyChordConfig c_;
  KeyLadder ladder_;
  KeyPair state_{};
  int16_t learnedRef_ = 0;
  int16_t learnedIdle_ = 0;    // the idle level when it was learned
  int16_t pressMax_ = 0;
  int16_t chordMin_ = 0;
  int16_t last_[2] = {0, 0};   // the two samples before this one, at the STOP level
  int16_t idle_ = 26400;     // the rail as the converter sees it (no key); 3.3 V until it is seen
  bool shortSeen_ = false;   // a short plain STOP press at the learned level
  bool cand_ = false;
  uint32_t candSince_ = 0;
  uint32_t enteredMs_ = 0;
  uint32_t lowSinceMs_ = 0;   // on the lower side without a break since then
  uint32_t lateMs_ = 0;
};

}  // namespace rehber::poc
