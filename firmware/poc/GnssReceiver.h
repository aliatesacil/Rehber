#pragma once
#include <cstddef>
#include <cstdint>
#include "NmeaTime.h"
// Satellite receiver of the v14 board (u-blox MAX-M10S on a UART at its factory 9600 baud). It takes ~14 mA while it looks for
// satellites, so it sleeps (backup mode, ~50 uA by the data sheet) until somebody asks where they are or an SOS goes out.
// Sleep: UBX-RXM-PMREQ, no end time, woken by any edge on its receive line. After it, silence is checked: a receiver left
// awake would empty the battery in about a day and a half. Before it, the receiver may finish its own orbit forecast
// (AssistNow Autonomous, no account, no network): the next search within about three days is shorter.
// Message layouts: u-blox M10 SPG 5.10 interface description, UBX-21035062 R03. No hardware here; test:
// tests/poc/gnss_receiver_test.cpp. NOT TRIED ON A RECEIVER.
namespace rehber::poc {

struct GnssPort {
  virtual ~GnssPort() = default;
  virtual void send(const uint8_t* p, size_t n) = 0;
};

struct GnssPosition {
  bool have = false;
  int32_t latE7 = 0, lonE7 = 0;
  uint16_t accM = 0;
  uint32_t atMs = 0;
  bool moving = false;   // speed and course below come from the receiver
  uint16_t speedCms = 0, courseDeci = 0;
  uint32_t ageMs(uint32_t nowMs) const { return uint32_t(nowMs - atMs); }
  bool fresh(uint32_t nowMs, uint32_t maxAgeMs) const { return have && ageMs(nowMs) <= maxAgeMs; }
};

class GnssReceiver {
 public:
  // settle: good seconds in a row before a position counts; the first ones after a search are often far off.
  explicit GnssReceiver(GnssPort& port, uint8_t settle = 3) : port_(port), settle_(settle) {}

  void begin(uint32_t nowMs) { go(State::Start, nowMs); }

  void want(bool on, uint32_t nowMs) {
    want_ = on;
    if (on) good_ = 0;
    if (on && state_ == State::Asleep) wake(nowMs);
    else if (on && state_ == State::Finishing) go(State::On, nowMs);
    else if (!on && (state_ == State::On || state_ == State::Waking)) go(State::Finishing, nowMs);
  }

  // Every received byte. True: a valid time came (utc()).
  bool feed(uint8_t b, uint32_t nowMs) {
    ubx(b);
    if (b == '$') len_ = 0;
    if (b == '\r') return false;
    if (b != '\n') {
      if (len_ < sizeof line_ - 1) line_[len_++] = char(b);
      return false;
    }
    line_[len_] = 0;
    const size_t n = len_;
    len_ = 0;
    size_t star = 0;
    if (n < 10 || line_[0] != '$' || !nmea_detail::checksumOk(line_, n, star)) return false;
    heardMs_ = nowMs;
    heard_ = present_ = true;
    NmeaFix fx;
    if (parseGga(line_, n, fx)) {
      sats_ = fx.satellites;
      usable_ = ggaUsable(fx);
      if (usable_) {
        accM_ = accuracyFromHdop(fx.hdopX100);
        accMs_ = nowMs;
      }
      return false;
    }
    if (line_[3] != 'R' || line_[4] != 'M' || line_[5] != 'C') return false;
    if (!parseRmc(line_, n, utc_)) {
      good_ = 0;
      return false;
    }
    if (utc_.posValid && usable_ && uint32_t(nowMs - accMs_) < 5000) {
      if (good_ < 255) ++good_;
      if (good_ >= settle_) pos_ = GnssPosition{true, utc_.latE7, utc_.lonE7, accM_, nowMs, utc_.speedValid && utc_.courseValid,
                                                 utc_.speedCms, utc_.courseDeci};
    } else {
      good_ = 0;
    }
    return true;
  }

  // Every loop pass.
  void step(uint32_t nowMs) {
    if (pos_.have && pos_.ageMs(nowMs) > kKeepMs) pos_.have = false;
    const uint32_t in = uint32_t(nowMs - sinceMs_);
    switch (state_) {
      case State::Start:   // after power-on it talks by itself; after a restart of the watch alone it may still sleep
        if (heard_) {
          configure();
          if (want_) go(State::On, nowMs);
          else fall(nowMs);
        } else if (in >= 5000) {
          if (want_) wake(nowMs);
          else go(State::Asleep, nowMs);   // nothing there
        } else if (in >= 2000 && !tries_) {
          ++tries_;
          poke();
        }
        break;
      case State::Asleep:   // any edge on its input line wakes it, and then it draws 14 mA without being asked
        if (heard_) fall(nowMs);
        break;
      case State::Waking:
        if (heard_) {
          configure();
          go(State::On, nowMs);
        } else if (uint32_t(nowMs - askedMs_) >= 1500) {
          askedMs_ = nowMs;
          poke();
        }
        break;
      case State::On:
        if (uint32_t(nowMs - heardMs_) >= 5000) wake(nowMs);   // silent: it lost its supply or its mind
        break;
      case State::Finishing:   // the orbit forecast: idle twice in a row, or long enough waited
        if (idle_ >= 2 || in >= 30000 || uint32_t(nowMs - heardMs_) >= 5000) fall(nowMs);
        else if (uint32_t(nowMs - askedMs_) >= 1000) {
          askedMs_ = nowMs;
          frame(0x01, 0x60, nullptr, 0);
        }
        break;
      case State::Falling:
        if (in < 500) heard_ = false;   // what was still in the line
        else if (heard_) {              // still talking: again, and after a few times once a minute
          if (in >= (tries_ < 5 ? 2000u : 60000u)) fall(nowMs);
        } else if (in >= 2500) {
          go(State::Asleep, nowMs);
          if (want_) wake(nowMs);
        }
        break;
    }
  }

