#pragma once
#include <Arduino.h>
#include "../../haptics/TapticEffects.h"
// Voice PoC only (REHBER_POC_VOICE=1): a DRV2605L (I2C 0x5A on the shared bus) drives the wrist actuator
// instead of LEDC on GPIO12, which now carries the microphone's DATA line.
//
// Actuator, chosen at build time (REHBER_POC_HAPTIC_LRA):
//  0 (default) the v82/v85 3 V coin ERM, open loop. OD_CLAMP = 136 makes the RTP full scale 2.94 V
//    (DRV2605L) / 2.99 V (DRV2605), and the chip's supply compensation (on) holds that from a 3.5-4.2 V
//    cell, so the motor's 3 V is never exceeded on average - the same limit as ermDutyPermille(). ROM taps
//    use TS2200 library C (3 V class, 60-80 ms rise); their brake is a short reverse pulse inside the
//    same 3 V full scale (the usual open-loop ERM practice; the chip's H-bridge can reverse, a BC337 cannot).
//  1 an LRA (Vybronics VG0832012: 235 Hz, 1.8 Vrms; hardware/v10/research/poc-lra-taptic), closed loop:
//    auto-resonance tracking, automatic overdrive (clamped at 2.6 V peak, the peak of the part's 1.85 Vrms
//    limit) and active braking. Steady state is the rated 1.8 Vrms. This is what makes a tap crisp.
// Every register value comes from rehber::haptics::drv2605l::setupFor() (computed from the actuator's
// data sheet with the SLOS854D equations and host-tested in tests/media/taptic_direction_test.cpp).
//
// Two ways to vibrate:
//  - setDrive(permille): real-time playback (RTP), streamed by the runtime's ~10 ms level path (tactons,
//    haptic clock, direction code). The register is written only when the value changes.
//  - playTap(t): one ROM effect through the waveform sequencer (slot 0 = effect, slot 1 = 0, GO) in
//    internal-trigger mode. The chip shapes and times the transient; the loop only starts it.
// Mode rules (the runtime must respect them):
//  - setDrive(0) never cuts a tap that is still playing: it polls the GO bit (one I2C read per call while
//    a tap is active) and returns to RTP when the tap has ended (GO = 0), or after kTapTimeoutMs at the latest.
//  - setDrive(>0) while a tap plays cancels it (GO = 0) and returns to RTP: a tacton always wins.
//  - playTap() while a tap plays restarts with the new one; playTap() during an RTP drive > 0 cuts that
//    drive (so the runtime should not start a tap while a tacton is on: the tacton's next setDrive(>0)
//    would cut the tap again).
// Calibration (LRA build): the DRV2605L's auto-calibration (MODE 7) measures the actuator's back-EMF and
// losses once; it vibrates for ~1.0-1.2 s (AUTO_CAL_TIME = 3) and blocks the caller for that long.
// begin(stored) applies a stored result if it fits; otherwise it calibrates itself and keeps the result in
// cal() for the caller to persist (NVS). Auto-resonance does not need calibration, so a failed calibration
// leaves the LRA working with the chip's default level calibration (cal().ok == false: try again next boot).
// No ISR and no IRAM code: everything runs on the caller's task (the voice build has ~700 B of IRAM left).
#ifndef REHBER_POC_HAPTIC_LRA
#define REHBER_POC_HAPTIC_LRA 0
#endif

namespace poc_haptic {

struct Cal {
  uint8_t compensation = 0;  // A_CAL_COMP (0x18): resistive-loss compensation
  uint8_t backEmf = 0;       // A_CAL_BEMF (0x19): back-EMF normalisation
  uint8_t feedback = 0;      // FEEDBACK (0x1A): N_ERM_LRA, brake factor, loop gain, BEMF_GAIN (calibrated)
  bool ok = false;           // the calibration converged (DIAG_RESULT = 0)
};

// Safety cap only: never stay out of RTP longer than this after playTap(). The end of a tap is normally
// seen from the GO bit; the chosen ROM effects (clicks, ticks, a bump) are far shorter (not measured).
constexpr uint32_t kTapTimeoutMs = 1000;

bool begin(const Cal* stored = nullptr);  // false: no DRV2605L answered (the motor stays off)
void setDrive(uint16_t permille);
// Plays one ROM effect at the strength variant that covers levelPermille (AdaptiveTactonOutput::map of
// the authored level). false: no driver, not ok, Tap::None or level 0 (nothing played).
bool playTap(rehber::haptics::Tap t, uint16_t levelPermille = 1000);
bool ok();
// The actuator may be moving: an RTP drive > 0 was asked for, or a ROM tap has not been seen to end
// (setDrive polls GO while a tap plays, so this clears within one runtime step of the tap's end).
// Feeds the microphone's self-noise flag (poc_mic::setMotorActive); no I2C access.
bool active();
bool lra();                    // built for the LRA (closed loop)
bool calibrate(Cal* out);      // LRA build only (ERM open loop needs none: returns false); blocks ~1.2 s
bool applyCal(const Cal& c);   // false (nothing written) if !c.ok or it was made for the other actuator type
const Cal& cal();              // the calibration in use (from begin(), calibrate() or applyCal())

}  // namespace poc_haptic
