#include "PocNet.h"
#include <NetworkClientSecure.h>
#include <WiFi.h>
#include <esp_heap_caps.h>
#include <esp_random.h>
#include "PocSettings.h"

// A minimal HTTP/1.1 POST over NetworkClientSecure instead of HTTPClient: HTTPClient always links its
// cookie parser, whose newlib strptime / mktime this core places in IRAM (PSRAM cache workaround), and
// that alone overflowed IRAM by ~1 kB. One request per TLS connection ("Connection: close"); replies
// must carry Content-Length (the REHBER service always sends it); STOP cancels while waiting.
namespace poc_net {
namespace {
using rehber::poc::ReadResult;
namespace agent = rehber::poc::agent;

constexpr size_t kMaxAudio = 256000;
constexpr uint32_t kConnectMs = 15000, kReplyMs = 30000, kIdleMs = 15000, kBodyMs = 60000;
constexpr size_t kChunk = 4096;
constexpr const char* kMp3 = "mp3_16000_mono";

// Copied from the stored settings at the start of every request (the loop task may change them during a
// setup); static because NetworkClientSecure keeps the CA pointer for the handshake. Network task only.
char url_[agent::kUrlMax + 24];
char token_[agent::kTokenMax + 1];
char ca_[agent::kCaMax + 1];
// Request head. Worst case without extras ~770 bytes (120-byte URL, 128-byte token, 240-byte X-Device-State);
// + X-Agent-Text <= 306 or + the X-Glass-* lines <= 370. An overflow is refused (ReadResult::Http), never cut.
char head_[1408];
// Reply headers that only one endpoint sends, kept off the task stack (one Session at a time on this task).
char glassStatus_[kGlassStatusCap];
char glassTargets_[kActionsCap];
char liveStatus_[16];
char liveUrgent_[4];
char liveNext_[8];
char navStatus_[16];
long navRoute_ = 0;                  // X-Nav-Route: bytes of the route packet at the start of the body
// Deney B trace (RehberPoc.ino "ttfa:"): millis() when the last request body was written / its reply head came.
volatile uint32_t sentMs_ = 0, headMs_ = 0;
uint32_t mark_ = 0;                  // agent::serverMark() of url_'s server
volatile uint32_t sosIdServer_ = 0;

// expectLink(): Wi-Fi was off while the watch rested and is coming back; the picture is taken meanwhile.
volatile uint32_t joinSinceMs_ = 0, joinForMs_ = 0;

bool linkUp(CancelFn cancelled) {
  while (WiFi.status() != WL_CONNECTED) {
    if (uint32_t(millis() - joinSinceMs_) >= joinForMs_ || (cancelled && cancelled())) return false;
    delay(20);
  }
  return true;
}

bool loadServer(const char* path) {
  poc_settings::lock();
  const poc_settings::Settings& s = poc_settings::get();
  const bool ok = agent::serverConfigured(s);
  if (ok) {
    snprintf(url_, sizeof url_, "%s%s", s.url, path);
    mark_ = agent::serverMark(s.url);
    memcpy(token_, s.token, sizeof token_);
    memcpy(ca_, s.ca, sizeof ca_);
  }
  poc_settings::unlock();
  return ok;
}

// "https://host[:port][/path]" -> host (NUL-terminated copy), port, path.
bool splitUrl(const char* url, char* host, size_t hostCap, uint16_t& port, const char*& path) {
  if (strncmp(url, "https://", 8) != 0) return false;
  const char* h = url + 8;
  const char* end = h;
  while (*end && *end != ':' && *end != '/') ++end;
  const size_t n = size_t(end - h);
  if (n == 0 || n >= hostCap) return false;
  memcpy(host, h, n);
  host[n] = 0;
  port = 443;
  if (*end == ':') {
    char* after = nullptr;
    const long p = strtol(end + 1, &after, 10);
    if (p <= 0 || p > 65535) return false;
    port = uint16_t(p);
    end = after;
  }
  path = *end == '/' ? end : "/";
  return *path == '/';
}

bool isHex32(const char* v) {
  if (strlen(v) != kTurnLen) return false;
  for (size_t i = 0; i < kTurnLen; ++i)
    if (!isxdigit(static_cast<unsigned char>(v[i]))) return false;
  return true;
}

void copyField(char* dst, size_t cap, const char* v) {
  const size_t n = strnlen(v, cap - 1);
  memcpy(dst, v, n);
  dst[n] = 0;
}

// One request/response; the destructor closes the connection.
class Session {
 public:
  Session() {
    glassStatus_[0] = 0;
    glassTargets_[0] = 0;
    liveStatus_[0] = liveUrgent_[0] = liveNext_[0] = 0;
    navStatus_[0] = 0;
    navRoute_ = 0;
  }
  ~Session() { tls_.stop(); }