  bool present() const { return present_; }
  bool asleep() const { return state_ == State::Asleep; }   // else: the watch must not sleep, the bytes would be lost
  const GnssPosition& position() const { return pos_; }
  const NmeaUtc& utc() const { return utc_; }
  uint8_t satellites() const { return sats_; }

 private:
  enum class State : uint8_t { Start, Asleep, Waking, On, Finishing, Falling };
  static constexpr uint32_t kKeepMs = 3600000;   // an SOS may still carry a position this old, with its age

  void go(State s, uint32_t nowMs) {
    if (s != State::Falling) tries_ = 0;
    state_ = s;
    sinceMs_ = askedMs_ = nowMs;
    idle_ = 0;
    if (s == State::Start || s == State::Falling) heard_ = false;
  }
  void wake(uint32_t nowMs) {
    go(State::Waking, nowMs);
    heard_ = false;
    good_ = 0;
    poke();
  }
  void fall(uint32_t nowMs) {
    if (tries_ < 255) ++tries_;
    const uint8_t body[16] = {0, 0, 0, 0, 0, 0, 0, 0, 0x06, 0, 0, 0, 0x08, 0, 0, 0};   // no end; backup | force; UART RX wakes it
    frame(0x02, 0x41, body, sizeof body);
    go(State::Falling, nowMs);
  }
  void poke() {   // edges on the line; not a message, so it is lost without harm
    const uint8_t ff[4] = {0xFF, 0xFF, 0xFF, 0xFF};
    port_.send(ff, sizeof ff);
  }
  void configure() {   // CFG-ANA-USE_ANA = 1 in RAM and battery-backed RAM; without its supply the receiver forgets it
    const uint8_t body[9] = {0, 0x03, 0, 0, 0x01, 0x00, 0x23, 0x10, 1};
    frame(0x06, 0x8A, body, sizeof body);
  }
  void frame(uint8_t cls, uint8_t id, const uint8_t* body, uint8_t n) {
    uint8_t f[8 + 16] = {0xB5, 0x62, cls, id, n, 0};
    for (uint8_t i = 0; i < n; ++i) f[6 + i] = body[i];
    uint8_t a = 0, b = 0;
    for (uint8_t i = 2; i < 6 + n; ++i) {
      a = uint8_t(a + f[i]);
      b = uint8_t(b + a);
    }
    f[6 + n] = a;
    f[7 + n] = b;
    port_.send(f, size_t(8) + n);
  }
  // Only one answer is of interest: UBX-NAV-AOPSTATUS, 16 bytes, byte 5 = 0 when the forecast is idle.
  void ubx(uint8_t b) {
    static constexpr uint8_t kHead[6] = {0xB5, 0x62, 0x01, 0x60, 16, 0};
    if (at_ < 6) {
      at_ = b == kHead[at_] ? uint8_t(at_ + 1) : uint8_t(b == kHead[0]);
      a_ = b_ = 0;
      if (at_ == 6)
        for (int i = 2; i < 6; ++i) {
          a_ = uint8_t(a_ + kHead[i]);
          b_ = uint8_t(b_ + a_);
        }
      return;
    }
    const uint8_t i = uint8_t(at_++ - 6);
    if (i < 16) {
      a_ = uint8_t(a_ + b);
      b_ = uint8_t(b_ + a_);
      if (i == 5) status_ = b;
    } else if (i == 16) {
      if (b != a_) at_ = 0;
    } else {
      if (b == b_) idle_ = status_ ? 0 : uint8_t(idle_ + 1);
      at_ = 0;
    }
  }

  GnssPort& port_;
  uint8_t settle_;
  State state_ = State::Asleep;
  bool want_ = false, heard_ = false, present_ = false, usable_ = false;
  uint8_t tries_ = 0, idle_ = 0, good_ = 0, sats_ = 0, at_ = 0, a_ = 0, b_ = 0, status_ = 0;
  uint16_t accM_ = 0;
  uint32_t sinceMs_ = 0, askedMs_ = 0, heardMs_ = 0, accMs_ = 0;
  char line_[100];
  size_t len_ = 0;
  NmeaUtc utc_{};
  GnssPosition pos_{};
};

}  // namespace rehber::poc
