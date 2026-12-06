#pragma once
#include <cmath>
#include <cstdint>
// Wrist "haptic sonar" for chest- and head-height obstacles (pure C++17, no Arduino).
//
// A long cane finds what is on the ground; it misses what sticks out at chest or head height
// (open cupboard doors, truck mirrors, low branches, signs). A wrist-worn time-of-flight sensor
// (VL53L1X class, ~4 m in the dark) looking forward along the forearm closes that gap, the way
// wrist sonar bands do: the closer the object, the faster the pulses.
//
// What this class does with each sample:
//   1. Status: ST's ULD range status decides whether a reading is a target, "nothing in range"
//      (clear) or junk (sigma fail, wrap-around, first-range, hardware fail). Junk is dropped,
//      never treated as "near".
//   2. Geometry: with the forearm pitch from the IMU, the hit point's height is
//      h + distance * sin(pitch), where the sensor height h follows the forearm turning about the
//      elbow (pointing down lowers the wrist). The sensor reports the nearest return in its 27 deg
//      cone, so the floor is seen first through the cone's lowest ray: a reading whose lowest-ray
//      hit is below floorClearMm may be the floor or a kerb (the cane's job). One whose axis hit is
//      above overheadMm is the ceiling. Both count as "nothing there". Hits on the axis at or above
//      headHeightMm are flagged, because those are the ones a cane misses.
//   3. Filter: median of the last 3 usable samples; with only 2 the farther one wins. One stray
//      near reading never starts a cue. The median drives the Near / Far / Clear zones and the
//      pulse rhythm, with profile-dependent edges and hysteresis.
//   4. Urgency is time to contact, not distance. A walker closes on a wall at 0.8..1.4 m/s, so a
//      fixed 0.8 m edge leaves 0.15..0.25 s before 0.6 m; a time horizon leaves the same reaction
//      time at every speed. Closing speed comes from a robust straight-line fit of range against
//      time over the last 1.6 s of stable-beam samples (5.), anchored at the newest ones: the line
//      with most samples inside the noise band (50 mm + 5 %) wins, then a least-squares fit on
//      them. The fit is used only if its samples span >= 0.4 s, the beam's mean direction (tilt
//      averaged over ~1 s, so the stride's swing cancels) moved less than kMaxDriftDeg over them
//      (a range change seen while the arm is slowly lowered or raised is rotation, not walking;
//      the 1 s average catches turns lasting about a second or more, quicker ones are kept out by
//      stableDps) and the speed is one a walker, or someone walking toward them, can have
//      (<= 3 m/s).
//      Urgent = the median target agrees with that line and its time to contact is at most
//      ttcHorizonMs (child / senior longer, expert shorter) inside farMm, or the median is closer
//      than the hard floor urgentMm. A line that says "not closing" (|v| < 0.15 m/s over >= 1 s,
//      80 % of the samples on it) turns the hard-floor zone into Near: a wearer who stopped in
//      front of a wall gets the fastest proximity rhythm, not urgent alarms. Urgency is left at
//      1.3 x the horizon (hysteresis) and urgentEvent is rate limited as before.
//   5. Arm swing is not muted. A raised forearm swings +-10..25 deg with every stride (up to
//      ~250 deg/s mid-swing, little at the turning points). The gyro marks each sample:
//      - stable: at most stableDps since the previous sample (150 deg/s: the beam turns < 5 deg,
//        a fifth of its width, during one 33 ms ranging). Only stable samples feed the fit; all
//        others still feed the median and the zones.
//      - tilt lag: the 250 ms tilt filter lags a turning arm. Its error e obeys
//        de/dt = dtheta/dt - e/tau, so L with dL/dt = |omega| - L/tau bounds it (|omega| also
//        holds yaw and roll: conservative). A return closer than the hard floor is urgent only if,
//        with the beam as low as pitch - L, its lowest-ray hit would still be above floorClearMm;
//        otherwise it may be the floor seen during a quick downward wrist move and is Near at most
//        (and a Near return that could be the floor is Far).
//      - fast: rotation faster than any gait swing (fastDps: a flick, raising or lowering the arm)
//        or a forearm aimed at the floor flushes the filter and the fit and mutes cues, for
//        settleMs after a fast move, so a stale reading from the old pose cannot fire.
//      While the wearer stands still only the urgent *entry* event fires, no periodic pulsing, so
//      a seated user is not buzzed by the wall in front of them.
//   6. Output: a pulse interval that shrinks with distance (Sunu-style haptic sonar), a pulse
//      length and strength per zone, and a rate-limited urgentEvent the caller uses to preempt
//      lower-priority vibration (navigation, clock) - never safety alarms (fall, SOS).
//
// Thresholds are starting values for a first wrist trial. No field detection rate is claimed: bright
// sunlight shortens a VL53L1X's range a lot, and dark, glossy or thin objects may not return.
// The IMU gives only the low-passed pitch and |omega| (no signed rates), so the fit cannot tell a
// rotation from a step by itself; the stable-beam, drift and tilt-lag rules are what keep floor
// and walls sweeping through the cone from looking like an approach. Head-height objects above
// the cone (over ~1.35 m when close, from a ~1 m wrist) are not seen at all near the deadline;
// time-to-contact urgency only helps when they were seen farther away.
// Simulated rates (not field data): tests/media/obstacle_sim_benchmark.cpp, firmware/sensors/README.md.
namespace rehber::sensors {

// ST ULD range status (after VL53L1X_GetRangeStatus): 0 valid, 1 sigma fail, 2 signal fail,
// 3 min-range clipped, 4 out of bounds (phase), 5 hardware fail, 6 valid without wrap check
// (first range), 7 wrap-around, 9.. internal codes, 255 unknown.
constexpr uint8_t vl53l1xUldStatus(uint8_t rangeStatusRegister) {
  switch (rangeStatusRegister & 0x1Fu) {
    case 9: return 0;
    case 6: return 1;
    case 4: return 2;
    case 8: return 3;
    case 5: return 4;
    case 3: return 5;
    case 19: return 6;
    case 7: return 7;
    case 12: return 9;
    case 18: return 10;
    case 22: return 11;
    case 23: return 12;
    case 13: return 13;
    default: return 255;
  }
}

enum class TofReading : uint8_t { Target = 0, NoTarget, Invalid };

// Signal fail (2) and out of bounds (4) mean no usable return inside the range: "clear".
// Everything else but 0 is dropped; a wrap-around (7) can alias a far wall to a near distance.
constexpr TofReading classifyTof(uint8_t uldStatus) {
  return uldStatus == 0u                      ? TofReading::Target
         : (uldStatus == 2u || uldStatus == 4u) ? TofReading::NoTarget
                                                : TofReading::Invalid;
}

struct TofSample {
  uint16_t mm = 0;
  uint8_t status = 255;  // ULD status (vl53l1xUldStatus of the register)
};

// pitchDeg: elevation of the sensor's optical axis above horizontal (+ up, - toward the floor),
// from a TiltFilter of ObstacleRanger::kTiltTauMs (the tilt-lag bound assumes it). rateDps: magnitude of the
// angular rate. walking: step activity from the accelerometer.
struct ImuPose {
  float pitchDeg = 0.0f;
  float rateDps = 0.0f;
  bool walking = false;
};

enum class ObstacleZone : uint8_t { Unknown = 0, Clear, Far, Near, Urgent };
enum class ObstacleSuppress : uint8_t { None = 0, Disabled, Swinging, PointingDown, Stale };
// What update() did with the ToF sample of that call (diagnostics; the simulation uses it to
// follow the median window): gated by a pose rule, dropped (junk status), clear (nothing in range),
// rejected (floor / ceiling) or a target.
enum class SampleFate : uint8_t { NoSample = 0, Gated, Dropped, Clear, Rejected, Target };

struct ObstacleConfig {
  uint16_t urgentMm;             // hard floor: closer is urgent at any closing speed (see 4., 5.)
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
  uint16_t fastDps;              // faster rotation than any gait swing: flick / arm raised or lowered
  uint16_t settleMs;             // quiet time after a fast move
  uint16_t sensorHeightMm;       // ToF height above the floor with the forearm held forward
  uint16_t floorClearMm;         // hit points lower than this are floor / kerb
  uint16_t overheadMm;           // hit points higher than this are ceiling / above the head
  uint16_t headHeightMm;         // hit points at or above this are flagged head/chest height
  uint16_t urgentRepeatMs;       // minimum gap between two urgent events
  uint16_t staleMs;              // no usable sample for this long: Unknown, no cues
  uint16_t ttcHorizonMs;         // urgent when the time to contact is this short (0: distance only)
  uint16_t stableDps;            // beam rate at or below this: the sample may feed the closing speed
                                 // (must be below fastDps)

