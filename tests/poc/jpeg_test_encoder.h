#pragma once
// Small baseline JPEG encoder for the camera frame tests (float DCT, Annex K Huffman tables and the quantiser tables of
// the OV3660 bench board at jpeg_quality 12). Independent of firmware/poc/FrameSharpness.h, which it is used to check.
#include <cmath>
#include <cstdint>
#include <functional>
#include <vector>
namespace jpegtest {

struct Options {
  int h = 2, v = 1;            // luma sampling; the sensors send 4:2:2 = 2 x 1
  bool grey = false;           // one component
  int restart = 0;             // MCUs per restart interval, 0 = none
  bool longCodesOnly = false;  // a flat 16-bit style AC table: every AC code is longer than the 8-bit fast path
};

constexpr uint8_t kZig[64] = {0,  1,  8,  16, 9,  2,  3,  10, 17, 24, 32, 25, 18, 11, 4,  5,  12, 19, 26, 33, 40, 48,
                              41, 34, 27, 20, 13, 6,  7,  14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23,
                              30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63};
constexpr uint8_t kQLuma[64] = {12, 8,  9,  11, 9,  8,  12, 11, 10, 11, 14, 13, 12, 14, 18, 30, 20, 18, 17, 17, 18, 37,
                                26, 28, 22, 30, 44, 38, 46, 45, 43, 38, 42, 41, 48, 54, 69, 59, 48, 51, 65, 52, 41, 42,
                                60, 82, 61, 65, 71, 74, 77, 78, 77, 47, 58, 85, 91, 84, 75, 90, 69, 76, 77, 74};
constexpr uint8_t kDcBits[16] = {0, 1, 5, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0};
constexpr uint8_t kAcBits[16] = {0, 2, 1, 3, 3, 2, 4, 3, 5, 5, 4, 4, 0, 0, 1, 125};
constexpr uint8_t kAcVals[162] = {
    1,   2,   3,   0,   4,   17,  5,   18,  33,  49,  65,  6,   19,  81,  97,  7,   34,  113, 20,  50,  129,
    145, 161, 8,   35,  66,  177, 193, 21,  82,  209, 240, 36,  51,  98,  114, 130, 9,   10,  22,  23,  24,
    25,  26,  37,  38,  39,  40,  41,  42,  52,  53,  54,  55,  56,  57,  58,  67,  68,  69,  70,  71,  72,
    73,  74,  83,  84,  85,  86,  87,  88,  89,  90,  99,  100, 101, 102, 103, 104, 105, 106, 115, 116, 117,
    118, 119, 120, 121, 122, 131, 132, 133, 134, 135, 136, 137, 138, 146, 147, 148, 149, 150, 151, 152, 153,
    154, 162, 163, 164, 165, 166, 167, 168, 169, 170, 178, 179, 180, 181, 182, 183, 184, 185, 186, 194, 195,
    196, 197, 198, 199, 200, 201, 202, 210, 211, 212, 213, 214, 215, 216, 217, 218, 225, 226, 227, 228, 229,
    230, 231, 232, 233, 234, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250};

using Picture = std::function<double(int x, int y)>;   // luma 0..255

class Encoder {
 public:
  std::vector<uint8_t> encode(int w, int h, const Picture& luma, Options o = {}) {
    o_ = o;
    out_.clear();
    acc_ = bits_ = 0;
    tables();
    const int n = o.grey ? 1 : 3;
    raw({0xFF, 0xD8, 0xFF, 0xDB, 0, 67, 0});
    for (uint8_t q : kQLuma) out_.push_back(q);
    raw({0xFF, 0xC0, 0, uint8_t(8 + 3 * n), 8, uint8_t(h >> 8), uint8_t(h), uint8_t(w >> 8), uint8_t(w), uint8_t(n)});
    const uint8_t hv = o.grey ? uint8_t(0x22) : uint8_t(o.h << 4 | o.v);   // grey: whatever it says, one block per MCU
    raw({1, hv, 0});
    if (!o.grey) raw({2, 0x11, 0, 3, 0x11, 0});
    dht(0x00, dcBits_, dcVals_);
    dht(0x10, acBits_, acVals_);
    if (o.restart) raw({0xFF, 0xDD, 0, 4, uint8_t(o.restart >> 8), uint8_t(o.restart)});
    raw({0xFF, 0xDA, 0, uint8_t(6 + 2 * n), uint8_t(n)});
    for (int i = 1; i <= n; ++i) raw({uint8_t(i), 0x00});
    raw({0, 63, 0});
    const int bh = o.grey ? 1 : o.h, bv = o.grey ? 1 : o.v, mw = 8 * bh, mh = 8 * bv;
    int pred[3] = {0, 0, 0}, mcu = 0, rst = 0;
    for (int my = 0; my < (h + mh - 1) / mh; ++my) {
      for (int mx = 0; mx < (w + mw - 1) / mw; ++mx, ++mcu) {
        if (o.restart && mcu && mcu % o.restart == 0) {
          flush();
          raw({0xFF, uint8_t(0xD0 + (rst++ & 7))});
          pred[0] = pred[1] = pred[2] = 0;
        }
        for (int v = 0; v < bv; ++v) {
          for (int u = 0; u < bh; ++u) {
            double b[64];
            for (int y = 0; y < 8; ++y) {
              for (int x = 0; x < 8; ++x) {
                const int px = mx * mw + u * 8 + x, py = my * mh + v * 8 + y;
                b[y * 8 + x] = clamp(luma(px < w ? px : w - 1, py < h ? py : h - 1)) - 128.0;
              }
            }
            block(b, pred[0]);
          }
        }
        for (int c = 1; c < n; ++c) {
          double b[64];
          for (int i = 0; i < 64; ++i) b[i] = c == 1 ? 10.0 : -6.0;   // a plain tint
          block(b, pred[c]);
        }
      }
    }
    flush();
    raw({0xFF, 0xD9});
    return out_;
  }

