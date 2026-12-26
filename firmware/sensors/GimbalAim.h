#pragma once
#include <cmath>
#include <cstdint>
#include "AttitudeFilter.h"
#include "CameraMount.h"
// Two-axis camera aiming: holds the camera on a spot (a label's text, later a face) while the wrist moves
// (pure C++17, no Arduino, no heap). Design and simulated results: docs/architecture/COK_EKSENLI_KAMERA.md.
//
// Why two axes: a pointing direction has two degrees of freedom, so two servo axes can aim the optical axis
// anywhere inside their range. A third axis would only turn the picture about the optical axis; the OCR
// server already reads rotated text, so it buys nothing for reading.
//
// Mount (all vectors in the IMU body frame, servo angles 0):
//   opticalAxis, imageRight  camera +z and +x (OpenCV: x image right, y image down, z out of the lens)
//   innerAxis                the PoC's existing drum (tilt). It is carried by the outer axis.
//   outerAxis                new: rolls the drum (and the camera) about the forearm; fixed to the case.
// The inner axis is used made perpendicular to the optical axis; the outer axis must be perpendicular to both,
// only its sign is taken from the configuration (a servo mounted the other way round = the opposite vector).
// Camera -> body = R(outer, a) * R(inner, b) * M0, M0 from opticalAxis / imageRight (CameraMount.h).
//
// Inverse kinematics: with e1 = inner axis, e3 = optical axis, e2 = e3 x e1, the optical axis after
// (a about e2, b about e1) is (sin a cos b, -sin b, cos a cos b) in (e1, e2, e3). So a = atan2(d1, d3) and,
// once a is clamped to its range, the best b for that a comes from the target rotated back by -a:
// b = atan2(-d2, sin a d1 + cos a d3). With one axis a is 0; with none both are 0. residualDeg is what the
// servos cannot reach (range limits, missing axes).
//
// Controller (GimbalAim), once per IMU sample (50 Hz on the PoC):
//   lock()              the target = where the camera looks now (world frame of the AttitudeFilter).
//   lockOnImagePoint()  the server found the text centre at (cx, cy) in a frame: the target becomes that ray,
//                       taken through the camera -> world pose recorded when that frame was captured (not the
//                       pose now: the answer comes ~1 s later and the wrist has moved since).
//   update()            target -> body frame -> inverse kinematics -> slew-limited servo commands. A command
//                       only starts moving when it is more than deadbandDeg off (no servo buzz from IMU noise)
//                       and then runs until it arrives.
//   steady()            the commands have moved slower than steadyRateDps and the aim has been within
//                       steadyErrDeg for steadyS: a frame taken now is neither smeared by the servo nor off target.
//
// Limits (model, tests/media/gimbal_aim_test.cpp; not measured on a wrist):
//  - The IMU sees rotation only. Wrist translation moves the text in the image (2 cm at 25 cm ~ 4.6 deg); only
//    lockOnImagePoint() can correct that.
//  - 50 Hz IMU, one 20 ms servo pulse of latency and SG90 speed: slow wrist drift is cancelled, 8-11 Hz tremor
//    is not (the servo cannot follow it and it does not try: deadband).
//  - Heading comes from the gyro alone (no magnetometer); keep each lock to seconds, as the glass scan does.
//  - Commands are not servo positions: the SG90 has no feedback. steady() bridges the gap with a rate limit.
namespace rehber::sensors {

struct GimbalMountConfig {
  Vec3f opticalAxis{0, 0, 1};  // camera +z in body frame at both servo angles 0
  Vec3f imageRight{1, 0, 0};   // camera +x in body frame at both servo angles 0
  Vec3f innerAxis{1, 0, 0};    // tilt (the drum); +angle = right-hand rule
  Vec3f outerAxis{0, 1, 0};    // roll about the forearm; +angle = right-hand rule
  float innerMinDeg = -45.0f, innerMaxDeg = 45.0f;
  float outerMinDeg = -45.0f, outerMaxDeg = 45.0f;
  float hfovDeg = 54.0f, vfovDeg = 41.0f;
};

namespace gimbal_detail {
using namespace attitude_detail;

// Rodrigues rotation about a (normalised here) axis; identity for a degenerate axis or angle.
inline Mat3f rotationAbout(const Vec3f& axis, float deg) {
  const float n = norm(axis);
  if (!finite(axis) || !(n > 1e-6f) || !std::isfinite(deg) || deg == 0.0f) return Mat3f::identity();
  const Vec3f k = scale(axis, 1.0f / n);
  const float th = deg * kDegToRad, c = std::cos(th), s = std::sin(th), t = 1.0f - c;
  Mat3f r;
  r.m[0][0] = c + t * k.x * k.x;
  r.m[0][1] = t * k.x * k.y - s * k.z;
  r.m[0][2] = t * k.x * k.z + s * k.y;
  r.m[1][0] = t * k.y * k.x + s * k.z;
  r.m[1][1] = c + t * k.y * k.y;
  r.m[1][2] = t * k.y * k.z - s * k.x;
  r.m[2][0] = t * k.z * k.x - s * k.y;
  r.m[2][1] = t * k.z * k.y + s * k.x;
  r.m[2][2] = c + t * k.z * k.z;
  return r;
}

// Right-handed working frame of the mount: e1 = inner axis, e3 = optical axis, e2 = e3 x e1; outerSign says
// whether the configured outer axis is +e2 or -e2.
struct Basis {
  Vec3f e1, e2, e3;
  float outerSign;
};
inline Basis basisOf(const GimbalMountConfig& g) {
  Basis b{};
  Vec3f z = g.opticalAxis;
  float n = norm(z);
  if (!finite(z) || !(n > 1e-6f)) {
    z = Vec3f{0, 0, 1};
    n = 1.0f;
  }
  b.e3 = scale(z, 1.0f / n);
  Vec3f x = finite(g.innerAxis) ? g.innerAxis : Vec3f{1, 0, 0};
  x = sub(x, scale(b.e3, dot(x, b.e3)));
  n = norm(x);
  if (!(n > 1e-3f)) {  // inner axis along the optical axis: no tilt possible; pick any perpendicular one
    const Vec3f e = std::fabs(b.e3.x) < 0.9f ? Vec3f{1, 0, 0} : Vec3f{0, 1, 0};
    x = sub(e, scale(b.e3, dot(e, b.e3)));
    n = norm(x);
  }
  b.e1 = scale(x, 1.0f / n);
  b.e2 = cross(b.e3, b.e1);
  b.outerSign = finite(g.outerAxis) && dot(g.outerAxis, b.e2) < 0.0f ? -1.0f : 1.0f;
  return b;
}

inline float clampRange(float v, float lo, float hi) {
  if (!std::isfinite(lo)) lo = -45.0f;
  if (!std::isfinite(hi)) hi = 45.0f;
  if (lo > hi) {
    const float t = lo;
    lo = hi;
    hi = t;
  }
  return clampf(v, lo, hi);
}

// Angle between two vectors, accurate near 0 (atan2 of |cross| and dot rather than acos).
inline float angleBetweenDeg(const Vec3f& a, const Vec3f& b) {
  const float s = norm(cross(a, b)), c = dot(a, b);
  if (!std::isfinite(s) || !std::isfinite(c)) return 180.0f;
  return std::atan2(s, c) * kRadToDeg;
}
}  // namespace gimbal_detail

// Camera -> body for servo angles (outer, inner). Columns = camera x, y, z in the body frame.
inline Mat3f gimbalCameraToBody(const GimbalMountConfig& g, float outerDeg, float innerDeg) {
  using namespace gimbal_detail;
  const Basis b = basisOf(g);
  CameraMountConfig c;
  c.opticalAxis = b.e3;
  c.imageRight = g.imageRight;
  c.drumAxis = b.e1;
  return rotationAbout(scale(b.e2, b.outerSign), outerDeg) * cameraToBody(c, innerDeg);
}

struct AimSolution {
  float outerDeg = 0.0f, innerDeg = 0.0f;  // within the configured ranges
  float residualDeg = 180.0f;              // angle left between the optical axis and the target; 180 = bad input
  bool reachable = false;                  // residual within kReachDeg
};
constexpr float kReachDeg = 0.1f;

// Servo angles that point the optical axis as close as possible to dirBody (body frame, any length), using
// `axes` servo axes: 2 = both, 1 = the inner (drum) only, 0 = none (fixed camera). Non-finite or zero
// directions give 0 / 0, residual 180, not reachable.
inline AimSolution solveAim(const GimbalMountConfig& g, const Vec3f& dirBody, uint8_t axes) {
  using namespace gimbal_detail;
  AimSolution s;
  const float n = norm(dirBody);
  if (!finite(dirBody) || !(n > 1e-6f)) return s;
  const Vec3f d = scale(dirBody, 1.0f / n);
  const Basis b = basisOf(g);
  const float d1 = dot(d, b.e1), d2 = dot(d, b.e2), d3 = dot(d, b.e3);

  float a = 0.0f;  // radians about +e2
  if (axes >= 2) {
    s.outerDeg = clampRange(b.outerSign * std::atan2(d1, d3) * kRadToDeg, g.outerMinDeg, g.outerMaxDeg);
    a = b.outerSign * s.outerDeg * kDegToRad;
  }
  const float ca = std::cos(a), sa = std::sin(a);
  float bb = 0.0f;  // radians about e1
  if (axes >= 1) {
    s.innerDeg = clampRange(std::atan2(-d2, sa * d1 + ca * d3) * kRadToDeg, g.innerMinDeg, g.innerMaxDeg);
    bb = s.innerDeg * kDegToRad;
  }
  const float cb = std::cos(bb);
  const Vec3f reached{sa * cb, -std::sin(bb), ca * cb};
  s.residualDeg = angleBetweenDeg(reached, Vec3f{d1, d2, d3});
  s.reachable = s.residualDeg <= kReachDeg;
  return s;
}

class GimbalAim {
 public:
  struct Config {
    uint8_t axes = 2;             // 2 = both servos, 1 = drum only (today's PoC), 0 = fixed camera
    float maxRateDps = 300.0f;    // command slew limit; an SG90 turns ~500-600 deg/s unloaded at 4.8-6 V
    float deadbandDeg = 0.7f;     // a resting command moves only when it is this far off (SG90 deadband ~0.9)
    float steadyRateDps = 20.0f;  // steady(): commands slower than this ...
    float steadyErrDeg = 2.0f;    // ... aim error below this ...
    float steadyS = 0.10f;        // ... for at least this long
  };
  static constexpr float kArriveDeg = 0.05f;  // a moving command stops this close to its goal
  static constexpr float kMaxDtS = 0.2f;

