#pragma once
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include "../haptics/HapticClock.h"
#include "../haptics/TactonHaptic.h"
#include "../health/WearFitMonitor.h"
#include "ComfortGuard.h"
#include "LowLightAssist.h"
// Low-latency wristband reading primitives (C++17, zero heap allocation, real-time bounded):
//  1) FastJpegGate: <1 ms on-device pre-upload quality gate & burst sharpness picker
//     (rejects covered/pitch-black lenses locally instead of wasting 10-25 s on cellular).
//  2) FastLinkProfile: cellular framing parameters (1460 B upload, 1024 B burst recv,
//     TLS session resumption, compact 1024x768/1280x960 JPEG budget) + deterministic RTT model.
//  3) StreamingMp3Pipeline: zero-pre-scan progressive MPEG2 Layer III (16 kHz mono 32 kbps)
//     decoder/player — starts speaking after just 2 validated frames (288 B = 72 ms audio)
//     while remaining chunks are still arriving from the modem.
//  4) FastReadOrchestrator: skips cold GNSS clock when headroom is valid, skips aim prompt in
//     1-press expert mode, overlaps modem warmup with capture when battery headroom permits,
//     and supports 0-ms local audio replay from LastReadCache.
namespace rehber::system {

// ---- 1. On-device Pre-Upload JPEG Quality Gate & Burst Sharpness Picker ----
struct FrameCandidate {
  const uint8_t* jpeg = nullptr;
  size_t bytes = 0;
  uint8_t meanLuma = 128;
  uint16_t width = 1280;
  uint16_t height = 960;
  uint16_t clippedWhitePermille = 0;  // 0..1000 fraction of saturated pixels (>=245) for glare
  uint16_t sharpnessScore = 0;        // 0 = not computed (fallback to JPEG size); else edge metric (poc/FrameSharpness.h)
};

enum class GateVerdict : uint8_t {
  Ok = 0,
  InvalidJpeg,
  TooDark,
  Overexposed,
  TooSmallLikelyCovered,
  TooLarge,
  GlareDetected,
  TooBlurry,
};

struct FastJpegGateConfig {
  uint8_t minLuma = 18;
  uint8_t maxLuma = 250;
  size_t minJpegBytes = 2500;
  size_t maxJpegBytes = 180000;
  uint16_t maxClippedWhitePermille = 150;  // >15% blown-out highlights -> specular glare
  uint16_t minSharpnessScore = 35;         // applied when frame.sharpnessScore > 0
  uint16_t minBytesPerKilopixel = 0;       // optional strict JPEG entropy floor (e.g. 12 B/kpix)
};

inline bool hasValidJpegMarkers(const uint8_t* data, size_t len) {
  return data != nullptr && len >= 4 && data[0] == 0xFFu && data[1] == 0xD8u &&
         data[len - 2] == 0xFFu && data[len - 1] == 0xD9u;
}

inline GateVerdict evaluateFrame(const FrameCandidate& frame, FastJpegGateConfig cfg = {}) {
  if (!hasValidJpegMarkers(frame.jpeg, frame.bytes)) return GateVerdict::InvalidJpeg;
  if (frame.bytes > cfg.maxJpegBytes) return GateVerdict::TooLarge;
  if (frame.meanLuma < cfg.minLuma) return GateVerdict::TooDark;
  if (frame.meanLuma > cfg.maxLuma) return GateVerdict::Overexposed;
  if (frame.clippedWhitePermille > cfg.maxClippedWhitePermille) return GateVerdict::GlareDetected;
  if (frame.bytes < cfg.minJpegBytes) return GateVerdict::TooSmallLikelyCovered;
  if (frame.sharpnessScore > 0u && cfg.minSharpnessScore > 0u &&
      frame.sharpnessScore < cfg.minSharpnessScore) {
    return GateVerdict::TooBlurry;
  }
  if (cfg.minBytesPerKilopixel > 0u && frame.width > 0u && frame.height > 0u) {
    const uint64_t kpix = (uint64_t(frame.width) * uint64_t(frame.height)) / 1000u;
    if (kpix > 0u && uint64_t(frame.bytes) < kpix * cfg.minBytesPerKilopixel) {
      return GateVerdict::TooBlurry;
    }
  }
  return GateVerdict::Ok;
}

// Instant Turkish pre-flight coaching before wasting cellular/BLE seconds on a bad frame.
inline const char* gateCoachingTurkish(GateVerdict verdict) {
  switch (verdict) {
    case GateVerdict::TooDark:
      return "Çok karanlık, ışığı açıyorum.";
    case GateVerdict::Overexposed:
      return "Görüntü çok parlak, bileğini hafif eğ.";
    case GateVerdict::GlareDetected:
      return "Parlama var, bileğini hafif eğ.";
    case GateVerdict::TooBlurry:
      return "Bulanık görünüyor, biraz uzaklaştırıp kolunu sabit tut.";
    case GateVerdict::TooSmallLikelyCovered:
      return "Kamera kapalı olabilir, lensi kontrol et.";
    case GateVerdict::InvalidJpeg:
    case GateVerdict::TooLarge:
      return "Görüntü okunamadı, tekrar dene.";
    default:
      return "";
  }
}

// Selects the sharpest valid frame from a short camera burst (2-3 frames).
// With a measured sharpnessScore (poc/FrameSharpness.h) the higher score wins. A frame without one only wins when no
// frame has one: the probe measures every intact camera JPEG, so a missing score next to a measured one is a damaged
// frame. Without any score the byte size decides: at fixed JPEG quantization sharper text edges give a larger file,
// but so does sensor noise, so it only compares frames taken at the same gain.
// Returns index in [0, count) or count if no candidate passes the gate.
inline size_t selectSharpestBurst(const FrameCandidate* frames, size_t count,
                                  FastJpegGateConfig cfg = {},
                                  GateVerdict* lastFailure = nullptr) {
  size_t bestIdx = count;
  GateVerdict failure = GateVerdict::InvalidJpeg;
  for (size_t i = 0; i < count; ++i) {
    const GateVerdict v = evaluateFrame(frames[i], cfg);
    if (v != GateVerdict::Ok) {
      failure = v;
      continue;
    }
    if (bestIdx == count || frames[i].sharpnessScore > frames[bestIdx].sharpnessScore ||
        (frames[i].sharpnessScore == frames[bestIdx].sharpnessScore && frames[i].bytes > frames[bestIdx].bytes)) {
      bestIdx = i;
    }
  }
  if (lastFailure) *lastFailure = (bestIdx == count) ? failure : GateVerdict::Ok;
  return bestIdx;
}

// ---- 2. Cellular Transfer Framing & Latency Model ----
struct FastLinkProfile {
  uint16_t uploadChunkBytes;
  uint16_t recvChunkBytes;
  uint16_t recvPollDelayMs;
  uint16_t emptyReadBackoffMs;
  bool tlsSessionCache;
  uint32_t targetJpegBytes;