  // Adult: ~0.4..0.7 s to feel the cue and decide, ~1 step to stop: 1.5 s to contact.
  static constexpr ObstacleConfig standard() {
    return {800, 1500, 2500, 150, 4000, 160, 900, 110, 50, 70, 450, 700, 1000, true, true,
            -50, 300, 250, 1000, 300, 2100, 1100, 1500, 400, 1500, 150};
  }
  // Child: slower reactions, lower wrist and head: earlier warnings, lower overhead limit.
  static constexpr ObstacleConfig child() {
    return {1000, 1800, 3000, 150, 4000, 160, 900, 110, 50, 70, 450, 700, 1000, true, true,
            -50, 300, 250, 750, 250, 1700, 800, 1500, 400, 2000, 150};
  }
  // Senior: slower reactions and lower vibration sensitivity: earlier, longer pulses.
  static constexpr ObstacleConfig senior() {
    return {1000, 1800, 3000, 150, 4000, 180, 1000, 120, 65, 85, 550, 800, 1000, true, true,
            -50, 300, 300, 950, 300, 2000, 1050, 1500, 400, 2000, 150};
  }
  // Expert: shorter range, no far pulses, shorter horizon: fewer cues in busy places.
  static constexpr ObstacleConfig expert() {
    return {600, 1200, 2000, 100, 4000, 150, 800, 100, 45, 65, 400, 650, 1000, false, true,
            -50, 300, 200, 1000, 300, 2100, 1100, 1200, 400, 1200, 150};
  }

