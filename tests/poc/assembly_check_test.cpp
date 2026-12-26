// PoC v82 post-assembly test firmware (firmware/esp32/RehberPocKasaTest): its decisions in AssemblyCheck.h.
#include "../../firmware/poc/AssemblyCheck.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <initializer_list>
#include <string>
using namespace rehber::poc;
using namespace rehber::poc::assembly;
static unsigned checks = 0, cases = 0;
#define CHECK(v)                                                \
  do {                                                          \
    ++checks;                                                   \
    if (!(v)) {                                                 \
      std::fprintf(stderr, "line %d: %s\n", __LINE__, #v);      \
      assert(v);                                                \
    }                                                           \
  } while (0)

// Every non-pass finding must tell the bench what to look at.
static void noted(const Finding& f) {
  CHECK(f.note != nullptr);
  if (f.verdict == Verdict::Warn || f.verdict == Verdict::Fail) CHECK(f.note[0] != '\0');
}
static bool is(const Finding& f, Verdict v) {
  noted(f);
  return f.verdict == v;
}

// ADS1115 count at the ladder node: pull-up rUp to 3.3 V, key to GND through rKey (rKey < 0: no key).
static int16_t ladderRaw(float rKey, float rUp = 10000.f, float rail = 3.3f) {
  const float v = rKey < 0 ? rail : rail * rKey / (rKey + rUp);
  return int16_t(v / 125e-6f + .5f);
}
static float par(float a, float b) { return a * b / (a + b); }

// NMEA sentence with its checksum: body without '$' and '*'.
static std::string nmea(const char* body) {
  uint8_t sum = 0;
  for (const char* p = body; *p; ++p) sum ^= uint8_t(*p);
  char tail[8];
  std::snprintf(tail, sizeof tail, "*%02X\r\n", sum);
  return std::string("$") + body + tail;
}
static void feed(NmeaCounter& n, const std::string& s) {
  for (char c : s) n.feed(c);
}

int main() {
  // ---- verdicts ----
  {
    ++cases;
    CHECK(worse(Verdict::Pass, Verdict::Skip) == Verdict::Skip);
    CHECK(worse(Verdict::Warn, Verdict::Skip) == Verdict::Warn);
    CHECK(worse(Verdict::Fail, Verdict::Warn) == Verdict::Fail);
    const Verdict all[] = {Verdict::Pass, Verdict::Pass};
    const Verdict mixed[] = {Verdict::Pass, Verdict::Skip, Verdict::Warn, Verdict::Pass};
    const Verdict bad[] = {Verdict::Warn, Verdict::Fail, Verdict::Skip};
    CHECK(overall(all) == Verdict::Pass && overall(mixed) == Verdict::Warn && overall(bad) == Verdict::Fail);
    CHECK(std::strcmp(verdictText(Verdict::Pass), "GEÇTİ") == 0 && std::strcmp(verdictText(Verdict::Fail), "KALDI") == 0);
  }
  // ---- cell (Pil_SW / 2 on AIN1) ----
  {
    ++cases;
    CHECK(adsMilliVolts(15600) == 1950);
    CHECK(espcam::cellMilliVolts(15600) == 3900);   // the firmware's own conversion: 3.90 V cell
    CHECK(!switchOn(0) && !switchOn(2499) && switchOn(2500));
    CHECK(is(cellCheck(0), Verdict::Warn));            // switch off / USB only
    CHECK(is(cellCheck(2499), Verdict::Warn));
    CHECK(is(cellCheck(2500), Verdict::Fail) && is(cellCheck(3299), Verdict::Fail));
    CHECK(is(cellCheck(3300), Verdict::Warn) && is(cellCheck(3449), Verdict::Warn));
    CHECK(is(cellCheck(3450), Verdict::Pass) && is(cellCheck(3700), Verdict::Pass) && is(cellCheck(4200), Verdict::Pass));
    CHECK(is(cellCheck(4250), Verdict::Pass) && is(cellCheck(4251), Verdict::Fail) && is(cellCheck(5000), Verdict::Fail));
  }
  // ---- key ladder idle: +/-20 % pull-up, 3.2..3.4 V rail all pass; a leak or a held key does not ----
  for (float up : {8000.f, 10000.f, 12000.f})
    for (float rail : {3.2f, 3.3f, 3.4f}) {
      ++cases;
      CHECK(is(keyIdle(ladderRaw(-1, up, rail)), Verdict::Pass));
      CHECK(is(keyIdle(ladderRaw(10000 * 1.2f, up, rail)), Verdict::Fail));   // READ held
      CHECK(is(keyIdle(ladderRaw(1000, up, rail)), Verdict::Fail));           // STOP held
    }
  {
    ++cases;
    CHECK(is(keyIdle(ladderRaw(60000)), Verdict::Warn));   // 60 k leak to GND: ~2.83 V, still "none" but low
    CHECK(std::strcmp(keyIdle(ladderRaw(1000)).note, keyIdle(ladderRaw(10000)).note) != 0);
  }
  // ---- one press through PressCapture, resistors +/-20 %, contact bounce ----
  for (float tol : {.8f, 1.f, 1.2f})
    for (float up : {.8f, 1.f, 1.2f})
      for (Key k : {Key::Read, Key::Stop}) {
        ++cases;
        const float rKey = (k == Key::Read ? 10000.f : 1000.f) * tol;
        const int16_t idle = ladderRaw(-1, 10000 * up), held = ladderRaw(rKey, 10000 * up);
        PressCapture pc;
        uint32_t t = 0;
        for (; t < 100; t += 5) pc.sample(idle, t);
        for (int i = 0; i < 4; ++i, t += 5) pc.sample(i % 2 ? idle : held, t);   // bounce
        for (int i = 0; t < 400; t += 5, ++i) pc.sample(int16_t(held + (i % 3) - 1), t);
        CHECK(!pc.done());
        for (; t < 500; t += 5) pc.sample(idle, t);
        CHECK(pc.done() && pc.key() == k);
        CHECK(std::abs(pc.level() - held) <= 2);
        CHECK(is(judgePress(k, pc.key(), pc.level()), Verdict::Pass));
      }
  {
    ++cases;   // a 30 ms touch is not a press
    PressCapture pc;
    uint32_t t = 0;
    for (; t < 50; t += 5) pc.sample(ladderRaw(-1), t);
    for (; t < 80; t += 5) pc.sample(ladderRaw(10000), t);
    for (; t < 200; t += 5) pc.sample(ladderRaw(-1), t);
    CHECK(!pc.done() && pc.key() != Key::Stop);
    pc.reset();
    CHECK(!pc.done() && pc.key() == Key::None && pc.level() == 0);
  }
  {
    ++cases;   // wiring faults
    CHECK(is(judgePress(Key::Read, Key::Stop, ladderRaw(1000)), Verdict::Fail));    // READ fitted with 1 k
    CHECK(is(judgePress(Key::Stop, Key::Read, ladderRaw(10000)), Verdict::Fail));   // STOP fitted with 10 k
    CHECK(is(judgePress(Key::Read, Key::None, 0), Verdict::Fail));                  // open key
    CHECK(is(judgePress(Key::Read, Key::Read, ladderRaw(3300)), Verdict::Warn));    // 0.82 V: READ but near STOP
    CHECK(is(judgePress(Key::Read, Key::Read, ladderRaw(25000)), Verdict::Warn));   // 2.36 V: READ but near "none"
    CHECK(is(judgePress(Key::Stop, Key::Stop, ladderRaw(2800)), Verdict::Warn));    // 0.72 V: STOP but near READ
  }
  // ---- SOS chord through the firmware's KeyChord: STOP held, READ added, both released ----
  for (float tr : {.8f, 1.f, 1.2f})
    for (float ts : {.8f, 1.f, 1.2f})
      for (float up : {.8f, 1.f, 1.2f}) {
        ++cases;
        const float rr = 10000 * tr, rs = 1000 * ts, ru = 10000 * up;
        const int16_t idle = ladderRaw(-1, ru), stop = ladderRaw(rs, ru), both = ladderRaw(par(rr, rs), ru);
        ChordProbe cp;
        uint32_t t = 0;
        for (; t < 100; t += 5) cp.sample(idle, t);
        for (; t < 400; t += 5) cp.sample(stop, t);
        CHECK(!cp.detected());
        for (; t < 900; t += 5) cp.sample(both, t);
        CHECK(cp.detected() && !cp.finished());
        for (; t < 1100; t += 5) cp.sample(idle, t);
        CHECK(cp.finished());
        CHECK(cp.stopOnly() == stop && cp.both() == both);
        CHECK(cp.dropPermille() >= 55 && cp.dropPermille() <= 140);   // KeyChord.h: ~6..12 %
        CHECK(is(judgeChord(cp), Verdict::Pass));
      }
  {
    ++cases;   // STOP alone: no chord
    ChordProbe cp;
    uint32_t t = 0;
    for (; t < 100; t += 5) cp.sample(ladderRaw(-1), t);
    for (; t < 600; t += 5) cp.sample(ladderRaw(1000), t);
    for (; t < 800; t += 5) cp.sample(ladderRaw(-1), t);
    CHECK(!cp.detected() && !cp.finished() && cp.dropPermille() == 0);
    CHECK(is(judgeChord(cp), Verdict::Fail));
  }
  {
    ++cases;   // a 4.5 % step: KeyChord still sees it, but with little margin
    ChordProbe cp;
    uint32_t t = 0;
    for (; t < 100; t += 5) cp.sample(ladderRaw(-1), t);
    for (; t < 400; t += 5) cp.sample(2400, t);
    for (; t < 800; t += 5) cp.sample(2292, t);
    CHECK(cp.detected() && cp.dropPermille() == 45);
    CHECK(is(judgeChord(cp), Verdict::Warn));
  }
  {
    ++cases;   // READ first, then STOP: the order fallback finds the chord, the step stays unmeasured
    ChordProbe cp;
    uint32_t t = 0;
    for (; t < 100; t += 5) cp.sample(ladderRaw(-1), t);
    for (; t < 300; t += 5) cp.sample(ladderRaw(10000), t);
    for (; t < 600; t += 5) cp.sample(ladderRaw(par(10000, 1000)), t);
    for (; t < 800; t += 5) cp.sample(ladderRaw(-1), t);
    CHECK(cp.detected() && cp.finished() && cp.stopOnly() == 0 && cp.dropPermille() == 0);
    const Finding f = judgeChord(cp);
    CHECK(is(f, Verdict::Pass) && f.note[0] != '\0');
  }
  // ---- IMU at rest and lid-up orientation ----
  {
    ++cases;
    CHECK(is(imuRest(1000, 1.0f), Verdict::Pass) && is(imuRest(905, 3.0f), Verdict::Pass));
    CHECK(is(imuRest(1095, 24.9f), Verdict::Pass));
    CHECK(is(imuRest(880, 1.0f), Verdict::Warn) && is(imuRest(1150, 1.0f), Verdict::Warn));
    CHECK(is(imuRest(650, 1.0f), Verdict::Fail) && is(imuRest(2000, 1.0f), Verdict::Fail) && is(imuRest(0, 0), Verdict::Fail));
    CHECK(is(imuRest(1000, 30.0f), Verdict::Warn) && is(imuRest(1000, NAN), Verdict::Warn));
    CHECK(is(imuFlat(0, 0, 1000), Verdict::Pass) && is(imuFlat(300, -100, 950), Verdict::Pass));
    CHECK(is(imuFlat(0, 0, -1000), Verdict::Fail) && is(imuFlat(0, 0, 0), Verdict::Fail));
    CHECK(is(imuFlat(0, 1000, 0), Verdict::Warn) && is(imuFlat(700, 0, 700), Verdict::Warn));
    CHECK(std::fabs(axisElevation(0, -707, 707, 1, 1) + 45) < .1f && std::fabs(axisElevation(0, -707, 707, 1, -1) - 45) < .1f);
    CHECK(axisElevation(0, 0, 0, 2, 1) == 0.0f);
  }
  // ---- forearm axis: level, then the hand toward the floor (45 deg) for 400 ms ----
  {
    struct Mount {
      float x, y;           // accelerometer x / y per unit of sin(tilt): which chip axis goes down
      uint8_t axis;
      int8_t sign;
    };
    // Config.h's assumption (chip +Y toward the hand) and three wrong mounts
    for (Mount m : {Mount{0, -1, 1, 1}, Mount{0, 1, 1, -1}, Mount{-1, 0, 0, 1}, Mount{1, 0, 0, -1}}) {
      ++cases;
      TiltProbe tp;
      tp.start(0, 0, 1000);
      uint32_t t = 0;
      for (; t < 500; t += 20) CHECK(!tp.update(0, 0, 1000, t));   // still level
      const float s = std::sin(45 * 3.14159265f / 180), c = std::cos(45 * 3.14159265f / 180);
      for (; t < 780; t += 20) CHECK(!tp.update(1000 * m.x * s, 1000 * m.y * s, 1000 * c, t));
      for (; t < 1000; t += 20) tp.update(1000 * m.x * s, 1000 * m.y * s, 1000 * c, t);
      CHECK(tp.done() && tp.axis() == m.axis && tp.sign() == m.sign);
      const Finding f = judgeTilt(tp, 1, 1);
      CHECK(is(f, m.axis == 1 && m.sign == 1 ? Verdict::Pass : Verdict::Warn));   // a setting, not a broken part
      CHECK(is(judgeTilt(tp, m.axis, m.sign), Verdict::Pass));
    }
  }
  {
    ++cases;   // Z started vertical: tipping the case on its side is never read as "the hand went down"
    TiltProbe tp;
    tp.start(0, 0, 1000);
    for (uint32_t t = 0; t < 1000; t += 20) tp.update(0, 0, -1000, t);
    CHECK(!tp.done());
    CHECK(is(judgeTilt(tp, 1, 1), Verdict::Skip));
    TiltProbe idle;
    CHECK(!idle.update(0, -1000, 0, 0) && !idle.update(0, -1000, 0, 1000));   // never started
  }
  {
    ++cases;   // a diagonal tilt takes the lower axis; a candidate switching restarts the hold
    TiltProbe tp;
    tp.start(0, 0, 1000);
    uint32_t t = 0;
    for (int i = 0; t < 600; t += 20, ++i)
      tp.update(i % 2 ? 0.f : -600.f, i % 2 ? -600.f : 0.f, 800, t);   // X and Y take turns
    CHECK(!tp.done());
    for (; t < 1000; t += 20) tp.update(-500, -700, 500, t);
    CHECK(tp.done() && tp.axis() == 1 && tp.sign() == 1);
  }
  // ---- I2C ----
  {
    ++cases;
    for (const I2cExpect& e : kBus) {
      bool listed = false;
      for (uint8_t a : espcam::voice::I2C_ADDRS) listed = listed || a == e.addr;
      CHECK(listed);   // the same bus as EspCamBoard.h
      CHECK(e.missing && e.missing[0]);
    }
    bool p[128] = {};
    for (uint8_t a : {0x48, 0x68, 0x57, 0x29}) p[a] = true;
    for (const I2cExpect& e : kBus) CHECK(is(judgeDevice(e, p), Verdict::Pass));
    CHECK(is(judgeBus(true, true, p), Verdict::Pass));
    CHECK(is(judgeBus(false, true, p), Verdict::Fail) && is(judgeBus(true, false, p), Verdict::Fail));
    p[0x48] = false;
    CHECK(is(judgeDevice(kBus[0], p), Verdict::Fail) && std::strcmp(judgeDevice(kBus[0], p).note, kBus[0].missing) == 0);
    p[0x4A] = true;   // ADDR pin not on GND
    CHECK(is(judgeDevice(kBus[0], p), Verdict::Fail) && std::strcmp(judgeDevice(kBus[0], p).note, kBus[0].missing) != 0);
    CHECK(is(judgeBus(true, true, p), Verdict::Pass));   // the moved ADS1115 is reported once, by its own row
    p[0x68] = false;
    p[0x69] = true;   // AD0 high
    CHECK(is(judgeDevice(kBus[1], p), Verdict::Fail) && std::strcmp(judgeDevice(kBus[1], p).note, kBus[1].missing) != 0);
    p[0x57] = p[0x29] = false;
    CHECK(is(judgeDevice(kBus[2], p), Verdict::Warn) && is(judgeDevice(kBus[3], p), Verdict::Skip));
    p[0x3C] = true;   // an OLED or another stray module
    CHECK(is(judgeBus(true, true, p), Verdict::Warn));
    bool all[128] = {};
    for (unsigned a = 0x08; a < 0x78; ++a) all[a] = true;
    CHECK(is(judgeBus(true, true, all), Verdict::Fail));
    CHECK(is(judgeMaxPartId(true, 0x15), Verdict::Pass) && is(judgeMaxPartId(true, 0x11), Verdict::Warn));
    CHECK(is(judgeMaxPartId(false, 0), Verdict::Warn));
  }
  // ---- VL53L1X ----
  {
    ++cases;
    CHECK(is(judgeTof(false, false, 0, 0), Verdict::Skip) && is(judgeTof(true, false, 0, 0), Verdict::Fail));
    CHECK(is(judgeTof(true, true, 0, 0), Verdict::Fail) && is(judgeTof(true, true, 10, 0), Verdict::Warn));
    CHECK(is(judgeTof(true, true, 10, 3), Verdict::Pass));
  }
  // ---- camera ----
  {
    ++cases;
    uint8_t j[200] = {};
    j[0] = 0xFF;
    j[1] = 0xD8;
    j[198] = 0xFF;
    j[199] = 0xD9;
    CHECK(jpegFramed(j, 200));
    j[199] = 0;
    j[180] = 0xFF;
    j[181] = 0xD9;   // EOI then 18 bytes of padding
    CHECK(jpegFramed(j, 200));
    j[180] = j[181] = 0;
    j[150] = 0xFF;
    j[151] = 0xD9;   // EOI 48 bytes before the end: a torn frame
    CHECK(!jpegFramed(j, 200));
    j[198] = 0xFF;
    j[199] = 0xD9;
    j[0] = 0;
    CHECK(!jpegFramed(j, 200) && !jpegFramed(nullptr, 200));
    j[0] = 0xFF;
    CHECK(!jpegFramed(j, 40));   // too short to be a picture
    CameraProbe c;
    c.psram = c.init = true;
    c.pid = kOv2640Pid;
    c.frames = c.good = 5;
    c.lastLen = 60000;
    c.luma = 110;
    CHECK(is(judgeCamera(c), Verdict::Pass));
    CameraProbe x = c;
    x.psram = false;
    CHECK(is(judgeCamera(x), Verdict::Fail));
    x = c;
    x.init = false;
    CHECK(is(judgeCamera(x), Verdict::Fail));
    x = c;
    x.good = 0;
    CHECK(is(judgeCamera(x), Verdict::Fail));
    x = c;
    x.good = 4;
    CHECK(is(judgeCamera(x), Verdict::Warn));
    x = c;
    x.pid = 0x36;
    CHECK(is(judgeCamera(x), Verdict::Warn));
    x = c;
    x.lastLen = 3000;
    CHECK(is(judgeCamera(x), Verdict::Warn));
    x = c;
    x.luma = 5;
    CHECK(is(judgeCamera(x), Verdict::Warn));
    x.luma = 250;
    CHECK(is(judgeCamera(x), Verdict::Warn));
    x.luma = -1;
    CHECK(is(judgeCamera(x), Verdict::Warn));
  }
  // ---- GPS ----
  {
    ++cases;
    NmeaCounter n;
    CHECK(is(judgeGps(n, false), Verdict::Skip) && is(judgeGps(n, true), Verdict::Fail));
    feed(n, "$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*47\r\n");   // the classic example
    CHECK(n.valid() == 1 && n.lines() == 1 && !n.fix());
    feed(n, nmea("GPRMC,,V,,,,,,,,,,N"));   // cold start: no fix yet
    CHECK(n.valid() == 2 && !n.fix());
    const Finding nofix = judgeGps(n, true);
    CHECK(is(nofix, Verdict::Pass) && nofix.note[0] != '\0');
    feed(n, "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6A\r\n");
    CHECK(n.valid() == 3 && n.fix() && n.lastFix().latE7 == 481173000);
    CHECK(is(judgeGps(n, true), Verdict::Pass) && judgeGps(n, true).note[0] == '\0');
    feed(n, "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6B\r\n");   // bad checksum
    CHECK(n.valid() == 3 && n.lines() == 4);
    NmeaCounter noise;   // 4800 baud data read at 9600: bytes, but no sentence survives
    for (int i = 0; i < 300; ++i) noise.feed(char(0x80 | (i * 37 & 0x7F)));
    std::string longLine = "$GP";
    longLine.append(150, 'A');
    feed(noise, longLine);
    CHECK(noise.bytes() == 300 + longLine.size() && noise.valid() == 0 && noise.lines() == 1);
    CHECK(is(judgeGps(noise, true), Verdict::Fail));
    CHECK(std::strcmp(judgeGps(noise, true).note, judgeGps(NmeaCounter{}, true).note) != 0);
  }
  // ---- supply sag, answers, servo direction, previous reset ----
  {
    ++cases;
    CHECK(is(judgeSag(0, 0), Verdict::Skip));
    CHECK(is(judgeSag(4000, 3900), Verdict::Pass) && is(judgeSag(4000, 3700), Verdict::Pass));
    CHECK(is(judgeSag(4000, 3650), Verdict::Warn) && is(judgeSag(4000, 3399), Verdict::Fail));
    CHECK(is(judgeSag(3500, 3199), Verdict::Fail) && is(judgeSag(3500, 3300), Verdict::Pass));
    const char* no = "duyulmadi";
    CHECK(is(judgeAnswer(Answer::Yes, no), Verdict::Pass) && is(judgeAnswer(Answer::No, no), Verdict::Fail));
    CHECK(judgeAnswer(Answer::No, no).note == no);
    CHECK(is(judgeAnswer(Answer::None, no), Verdict::Skip) && is(judgeAnswer(Answer::Skip, no), Verdict::Skip));
    CHECK(drumSignAfter(Answer::Yes, 1) == 1 && drumSignAfter(Answer::No, 1) == -1);
    CHECK(drumSignAfter(Answer::No, -1) == 1 && drumSignAfter(Answer::None, -1) == -1);
    CHECK(is(judgeDrumDir(Answer::Yes), Verdict::Pass) && is(judgeDrumDir(Answer::No), Verdict::Warn));
    CHECK(is(judgeDrumDir(Answer::None), Verdict::Skip) && is(judgeDrumDir(Answer::Skip), Verdict::Skip));
    CHECK(is(judgePsram(4192139), Verdict::Pass) && is(judgePsram(0), Verdict::Fail) && is(judgePsram(2u << 20), Verdict::Fail));
    CHECK(std::strcmp(judgePsram(0).note, judgePsram(2u << 20).note) != 0);
    CHECK(is(judgeWifi(false, false, false, 0), Verdict::Fail));
    CHECK(is(judgeWifi(true, false, false, 0), Verdict::Pass) && judgeWifi(true, false, false, 0).note[0] != '\0');
    CHECK(is(judgeWifi(true, true, false, 0), Verdict::Warn));
    CHECK(is(judgeWifi(true, true, true, -60), Verdict::Pass) && judgeWifi(true, true, true, -60).note[0] == '\0');
    CHECK(is(judgeWifi(true, true, true, -80), Verdict::Pass) && is(judgeWifi(true, true, true, -81), Verdict::Warn));
    CHECK(is(judgeBoot(Boot::PowerOn), Verdict::Pass) && is(judgeBoot(Boot::Software), Verdict::Pass));
    CHECK(is(judgeBoot(Boot::Brownout), Verdict::Fail) && is(judgeBoot(Boot::Crash), Verdict::Fail));
    CHECK(is(judgeBoot(Boot::Other), Verdict::Pass));
  }
  // ---- Experiment E: keys 1..5 play the five core patterns, in the order of deney_e_liste.py ----
  {
    ++cases;
    using rehber::haptics::TactonId;
    CHECK(coreTacton('1') == TactonId::Left && coreTacton('2') == TactonId::Right);
    CHECK(coreTacton('3') == TactonId::Stopped && coreTacton('4') == TactonId::Arrived);
    CHECK(coreTacton('5') == TactonId::OffRoute);
    for (char c : {'0', '6', 'v', '\0'}) CHECK(coreTacton(c) == TactonId::None);
  }
  std::printf("assembly_check_test: %u senaryo, %u kontrol geçti\n", cases, checks);
  return 0;
}