  // Baseline V10 CellularOcrUpload framing (512 B send, 128 B recv + 50 ms delay, UXGA 120 KB)
  static constexpr FastLinkProfile v10Baseline() {
    return {512, 128, 50, 50, false, 120000};
  }

  // Tuned fast profile (1460 B MSS send, 1024 B immediate drain recv, resumed TLS, 48 KB JPEG)
  static constexpr FastLinkProfile fastV83() {
    return {1460, 1024, 0, 20, true, 48000};
  }

  // Deterministic transport time estimate (ms) including AT framing overhead & TLS handshake.
  uint32_t estimateTransferMs(size_t jpegBytes, size_t mp3Bytes,
                              uint32_t uplinkBytesPerSec = 25000,
                              uint32_t downlinkBytesPerSec = 45000,
                              uint32_t atRoundTripMs = 35) const {
    if (uploadChunkBytes == 0u || recvChunkBytes == 0u || uplinkBytesPerSec == 0u ||
        downlinkBytesPerSec == 0u) {
      return UINT32_MAX;
    }
    const uint32_t tlsMs = tlsSessionCache ? 280u : 1450u;
    const uint32_t upChunks = uint32_t((jpegBytes + uploadChunkBytes - 1u) / uploadChunkBytes);
    const uint32_t downChunks = uint32_t((mp3Bytes + recvChunkBytes - 1u) / recvChunkBytes);
    const uint32_t upWireMs = uint32_t((uint64_t(jpegBytes) * 1000u) / uplinkBytesPerSec);
    const uint32_t downWireMs = uint32_t((uint64_t(mp3Bytes) * 1000u) / downlinkBytesPerSec);
    const uint32_t upAtMs = upChunks * atRoundTripMs;
    const uint32_t downAtMs = downChunks * (recvPollDelayMs + (atRoundTripMs / 2u));
    return tlsMs + upWireMs + upAtMs + downWireMs + downAtMs;
  }
};

// ---- 3. Progressive Streaming MP3 Pipeline (Zero Pre-Scan Delay) ----
// Contract: untagged MPEG2 Layer III, 32 kbps, 16 kHz, mono (144 or 145 B / frame, 576 samples = 36 ms).
inline size_t streamingMp3FrameBytes(const uint8_t* p, size_t left) {
  if (!p || left < 4u || p[0] != 0xFFu || p[1] != 0xF3u ||
      (p[2] & 0xFCu) != 0x48u || (p[3] & 0xC0u) != 0xC0u || (p[3] & 3u) == 2u) {
    return 0;
  }
  const size_t bytes = 144u + ((p[2] >> 1u) & 1u);
  return bytes <= left ? bytes : 0;
}

struct StreamingAudioSink {
  virtual ~StreamingAudioSink() = default;
  virtual bool start(uint32_t nowMs) = 0;
  virtual bool stop() = 0;
  virtual size_t writeMono(const int16_t* pcm, size_t samples, uint32_t nowMs) = 0;
};

struct StreamingMp3Decoder {
  virtual ~StreamingMp3Decoder() = default;
  virtual bool begin() = 0;
  virtual bool decode(const uint8_t* frame, size_t bytes, int16_t* pcm, size_t& samples) = 0;
  virtual void end() = 0;
};

enum class StreamState : uint8_t { Idle, Buffering, Playing, Draining, Done, Fault };
enum class StreamFault : uint8_t {
  None, Format, Duration, Decoder, Audio, StallTimeout, PollLate, Overflow, Cancelled
};

class StreamingMp3Pipeline {
 public:
  static constexpr size_t kRingCapacity = 2048;   // ~14 MP3 frames (~504 ms jitter buffer)
  static constexpr uint16_t kMaxFrames = 1694;    // 61 s hard speech cap
  static constexpr uint8_t kDefaultStartFrames = 2;  // 72 ms pre-buffer -> instant TTFA!

