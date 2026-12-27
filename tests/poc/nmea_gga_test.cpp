// Host test for the $GxGGA part of firmware/poc/NmeaTime.h (g++ -std=c++17 -fsanitize=address,undefined -I.).
// Published sentences with their own checksums: the NMEA 0183 reference example, u-blox's protocol-spec example,
// a NEO-6M before its first fix, a DGPS sentence with a negative geoid separation and a station id; and the
// HDOP -> accuracy rule that replaces the PoC's fixed 25 m.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include "firmware/poc/NmeaTime.h"

using namespace rehber::poc;
static int checks = 0;
#define CHECK(c)                                                       \
  do {                                                                 \
    ++checks;                                                          \
    if (!(c)) {                                                        \
      std::fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #c); \
      std::exit(1);                                                    \
    }                                                                  \
  } while (0)

static bool gga(const std::string& s, NmeaFix& f) { return parseGga(s.c_str(), s.size(), f); }

// "$...*" + the right checksum
static std::string withSum(std::string body) {
  unsigned char x = 0;
  for (size_t i = 1; i < body.size(); ++i) x ^= static_cast<unsigned char>(body[i]);
  char hh[4];
  std::snprintf(hh, sizeof hh, "%02X", x);
  return body + "*" + hh;
}

int main() {
  NmeaFix f;
  // NMEA 0183 reference example: 48 07.038 N, 11 31.000 E, GPS fix, 8 satellites, HDOP 0.9, 545.4 m
  CHECK(gga("$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*47", f));
  CHECK(f.quality == 1 && f.satellites == 8 && f.hdopX100 == 90 && f.altValid && f.altDm == 5454);
  CHECK(f.posValid && f.latE7 == 481173000 && f.lonE7 == 115166666);
  CHECK(ggaUsable(f) && accuracyFromHdop(f.hdopX100) == 5);   // 0.9 x 5 m = 4.5 m: never better than 5 m

  // u-blox protocol specification example (5 decimals of minutes)
  CHECK(gga("$GPGGA,092725.00,4717.11399,N,00833.91590,E,1,08,1.01,499.6,M,48.0,M,,*5B", f));
  CHECK(f.quality == 1 && f.satellites == 8 && f.hdopX100 == 101 && f.altDm == 4996);
  CHECK(f.posValid && f.latE7 == 472852331 && f.lonE7 == 85652650);
  CHECK(accuracyFromHdop(f.hdopX100) == 6);                   // 5.05 m, rounded up
  // the same with a multi-GNSS talker ("GN", u-blox 7/8 and many NEO-6M clones), checksum recomputed
  CHECK(gga(withSum("$GNGGA,092725.00,4717.11399,N,00833.91590,E,1,08,1.01,499.6,M,48.0,M,,"), f) && f.satellites == 8);

  // NEO-6M right after power-up: no fix, HDOP 99.99, no position, no altitude
  CHECK(gga("$GPGGA,,,,,,0,00,99.99,,,,,,*48", f));
  CHECK(f.quality == 0 && f.satellites == 0 && f.hdopX100 == 9999 && !f.altValid && !f.posValid);
  CHECK(!ggaUsable(f));

  // West longitude, one-digit satellite count, 3 decimals of time
  CHECK(gga("$GPGGA,092750.000,5321.6802,N,00630.3372,W,1,8,1.03,61.7,M,55.2,M,,*76", f));
  CHECK(f.posValid && f.latE7 == 533613366 && f.lonE7 == -65056200 && f.satellites == 8 && f.altDm == 617);

  // DGPS fix (quality 2), negative geoid separation, age and station id, 8 decimals of minutes
  CHECK(gga("$GPGGA,172814.0,3723.46587704,N,12202.26957864,W,2,6,1.2,18.893,M,-25.669,M,2.0,0031*4F", f));
  CHECK(f.quality == 2 && f.satellites == 6 && f.hdopX100 == 120 && f.altDm == 188 && ggaUsable(f));
  CHECK(f.posValid && f.latE7 == 373910978 && f.lonE7 == -1220378261);   // minutes kept to 1e-5 (coordE7)

  // negative altitude (Dead Sea shore), weak geometry
  CHECK(gga(withSum("$GPGGA,101010.00,3130.00000,N,03530.00000,E,1,04,4.70,-415.2,M,20.1,M,,"), f));
  CHECK(f.altValid && f.altDm == -4152 && f.hdopX100 == 470 && ggaUsable(f) && accuracyFromHdop(f.hdopX100) == 24);

  // not usable for accuracy: 3 satellites, dead reckoning, no HDOP
  CHECK(gga(withSum("$GPGGA,101010.00,3130.00000,N,03530.00000,E,1,03,2.0,10.0,M,20.1,M,,"), f) && !ggaUsable(f));
  CHECK(gga(withSum("$GPGGA,101010.00,3130.00000,N,03530.00000,E,6,05,2.0,10.0,M,20.1,M,,"), f) && !ggaUsable(f));
  CHECK(gga(withSum("$GPGGA,101010.00,3130.00000,N,03530.00000,E,1,05,,10.0,M,20.1,M,,"), f) && !ggaUsable(f));

  // malformed: bad checksum, missing checksum, other sentence, bad quality, bad HDOP, too few fields, junk
  CHECK(!gga("$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*48", f));
  CHECK(!gga("$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,", f));
  CHECK(!gga("$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6A", f));
  CHECK(!gga(withSum("$GPGGA,123519,4807.038,N,01131.000,E,9,08,0.9,545.4,M,46.9,M,,"), f));
  CHECK(!gga(withSum("$GPGGA,123519,4807.038,N,01131.000,E,,08,0.9,545.4,M,46.9,M,,"), f));
  CHECK(!gga(withSum("$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.x9,545.4,M,46.9,M,,"), f));
  CHECK(!gga(withSum("$GPGGA,123519,4807.038,N,01131.000,E,1,08"), f));
  CHECK(!gga("", f) && !parseGga(nullptr, 0, f));
  // a bad position does not kill the fix data (accuracy still known), but posValid is false
  CHECK(gga(withSum("$GPGGA,123519,4867.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,"), f) && !f.posValid && ggaUsable(f));
  // the parse leaves `out` alone on failure
  NmeaFix keep;
  keep.satellites = 42;
  CHECK(!gga("$GPGGA,garbage*00", keep) && keep.satellites == 42);

  // RMC with a mode field (u-blox UBX-21035062, table on p. 19): an estimated position is not a position, its time is
  for (const char* m : {"A", "D", "F", "R", "E", "N", "M", "S"}) {
    NmeaUtc u;
    const std::string s = withSum(std::string("$GNRMC,123519,A,4807.038,N,01131.000,E,0.1,,251226,,,") + m + ",V");
    CHECK(parseRmc(s.c_str(), s.size(), u) && u.year == 2026 && u.posValid == (std::strchr("ADFR", m[0]) != nullptr));
  }

  // RMC: speed (knots) and course (degrees) for the walking route; empty at a standstill, never without a position
  struct { const char* f; bool speed; int cms; bool course; int deci; } way[] = {
      {"A,4807.038,N,01131.000,E,2.33,084.46", true, 120, true, 844}, {"A,4807.038,N,01131.000,E,0.02,", true, 1, false, 0},
      {"A,4807.038,N,01131.000,E,,", false, 0, false, 0},            {"A,4807.038,N,01131.000,E,022.4,360.0", true, 1152, true, 0},
      {"A,4807.038,N,01131.000,E,-1.0,-5.0", false, 0, false, 0},    {"A,4807.038,N,01131.000,E,x,361.0", false, 0, false, 0},
      {"A,,,,,2.33,084.4", false, 0, false, 0}};
  for (const auto& c : way) {
    NmeaUtc u;
    const std::string s = withSum(std::string("$GNRMC,123519,") + c.f + ",251226,,,A,V");
    CHECK(parseRmc(s.c_str(), s.size(), u) && u.speedValid == c.speed && u.speedCms == c.cms && u.courseValid == c.course && u.courseDeci == c.deci);
  }

  // accuracy rule: HDOP x 5 m, rounded up, clamped to 5..250 m
  CHECK(accuracyFromHdop(0) == 5 && accuracyFromHdop(100) == 5 && accuracyFromHdop(120) == 6);
  CHECK(accuracyFromHdop(500) == 25 && accuracyFromHdop(2000) == 100 && accuracyFromHdop(9999) == 250);
  CHECK(accuracyFromHdop(65535) == 250);
  CHECK(accuracyFromHdop(150, 30) == 5 && accuracyFromHdop(400, 30) == 12);   // a better receiver's UERE

  // fuzz: random edits of a good sentence never crash and never read past the line
  const std::string good = "$GPGGA,092725.00,4717.11399,N,00833.91590,E,1,08,1.01,499.6,M,48.0,M,,*5B";
  unsigned seed = 12345;
  for (int i = 0; i < 20000; ++i) {
    std::string s = good;
    seed = seed * 1103515245u + 12345u;
    const size_t at = (seed >> 8) % s.size();
    seed = seed * 1103515245u + 12345u;
    s[at] = char(32 + (seed >> 16) % 95);
    if ((seed >> 4) & 1) s = withSum(s.substr(0, s.find('*') == std::string::npos ? s.size() : s.find('*')));
    seed = seed * 1103515245u + 12345u;
    const size_t cut = (seed >> 8) % (s.size() + 1);
    char* buf = new char[cut];
    std::memcpy(buf, s.data(), cut);
    NmeaFix x;
    if (parseGga(buf, cut, x)) CHECK(x.quality <= 8 && (!x.posValid || (x.latE7 <= 900000000 && x.latE7 >= -900000000)));
    delete[] buf;
  }

  std::printf("nmea_gga_test: %d checks ok\n", checks);
  return 0;
}
