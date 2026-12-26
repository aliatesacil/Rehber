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
  uint32_t settleMs = 20;       // a step must hold this long (contact bounce)
};

class KeyChord {
 public:
  explicit KeyChord(KeyChordConfig cfg = {}) : c_(cfg) {}

  // raw: ADS1115 AIN0 count (125 uV/count). Call at a steady rate (every 5..10 ms).
  KeyPair sample(int16_t raw, uint32_t nowMs) {
    ladder_.sample(espcam::adsToAdc12(raw), nowMs);
    const Key level = ladder_.state();
    const KeyPair prev = state_;
    if (level == Key::None) {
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
    if (!prev.stop) {
      pressMax_ = 0;
      cand_ = false;
      if (learnedRef_ > 0) {
        state_ = {belowRef(raw, learnedRef_, c_.dropPermille), true};
      } else {
        state_ = {prev.read, true};   // fallback: READ held and STOP added
      }
      if (state_.read) chordMin_ = raw;
      else noteStopOnly(raw);
      enteredMs_ = nowMs;
      return state_;
    }
    if (!state_.read) {
      // STOP only: a settled step down means READ was added.
      const int16_t ref = learnedRef_ > 0 ? learnedRef_ : pressMax_;
      const bool low = ref > 0 && belowRef(raw, ref, c_.dropPermille);
      if (flip(low, nowMs)) {
        state_.read = true;
        chordMin_ = raw;
      } else if (!low) {
        noteStopOnly(raw);
        if (uint32_t(nowMs - enteredMs_) >= c_.settleMs && pressMax_ > 0) learnedRef_ = pressMax_;
      }
      return state_;
    }
    // Both: a settled step up means READ was released, STOP still held.
    if (raw < chordMin_) chordMin_ = raw;
    const bool high = int32_t(raw) * 1000 > int32_t(chordMin_) * int32_t(1000 + c_.dropPermille);
    if (flip(high, nowMs)) {
      state_.read = false;
      pressMax_ = raw;
      enteredMs_ = nowMs;
    }
    return state_;
  }

  KeyPair state() const { return state_; }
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
  int16_t pressMax_ = 0;
  int16_t chordMin_ = 0;
  bool cand_ = false;
  uint32_t candSince_ = 0;
  uint32_t enteredMs_ = 0;
};

}  // namespace rehber::poc