  StreamingMp3Pipeline(StreamingAudioSink& sink, StreamingMp3Decoder& decoder,
                       uint8_t startFrames = kDefaultStartFrames)
      : sink_(sink), decoder_(decoder), startFrames_(startFrames < 1 ? 1 : startFrames) {}

  bool begin(uint32_t nowMs) {
    if (active()) return false;
    head_ = tail_ = used_ = 0;
    framesDecoded_ = 0;
    pcmAt_ = pcmCount_ = 0;
    eof_ = audioRunning_ = decoderOpen_ = false;
    firstAudioAtMs_ = 0;
    hasFirstAudio_ = false;
    fault_ = StreamFault::None;
    startedAt_ = lastPoll_ = lastDataAt_ = nowMs;
    state_ = StreamState::Buffering;
    return true;
  }

  size_t freeSpace() const { return kRingCapacity - used_; }
  size_t bufferedBytes() const { return used_; }

  bool pushBytes(const uint8_t* data, size_t len, uint32_t nowMs) {
    if (!active() || eof_) return false;
    if (len == 0) return true;
    if (!data || len > freeSpace()) {
      fail(StreamFault::Overflow);
      return false;
    }
    for (size_t i = 0; i < len; ++i) {
      ring_[tail_] = data[i];
      tail_ = (tail_ + 1u) % kRingCapacity;
    }
    used_ += len;
    lastDataAt_ = nowMs;
    return true;
  }

  void markEof(uint32_t nowMs) {
    if (!active()) return;
    eof_ = true;
    lastDataAt_ = nowMs;
  }

  void stop() {
    if (active()) fail(StreamFault::Cancelled);
  }

