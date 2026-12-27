#pragma once
#include <Arduino.h>
#include "../../poc/PocRuntime.h"
// HTTPS exchanges with the REHBER server (docs/architecture/TELEFONSUZ_AJAN.md section 4). Called only from
// the camera/network task (PocCamera.cpp), one at a time. Every request: stored base URL + "/v1/...",
// Bearer token, root CA check (never setInsecure), a random 32-hex X-Request-Id that the reply must echo,
// and the device headers PocRuntime gave on the loop task when the job was queued (Meta).
namespace poc_net {

constexpr size_t kStateCap = rehber::poc::agent::kStateCap;   // X-Device-State: at most 320 characters
constexpr size_t kActionsCap = 202;   // X-Agent-Actions: 200 + 1, so an over-long header stays over-long
constexpr size_t kTurnLen = 32;       // X-Agent-Turn: 32 hex

struct Meta {
  char profile[12];        // X-Profile (system::profileApiCode)
  uint16_t rateWpm;        // X-Speech-Rate
  bool cloud;              // X-Cloud-Consent
  char state[kStateCap];   // X-Device-State
};

using CancelFn = bool (*)();
// The watch has just ended its rest and Wi-Fi is on its way: a request made in the next `forMs` waits for it.
void expectLink(uint32_t forMs);

// JPEG -> /v1/read, or /v1/agent/look when `turn` is a stored agent turn. Ok: `mp3` (heap_caps, the caller
// owns it) holds the spoken answer (X-Audio-Format: mp3_16000_mono). `actions` (kActionsCap bytes, may be null)
// gets the reply's raw X-Agent-Actions, empty when it has none (a look reply may carry "dir=N").
rehber::poc::ReadResult postImage(const uint8_t* jpeg, size_t len, const char* turn, const Meta& m, CancelFn cancelled,
                                  uint8_t*& mp3, size_t& mp3Len, char* actions = nullptr);

struct AgentReply {
  uint8_t* mp3 = nullptr;          // nullptr: the reply had no speech (Content-Length: 0)
  size_t mp3Len = 0;
  char actions[kActionsCap] = {};  // raw X-Agent-Actions (PocRuntime parses it)
  char turn[kTurnLen + 1] = {};    // X-Agent-Turn when it is 32 hex, else empty
  bool asksHelp = false;           // X-Agent-Intent: confirm_sos, the answer decides about an SOS
};
// 16 kHz mono 16-bit PCM -> /v1/agent. HTTP 503 (no speech recogniser) -> ReadResult::Unavailable.
rehber::poc::ReadResult postAgent(const uint8_t* pcm, size_t len, const Meta& m, CancelFn cancelled, AgentReply& out);

// No microphone: the agent menu's question as X-Agent-Text (percent-encoded UTF-8), empty body -> /v1/agent.
// The server treats it exactly like a transcript; the reply is handled as for postAgent.
constexpr size_t kAgentTextMax = 96;   // bytes of UTF-8 (the menu's longest is well under this)
rehber::poc::ReadResult postAgentText(const char* text, const Meta& m, CancelFn cancelled, AgentReply& out);

// Floor scan (docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md section 4.2): 1..3 JPEGs sent back to back as one
// image/jpeg body (streamed from their buffers, never copied together) -> /v1/glass with X-Glass-Frames (the byte
// lengths), X-Glass-Pose and X-Glass-Camera (formatted by PocRuntime). The reply's head carries the result:
// Ok sets `status` (X-Glass-Status) and `targets` (raw X-Glass-Targets, may be empty); `mp3` is the spoken result or
// nullptr (no speech, or the speech could not be fetched: the head alone is a complete result for the vibration).
// HTTP 503 (the server's single glass slot is busy) -> ReadResult::Unavailable.
constexpr uint8_t kGlassFrames = 3;                 // agent::kGlassMaxFrames
constexpr size_t kGlassMaxBody = 600u * 1024u;      // the server's limit (glass.MAX_BODY_BYTES = 614 400)
constexpr size_t kGlassHdrCap = 300;                // X-Glass-Pose (<= 255) + X-Glass-Camera (<= 39) values
constexpr size_t kGlassStatusCap = 16;
struct GlassReply {
  uint8_t* mp3 = nullptr;
  size_t mp3Len = 0;
  char status[kGlassStatusCap] = {};
  char targets[kActionsCap] = {};
};
rehber::poc::ReadResult postGlass(const uint8_t* const* frames, const size_t* lens, uint8_t count, const char* pose,
                                  const char* camera, const Meta& m, CancelFn cancelled, GlassReply& out);

// Live look / panel guide (docs/architecture/TELEFONSUZ_AJAN.md section 4.10): one JPEG (<= agent::kLiveMaxJpeg)
// -> /v1/agent/live, no turn (the session belongs to the token). Ok needs HTTP 200, the echoed X-Request-Id and an
// X-Live-Status; the head is a complete result (status, urgent warning, next wait, "dir=N"), the speech is optional:
// `mp3` is nullptr when the body is empty (quiet / ended) or could not be fetched. `actions` (kActionsCap bytes) gets
// the raw X-Agent-Actions ("dir=N" in the panel guide), empty when there is none. HTTP 503 -> Unavailable.
struct LiveReply {
  uint8_t* mp3 = nullptr;
  size_t mp3Len = 0;
  rehber::poc::agent::LiveStatus status = rehber::poc::agent::LiveStatus::Unknown;   // X-Live-Status
  bool urgent = false;                // X-Live-Urgent: 1
  uint16_t nextMs = 0;                // X-Live-Next-Ms clamped to 400..5000; 0 = absent or malformed
};
rehber::poc::ReadResult postLive(const uint8_t* jpeg, size_t len, const Meta& m, CancelFn cancelled, LiveReply& out,
                                 char* actions);

// Walking route (docs/architecture/YOL_TARIFI.md section 3.2): POST /v1/nav/route, empty body, with the wearer's position.
// Ok: `status` is X-Nav-Status. With NavStatus::Ok `body` (heap_caps, the caller owns it) begins with a checked route packet
// of `routeLen` bytes, and the speech follows it; the others carry speech only. A packet that is not whole -> Http.
// The position goes to the server alone and is never logged.
struct RouteReply {
  uint8_t* body = nullptr;
  size_t routeLen = 0, mp3Len = 0;
  rehber::poc::agent::NavStatus status = rehber::poc::agent::NavStatus::Unknown;
};
rehber::poc::ReadResult postRoute(int32_t latE7, int32_t lonE7, uint16_t accM, bool again, const Meta& m, CancelFn cancelled,
                                  RouteReply& out);

// Wireless update (firmware/poc/FirmwareUpdate.h): POST /v1/firmware with "X-Firmware: <board> <build>"; the package goes
// to `sink` as it arrives. Ok = all of it was taken. HTTP 204 (nothing newer) -> Http; a sink that refuses -> Http.
using SinkFn = bool (*)(void* to, const uint8_t* p, size_t n);
rehber::poc::ReadResult postFirmware(uint8_t board, uint32_t build, const Meta& m, CancelFn cancelled, SinkFn sink, void* to);

// Link check (firmware/poc/LinkCheck.h): POST /v1/ping, empty body, step by step so the wearer hears what to fix:
// name lookup (NoAddress), TCP to host:port (Unreachable), TLS with the stored root CA (Certificate), then the
// HTTP status (200 Ok, 401/403 Token, anything else ServerError). STOP does not end it; an SOS that waits does (Cancelled: no result, the
// runtime asks again when the SOS has gone).
rehber::poc::link::Ping ping(const Meta& m, CancelFn cancelled = nullptr);

// JSON -> /v1/sos; the result comes from X-Sos-Status. No connection -> SosResult::Network. Never cancelled.
rehber::poc::agent::SosResult postSos(const char* json, size_t len, const Meta& m);

// Does the server tell the tries of one SOS apart by their number (X-Sos-Id)? Of the last complete reply of any kind:
// agent::serverMark() of the address it came from, agent::kNoSosIds without the header, 0 = no reply since power-on.
// Written on the network task, read on the loop task.
uint32_t sosIdServer();

// Deney B trace (RehberPoc.ino "ttfa:" line): millis() when the last request's body was completely written to the
// TLS socket, and when its reply head was parsed (0 = never). Written on the network task, read on the loop task.
uint32_t lastSentMs();
uint32_t lastHeadMs();

}  // namespace poc_net