  constexpr bool valid() const {
    return urgentMm > 0 && urgentMm < nearMm && nearMm < farMm && farMm <= maxRangeMm &&
           urgentIntervalMs > urgentPulseMs && nearestIntervalMs > pulseMs &&
           farthestIntervalMs >= nearestIntervalMs && floorClearMm < overheadMm &&
           staleMs > 0 && stableDps < fastDps;
  }
};

struct ObstacleCue {
  ObstacleZone zone = ObstacleZone::Unknown;
  ObstacleSuppress suppressed = ObstacleSuppress::None;
  uint16_t filteredMm = 0;        // 0 when there is no filtered target
  uint16_t intervalMs = 0;        // current pulse period (0: no pulsing)
  bool pulse = false;             // start one pulse now
  uint16_t pulseMs = 0;
  uint16_t intensityPermille = 0;
  bool urgentEvent = false;       // entered the urgent zone (rate limited): preempt lower cues
  bool zoneChanged = false;
  bool headHeight = false;        // the target is at head/chest height
  bool urgentByTtc = false;       // urgent because of time to contact (not the hard floor)
  int16_t closingMmPerS = 0;      // closing speed of the filtered target (0: no estimate)
  uint16_t ttcMs = 0xFFFFu;       // time to contact (0xFFFF: none / not closing)
};

// Elevation of one IMU axis above the horizontal from an accelerometer sample (specific force:
// at rest it points up with 1 g). axis 0/1/2 = X/Y/Z, sign +1/-1 = which way the ToF looks.
inline float axisElevationDeg(float ax, float ay, float az, uint8_t axis, int8_t sign) {
  const float n = std::sqrt(ax * ax + ay * ay + az * az);
  if (!(n > 1e-3f)) return 0.0f;
  float c = (axis == 0 ? ax : axis == 1 ? ay : az) * float(sign < 0 ? -1 : 1) / n;
  if (c > 1.0f) c = 1.0f;
  if (c < -1.0f) c = -1.0f;
  return std::asin(c) * 57.2957795f;
}

// First-order low-pass on the accelerometer pitch (walking adds +-0.3 g of linear acceleration).
class TiltFilter {
 public:
  explicit TiltFilter(float tauMs = 250.0f) : tauMs_(tauMs) {}
  float update(float rawDeg, uint32_t dtMs) {
    if (!init_) {
      init_ = true;
      deg_ = rawDeg;
      return deg_;
    }
    const float a = float(dtMs) / (tauMs_ + float(dtMs));
    deg_ += (rawDeg - deg_) * a;
    return deg_;
  }
  float deg() const { return deg_; }
  void reset() { init_ = false; }

