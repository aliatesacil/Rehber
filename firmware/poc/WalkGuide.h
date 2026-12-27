#pragma once
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
// Follows a walking route on the watch itself (docs/architecture/YOL_TARIFI.md): the server draws the route once (packet
// "RBN1"), this decides from every position when the wearer has to turn, and to which side. No hardware, no network, no
// speech: PocRuntime plays the cue on the left or the right motor. Host test: tests/poc/walk_guide_test.cpp.
// The numbers are STARTING VALUES from simulated walks (position error 3-12 m); nobody has walked with it yet.
// It knows nothing of traffic, kerbs or obstacles, and no cue means "cross now".
namespace rehber::poc::walk {

enum class Kind : uint8_t { Shape = 0, Left = 1, Right = 2, Arrive = 4, Back = 5 };
constexpr bool isTurn(uint8_t k) { return k == uint8_t(Kind::Left) || k == uint8_t(Kind::Right) || k == uint8_t(Kind::Back); }

constexpr size_t kMaxPoints = 256;
constexpr size_t kHeadBytes = 12, kPointBytes = 9, kCrcBytes = 4;
constexpr size_t kMaxRouteBytes = kHeadBytes + kMaxPoints * kPointBytes + kCrcBytes;
constexpr float kMetresPerE7 = 0.0111194926644559f;   // one 1e-7 degree of latitude

inline float wrapDeg(float d) {   // -180 .. 180
  while (d > 180.0f) d -= 360.0f;
  while (d < -180.0f) d += 360.0f;
  return d;
}
inline float bearingDeg(float east, float north) {
  const float b = std::atan2(east, north) * 57.2957795f;
  return b < 0.0f ? b + 360.0f : b;
}

struct Xy {
  float x = 0, y = 0;   // metres east / north of the first point of the route
};
inline float dist(Xy a, Xy b) { return std::hypot(b.x - a.x, b.y - a.y); }

class Route {
 public:
  uint16_t count() const { return count_; }
  uint8_t kind(uint16_t i) const { return kind_[i]; }
  Xy xy(int32_t latE7, int32_t lonE7) const {
    return {float(int64_t(lonE7) - lon_[0]) * kMetresPerE7 * cos_, float(int64_t(latE7) - lat_[0]) * kMetresPerE7};
  }
  Xy at(uint16_t i) const { return xy(lat_[i], lon_[i]); }
  void clear() {   // where somebody walked is not kept
    count_ = 0;
    std::memset(lat_, 0, sizeof lat_);
    std::memset(lon_, 0, sizeof lon_);
    std::memset(kind_, 0, sizeof kind_);
  }

  // A packet that is not perfect changes nothing: the route that is being walked stays.
  static bool valid(const uint8_t* p, size_t n) {
    if (!p || n < kHeadBytes + 2 * kPointBytes + kCrcBytes || n > kMaxRouteBytes || std::memcmp(p, "RBN1", 4) != 0) return false;
    const size_t c = size_t(p[4]) | size_t(p[5]) << 8;
    if (p[6] || p[7] || c < 2 || c > kMaxPoints || n != kHeadBytes + c * kPointBytes + kCrcBytes) return false;
    const uint32_t len = u32(p + 8);
    if (len < 1 || len > 10000 || crc32(p, n - kCrcBytes) != u32(p + n - kCrcBytes)) return false;
    float cosLat = 1.0f;
    for (size_t i = 0; i < c; ++i) {
      const uint8_t* q = p + kHeadBytes + i * kPointBytes;
      const int32_t lat = int32_t(u32(q)), lon = int32_t(u32(q + 4));
      const uint8_t k = q[8];
      if (lat < -850000000 || lat > 850000000 || lon < -1800000000 || lon > 1800000000) return false;
      if (k != uint8_t(Kind::Shape) && k != uint8_t(Kind::Arrive) && !isTurn(k)) return false;
      if ((i == c - 1) != (k == uint8_t(Kind::Arrive)) || (i == 0 && k != uint8_t(Kind::Shape))) return false;
      if (i == 0) {
        cosLat = std::cos(float(lat) * 1e-7f * 0.01745329252f);
        continue;
      }
      const uint8_t* o = q - kPointBytes;
      const float north = float(int64_t(lat) - int32_t(u32(o))) * kMetresPerE7;
      const float east = float(int64_t(lon) - int32_t(u32(o + 4))) * kMetresPerE7 * cosLat;
      const float d = std::hypot(east, north);
      if (d < 0.5f || d > 2100.0f) return false;   // the contract says 1..2000 m; rounding on both sides
    }
    return true;
  }
  bool load(const uint8_t* p, size_t n) {
    if (!valid(p, n)) return false;
    count_ = uint16_t(p[4] | p[5] << 8);
    for (uint16_t i = 0; i < count_; ++i) {
      const uint8_t* q = p + kHeadBytes + size_t(i) * kPointBytes;
      lat_[i] = int32_t(u32(q));
      lon_[i] = int32_t(u32(q + 4));
      kind_[i] = q[8];
    }
    cos_ = std::cos(float(lat_[0]) * 1e-7f * 0.01745329252f);
    return true;
  }