  void poll(uint32_t nowMs, bool inhibited = false) {
    if (!active()) return;
    if (inhibited) {
      fail(StreamFault::Cancelled);
      return;
    }
    if (uint32_t(nowMs - lastPoll_) > 100u) {
      fail(StreamFault::PollLate);
      return;
    }
    lastPoll_ = nowMs;
    if (uint32_t(nowMs - startedAt_) >= 65000u) {
      fail(StreamFault::StallTimeout);
      return;
    }

    if (state_ == StreamState::Buffering) {
      if (!eof_ && uint32_t(nowMs - lastDataAt_) >= 10000u) {
        fail(StreamFault::StallTimeout);
        return;
      }
      const uint8_t ready = countValidHeadFrames();
      if (ready == 0xFFu) {
        fail(StreamFault::Format);
        return;
      }
      const bool enoughToStart = ready >= startFrames_ || (eof_ && ready >= 1u);
      if (!enoughToStart) {
        if (eof_ && used_ > 0) fail(StreamFault::Format);
        else if (eof_ && used_ == 0) fail(StreamFault::Format);
        return;
      }
      if (!decoder_.begin()) {
        fail(StreamFault::Decoder);
        return;
      }
      decoderOpen_ = true;
      if (!sink_.start(nowMs)) {
        fail(StreamFault::Audio);
        return;
      }
      audioRunning_ = true;
      state_ = StreamState::Playing;
      // Fall through to decode first frame immediately in the SAME poll!
    }

    if (state_ == StreamState::Draining) {
      if (uint32_t(nowMs - drainAt_) >= 30u) {
        const bool ok = sink_.stop();
        audioRunning_ = false;
        if (decoderOpen_) {
          decoder_.end();
          decoderOpen_ = false;
        }
        state_ = ok ? StreamState::Done : StreamState::Fault;
        fault_ = ok ? StreamFault::None : StreamFault::Audio;
      }
      return;
    }

    // Playing state: drain current PCM first, else decode next complete validated frame.
    if (pcmAt_ < pcmCount_) {
      const size_t wrote = sink_.writeMono(pcm_ + pcmAt_, pcmCount_ - pcmAt_, nowMs);
      if (wrote > pcmCount_ - pcmAt_) {
        fail(StreamFault::Audio);
        return;
      }
      if (wrote > 0 && !hasFirstAudio_) {
        hasFirstAudio_ = true;
        firstAudioAtMs_ = nowMs;
      }
      pcmAt_ += wrote;
      return;
    }

    if (used_ < 4u) {
      if (eof_) {
        if (used_ > 0u) {
          fail(StreamFault::Format);
          return;
        }
        state_ = StreamState::Draining;
        drainAt_ = nowMs;
      } else if (uint32_t(nowMs - lastDataAt_) >= 10000u) {
        fail(StreamFault::StallTimeout);
      }
      return;
    }

    uint8_t hdr[4];
    peekBytes(0, hdr, 4u);
    // Validate 4-byte sync header before checking complete frame length.
    if (hdr[0] != 0xFFu || hdr[1] != 0xF3u || (hdr[2] & 0xFCu) != 0x48u ||
        (hdr[3] & 0xC0u) != 0xC0u || (hdr[3] & 3u) == 2u) {
      fail(StreamFault::Format);
      return;
    }
    const size_t frameLen = 144u + ((hdr[2] >> 1u) & 1u);
    if (used_ < frameLen) {
      if (eof_) {
        fail(StreamFault::Format);
      } else if (uint32_t(nowMs - lastDataAt_) >= 10000u) {
        fail(StreamFault::StallTimeout);
      }
      return;
    }
    if (++framesDecoded_ > kMaxFrames) {
      fail(StreamFault::Duration);
      return;
    }

    uint8_t frameBuf[145];
    popBytes(frameBuf, frameLen);
    pcmCount_ = 0;
    if (!decoder_.decode(frameBuf, frameLen, pcm_, pcmCount_) || pcmCount_ != 576u) {
      fail(StreamFault::Decoder);
      return;
    }
    pcmAt_ = 0;
    // Immediately push initial PCM samples in the same poll for minimal TTFA!
    const size_t wrote = sink_.writeMono(pcm_, pcmCount_, nowMs);
    if (wrote > pcmCount_) {
      fail(StreamFault::Audio);
      return;
    }
    if (wrote > 0 && !hasFirstAudio_) {
      hasFirstAudio_ = true;
      firstAudioAtMs_ = nowMs;
    }
    pcmAt_ += wrote;
  }

  bool active() const {
    return state_ == StreamState::Buffering || state_ == StreamState::Playing ||
           state_ == StreamState::Draining;
  }
  StreamState state() const { return state_; }
  StreamFault fault() const { return fault_; }
  uint16_t framesDecoded() const { return framesDecoded_; }
  bool hasFirstAudio() const { return hasFirstAudio_; }
  uint32_t timeToFirstAudioMs() const {
    return hasFirstAudio_ ? uint32_t(firstAudioAtMs_ - startedAt_) : 0u;
  }

 private:
  void peekBytes(size_t offset, uint8_t* dst, size_t len) const {
    for (size_t i = 0; i < len; ++i) {
      dst[i] = ring_[(head_ + offset + i) % kRingCapacity];
    }
  }

  void popBytes(uint8_t* dst, size_t len) {
    for (size_t i = 0; i < len; ++i) {
      dst[i] = ring_[head_];
      head_ = (head_ + 1u) % kRingCapacity;
    }
    used_ -= len;
  }

