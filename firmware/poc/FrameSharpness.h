#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
// Brightness, blown-out share and sharpness of a camera JPEG from ONE pass over its Huffman data: no IDCT, no picture
// buffer, no allocation (pure C++17, host-tested in tests/poc/frame_sharpness_test.cpp against PIL and real frames).
//
// Why not the 1/8-scale esp_jpeg picture (20 Dec 2026)? Its edges would rank two frames almost as well (89 % against
// 97 % right choices below), but making it is slow: on the ESP32 esp_jpeg uses the ROM decoder, and the bench board's
// own "#READ ... settle=" lines (OV3660, UXGA, 10 and 19 Dec 2026) give ~300 ms per frame at 43 kB, ~430 ms at 131 kB
// and ~730 ms at 270 kB for grab + decode. Two frames of a burst would cost 0.6-1.5 s. The same 1/8-scale luma is the
// DC coefficient of each 8 x 8 block, and the edges are in the AC coefficients that the small picture throws away:
// both are read here while walking the bit stream.
//
// Sharpness = how far the low/middle-frequency AC coefficients of the luma blocks rise above kCore, averaged over the
// frame. Sensor noise spreads over all coefficients and stays below kCore, the edge of a letter puts several hundred
// into a few of them. Without that floor noise counts as detail, as it does in the JPEG's byte size: the board's frames
// of one box (19 Dec 2026) were 127 kB dim and noisy, 61 kB clean with the LED on. The score compares frames of the
// SAME scene; it is not an absolute "readable" score (a page of print scores more than one large word).
// Measured on synthetic frames with tests/poc/frame_sharpness_test.py --eval.
namespace rehber::poc::frame {

struct FrameStats {
  uint16_t width = 0, height = 0;
  uint8_t meanLuma = 0;               // 0..255
  uint16_t clippedWhitePermille = 0;  // 8 x 8 blocks whose mean is >= kClipLuma: glare, not the odd white pixel
  uint16_t sharpness = 0;             // >= 1 once measured (FastReadPipeline.h: 0 = not computed)
};

constexpr uint8_t kClipLuma = 245;   // as FrameCandidate::clippedWhitePermille and the server's glare test

class JpegProbe {
 public:
  // Zigzag band of the edge energy. The lowest two AC terms follow lighting gradients, the high ones are mostly noise.
  static constexpr uint8_t kBandLo = 3, kBandHi = 14;
  // Coefficients below this are noise (their sigma is the noise's, in grey levels; the board's dim frames: ~2 in the
  // median block, ~6 in the worst tenth). On synthetic pairs 32 / 48 / 64 / 80 / 96 picked the sharper frame in
  // 90 / 93 / 95 / 97 / 97 %.
  static constexpr uint32_t kCore = 80;

  // False: not a baseline 8-bit JPEG (grey, or YCbCr in one interleaved scan), or its data is damaged or cut short.
  // The picture is then unusable for a decoder as well; `out` is left untouched.
  // `map` (optional, >= ceil(w/8) * ceil(h/8) bytes): the 1/8-scale luma picture, row by row.
  bool run(const uint8_t* jpeg, size_t len, FrameStats& out, uint8_t* map = nullptr, size_t mapCap = 0) {
    if (!jpeg || len < 4 || jpeg[0] != 0xFF || jpeg[1] != 0xD8) return false;
    p_ = jpeg + 2;
    end_ = jpeg + len;
    w_ = h_ = 0;
    nComp_ = 0;
    restart_ = 0;
    haveQ_ = haveH_ = 0;
    if (!headers()) return false;
    mapW_ = (w_ + 7u) / 8u;
    mapH_ = (h_ + 7u) / 8u;
    map_ = map && mapCap >= size_t(mapW_) * mapH_ ? map : nullptr;
    lumaSum_ = edgeSum_ = 0;
    lumaBlocks_ = clipped_ = 0;
    if (!scan() || !lumaBlocks_) return false;
    out.width = w_;
    out.height = h_;
    out.meanLuma = uint8_t(lumaSum_ / lumaBlocks_);
    out.clippedWhitePermille = uint16_t(uint64_t(clipped_) * 1000u / lumaBlocks_);
    const uint64_t score = edgeSum_ * 64u / lumaBlocks_;
    out.sharpness = uint16_t(score < 1u ? 1u : score > 0xFFFFu ? 0xFFFFu : score);
    return true;
  }

