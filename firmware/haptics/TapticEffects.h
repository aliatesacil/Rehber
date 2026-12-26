#pragma once
#include <cstdint>
// Taptic-style transient haptic effects ("tık"), next to the level-based tactons (TactonHaptic.h).
//
// A tacton is a rhythm of drive levels the runtime streams every ~10 ms. A Tap is one short, shaped
// transient (overdrive kick + active brake) that the haptic driver renders itself, so its shape and
// timing do not depend on the 10 ms loop. On a DRV2605L each Tap maps to a ROM library effect; without
// one (v82: ERM on a BC337) the runtime falls back to a short drive pulse (fallbackPulse()).
//
// Shared interface: the enum below is used by HapticPointer.h, DirectionCode.h, PocRuntime.h and the
// sketch (PocHaptic). Append only.
//
// Everything here is pure and host-tested (tests/media/taptic_direction_test.cpp). Sources:
//  - TI DRV2605L datasheet SLOS854D (March 2018): register map §8.6, equations 4-9 (§8.5.2),
//    auto-calibration steps (§8.5.6), ERM library table (Table 1), effect list (§12.1.2).
//  - TI SLOA189 "DRV2605 Setup Guide" (July 2014): ERM open-loop clamp (eq. 3, 5.6 V / 255) and the
//    LRA example of its Table 6 (2 Vrms, 175 Hz -> RATED_VOLTAGE 0x53).
namespace rehber::haptics {

enum class Tap : uint8_t {
  None = 0,
  Tick,         // lightest crisp tick: dial detents (every clock-hour step while pointing)
  Click,        // firm crisp click: "on target", scan frame taken
  StrongClick,  // strongest single click: entering a near target
  DoubleClick,  // two clicks ~60 ms apart (ROM; the unbraked PWM fallback needs 150 ms): near target, repeated
  Bump,         // soft rounded bump: "nothing here" / gentle notice
};

// ---------------------------------------------------------------------------------------------
// DRV2605L ROM effects. The effect ids are the same in every library; LIBRARY_SEL (0x03) picks the
// actuator-tuned set: 1-5 and 7 = TS2200 ERM libraries A-E and F (tuned for open loop), 6 = LRA
// library (closed loop). Each Tap uses one effect family with strength variants (100 % / 80 % / 60 %
// ...) so a tap can follow the user's level (AdaptiveTactonOutput::map) without touching
// RATED_VOLTAGE, which would invalidate the auto-calibration.
struct EffectVariant {
  uint8_t percent;  // strength in the effect's name ("Sharp Tick 1 - 100%")
  uint8_t id;       // ROM effect id 1..123
};
struct EffectFamily {
  EffectVariant v[4];  // strongest first
  uint8_t n;
};

constexpr EffectFamily drv2605lFamily(Tap t, bool lra) {
  switch (t) {
    case Tap::Tick:  // 24-26 "Sharp Tick 1/2/3" (100/80/60 %): the shortest, lightest click shape
      return {{{100, 24}, {80, 25}, {60, 26}, {0, 0}}, 3};
    case Tap::Click:  // 21-23 "Medium Click 1/2/3" (100/80/60 %)
      return {{{100, 21}, {80, 22}, {60, 23}, {0, 0}}, 3};
    case Tap::StrongClick:  // 17-20 "Strong Click 1/2/3/4" (100/80/60/30 %)
      return {{{100, 17}, {80, 18}, {60, 19}, {30, 20}}, 4};
    case Tap::DoubleClick:
      // LRA (braked in a few cycles): 27-30 "Short Double Click Strong 1-4". A coin ERM needs
      // ~115 ms to stop on its own (45 ms braked); the short pair would merge, so ERMs use the wider
      // 10-11 "Double Click" (100/60 %).
      if (lra) return {{{100, 27}, {80, 28}, {60, 29}, {30, 30}}, 4};
      return {{{100, 10}, {60, 11}, {0, 0}, {0, 0}}, 2};
    case Tap::Bump:  // 7-9 "Soft Bump" (100/60/30 %): rounded, no sharp edge
      return {{{100, 7}, {60, 8}, {30, 9}, {0, 0}}, 3};
    default:
      return {{{0, 0}, {0, 0}, {0, 0}, {0, 0}}, 0};
  }
}

// Full-strength ROM effect id for a tap; 0 for Tap::None (an empty sequencer slot = "stop").
constexpr uint8_t drv2605lEffect(Tap t, bool lra) { return drv2605lFamily(t, lra).v[0].id; }

// The weakest variant that is still at least `levelPermille` (a tap is never weaker than asked);
// above the strongest variant: the strongest. 0 permille = suppressed (returns 0).
constexpr uint8_t drv2605lEffectAt(Tap t, bool lra, uint16_t levelPermille) {
  const EffectFamily f = drv2605lFamily(t, lra);
  if (f.n == 0 || levelPermille == 0) return 0;
  uint8_t id = f.v[0].id;
  for (uint8_t i = 0; i < f.n; ++i) {
    if (uint16_t(f.v[i].percent) * 10u >= levelPermille) id = f.v[i].id;
  }
  return id;
}

// TS2200 ERM library by the motor's rated voltage and rise time (SLOS854D Table 1):
//   A 1.3 V rated / 3 V overdrive, rise 40-60 ms     B 3 V / 3 V, rise 40-60 ms, brake 5-15 ms
//   C 3 V / 3 V, rise 60-80 ms, brake 10-20 ms        D 3 V / 3 V, rise 100-140 ms, brake 15-25 ms
//   E 3 V / 3 V, rise > 140 ms, brake > 30 ms         F 4.5 V / 5 V, rise 35-45 ms, brake 10-20 ms
// Rise times between two rows go to the nearer row (80-100 ms: split at 90 ms).
constexpr uint8_t drv2605lErmLibrary(uint16_t ratedMv, uint16_t riseMs) {
  if (ratedMv < 2000u) return 1;  // A
  if (ratedMv >= 4000u) return 7; // F
  if (riseMs <= 60u) return 2;    // B
  if (riseMs <= 90u) return 3;    // C
  if (riseMs <= 140u) return 4;   // D
  return 5;                       // E
}

// The PoC's 3 V Ø10 x 2.7 mm coin ERM was not measured. Its class (Precision Microdrives 310-103,
// same size and voltage) is specified at 87 ms typical rise time, 115 ms stop time and 45 ms active
// (reverse-polarity) brake time -> library C. Measure the real motor and update.
constexpr uint16_t kPocErmRatedMv = 3000;
constexpr uint16_t kPocErmRiseMs = 87;

constexpr uint8_t drv2605lLibrary(bool lra, uint16_t ermRatedMv = kPocErmRatedMv, uint16_t ermRiseMs = kPocErmRiseMs) {
  return lra ? uint8_t(6) : drv2605lErmLibrary(ermRatedMv, ermRiseMs);
}

// ---------------------------------------------------------------------------------------------
// Fallback for a driver without ROM effects (v82: coin ERM on a BC337, PWM, no brake): the runtime
// plays the tap as `count` drive pulses through its normal 10 ms level path (AdaptiveTactonOutput ->
// ermDutyPermille). Without a brake a coin ERM keeps turning ~100 ms after the drive stops, so the
// fallback is never crisp; it only keeps the meaning (light / firm / strong / double / soft).
//  - A coin ERM needs ~77 % of its rated voltage just to start (310-103: 2.3 V max start voltage
//    at 3 V), so the clicks use full drive and differ in length, not level.
//  - Every pulse is <= 100 ms (the tacton "short"), so a tap is never felt as a long pulse.
//  - The two pulses of DoubleClick are 90 ms apart (the vocabulary's fast gap): an unbraked coin
//    ERM must coast down between them.
struct TapPulse {
  uint16_t onMs;
  uint16_t gapMs;
  uint16_t intensityPermille;
  uint8_t count;
};

constexpr TapPulse fallbackPulse(Tap t) {
  switch (t) {
    case Tap::Tick: return {20, 0, 1000, 1};
    case Tap::Click: return {30, 0, 1000, 1};
    case Tap::StrongClick: return {50, 0, 1000, 1};
    case Tap::DoubleClick: return {30, 90, 1000, 2};
    case Tap::Bump: return {80, 0, 700, 1};
    default: return {0, 0, 0, 0};
  }
}

constexpr uint32_t fallbackDurationMs(Tap t) {
  const TapPulse p = fallbackPulse(t);
  return p.count == 0 ? 0u : uint32_t(p.count) * p.onMs + uint32_t(p.count - 1u) * p.gapMs;
}

// ---------------------------------------------------------------------------------------------
// DRV2605L register values derived from the actuator's data sheet (SLOS854D §8.5 / §8.6), so the
// values PocHaptic writes are computed and tested, not typed in.
namespace drv2605l {

// Registers (SLOS854D §8.6, Table 4)
constexpr uint8_t kRegStatus = 0x00, kRegMode = 0x01, kRegRtp = 0x02, kRegLibrary = 0x03, kRegWaveSeq1 = 0x04,
                  kRegWaveSeq2 = 0x05, kRegGo = 0x0C, kRegRatedVoltage = 0x16, kRegOdClamp = 0x17,
                  kRegAutoCalComp = 0x18, kRegAutoCalBemf = 0x19, kRegFeedback = 0x1A, kRegControl1 = 0x1B,
                  kRegControl2 = 0x1C, kRegControl3 = 0x1D, kRegControl4 = 0x1E, kRegLraPeriod = 0x22;
// MODE register: DEV_RESET bit 7, STANDBY bit 6, MODE[2:0]
constexpr uint8_t kModeDevReset = 0x80, kModeStandby = 0x40, kModeInternalTrigger = 0, kModeRtp = 5,
                  kModeAutoCalibration = 7;
constexpr uint8_t kStatusDiagResult = 0x08;  // STATUS bit 3, clears on read
constexpr uint8_t kFeedbackLra = 0x80;       // FEEDBACK bit 7 N_ERM_LRA
constexpr uint8_t kIdDrv2605 = 3, kIdDrv2605L = 7;  // STATUS[7:5]

// Control2 SAMPLE_TIME[1:0]: 150 / 200 / 250 / 300 us (default 3 = 300 us)
constexpr uint16_t sampleTimeUs(uint8_t code) { return uint16_t(150u + 50u * (code & 3u)); }

constexpr uint32_t isqrt(uint64_t v) {
  uint64_t lo = 0, hi = 4294967295ull;
  while (lo < hi) {
    const uint64_t mid = (lo + hi + 1u) / 2u;
    if (mid * mid <= v) lo = mid;
    else hi = mid - 1u;
  }
  return uint32_t(lo);
}

// Eq. 5, LRA closed loop: V_rms = 20.58 mV x RATED_VOLTAGE / sqrt(1 - (4 t_SAMPLE + 300 us) f_LRA).
// Inverted and rounded down so the steady-state drive never exceeds the actuator's rated Vrms.
// Integer form: k = 1e6 - (4 t_SAMPLE[us] + 300) f [ppm]; RATED = Vrms[mV] sqrt(k 1e6) / 20 580 000.
constexpr uint8_t ratedVoltageLra(uint16_t vrmsMv, uint16_t fLraHz, uint8_t sampleTimeCode = 3) {
  const uint64_t hiz = (4u * uint64_t(sampleTimeUs(sampleTimeCode)) + 300u) * fLraHz;  // ppm of each period
  if (hiz >= 1000000u) return 0;
  const uint64_t root = isqrt((1000000u - hiz) * 1000000u);   // sqrt(1 - ...) x 1e6
  const uint64_t code = uint64_t(vrmsMv) * root / 20580000u;
  return uint8_t(code > 255u ? 255u : code);
}
// The steady-state Vrms a RATED_VOLTAGE code gives (Eq. 5 forward), in mV, for tests and logs.
constexpr uint32_t lraVrmsMv(uint8_t rated, uint16_t fLraHz, uint8_t sampleTimeCode = 3) {
  const uint64_t hiz = (4u * uint64_t(sampleTimeUs(sampleTimeCode)) + 300u) * fLraHz;
  if (hiz >= 1000000u) return 0;
  const uint64_t root = isqrt((1000000u - hiz) * 1000000u);
  return uint32_t(uint64_t(rated) * 20580000u / root);
}

// Eq. 9, LRA overdrive clamp (peak): V = 21.22 mV x OD_CLAMP; rounded down.
constexpr uint8_t odClampLra(uint16_t vpeakMv) {
  const uint32_t code = uint32_t(vpeakMv) * 100u / 2122u;
  return uint8_t(code > 255u ? 255u : code);
}

// ERM open loop: OD_CLAMP is the full-scale (100 %) output. DRV2605L eq. 6: 21.59 mV per step;
// DRV2605 (STATUS id 3, also accepted by PocHaptic) SLOA189 eq. 3: 5.6 V / 255 = 21.96 mV. The larger
// step is used so neither chip exceeds vmaxMv (3000 mV -> 136: 2.94 V on a DRV2605L, 2.99 V on a DRV2605).
constexpr uint8_t odClampErmOpenLoop(uint16_t vmaxMv) {
  const uint32_t code = uint32_t(vmaxMv) * 255u / 5600u;
  return uint8_t(code > 255u ? 255u : code);
}

// Eq. 4, ERM closed loop average: V = 21.18 mV x RATED_VOLTAGE (DRV2605L; the DRV2605's step is
// smaller, 5.36 V / 255, so the same code stays below vavgMv there too). Ignored in open loop.
constexpr uint8_t ratedVoltageErmClosedLoop(uint16_t vavgMv) {
  const uint32_t code = uint32_t(vavgMv) * 100u / 2118u;
  return uint8_t(code > 255u ? 255u : code);
}

// Control1 DRIVE_TIME[4:0]. LRA: initial guess of half the resonance period,
// t = 0.5 ms + 0.1 ms x code (200 Hz -> 2.5 ms -> 20). Rounded to the nearest code, 0..31.
constexpr uint8_t driveTimeLra(uint16_t fLraHz) {
  if (fLraHz == 0) return 31;
  const int32_t halfUs = int32_t((500000u + fLraHz / 2u) / fLraHz);
  const int32_t code = (halfUs - 500 + 50) / 100;
  return uint8_t(code < 0 ? 0 : code > 31 ? 31 : code);
}
constexpr uint16_t driveTimeLraUs(uint8_t code) { return uint16_t(500u + 100u * (code & 31u)); }
// ERM: back-EMF sampling period, t = 1 ms + 0.2 ms x code (default 19 = 4.8 ms).
constexpr uint8_t driveTimeErm(uint16_t us) {
  const int32_t code = (int32_t(us) - 1000 + 100) / 200;
  return uint8_t(code < 0 ? 0 : code > 31 ? 31 : code);
}

// LRA_PERIOD (0x22) and OL_LRA_PERIOD (0x20): period = code x 98.46 us.
constexpr uint32_t lraPeriodUs(uint8_t code) { return (uint32_t(code) * 9846u + 50u) / 100u; }
constexpr uint16_t lraHzFromPeriod(uint8_t code) {
  return code == 0 ? 0 : uint16_t((100000000u + uint32_t(code) * 4923u) / (uint32_t(code) * 9846u));
}

// Register builders (field layout SLOS854D §8.6.20-8.6.24)
constexpr uint8_t feedback(bool lra, uint8_t brakeFactor, uint8_t loopGain, uint8_t bemfGain) {
  return uint8_t((lra ? 0x80u : 0u) | ((brakeFactor & 7u) << 4) | ((loopGain & 3u) << 2) | (bemfGain & 3u));
}
constexpr uint8_t control1(bool startupBoost, uint8_t driveTime) {
  return uint8_t((startupBoost ? 0x80u : 0u) | (driveTime & 31u));
}
constexpr uint8_t control2(bool bidirInput, bool brakeStabilizer, uint8_t sampleTime, uint8_t blanking, uint8_t idiss) {
  return uint8_t((bidirInput ? 0x80u : 0u) | (brakeStabilizer ? 0x40u : 0u) | ((sampleTime & 3u) << 4) |
                 ((blanking & 3u) << 2) | (idiss & 3u));
}
constexpr uint8_t control3(uint8_t ngThresh, bool ermOpenLoop, bool supplyCompDis, bool rtpUnsigned, bool lraDriveTwice,
                           bool analogInput, bool lraOpenLoop) {
  return uint8_t(((ngThresh & 3u) << 6) | (ermOpenLoop ? 0x20u : 0u) | (supplyCompDis ? 0x10u : 0u) |
                 (rtpUnsigned ? 0x08u : 0u) | (lraDriveTwice ? 0x04u : 0u) | (analogInput ? 0x02u : 0u) |
                 (lraOpenLoop ? 0x01u : 0u));
}
constexpr uint8_t control4(uint8_t zcDetTime, uint8_t autoCalTime) {
  return uint8_t(((zcDetTime & 3u) << 6) | ((autoCalTime & 3u) << 4));
}

// RTP_INPUT, signed format (DATA_FORMAT_RTP = 0): 0x00 = no drive, 0x7F = full scale. With
// BIDIR_INPUT = 1 the same code means "no drive .. full" in open and closed loop alike.
constexpr uint8_t rtpFromPermille(uint16_t permille) {
  const uint32_t p = permille > 1000u ? 1000u : permille;
  return uint8_t((p * 127u + 500u) / 1000u);
}

// Actuators and the full register set for each. One place to change when the parts change.
struct LraSpec {
  uint16_t ratedVrmsMv;
  uint16_t maxPeakMv;     // overdrive clamp (peak)
  uint16_t resonanceHz;
};
struct ErmSpec {
  uint16_t ratedMv;       // never exceeded on average (open-loop full scale)
  uint16_t riseMs;        // library choice
};
struct Setup {
  uint8_t ratedVoltage, odClamp, feedback, control1, control2, control3, control4, library;
};

// Vybronics VG0832012 (hardware/v10/research/poc-lra-taptic): 1.8 Vrms rated, 0.1-1.85 Vrms
// operating, 235 Hz. Overdrive clamp 2.6 V peak = the peak of its 1.85 Vrms sine limit, below TI's
// own example ratio (2 Vrms LRA, 3 V peak clamp; SLOA189 Table 6).
constexpr LraSpec kPocLra = {1800, 2600, 235};
constexpr ErmSpec kPocErm = {kPocErmRatedMv, kPocErmRiseMs};

// LRA, closed loop with auto-resonance: the auto-calibration inputs of SLOS854D §8.5.6 step 3
// (FB_BRAKE_FACTOR 2, LOOP_GAIN 2, AUTO_CAL_TIME 3 = 1.0-1.2 s, SAMPLE_TIME 3, BLANKING 1, IDISS 1,
// ZC_DET 0), STARTUP_BOOST on, bidirectional input (closed loop: 0x00..0x7F = off..full), signed RTP.
constexpr Setup setupFor(const LraSpec& a) {
  return {ratedVoltageLra(a.ratedVrmsMv, a.resonanceHz, 3), odClampLra(a.maxPeakMv), feedback(true, 2, 2, 2),
          control1(true, driveTimeLra(a.resonanceHz)), control2(true, true, 3, 1, 1),
          control3(2, false, false, false, false, false, false), control4(0, 3), 6};
}
// ERM, open loop (the TS2200 libraries are tuned for it; SLOA189 §1.4.1): OD_CLAMP is the full
// scale, supply compensation on (output independent of the 3.5-4.2 V cell), signed RTP. The
// closed-loop fields keep the chip's defaults (unused in open loop).
constexpr Setup setupFor(const ErmSpec& a) {
  return {ratedVoltageErmClosedLoop(a.ratedMv), odClampErmOpenLoop(a.ratedMv), feedback(false, 3, 1, 2),
          control1(true, driveTimeErm(4800)), control2(true, true, 3, 1, 1),
          control3(2, true, false, false, false, false, false), control4(0, 3), drv2605lLibrary(false, a.ratedMv, a.riseMs)};
}

// A stored auto-calibration result belongs to the actuator type it was made with.
constexpr bool calibrationFits(uint8_t feedbackReg, bool lra) { return ((feedbackReg & kFeedbackLra) != 0) == lra; }

}  // namespace drv2605l
}  // namespace rehber::haptics
