#pragma once
#include <cstddef>
#include <cstdint>
// PoC: UTC date/time from a NEO-6M $GPRMC / $GNRMC sentence, so the haptic clock works without
// WiFi (SNTP is used when WiFi is up). RMC gives time and position; the checksum and the 'A' (valid)
// flag are required. GGA (parseGga, below) adds fix quality, satellites, HDOP and altitude. Turkey has used UTC+3 all year since 2016, so local time is a fixed offset.
// The position in the same sentence is kept too (1e-7 degrees) for the phone-free SOS and the
// agent's "where am I" (docs/architecture/TELEFONSUZ_AJAN.md).
namespace rehber::poc {

struct NmeaUtc {
  uint16_t year = 0;
  uint8_t month = 0, day = 0, hour = 0, minute = 0, second = 0;
  bool posValid = false;
  int32_t latE7 = 0, lonE7 = 0;
  // Speed and course over the ground, for the walking route (WalkGuide.h). Receivers leave the course empty at a standstill.
  bool speedValid = false, courseValid = false;
  uint16_t speedCms = 0;      // cm/s
  uint16_t courseDeci = 0;    // 0.1 degree, 0..3599, true north
};

namespace nmea_detail {
constexpr int hex(char c) {
  return c >= '0' && c <= '9' ? c - '0' : c >= 'A' && c <= 'F' ? c - 'A' + 10 : c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1;
}
inline bool two(const char* p, uint8_t& out) {
  if (p[0] < '0' || p[0] > '9' || p[1] < '0' || p[1] > '9') return false;
  out = uint8_t((p[0] - '0') * 10 + (p[1] - '0'));
  return true;
}
// "4807.038" + 'N' (degDigits 2) or "01131.000" + 'E' (3) -> 1e-7 degrees; false if malformed.
inline bool coordE7(const char* f, size_t degDigits, char hemi, int32_t maxDeg, int32_t& out) {
  int32_t deg = 0;
  for (size_t i = 0; i < degDigits; ++i) {
    if (f[i] < '0' || f[i] > '9') return false;
    deg = deg * 10 + (f[i] - '0');
  }
  const char* m = f + degDigits;
  if (m[0] < '0' || m[0] > '5' || m[1] < '0' || m[1] > '9') return false;
  int64_t min1e5 = int64_t((m[0] - '0') * 10 + (m[1] - '0')) * 100000;
  if (m[2] == '.') {
    int64_t scale = 10000;
    for (const char* p = m + 3; *p >= '0' && *p <= '9'; ++p) {
      if (scale > 0) min1e5 += int64_t(*p - '0') * scale;
      scale /= 10;
    }
  }
  if (deg > maxDeg) return false;
  int64_t e7 = int64_t(deg) * 10000000 + min1e5 * 100 / 60;
  if (e7 > int64_t(maxDeg) * 10000000) return false;
  if (hemi == 'S' || hemi == 'W') e7 = -e7;
  else if (hemi != 'N' && hemi != 'E') return false;
  out = int32_t(e7);
  return true;
}
// "[-]digits[.digits]" up to the next ',' or '*' -> value x 10^decimals (extra decimals cut, missing ones 0).
// False for an empty or malformed field or a value beyond +-2e9.
inline bool fixedPoint(const char* f, unsigned decimals, int32_t& out) {
  bool neg = false;
  if (*f == '-') { neg = true; ++f; }
  int64_t v = 0;
  bool digits = false;
  while (*f >= '0' && *f <= '9') {
    v = v * 10 + (*f++ - '0');
    digits = true;
    if (v > 2000000000) return false;
  }
  unsigned d = 0;
  if (*f == '.') {
    ++f;
    while (*f >= '0' && *f <= '9') {
      if (d < decimals) { v = v * 10 + (*f - '0'); ++d; digits = true; }
      ++f;
    }
  }
  if (!digits || (*f != ',' && *f != '*')) return false;
  for (; d < decimals; ++d) v *= 10;
  if (v > 2000000000) return false;
  out = int32_t(neg ? -v : v);
  return true;
}
}  // namespace nmea_detail

// line: one sentence without CR/LF, e.g. "$GPRMC,123519,A,4807.038,N,...,230394,003.1,W*6A".
inline bool parseRmc(const char* line, size_t len, NmeaUtc& out) {
  using namespace nmea_detail;
  if (!line || len < 16 || line[0] != '$') return false;
  if (!((line[3] == 'R' && line[4] == 'M' && line[5] == 'C') && line[6] == ',')) return false;
  size_t star = 0;
  uint8_t sum = 0;
  for (size_t i = 1; i < len; ++i) {
    if (line[i] == '*') { star = i; break; }
    sum = uint8_t(sum ^ uint8_t(line[i]));
  }
  if (star == 0 || star + 2 >= len + 0 || star + 3 > len) return false;
  const int hi = hex(line[star + 1]), lo = hex(line[star + 2]);
  if (hi < 0 || lo < 0 || uint8_t(hi * 16 + lo) != sum) return false;
  // fields: 1 time, 2 status, 9 date
  const char* field[12] = {};
  size_t n = 0;
  for (size_t i = 0; i < star && n < 12; ++i)
    if (line[i] == ',') field[n++] = line + i + 1;
  if (n < 9) return false;
  const char* t = field[0];
  const char* st = field[1];
  const char* d = field[8];
  if (*st != 'A') return false;
  NmeaUtc u{};
  uint8_t yy = 0;
  if (!two(t, u.hour) || !two(t + 2, u.minute) || !two(t + 4, u.second)) return false;
  if (!two(d, u.day) || !two(d + 2, u.month) || !two(d + 4, yy)) return false;
  if (u.hour > 23 || u.minute > 59 || u.second > 60 || u.month < 1 || u.month > 12 || u.day < 1 || u.day > 31) return false;
  u.year = uint16_t(2000 + yy);
  // fields 3..6: latitude, N/S, longitude, E/W (empty while the fix is still forming)
  int32_t lat = 0, lon = 0;
  u.posValid = field[2][0] != ',' && field[4][0] != ',' && coordE7(field[2], 2, field[3][0], 90, lat) &&
               coordE7(field[4], 3, field[5][0], 180, lon);
  // field 12 (NMEA 2.3 and later): E = estimated, N = none, M = typed in, S = simulator. Only a real fix is a position.
  if (n >= 12 && (field[11][0] == 'E' || field[11][0] == 'N' || field[11][0] == 'M' || field[11][0] == 'S')) u.posValid = false;
  if (u.posValid) {
    u.latE7 = lat;
    u.lonE7 = lon;
    int32_t v = 0;   // fields 7, 8: knots, degrees
    if (field[6][0] != ',' && fixedPoint(field[6], 2, v) && v >= 0 && v <= 100000) {
      u.speedValid = true;
      const int64_t cms = (int64_t(v) * 51444 + 50000) / 100000;   // 0.01 knot = 0.51444 cm/s
      u.speedCms = uint16_t(cms > 65535 ? 65535 : cms);
    }
    if (field[7][0] != ',' && fixedPoint(field[7], 1, v) && v >= 0 && v <= 3600) {
      u.courseValid = true;
      u.courseDeci = uint16_t(v % 3600);
    }
  }
  out = u;
  return true;
}

// ---------------- $GxGGA: fix quality, satellites, HDOP, altitude (11 Dec 2026) ----------------
// RMC says where, GGA says how well: the NEO-6M sends both every second. The accuracy the SOS body and
// X-Device-State carry ("acc", metres) comes from HDOP instead of a fixed 25 m guess (accuracyFromHdop).
struct NmeaFix {
  uint8_t quality = 0;      // 0 no fix, 1 GPS, 2 DGPS, 4 RTK fixed, 5 RTK float, 6 dead reckoning, 7 manual, 8 sim
  uint8_t satellites = 0;   // in use
  uint16_t hdopX100 = 0;    // 0 = field empty
  bool altValid = false;
  int32_t altDm = 0;        // altitude above mean sea level, decimetres
  bool posValid = false;
  int32_t latE7 = 0, lonE7 = 0;
};

namespace nmea_detail {
// Checksum of "$...*HH" over the first len bytes; star = index of '*'.
inline bool checksumOk(const char* line, size_t len, size_t& star) {
  star = 0;
  uint8_t sum = 0;
  for (size_t i = 1; i < len; ++i) {
    if (line[i] == '*') { star = i; break; }
    sum = uint8_t(sum ^ uint8_t(line[i]));
  }
  if (star == 0 || star + 3 > len) return false;
  const int hi = hex(line[star + 1]), lo = hex(line[star + 2]);
  return hi >= 0 && lo >= 0 && uint8_t(hi * 16 + lo) == sum;
}
}  // namespace nmea_detail

// line: one sentence without CR/LF, e.g. "$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*47".
// True for any well-formed GGA with a good checksum, also without a fix (quality 0); see ggaUsable().
inline bool parseGga(const char* line, size_t len, NmeaFix& out) {
  using namespace nmea_detail;
  if (!line || len < 16 || line[0] != '$') return false;
  if (!(line[3] == 'G' && line[4] == 'G' && line[5] == 'A' && line[6] == ',')) return false;
  size_t star = 0;
  if (!checksumOk(line, len, star)) return false;
  // fields: 0 time, 1 lat, 2 N/S, 3 lon, 4 E/W, 5 quality, 6 satellites, 7 HDOP, 8 altitude, 9 'M', 10 geoid ...
  const char* field[16] = {};
  size_t n = 0;
  for (size_t i = 0; i < star && n < 16; ++i)
    if (line[i] == ',') field[n++] = line + i + 1;
  if (n < 10) return false;
  NmeaFix f{};
  int32_t v = 0;
  if (field[5][0] == ',' || !fixedPoint(field[5], 0, v) || v < 0 || v > 8) return false;
  f.quality = uint8_t(v);
  if (field[6][0] != ',') {
    if (!fixedPoint(field[6], 0, v) || v < 0 || v > 99) return false;
    f.satellites = uint8_t(v);
  }
  if (field[7][0] != ',') {
    if (!fixedPoint(field[7], 2, v) || v < 0 || v > 65535) return false;
    f.hdopX100 = uint16_t(v);
  }
  if (field[8][0] != ',' && fixedPoint(field[8], 1, v) && v > -100000 && v < 1000000) {   // -10 km .. +100 km
    f.altValid = true;
    f.altDm = v;
  }
  int32_t lat = 0, lon = 0;
  f.posValid = f.quality != 0 && field[1][0] != ',' && field[3][0] != ',' &&
               coordE7(field[1], 2, field[2][0], 90, lat) && coordE7(field[3], 3, field[4][0], 180, lon);
  if (f.posValid) {
    f.latE7 = lat;
    f.lonE7 = lon;
  }
  out = f;
  return true;
}

// A real satellite fix good enough to judge accuracy by: GPS, DGPS or RTK, at least 4 satellites, an HDOP.
// Dead reckoning (6), manual (7) and simulator (8) fixes are not.
constexpr bool ggaUsable(const NmeaFix& f) {
  return (f.quality == 1 || f.quality == 2 || f.quality == 4 || f.quality == 5) && f.satellites >= 4 &&
         f.hdopX100 > 0;
}

// Horizontal accuracy estimate in metres: HDOP x the receiver's range error (UERE). ~5 m is a cautious figure
// for a NEO-6M on a wrist in town (u-blox gives 2.5 m CEP in open sky; multipath under buildings is worse),
// rounded up, clamped to [minM, maxM]: never claim better than a few metres, and a huge HDOP is "very rough".
constexpr uint16_t accuracyFromHdop(uint16_t hdopX100, uint16_t uereDm = 50, uint16_t minM = 5, uint16_t maxM = 250) {
  const uint32_t m = (uint32_t(hdopX100) * uereDm + 999u) / 1000u;   // x100 * dm / 1000 = metres, rounded up
  return uint16_t(m < minM ? minM : m > maxM ? maxM : m);
}

// Days since 1970-01-01 (Howard Hinnant's civil-from-days inverse), for setting the RTC.
constexpr int64_t daysFromCivil(int y, unsigned m, unsigned d) {
  y -= m <= 2;
  const int era = (y >= 0 ? y : y - 399) / 400;
  const unsigned yoe = unsigned(y - era * 400);
  const unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
  const unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return int64_t(era) * 146097 + int64_t(doe) - 719468;
}

constexpr int64_t unixSeconds(const NmeaUtc& u) {
  return daysFromCivil(u.year, u.month, u.day) * 86400 + int64_t(u.hour) * 3600 + int64_t(u.minute) * 60 + u.second;
}

constexpr int32_t kTurkeyUtcOffsetS = 3 * 3600;

// Local (Turkey) hour and minute from UTC. On the ESP32 this also replaces localtime_r / tzset: with the PSRAM cache
// workaround the core places newlib's time functions in IRAM, and those two alone cost ~2.3 kB of its 128 kB.
constexpr void localHourMinute(int64_t unixUtc, uint8_t& hour, uint8_t& minute) {
  const int64_t s = (unixUtc + kTurkeyUtcOffsetS) % 86400;
  hour = uint8_t(s / 3600);
  minute = uint8_t((s / 60) % 60);
}
// Local minutes since 1970-01-01 (AlarmClock.h).
constexpr uint32_t localMinutes(int64_t unixUtc) { return uint32_t((unixUtc + kTurkeyUtcOffsetS) / 60); }
constexpr void localHourMinute(const NmeaUtc& u, uint8_t& hour, uint8_t& minute) {
  localHourMinute(unixSeconds(u), hour, minute);
}

}  // namespace rehber::poc