  void setMount(const GimbalMountConfig& m) {
    mount_ = m;
    const GimbalMountConfig d{};
    if (!(std::isfinite(mount_.hfovDeg) && mount_.hfovDeg > 1.0f && mount_.hfovDeg < 179.0f)) mount_.hfovDeg = d.hfovDeg;
    if (!(std::isfinite(mount_.vfovDeg) && mount_.vfovDeg > 1.0f && mount_.vfovDeg < 179.0f)) mount_.vfovDeg = d.vfovDeg;
  }
  void setConfig(const Config& c) {
    cfg_ = c;
    const Config d{};
    if (cfg_.axes > 2) cfg_.axes = 2;
    if (!(std::isfinite(cfg_.maxRateDps) && cfg_.maxRateDps > 0.0f)) cfg_.maxRateDps = d.maxRateDps;
    if (!(std::isfinite(cfg_.deadbandDeg) && cfg_.deadbandDeg >= 0.0f)) cfg_.deadbandDeg = d.deadbandDeg;
    if (!(std::isfinite(cfg_.steadyRateDps) && cfg_.steadyRateDps >= 0.0f)) cfg_.steadyRateDps = d.steadyRateDps;
    if (!(std::isfinite(cfg_.steadyErrDeg) && cfg_.steadyErrDeg >= 0.0f)) cfg_.steadyErrDeg = d.steadyErrDeg;
    if (!(std::isfinite(cfg_.steadyS) && cfg_.steadyS >= 0.0f)) cfg_.steadyS = d.steadyS;
  }
  const GimbalMountConfig& mount() const { return mount_; }
  const Config& config() const { return cfg_; }

