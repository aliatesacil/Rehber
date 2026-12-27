#pragma once
#include <Arduino.h>
#include "../../poc/PocRuntime.h"
#include "PocNet.h"
// PoC camera and network task (core 0). The documented PoC path (v68/v72: "the device only takes the
// photo and sends it; the phone/cloud reads it"): OV2640 / OV3660 JPEG on the AI-Thinker pins -> WiFi -> HTTPS to
// the REHBER server (PocNet.cpp). Since the phone-free contract (docs/architecture/TELEFONSUZ_AJAN.md) the
// same task also carries the agent's question (PCM -> /v1/agent), the agent's camera turn
// (UploadTarget::Look -> /v1/agent/look), the SOS (/v1/sos) and the floor scan for broken glass (scan frames into
// PSRAM slots -> /v1/glass, docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md) and the live look's frames (SVGA -> /v1/agent/live,
// TELEFONSUZ_AJAN.md section 4.10). Jobs run one at a time; an SOS goes before any queued job. Results come back through poll() on the loop task, which forwards them to PocRuntime.
//
// Voice PoC: the microphone needs I2S0, which the camera uses. pauseForMic() takes the camera down;
// requestAgent() / resumeAfterMic() give I2S0 back and the camera is initialised again on this task
// (after the agent upload, while the reply plays), so a following "look" or read works.
namespace poc_cam {

enum class ResultKind : uint8_t { Preview = 0, CaptureDone, Answer, AgentReply, Sos, ScanFrame, Glass, Ping, LiveFrame, Live, Update, Route };
struct Result {
  ResultKind kind;
  uint8_t luma;                          // Preview
  bool ok;                               // CaptureDone, ScanFrame, LiveFrame, Update
  rehber::poc::ReadResult answer;        // Answer, AgentReply, Glass, Live
  uint8_t* mp3;                          // Answer, AgentReply, Glass, Live: heap_caps, ownership passes to the receiver
  size_t mp3Len;                         //   (AgentReply, Glass, Live: nullptr = the reply had no speech)
  rehber::poc::agent::SosResult sos;     // Sos
  uint8_t sosRequest;                    // Sos: the number of the request this answers
  rehber::poc::agent::GlassStatus glass; // Glass: X-Glass-Status (Ok only)
  rehber::poc::link::Ping ping;          // Ping: what POST /v1/ping found (LinkCheck.h)
  rehber::poc::agent::LiveStatus live;   // Live (Ok only): X-Live-Status
  bool urgent;                           // Live: X-Live-Urgent: 1
  bool asksHelp;                         // AgentReply: "Acil yardım mı istiyorsun?"
  uint16_t nextMs;                       // Live: X-Live-Next-Ms (0 = absent)
  rehber::poc::agent::NavStatus nav;     // Route (Ok only): X-Nav-Status
  uint8_t* route;                        // Route: the checked packet (heap_caps, ownership as for mp3) or nullptr
  size_t routeLen;
  union {
    char actions[poc_net::kActionsCap];  // AgentReply, Answer (a look), Live: raw X-Agent-Actions
    char targets[poc_net::kActionsCap];  // Glass: raw X-Glass-Targets
  };
  uint32_t gen;                          // cancel() generation of the job that produced it
};

using Meta = poc_net::Meta;

// SOS body fields taken on the loop task (name and contacts come from the stored settings).
struct SosInfo {
  rehber::poc::agent::SosKind kind;
  uint16_t batteryMv;
  bool usb;
  bool locValid;
  int32_t latE7, lonE7;
  uint16_t accM, ageS;
  bool follow;   // a position found after the alert, not a new alert
  uint8_t request;   // PocRuntime::sosRequest(), given back with the answer
  uint32_t id;       // PocRuntime::sosId(): the same for every try of one alarm
};

// Camera init (AI-Thinker pins) and the job task. camera = false (setup / phone mode, RehberPoc.ino): only the task, for
// the network jobs (ping, agent text, SOS); camera jobs then fail like a camera fault.
bool begin(bool camera = true);
void requestPreview();
void requestCapture(rehber::poc::UploadTarget target, const Meta& m, bool lowLight = false, bool light = false);
// Loop task, every IMU sample once the gyro offset is known: how fast the wrist turns (deg/s, offset removed). A read
// frame waits for a still moment, at most REHBER_POC_STILL_WAIT_MS (ShutterGate.h). Without samples it never waits.
void noteMotion(float rateDps);
// Loop task: the camera off so I2S0 is free for the microphone. Waits at most waitMs for a frame grab or a
// camera re-init on the task to finish; false = busy (nothing changed).
bool pauseForMic(uint32_t waitMs);
// Takes ownership of the PCM buffer (heap_caps): upload, reply via poll(), then the camera comes back
// (unless micKeeps: the sound watch still holds I2S0, and the camera returns with the next camera job).
// False: the job queue was full (the buffer is freed and the camera comes back; no reply will follow).
bool requestAgent(uint8_t* pcm, size_t len, const Meta& m, bool micKeeps = false);
bool idle();                        // no queued and no running job (the sound watch may take I2S0)
bool busy();                        // a job is queued or running (a cell load: PocRuntime / CellGauge.h); not the SOS
void resumeAfterMic();              // the recording was dropped: only the camera comes back
// SOS survival mode and a warm case (PocRuntime::survival(), cameraOff()): the camera off (it streams UXGA frames into PSRAM
// all the time while on) until unpark(). A new read, scan or live frame wakes it; the runtime asks for none it refuses. park()
// waits at most waitMs for a frame grab; false = busy, try again. The microphone rules are independent of it.
// standby (module watch): only the sensor sleeps, a picture is soon possible again. Everywhere else the driver goes down.
bool park(uint32_t waitMs, bool standby = false);
void unpark();
bool parked();
bool off();                         // parked and the driver down: the chip may sleep
// No microphone: the agent menu's question (text) -> /v1/agent; the reply comes back like requestAgent's.
bool requestAgentText(const char* text, const Meta& m);
void requestSos(const SosInfo& s, const Meta& m);
// Link check after a phone setup: POST /v1/ping -> Result Ping. Never cancelled by STOP (like the SOS): the
// wearer may press keys while the check runs. False: the job queue was full (no result follows).
bool requestPing(const Meta& m);
// Wireless update (PocUpdate.h) -> Result Update; cancel() ends it.
bool requestUpdate(const Meta& m);
// Walking route (YOL_TARIFI.md) -> Result Route; cancel() ends it. False: the job queue was full (no result follows).
bool requestRoute(int32_t latE7, int32_t lonE7, uint16_t accM, bool again, const Meta& m);
// Floor scan. One SVGA JPEG into scan slot `index` (0..2; 0 starts a new set) -> Result ScanFrame; the same camera
// rules as requestCapture (the caller frees I2S0 first). A frame over kMaxScanJpeg, or one that would take the set
// past poc_net::kGlassMaxBody, is reported as failed. False: the job queue was full (no result follows).
constexpr uint8_t kScanSlots = poc_net::kGlassFrames;
constexpr size_t kMaxScanJpeg = poc_net::kGlassMaxBody / kScanSlots;   // 204 800: three always fit
bool requestScanFrame(uint8_t index);
// Slots 0..frames-1 -> POST /v1/glass -> Result Glass; the slots are freed (zeroed) after the upload either way.
// pose / camera are copied. False: queue full or no memory (no result follows; the slots stay until discardScan()).
bool requestGlass(uint8_t frames, const char* pose, const char* camera, const Meta& m);
// Cancels a queued or running scan frame / upload (a cancel()) and frees the stored frames on the task.
void discardScan();
// Live look (TELEFONSUZ_AJAN.md section 4.10): one SVGA JPEG (the scan's size, <= agent::kLiveMaxJpeg) -> Result LiveFrame,
// then POST /v1/agent/live -> Result Live. Same camera rules as requestCapture; cancel() drops it. The sensor stays at
// SVGA between frames (the next read switches back). False: the job queue was full (no result follows).
bool requestLive(const Meta& m);
void cancel();                      // drops queued and running preview / capture / upload / agent jobs (not SOS)
// Results of jobs cancelled since (cancel()) are dropped here, buffers freed: a late reply to a question
// the user stopped can never be taken as the reply to the next one. SOS results always pass.
bool poll(Result& out);

}  // namespace poc_cam