 private:
  struct Huff {
    uint16_t fast[256];    // (code length << 8) | symbol for codes of up to 8 bits, else 0
    uint32_t limit[17];    // first 16-bit left-aligned code that is NOT of this length or shorter
    uint16_t minCode[17];
    uint16_t first[17];    // index of the first symbol of this length
    const uint8_t* vals;   // in the JPEG itself
    uint16_t count;
  };
  struct Comp {
    uint8_t id, h, v, tq, td, ta;
    int16_t pred;
  };

  static uint16_t be16(const uint8_t* p) { return uint16_t(uint16_t(p[0]) << 8 | p[1]); }

  bool headers() {
    for (;;) {
      if (end_ - p_ < 4 || *p_ != 0xFF) return false;
      while (end_ - p_ >= 4 && p_[1] == 0xFF) ++p_;   // fill bytes
      const uint8_t m = p_[1];
      const uint8_t* s = p_ + 4;
      const size_t n = be16(p_ + 2);
      if (n < 2 || size_t(end_ - p_) < n + 2u) return false;
      const size_t body = n - 2;
      p_ += n + 2;
      if (m == 0xDB) {
        if (!quant(s, body)) return false;
      } else if (m == 0xC4) {
        if (!huffman(s, body)) return false;
      } else if (m == 0xC0 || m == 0xC1) {
        if (!frame(s, body)) return false;
      } else if (m == 0xDD) {
        if (body < 2) return false;
        restart_ = be16(s);
      } else if (m == 0xDA) {
        return scanHeader(s, body);
      } else if ((m >= 0xC2 && m <= 0xCF) || m == 0xD8 || m == 0xD9) {
        return false;   // progressive, lossless or arithmetic coding; a second SOI, or the end before any data
      }   // APPn, COM and others: skipped
    }
  }

  bool quant(const uint8_t* s, size_t n) {
    while (n) {
      const uint8_t pq = s[0] >> 4, tq = s[0] & 15;
      const size_t need = 1u + (pq ? 128u : 64u);
      if (pq > 1 || tq > 3 || n < need) return false;
      for (int k = 0; k <= kBandHi; ++k) q_[tq][k] = pq ? be16(s + 1 + 2 * k) : s[1 + k];
      haveQ_ |= uint8_t(1u << tq);
      s += need;
      n -= need;
    }
    return true;
  }

  bool huffman(const uint8_t* s, size_t n) {
    while (n) {
      if (n < 17) return false;
      const uint8_t tc = s[0] >> 4, th = s[0] & 15;
      size_t count = 0;
      for (int i = 1; i <= 16; ++i) count += s[i];
      if (tc > 1 || th > 1 || count > 256 || n < 17 + count) return false;
      Huff& h = huff_[tc * 2 + th];
      memset(h.fast, 0, sizeof h.fast);
      h.vals = s + 17;
      h.count = uint16_t(count);
      uint32_t code = 0;
      uint16_t k = 0;
      for (int l = 1; l <= 16; ++l) {
        h.minCode[l] = uint16_t(code);
        h.first[l] = k;
        for (int i = 0; i < s[l]; ++i, ++k, ++code) {
          if (code >= (1u << l)) return false;   // more codes than this length can hold
          if (l > 8) continue;
          const uint32_t at = code << (8 - l), reps = 1u << (8 - l);
          for (uint32_t r = 0; r < reps; ++r) h.fast[at + r] = uint16_t(uint32_t(l) << 8 | h.vals[k]);
        }
        h.limit[l] = code << (16 - l);
        code <<= 1;
      }
      haveH_ |= uint8_t(1u << (tc * 2 + th));
      s += 17 + count;
      n -= 17 + count;
    }
    return true;
  }