  static uint32_t crc32(const uint8_t* p, size_t n) {
    uint32_t c = 0xFFFFFFFFu;
    for (size_t i = 0; i < n; ++i) {
      c ^= p[i];
      for (int b = 0; b < 8; ++b) c = (c >> 1) ^ ((c & 1u) ? 0xEDB88320u : 0u);
    }
    return ~c;
  }

 private:
  static uint32_t u32(const uint8_t* p) {
    return uint32_t(p[0]) | uint32_t(p[1]) << 8 | uint32_t(p[2]) << 16 | uint32_t(p[3]) << 24;
  }
  int32_t lat_[kMaxPoints] = {}, lon_[kMaxPoints] = {};
  uint8_t kind_[kMaxPoints] = {};
  uint16_t count_ = 0;
  float cos_ = 1.0f;
};

// One position, from the watch's own receiver or from the phone.
struct Fix {
  int32_t latE7 = 0, lonE7 = 0;
  float accM = 0;
  bool moving = false;    // speed and course below are real (receivers leave them empty at a standstill)
  float speedMps = 0, courseDeg = 0;
};

enum class Cue : uint8_t { None = 0, SoonLeft, SoonRight, Left, Right, OnWay, OffRoute, Weak, Arrived };

struct Tuning {
  float weakAccM = 25.0f;       // worse than this: no turn is told
  uint32_t weakAfterMs = 10000; // no position for this long: weak
  float soonM = 25.0f;          // "get ready" this far before the turn ...
  float soonLeadM = 7.0f;       // ... unless the turn itself is nearly due
  float turnMinM = 6.0f, turnMaxM = 12.0f;   // the turn is told this far before the corner, by the accuracy
  float offM = 25.0f;           // further from the route than this plus half the accuracy: off the route
  uint8_t offFixes = 5;
  uint32_t offMs = 6000;
  uint32_t offRepeatMs = 30000;
  float joinM = 12.0f;          // the route counts as reached this near to it
  float wrongDeg = 60.0f;       // walking this far away from the wanted direction ...
  uint8_t wrongFixes = 3;
  uint32_t againMs = 8000;      // ... is told at most this often
  float rightDeg = 35.0f;       // and this near to it is "on the way"
  uint8_t rightFixes = 3;
  float cornerM = 10.0f;        // no judgement of the direction this near to a corner
  float arriveMinM = 10.0f, arriveMaxM = 15.0f;
  uint32_t weakRepeatMs = 60000;   // not told again sooner than this ...
  uint32_t weakAgainMs = 180000;   // ... and while it lasts, this often: silence must not pass for guidance
};

class WalkGuide {
 public:
  explicit WalkGuide(Tuning t = {}) : t_(t) {}