 private:
  static double clamp(double v) { return v < 0 ? 0 : v > 255 ? 255 : std::floor(v + 0.5); }
  void raw(std::initializer_list<uint8_t> b) { out_.insert(out_.end(), b); }

  void tables() {
    dcBits_.assign(kDcBits, kDcBits + 16);
    acBits_.assign(kAcBits, kAcBits + 16);
    dcVals_.clear();
    for (uint8_t i = 0; i < 12; ++i) dcVals_.push_back(i);
    acVals_.assign(kAcVals, kAcVals + 162);
    if (o_.longCodesOnly) {   // 162 codes of 12 bits
      acBits_.assign(16, 0);
      acBits_[11] = 162;
    }
    code(dcBits_, dcVals_, dcCode_, dcLen_);
    code(acBits_, acVals_, acCode_, acLen_);
  }
  static void code(const std::vector<uint8_t>& bits, const std::vector<uint8_t>& vals, uint32_t* c, uint8_t* l) {
    for (int i = 0; i < 256; ++i) l[i] = 0;
    uint32_t next = 0;
    size_t k = 0;
    for (int len = 1; len <= 16; ++len, next <<= 1)
      for (int i = 0; i < bits[size_t(len - 1)]; ++i, ++k, ++next) {
        c[vals[k]] = next;
        l[vals[k]] = uint8_t(len);
      }
  }
  void dht(uint8_t id, const std::vector<uint8_t>& bits, const std::vector<uint8_t>& vals) {
    const size_t n = 19 + vals.size();
    raw({0xFF, 0xC4, uint8_t(n >> 8), uint8_t(n), id});
    out_.insert(out_.end(), bits.begin(), bits.end());
    out_.insert(out_.end(), vals.begin(), vals.end());
  }
  void put(uint32_t v, int n) {
    for (int i = n - 1; i >= 0; --i) {
      acc_ = acc_ << 1 | (v >> i & 1u);
      if (++bits_ == 8) byte();
    }
  }
  void byte() {
    out_.push_back(uint8_t(acc_));
    if (uint8_t(acc_) == 0xFF) out_.push_back(0);
    acc_ = 0;
    bits_ = 0;
  }
  void flush() {
    while (bits_) put(1, 1);
  }
  void value(int v) {   // JPEG magnitude bits
    int n = 0;
    for (int a = v < 0 ? -v : v; a; a >>= 1) ++n;
    if (n) put(uint32_t(v < 0 ? v + (1 << n) - 1 : v), n);
  }
  static int size(int v) {
    int n = 0;
    for (int a = v < 0 ? -v : v; a; a >>= 1) ++n;
    return n;
  }
  void block(const double* b, int& pred) {
    static double cosT[8][8];
    static bool ready = false;
    if (!ready) {
      for (int k = 0; k < 8; ++k)
        for (int n = 0; n < 8; ++n)
          cosT[k][n] = (k ? 0.5 : std::sqrt(0.125)) * std::cos((2 * n + 1) * k * 3.14159265358979323846 / 16.0);
      ready = true;
    }
    double t[64], c[64];
    for (int y = 0; y < 8; ++y)
      for (int k = 0; k < 8; ++k) {
        t[y * 8 + k] = 0;
        for (int x = 0; x < 8; ++x) t[y * 8 + k] += b[y * 8 + x] * cosT[k][x];
      }
    for (int k = 0; k < 8; ++k)
      for (int j = 0; j < 8; ++j) {
        c[j * 8 + k] = 0;
        for (int y = 0; y < 8; ++y) c[j * 8 + k] += t[y * 8 + k] * cosT[j][y];
      }
    int q[64];
    for (int i = 0; i < 64; ++i) q[i] = int(std::lround(c[kZig[i]] / kQLuma[i]));
    const int d = q[0] - pred;
    pred = q[0];
    put(dcCode_[size(d)], dcLen_[size(d)]);
    value(d);
    int last = 63;
    while (last > 0 && !q[last]) --last;
    int run = 0;
    for (int i = 1; i <= last; ++i) {
      if (!q[i]) {
        ++run;
        continue;
      }
      for (; run > 15; run -= 16) put(acCode_[0xF0], acLen_[0xF0]);
      const int rs = run << 4 | size(q[i]);
      put(acCode_[rs], acLen_[rs]);
      value(q[i]);
      run = 0;
    }
    if (last < 63) put(acCode_[0], acLen_[0]);
  }

  Options o_;
  std::vector<uint8_t> out_, dcBits_, dcVals_, acBits_, acVals_;
  uint32_t acc_ = 0, dcCode_[256], acCode_[256];
  int bits_ = 0;
  uint8_t dcLen_[256], acLen_[256];
};

}  // namespace jpegtest
