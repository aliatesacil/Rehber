#pragma once
#include <cmath>
#include <cstdint>
#include "AttitudeFilter.h"
// Camera attitude for the glass-shard scan (pure C++17, no Arduino, no heap).
//
// The OV2640 sits in a servo-tilted drum on the wrist. Its pose in the IMU body frame is fixed by the
// mount (opticalAxis, imageRight at drum angle 0) plus a rotation of drumDeg about drumAxis. With the
// AttitudeFilter's body -> world rotation this gives camera -> world, the matrix sent per frame in
// X-Glass-Pose (row-major) to POST /v1/glass. floorPoint() is the server's floor projection, kept here
// for tests and on-device sanity checks.
//
// Camera frame (OpenCV): x = image right, y = image down, z = optical axis (out of the lens).
// World frame: see AttitudeFilter.h (X forward, Y left, Z up; azimuth clockwise-positive).
namespace rehber::sensors {

struct CameraMountConfig {
  Vec3f opticalAxis{0, 0, 1};  // camera +z in IMU body frame at drum angle 0
  Vec3f imageRight{1, 0, 0};   // camera +x in body frame at drum angle 0 (must be perpendicular to opticalAxis)
  Vec3f drumAxis{1, 0, 0};     // drum rotation axis in body frame; +angle = right-hand rule
  float hfovDeg = 54.0f, vfovDeg = 41.0f;
};

// Columns = camera x, y, z in body frame. opticalAxis is normalised; imageRight is made perpendicular
// to it (Gram-Schmidt) so the result is always a proper rotation (y = z x x). Degenerate inputs fall back
// to the defaults (z = body z, x = body x) or to any perpendicular x.
inline Mat3f cameraToBody(const CameraMountConfig& c, float drumDeg) {
  using namespace attitude_detail;
  Vec3f z = c.opticalAxis;
  float n = norm(z);
  if (!finite(z) || !(n > 1e-6f)) {
    z = Vec3f{0, 0, 1};
    n = 1.0f;
  }
  z = scale(z, 1.0f / n);
  Vec3f x = finite(c.imageRight) ? c.imageRight : Vec3f{1, 0, 0};
  x = sub(x, scale(z, dot(x, z)));
  n = norm(x);
  if (!(n > 1e-3f)) {  // imageRight parallel to the optical axis: pick the body axis least aligned with z
    const Vec3f e = std::fabs(z.x) < 0.9f ? Vec3f{1, 0, 0} : Vec3f{0, 1, 0};
    x = sub(e, scale(z, dot(e, z)));
    n = norm(x);
  }
  x = scale(x, 1.0f / n);
  const Vec3f y = cross(z, x);

  Mat3f m;
  const Vec3f cols[3] = {x, y, z};
  for (int j = 0; j < 3; ++j) {
    m.m[0][j] = cols[j].x;
    m.m[1][j] = cols[j].y;
    m.m[2][j] = cols[j].z;
  }

  // Drum rotation (Rodrigues) about the unit drum axis k: R = cI + s[k]x + (1 - c)kk^T.
  const float kn = norm(c.drumAxis);
  if (!finite(c.drumAxis) || !(kn > 1e-6f) || !std::isfinite(drumDeg) || drumDeg == 0.0f) return m;
  const Vec3f k = scale(c.drumAxis, 1.0f / kn);
  const float th = drumDeg * kDegToRad;
  const float co = std::cos(th), si = std::sin(th), t = 1.0f - co;
  Mat3f r;
  r.m[0][0] = co + t * k.x * k.x;
  r.m[0][1] = t * k.x * k.y - si * k.z;
  r.m[0][2] = t * k.x * k.z + si * k.y;
  r.m[1][0] = t * k.y * k.x + si * k.z;
  r.m[1][1] = co + t * k.y * k.y;
  r.m[1][2] = t * k.y * k.z - si * k.x;
  r.m[2][0] = t * k.z * k.x - si * k.y;
  r.m[2][1] = t * k.z * k.y + si * k.x;
  r.m[2][2] = co + t * k.z * k.z;
  return r * m;
}

// Camera -> world at this moment: send it (row-major, 4 decimals) as the frame's X-Glass-Pose.
inline Mat3f cameraToWorld(const AttitudeFilter& att, const CameraMountConfig& c, float drumDeg) {
  return att.bodyToWorld() * cameraToBody(c, drumDeg);
}

// Floor projection, identical to the server's: (cx, cy) in 0..1 image coordinates (x right, y down)
// on a rectilinear lens, camera heightCm above a flat floor.
//   ray_cam = ((cx - 0.5) * 2 tan(hfov/2), (cy - 0.5) * 2 tan(vfov/2), 1); ray_w = R * ray_cam
//   ray_w.z < -0.02: P = ray_w * h / -ray_w.z; distance = hypot(P.x, P.y), azimuth = atan2(-P.y, P.x) -> true
//   otherwise (at or above the horizon): azimuth of ray_w's horizontal projection, distance 0 -> false.
// A non-positive or non-finite height also returns false (distance 0). Output pointers may be null.
inline bool floorPoint(const Mat3f& camToWorld, float cx, float cy, float hfovDeg, float vfovDeg, float heightCm,
                       float* azimuthDeg, float* distanceCm) {
  using namespace attitude_detail;
  const float tx = std::tan(0.5f * hfovDeg * kDegToRad);
  const float ty = std::tan(0.5f * vfovDeg * kDegToRad);
  const Vec3f ray{(cx - 0.5f) * 2.0f * tx, (cy - 0.5f) * 2.0f * ty, 1.0f};
  const Vec3f w = camToWorld * ray;
  float az = 0.0f, dist = 0.0f;
  bool ok = false;
  if (finite(w) && w.z < -0.02f && std::isfinite(heightCm) && heightCm > 0.0f) {
    const float t = heightCm / -w.z;
    const float px = t * w.x, py = t * w.y;
    dist = std::sqrt(px * px + py * py);
    az = (px == 0.0f && py == 0.0f) ? 0.0f : wrapDeg(std::atan2(-py, px) * kRadToDeg);
    ok = true;
  } else if (finite(w)) {
    az = (w.x == 0.0f && w.y == 0.0f) ? 0.0f : wrapDeg(std::atan2(-w.y, w.x) * kRadToDeg);
  }
  if (azimuthDeg) *azimuthDeg = az;
  if (distanceCm) *distanceCm = dist;
  return ok;
}

}  // namespace rehber::sensors