  // False: the packet is broken, and a route that was being walked goes on.
  bool load(const uint8_t* p, size_t n, uint32_t nowMs) {
    if (!route_.load(p, n)) return false;
    active_ = true;
    arrived_ = joined_ = weak_ = weakTold_ = weakHere_ = off_ = false;
    seg_ = 0;
    t01_ = 0;
    turn_ = 0;
    corner_ = 0;
    haveCorner_ = false;
    turnSeen_ = offSeen_ = offFixes_ = wrongSeen_ = rightSeen_ = 0;
    offM_ = startOffM_ = 0;
    pending_ = Cue::None;
    wantOnWay_ = true;   // the first right step is confirmed too
    haveCourse_ = haveAnchor_ = haveFix_ = false;
    fixMs_ = saidMs_ = offToldMs_ = nowMs;
    everSaid_ = everOff_ = false;
    toldWeakMs_ = nowMs;
    nextTurn(1);
    return true;
  }
  void stop() {
    active_ = false;
    pending_ = Cue::None;
    route_.clear();
  }

  // Every new position, about once a second.
  void fix(const Fix& f, uint32_t nowMs) {
    if (!active_ || arrived_) return;
    if (!(f.accM > 0.0f) || f.accM > t_.weakAccM) return;   // checkWeak() speaks up when this lasts
    const uint32_t dt = haveFix_ ? uint32_t(nowMs - fixMs_) : 1000u;
    haveFix_ = true;
    fixMs_ = nowMs;
    if (weak_) {
      weak_ = false;
      wantOnWay_ = wantOnWay_ || weakHere_;   // "the position is back"
      haveAnchor_ = false;
      turnSeen_ = offSeen_ = wrongSeen_ = rightSeen_ = 0;
      if (pending_ == Cue::Weak) pending_ = Cue::None;
    }
    pos_ = route_.xy(f.latE7, f.lonE7);
    acc_ = f.accM;
    updateCourse(f, nowMs);
    match(dt);
    if (offM_ <= t_.joinM) joined_ = true;
    if (arrivedNow()) {
      arrived_ = true;
      pending_ = Cue::Arrived;
      return;
    }
    if (offRoute(nowMs)) return;
    turns(nowMs);
    direction(nowMs);
  }

  // What should be felt now. It stays until taken(): the motor may be busy, or a picture is being taken.
  Cue due(uint32_t nowMs) {
    checkWeak(nowMs);
    return pending_;
  }
  void taken(uint32_t nowMs) {
    if (pending_ == Cue::Left || pending_ == Cue::Right) {
      saidMs_ = nowMs;
      everSaid_ = true;
      wantOnWay_ = true;
      rightSeen_ = 0;
    } else if (pending_ == Cue::Weak) {
      weakTold_ = weakHere_ = true;
      toldWeakMs_ = nowMs;
    } else if (pending_ == Cue::OffRoute) {
      offToldMs_ = nowMs;
      everOff_ = true;
    }
    pending_ = Cue::None;
  }

  bool active() const { return active_; }
  bool arrived() const { return arrived_; }
  bool weak() const { return weak_; }
  uint32_t lostMs(uint32_t nowMs) const { return active_ ? uint32_t(nowMs - fixMs_) : 0u; }   // since the last good position
  bool offRoute() const { return off_; }
  float offsetM() const { return offM_; }
  // Metres along the route to the next turn (or the end).
  float toTurnM() const { return active_ ? along(turn_) : 0.0f; }
  float remainingM() const { return active_ ? along(uint16_t(route_.count() - 1)) : 0.0f; }
  uint8_t turnKind() const { return active_ ? route_.kind(turn_) : 0; }
  bool hasCourse() const { return haveCourse_; }
  float courseDeg() const { return course_; }

