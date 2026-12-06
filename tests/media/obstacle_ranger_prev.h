#pragma once
// Frozen copy of the previous ObstacleRanger (distance-only urgency, 150..170 deg/s swing gate),
// kept only so tests/media/obstacle_sim_benchmark.cpp can score both designs on the same trials.
// Behaviour is unchanged; the only additions are the diagnostic accessors lastSampleFate(),
// windowCount() and filteredSlot(). Not used by any firmware.
#include "../../firmware/sensors/ObstacleRanger.h"

namespace rehber::sensors::prev {

struct ObstacleConfig {
  uint16_t urgentMm;
  uint16_t nearMm;
  uint16_t farMm;
  uint16_t hysteresisMm;
  uint16_t maxRangeMm;           // longer readings are "clear"
  uint16_t nearestIntervalMs;    // pulse period at urgentMm (closest non-urgent distance)
  uint16_t farthestIntervalMs;   // pulse period at farMm
  uint16_t urgentIntervalMs;     // pulse period inside the urgent zone
  uint16_t pulseMs;
  uint16_t urgentPulseMs;
  uint16_t farPermille, nearPermille, urgentPermille;
  bool pulseInFar;               // expert: no pulses in the far zone (less chatter in crowds)
  bool quietWhenStill;           // standing still: only the urgent entry event, no pulsing
  int16_t floorPitchDeg;         // pointing lower than this: arm hanging / aimed at the floor
  uint16_t swingDps;             // faster rotation than this: swinging
  uint16_t settleMs;             // quiet time after a swing
  uint16_t sensorHeightMm;       // ToF height above the floor with the forearm held forward
  uint16_t floorClearMm;         // hit points lower than this are floor / kerb
  uint16_t overheadMm;           // hit points higher than this are ceiling / above the head
  uint16_t headHeightMm;         // hit points at or above this are flagged head/chest height
  uint16_t urgentRepeatMs;       // minimum gap between two urgent events
  uint16_t staleMs;              // no usable sample for this long: Unknown, no cues

  // Adult, ~1.2 m/s walking: the urgent edge leaves ~0.7 s to stop.
  static constexpr ObstacleConfig standard() {
    return {800, 1500, 2500, 150, 4000, 160, 900, 110, 50, 70, 450, 700, 1000, true, true,
            -50, 150, 250, 1000, 300, 2100, 1100, 1500, 400};
  }
  // Child: slower reactions, lower wrist and head: earlier warnings, lower overhead limit.
  static constexpr ObstacleConfig child() {
    return {1000, 1800, 3000, 150, 4000, 160, 900, 110, 50, 70, 450, 700, 1000, true, true,
            -50, 150, 250, 750, 250, 1700, 800, 1500, 400};
  }
  // Senior: slower reactions and lower vibration sensitivity: earlier, longer pulses.
  static constexpr ObstacleConfig senior() {
    return {1000, 1800, 3000, 150, 4000, 180, 1000, 120, 65, 85, 550, 800, 1000, true, true,
            -50, 150, 300, 950, 300, 2000, 1050, 1500, 400};
  }
  // Expert: shorter range, no far pulses: fewer cues in busy places.
  static constexpr ObstacleConfig expert() {
    return {600, 1200, 2000, 100, 4000, 150, 800, 100, 45, 65, 400, 650, 1000, false, true,
            -50, 170, 200, 1000, 300, 2100, 1100, 1200, 400};
  }

  constexpr bool valid() const {
    return urgentMm > 0 && urgentMm < nearMm && nearMm < farMm && farMm <= maxRangeMm &&
           urgentIntervalMs > urgentPulseMs && nearestIntervalMs > pulseMs &&
           farthestIntervalMs >= nearestIntervalMs && floorClearMm < overheadMm &&
           staleMs > 0;
  }
};

class ObstacleRanger {
 public:
  static constexpr uint16_t kNoTarget = 0xFFFFu;
  static constexpr float kHalfFovDeg = 13.5f;   // VL53L1X: 27 deg full field of view

  explicit ObstacleRanger(ObstacleConfig cfg = ObstacleConfig::standard())
      : c_(cfg.valid() ? cfg : ObstacleConfig::standard()) {}

  bool setConfig(ObstacleConfig cfg) {
    if (!cfg.valid()) return false;
    c_ = cfg;
    flush();
    return true;
  }
  const ObstacleConfig& config() const { return c_; }

  void setEnabled(bool on) {
    if (on == enabled_) return;
    enabled_ = on;
    flush();
    havePulse_ = false;
  }
  bool enabled() const { return enabled_; }
  ObstacleZone zone() const { return zone_; }
  // Diagnostics added for the benchmark (same meaning as in the current ObstacleRanger).
  SampleFate lastSampleFate() const { return fate_; }
  uint8_t windowCount() const { return n_; }
  uint8_t filteredSlot() const { return slot_; }

