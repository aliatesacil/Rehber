#include "../../firmware/haptics/TactonHaptic.h"
#include "../../firmware/system/BlindButtonUx.h"
#include "../../firmware/system/FastReadPipeline.h"
#include <cassert>
#include <cstdio>
#include <vector>

using namespace rehber::system;
using namespace rehber::haptics;

namespace {

std::vector<uint8_t> makeJpegBuf(size_t bytes) {
  std::vector<uint8_t> d(bytes, 0x55);
  d[0] = 0xFF;
  d[1] = 0xD8;
  d[bytes - 2] = 0xFF;
  d[bytes - 1] = 0xD9;
  return d;
}

std::vector<uint8_t> makeMp3Frames(unsigned count) {
  std::vector<uint8_t> d(count * 144u, 0x22);
  for (size_t i = 0; i < d.size(); i += 144u) {
    d[i] = 0xFF;
    d[i + 1] = 0xF3;
    d[i + 2] = 0x48;
    d[i + 3] = 0xC4;
  }
  return d;
}

struct MockSink final : StreamingAudioSink {
  bool running = false;
  size_t maxWrite = 128;
  size_t totalWritten = 0;
  int starts = 0, stops = 0;

  bool start(uint32_t) override {
    ++starts;
    running = true;
    return true;
  }
  bool stop() override {
    ++stops;
    running = false;
    return true;
  }
  size_t writeMono(const int16_t*, size_t samples, uint32_t) override {
    assert(running);
    const size_t n = samples < maxWrite ? samples : maxWrite;
    totalWritten += n;
    return n;
  }
};

struct MockDecoder final : StreamingMp3Decoder {
  bool open = false;
  int decoded = 0;
  bool begin() override {
    open = true;
    return true;
  }
  bool decode(const uint8_t* frame, size_t bytes, int16_t* pcm, size_t& samples) override {
    assert(open && streamingMp3FrameBytes(frame, bytes) == bytes);
    ++decoded;
    samples = 576;
    for (size_t i = 0; i < samples; ++i) pcm[i] = int16_t(i);
    return true;
  }
  void end() override { open = false; }
};

struct MockFastIo final : FastReadIo {
  bool available = true;
  bool clockValid = true;
  bool parallelOk = true;
  int clockCalls = 0, aimCalls = 0, captureCalls = 0, modemCalls = 0, uploadCalls = 0, cancelCalls = 0;
  GateVerdict rejectedVerdict = GateVerdict::Ok;
  std::vector<FrameCandidate> burst;
  FastReadStep capStep = FastReadStep::Ready;
  FastReadStep modemStep = FastReadStep::Ready;
  FastReadStep uploadStep = FastReadStep::Ready;
  size_t uploadedBytes = 0;

  bool canBegin() const override { return available; }
  bool hasValidClockHeadroom(uint32_t) const override { return clockValid; }
  bool startClock(uint32_t) override {
    ++clockCalls;
    return true;
  }
  FastReadStep clockProgress(uint32_t) override { return FastReadStep::Ready; }
  bool startAimPrompt(uint32_t) override {
    ++aimCalls;
    return true;
  }
  bool aimPromptDone() const override { return true; }
  bool startCapture(uint32_t) override {
    ++captureCalls;
    return true;
  }
  FastReadStep captureProgress(uint32_t) override { return capStep; }
  bool canParallelWarmModem() const override { return parallelOk; }
  bool startModem(uint32_t) override {
    ++modemCalls;
    return true;
  }
  FastReadStep modemProgress(uint32_t) override { return modemStep; }
  size_t burstFrames(FrameCandidate* out, size_t maxCount) const override {
    const size_t n = burst.size() < maxCount ? burst.size() : maxCount;
    for (size_t i = 0; i < n; ++i) out[i] = burst[i];
    return n;
  }
  void notifyLocalReject(GateVerdict v, uint32_t) override { rejectedVerdict = v; }
  bool startUploadStream(const FrameCandidate& chosen, uint32_t) override {
    ++uploadCalls;
    uploadedBytes = chosen.bytes;
    return true;
  }
  FastReadStep uploadStreamProgress(uint32_t) override { return uploadStep; }
  void cancelAll(uint32_t) override { ++cancelCalls; }
};

struct MockHapticOut final : TactonOutput {
  uint16_t drive = 0;
  bool setDrive(uint16_t p) override {
    drive = p;
    return true;
  }
};

}  // namespace