  ReadResult post(const char* path, const char* type, const uint8_t* body, size_t len, const Meta& m, const char* turn,
                  bool guidance, CancelFn cancelled, const char* extra = nullptr) {
    return postParts(path, type, &body, &len, len ? 1 : 0, m, turn, guidance, cancelled, extra);
  }

  // The body is the `count` buffers back to back (Content-Length = their sum); each is written in turn.
  ReadResult postParts(const char* path, const char* type, const uint8_t* const* parts, const size_t* lens, uint8_t count,
                       const Meta& m, const char* turn, bool guidance, CancelFn cancelled, const char* extra = nullptr) {
    size_t len = 0;
    for (uint8_t i = 0; i < count; ++i) len += lens[i];
    if (!loadServer(path)) return ReadResult::Config;
    if (!linkUp(cancelled)) return cancelled && cancelled() ? ReadResult::Cancelled : ReadResult::Network;
    char host[agent::kUrlMax + 1];
    uint16_t port = 443;
    const char* target = "/";
    if (!splitUrl(url_, host, sizeof host, port, target)) return ReadResult::Config;
    for (int i = 0; i < 4; ++i) snprintf(id_ + i * 8, 9, "%08lx", (unsigned long)esp_random());
    char hostHeader[agent::kUrlMax + 8];
    if (port == 443) snprintf(hostHeader, sizeof hostHeader, "%s", host);
    else snprintf(hostHeader, sizeof hostHeader, "%s:%u", host, unsigned(port));
    const int n = snprintf(head_, sizeof head_,
                           "POST %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: rehber-poc\r\nConnection: close\r\n"
                           "Content-Type: %s\r\nContent-Length: %u\r\nAuthorization: Bearer %s\r\nX-Request-Id: %s\r\n"
                           "X-Profile: %s\r\nX-Speech-Rate: %u\r\nX-Cloud-Consent: %c\r\n%s%s%s%s%s%s%s%s\r\n",
                           target, hostHeader, type, unsigned(len), token_, id_, m.profile, unsigned(m.rateWpm),
                           m.cloud ? '1' : '0', m.state[0] ? "X-Device-State: " : "", m.state, m.state[0] ? "\r\n" : "",
                           turn && turn[0] ? "X-Agent-Turn: " : "", turn && turn[0] ? turn : "",
                           turn && turn[0] ? "\r\n" : "", guidance ? "X-Guidance-Audio: 1\r\n" : "", extra ? extra : "");
    if (n <= 0 || size_t(n) >= sizeof head_) return ReadResult::Http;
    if (cancelled && cancelled()) return ReadResult::Cancelled;
    tls_.setCACert(ca_);
    tls_.setHandshakeTimeout(kConnectMs / 1000);
    if (!tls_.connect(host, port, int32_t(kConnectMs))) return ReadResult::Network;
    const bool sent = writeAll(reinterpret_cast<const uint8_t*>(head_), size_t(n), nullptr);
    memset(head_, 0, sizeof head_);   // carried the token
    if (!sent) return ReadResult::Network;
    for (uint8_t i = 0; i < count; ++i)
      if (lens[i] && !writeAll(parts[i], lens[i], cancelled))
        return cancelled && cancelled() ? ReadResult::Cancelled : ReadResult::Network;
    sentMs_ = millis();
    const ReadResult head = readHead(cancelled);
    if (head == ReadResult::Ok) headMs_ = millis();
    if (head == ReadResult::Ok && code_ == 200 && idOk()) sosIdServer_ = sosIds_ ? mark_ : agent::kNoSosIds;   // not a proxy's error page
    return head;
  }