  bool frame(const uint8_t* s, size_t n) {
    if (n < 6 || s[0] != 8 || nComp_) return false;
    h_ = be16(s + 1);
    w_ = be16(s + 3);
    nComp_ = s[5];
    if (!w_ || !h_ || (nComp_ != 1 && nComp_ != 3) || n < 6u + 3u * nComp_) return false;
    for (uint8_t i = 0; i < nComp_; ++i) {
      Comp& c = comp_[i];
      c.id = s[6 + 3 * i];
      c.h = s[7 + 3 * i] >> 4;
      c.v = s[7 + 3 * i] & 15;
      c.tq = s[8 + 3 * i];
      if (c.h < 1 || c.h > 4 || c.v < 1 || c.v > 4 || c.tq > 3) return false;
    }
    if (nComp_ == 1) comp_[0].h = comp_[0].v = 1;   // one component: the MCU is a single block whatever it declares
    for (uint8_t i = 1; i < nComp_; ++i)
      if (comp_[i].h > comp_[0].h || comp_[i].v > comp_[0].v) return false;   // luma has the full resolution
    return true;
  }

  bool scanHeader(const uint8_t* s, size_t n) {
    if (!nComp_ || n < 1 || s[0] != nComp_ || n < 4u + 2u * nComp_) return false;
    for (uint8_t i = 0; i < nComp_; ++i) {
      Comp& c = comp_[i];
      if (s[1 + 2 * i] != c.id) return false;
      c.td = s[2 + 2 * i] >> 4;
      c.ta = s[2 + 2 * i] & 15;
      if (c.td > 1 || c.ta > 1 || !(haveH_ >> c.td & 1) || !(haveH_ >> (2 + c.ta) & 1)) return false;
    }
    return haveQ_ >> comp_[0].tq & 1;
  }

  // ---- bit reader: acc_ holds bits_ valid bits at its top; zeros are fed past the data and counted ----
  void fill() {
    while (bits_ <= 24) {
      uint32_t b = 0;
      if (p_ < end_ && !marker_) {
        b = *p_++;
        if (b == 0xFF) {
          if (p_ < end_ && *p_ == 0) {
            ++p_;
          } else {   // a marker (RSTn, EOI) or the end of the buffer
            --p_;
            marker_ = true;
            b = 0;
          }
        }
      } else {
        marker_ = true;
      }
      if (marker_) fed_ += 8;
      acc_ |= b << (24 - bits_);
      bits_ += 8;
    }
  }
  void drop(uint32_t n) {
    acc_ <<= n;
    bits_ -= n;
  }
  int symbol(const Huff& h) {
    if (bits_ < 16) fill();
    const uint16_t e = h.fast[acc_ >> 24];
    if (e) {
      drop(e >> 8);
      return e & 0xFF;
    }
    const uint32_t code = acc_ >> 16;
    for (int l = 9; l <= 16; ++l) {
      if (code >= h.limit[l]) continue;
      const uint32_t k = h.first[l] + ((code >> (16 - l)) - h.minCode[l]);
      if (k >= h.count) return -1;
      drop(uint32_t(l));
      return h.vals[k];
    }
    return -1;
  }