 private:
  Xy here() const {
    const Xy a = route_.at(seg_), b = route_.at(uint16_t(seg_ + 1));
    return {a.x + (b.x - a.x) * t01_, a.y + (b.y - a.y) * t01_};
  }
  // From the matched place to point i, along the route; negative when it lies behind.
  float along(uint16_t i) const {
    if (i <= seg_) {
      float d = dist(route_.at(seg_), here());
      for (uint16_t k = i; k < seg_; ++k) d += dist(route_.at(k), route_.at(uint16_t(k + 1)));
      return -d;
    }
    float d = dist(here(), route_.at(uint16_t(seg_ + 1)));
    for (uint16_t k = uint16_t(seg_ + 1); k < i; ++k) d += dist(route_.at(k), route_.at(uint16_t(k + 1)));
    return d;
  }
  void nextTurn(uint16_t from) {
    uint16_t i = from;
    while (i + 1 < route_.count() && !isTurn(route_.kind(i))) ++i;
    // The leg that leads to it limits how early it is told: two corners 15 m apart must not melt together.
    leg_ = 0;
    for (uint16_t k = haveCorner_ ? corner_ : 0; k < i; ++k) leg_ += dist(route_.at(k), route_.at(uint16_t(k + 1)));
    turn_ = i;
    soonDone_ = false;
    turnSeen_ = 0;
  }

  // The nearest place on the route that can have been reached since the last position. The window keeps a route that comes
  // back beside itself from being jumped over.
  void match(uint32_t dtMs) {
    const float ahead = std::fmin(40.0f + 2.0f * float(dtMs) * 1e-3f, 300.0f), back = 25.0f;
    float bestD = 1e9f, bestT = t01_;
    uint16_t best = seg_;
    const Xy from = here();
    float s = -dist(route_.at(seg_), from);   // where segment k begins, seen from the matched place
    uint16_t k = seg_;
    while (k > 0 && -s < back) {
      --k;
      s -= dist(route_.at(k), route_.at(uint16_t(k + 1)));
    }
    for (; k + 1 < route_.count(); ++k) {
      const Xy a = route_.at(k), b = route_.at(uint16_t(k + 1));
      const float len = dist(a, b);
      if (joined_ ? s > ahead : s > 300.0f) break;
      float t = ((pos_.x - a.x) * (b.x - a.x) + (pos_.y - a.y) * (b.y - a.y)) / (len * len);
      t = t < 0.0f ? 0.0f : t > 1.0f ? 1.0f : t;
      if (joined_) {   // stay inside the window
        const float lo = (-back - s) / len, hi = (ahead - s) / len;
        t = t < lo ? std::fmin(lo, 1.0f) : t > hi ? std::fmax(hi, 0.0f) : t;
      }
      const Xy q{a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t};
      const float d = dist(q, pos_);
      if (d < bestD - 0.01f) {
        bestD = d;
        best = k;
        bestT = t;
      }
      s += len;
    }
    seg_ = best;
    t01_ = bestT;
    offM_ = bestD;
  }

  // The way the wearer really goes: from the receiver, else from two places far enough apart.
  void updateCourse(const Fix& f, uint32_t nowMs) {
    if (f.moving && f.speedMps >= 0.5f && f.speedMps <= 4.0f) {
      if (haveCourse_ && uint32_t(nowMs - courseMs_) < 5000u) course_ = wrapDeg(course_ + 0.6f * wrapDeg(f.courseDeg - course_));
      else course_ = f.courseDeg;
      if (course_ < 0.0f) course_ += 360.0f;
      haveCourse_ = true;
      courseNew_ = true;
      courseMs_ = nowMs;
      haveAnchor_ = false;
      return;
    }
    courseNew_ = false;
    if (haveCourse_ && uint32_t(nowMs - courseMs_) > 15000u) haveCourse_ = false;   // stood still: may have turned round
    if (!haveAnchor_ || uint32_t(nowMs - anchorMs_) > 30000u) {
      anchor_ = pos_;
      anchorMs_ = nowMs;
      haveAnchor_ = true;
      return;
    }
    if (dist(anchor_, pos_) < std::fmax(8.0f, 1.5f * acc_)) return;
    course_ = bearingDeg(pos_.x - anchor_.x, pos_.y - anchor_.y);
    haveCourse_ = courseNew_ = true;
    courseMs_ = anchorMs_ = nowMs;
    anchor_ = pos_;
  }