  int code() const { return code_; }
  long size() const { return size_; }   // Content-Length, -1 when absent
  bool idOk() const { return strcmp(id_, rxId_) == 0; }
  bool mp3() const { return strcmp(format_, kMp3) == 0; }
  const char* actions() const { return actions_; }
  const char* turn() const { return turn_; }
  bool asksHelp() const { return asksHelp_; }
  const char* sosStatus() const { return sos_; }
  const char* glassStatus() const { return glassStatus_; }
  const char* glassTargets() const { return glassTargets_; }
  const char* liveStatus() const { return liveStatus_; }
  const char* liveUrgent() const { return liveUrgent_; }
  const char* liveNext() const { return liveNext_; }
  const char* navStatus() const { return navStatus_; }
  long navRoute() const { return navRoute_; }

  // Exactly n body bytes into PSRAM; Ok hands the buffer to the caller.
  ReadResult readBody(size_t n, CancelFn cancelled, uint8_t*& out, size_t& outLen) {
    out = nullptr;
    outLen = 0;
    uint8_t* buf = static_cast<uint8_t*>(heap_caps_malloc(n, MALLOC_CAP_SPIRAM));
    if (!buf) return ReadResult::Memory;
    size_t got = 0;
    uint32_t lastByte = millis();
    const uint32_t start = millis();
    bool stop = false;
    while (got < n && !(stop = cancelled && cancelled()) && millis() - lastByte < kIdleMs && millis() - start < kBodyMs) {
      const int avail = tls_.available();
      if (avail > 0) {
        const int r = tls_.read(buf + got, min(size_t(avail), n - got));
        if (r > 0) {
          got += size_t(r);
          lastByte = millis();
        }
      } else if (!tls_.connected()) {
        break;
      } else {
        delay(2);
      }
    }
    if (stop || got != n) {
      heap_caps_free(buf);
      return stop ? ReadResult::Cancelled : ReadResult::Network;
    }
    out = buf;
    outLen = got;
    return ReadResult::Ok;
  }

  // The body in pieces to `sink`, without a buffer for all of it (a program image is 1.6 MB).
  ReadResult streamBody(size_t n, uint32_t limitMs, CancelFn cancelled, SinkFn sink, void* to) {
    static uint8_t piece[2048];   // network task only
    size_t got = 0;
    const uint32_t start = millis();
    uint32_t lastByte = start;
    while (got < n) {
      if (cancelled && cancelled()) return ReadResult::Cancelled;
      if (millis() - lastByte >= kIdleMs || millis() - start >= limitMs) return ReadResult::Network;
      const int avail = tls_.available();
      const int r = avail > 0 ? tls_.read(piece, min(min(size_t(avail), sizeof piece), n - got)) : 0;
      if (r > 0) {
        if (!sink(to, piece, size_t(r))) return ReadResult::Http;
        got += size_t(r);
        lastByte = millis();
      } else if (!avail && !tls_.connected()) {
        return ReadResult::Network;
      } else {
        delay(2);
      }
    }
    return ReadResult::Ok;
  }

 private:
  bool writeAll(const uint8_t* p, size_t n, CancelFn cancelled) {
    size_t done = 0;
    uint32_t last = millis();
    while (done < n) {
      if (cancelled && cancelled()) return false;
      const size_t k = n - done < kChunk ? n - done : kChunk;
      const size_t w = tls_.write(p + done, k);
      if (w > 0) {
        done += w;
        last = millis();
      } else if (!tls_.connected() || millis() - last > kIdleMs) {
        return false;
      } else {
        delay(5);
      }
    }
    return true;
  }

  // One header line without CR/LF; longer lines keep their first cap-1 bytes. False on timeout / close.
  bool readLine(char* line, size_t cap, uint32_t deadline, CancelFn cancelled, bool& stop) {
    size_t n = 0;
    for (;;) {
      if (cancelled && cancelled()) {
        stop = true;
        return false;
      }
      const int c = tls_.available() > 0 ? tls_.read() : -1;
      if (c < 0) {
        if (!tls_.connected() || int32_t(millis() - deadline) >= 0) return false;
        delay(2);
        continue;
      }
      if (c == '\n') break;
      if (c != '\r' && n + 1 < cap) line[n++] = char(c);
    }
    line[n] = 0;
    return true;
  }

