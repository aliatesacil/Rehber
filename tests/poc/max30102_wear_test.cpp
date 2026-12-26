// Host test for firmware/health/Max30102Wear.h (g++ -std=c++17 -fsanitize=address,undefined -I.).
// A register-level fake MAX30102: identity, reset, the FIFO pointers and 6-byte (red, IR) samples that only appear
// while SHDN is clear, the self-clearing die temperature conversion and bus faults. Checks the low-duty bursts (the
// part is shut down between them), the IR value and temperature decode, and that a lost or foreign part is reported.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include "firmware/health/Max30102Wear.h"

using rehber::health::Max30101Bus;
using rehber::health::Max30102Wear;
using rehber::health::Max30102WearConfig;

static int checks = 0;
#define CHECK(c)                                                       \
  do {                                                                 \
    ++checks;                                                          \
    if (!(c)) {                                                        \
      std::fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #c); \
      std::exit(1);                                                    \
    }                                                                  \
  } while (0)

struct FakeMax30102 : Max30101Bus {
  uint8_t reg[256] = {};
  uint32_t now = 0;           // ms, advanced by the test
  uint32_t wakeAt = 0;        // when SHDN was last cleared
  uint32_t tempAt = 0;        // when TEMP_EN was set
  uint32_t ir = 50000, red = 0;
  float dieC = 33.5f;
  bool fail = false;          // every transfer fails
  bool stuckReset = false;
  bool frozen = false;        // the FIFO never fills (a dead LED driver / ADC)
  unsigned writes = 0, reads = 0;
  uint32_t awakeMs = 0;       // total time with SHDN clear (duty cycle)
  uint32_t lastModeChange = 0;
  uint8_t produced = 0;       // samples pushed since the wake
  FakeMax30102() { reg[0xFF] = 0x15; reg[0x09] = 0x80; }
  bool shut() const { return (reg[0x09] & 0x80) != 0; }
  void advance(uint32_t ms) {
    for (uint32_t i = 0; i < ms; ++i) {
      ++now;
      if (!shut()) {
        ++awakeMs;
        if (frozen) continue;
        // 100 sps with SMP_AVE = 2: one FIFO sample every 20 ms after the wake
        const uint8_t due = uint8_t((now - wakeAt) / 20u);
        while (produced < due) {
          ++produced;
          reg[0x04] = uint8_t((reg[0x04] + 1) & 0x1F);
        }
      }
      if ((reg[0x21] & 1) && now - tempAt >= 29) {
        reg[0x21] &= 0xFE;
        const int x16 = int(dieC * 16.0f + (dieC >= 0 ? 0.5f : -0.5f));
        const int whole = x16 >= 0 ? x16 / 16 : -((-x16 + 15) / 16);
        reg[0x1F] = uint8_t(int8_t(whole));
        reg[0x20] = uint8_t(x16 - whole * 16);
      }
    }
  }
  bool write(uint8_t r, const uint8_t* d, size_t n) override {
    ++writes;
    if (fail || n != 1) return false;
    if (r == 0x09) {
      if (d[0] & 0x40) {
        std::memset(reg, 0, 0xFF);
        reg[0x09] = stuckReset ? 0x40 : 0x00;
        return true;
      }
      const bool wasShut = shut();
      reg[0x09] = d[0];
      if (wasShut && !shut()) {
        wakeAt = now;
        produced = 0;
      }
      return true;
    }
    if (r == 0x21) {
      reg[0x21] = d[0] & 1;
      tempAt = now;
      return true;
    }
    reg[r] = d[0];
    return true;
  }
  bool read(uint8_t r, uint8_t* d, size_t n) override {
    ++reads;
    if (fail) return false;
    if (r == 0x07) {
      if (n != 6) return false;
      if (reg[0x04] == reg[0x06]) return false;   // reading an empty FIFO is a test failure
      const uint32_t rv = (red << 0) & 0x3FFFF, iv = ir & 0x3FFFF;
      d[0] = uint8_t(rv >> 16); d[1] = uint8_t(rv >> 8); d[2] = uint8_t(rv);
      d[3] = uint8_t(iv >> 16); d[4] = uint8_t(iv >> 8); d[5] = uint8_t(iv);
      reg[0x06] = uint8_t((reg[0x06] + 1) & 0x1F);
      return true;
    }
    for (size_t i = 0; i < n; ++i) d[i] = reg[uint8_t(r + i)];
    return true;
  }
  void delayMs(uint32_t ms) override { advance(ms); }
};

// Runs the loop at 10 ms steps for `ms`; returns how many readings came.
static unsigned run(FakeMax30102& f, Max30102Wear& s, uint32_t ms, std::vector<uint32_t>* got = nullptr) {
  unsigned n = 0;
  for (uint32_t e = 0; e < ms; e += 10) {
    f.advance(10);
    if (s.poll(f.now)) {
      ++n;
      if (got) got->push_back(s.ir());
    }
  }
  return n;
}

