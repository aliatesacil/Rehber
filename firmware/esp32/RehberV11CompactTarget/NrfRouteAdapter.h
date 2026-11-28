#ifndef REHBER_V11_COMPACT_TARGET_NRFROUTEADAPTER_H
#define REHBER_V11_COMPACT_TARGET_NRFROUTEADAPTER_H
#include "NrfPositionClient.h"
#include "RouteGuidance.h"
namespace rehber_v11 {
// Existing route engine uses a cyclic millisecond counter only for duplicate/
// advancement checks. This mapping carries Nordic callback uptime modulo a week
// into its legacy-named field; it is NOT a GNSS GPS time-of-week measurement.
inline bool routeFix(const NrfPositionClient &client,uint32_t now,rehber_v10::GnssFix &out) {
 NrfPosition p;if(!client.fix(now,p)||!p.sample.motion_valid)return false;
 const np_frame &s=p.sample;
 out={s.lat_e7,s.lon_e7,s.accuracy_mm,s.uptime_ms%rehber_v10::GnssPosition::weekMs,
      p.receivedAtMs,uint8_t(s.satellites),int32_t(s.speed_mm_s),int32_t(s.course_e5),
      s.speed_accuracy_mm_s,s.course_accuracy_e5};
 return true;
}
}

#endif // REHBER_V11_COMPACT_TARGET_NRFROUTEADAPTER_H