 private:
  float tauMs_;
  float deg_ = 0.0f;
  bool init_ = false;
};

class ObstacleRanger {
 public:
  static constexpr uint16_t kNoTarget = 0xFFFFu;
  static constexpr float kHalfFovDeg = 13.5f;   // VL53L1X: 27 deg full field of view

  // Closing-speed fit (not per profile).
  static constexpr uint8_t kTrackCap = 32;             // 1.6 s of 20 Hz samples
  static constexpr uint32_t kTrackWindowMs = 1600;     // > one stride (two steps, ~1.1 s)
  static constexpr uint32_t kTrackMinSpanMs = 400;     // fitted samples must span this long
  static constexpr uint8_t kTrackMinPoints = 5;
  static constexpr uint32_t kMinPairMs = 150;          // hypothesis lines from samples this far apart
  static constexpr uint32_t kTrackFreshMs = 600;       // a fit is used this long after its newest sample
  static constexpr float kTolMm = 50.0f;               // inlier band: 50 mm + 5 % (noise, slant range)
  static constexpr float kTolFrac = 0.05f;
  static constexpr float kMaxDriftDeg = 10.0f;         // mean-beam change allowed over the fit
  static constexpr float kMeanPitchTauMs = 1000.0f;    // mean beam direction: tilt averaged over ~1 stride
  static constexpr float kMinPitchDeg = -35.0f;        // fit samples: beam inside a forward window
  static constexpr float kMaxPitchDeg = 45.0f;
  static constexpr float kMaxClosingMmPerS = 3000.0f;  // walker 1.5 m/s + someone walking at them
  static constexpr float kMinClosingMmPerS = 300.0f;   // slower than this: no time-to-contact urgency
  static constexpr float kStillMmPerS = 150.0f;        // |v| below this over kStillSpanMs: not closing
  static constexpr uint32_t kStillSpanMs = 1000;
  static constexpr float kStillSupport = 0.8f;         // share of the fit's samples on the line
  static constexpr float kTtcRelease = 1.3f;           // leave TTC urgency at 1.3 x the horizon
  static constexpr float kTiltTauMs = 250.0f;          // TiltFilter time constant behind pose.pitchDeg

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
  // Diagnostics: what the last update() did with its sample, the median window's fill and which
  // slot (0 newest .. 2) the median picked (0xFF: none).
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

  // Distance zone for a filtered distance given the current zone (hysteresis on the edges already
  // held). Urgent here is the hard floor only; update() adds time-to-contact urgency.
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