  // Pulse period for a filtered distance in a zone: urgentIntervalMs inside Urgent, otherwise a
  // straight line from nearestIntervalMs at urgentMm to farthestIntervalMs at farMm.
  static uint16_t intervalFor(const ObstacleConfig& c, ObstacleZone z, uint16_t mm) {
    if (z == ObstacleZone::Urgent) return c.urgentIntervalMs;
    if (mm <= c.urgentMm) return c.nearestIntervalMs;
    if (mm >= c.farMm) return c.farthestIntervalMs;
    const uint32_t span = uint32_t(c.farthestIntervalMs - c.nearestIntervalMs);
    return uint16_t(c.nearestIntervalMs + span * uint32_t(mm - c.urgentMm) / uint32_t(c.farMm - c.urgentMm));
  }

  // The wrist turns about the elbow: pointing the forearm down lowers the sensor. Forearm length
  // (elbow to sensor) is taken as a quarter of the elbow height, 250 mm for the adult profiles.
  static float sensorHeightAt(const ObstacleConfig& c, float pitchDeg) {
    return float(c.sensorHeightMm) * (1.0f + 0.25f * std::sin(pitchDeg * 0.0174532925f));
  }

  // Zone for a filtered distance given the current zone (hysteresis on the edges already held).
  static ObstacleZone zoneFor(const ObstacleConfig& c, uint16_t mm, ObstacleZone current) {
    if (mm == kNoTarget) return ObstacleZone::Clear;
    const uint32_t h = c.hysteresisMm;
    const uint32_t urgentEdge = c.urgentMm + (current >= ObstacleZone::Urgent ? h : 0u);
    const uint32_t nearEdge = c.nearMm + (current >= ObstacleZone::Near ? h : 0u);
    const uint32_t farEdge = c.farMm + (current >= ObstacleZone::Far ? h : 0u);
    return mm < urgentEdge ? ObstacleZone::Urgent
           : mm < nearEdge ? ObstacleZone::Near
           : mm < farEdge  ? ObstacleZone::Far
                           : ObstacleZone::Clear;
  }

  // Call every control tick (10..50 ms); pass the new ToF sample when there is one.
  ObstacleCue update(uint32_t nowMs, const ImuPose& pose, const TofSample* sample = nullptr) {
    ObstacleCue cue{};
    const ObstacleZone before = reported_;
    fate_ = SampleFate::NoSample;
    slot_ = 0xFFu;
    if (!enabled_) {
      cue.suppressed = ObstacleSuppress::Disabled;
      return report(cue, before);
    }

    // 1. Pose gates: a swing or an aimed-at-the-floor arm flushes the filter.
    const bool swinging = pose.rateDps > float(c_.swingDps);
    if (swinging) {
      swingSeen_ = true;
      lastSwingMs_ = nowMs;
    }
    const bool settling = swingSeen_ && uint32_t(nowMs - lastSwingMs_) < c_.settleMs;
    const bool down = pose.pitchDeg < float(c_.floorPitchDeg);
    if (swinging || settling || down) {
      flush();
      if (sample) fate_ = SampleFate::Gated;
      cue.suppressed = (swinging || settling) ? ObstacleSuppress::Swinging : ObstacleSuppress::PointingDown;
      return report(cue, before);
    }

    // 2. Sample -> usable value (target mm or kNoTarget) or dropped.
    if (sample) {
      const TofReading r = classifyTof(sample->status);
      if (r == TofReading::Target && sample->mm > 0u) {
        if (sample->mm > c_.maxRangeMm) {
          push(kNoTarget, false, nowMs);
          fate_ = SampleFate::Clear;
        } else {
          const float h = sensorHeightAt(c_, pose.pitchDeg);
          const float z = h + float(sample->mm) * std::sin(pose.pitchDeg * 0.0174532925f);
          const float zLow = h + float(sample->mm) * std::sin((pose.pitchDeg - kHalfFovDeg) * 0.0174532925f);
          if (zLow < float(c_.floorClearMm) || z > float(c_.overheadMm)) {
            push(kNoTarget, false, nowMs);
            fate_ = SampleFate::Rejected;
          } else {
            push(sample->mm, z >= float(c_.headHeightMm), nowMs);
            fate_ = SampleFate::Target;
          }
        }
      } else if (r == TofReading::NoTarget) {
        push(kNoTarget, false, nowMs);
        fate_ = SampleFate::Clear;
      } else {
        fate_ = SampleFate::Dropped;
      }
    }

    // 3. Stale or not enough samples yet: no cues.
    if (!haveUsable_ || uint32_t(nowMs - lastUsableMs_) > c_.staleMs) {
      flush();
      cue.suppressed = ObstacleSuppress::Stale;
      return report(cue, before);
    }
    if (n_ < 2u) return report(cue, before);

    // 4. Filter and zone.
    const uint16_t d = filtered();
    zone_ = zoneFor(c_, d, zone_);
    cue.zone = zone_;
    cue.filteredMm = d == kNoTarget ? 0u : d;
    cue.headHeight = d != kNoTarget && filteredHead();

    // 5. Urgent entry event (also while standing still), rate limited.
    if (zone_ == ObstacleZone::Urgent && before != ObstacleZone::Urgent &&
        (!haveUrgent_ || uint32_t(nowMs - lastUrgentMs_) >= c_.urgentRepeatMs)) {
      haveUrgent_ = true;
      lastUrgentMs_ = nowMs;
      cue.urgentEvent = true;
    }

    // 6. Periodic sonar pulses.
    const bool pulsingZone = zone_ == ObstacleZone::Urgent || zone_ == ObstacleZone::Near ||
                             (zone_ == ObstacleZone::Far && c_.pulseInFar);
    if (pulsingZone && (pose.walking || !c_.quietWhenStill)) {
      cue.intervalMs = intervalFor(c_, zone_, d);
      if (cue.urgentEvent || !havePulse_ || uint32_t(nowMs - lastPulseMs_) >= cue.intervalMs) {
        havePulse_ = true;
        lastPulseMs_ = nowMs;
        cue.pulse = true;
      }
    } else if (cue.urgentEvent) {
      havePulse_ = true;
      lastPulseMs_ = nowMs;
      cue.pulse = true;   // standing still: one firm pulse with the urgent event
    }
    if (cue.pulse) {
      const bool urgent = zone_ == ObstacleZone::Urgent;
      cue.pulseMs = urgent ? c_.urgentPulseMs : c_.pulseMs;
      cue.intensityPermille = urgent ? c_.urgentPermille
                              : zone_ == ObstacleZone::Near ? c_.nearPermille
                                                            : c_.farPermille;
    }
    return report(cue, before);
  }

