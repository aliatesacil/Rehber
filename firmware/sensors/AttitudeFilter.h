#pragma once
#include <cmath>
#include <cstdint>
// Wrist attitude from the MPU6050 gyro + accelerometer, without a magnetometer (pure C++17, no Arduino,
// no heap).
//
// Used by the glass-shard scan (docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md): each photo carries the
// camera's attitude (CameraMount.h) so the server can project shards onto the floor, and the haptic
// pointer (HapticPointer.h) follows the forearm's heading for ~20 s afterwards.
//
// Frames:
//   world: X = forward (heading zero, set by zeroHeading), Y = left, Z = up (right-handed).
//          Azimuth is clockwise-positive: right = +90 deg, az = atan2(-Y, X), range (-180, 180].
//          Elevation = asin(Z) of the unit vector.
//   body:  the MPU6050's own axes. The accelerometer measures specific force: at rest it reads +1 g
//          along the axis pointing up.
//
// Filter (Mahony-style complementary filter on a unit quaternion, body -> world):
//   1. Gyro: the bias-corrected rate is integrated exactly (axis-angle step per sample). Yaw comes only
//      from here; there is no magnetometer, so heading is relative to the last zeroHeading().
//   2. Tilt: the measured "up" (normalised accelerometer) is compared with the estimated up
//      (R^T * Z). The correction kp * (a x v) is perpendicular to the estimated up, so it fixes roll and
//      pitch only and never touches yaw. Its weight falls linearly from 1 at |a| = 1 g to 0 at
//      |a| = 1 g +- kAccGateMg: a walking wrist adds +-0.3 g, and the 1/kp (1 s) time constant averages
//      what is left. For kStartS after the gravity lock the gain is at least kStartKp, so a first
//      sample taken in motion is corrected quickly.
//   3. Gyro bias (all three axes) is learned only while still: |gyro - bias| < stillGyroDps and
//      ||a| - 1 g| < stillAccMg for at least stillHoldS. The samples of that hold window count too.
//      Until a first bias exists the gyro test is against the window's own mean (an MPU6050's
//      zero-rate offset can be up to +-20 deg/s, more than stillGyroDps), capped at kMaxZeroRateDps.
//      The estimate is a running average until biasTauS of still time has been seen, then a low-pass
//      with time constant biasTauS (tracks temperature drift).
//      Self-healing: if a learned bias is off by more than stillGyroDps (learned during a slow steady turn,
//      or a temperature step), still() could never match again. So a gyro that stays within
//      kRelearnGyroDps of its own mean for kRelearnS (with |a| near 1 g) replaces the bias with that mean.
//      Human motion is not that steady for that long; a wrist resting on a table or a lap is.
//   4. Gravity lock: the first sample with |a| within kLockGateMg of 1 g sets roll and pitch directly
//      (yaw = 0). ready() is true from then on.
//
// Limits (simulated, tests/media/attitude_pointer_test.cpp; not measured on the wrist): heading drift is
// set by the residual bias after the last still period plus the gyro's scale error (MPU6050: +-3 %, i.e.
// up to ~3 deg per 90 deg turn), which no amount of stillness removes. Keep heading-only uses short
// (the pointer runs 20 s) and re-zero at each scan.
namespace rehber::sensors {

struct Vec3f {
  float x = 0, y = 0, z = 0;
};

struct Mat3f {
  float m[3][3] = {};  // row-major: m[row][col]