  // Returns count of complete valid frames at ring head (up to startFrames_), or 0xFF on format error.
  uint8_t countValidHeadFrames() const {
    size_t off = 0;
    uint8_t count = 0;
    while (count < startFrames_ && used_ - off >= 4u) {
      uint8_t hdr[4];
      peekBytes(off, hdr, 4u);
      if (hdr[0] != 0xFFu || hdr[1] != 0xF3u || (hdr[2] & 0xFCu) != 0x48u ||
          (hdr[3] & 0xC0u) != 0xC0u || (hdr[3] & 3u) == 2u) {
        return 0xFFu;
      }
      const size_t frameLen = 144u + ((hdr[2] >> 1u) & 1u);
      if (used_ - off < frameLen) break;
      off += frameLen;
      ++count;
    }
    return count;
  }

  void fail(StreamFault why) {
    if (audioRunning_) {
      sink_.stop();
      audioRunning_ = false;
    }
    if (decoderOpen_) {
      decoder_.end();
      decoderOpen_ = false;
    }
    head_ = tail_ = used_ = pcmAt_ = pcmCount_ = 0;
    state_ = StreamState::Fault;
    fault_ = why;
  }

  StreamingAudioSink& sink_;
  StreamingMp3Decoder& decoder_;
  uint8_t startFrames_;
  uint8_t ring_[kRingCapacity]{};
  size_t head_ = 0, tail_ = 0, used_ = 0;
  int16_t pcm_[2304]{};
  size_t pcmAt_ = 0, pcmCount_ = 0;
  uint16_t framesDecoded_ = 0;
  uint32_t startedAt_ = 0, lastPoll_ = 0, lastDataAt_ = 0, drainAt_ = 0, firstAudioAtMs_ = 0;
  bool eof_ = false, audioRunning_ = false, decoderOpen_ = false, hasFirstAudio_ = false;
  StreamState state_ = StreamState::Idle;
  StreamFault fault_ = StreamFault::None;
};

// ---- 4. Fast Read Orchestrator (Clock-Reuse + 1-Press Expert + Parallel Warmup) ----
enum class FastReadState : uint8_t {
  Idle,
  ClockAcquire,
  AimWait,
  CaptureAndWarm,
  LocalGateReject,
  ModemConnect,
  UploadAndStream,
  Done,
  Fault,
};

enum class FastReadStep : uint8_t { Waiting, Ready, Failed };

struct FastReadPolicy {
  bool reuseValidClock = true;       // Skip 15-60 s cold GNSS when RTC headroom is still valid
  bool expertOnePress = true;        // Skip 3-5 s aim voice prompt + 2nd press
  bool allowParallelWarmup = true;   // Wake modem while camera captures when battery permits
  FastJpegGateConfig gate{};
};

struct FastReadIo {
  virtual ~FastReadIo() = default;
  virtual bool canBegin() const = 0;
  virtual bool hasValidClockHeadroom(uint32_t nowMs) const = 0;
  virtual bool startClock(uint32_t nowMs) = 0;
  virtual FastReadStep clockProgress(uint32_t nowMs) = 0;
  virtual bool startAimPrompt(uint32_t nowMs) = 0;
  virtual bool aimPromptDone() const = 0;
  virtual bool startCapture(uint32_t nowMs) = 0;
  virtual FastReadStep captureProgress(uint32_t nowMs) = 0;
  virtual bool canParallelWarmModem() const = 0;
  virtual bool startModem(uint32_t nowMs) = 0;
  virtual FastReadStep modemProgress(uint32_t nowMs) = 0;
  virtual size_t burstFrames(FrameCandidate* out, size_t maxCount) const = 0;
  virtual void notifyLocalReject(GateVerdict verdict, uint32_t nowMs) = 0;
  virtual bool startUploadStream(const FrameCandidate& chosen, uint32_t nowMs) = 0;
  virtual FastReadStep uploadStreamProgress(uint32_t nowMs) = 0;
  virtual void cancelAll(uint32_t nowMs) = 0;
};

class FastReadOrchestrator {
 public:
  explicit FastReadOrchestrator(FastReadIo& io, FastReadPolicy policy = {})
      : io_(io), policy_(policy) {}

  bool begin(uint32_t nowMs) {
    if (active()) return false;
    if (!io_.canBegin()) {
      state_ = FastReadState::Fault;
      return false;
    }
    startedAt_ = lastPoll_ = nowMs;
    modemStarted_ = false;
    lastVerdict_ = GateVerdict::Ok;
    clockSkipped_ = false;
    aimSkipped_ = false;
    parallelUsed_ = false;

    if (policy_.reuseValidClock && io_.hasValidClockHeadroom(nowMs)) {
      clockSkipped_ = true;
      return enterPostClock(nowMs);
    }
    if (!io_.startClock(nowMs)) {
      state_ = FastReadState::Fault;
      return false;
    }
    state_ = FastReadState::ClockAcquire;
    return true;
  }