 private:
  void flush() {
    n_ = 0;
    zone_ = ObstacleZone::Unknown;
  }

  void push(uint16_t v, bool head, uint32_t nowMs) {
    buf_[2] = buf_[1];
    buf_[1] = buf_[0];
    buf_[0] = v;
    head_[2] = head_[1];
    head_[1] = head_[0];
    head_[0] = head;
    if (n_ < 3u) ++n_;
    haveUsable_ = true;
    lastUsableMs_ = nowMs;
  }

  uint16_t filtered() {
    if (n_ == 2u) {
      slot_ = buf_[0] > buf_[1] ? 0u : 1u;
      return buf_[slot_];
    }
    const uint16_t a = buf_[0], b = buf_[1], c = buf_[2];
    slot_ = ((a >= b && a <= c) || (a <= b && a >= c))   ? 0u
            : ((b >= a && b <= c) || (b <= a && b >= c)) ? 1u
                                                         : 2u;
    return buf_[slot_];
  }

  // Head-height flag of the samples that agree with the filtered value (majority of the window).
  bool filteredHead() const {
    uint8_t votes = 0;
    for (uint8_t i = 0; i < n_; ++i) votes = uint8_t(votes + (head_[i] && buf_[i] != kNoTarget ? 1u : 0u));
    return votes * 2u >= n_;
  }

  ObstacleCue report(ObstacleCue& cue, ObstacleZone before) {
    cue.zone = cue.suppressed == ObstacleSuppress::None ? cue.zone : ObstacleZone::Unknown;
    reported_ = cue.zone;
    cue.zoneChanged = cue.zone != before;
    return cue;
  }

  ObstacleConfig c_;
  bool enabled_ = true;
  SampleFate fate_ = SampleFate::NoSample;
  uint8_t slot_ = 0xFFu;
  uint16_t buf_[3]{};
  bool head_[3]{};
  uint8_t n_ = 0;
  bool haveUsable_ = false;
  uint32_t lastUsableMs_ = 0;
  bool swingSeen_ = false;
  uint32_t lastSwingMs_ = 0;
  ObstacleZone zone_ = ObstacleZone::Unknown;
  ObstacleZone reported_ = ObstacleZone::Unknown;
  bool havePulse_ = false;
  uint32_t lastPulseMs_ = 0;
  bool haveUrgent_ = false;
  uint32_t lastUrgentMs_ = 0;
};

}  // namespace rehber::sensors::prev
