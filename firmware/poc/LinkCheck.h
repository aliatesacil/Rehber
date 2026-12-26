#pragma once
#include <cstdint>
// The link check after a phone setup (docs/architecture/TELEFONSUZ_AJAN.md section 3.4): the wristband tries
// what the phone just sent and says what is wrong in words a helper can act on, instead of a later "Okunamadı."
//
//   1. Wi-Fi: wait for one of the stored networks. When none comes up, the last disconnect reason from the
//      ESP-IDF event tells "network not found" from "password refused".
//   2. Server: POST /v1/ping. The network task resolves the name, opens TCP, then TLS, then sends the request, so
//      a wrong address, a server that is down, a wrong root certificate and a refused token are told apart.
//   3. The result is spoken and sent to the phone as one more SETUP_RESULT event: 16 + Result.
// Host tested: tests/poc/link_check_test.cpp, poc_runtime_test.cpp. Measured on the board: firmware/esp32/RehberBaglantiTest.
namespace rehber::poc::link {

enum class WifiFail : uint8_t { None = 0, NoNetwork, BadPassword, Other };

// esp_wifi wifi_err_reason_t (ESP-IDF 5.x) -> what the wearer can fix. Values, not the IDF enum, so the header
// stays host-testable; the board test checks which reason a wrong password really gives.
inline WifiFail wifiFailFromReason(uint16_t reason) {
  switch (reason) {
    case 0: return WifiFail::None;
    case 201:   // NO_AP_FOUND
    case 210:   // NO_AP_FOUND_W_COMPATIBLE_SECURITY
    case 211:   // NO_AP_FOUND_IN_AUTHMODE_THRESHOLD
    case 212:   // NO_AP_FOUND_IN_RSSI_THRESHOLD
      return WifiFail::NoNetwork;
    case 15:    // 4WAY_HANDSHAKE_TIMEOUT: WPA2 with a wrong password
    case 202:   // AUTH_FAIL
    case 204:   // HANDSHAKE_TIMEOUT
      return WifiFail::BadPassword;
    default: return WifiFail::Other;   // also 2 AUTH_EXPIRE: seen with a wrong password (between 15s) and,
  }                                   // once, with the right one before it connected (board, 10 Dec 2026)
}

// The reason to keep when a new one comes: AUTH_EXPIRE (2) does not hide an earlier handshake failure, so a wrong
// password (15, 2, 15, 2 ...) stays "password" whichever came last; GOT_IP clears it (the sketch).
inline uint16_t keepReason(uint16_t previous, uint16_t next) {
  if (next == 8) return previous;   // ASSOC_LEAVE: our own disconnect when the next network is tried
  if (next == 2 && wifiFailFromReason(previous) == WifiFail::BadPassword) return previous;
  return next;
}

// Not connected `triedMs` after a stored network was tried: go on to the next one? A network that answers, however
// slowly, gets 12 s. One that is not in range (`absent`: NO_AP_FOUND in this attempt, after about 2.4 s on the board)
// is left at once, so walking out of the home network onto a pocket modem takes seconds, not half a minute. The first
// second is kept for a late event of the network before it.
constexpr uint32_t kWifiTryMs = 12000, kWifiAbsentMs = 1000;
constexpr bool tryNextNetwork(uint32_t triedMs, bool absent, uint8_t count) {
  return triedMs >= (absent && count > 1 ? kWifiAbsentMs : kWifiTryMs);
}

// What the network task found when it tried the server (PocNet ping).
enum class Ping : uint8_t {
  Ok = 0,         // HTTP 200 from /v1/ping: address, certificate and token are right
  NotConfigured,  // no URL / token / CA stored
  NoWifi,         // Wi-Fi went down before the request
  NoAddress,      // the host name does not resolve
  Unreachable,    // no TCP connection to host:port
  Certificate,    // TCP works, TLS does not: the root certificate (or the server's chain) is wrong
  Token,          // HTTP 401 / 403
  ServerError,    // any other answer, also a server without /v1/ping (404)
  Cancelled,      // an SOS needed the network: no result at all, the check begins again (never said, never sent)
};

// The whole check, as spoken and as sent to the phone (SETUP_RESULT = kSetupResultBase + Result).
enum class Result : uint8_t {
  Ok = 0,
  Missing,        // the setup left no Wi-Fi network or no server
  NoNetwork,
  BadPassword,
  WifiFailed,     // no network came up for another reason
  NoAddress,
  Unreachable,
  Certificate,
  Token,
  ServerError,
};
constexpr uint8_t kResultCount = 10;
constexpr uint8_t kSetupResultBase = 16;   // 0..6 are the transfer results (agent::SetupCode)

constexpr uint8_t setupResultCode(Result r) { return uint8_t(kSetupResultBase + uint8_t(r)); }

inline Result fromWifi(WifiFail f) {
  switch (f) {
    case WifiFail::NoNetwork: return Result::NoNetwork;
    case WifiFail::BadPassword: return Result::BadPassword;
    default: return Result::WifiFailed;
  }
}

inline Result fromPing(Ping p) {
  switch (p) {
    case Ping::Ok: return Result::Ok;
    case Ping::NotConfigured: return Result::Missing;
    case Ping::NoWifi: return Result::WifiFailed;
    case Ping::NoAddress: return Result::NoAddress;
    case Ping::Unreachable: return Result::Unreachable;
    case Ping::Certificate: return Result::Certificate;
    case Ping::Token: return Result::Token;
    default: return Result::ServerError;
  }
}

inline Ping fromHttp(int status) {
  if (status == 200) return Ping::Ok;
  if (status == 401 || status == 403) return Ping::Token;
  return Ping::ServerError;
}

// How long the check waits: every stored network gets the sketch's 12 s turn (up to 3), plus the DHCP margin;
// the ping itself is bounded by PocNet's connect (15 s) and reply (30 s) limits.
constexpr uint32_t kWifiWaitMs = 45000;
constexpr uint32_t kPingWaitMs = 50000;

}  // namespace rehber::poc::link