  ReadResult readHead(CancelFn cancelled) {
    char line[kActionsCap + 32];   // "X-Agent-Actions: " + 201 characters still fit
    bool stop = false;
    const uint32_t deadline = millis() + kReplyMs;   // the agent may think for a while (STT + LLM + TTS)
    if (!readLine(line, sizeof line, deadline, cancelled, stop))
      return stop ? ReadResult::Cancelled : ReadResult::Network;
    const char* sp = strchr(line, ' ');
    if (strncmp(line, "HTTP/1.", 7) != 0 || !sp) return ReadResult::Http;
    code_ = atoi(sp + 1);
    const uint32_t rest = millis() + kIdleMs;   // all the other lines together: one limit each has no end if they drip in
    for (;;) {
      if (!readLine(line, sizeof line, rest, cancelled, stop))
        return stop ? ReadResult::Cancelled : ReadResult::Network;
      if (!line[0]) return ReadResult::Ok;   // end of the head
      char* colon = strchr(line, ':');
      if (!colon) continue;
      *colon = 0;
      const char* v = colon + 1;
      while (*v == ' ' || *v == '\t') ++v;
      char* e = colon + 1 + strlen(colon + 1);
      while (e > v && (e[-1] == ' ' || e[-1] == '\t')) *--e = 0;
      if (!strcasecmp(line, "Content-Length")) size_ = atol(v);
      else if (!strcasecmp(line, "X-Request-Id")) copyField(rxId_, sizeof rxId_, v);
      else if (!strcasecmp(line, "X-Audio-Format")) copyField(format_, sizeof format_, v);
      else if (!strcasecmp(line, "X-Agent-Actions")) copyField(actions_, sizeof actions_, v);
      else if (!strcasecmp(line, "X-Agent-Turn")) copyField(turn_, sizeof turn_, v);
      else if (!strcasecmp(line, "X-Agent-Intent")) asksHelp_ = !strcmp(v, rehber::poc::agent::kHelpIntent);
      else if (!strcasecmp(line, "X-Sos-Status")) copyField(sos_, sizeof sos_, v);
      else if (!strcasecmp(line, "X-Sos-Id")) sosIds_ = v[0] == '1';
      else if (!strcasecmp(line, "X-Glass-Status")) copyField(glassStatus_, sizeof glassStatus_, v);
      else if (!strcasecmp(line, "X-Glass-Targets")) copyField(glassTargets_, sizeof glassTargets_, v);
      else if (!strcasecmp(line, "X-Live-Status")) copyField(liveStatus_, sizeof liveStatus_, v);
      else if (!strcasecmp(line, "X-Live-Urgent")) copyField(liveUrgent_, sizeof liveUrgent_, v);
      else if (!strcasecmp(line, "X-Live-Next-Ms")) copyField(liveNext_, sizeof liveNext_, v);   // > 7 digits: cut, still bad
      else if (!strcasecmp(line, "X-Nav-Status")) copyField(navStatus_, sizeof navStatus_, v);
      else if (!strcasecmp(line, "X-Nav-Route")) navRoute_ = atol(v);
    }
  }