  bool arrivedNow() const {
    const uint16_t end = uint16_t(route_.count() - 1);
    const float near = std::fmin(std::fmax(acc_, t_.arriveMinM), t_.arriveMaxM);
    return joined_ && along(end) <= near && dist(pos_, route_.at(end)) <= near + 5.0f;
  }

  bool offRoute(uint32_t nowMs) {
    // On the way to the route it is not lost: only when it gets clearly further away than it began.
    if (!joined_) {
      if (!offSeen_) {
        startOffM_ = offM_;
        offSeen_ = 1;
      }
      startOffM_ = std::fmin(startOffM_, offM_);
    }
    const float limit = t_.offM + acc_ * 0.5f + (joined_ ? 0.0f : startOffM_);
    if (offM_ <= limit) {
      if (joined_) offSeen_ = 0;
      offFixes_ = 0;
      off_ = false;
      if (pending_ == Cue::OffRoute) pending_ = Cue::None;
      return false;
    }
    if (offFixes_ == 0) offSinceMs_ = nowMs;
    if (offFixes_ < 255) ++offFixes_;
    if (offFixes_ >= t_.offFixes && uint32_t(nowMs - offSinceMs_) >= t_.offMs) {
      if (!off_) everOff_ = false;
      off_ = true;
      if (!everOff_ || uint32_t(nowMs - offToldMs_) >= t_.offRepeatMs) pending_ = Cue::OffRoute;
      else if (pending_ != Cue::OffRoute) pending_ = Cue::None;
    }
    return off_;
  }

  static Cue side(uint8_t kind) { return kind == uint8_t(Kind::Left) ? Cue::Left : Cue::Right; }

  void turns(uint32_t nowMs) {
    (void)nowMs;
    if (!isTurn(route_.kind(turn_)) || !joined_) return;
    const float a = along(turn_);
    const float now = std::fmin(std::fmin(std::fmax(acc_, t_.turnMinM), t_.turnMaxM), std::fmax(leg_ * 0.5f, 3.0f));
    if (a <= now) {
      if (++turnSeen_ < 2 && a > 0.0f) return;   // one position alone may be a jump
      const uint8_t k = route_.kind(turn_);
      corner_ = turn_;
      haveCorner_ = true;
      wrongSeen_ = rightSeen_ = 0;
      // Already round the corner (the positions came late): nothing to tell.
      const bool round = a < -t_.cornerM && haveCourse_ && std::fabs(wrapDeg(legBearing(turn_) - course_)) < t_.rightDeg;
      if (!round) pending_ = side(k);
      nextTurn(uint16_t(turn_ + 1));
      return;
    }
    turnSeen_ = 0;
    if (!soonDone_ && a <= t_.soonM && a > now + t_.soonLeadM) {
      soonDone_ = true;
      if (pending_ == Cue::None || pending_ == Cue::OnWay)
        pending_ = side(route_.kind(turn_)) == Cue::Left ? Cue::SoonLeft : Cue::SoonRight;
    }
  }

  // The direction of the route behind corner i, over its first metres.
  float legBearing(uint16_t i) const {
    const Xy a = route_.at(i);
    uint16_t k = uint16_t(i + 1);
    while (k + 1 < route_.count() && dist(a, route_.at(k)) < 10.0f && !isTurn(route_.kind(k))) ++k;
    const Xy b = route_.at(k);
    return bearingDeg(b.x - a.x, b.y - a.y);
  }