  // Hold what the camera looks at now (the READ press). False until the attitude filter has its gravity lock.
  bool lock(const AttitudeFilter& att) {
    if (!att.ready()) return false;
    return setTarget(cameraToWorld(att) * Vec3f{0, 0, 1});
  }

  // The server found the text centre at (cx, cy) (0..1, x right, y down) in a frame captured with camera -> world
  // `camToWorldAtCapture` (cameraToWorld() when that frame was taken). Bad input changes nothing.
  bool lockOnImagePoint(const Mat3f& camToWorldAtCapture, float cx, float cy) {
    if (!(std::isfinite(cx) && std::isfinite(cy)) || cx < 0.0f || cx > 1.0f || cy < 0.0f || cy > 1.0f) return false;
    using attitude_detail::kDegToRad;
    const float tx = std::tan(0.5f * mount_.hfovDeg * kDegToRad), ty = std::tan(0.5f * mount_.vfovDeg * kDegToRad);
    return setTarget(camToWorldAtCapture * Vec3f{(cx - 0.5f) * 2.0f * tx, (cy - 0.5f) * 2.0f * ty, 1.0f});
  }

  // Back to the centre (0, 0) at the slew rate.
  void unlock() {
    locked_ = false;
    reachable_ = true;
    errorDeg_ = 0.0f;
  }