  NetworkClientSecure tls_;
  char id_[kTurnLen + 1] = {};
  char rxId_[kTurnLen + 2] = {};
  char format_[24] = {};
  char actions_[kActionsCap] = {};
  char turn_[kTurnLen + 2] = {};
  char sos_[24] = {};
  bool asksHelp_ = false;
  bool sosIds_ = false;
  int code_ = 0;
  long size_ = -1;
};
}  // namespace

ReadResult postImage(const uint8_t* jpeg, size_t len, const char* turn, const Meta& m, CancelFn cancelled, uint8_t*& mp3,
                     size_t& mp3Len, char* actions) {
  mp3 = nullptr;
  mp3Len = 0;
  if (actions) actions[0] = 0;
  const bool look = turn && turn[0];
  Session s;
  const ReadResult r = s.post(look ? "/v1/agent/look" : "/v1/read", "image/jpeg", jpeg, len, m, look ? turn : nullptr,
                              true, cancelled);
  if (r != ReadResult::Ok) return r;
  const long size = s.size();
  if (s.code() == 401 || s.code() == 403) return ReadResult::Denied;
  if (s.code() != 200 || size <= 0 || size > long(kMaxAudio) || !s.mp3() || !s.idOk()) return ReadResult::Http;
  const ReadResult b = s.readBody(size_t(size), cancelled, mp3, mp3Len);
  if (b == ReadResult::Ok && actions) copyField(actions, kActionsCap, s.actions());   // over-long stays over-long
  return b;
}

ReadResult postGlass(const uint8_t* const* frames, const size_t* lens, uint8_t count, const char* pose,
                     const char* camera, const Meta& m, CancelFn cancelled, GlassReply& out) {
  out = GlassReply{};
  static char extra[sizeof "X-Glass-Frames: " + kGlassFrames * 8 + sizeof "\r\nX-Glass-Pose: \r\nX-Glass-Camera: \r\n" +
                    kGlassHdrCap];
  if (!frames || !lens || count == 0 || count > kGlassFrames || !pose || !camera) return ReadResult::Http;
  size_t total = 0;
  for (uint8_t i = 0; i < count; ++i) {
    // every frame is a JPEG of its own (the server splits the body by these lengths and checks FFD8)
    if (!frames[i] || lens[i] < 4 || frames[i][0] != 0xFF || frames[i][1] != 0xD8) return ReadResult::Camera;
    total += lens[i];
  }
  if (total > kGlassMaxBody) return ReadResult::Memory;
  // The values come from PocRuntime's formatters; a control character would split the head.
  const char* const values[] = {pose, camera};
  for (const char* v : values)
    for (const char* c = v; *c; ++c)
      if (uint8_t(*c) < 0x20 || uint8_t(*c) > 0x7E) return ReadResult::Http;
  size_t n = size_t(snprintf(extra, sizeof extra, "X-Glass-Frames: "));
  for (uint8_t i = 0; i < count && n < sizeof extra; ++i)
    n += size_t(snprintf(extra + n, sizeof extra - n, "%s%u", i ? "," : "", unsigned(lens[i])));
  if (n < sizeof extra)
    n += size_t(snprintf(extra + n, sizeof extra - n, "\r\nX-Glass-Pose: %s\r\nX-Glass-Camera: %s\r\n", pose, camera));
  if (n >= sizeof extra) return ReadResult::Http;
  Session s;
  const ReadResult r = s.postParts("/v1/glass", "image/jpeg", frames, lens, count, m, nullptr, false, cancelled, extra);
  if (r != ReadResult::Ok) return r;
  if (s.code() == 503) return ReadResult::Unavailable;   // {"error":"busy"}: one scan at a time on the server
  if (s.code() != 200 || !s.idOk() || !s.glassStatus()[0]) return ReadResult::Http;
  copyField(out.status, sizeof out.status, s.glassStatus());
  copyField(out.targets, sizeof out.targets, s.glassTargets());
  // The analysis is complete once the head is here: the speech is optional (empty when the server's TTS failed,
  // and a body that cannot be fetched or played only costs the spoken version of what the vibration says).
  const long size = s.size();
  if (size <= 0 || size > long(kMaxAudio) || !s.mp3()) return ReadResult::Ok;
  const ReadResult b = s.readBody(size_t(size), cancelled, out.mp3, out.mp3Len);
  return b == ReadResult::Cancelled ? b : ReadResult::Ok;
}

ReadResult postLive(const uint8_t* jpeg, size_t len, const Meta& m, CancelFn cancelled, LiveReply& out,
                    char* actions) {
  out = LiveReply{};
  actions[0] = 0;
  if (!jpeg || len < 4 || len > agent::kLiveMaxJpeg || jpeg[0] != 0xFF || jpeg[1] != 0xD8) return ReadResult::Camera;
  Session s;
  const ReadResult r = s.post("/v1/agent/live", "image/jpeg", jpeg, len, m, nullptr, false, cancelled);
  if (r != ReadResult::Ok) return r;
  if (s.code() == 503) return ReadResult::Unavailable;
  if (s.code() != 200 || !s.idOk() || !s.liveStatus()[0]) return ReadResult::Http;
  out.status = agent::parseLiveStatus(s.liveStatus());
  out.urgent = agent::parseLiveUrgent(s.liveUrgent());
  out.nextMs = agent::parseLiveNextMs(s.liveNext());
  copyField(actions, kActionsCap, s.actions());   // over-long stays over-long (parseActions rejects it)
  // As for the glass scan: the head is the result. "quiet" / "ended" have no body; a body that cannot be fetched only
  // costs this frame's words, the warning and the direction still come.
  const long size = s.size();
  if (size <= 0 || size > long(kMaxAudio) || !s.mp3()) return ReadResult::Ok;
  const ReadResult b = s.readBody(size_t(size), cancelled, out.mp3, out.mp3Len);
  return b == ReadResult::Cancelled ? b : ReadResult::Ok;
}

namespace {
// The agent's reply, the same for a spoken and a key-chosen question.
ReadResult agentReply(Session& s, ReadResult r, CancelFn cancelled, AgentReply& out) {
  if (r != ReadResult::Ok) return r;
  if (s.code() == 503) return ReadResult::Unavailable;   // {"error":"stt_unavailable"}
  if (s.code() != 200 || !s.idOk()) return ReadResult::Http;
  copyField(out.actions, sizeof out.actions, s.actions());   // 201 characters max: over-long stays over-long
  if (isHex32(s.turn())) memcpy(out.turn, s.turn(), kTurnLen + 1);
  out.asksHelp = s.asksHelp();
  const long size = s.size();
  if (size == 0) return ReadResult::Ok;   // actions only, nothing to say
  if (size < 0 || size > long(kMaxAudio) || !s.mp3()) return ReadResult::Http;
  return s.readBody(size_t(size), cancelled, out.mp3, out.mp3Len);
}
}  // namespace

ReadResult postAgent(const uint8_t* pcm, size_t len, const Meta& m, CancelFn cancelled, AgentReply& out) {
  out = AgentReply{};
  Session s;
  const ReadResult r = s.post("/v1/agent", "audio/L16;rate=16000;channels=1", pcm, len, m, nullptr, false, cancelled);
  return agentReply(s, r, cancelled, out);
}

ReadResult postAgentText(const char* text, const Meta& m, CancelFn cancelled, AgentReply& out) {
  out = AgentReply{};
  // "X-Agent-Text: " + percent-encoded UTF-8 (RFC 3986 unreserved bytes stay as they are) + CRLF
  static char line[16 + 3 * kAgentTextMax + 3];
  size_t n = (size_t)snprintf(line, sizeof line, "X-Agent-Text: ");
  const size_t len = strnlen(text ? text : "", kAgentTextMax + 1);
  if (!text || len == 0 || len > kAgentTextMax) return ReadResult::Http;
  for (size_t i = 0; i < len; ++i) {
    const uint8_t c = uint8_t(text[i]);
    if (isalnum(c) || c == '-' || c == '.' || c == '_' || c == '~') line[n++] = char(c);
    else n += (size_t)snprintf(line + n, sizeof line - n, "%%%02X", unsigned(c));
  }
  line[n++] = '\r';
  line[n++] = '\n';
  line[n] = 0;
  Session s;
  const ReadResult r = s.post("/v1/agent", "text/plain", nullptr, 0, m, nullptr, false, cancelled, line);
  return agentReply(s, r, cancelled, out);
}

rehber::poc::link::Ping ping(const Meta& m, CancelFn cancelled) {
  using rehber::poc::link::Ping;
  if (!loadServer("/v1/ping")) return Ping::NotConfigured;
  if (WiFi.status() != WL_CONNECTED) return Ping::NoWifi;
  char host[agent::kUrlMax + 1];
  uint16_t port = 443;
  const char* target = "/";
  if (!splitUrl(url_, host, sizeof host, port, target)) return Ping::NotConfigured;
  const auto dropped = [cancelled] { return cancelled && cancelled(); };   // an SOS waits: every step ends, none of them failed
  IPAddress ip;
  // Core 3.3.2: 1 on success, the lwIP error code (non-zero!) on failure. Measured on the board (10 Dec 2026):
  // "!hostByName()" took an unknown name for found and reported "unreachable" after the 15 s connect.
  if (WiFi.hostByName(host, ip) != 1 || ip == IPAddress(uint32_t(0))) return dropped() ? Ping::Cancelled : Ping::NoAddress;
  {
    NetworkClient tcp;   // plain TCP first: "server down" is not "wrong certificate"
    if (dropped()) return Ping::Cancelled;
    if (!tcp.connect(ip, port, int32_t(kConnectMs))) return dropped() ? Ping::Cancelled : Ping::Unreachable;
    tcp.stop();
  }
  Session s;
  const ReadResult r = s.post("/v1/ping", "application/octet-stream", nullptr, 0, m, nullptr, false, cancelled);
  if (r != ReadResult::Ok && dropped()) return Ping::Cancelled;
  if (r == ReadResult::Network) return Ping::Certificate;   // name and TCP work, the TLS handshake does not
  if (r == ReadResult::Config) return Ping::NotConfigured;
  if (r != ReadResult::Ok) return Ping::ServerError;
  // The status first: the server's 401 comes before it reads X-Request-Id, so it does not echo it (board, 10 Dec
  // 2026: a wrong token was reported as a server error). Only a 200 must carry our id.
  const Ping p = rehber::poc::link::fromHttp(s.code());
  return p == Ping::Ok && !s.idOk() ? Ping::ServerError : p;
}

ReadResult postRoute(int32_t latE7, int32_t lonE7, uint16_t accM, bool again, const Meta& m, CancelFn cancelled, RouteReply& out) {
  using rehber::poc::walk::kMaxRouteBytes;
  using rehber::poc::walk::Route;
  out = RouteReply{};
  char lat[16], lon[16], extra[96];
  agent::detail::formatE7(lat, sizeof lat, latE7);
  agent::detail::formatE7(lon, sizeof lon, lonE7);
  snprintf(extra, sizeof extra, "X-Nav-Loc: %s,%s,%u\r\nX-Nav-Mode: %s\r\n", lat, lon, unsigned(accM), again ? "again" : "new");
  Session s;
  const ReadResult r = s.post("/v1/nav/route", "application/octet-stream", nullptr, 0, m, nullptr, false, cancelled, extra);
  if (r != ReadResult::Ok) return r;
  if (s.code() == 401 || s.code() == 403) return ReadResult::Denied;
  if (s.code() == 503) return ReadResult::Unavailable;
  if (s.code() != 200 || !s.idOk() || !s.navStatus()[0]) return ReadResult::Http;
  out.status = agent::parseNavStatus(s.navStatus());
  const long size = s.size(), route = s.navRoute();
  const bool ok = out.status == agent::NavStatus::Ok;
  if (size < 0 || route < 0 || route > long(kMaxRouteBytes) || route > size || size - route > long(kMaxAudio) || ok != (route > 0) ||
      (size > route && !s.mp3()))
    return ReadResult::Http;
  if (!size) return ReadResult::Ok;
  size_t got = 0;
  const ReadResult b = s.readBody(size_t(size), cancelled, out.body, got);
  if (b != ReadResult::Ok) return b;
  if (ok && !Route::valid(out.body, size_t(route))) {   // here, so that its words are not spoken either
    heap_caps_free(out.body);
    out.body = nullptr;
    return ReadResult::Http;
  }
  out.routeLen = size_t(route);
  out.mp3Len = got - out.routeLen;
  return ReadResult::Ok;
}

ReadResult postFirmware(uint8_t board, uint32_t build, const Meta& m, CancelFn cancelled, SinkFn sink, void* to) {
  char extra[40];
  snprintf(extra, sizeof extra, "X-Firmware: %u %lu\r\n", unsigned(board), (unsigned long)build);
  Session s;
  const ReadResult r = s.post("/v1/firmware", "application/octet-stream", nullptr, 0, m, nullptr, false, cancelled, extra);
  if (r != ReadResult::Ok) return r;
  if (s.code() != 200 || !s.idOk() || s.size() <= 0) return ReadResult::Http;
  return s.streamBody(size_t(s.size()), 540000, cancelled, sink, to);
}

agent::SosResult postSos(const char* json, size_t len, const Meta& m) {
  Session s;
  const ReadResult r =
      s.post("/v1/sos", "application/json", reinterpret_cast<const uint8_t*>(json), len, m, nullptr, false, nullptr);
  if (r == ReadResult::Network) return agent::SosResult::Network;
  if (r != ReadResult::Ok) return agent::SosResult::Failed;   // configuration vanished meanwhile: retried later
  if (!s.idOk()) return agent::SosResult::Failed;
  return agent::parseSosStatus(s.sosStatus());   // the spoken reply body is not needed: the device says its own
}

void expectLink(uint32_t forMs) {
  joinSinceMs_ = millis();
  joinForMs_ = forMs;
}

uint32_t sosIdServer() { return sosIdServer_; }
uint32_t lastSentMs() { return sentMs_; }
uint32_t lastHeadMs() { return headMs_; }

}  // namespace poc_net