  bool confirmAim(uint32_t nowMs) {
    if (state_ != FastReadState::AimWait) return false;
    return enterCapture(nowMs);
  }

  void cancel(uint32_t nowMs) {
    if (!active()) return;
    io_.cancelAll(nowMs);
    state_ = FastReadState::Fault;
  }

  void poll(uint32_t nowMs, bool inhibited = false) {
    if (!active()) return;
    if (inhibited || uint32_t(nowMs - lastPoll_) > 100u) {
      cancel(nowMs);
      return;
    }
    lastPoll_ = nowMs;

    switch (state_) {
      case FastReadState::ClockAcquire: {
        const auto s = io_.clockProgress(nowMs);
        if (s == FastReadStep::Failed) {
          cancel(nowMs);
        } else if (s == FastReadStep::Ready) {
          enterPostClock(nowMs);
        }
        break;
      }
      case FastReadState::AimWait:
        break;
      case FastReadState::CaptureAndWarm: {
        if (modemStarted_) {
          if (io_.modemProgress(nowMs) == FastReadStep::Failed) {
            cancel(nowMs);
            return;
          }
        }
        const auto s = io_.captureProgress(nowMs);
        if (s == FastReadStep::Failed) {
          cancel(nowMs);
          return;
        }
        if (s == FastReadStep::Ready) {
          FrameCandidate frames[4];
          const size_t n = io_.burstFrames(frames, 4);
          GateVerdict verdict = GateVerdict::InvalidJpeg;
          const size_t best = selectSharpestBurst(frames, n, policy_.gate, &verdict);
          lastVerdict_ = verdict;
          if (best >= n) {
            io_.cancelAll(nowMs);
            io_.notifyLocalReject(verdict, nowMs);
            state_ = FastReadState::LocalGateReject;
            return;
          }
          chosen_ = frames[best];
          if (!modemStarted_) {
            if (!io_.startModem(nowMs)) {
              cancel(nowMs);
              return;
            }
            modemStarted_ = true;
          }
          state_ = FastReadState::ModemConnect;
        }
        break;
      }
      case FastReadState::ModemConnect: {
        const auto s = io_.modemProgress(nowMs);
        if (s == FastReadStep::Failed) {
          cancel(nowMs);
        } else if (s == FastReadStep::Ready) {
          if (!io_.startUploadStream(chosen_, nowMs)) {
            cancel(nowMs);
          } else {
            state_ = FastReadState::UploadAndStream;
          }
        }
        break;
      }
      case FastReadState::UploadAndStream: {
        const auto s = io_.uploadStreamProgress(nowMs);
        if (s == FastReadStep::Failed) cancel(nowMs);
        else if (s == FastReadStep::Ready) state_ = FastReadState::Done;
        break;
      }
      default:
        break;
    }
  }

  bool active() const {
    return state_ == FastReadState::ClockAcquire || state_ == FastReadState::AimWait ||
           state_ == FastReadState::CaptureAndWarm || state_ == FastReadState::ModemConnect ||
           state_ == FastReadState::UploadAndStream;
  }
  FastReadState state() const { return state_; }
  GateVerdict lastVerdict() const { return lastVerdict_; }
  const FrameCandidate& chosenFrame() const { return chosen_; }
  bool clockSkipped() const { return clockSkipped_; }
  bool aimSkipped() const { return aimSkipped_; }
  bool parallelWarmupUsed() const { return parallelUsed_; }

 private:
  bool enterPostClock(uint32_t nowMs) {
    if (policy_.expertOnePress) {
      aimSkipped_ = true;
      return enterCapture(nowMs);
    }
    if (!io_.startAimPrompt(nowMs)) {
      cancel(nowMs);
      return false;
    }
    state_ = FastReadState::AimWait;
    return true;
  }

  bool enterCapture(uint32_t nowMs) {
    if (!io_.startCapture(nowMs)) {
      cancel(nowMs);
      return false;
    }
    if (policy_.allowParallelWarmup && io_.canParallelWarmModem()) {
      if (io_.startModem(nowMs)) {
        modemStarted_ = true;
        parallelUsed_ = true;
      }
    }
    state_ = FastReadState::CaptureAndWarm;
    return true;
  }