  // Once per IMU sample, after AttitudeFilter::update(). dtS = time since the previous call.
  void update(const AttitudeFilter& att, float dtS) {
    using namespace attitude_detail;
    const float dt = std::isfinite(dtS) ? clampf(dtS, 0.0f, kMaxDtS) : 0.0f;
    float wantO = 0.0f, wantI = 0.0f;
    const bool aiming = locked_ && att.ready();
    if (aiming) {
      const AimSolution s = solveAim(mount_, att.bodyToWorld().transposed() * target_, cfg_.axes);
      wantO = s.outerDeg;
      wantI = s.innerDeg;
      reachable_ = s.reachable;
    }
    const float stepMax = cfg_.maxRateDps * dt;
    const float dO = moveAxis(outer_, movingO_, wantO, stepMax);
    const float dI = moveAxis(inner_, movingI_, wantI, stepMax);
    errorDeg_ = aiming ? gimbal_detail::angleBetweenDeg(cameraToWorld(att) * Vec3f{0, 0, 1}, target_) : 0.0f;

    const float moved = std::fabs(dO) > std::fabs(dI) ? std::fabs(dO) : std::fabs(dI);
    const bool fast = dt > 0.0f ? moved > cfg_.steadyRateDps * dt : moved > 0.0f;
    if (fast || errorDeg_ > cfg_.steadyErrDeg) {
      steadyForS_ = 0.0f;
    } else {
      steadyForS_ += dt;
    }
  }

  bool locked() const { return locked_; }
  float outerDeg() const { return outer_; }  // commands (send these to the servos)
  float innerDeg() const { return inner_; }
  float errorDeg() const { return errorDeg_; }       // commanded optical axis vs target (0 when not locked)
  bool reachable() const { return reachable_; }      // false: the target is outside the servo range
  bool steady() const { return steadyForS_ >= cfg_.steadyS; }
  Vec3f targetWorld() const { return target_; }
  // Camera -> world at the commanded angles: record it with each frame (the pose tag for lockOnImagePoint).
  Mat3f cameraToWorld(const AttitudeFilter& att) const {
    return att.bodyToWorld() * gimbalCameraToBody(mount_, outer_, inner_);
  }

 private:
  bool setTarget(const Vec3f& w) {
    const float n = attitude_detail::norm(w);
    if (!attitude_detail::finite(w) || !(n > 1e-6f)) return false;
    target_ = attitude_detail::scale(w, 1.0f / n);
    locked_ = true;
    return true;
  }

  // Returns the change applied to cmd.
  float moveAxis(float& cmd, bool& moving, float want, float stepMax) const {
    const float e = want - cmd;
    if (!moving && std::fabs(e) > cfg_.deadbandDeg) moving = true;
    if (!moving) return 0.0f;
    const float delta = attitude_detail::clampf(e, -stepMax, stepMax);
    cmd += delta;
    if (std::fabs(want - cmd) < kArriveDeg) moving = false;
    return delta;
  }

  GimbalMountConfig mount_{};
  Config cfg_{};
  Vec3f target_{0, 0, 1};
  bool locked_ = false;
  bool reachable_ = true;
  float outer_ = 0.0f, inner_ = 0.0f;
  bool movingO_ = false, movingI_ = false;
  float errorDeg_ = 0.0f;
  float steadyForS_ = 0.0f;
};

}  // namespace rehber::sensors