  // Call every control tick (5..50 ms); pass the new ToF sample when there is one.
  ObstacleCue update(uint32_t nowMs, const ImuPose& pose, const TofSample* sample = nullptr) {
    ObstacleCue cue{};
    const ObstacleZone before = reported_;
    fate_ = SampleFate::NoSample;
    slot_ = 0xFFu;
    if (!enabled_) {
      cue.suppressed = ObstacleSuppress::Disabled;
      return report(cue, before);
    }
    if (pose.rateDps > beamDps_) beamDps_ = pose.rateDps;   // peak rate since the last sample
    // Mean beam direction: the stride's pitch oscillation averages out, an arm being lowered does not.
    if (!haveMean_) {
      haveMean_ = true;
      meanPitch_ = pose.pitchDeg;
    } else {
      const float dt = float(uint32_t(nowMs - lastTickMs_));
      meanPitch_ += (pose.pitchDeg - meanPitch_) * (dt / (kMeanPitchTauMs + dt));
      // Bound on the tilt filter's lag: its error e obeys de/dt = dtheta/dt - e/tau, so
      // dL/dt = |omega| - L/tau keeps L >= |e| (|omega| also holds yaw and roll: conservative).
      lagDeg_ = (lagDeg_ + pose.rateDps * dt * 0.001f) * (kTiltTauMs / (kTiltTauMs + dt));
    }
    lastTickMs_ = nowMs;

    // 1. Pose gates: a non-gait fast move or a forearm aimed at the floor flushes filter and fit.
    const bool fast = pose.rateDps > float(c_.fastDps);
    if (fast) {
      fastSeen_ = true;
      lastFastMs_ = nowMs;
    }
    const bool settling = fastSeen_ && uint32_t(nowMs - lastFastMs_) < c_.settleMs;
    const bool down = pose.pitchDeg < float(c_.floorPitchDeg);
    if (fast || settling || down) {
      flush();
      if (sample) {
        fate_ = SampleFate::Gated;
        beamDps_ = pose.rateDps;
      }
      cue.suppressed = (fast || settling) ? ObstacleSuppress::Swinging : ObstacleSuppress::PointingDown;
      return report(cue, before);
    }

    // 2. Sample -> usable value (target mm or kNoTarget) or dropped; stable-beam targets also
    //    feed the closing-speed fit.
    bool refit = false;
    if (sample) {
      const bool stable = beamDps_ <= float(c_.stableDps);
      beamDps_ = pose.rateDps;
      const TofReading r = classifyTof(sample->status);
      if (r == TofReading::Target && sample->mm > 0u) {
        if (sample->mm > c_.maxRangeMm) {
          push(kNoTarget, false, nowMs, SampleFate::Clear, true);
        } else {
          const float h = sensorHeightAt(c_, pose.pitchDeg);
          const float z = h + float(sample->mm) * std::sin(pose.pitchDeg * 0.0174532925f);
          const float zLow = h + float(sample->mm) * std::sin((pose.pitchDeg - kHalfFovDeg) * 0.0174532925f);
          if (zLow < float(c_.floorClearMm) || z > float(c_.overheadMm)) {
            push(kNoTarget, false, nowMs, SampleFate::Rejected, true);
          } else {
            // Could it be the floor if the beam points as low as the tilt lag allows?
            float pw = pose.pitchDeg - lagDeg_;
            if (pw < -90.0f) pw = -90.0f;
            const float zWorst = sensorHeightAt(c_, pw) +
                                 float(sample->mm) * std::sin((pw - kHalfFovDeg) * 0.0174532925f);
            push(sample->mm, z >= float(c_.headHeightMm), nowMs, SampleFate::Target, zWorst >= float(c_.floorClearMm));
            if (c_.ttcHorizonMs > 0 && stable && pose.pitchDeg >= kMinPitchDeg && pose.pitchDeg <= kMaxPitchDeg) {
              addTrackPoint(nowMs, sample->mm, meanPitch_);
              refit = true;
            }
          }
        }
      } else if (r == TofReading::NoTarget) {
        push(kNoTarget, false, nowMs, SampleFate::Clear, true);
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
    if (refit) fitTrack();
    if (n_ < 2u) return report(cue, before);

    // 4. Filter, distance zone, then time to contact on the filtered target.
    const uint16_t d = filtered();
    ObstacleZone z = zoneFor(c_, d, zone_);
    bool ttcUrgent = false, notClosing = false;
    if (trackOk_ && d != kNoTarget && uint32_t(nowMs - trackMs_) <= kTrackFreshMs) {
      const float vMmPerMs = trackV_;
      const float dNow = trackD_ - vMmPerMs * float(uint32_t(nowMs - trackMs_));
      // the median runs ~2 samples behind: allow 100 ms of travel on top of the noise band
      if (std::fabs(float(d) - dNow) <= tolMm(dNow) + std::fabs(vMmPerMs) * 100.0f) {
        const float v = vMmPerMs * 1000.0f;
        cue.closingMmPerS = int16_t(v > 32767.0f ? 32767.0f : v < -32767.0f ? -32767.0f : v);
        if (v >= kMinClosingMmPerS && dNow > 0.0f) {
          const float ttc = dNow / vMmPerMs;
          cue.ttcMs = uint16_t(ttc > 65534.0f ? 65534.0f : ttc);
          const float horizon = float(c_.ttcHorizonMs) * (zone_ == ObstacleZone::Urgent ? kTtcRelease : 1.0f);
          ttcUrgent = ttc <= horizon && d <= c_.farMm;
        } else if (std::fabs(v) <= kStillMmPerS && trackSpanMs_ >= kStillSpanMs &&
                   float(trackInliers_) >= kStillSupport * float(trackPoints_)) {
          notClosing = true;
        }
      }
    }
    // Hard floor: not when the line says "not closing", nor when the close return could be the
    // floor seen by a beam pointing lower than the lagging tilt estimate says (then Near at most,
    // and a Near return that could be the floor is Far).
    const bool hardFloor = z == ObstacleZone::Urgent && !notClosing && floorSafe_[slot_];
    if (z == ObstacleZone::Urgent && !hardFloor) z = ObstacleZone::Near;
    if (z == ObstacleZone::Near && !floorSafe_[slot_]) z = ObstacleZone::Far;
    if (ttcUrgent) z = ObstacleZone::Urgent;
    zone_ = z;
    cue.zone = zone_;
    cue.urgentByTtc = ttcUrgent && !hardFloor;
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
  struct TrackPoint {
    uint32_t t;
    uint16_t mm;
    int8_t pitchDeg;
  };

  static float tolMm(float mm) { return kTolMm + kTolFrac * (mm > 0.0f ? mm : 0.0f); }

  void flush() {
    n_ = 0;
    zone_ = ObstacleZone::Unknown;
    tpCount_ = 0;
    trackOk_ = false;
  }

  void push(uint16_t v, bool head, uint32_t nowMs, SampleFate fate, bool floorSafe) {
    buf_[2] = buf_[1];
    buf_[1] = buf_[0];
    buf_[0] = v;
    head_[2] = head_[1];
    head_[1] = head_[0];
    head_[0] = head;
    floorSafe_[2] = floorSafe_[1];
    floorSafe_[1] = floorSafe_[0];
    floorSafe_[0] = floorSafe;
    if (n_ < 3u) ++n_;
    haveUsable_ = true;
    lastUsableMs_ = nowMs;
    fate_ = fate;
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

  void addTrackPoint(uint32_t t, uint16_t mm, float pitchDeg) {
    const float p = pitchDeg > 90.0f ? 90.0f : pitchDeg < -90.0f ? -90.0f : pitchDeg;
    tp_[tpHead_] = TrackPoint{t, mm, int8_t(std::lround(p))};
    tpHead_ = uint8_t((tpHead_ + 1u) % kTrackCap);
    if (tpCount_ < kTrackCap) ++tpCount_;
  }
  const TrackPoint& trackPoint(uint8_t age) const {   // age 0 = newest
    return tp_[(tpHead_ + kTrackCap - 1u - age) % kTrackCap];
  }

  // Robust line through the stable-beam targets of the last kTrackWindowMs: hypotheses through one
  // of the three newest samples and an older one, scored by the samples inside the noise band;
  // least squares on the winner's inliers, checked for span, mean-beam drift and speed.
  void fitTrack() {
    trackOk_ = false;
    float tau[kTrackCap], mm[kTrackCap];
    int8_t pitch[kTrackCap];
    const uint32_t t0 = trackPoint(0).t;
    uint8_t m = 0;
    for (uint8_t i = 0; i < tpCount_; ++i) {
      const TrackPoint& p = trackPoint(i);
      const uint32_t age = uint32_t(t0 - p.t);
      if (age > kTrackWindowMs) break;
      tau[m] = float(age);
      mm[m] = float(p.mm);
      pitch[m] = p.pitchDeg;
      ++m;
    }
    if (m < kTrackMinPoints) return;
    const float vMax = kMaxClosingMmPerS / 1000.0f;
    uint8_t bestN = 0;
    float bestV = 0.0f, bestB = 0.0f, bestErr = 0.0f;
    for (uint8_t i = 0; i < 3u && i < m; ++i) {
      for (uint8_t j = uint8_t(i + 1u); j < m; ++j) {
        const float dt = tau[j] - tau[i];
        if (dt < float(kMinPairMs)) continue;
        const float v = (mm[j] - mm[i]) / dt;   // mm/ms, + = closing
        if (v > vMax || v < -vMax) continue;
        const float b = mm[i] - v * tau[i];      // range at the newest sample's time
        uint8_t n = 0;
        float err = 0.0f;
        for (uint8_t k = 0; k < m; ++k) {
          const float pred = b + v * tau[k];
          const float e = std::fabs(mm[k] - pred);
          if (e <= tolMm(pred)) {
            ++n;
            err += e;
          }
        }
        if (n > bestN || (n == bestN && err < bestErr)) {
          bestN = n;
          bestV = v;
          bestB = b;
          bestErr = err;
        }
      }
    }
    if (bestN < kTrackMinPoints) return;
    // least squares on the inliers, then the inliers of the refined line
    float v = bestV, b = bestB;
    for (int pass = 0; pass < 2; ++pass) {
      float s = 0, st = 0, sd = 0, stt = 0, std_ = 0;
      for (uint8_t k = 0; k < m; ++k) {
        const float pred = b + v * tau[k];
        if (std::fabs(mm[k] - pred) > tolMm(pred)) continue;
        s += 1.0f;
        st += tau[k];
        sd += mm[k];
        stt += tau[k] * tau[k];
        std_ += tau[k] * mm[k];
      }
      const float den = s * stt - st * st;
      if (s < float(kTrackMinPoints) || !(den > 1e-3f)) return;
      v = (s * std_ - st * sd) / den;
      b = (sd - v * st) / s;
    }
    if (v > vMax || v < -vMax) return;
    uint8_t n = 0;
    float span = 0.0f;
    int8_t pLo = 127, pHi = -128;
    for (uint8_t k = 0; k < m; ++k) {
      const float pred = b + v * tau[k];
      if (std::fabs(mm[k] - pred) > tolMm(pred)) continue;
      ++n;
      if (tau[k] > span) span = tau[k];
      if (pitch[k] < pLo) pLo = pitch[k];
      if (pitch[k] > pHi) pHi = pitch[k];
    }
    if (n < kTrackMinPoints || span < float(kTrackMinSpanMs) || float(pHi - pLo) > kMaxDriftDeg) return;
    trackOk_ = true;
    trackV_ = v;
    trackD_ = b;
    trackMs_ = t0;
    trackSpanMs_ = uint32_t(span);
    trackInliers_ = n;
    trackPoints_ = m;
  }

  ObstacleCue report(ObstacleCue& cue, ObstacleZone before) {
    cue.zone = cue.suppressed == ObstacleSuppress::None ? cue.zone : ObstacleZone::Unknown;
    reported_ = cue.zone;
    cue.zoneChanged = cue.zone != before;
    return cue;
  }

  ObstacleConfig c_;
  bool enabled_ = true;
  uint16_t buf_[3]{};
  bool head_[3]{};
  bool floorSafe_[3]{};
  uint8_t n_ = 0;
  uint8_t slot_ = 0xFFu;
  SampleFate fate_ = SampleFate::NoSample;
  bool haveUsable_ = false;
  uint32_t lastUsableMs_ = 0;
  float beamDps_ = 0.0f;
  bool haveMean_ = false;
  float meanPitch_ = 0.0f;
  float lagDeg_ = 0.0f;
  uint32_t lastTickMs_ = 0;
  bool fastSeen_ = false;
  uint32_t lastFastMs_ = 0;
  ObstacleZone zone_ = ObstacleZone::Unknown;
  ObstacleZone reported_ = ObstacleZone::Unknown;
  bool havePulse_ = false;
  uint32_t lastPulseMs_ = 0;
  bool haveUrgent_ = false;
  uint32_t lastUrgentMs_ = 0;
  TrackPoint tp_[kTrackCap]{};
  uint8_t tpHead_ = 0, tpCount_ = 0;
  bool trackOk_ = false;
  float trackV_ = 0.0f, trackD_ = 0.0f;   // mm/ms (+ closing), mm at trackMs_
  uint32_t trackMs_ = 0, trackSpanMs_ = 0;
  uint8_t trackInliers_ = 0, trackPoints_ = 0;
};

inline const char* obstacleZoneName(ObstacleZone z) {
  switch (z) {
    case ObstacleZone::Clear: return "clear";
    case ObstacleZone::Far: return "far";
    case ObstacleZone::Near: return "near";
    case ObstacleZone::Urgent: return "urgent";
    default: return "unknown";
  }
}

}  // namespace rehber::sensors