  FastReadIo& io_;
  FastReadPolicy policy_;
  FastReadState state_ = FastReadState::Idle;
  GateVerdict lastVerdict_ = GateVerdict::Ok;
  FrameCandidate chosen_{};
  uint32_t startedAt_ = 0, lastPoll_ = 0;
  bool modemStarted_ = false;
  bool clockSkipped_ = false, aimSkipped_ = false, parallelUsed_ = false;
};

// ---- 5. Instant (<50 ms) On-Wrist Local Fast-Path Answers (Zero Camera / Zero Network) ----
enum class LocalQueryKind : uint8_t {
  None = 0,
  HapticTime,
  BatteryStatus,
  RoomLightStatus,
  WearComfortStatus,
  RepeatLast,
  SilentModeToggle,
};

struct LocalDeviceSnapshot {
  uint8_t hour24 = 0;
  uint8_t minute = 0;
  bool clockValid = false;
  uint8_t batteryPercent = 100;
  bool charging = false;
  uint8_t ambientLuma = 128;
  bool ambientValid = false;
  health::FitAdvice fit = health::FitAdvice::Good;
  ThermalLevel thermal = ThermalLevel::Normal;
  bool quietMode = false;
  haptics::ClockTiming clockTiming = haptics::ClockTiming::standard();
  const char* lastReadSummary = nullptr;
};

struct LocalFastAnswer {
  bool handled = false;
  bool useClockPattern = false;
  bool silentHapticOnly = false;
  haptics::TactonId tacton = haptics::TactonId::None;
  haptics::ClockPattern clockPattern{};
  char spoken[128]{};
};

// Rounds single-cell Li-Po resting voltage (mV) to nearest 5% for natural spoken battery reports.
constexpr uint8_t lipoPercentFromMv(uint16_t mv) {
  if (mv <= 3300u) return 0u;
  if (mv >= 4180u) return 100u;
  const uint32_t raw = uint32_t(mv - 3300u) * 100u / 880u;
  const uint32_t rounded = ((raw + 2u) / 5u) * 5u;
  return uint8_t(rounded > 100u ? 100u : rounded);
}

inline LocalFastAnswer resolveLocalFastPath(LocalQueryKind query, const LocalDeviceSnapshot& snap) {
  LocalFastAnswer ans{};
  switch (query) {
    case LocalQueryKind::HapticTime: {
      ans.handled = true;
      ans.silentHapticOnly = snap.quietMode;
      if (!snap.clockValid) {
        ans.tacton = haptics::TactonId::ReadFailed;
        std::snprintf(ans.spoken, sizeof(ans.spoken), "Saat henüz eşitlenmedi.");
        return ans;
      }
      ans.useClockPattern = true;
      ans.clockPattern = haptics::encodeTime(snap.hour24, snap.minute, snap.clockTiming);
      if (!snap.quietMode) {
        std::snprintf(ans.spoken, sizeof(ans.spoken), "Saat %02u:%02u.", unsigned(snap.hour24),
                      unsigned(snap.minute));
      }
      return ans;
    }
    case LocalQueryKind::BatteryStatus: {
      ans.handled = true;
      ans.tacton = haptics::TactonId::ReadAccepted;
      const uint8_t pct = snap.batteryPercent > 100u ? 100u : snap.batteryPercent;
      if (snap.charging) {
        std::snprintf(ans.spoken, sizeof(ans.spoken), "Pil yüzde %u, şarj oluyor.", unsigned(pct));
      } else if (pct <= 15u) {
        std::snprintf(ans.spoken, sizeof(ans.spoken), "Pil düşük, yüzde %u. Yakında şarj et.",
                      unsigned(pct));
      } else {
        std::snprintf(ans.spoken, sizeof(ans.spoken), "Pil yüzde %u.", unsigned(pct));
      }
      return ans;
    }
    case LocalQueryKind::RoomLightStatus: {
      ans.handled = true;
      ans.tacton = haptics::TactonId::LightFinderPing;
      if (!snap.ambientValid) {
        std::snprintf(ans.spoken, sizeof(ans.spoken), "Işık ölçümü hazır değil.");
      } else {
        std::snprintf(ans.spoken, sizeof(ans.spoken), "%s",
                      roomLightTurkishPrompt(classifyRoomLight(snap.ambientLuma)));
      }
      return ans;
    }
    case LocalQueryKind::WearComfortStatus: {
      ans.handled = true;
      ans.tacton = haptics::TactonId::ReadAccepted;
      const char* fitMsg = health::fitAdviceText(snap.fit);
      if (snap.thermal >= ThermalLevel::Hot) {
        std::snprintf(ans.spoken, sizeof(ans.spoken), "%s %s",
                      comfortNoticeText(ComfortNotice::Cooling), fitMsg);
      } else if (fitMsg[0] != '\0') {
        std::snprintf(ans.spoken, sizeof(ans.spoken), "%s Sıcaklık normal.", fitMsg);
      } else {
        std::snprintf(ans.spoken, sizeof(ans.spoken), "Bileklik sıcaklığı normal.");
      }
      return ans;
    }
    case LocalQueryKind::RepeatLast: {
      ans.handled = true;
      ans.tacton = haptics::TactonId::ReadAccepted;
      if (snap.lastReadSummary && snap.lastReadSummary[0] != '\0') {
        std::snprintf(ans.spoken, sizeof(ans.spoken), "%s", snap.lastReadSummary);
      } else {
        std::snprintf(ans.spoken, sizeof(ans.spoken), "Henüz okunmuş bir metin yok.");
      }
      return ans;
    }
    case LocalQueryKind::SilentModeToggle: {
      ans.handled = true;
      ans.silentHapticOnly = !snap.quietMode;
      ans.tacton = haptics::TactonId::KeyClick;
      std::snprintf(ans.spoken, sizeof(ans.spoken), "%s",
                    snap.quietMode ? "Sessiz mod kapandı." : "Sessiz mod açıldı.");
      return ans;
    }
    default:
      return ans;
  }
}

// ---- 6. Speculative Pre-Warm Coordinator (Touch-Down or Wrist-Raise -> Wake Camera/Mic/BLE) ----
struct PreWarmConfig {
  uint32_t idleHoldMs = 3500;          // auto-release if user does not follow through
  uint8_t minBatteryPercent = 15;      // skip speculative warmup on very low battery
  int16_t wristRaiseMinPitchDeg = 25;  // wrist raised toward face/text
  int16_t wristRaiseMaxPitchDeg = 85;
  int16_t wristRaiseMaxRollDeg = 35;
};

struct PreWarmRequest {
  bool camera = false;
  bool mic = false;
  bool bleHighPriority = false;
};

class PreWarmCoordinator {
 public:
  explicit PreWarmCoordinator(PreWarmConfig cfg = {}) : cfg_(cfg) {}