  // Is the wearer walking the right way? At the start nobody knows which way they face, and a corner can be missed.
  void direction(uint32_t nowMs) {
    if (!haveCourse_ || !courseNew_) return;
    if (haveCorner_) {
      const float d = dist(pos_, route_.at(corner_));
      if (d < t_.cornerM || (d < t_.turnMaxM + 5.0f && along(corner_) > 1.0f)) {   // still before the corner, or in it
        haveAnchor_ = false;   // a direction measured across a corner is neither the old one nor the new one
        return;
      }
    }
    if (isTurn(route_.kind(turn_)) && along(turn_) < t_.turnMaxM + 3.0f) return;
    float want;
    if (joined_) {
      const Xy a = route_.at(seg_), b = route_.at(uint16_t(seg_ + 1));
      // At the very end of a piece the next one counts: the place is matched to its corner until it is passed.
      if (t01_ >= 0.999f && seg_ + 2 < route_.count()) {
        const Xy c = route_.at(uint16_t(seg_ + 2));
        want = bearingDeg(c.x - b.x, c.y - b.y);
      } else {
        want = bearingDeg(b.x - a.x, b.y - a.y);
      }
    } else {
      const Xy q = here();
      want = bearingDeg(q.x - pos_.x, q.y - pos_.y);
    }
    const float rel = wrapDeg(want - course_);
    const int weight = haveAnchor_ ? 3 : 1;   // measured over 8 m and more, one direction is worth several of the receiver's
    if (std::fabs(rel) >= t_.wrongDeg) {
      rightSeen_ = 0;
      wrongSeen_ = uint8_t(std::min(int(wrongSeen_) + weight, 200));
      if (wrongSeen_ >= t_.wrongFixes && (!everSaid_ || uint32_t(nowMs - saidMs_) >= t_.againMs)) {
        // Nearly behind: always the same side, or noise would send the wearer to and fro.
        pending_ = std::fabs(rel) > 150.0f ? Cue::Right : rel < 0.0f ? Cue::Left : Cue::Right;
      }
      return;
    }
    wrongSeen_ = 0;
    if (std::fabs(rel) > t_.rightDeg) {
      rightSeen_ = 0;
      return;
    }
    rightSeen_ = uint8_t(std::min(int(rightSeen_) + weight, 200));
    // A turn that nobody has felt yet (the motor was busy) is out of date now.
    const bool late = pending_ == Cue::Left || pending_ == Cue::Right;
    if (rightSeen_ >= t_.rightFixes && (wantOnWay_ || late) && pending_ != Cue::SoonLeft && pending_ != Cue::SoonRight) {
      wantOnWay_ = false;
      pending_ = Cue::OnWay;
    }
  }

  void checkWeak(uint32_t nowMs) {
    if (!active_ || arrived_ || uint32_t(nowMs - fixMs_) < t_.weakAfterMs) return;
    if (!weak_) {
      weak_ = true;
      weakHere_ = false;
      pending_ = Cue::None;   // an old turn must not be told from an old place
    }
    if (!weakTold_ || uint32_t(nowMs - toldWeakMs_) >= (weakHere_ ? t_.weakAgainMs : t_.weakRepeatMs)) pending_ = Cue::Weak;
  }

  Tuning t_;
  Route route_;
  bool active_ = false, arrived_ = false, joined_ = false, weak_ = false, off_ = false;
  bool weakTold_ = false, weakHere_ = false;   // told on this route; told since the position was lost
  bool haveFix_ = false, haveCourse_ = false, courseNew_ = false, haveAnchor_ = false, haveCorner_ = false;
  bool soonDone_ = false, wantOnWay_ = false, everSaid_ = false, everOff_ = false;
  uint16_t seg_ = 0, turn_ = 0, corner_ = 0;
  uint8_t turnSeen_ = 0, offSeen_ = 0, offFixes_ = 0, wrongSeen_ = 0, rightSeen_ = 0;
  float t01_ = 0, leg_ = 0, offM_ = 0, startOffM_ = 0, acc_ = 0, course_ = 0;
  Xy pos_, anchor_;
  uint32_t fixMs_ = 0, courseMs_ = 0, anchorMs_ = 0, saidMs_ = 0, offSinceMs_ = 0, offToldMs_ = 0, toldWeakMs_ = 0;
  Cue pending_ = Cue::None;
};

}  // namespace rehber::poc::walk
