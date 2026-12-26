#pragma once
#include <Arduino.h>
#include "../../sensors/SoundAlertDetector.h"
// Voice PoC only (REHBER_POC_VOICE=1, docs/architecture/TELEFONSUZ_AJAN.md section 2): push-to-talk recording
// from a PDM MEMS microphone (CLK GPIO13, DATA GPIO12) with the ESP-IDF 5 PDM RX driver.
//
// On the classic ESP32 only I2S0 can receive PDM, and the OV2640 (esp32-camera) runs on I2S0 too. So a
// recording owns I2S0: the caller pauses the camera first (poc_cam::pauseForMic) and has it re-initialised
// afterwards. After the PDM channel is deleted, stop() puts I2S0 back to its reset state (see PocMic.cpp).
//
// Samples: 16 kHz, 16-bit, mono (the mic's L/R select pin to GND). The reader task conditions them (a 120 Hz
// high-pass, a fixed gain and a peak limiter with REHBER_POC_SPEECH_FRONTEND=1; a 13 Hz DC filter, the gain and
// an int16 clip with 0); at most 15 s (480 000 bytes) go into a PSRAM buffer. While the speaker is
// still sounding at the start of a recording (the "listening" tone) those samples are left out.
//
// Sound watch ("alarm dinle", TELEFONSUZ_AJAN.md section 1) with sound recognition (docs/architecture/
// SES_TANIMA.md, firmware/sensors/SoundRecognizer.h): the PDM channel stays open between reads; nothing is
// stored or sent. Two tasks on core 1:
//  - reader (priority 4): every 20 ms frame -> SoundFrontEnd (rule detectors + one log-mel hop + mel ring);
//    rule hits go to the sound task through a small queue, and every 0.5 s a 1 s window goes into a
//    one-slot mailbox (dropped and counted when the sound task is still busy).
//  - sound task (priority 1, the Arduino loop's): the only owner of SoundRecognizer. Rule hits ->
//    onRuleAlert; a waiting window -> SoundClassifier (~50-110 ms estimated, not measured; the serial
//    log's "snd:" line shows it) -> onModelWindow. A window in which nothing rose above the room's own noise
//    (SoundActivityGate.h) is not classified; it counts as "nothing heard".
//    Final alerts go to the queue pollAlert() drains on the loop task.
// Buffers come from the heap once, in begin(): front end (~19 KB) and mailbox (~8 KB) and the classifier
// scratch (~62 KB) in PSRAM. Without PSRAM the front end falls back to internal RAM and only the rule
// detectors run (logged). Self-noise: windows that overlap the speaker or the vibration motor (+300 ms)
// are not classified, and the rule detectors mute themselves (setMotorActive below).
// A push-to-talk question taps the same open channel. A camera job needs I2S0: suspendForCamera() closes
// the channel, and the caller starts the watch again when the camera is idle. Every stop / restart resets
// the front end and drops a window still waiting (a classification still running is discarded), so no
// window from before a stop is ever classified late or reported.
// Without REHBER_POC_VOICE every call is a stub that reports "no microphone".
namespace poc_mic {

constexpr uint32_t kRate = 16000;
constexpr size_t kMaxBytes = 15u * kRate * 2u;   // 480 000
constexpr size_t kMinBytes = kRate * 2u * 3u / 10u;   // 9 600: the server takes 0.3-15 s

// Boot probe, before the camera starts: PDM channel up, ~100 ms of samples that are not all identical.
// False = no microphone (or the build has none).
bool begin();
bool present();
// Starts recording (I2S0 must be free: camera paused). False = could not start; nothing to undo.
// afterWake: right after pollWake(): the recording begins with the last 1.6 s, the name included.
bool start(bool afterWake = false);
uint8_t wakeLevels(uint16_t* out, uint8_t max);   // 20 ms levels of the last moments before the wake, oldest first
// Stops, deletes the PDM channel and resets I2S0. Returns the PCM buffer (heap_caps, PSRAM; the caller
// owns it and frees it with heap_caps_free) or nullptr; len = bytes recorded, made up to kMinBytes with
// silence (the first 50 ms are dropped while the mic wakes, so a 300 ms press would fall just short).
uint8_t* stop(size_t& len);
bool recording();   // the PDM channel is open (I2S0 is the microphone's)
bool capturing();   // a push-to-talk recording is running
// Mean absolute sample of the running recording's last 20 ms (sensors/SpeechEnd.h); false = nothing new. Loop task.
bool level(uint16_t& meanAbs);

// Sound watch. watchStart: I2S0 must be free (camera paused) unless the channel is already open.
bool canWatch();           // mic present and the recognition buffers / task exist (begin())
bool watchStart();
void watchStop();          // closes the channel unless a recording still uses it
void suspendForCamera();   // close the channel for a camera job (never during a recording)
bool watching();           // listening for alarms right now
bool pollAlert(rehber::sensors::SoundAlert& out);   // loop task
bool pollWake();   // "Rehber" was heard since the last call (REHBER_POC_WAKE_WORD=1). Loop task
// Which sounds may be raised (bit = SoundAlert value - 1, agent::soundBit). The runtime owns the mask and
// filters again; here it lets the recognizer skip disabled sounds and the sound task skip the classifier
// when no model sound is on. Any task.
void setSoundMask(uint16_t mask);
// The vibration motor runs (RTP drive > 0 or a ROM tap playing): it reaches the microphone like the
// speaker does. Loop task, after every motor / tap change.
void setMotorActive(bool on);

// Counters for the serial log (written by the mic tasks; a snapshot may mix two moments).
struct SoundStats {
  uint32_t windows = 0;      // windows the sound task took from the mailbox
  uint32_t classified = 0;   // ... of them run through the classifier
  uint32_t skipped = 0;      // ... not classified: no model sound in the mask
  uint32_t quiet = 0;        // ... not classified: nothing above the room's background (SoundActivityGate)
  uint32_t dropped = 0;      // windows the reader could not post (the sound task was still busy)
  uint32_t lastUs = 0;       // classifier wall time per window (includes preemption by other tasks)
  uint32_t maxUs = 0;
  uint32_t wakeMaxUs = 0;    // "Rehber" network: the dearest 20 ms frame so far (REHBER_POC_WAKE_WORD)
  bool model = false;        // classifier scratch allocated (PSRAM): false = rule detectors only
  bool frontEndPsram = false;
};
SoundStats soundStats();

}  // namespace poc_mic