  // Triggered on READ button touch-down (hides ~150-350 ms camera/mic/BLE startup lag).
  PreWarmRequest onTouchDown(uint32_t nowMs, bool thermalCameraAllowed, uint8_t batteryPct,
                             bool privacyShutterClosed) {
    return trigger(nowMs, thermalCameraAllowed, batteryPct, privacyShutterClosed, true, true);
  }

  // Triggered by IMU wrist-raise gesture (only when enabled in preferences & worn).
  PreWarmRequest onWristPose(int16_t pitchDeg, int16_t rollDeg, bool worn, bool gestureEnabled,
                             uint32_t nowMs, bool thermalCameraAllowed, uint8_t batteryPct,
                             bool privacyShutterClosed) {
    const int32_t roll32 = int32_t(rollDeg);
    const int32_t absRoll = roll32 < 0 ? -roll32 : roll32;
    const bool raised = worn && gestureEnabled && pitchDeg >= cfg_.wristRaiseMinPitchDeg &&
                        pitchDeg <= cfg_.wristRaiseMaxPitchDeg &&
                        absRoll <= int32_t(cfg_.wristRaiseMaxRollDeg);
    if (!raised) {
      wasRaised_ = false;
      return current();
    }
    if (!wasRaised_) {
      wasRaised_ = true;
      return trigger(nowMs, thermalCameraAllowed, batteryPct, privacyShutterClosed, true, true);
    }
    return current();
  }

  PreWarmRequest poll(uint32_t nowMs, bool thermalCameraAllowed) {
    if (!active_) return {};
    if (!thermalCameraAllowed) req_.camera = false;
    if (uint32_t(nowMs - armedAtMs_) >= cfg_.idleHoldMs) {
      cancel();
    }
    return req_;
  }

  void cancel() {
    active_ = false;
    req_ = {};
  }

  bool active() const { return active_; }
  PreWarmRequest current() const { return active_ ? req_ : PreWarmRequest{}; }

 private:
  PreWarmRequest trigger(uint32_t nowMs, bool thermalCameraAllowed, uint8_t batteryPct,
                         bool privacyShutterClosed, bool wantCamera, bool wantMic) {
    if (batteryPct < cfg_.minBatteryPercent) {
      cancel();
      return {};
    }
    active_ = true;
    armedAtMs_ = nowMs;
    req_.camera = wantCamera && thermalCameraAllowed && !privacyShutterClosed;
    req_.mic = wantMic;
    req_.bleHighPriority = true;
    return req_;
  }

  PreWarmConfig cfg_;
  bool active_ = false;
  bool wasRaised_ = false;
  uint32_t armedAtMs_ = 0;
  PreWarmRequest req_{};
};

}  // namespace rehber::system
