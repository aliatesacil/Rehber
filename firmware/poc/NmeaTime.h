#pragma once
#include <cstddef>
#include <cstdint>
// PoC: UTC date/time from a NEO-6M $GPRMC / $GNRMC sentence, so the haptic clock works without
// WiFi (SNTP is used when WiFi is up). Only RMC is parsed; the checksum and the 'A' (valid) flag
// are required. Turkey has used UTC+3 all year since 2016, so local time is a fixed offset.
namespace rehber::poc {

struct NmeaUtc {
  uint16_t year = 0;
  uint8_t month = 0, day = 0, hour = 0, minute = 0, second = 0;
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
  out = u;
  return true;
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

// Local (Turkey) hour and minute from UTC.
constexpr void localHourMinute(const NmeaUtc& u, uint8_t& hour, uint8_t& minute) {
  const int64_t s = (unixSeconds(u) + kTurkeyUtcOffsetS) % 86400;
  hour = uint8_t(s / 3600);
  minute = uint8_t((s / 60) % 60);
}

}  // namespace rehber::poc
