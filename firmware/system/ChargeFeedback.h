#pragma once
#include <cstdint>
#include "../haptics/TactonHaptic.h"
// Blind-accessible charging confirmation & loose-contact (chatter) detector.
// Gives instant unambiguous tactile + spoken confirmation when dropped into the
// one-hand funnel dock, warns immediately if contact is unstable within 2 s,
// and respects quiet night mode so a 3 AM "100% full" alert never wakes the user.
namespace rehber::system {

enum class ChargeNotice : uint8_t {
  None = 0,
  Started,       // Stable VBUS confirmed -> "Şarj başladı."
  PoorContact,   // VBUS dropped/chattered right after docking -> "Şarj teması zayıf..."
  Full,          // Reached 100% / charge done (suppressed when quietNightMode=true)
  Removed,       // Cleanly lifted off dock -> "Şarjdan çıktı, kullanıma hazır."
};

struct ChargeEvent {
  ChargeNotice notice = ChargeNotice::None;
  rehber::haptics::TactonId tacton = rehber::haptics::TactonId::None;
  uint8_t batteryPct = 0;
};

struct ChargeFeedbackConfig {
  uint16_t stableDebounceMs = 150;     // Ignore micro-bounce while watch settles in funnel
  uint16_t poorContactWindowMs = 2000; // Drop inside 2 s of docking triggers PoorContact alert
  uint8_t fullPercentThreshold = 99;
};

inline const char* chargeNoticeText(ChargeNotice notice) {
  switch (notice) {
    case ChargeNotice::Started:
      return "Şarj başladı.";
    case ChargeNotice::PoorContact:
      return "Şarj teması zayıf. Bilekliği yuvaya yeniden oturtun.";
    case ChargeNotice::Full:
      return "Pil tam dolu.";
    case ChargeNotice::Removed:
      return "Şarjdan çıktı. Kullanıma hazır.";
    default:
      return "";
  }
}

class ChargeFeedback {
 public:
  explicit ChargeFeedback(ChargeFeedbackConfig cfg = {}) : cfg_(cfg) {}

  void reset() {
    initialized_ = false;
    rawVbus_ = stableVbus_ = false;
    rawChangedAt_ = dockedAt_ = 0;
    fullAnnounced_ = false;
  }

  ChargeEvent poll(bool vbusPresent, bool chargeDone, uint8_t batteryPct,
                   bool quietNightMode, uint32_t nowMs) {
    using rehber::haptics::TactonId;
    ChargeEvent ev{};
    ev.batteryPct = batteryPct > 100u ? 100u : batteryPct;

    if (!initialized_) {
      initialized_ = true;
      rawVbus_ = stableVbus_ = vbusPresent;
      rawChangedAt_ = dockedAt_ = nowMs;
      fullAnnounced_ = vbusPresent && (chargeDone || ev.batteryPct >= cfg_.fullPercentThreshold);
      return ev;
    }

    if (vbusPresent != rawVbus_) {
      rawVbus_ = vbusPresent;
      rawChangedAt_ = nowMs;
    }

    if (rawVbus_ != stableVbus_ && uint32_t(nowMs - rawChangedAt_) >= cfg_.stableDebounceMs) {
      stableVbus_ = rawVbus_;
      if (stableVbus_) {
        dockedAt_ = nowMs;
        fullAnnounced_ = chargeDone || ev.batteryPct >= cfg_.fullPercentThreshold;
        ev.notice = ChargeNotice::Started;
        ev.tacton = TactonId::ChargeStarted;
        return ev;
      } else {
        // Dropped very quickly after docking -> likely misaligned/bumped -> warn loudly!
        if (uint32_t(nowMs - dockedAt_) <= cfg_.poorContactWindowMs) {
          ev.notice = ChargeNotice::PoorContact;
          ev.tacton = TactonId::ChargePoorContact;
        } else {
          ev.notice = ChargeNotice::Removed;
          ev.tacton = TactonId::ChargeDisconnected;
        }
        fullAnnounced_ = false;
        return ev;
      }
    }

    if (stableVbus_ && !fullAnnounced_ &&
        (chargeDone || ev.batteryPct >= cfg_.fullPercentThreshold)) {
      fullAnnounced_ = true;
      if (!quietNightMode) {
        ev.notice = ChargeNotice::Full;
        ev.tacton = TactonId::ChargeFull;
      }
    }
    return ev;
  }

  bool isDocked() const { return stableVbus_; }

 private:
  ChargeFeedbackConfig cfg_;
  bool initialized_ = false;
  bool rawVbus_ = false;
  bool stableVbus_ = false;
  bool fullAnnounced_ = false;
  uint32_t rawChangedAt_ = 0;
  uint32_t dockedAt_ = 0;
};

}  // namespace rehber::system