  // One 8 x 8 block. `q` (luma only): the quantiser steps of the edge band; null for chroma, which is only skipped.
  bool block(Comp& c, const uint16_t* q, uint32_t& edge) {
    const int s = symbol(huff_[c.td]);
    if (s < 0 || s > 11) return false;
    if (s) {
      if (bits_ < 16) fill();
      int32_t v = int32_t(acc_ >> (32 - s));
      if (v < (1 << (s - 1))) v -= (1 << s) - 1;
      drop(uint32_t(s));
      c.pred = int16_t(c.pred + v);
    }
    const Huff& ac = huff_[2 + c.ta];
    edge = 0;
    for (int k = 1; k < 64;) {
      const int rs = symbol(ac);
      if (rs < 0) return false;
      const int size = rs & 15;
      k += rs >> 4;
      if (!size) {
        if (rs != 0xF0) break;   // end of block
        ++k;
        continue;
      }
      if (k > 63) return false;
      if (bits_ < 16) fill();
      if (q && k >= kBandLo && k <= kBandHi) {
        uint32_t v = acc_ >> (32 - size);
        if (v < (1u << (size - 1))) v = (1u << size) - 1u - v;   // |value|
        v *= q[k];
        if (v > kCore) edge += v - kCore;
      }
      drop(uint32_t(size));
      ++k;
    }
    return true;
  }

  bool scan() {
    const uint32_t mw = 8u * comp_[0].h, mh = 8u * comp_[0].v;
    const uint32_t cols = (w_ + mw - 1u) / mw, rows = (h_ + mh - 1u) / mh;
    const uint16_t* q = q_[comp_[0].tq];
    acc_ = bits_ = fed_ = 0;
    marker_ = false;
    for (uint8_t i = 0; i < nComp_; ++i) comp_[i].pred = 0;
    uint32_t left = restart_;
    for (uint32_t my = 0; my < rows; ++my) {
      for (uint32_t mx = 0; mx < cols; ++mx) {
        if (restart_ && left == 0) {
          if (!nextRestart()) return false;
          left = restart_;
        }
        --left;   // unused without restart intervals
        for (uint8_t i = 0; i < nComp_; ++i) {
          for (uint8_t v = 0; v < comp_[i].v; ++v) {
            for (uint8_t h = 0; h < comp_[i].h; ++h) {
              uint32_t e = 0;
              if (!block(comp_[i], i ? nullptr : q, e)) return false;
              if (!i) luma(mx * comp_[0].h + h, my * comp_[0].v + v, e);
            }
          }
        }
        if (fed_ > bits_) return false;   // bits after the end of the data were used: the frame was cut short
      }
    }
    return true;
  }

  bool nextRestart() {
    while (p_ + 1 < end_ && p_[0] == 0xFF && p_[1] == 0xFF) ++p_;
    if (end_ - p_ < 2 || p_[0] != 0xFF || p_[1] < 0xD0 || p_[1] > 0xD7) return false;
    p_ += 2;
    acc_ = bits_ = fed_ = 0;
    marker_ = false;
    for (uint8_t i = 0; i < nComp_; ++i) comp_[i].pred = 0;
    return true;
  }

  void luma(uint32_t bx, uint32_t by, uint32_t edge) {
    if (bx >= mapW_ || by >= mapH_) return;   // padding of the last MCU column / row
    int32_t y = (int32_t(comp_[0].pred) * q_[comp_[0].tq][0] + 4) / 8 + 128;
    y = y < 0 ? 0 : y > 255 ? 255 : y;
    lumaSum_ += uint32_t(y);
    ++lumaBlocks_;
    if (y >= kClipLuma) ++clipped_;
    edgeSum_ += edge;
    if (map_) map_[size_t(by) * mapW_ + bx] = uint8_t(y);
  }

  const uint8_t* p_ = nullptr;
  const uint8_t* end_ = nullptr;
  uint32_t acc_ = 0, bits_ = 0, fed_ = 0;
  bool marker_ = false;
  uint16_t w_ = 0, h_ = 0, restart_ = 0;
  uint8_t nComp_ = 0, haveQ_ = 0, haveH_ = 0;
  Comp comp_[3] = {};
  uint16_t q_[4][kBandHi + 1] = {};
  Huff huff_[4];                 // DC 0, DC 1, AC 0, AC 1
  uint8_t* map_ = nullptr;
  uint32_t mapW_ = 0, mapH_ = 0;
  uint64_t lumaSum_ = 0, edgeSum_ = 0;
  uint32_t lumaBlocks_ = 0, clipped_ = 0;
};

}  // namespace rehber::poc::frame