  static Mat3f identity() {
    Mat3f r;
    r.m[0][0] = r.m[1][1] = r.m[2][2] = 1.0f;
    return r;
  }
  Vec3f operator*(const Vec3f& v) const {
    return Vec3f{m[0][0] * v.x + m[0][1] * v.y + m[0][2] * v.z,
                 m[1][0] * v.x + m[1][1] * v.y + m[1][2] * v.z,
                 m[2][0] * v.x + m[2][1] * v.y + m[2][2] * v.z};
  }
  Mat3f operator*(const Mat3f& o) const {
    Mat3f r;
    for (int i = 0; i < 3; ++i)
      for (int j = 0; j < 3; ++j) r.m[i][j] = m[i][0] * o.m[0][j] + m[i][1] * o.m[1][j] + m[i][2] * o.m[2][j];
    return r;
  }
  Mat3f transposed() const {
    Mat3f r;
    for (int i = 0; i < 3; ++i)
      for (int j = 0; j < 3; ++j) r.m[i][j] = m[j][i];
    return r;
  }
};

// Small vector helpers shared by AttitudeFilter.h and CameraMount.h (not part of the public API).
namespace attitude_detail {
constexpr float kDegToRad = 0.017453292519943295f;
constexpr float kRadToDeg = 57.29577951308232f;

inline Vec3f add(const Vec3f& a, const Vec3f& b) { return Vec3f{a.x + b.x, a.y + b.y, a.z + b.z}; }
inline Vec3f sub(const Vec3f& a, const Vec3f& b) { return Vec3f{a.x - b.x, a.y - b.y, a.z - b.z}; }
inline Vec3f scale(const Vec3f& a, float s) { return Vec3f{a.x * s, a.y * s, a.z * s}; }
inline float dot(const Vec3f& a, const Vec3f& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline Vec3f cross(const Vec3f& a, const Vec3f& b) {
  return Vec3f{a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
inline float norm(const Vec3f& a) { return std::sqrt(dot(a, a)); }
inline bool finite(const Vec3f& a) { return std::isfinite(a.x) && std::isfinite(a.y) && std::isfinite(a.z); }
inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

// Wrap to (-180, 180].
inline float wrapDeg(float d) {
  if (!std::isfinite(d)) return 0.0f;
  if (d > 180.0f || d <= -180.0f) d = std::fmod(d, 360.0f);
  if (d > 180.0f) d -= 360.0f;
  if (d <= -180.0f) d += 360.0f;
  return d;
}

// Clockwise-positive azimuth of a world vector's horizontal projection; 0 when (nearly) vertical.
inline float azimuthOf(const Vec3f& w) {
  const float n = norm(w);
  const float h = std::sqrt(w.x * w.x + w.y * w.y);
  if (!(n > 0.0f) || !(h > 0.02f * n)) return 0.0f;  // within ~1.1 deg of vertical
  return wrapDeg(std::atan2(-w.y, w.x) * kRadToDeg);
}

inline float elevationOf(const Vec3f& w) {
  const float n = norm(w);
  if (!(n > 0.0f)) return 0.0f;
  return std::asin(clampf(w.z / n, -1.0f, 1.0f)) * kRadToDeg;
}
}  // namespace attitude_detail

class AttitudeFilter {
 public:
  struct Config {
    float kp = 1.0f;            // tilt correction gain [rad/s per unit error]; time constant 1/kp s
    float stillGyroDps = 3.0f;  // still: |gyro - bias| below this ...
    float stillAccMg = 40.0f;   // ... and ||a| - 1 g| below this ...
    float stillHoldS = 0.4f;    // ... for at least this long
    float biasTauS = 2.0f;      // bias low-pass time constant (and running-average span at start)
  };

  static constexpr float kOneGMg = 1000.0f;
  static constexpr float kAccGateMg = 250.0f;      // tilt correction weight reaches 0 at 1 g +- this
  static constexpr float kLockGateMg = 300.0f;     // gravity lock needs |a| within this of 1 g
  static constexpr float kMaxDtS = 0.2f;           // longer gaps are integrated as this (heading is lost)
  static constexpr float kMaxZeroRateDps = 30.0f;  // first bias: still window mean must be below this
  static constexpr float kStartS = 1.0f;           // after the gravity lock: faster tilt correction ...
  static constexpr float kStartKp = 5.0f;          // ... with at least this gain
  static constexpr float kRelearnS = 4.0f;         // replace a learned bias after this long steady ...
  static constexpr float kRelearnGyroDps = 1.0f;   // ... within this of its own mean (see 3.)

  AttitudeFilter() { reset(); }

  void setConfig(const Config& c) {
    cfg_ = c;
    const Config d{};
    if (!(std::isfinite(cfg_.kp) && cfg_.kp >= 0.0f)) cfg_.kp = d.kp;
    if (!(std::isfinite(cfg_.stillGyroDps) && cfg_.stillGyroDps > 0.0f)) cfg_.stillGyroDps = d.stillGyroDps;
    if (!(std::isfinite(cfg_.stillAccMg) && cfg_.stillAccMg > 0.0f)) cfg_.stillAccMg = d.stillAccMg;
    if (!(std::isfinite(cfg_.stillHoldS) && cfg_.stillHoldS >= 0.0f)) cfg_.stillHoldS = d.stillHoldS;
    if (!(std::isfinite(cfg_.biasTauS) && cfg_.biasTauS > 0.0f)) cfg_.biasTauS = d.biasTauS;
  }
  const Config& config() const { return cfg_; }

  // Power-on state: no gravity lock, identity attitude, no learned bias. At a scan start use
  // zeroHeading() instead; reset() forgets the bias and needs another still period.
  void reset() {
    qw_ = 1.0f;
    qx_ = qy_ = qz_ = 0.0f;
    ready_ = false;
    sinceLockS_ = 0.0f;
    bias_ = Vec3f{};
    biasWeightS_ = 0.0f;
    still_ = false;
    winS_ = 0.0f;
    winN_ = 0;
    winSum_ = Vec3f{};
    rlS_ = 0.0f;
    rlN_ = 0;
    rlSum_ = Vec3f{};
  }

  // accMg: specific force [mg]; gyroDps: angular rate [deg/s], both in the IMU body frame.
  // dtS: time since the previous sample, clamped to [0, kMaxDtS]. Feed every IMU sample (>= 50 Hz).
  // Non-finite samples are ignored.
  void update(const Vec3f& accMg, const Vec3f& gyroDps, float dtS) {
    using namespace attitude_detail;
    if (!finite(accMg) || !finite(gyroDps)) return;
    const float dt = std::isfinite(dtS) ? clampf(dtS, 0.0f, kMaxDtS) : 0.0f;
    const float an = norm(accMg);
    trackStill(an, gyroDps, dt);

    if (!ready_) {
      if (std::fabs(an - kOneGMg) <= kLockGateMg) lockGravity(scale(accMg, 1.0f / an));
      return;
    }
    if (!(dt > 0.0f)) return;
    sinceLockS_ += dt;

    Vec3f w = scale(sub(gyroDps, bias_), kDegToRad);  // rad/s
    const float dev = std::fabs(an - kOneGMg);
    if (dev < kAccGateMg && an > 0.0f) {
      const Vec3f e = cross(scale(accMg, 1.0f / an), upInBody());
      float k = cfg_.kp;
      if (sinceLockS_ < kStartS && k < kStartKp) k = kStartKp;
      w = add(w, scale(e, k * (1.0f - dev / kAccGateMg)));
    }
    rotateBody(w, dt);
  }

  bool ready() const { return ready_; }
  bool still() const { return still_; }
  bool biasLearned() const { return biasWeightS_ > 0.0f; }  // at least one still period seen

  // Columns = body x, y, z axes in world coordinates.
  Mat3f bodyToWorld() const {
    const float w = qw_, x = qx_, y = qy_, z = qz_;
    Mat3f r;
    r.m[0][0] = 1.0f - 2.0f * (y * y + z * z);
    r.m[0][1] = 2.0f * (x * y - w * z);
    r.m[0][2] = 2.0f * (x * z + w * y);
    r.m[1][0] = 2.0f * (x * y + w * z);
    r.m[1][1] = 1.0f - 2.0f * (x * x + z * z);
    r.m[1][2] = 2.0f * (y * z - w * x);
    r.m[2][0] = 2.0f * (x * z - w * y);
    r.m[2][1] = 2.0f * (y * z + w * x);
    r.m[2][2] = 1.0f - 2.0f * (x * x + y * y);
    return r;
  }

  // Azimuth of a body axis' horizontal projection (clockwise-positive, (-180, 180]); 0 if the axis is
  // within ~1 deg of vertical.
  float azimuthDeg(const Vec3f& bodyAxis) const { return attitude_detail::azimuthOf(bodyToWorld() * bodyAxis); }
  float elevationDeg(const Vec3f& bodyAxis) const {
    return attitude_detail::elevationOf(bodyToWorld() * bodyAxis);
  }

  // Rotate the world frame about Z so that this body axis' azimuth is 0 now (scan start: "12 o'clock").
  // Tilt is unchanged. A (nearly) vertical axis leaves the heading as it is.
  void zeroHeading(const Vec3f& bodyAxis) {
    const float half = 0.5f * azimuthDeg(bodyAxis) * attitude_detail::kDegToRad;
    // q = qz(az) * q: turning the world counter-clockwise by az brings the axis to azimuth 0.
    const float cw = std::cos(half), sz = std::sin(half);
    const float w = cw * qw_ - sz * qz_;
    const float x = cw * qx_ - sz * qy_;
    const float y = cw * qy_ + sz * qx_;
    const float z = cw * qz_ + sz * qw_;
    setNormalised(w, x, y, z);
  }

  Vec3f gyroBiasDps() const { return bias_; }

 private:
  // Estimated "up" (world Z) in body coordinates: third row of bodyToWorld().
  Vec3f upInBody() const {
    return Vec3f{2.0f * (qx_ * qz_ - qw_ * qy_), 2.0f * (qy_ * qz_ + qw_ * qx_),
                 1.0f - 2.0f * (qx_ * qx_ + qy_ * qy_)};
  }

  // Roll/pitch from the measured up vector u (unit, body frame), yaw = 0: R = Ry(pitch) * Rx(roll),
  // whose third row is (-sin p, cos p sin r, cos p cos r) = u.
  void lockGravity(const Vec3f& u) {
    const float roll = std::atan2(u.y, u.z);
    const float pitch = std::atan2(-u.x, std::sqrt(u.y * u.y + u.z * u.z));
    const float cr = std::cos(0.5f * roll), sr = std::sin(0.5f * roll);
    const float cp = std::cos(0.5f * pitch), sp = std::sin(0.5f * pitch);
    // qy(pitch) * qx(roll)
    setNormalised(cp * cr, cp * sr, sp * cr, -sp * sr);
    ready_ = true;
    sinceLockS_ = 0.0f;
  }

  // q = q * exp(w dt / 2): body-frame rate, exact for a rate held constant over the step.
  void rotateBody(const Vec3f& w, float dt) {
    const float wn = attitude_detail::norm(w);
    if (!(wn > 1e-9f)) return;
    const float half = 0.5f * wn * dt;
    const float c = std::cos(half), s = std::sin(half) / wn;
    const float bx = w.x * s, by = w.y * s, bz = w.z * s;
    const float nw = qw_ * c - qx_ * bx - qy_ * by - qz_ * bz;
    const float nx = qw_ * bx + qx_ * c + qy_ * bz - qz_ * by;
    const float ny = qw_ * by - qx_ * bz + qy_ * c + qz_ * bx;
    const float nz = qw_ * bz + qx_ * by - qy_ * bx + qz_ * c;
    setNormalised(nw, nx, ny, nz);
  }

  // Keeps the previous attitude if the new one is not a usable quaternion (NaN guard).
  void setNormalised(float w, float x, float y, float z) {
    const float n = std::sqrt(w * w + x * x + y * y + z * z);
    if (!std::isfinite(n) || !(n > 1e-6f)) return;
    const float inv = 1.0f / n;
    qw_ = w * inv;
    qx_ = x * inv;
    qy_ = y * inv;
    qz_ = z * inv;
  }

  void trackStill(float accNormMg, const Vec3f& gyro, float dt) {
    using namespace attitude_detail;
    const bool accOk = std::fabs(accNormMg - kOneGMg) < cfg_.stillAccMg;
    bool gyroOk;
    if (biasLearned()) {
      gyroOk = norm(sub(gyro, bias_)) < cfg_.stillGyroDps;
    } else {
      const Vec3f ref = winN_ > 0 ? scale(winSum_, 1.0f / float(winN_)) : gyro;
      gyroOk = norm(sub(gyro, ref)) < cfg_.stillGyroDps && norm(ref) < kMaxZeroRateDps;
    }
    if (!(accOk && gyroOk)) {
      still_ = false;
      winS_ = 0.0f;
      winN_ = 0;
      winSum_ = Vec3f{};
      trackRelearn(accOk, gyro, dt);
      return;
    }
    rlS_ = 0.0f;  // matches the bias: nothing to relearn
    rlN_ = 0;
    rlSum_ = Vec3f{};
    winS_ += dt;
    if (winN_ < 0xFFFFu) {
      ++winN_;
      winSum_ = add(winSum_, gyro);
    }
    if (!still_) {
      if (winS_ >= cfg_.stillHoldS && winS_ > 0.0f) {
        still_ = true;
        foldBias(scale(winSum_, 1.0f / float(winN_)), winS_);  // the whole hold window counts
      }
    } else if (dt > 0.0f) {
      foldBias(gyro, dt);
    }
  }

  // Steady but not still around the learned bias for kRelearnS: the bias is wrong, take the new mean.
  void trackRelearn(bool accOk, const Vec3f& gyro, float dt) {
    using namespace attitude_detail;
    if (biasLearned()) {
      const Vec3f mean = rlN_ > 0 ? scale(rlSum_, 1.0f / float(rlN_)) : gyro;
      if (accOk && norm(sub(gyro, mean)) < kRelearnGyroDps && norm(mean) < kMaxZeroRateDps) {
        rlS_ += dt;
        if (rlN_ < 0xFFFFu) {
          ++rlN_;
          rlSum_ = add(rlSum_, gyro);
        }
        if (rlS_ < kRelearnS) return;
        const Vec3f nb = scale(rlSum_, 1.0f / float(rlN_));
        if (finite(nb)) {
          bias_ = nb;
          biasWeightS_ = rlS_ < cfg_.biasTauS ? rlS_ : cfg_.biasTauS;
          still_ = true;
        }
      }
    }
    rlS_ = 0.0f;
    rlN_ = 0;
    rlSum_ = Vec3f{};
  }

  // Running average until biasTauS of still time, then a first-order low-pass with that time constant.
  void foldBias(const Vec3f& sample, float weightS) {
    float w = biasWeightS_ + weightS;
    if (w > cfg_.biasTauS) w = cfg_.biasTauS;
    float alpha = weightS / w;
    if (alpha > 1.0f) alpha = 1.0f;
    const Vec3f nb = attitude_detail::add(bias_, attitude_detail::scale(attitude_detail::sub(sample, bias_), alpha));
    if (!attitude_detail::finite(nb)) return;
    bias_ = nb;
    biasWeightS_ = w;
  }

  Config cfg_{};
  float qw_ = 1.0f, qx_ = 0.0f, qy_ = 0.0f, qz_ = 0.0f;  // body -> world
  bool ready_ = false;
  float sinceLockS_ = 0.0f;
  Vec3f bias_{};
  float biasWeightS_ = 0.0f;
  bool still_ = false;
  float winS_ = 0.0f;   // current still-candidate window
  uint16_t winN_ = 0;
  Vec3f winSum_{};
  float rlS_ = 0.0f;    // relearn window (steady, not still around the bias)
  uint16_t rlN_ = 0;
  Vec3f rlSum_{};
};

}  // namespace rehber::sensors
