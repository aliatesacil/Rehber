#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
// Wireless update of the module watch (TELEFONSUZ_AJAN.md section 4.19). A package is 128 bytes and the program image:
//   0 "RHFW"   4 format (1)   5 board   6 zero (2)   8 build (LE32)   12 image size (LE32)   16 SHA-256 of the image
//   48 signature length   49 zero (7)   56 ECDSA P-256 signature (DER) of bytes 0..47, zero-padded to 128
// The signature is checked before the first byte is written, so the server that hands the package out need not be
// trusted: it has no key. An equal or older build is refused, so an old signed program cannot be brought back.
// scripts/firmware/firmware_release.py makes the package. No hardware here; test: tests/poc/firmware_update_test.cpp.
namespace rehber::poc::update {

constexpr size_t kHeaderBytes = 128, kSignedBytes = 48, kSigOffset = 56, kSigMax = 72;
constexpr uint8_t kBoardModule = 1;

enum class UpdateResult : uint8_t { Ok = 0, Format, Signature, Board, NotNewer, Size, Flash, Hash, Short };

struct UpdatePort {
  virtual ~UpdatePort() = default;
  virtual bool verify(const uint8_t* msg, size_t n, const uint8_t* sig, size_t sigLen) = 0;
  virtual bool begin(uint32_t size) = 0;                 // the slot that is not running
  virtual bool write(const uint8_t* p, size_t n) = 0;    // flash and hash
  virtual void digest(uint8_t out[32]) = 0;
  virtual bool activate() = 0;                           // the next start runs the new image, on trial
  virtual void abort() = 0;                              // after begin(): forget what was written
};

inline uint32_t le32(const uint8_t* p) {
  return uint32_t(p[0]) | uint32_t(p[1]) << 8 | uint32_t(p[2]) << 16 | uint32_t(p[3]) << 24;
}

class UpdateReceiver {
 public:
  UpdateReceiver(UpdatePort& port, uint8_t board, uint32_t build, uint32_t slotSize)
      : port_(port), board_(board), build_(build), slot_(slotSize) {}
  ~UpdateReceiver() { drop(); }
  UpdateReceiver(const UpdateReceiver&) = delete;
  UpdateReceiver& operator=(const UpdateReceiver&) = delete;

  UpdateResult feed(const uint8_t* p, size_t n) {
    if (failed_ != UpdateResult::Ok) return failed_;
    if (have_ < kHeaderBytes) {
      const size_t k = n < kHeaderBytes - have_ ? n : kHeaderBytes - have_;
      std::memcpy(head_ + have_, p, k);
      have_ += k;
      p += k;
      n -= k;
      if (have_ < kHeaderBytes) return UpdateResult::Ok;
      const UpdateResult r = open();
      if (r != UpdateResult::Ok) return fail(r);
    }
    if (!n) return UpdateResult::Ok;
    if (n > size_ - written_) return fail(UpdateResult::Size);
    if (!port_.write(p, n)) return fail(UpdateResult::Flash);
    written_ += uint32_t(n);
    return UpdateResult::Ok;
  }

  UpdateResult finish() {
    if (failed_ != UpdateResult::Ok) return failed_;
    if (!open_ || written_ != size_) return fail(UpdateResult::Short);
    uint8_t sum[32];
    port_.digest(sum);
    if (std::memcmp(sum, head_ + 16, sizeof sum) != 0) return fail(UpdateResult::Hash);
    open_ = false;   // activate() ends the write either way
    if (!port_.activate()) return fail(UpdateResult::Flash);
    return UpdateResult::Ok;
  }

 private:
  UpdateResult open() {
    const uint8_t sigLen = head_[48];
    if (std::memcmp(head_, "RHFW", 4) != 0 || head_[4] != 1 || sigLen < 8 || sigLen > kSigMax) return UpdateResult::Format;
    if (!port_.verify(head_, kSignedBytes, head_ + kSigOffset, sigLen)) return UpdateResult::Signature;
    if (head_[5] != board_) return UpdateResult::Board;
    if (le32(head_ + 8) <= build_) return UpdateResult::NotNewer;
    size_ = le32(head_ + 12);
    if (!size_ || size_ > slot_) return UpdateResult::Size;
    if (!port_.begin(size_)) return UpdateResult::Flash;
    open_ = true;
    return UpdateResult::Ok;
  }
  UpdateResult fail(UpdateResult r) {
    drop();
    return failed_ = r;
  }
  void drop() {
    if (open_) port_.abort();
    open_ = false;
  }

  UpdatePort& port_;
  uint8_t board_;
  uint32_t build_, slot_, size_ = 0, written_ = 0;
  size_t have_ = 0;
  uint8_t head_[kHeaderBytes] = {};
  bool open_ = false;
  UpdateResult failed_ = UpdateResult::Ok;
};

// The first start of a new program is a trial: until it is kept, any reset (a crash, an empty cell) starts the old one
// again. Kept: all parts that worked before the update work, and the server answered, so the next update is possible.
// Not after ten minutes: back to the old program, in a quiet moment.
enum class Verdict : uint8_t { Wait = 0, Keep, GoBack };
constexpr uint32_t kTrialMinMs = 30000, kTrialMaxMs = 600000;

class UpdateTrial {
 public:
  void begin(bool pending, uint8_t partsBefore, uint32_t nowMs) {
    running_ = pending;
    before_ = partsBefore;
    sinceMs_ = nowMs;
  }
  bool running() const { return running_; }
  Verdict step(uint32_t nowMs, uint8_t partsNow, bool serverAnswered, bool quiet) {
    if (!running_ || uint32_t(nowMs - sinceMs_) < kTrialMinMs) return Verdict::Wait;
    if (serverAnswered && !(before_ & ~partsNow)) {
      running_ = false;
      return Verdict::Keep;
    }
    if (uint32_t(nowMs - sinceMs_) < kTrialMaxMs || !quiet) return Verdict::Wait;
    running_ = false;
    return Verdict::GoBack;
  }

 private:
  bool running_ = false;
  uint8_t before_ = 0;
  uint32_t sinceMs_ = 0;
};

}  // namespace rehber::poc::update