int main() {
  // ---- begin: identity, reset, configuration, shut down ----
  {
    FakeMax30102 f;
    Max30102Wear s(f);
    CHECK(s.begin() && s.ok());
    CHECK(f.reg[0x0A] == 0x25 && f.reg[0x08] == 0x3F && f.reg[0x0C] == 0x00 && f.reg[0x0D] == 0x24);
    CHECK(f.reg[0x02] == 0 && f.reg[0x03] == 0);
    CHECK(f.shut() && (f.reg[0x09] & 0x07) == 0x03);   // SpO2 mode (IR needs it), in shutdown
  }
  {
    FakeMax30102 f;
    f.reg[0xFF] = 0x11;   // MAX30100 / something else at 0x57
    Max30102Wear s(f);
    CHECK(!s.begin() && !s.ok());
    CHECK(!s.poll(100));
  }
  {
    FakeMax30102 f;
    f.stuckReset = true;
    Max30102Wear s(f);
    CHECK(!s.begin() && !s.ok());
  }
  {
    FakeMax30102 f;
    f.fail = true;
    Max30102Wear s(f);
    CHECK(!s.begin());
  }

  // ---- bursts: 4 Hz, IR value, shut down between them, low duty ----
  {
    FakeMax30102 f;
    Max30102Wear s(f);
    CHECK(s.begin());
    f.ir = 123456;
    std::vector<uint32_t> got;
    const uint32_t start = f.awakeMs;
    const unsigned n = run(f, s, 10000, &got);
    CHECK(n >= 38 && n <= 41);                                  // 4 per second
    for (uint32_t v : got) CHECK(v == 123456);
    CHECK(f.shut());                                            // asleep between bursts
    const uint32_t awake = f.awakeMs - start;
    CHECK(awake > 1000 && awake < 2600);                        // ~50 ms of every 250 ms
    CHECK(s.failures() == 0 && s.bursts() == n);
    // the IR channel is the second three bytes, 18 bits; full scale is 262143
    f.ir = 0x3FFFF;
    run(f, s, 300);
    CHECK(s.ir() == Max30102Wear::kFullScale && s.irFraction() > 0.999f);
    f.ir = 0;
    run(f, s, 300);
    CHECK(s.ir() == 0 && s.irFraction() == 0.0f);
  }

  // ---- die temperature: first burst, then every 10 s; negative values decode ----
  {
    FakeMax30102 f;
    Max30102Wear s(f);
    CHECK(s.begin());
    f.dieC = 36.4375f;
    run(f, s, 300);
    CHECK(s.tempValid() && s.tempC() > 36.43f && s.tempC() < 36.45f);
    const uint32_t first = s.tempMs();
    f.dieC = 41.0f;
    run(f, s, 5000);
    CHECK(s.tempMs() == first && s.tempC() < 37.0f);           // not asked again yet
    run(f, s, 6000);
    CHECK(s.tempMs() != first && s.tempC() > 40.9f && s.tempC() < 41.1f);
    f.dieC = -2.5f;
    run(f, s, 11000);
    CHECK(s.tempC() > -2.6f && s.tempC() < -2.4f);
  }

  // ---- a bus that dies: reported lost after maxFailures bursts, the LED is not left on ----
  {
    FakeMax30102 f;
    Max30102WearConfig c;
    c.maxFailures = 3;
    Max30102Wear s(f, c);
    CHECK(s.begin());
    run(f, s, 1000);
    CHECK(s.ok());
    f.fail = true;
    run(f, s, 3000);
    CHECK(!s.ok() && s.failures() >= 3);
    f.fail = false;
    CHECK(run(f, s, 1000) == 0);                                // lost stays lost until begin()
    CHECK(s.begin() && run(f, s, 1000) >= 3);
  }

  // ---- a part that never produces a sample (FIFO stuck): failed bursts, not a hang ----
  {
    FakeMax30102 f;
    Max30102WearConfig c;
    c.maxFailures = 4;
    Max30102Wear s(f, c);
    CHECK(s.begin());
    run(f, s, 500);
    CHECK(s.ok() && s.failures() == 0);
    f.frozen = true;
    const uint32_t awake0 = f.awakeMs;
    CHECK(run(f, s, 1500) == 0);                                // a burst gives up after 150 ms
    CHECK(s.failures() >= 4 && !s.ok());
    CHECK(f.shut() && f.awakeMs - awake0 <= 4 * 160);           // and shuts the part down each time
  }

  std::printf("max30102_wear_test: %d checks ok\n", checks);
  return 0;
}