int main() {
  // 1. KeyClick crisp 15 ms LRA press feedback
  {
    MockHapticOut out;
    TactonPlayer player(out);
    player.begin(0);
    assert(player.play(TactonId::KeyClick, 0));
    assert(out.drive == 600);
    player.poll(14);
    assert(out.drive == 600);
    player.poll(15);
    assert(out.drive == 0 && !player.busy());
  }

  // 2. Ultra-fast BlindButtonUx: speculative PreWarmCamera on press + 0 ms instant release mode
  {
    BlindButtonUx ux(BlindUxConfig::ultraFast(false));
    assert(ux.poll(true, false, 10) == UserAction::PreWarmCamera);
    assert(ux.poll(false, false, 80) == UserAction::None);
    // Fires after snappy 280 ms window (170 ms faster than 450 ms default)
    assert(ux.poll(false, false, 359) == UserAction::None);
    assert(ux.poll(false, false, 361) == UserAction::ReadOrCapture);

    // Zero post-release wait mode fires ReadOrCapture on release itself (0 ms delay)
    BlindButtonUx instantUx(BlindUxConfig::ultraFast(true));
    assert(instantUx.poll(true, false, 10) == UserAction::PreWarmCamera);
    assert(instantUx.poll(false, false, 70) == UserAction::ReadOrCapture);
  }

  // 3. FastJpegGate & burst sharpness selector
  {
    auto dark = makeJpegBuf(40000);
    auto blurry = makeJpegBuf(34000);
    auto sharp = makeJpegBuf(56000);
    auto tiny = makeJpegBuf(1200);
    FrameCandidate burst[] = {
        {dark.data(), dark.size(), 10, 1280, 960},
        {blurry.data(), blurry.size(), 140, 1280, 960},
        {sharp.data(), sharp.size(), 145, 1280, 960},
        {tiny.data(), tiny.size(), 140, 1280, 960},
    };
    assert(evaluateFrame(burst[0]) == GateVerdict::TooDark);
    assert(evaluateFrame(burst[3]) == GateVerdict::TooSmallLikelyCovered);
    GateVerdict verdict = GateVerdict::InvalidJpeg;
    const size_t picked = selectSharpestBurst(burst, 4, {}, &verdict);
    assert(verdict == GateVerdict::Ok);
    assert(picked == 2);  // Picked sharpest (56 KB) frame automatically!
  }

  // 3b. A measured sharpness (poc/FrameSharpness.h) decides before the byte size. The board's own frames of one box
  // (19 Dec 2026): 127 kB dim and noisy, 61 kB with the LED on and clean, so the bigger JPEG was the worse picture.
  {
    auto noisy = makeJpegBuf(127000);
    auto clean = makeJpegBuf(61000);
    FrameCandidate burst[] = {{noisy.data(), noisy.size(), 46, 1600, 1200}, {clean.data(), clean.size(), 139, 1600, 1200}};
    assert(selectSharpestBurst(burst, 2) == 0);   // nothing measured: the byte size, as before
    burst[0].sharpnessScore = 40;
    burst[1].sharpnessScore = 90;
    assert(selectSharpestBurst(burst, 2) == 1);
    burst[1].sharpnessScore = 0;                  // the probe could not read this one: damaged
    assert(selectSharpestBurst(burst, 2) == 0);
    burst[1].sharpnessScore = 40;                 // a tie goes to the bigger file, then to the first
    assert(selectSharpestBurst(burst, 2) == 0);
    // A blown-out frame loses to one that is not, however sharp; two blown-out frames fail the gate.
    burst[0].sharpnessScore = 200;
    burst[0].clippedWhitePermille = 400;
    assert(selectSharpestBurst(burst, 2) == 1);
    burst[1].clippedWhitePermille = 400;
    GateVerdict verdict = GateVerdict::Ok;
    assert(selectSharpestBurst(burst, 2, {}, &verdict) == 2 && verdict == GateVerdict::GlareDetected);
    // Three frames: an unmeasured one does not hide the sharper of the two measured ones.
    auto mid = makeJpegBuf(80000);
    FrameCandidate three[] = {{noisy.data(), noisy.size(), 46, 1600, 1200}, {mid.data(), mid.size(), 100, 1600, 1200},
                              {clean.data(), clean.size(), 139, 1600, 1200}};
    three[0].sharpnessScore = 40;
    three[2].sharpnessScore = 90;
    assert(selectSharpestBurst(three, 3) == 2);
  }

  // 4. Cellular framing latency savings model: fastV83 vs v10Baseline
  {
    const auto base = FastLinkProfile::v10Baseline();
    const auto fast = FastLinkProfile::fastV83();
    const uint32_t baseMs = base.estimateTransferMs(base.targetJpegBytes, 40000);
    const uint32_t fastMs = fast.estimateTransferMs(fast.targetJpegBytes, 40000);
    assert(baseMs > 30000u);  // Baseline wastes >30 s on 512 B send + 128 B/50 ms recv!
    assert(fastMs < 6000u);   // Tuned profile cuts transfer to <6 s (>5x faster!)
  }

  // 5. StreamingMp3Pipeline: starts audio after ONLY 2 frames (288 B) while stream still arriving!
  {
    auto mp3 = makeMp3Frames(20);  // 2880 bytes total (720 ms audio)
    MockSink sink;
    MockDecoder dec;
    StreamingMp3Pipeline pipe(sink, dec);
    assert(pipe.begin(100));

    // Push first 288 bytes (2 frames) at t=110 — 90% of file has NOT even arrived yet!
    assert(pipe.pushBytes(mp3.data(), 288, 110));
    pipe.poll(110);
    assert(pipe.state() == StreamState::Playing);
    assert(pipe.hasFirstAudio());
    assert(pipe.timeToFirstAudioMs() == 10u);  // Audio started IMMEDIATELY on 2nd frame!
    assert(sink.starts == 1 && dec.decoded == 1 && sink.totalWritten == 128);

    // Feed remaining 18 frames progressively while decoding & draining
    size_t sent = 288;
    uint32_t now = 115;
    while (pipe.active() && now < 5000) {
      if (sent < mp3.size() && pipe.freeSpace() >= 256) {
        const size_t take = (mp3.size() - sent) < 256 ? (mp3.size() - sent) : 256;
        assert(pipe.pushBytes(mp3.data() + sent, take, now));
        sent += take;
        if (sent == mp3.size()) pipe.markEof(now);
      }
      pipe.poll(now);
      now += 5;
    }
    assert(pipe.state() == StreamState::Done);
    assert(pipe.framesDecoded() == 20 && dec.decoded == 20);
    assert(sink.totalWritten == 20u * 576u && !sink.running);
  }

  // 6. StreamingMp3Pipeline safety: malformed frame mutes immediately; STOP cancels cleanly
  {
    auto bad = makeMp3Frames(4);
    bad[144 * 2] = 0x00;  // Corrupt frame #3
    MockSink sink;
    MockDecoder dec;
    StreamingMp3Pipeline pipe(sink, dec);
    assert(pipe.begin(0));
    assert(pipe.pushBytes(bad.data(), bad.size(), 5));
    pipe.markEof(5);
    for (uint32_t t = 5; t < 200 && pipe.active(); t += 5) pipe.poll(t);
    assert(pipe.state() == StreamState::Fault && pipe.fault() == StreamFault::Format);
    assert(!sink.running && !dec.open);
  }

  // 7. FastReadOrchestrator: clock-reuse + 1-press + parallel warmup + local dark reject
  {
    auto f1 = makeJpegBuf(36000);
    auto f2 = makeJpegBuf(52000);
    MockFastIo io;
    io.burst = {
        {f1.data(), f1.size(), 120, 1280, 960},
        {f2.data(), f2.size(), 130, 1280, 960},
    };
    FastReadOrchestrator orch(io);
    assert(orch.begin(1000));
    assert(orch.clockSkipped() && orch.aimSkipped() && orch.parallelWarmupUsed());
    assert(io.clockCalls == 0 && io.aimCalls == 0 && io.captureCalls == 1 && io.modemCalls == 1);
    orch.poll(1010);  // Capture ready -> picks 52 KB sharp frame -> ModemConnect
    assert(orch.state() == FastReadState::ModemConnect);
    orch.poll(1020);  // Modem already warm -> UploadAndStream
    assert(orch.state() == FastReadState::UploadAndStream && io.uploadedBytes == 52000);
    orch.poll(1030);  // Upload & stream complete -> Done
    assert(orch.state() == FastReadState::Done);

    // Covered lens / dark frame rejected locally BEFORE starting upload!
    MockFastIo darkIo;
    darkIo.parallelOk = false;
    auto covered = makeJpegBuf(40000);
    darkIo.burst = {{covered.data(), covered.size(), 8, 1280, 960}};
    FastReadOrchestrator darkOrch(darkIo);
    assert(darkOrch.begin(2000));
    darkOrch.poll(2010);
    assert(darkOrch.state() == FastReadState::LocalGateReject);
    assert(darkOrch.lastVerdict() == GateVerdict::TooDark);
    assert(darkIo.rejectedVerdict == GateVerdict::TooDark);
    assert(darkIo.modemCalls == 0 && darkIo.uploadCalls == 0);
  }

  std::printf("fast_read_pipeline_test: PASS\n");
  return 0;
}
