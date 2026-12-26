#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>
#include "../haptics/TactonHaptic.h"
// On-device Apple Watch-style environmental sound recognition (C++17, zero heap, 16 kHz PCM).
// Uses a 10-bin Goertzel spectral bank + temporal pattern detectors per 20 ms frame (320 samples):
//   - SmokeAlarm: UL 217 / ISO 8201 3.0-3.3 kHz Temporal-3 pulsing alarm
//   - Siren:      Emergency vehicle sweeping tonal modulation across 660-1450 Hz
//   - CarHorn:    Loud sustained low-mid harmonic blast (420-960 Hz, >= 320 ms)
//   - Doorbell:   Distinct 2-note residential chime transition (e.g. ding-dong)
//   - GlassBreak: glass / ceramic shatter: sharp onset, non-tonal high-frequency burst that dies away
//                 within 1.5 s (GlassBreakTracker below; tuned on ESC-50 folds 1-3, see README.md)
//   - Kettle:     whistling kettle: one strong narrowband tone at 1-4 kHz held >= 1.5 s whose pitch is
//                 steady or slowly rising (KettleTracker below; synthetic tests only, NOT measured on real
//                 kettles)
// Privacy: operates strictly in RAM on rolling 20 ms frames; zero recording or network upload.
namespace rehber::sensors {

enum class SoundAlert : uint8_t {
  None = 0,
  SmokeAlarm,
  Siren,
  CarHorn,
  Doorbell,
  GlassBreak,  // appended: numbering of the alerts above is stable (sent over queues / BLE)
  // Apple-style Sound Recognition additions (append only; value - 1 = bit in the "sounds" mask,
  // docs/architecture/SES_TANIMA.md). Recognised by the on-device classifier (SoundClassifier.h)
  // unless noted.
  DoorKnock,     // kapı tıklatma
  Cough,         // öksürük
  BabyCry,       // bebek ağlaması
  Dog,           // köpek havlaması
  Cat,           // kedi miyavlaması
  WaterRunning,  // akan su (musluk, dökülen su)
  Beep,          // bip, çalar saat, ev aleti uyarı sesi
  Kettle,        // çaydanlık düdüğü (heuristic)
};
constexpr uint8_t kSoundAlertCount = uint8_t(SoundAlert::Kettle);   // 1..kSoundAlertCount are real alerts

struct SoundAlertResult {
  SoundAlert alert = SoundAlert::None;
  rehber::haptics::TactonId tacton = rehber::haptics::TactonId::None;
  uint16_t rms = 0;
};

inline const char* soundAlertTurkishMessage(SoundAlert alert) {
  switch (alert) {
    case SoundAlert::SmokeAlarm:
      return "Dikkat! Duman veya yangın alarmı algılandı.";
    case SoundAlert::Siren:
      return "Dikkat! Siren sesi algılandı.";
    case SoundAlert::CarHorn:
      return "Dikkat! Yakında araç kornası algılandı.";
    case SoundAlert::Doorbell:
      return "Kapı zili algılandı.";
    case SoundAlert::GlassBreak:
      return "Dikkat! Cam kırılma sesi duydum. Yerde kırık parça olabilir; olduğun yerde dur.";
    case SoundAlert::DoorKnock:
      return "Kapı tıklatılıyor.";
    case SoundAlert::Cough:
      return "Biri öksürüyor.";   // Piper -> Whisper: exact ("Öksürük sesi duydum" was not)
    case SoundAlert::BabyCry:
      return "Bebek ağlıyor.";
    case SoundAlert::Dog:
      return "Bir köpek havlıyor.";
    case SoundAlert::Cat:
      return "Kedi miyavlıyor.";
    case SoundAlert::WaterRunning:
      return "Akan su sesi var.";   // "Su akıyor" was heard as "Soğuk kilosu"
    case SoundAlert::Beep:
      return "Bir cihaz uyarı sesi veriyor.";
    case SoundAlert::Kettle:
      return "Çaydanlık düdük çalıyor.";
    default:
      return "";
  }
}

inline rehber::haptics::TactonId soundAlertTacton(SoundAlert alert) {
  using rehber::haptics::TactonId;
  switch (alert) {
    case SoundAlert::SmokeAlarm:
      return TactonId::AlarmSmoke;
    case SoundAlert::Siren:
      return TactonId::AlertSiren;
    case SoundAlert::CarHorn:
      return TactonId::AlertHorn;
    case SoundAlert::Doorbell:
      return TactonId::SoundHeard;   // + code 1 in quiet mode (AlertDoorbell stays for BLE / nRF52)
    case SoundAlert::GlassBreak:
      return TactonId::AlertGlass;
    case SoundAlert::DoorKnock:
    case SoundAlert::Cough:
    case SoundAlert::BabyCry:
    case SoundAlert::Dog:
    case SoundAlert::Cat:
    case SoundAlert::WaterRunning:
    case SoundAlert::Beep:
    case SoundAlert::Kettle:
      return TactonId::SoundHeard;   // + speech, or the sound's number code in quiet mode
    default:
      return TactonId::None;
  }
}

// ---------------------------------------------------------------------------------------------
// Glass / ceramic break: event tracker over cheap time-domain features.
//
// Per 20 ms frame the detector's sample loop adds (on top of the Goertzel bank) only the first
// difference d[n] = x[n] - x[n-1] (a +6 dB/octave high-pass), its difference dd, lags 1..6 of the
// autocorrelation of d, and d^2 summed over twenty 1 ms blocks. From these:
//   pd / p     high-frequency share; pdd / (4 pd) the "HF centroid" of d (0.75 for white noise,
//              0.04 for content below 1 kHz, 1 at 8 kHz), not swamped by the low thud of an impact
//   lpc2/lpc6  order-2 / order-6 LPC prediction gain of d: ~1 for noise-like shatter, large for
//              tones (smoke alarms, beeps, birds, crickets) and for a few ringing partials (keys,
//              coins, cutlery, bells) -> tonality without an FFT
//   blocks     crest (max 1 ms block vs frame mean) and "tinkle" onsets (1 ms block >= 6 dB over
//              the previous block)
// Event logic: onset = HF power >= 15 dB over the adaptive HF floor AND >= 7.8 dB over the previous
// frame AND frame rms >= 150. The event is followed for <= 1.5 s and must die away (3 frames below
// max(peak - 20 dB, floor + 6 dB)); a sustained hiss (air brake, rain, vacuum, water) never does.
// Hard gates (loose; each costs little glass): >= 5 active frames (>= -20 dB re peak, i.e. not a
// lone click), peak >= 20 dB over the floor, rise >= 12 dB, HF share >= 0.25, HF centroid >= 0.5,
// tonality <= 0.6, order-6 tonality <= 0.75 (ringing metal), and two envelope vetoes (fades >= 8 dB
// before dropping out; energy front-loaded) against short hiss bursts. Then a linear score over
// eleven event features (kW) decides.
// What the ESC-50 data showed: at 1-2 ms resolution a shatter is a DENSE broadband burst, smoother
// than the clicks that fool glass detectors (can tabs, mouse/keyboard clicks, ticks, cutlery-like
// clatter): many isolated 1 ms "tinkles" and a jumpy envelope push the score DOWN, not up.
// The weights were fitted on ESC-50 folds 1-3 only (scripts/tests/eval_glass_break.py); held-out
// folds 4-5 give the honest result (firmware/sensors/README.md). Cost: ~19 flops/sample + ~60 per
// frame; per active frame (<= 75 per event) an order-6 Levinson (~100 flops) and 3 log10; ~6
// transcendental calls at event close. No tables, no heap.
struct GlassBreakEvent {
  uint32_t seq = 0;          // increments every time an event closes (diagnostics / evaluation)
  float peakOverFloorDb = 0; // event HF peak over the pre-event HF floor
  float riseDb = 0;          // onset frame HF power over the previous frame
  float hfShare = 0;         // sum pd / (2 sum p) over active frames (1 for white noise)
  float hfCentroid = 0;      // sum pdd / (4 sum pd) over active frames
  float tonality = 0;        // pd-weighted mean log10(LPC-2 gain of d) over active frames
  float activeFrames = 0;    // frames >= peak - 20 dB
  float fluxDb = 0;          // mean |frame-to-frame HF level change| over active frames, dB
  float crestShare = 0;      // share of active frames whose loudest 1 ms block >= 3x the frame mean
  float tinklesPerFrame = 0; // 1 ms block onsets per active frame
  float sinceFrames = 0;     // frames since the previous onset (saturates at 255)
  float centroidFrames = 0;  // HF-energy temporal centroid, frames after onset
  float spanFrames = 0;      // onset .. last active frame, frames
  float tailDropDb = 0;      // peak over the last active frame: a shatter fades, a hiss stops dead
  float tonality6 = 0;       // as tonality, with an order-6 LPC (models a few ringing partials)
  bool decayed = false;      // died away within the window
  bool gates = false;        // all hard gates passed
  float score = 0;           // linear score; GlassBreak when gates && score >= kScoreThreshold
};

struct GlassFramePrims {
  static constexpr size_t kBlocks = 20;  // 1 ms blocks of 16 samples
  float p = 0, pd = 0, pdd = 0, r1 = 0, r2 = 0;  // means over the frame
  float rx[5]{};                                 // mean d[n]d[n-k], k = 2..6 (rx[0] == r2)
  float blk[kBlocks]{};                          // sum of d^2 per block
};

class GlassBreakTracker {
 public:
  static constexpr uint16_t kWindowFrames = 75;   // follow an event for at most 1.5 s
  static constexpr float kOnsetOverFloor = 31.6f;  // +15 dB over the HF floor
  static constexpr float kOnsetJump = 6.0f;        // +7.8 dB over the previous frame
  static constexpr float kOnsetMinPower = 150.f * 150.f;
  static constexpr float kFloorMin = 30.f * 30.f;  // pd units (mean d^2)
  static constexpr float kActiveRatio = 0.01f;     // active frame: >= peak - 20 dB
  static constexpr float kQuietRatio = 0.01f;      // quiet: < peak - 20 dB ...
  static constexpr float kQuietOverFloor = 4.0f;   // ... or < floor + 6 dB, whichever is higher
  static constexpr uint8_t kQuietFrames = 3;
  // Hard gates: things every glass break must show, set loose (each loses little glass).
  static constexpr uint16_t kMinActiveFrames = 5;  // >= 100 ms of shatter, not a single click
  static constexpr float kMinPeakDb = 20.f;        // event peak >= 20 dB over the HF floor
  static constexpr float kMinRiseDb = 12.f;        // sudden: >= 12 dB in one frame
  static constexpr float kMinHfShare = 0.25f;      // not dominated by low frequencies (cough, step)
  static constexpr float kMinHfCentroid = 0.50f;   // broadband up to 8 kHz
  static constexpr float kMaxTonality = 0.60f;     // not a tone (alarm, beep, bird, bell)
  // Not ringing metal: an order-6 LPC predicts a few damped partials (keys, coins, cutlery, bells)
  // well; shatter stays noise-like. Detected glass in folds 1-3: <= 0.64; synthetic glass <= 0.62.
  static constexpr float kMaxTonality6 = 0.75f;
  // Envelope vetoes: a shatter fades from an early peak; a hiss burst (air brake, spray, steam)
  // holds a plateau and stops dead. Every main glass event in folds 1-3 faded >= 13.8 dB before
  // dropping out and had its HF energy centroid in the first 40 % of its span.
  static constexpr float kMinTailDropDb = 8.f;
  static constexpr float kMaxFrontLoad = 0.45f;    // centroidFrames / spanFrames (plateau ~0.5)
  // ESC-50 clips often start from digital silence, which inflates level features; caps keep the
  // score from riding on level alone (the gain sweep -20..+12 dB was part of the fit).
  static constexpr float kCapPeakDb = 45.f;
  static constexpr float kCapRiseDb = 40.f;

  void reset() {
    floor_ = kFloorMin;
    prevPd_ = kFloorMin;
    prevLastBlk_ = 0.f;
    since_ = 255;
    active_ = false;
  }
  // Drop an event in progress (speaker playing, echo tail); the floor and history stay.
  void abort() { active_ = false; }

  // One 20 ms frame. Returns true when a closed event is judged to be glass.
  bool step(const GlassFramePrims& f) {
    if (since_ < 255) ++since_;
    if (!active_) {
      const bool onset = f.pd >= kOnsetOverFloor * floor_ && f.pd >= kOnsetJump * prevPd_ &&
                         f.p >= kOnsetMinPower;
      if (!onset) {
        // Adaptive HF floor: fast down, ~1 s up, one step never more than 10x the floor.
        if (f.pd < floor_) {
          floor_ += 0.1f * (f.pd - floor_);
        } else {
          floor_ += 0.02f * ((f.pd < 10.f * floor_ ? f.pd : 10.f * floor_) - floor_);
        }
        if (floor_ < kFloorMin) floor_ = kFloorMin;
        prevPd_ = f.pd > 1.f ? f.pd : 1.f;
        prevLastBlk_ = f.blk[GlassFramePrims::kBlocks - 1];
        return false;
      }
      begin(f);
    }
    accumulate(f);
    prevPd_ = f.pd > 1.f ? f.pd : 1.f;
    prevLastBlk_ = f.blk[GlassFramePrims::kBlocks - 1];
    if (!active_) return judge();
    return false;
  }

  const GlassBreakEvent& last() const { return last_; }
  float floorPower() const { return floor_; }

 private:
  void begin(const GlassFramePrims& f) {
    active_ = true;
    frame_ = 0;
    quietRun_ = 0;
    peak_ = 0.f;
    riseRatio_ = f.pd / (prevPd_ > floor_ ? prevPd_ : floor_);
    sinceAtOnset_ = since_;
    since_ = 0;
    sP_ = sPd_ = sPdd_ = sLg_ = sLg6_ = 0.f;
    nAct_ = 0;
    flux_ = 0.f;
    nFlux_ = 0;
    lastDb_ = 0.f;
    crestN_ = 0;
    tinkles_ = 0;
    tSum_ = tW_ = 0.f;
    lastActPd_ = 0.f;
    lastActFrame_ = 0;
  }

  void accumulate(const GlassFramePrims& f) {
    if (f.pd > peak_) peak_ = f.pd;
    if (f.pd >= peak_ * kActiveRatio && f.pd > 0.f) {
      ++nAct_;
      lastActPd_ = f.pd;
      lastActFrame_ = frame_;
      sP_ += f.p;
      sPd_ += f.pd;
      sPdd_ += f.pdd;
      sLg_ += std::log10(lpc2Gain(f.pd, f.r1, f.r2)) * f.pd;
      {
        const float r[7] = {f.pd, f.r1, f.rx[0], f.rx[1], f.rx[2], f.rx[3], f.rx[4]};
        sLg6_ += std::log10(lpcGain<6>(r)) * f.pd;
      }
      const float db = 10.f * std::log10(f.pd + 1.f);
      if (nAct_ > 1) {
        flux_ += std::fabs(db - lastDb_);
        ++nFlux_;
      }
      lastDb_ = db;
      // 1 ms blocks: crest and "tinkle" onsets.
      float maxBlk = 0.f;
      float prevBlk = prevLastBlk_;
      const float tinkleMin = 16.f * peak_ * 1e-3f;  // block sum >= peak - 30 dB
      for (size_t b = 0; b < GlassFramePrims::kBlocks; ++b) {
        const float e = f.blk[b];
        if (e > maxBlk) maxBlk = e;
        if (e >= 4.f * (prevBlk > 1.f ? prevBlk : 1.f) && e >= tinkleMin) ++tinkles_;
        prevBlk = e;
      }
      if (maxBlk >= 3.f * 16.f * f.pd) ++crestN_;
    }
    tSum_ += float(frame_) * f.pd;
    tW_ += f.pd;

    const float quietLevel =
        peak_ * kQuietRatio > floor_ * kQuietOverFloor ? peak_ * kQuietRatio : floor_ * kQuietOverFloor;
    if (f.pd < quietLevel) {
      if (++quietRun_ >= kQuietFrames) {
        decayed_ = true;
        active_ = false;
      }
    } else {
      quietRun_ = 0;
    }
    if (active_ && ++frame_ >= kWindowFrames) {
      decayed_ = false;
      active_ = false;
    }
  }

  static float lpc2Gain(float r0, float r1, float r2) {
    if (r0 <= 0.f) return 1.f;
    const float k1 = r1 / r0;
    const float e1 = r0 * (1.f - k1 * k1);
    if (e1 <= 1e-6f * r0) return 1e6f;
    const float k2 = (r2 - k1 * r1) / e1;
    const float e2 = e1 * (1.f - k2 * k2);
    return r0 / (e2 > 1e-6f * r0 ? e2 : 1e-6f * r0);
  }

  template <int P>
  static float lpcGain(const float* r) {
    if (r[0] <= 0.f) return 1.f;
    float a[P + 1] = {1.f};
    float err = r[0];
    for (int i = 1; i <= P; ++i) {
      float acc = r[i];
      for (int j = 1; j < i; ++j) acc += a[j] * r[i - j];
      const float k = -acc / err;
      float tmp[P + 1];
      for (int j = 0; j <= P; ++j) tmp[j] = a[j];
      for (int j = 1; j < i; ++j) a[j] = tmp[j] + k * tmp[i - j];
      a[i] = k;
      err *= (1.f - k * k);
      if (err <= 1e-6f * r[0]) return 1e6f;
    }
    return r[0] / err;
  }

  bool judge() {
    GlassBreakEvent e;
    e.seq = last_.seq + 1;
    const float n = float(nAct_ > 0 ? nAct_ : 1);
    e.peakOverFloorDb = 10.f * std::log10(peak_ / floor_ + 1e-9f);
    e.riseDb = 10.f * std::log10(riseRatio_ + 1e-9f);
    e.hfShare = sP_ > 0.f ? sPd_ / (2.f * sP_) : 0.f;
    e.hfCentroid = sPd_ > 0.f ? sPdd_ / (4.f * sPd_) : 0.f;
    e.tonality = sPd_ > 0.f ? sLg_ / sPd_ : 0.f;
    e.tonality6 = sPd_ > 0.f ? sLg6_ / sPd_ : 0.f;
    e.activeFrames = float(nAct_);
    e.fluxDb = nFlux_ ? flux_ / float(nFlux_) : 0.f;
    e.crestShare = float(crestN_) / n;
    e.tinklesPerFrame = float(tinkles_) / n;
    e.sinceFrames = float(sinceAtOnset_);
    e.centroidFrames = tW_ > 0.f ? tSum_ / tW_ : 0.f;
    e.spanFrames = float(lastActFrame_ + 1u);
    e.tailDropDb = lastActPd_ > 0.f ? 10.f * std::log10(peak_ / lastActPd_) : 0.f;
    e.decayed = decayed_;
    e.gates = decayed_ && nAct_ >= kMinActiveFrames && e.peakOverFloorDb >= kMinPeakDb &&
              e.riseDb >= kMinRiseDb && e.hfShare >= kMinHfShare && e.hfCentroid >= kMinHfCentroid &&
              e.tonality <= kMaxTonality && e.tonality6 <= kMaxTonality6 && e.tailDropDb >= kMinTailDropDb &&
              e.centroidFrames <= kMaxFrontLoad * e.spanFrames;
    e.score = score(e);
    last_ = e;
    return e.gates && e.score >= kScoreThreshold;
  }

  static float score(const GlassBreakEvent& e) {
    const float pk = e.peakOverFloorDb < kCapPeakDb ? e.peakOverFloorDb : kCapPeakDb;
    const float rise = e.riseDb < kCapRiseDb ? e.riseDb : kCapRiseDb;
    const float since = e.sinceFrames < 150.f ? e.sinceFrames : 150.f;
    return kW[0] * pk + kW[1] * rise + kW[2] * e.hfCentroid + kW[3] * e.tonality +
           kW[4] * std::log(e.activeFrames > 1.f ? e.activeFrames : 1.f) + kW[5] * e.fluxDb +
           kW[6] * e.crestShare + kW[7] * e.tinklesPerFrame + kW[8] * since +
           kW[9] * e.centroidFrames + kW[10] * std::log(e.hfShare > 1e-3f ? e.hfShare : 1e-3f) + kBias;
  }

 public:
  // Linear score (L2 logistic regression, raw feature units) fitted on ESC-50 folds 1-3 only, at
  // gains -20/0/+12 dB, positives = the main event(s) of each glass clip. Order: peak over floor
  // (dB, capped), rise (dB, capped), HF centroid, tonality, ln(active frames), flux (dB), crest
  // share, tinkles per frame, frames since previous onset (capped 150), temporal centroid (frames),
  // ln(HF share). Signs: broadband, non-tonal, longer, smoother and isolated -> glass; clicky (many
  // 1 ms tinkles), late-peaking -> not. Threshold: 2 of 1176 non-glass clips (folds 1-3) above it.
  static constexpr float kW[11] = {-0.01029f, 0.04676f, 14.08996f, -7.63902f, 1.97081f, -0.06603f,
                                   -0.19262f, -1.18262f, 0.01088f,  -0.13771f, 0.84036f};
  static constexpr float kBias = -12.78856f;
  static constexpr float kScoreThreshold = 2.4277f;

 private:
  float floor_ = kFloorMin, prevPd_ = kFloorMin, prevLastBlk_ = 0.f;
  uint8_t since_ = 255, sinceAtOnset_ = 255;
  bool active_ = false, decayed_ = false;
  uint16_t frame_ = 0, nAct_ = 0, nFlux_ = 0, crestN_ = 0, tinkles_ = 0;
  uint8_t quietRun_ = 0;
  float peak_ = 0.f, riseRatio_ = 1.f;
  float sP_ = 0.f, sPd_ = 0.f, sPdd_ = 0.f, sLg_ = 0.f, sLg6_ = 0.f, flux_ = 0.f, lastDb_ = 0.f;
  float tSum_ = 0.f, tW_ = 0.f, lastActPd_ = 0.f;
  uint16_t lastActFrame_ = 0;
  GlassBreakEvent last_{};
};

// ---------------------------------------------------------------------------------------------
// Whistling kettle (çaydanlık düdüğü): a single strong narrowband tone between 1 and 4 kHz, held for
// >= 1.5 s, with a steady or slowly rising pitch. It reuses the autocorrelation lags of the first
// difference d that the glass tracker already sums, so it adds no per-sample work:
//   1. Lags 0..2 of y[n] = x[n] - x[n-2] = d[n] + d[n-1] (a band-pass |2 sin w| peaking at 4 kHz: speech
//      and traffic rumble below 500 Hz are 10+ dB down, a 1-4 kHz whistle is not).
//   2. Pisarenko's one-sinusoid-in-white-noise decomposition of those three lags: tone frequency and
//      tone-to-noise ratio (white noise in x adds (2N, 0, -N) to the y lags; the tone adds
//      S (1, cos w, cos 2w)). Frame cost: one sqrt, one acos.
//   3. Continuous, not pulsed: every 1 ms block of the frame keeps >= 40 % of the frame's mean energy
//      (the glass tracker's d^2 blocks). A steam whistle is continuous; cricket song (steady 2-3.4 kHz
//      pitch, the only ESC-50 class the first version fired on: 5 clips) is a train of short pulses.
//   4. A run of tonal frames (>= 6 dB over the hiss) whose pitch neither jumps (> 100 Hz per frame),
//      nor falls back (> 120 Hz under the run's peak), nor spreads over > 350 Hz; 1.5 s of it -> Kettle,
//      once per whistle (re-armed when the tone stops).
// Rejected by construction: Temporal-3 smoke beeps (0.5 s on), short appliance beeps, sirens (the pitch
// sweeps), speech and broadband noise (not tonal). NOT rejected: any other steady 1-4 kHz tone held
// >= 1.5 s (a long appliance tone, a test tone, someone whistling one note). Not measured on real kettles
// (there are none in ESC-50): synthetic tests only; its false alarms on ESC-50 are in the README.
class KettleTracker {
 public:
  static constexpr float kMinToneSnr = 4.f;        // tone >= 6 dB over white hiss (estimated, in x)
  static constexpr float kMinHz = 1000.f, kMaxHz = 4000.f;
  static constexpr float kMaxStepHz = 100.f;       // per 20 ms frame
  static constexpr float kMaxDropHz = 120.f;       // under the run's highest pitch: falling -> restart
  static constexpr float kMaxSpanHz = 350.f;       // pitch spread within one run
  static constexpr uint16_t kHoldFrames = 75;      // 1.5 s
  static constexpr uint8_t kMaxGapFrames = 3;      // short dropouts inside a run
  static constexpr float kMinBlockShare = 0.4f;    // quietest 1 ms block vs the frame's mean block

  void reset() {
    run_ = 0;
    gap_ = 0;
    latched_ = false;
    lastHz_ = minHz_ = maxHz_ = 0.f;
  }

  // Frequency (Hz) of the frame's dominant tone, or 0 if the frame is not tonal enough.
  static float toneHz(const GlassFramePrims& f, float sampleRateHz) {
    // Lags of y = d[n] + d[n-1] from the lags of d: ry(k) = 2 rd(k) + rd(k-1) + rd(k+1).
    const float r0 = 2.f * (f.pd + f.r1);
    const float r1 = 2.f * f.r1 + f.pd + f.r2;
    const float r2 = 2.f * f.r2 + f.r1 + f.rx[1];
    if (r0 <= 0.f) return 0.f;
    // r0 = S + 2N, r1 = S c, r2 = S (2c^2 - 1) - N  =>  S^2 + (r0 + 2 r2) S - 4 r1^2 = 0.
    const float b = r0 + 2.f * r2;
    const float s = 0.5f * (-b + std::sqrt(b * b + 16.f * r1 * r1));
    if (s <= 1e-6f * r0) return 0.f;
    const float cw = r1 / s;
    if (cw <= -1.f || cw >= 1.f) return 0.f;
    const float w = std::acos(cw);
    const float hz = w * sampleRateHz / (2.f * 3.14159265f);
    if (hz < kMinHz || hz > kMaxHz) return 0.f;
    const float n = 0.5f * (r0 - s);
    const float sw = std::sin(w);
    // x-domain SNR: tone power in y is S = |H(w)|^2 A^2/2 with |H|^2 = 4 sin^2 w; hiss in y is 2 N.
    if (n > 0.f && s < kMinToneSnr * 4.f * n * sw * sw) return 0.f;
    float sum = 0.f, least = f.blk[0];
    for (size_t b = 0; b < GlassFramePrims::kBlocks; ++b) {
      sum += f.blk[b];
      if (f.blk[b] < least) least = f.blk[b];
    }
    if (least * float(GlassFramePrims::kBlocks) < kMinBlockShare * sum) return 0.f;  // pulsed, not held
    return hz;
  }

  // One frame: hz from toneHz() (0 = no tone), loud = level gate passed. True once per held whistle.
  bool step(float hz, bool loud) {
    const bool tone = loud && hz >= kMinHz && hz <= kMaxHz;
    if (!tone) {
      if (++gap_ > kMaxGapFrames) {
        run_ = 0;
        latched_ = false;
      }
      return false;
    }
    gap_ = 0;
    if (run_ == 0 || std::fabs(hz - lastHz_) > kMaxStepHz || hz < maxHz_ - kMaxDropHz ||
        (hz > maxHz_ ? hz : maxHz_) - (hz < minHz_ ? hz : minHz_) > kMaxSpanHz) {
      run_ = 0;  // start a new run here (a sweep or jump restarts it)
      minHz_ = maxHz_ = hz;
    }
    lastHz_ = hz;
    if (hz > maxHz_) maxHz_ = hz;
    if (hz < minHz_) minHz_ = hz;
    if (run_ < 0xFFFF) ++run_;
    if (run_ >= kHoldFrames && !latched_) {
      latched_ = true;  // one alert per whistle; re-armed when the tone stops
      return true;
    }
    return false;
  }

  uint16_t runFrames() const { return run_; }
  float lastHz() const { return lastHz_; }

 private:
  uint16_t run_ = 0;
  uint8_t gap_ = 0;
  bool latched_ = false;
  float lastHz_ = 0.f, minHz_ = 0.f, maxHz_ = 0.f;
};

class SoundAlertDetector {
 public:
  static constexpr uint32_t kSampleRateHz = 16000;
  static constexpr size_t kFrameSamples = 320;  // 20 ms @ 16 kHz
  static constexpr uint32_t kFrameMs = 20;
  static constexpr uint32_t kCooldownMs = 4000;

  SoundAlertDetector() {
    static constexpr float kFreqs[kBins] = {
        420.f, 523.f, 660.f, 784.f, 960.f, 1180.f, 1450.f, 3050.f, 3150.f, 3250.f};
    for (size_t i = 0; i < kBins; ++i) {
      const float omega = 2.0f * 3.14159265f * kFreqs[i] / float(kSampleRateHz);
      coeff_[i] = 2.0f * std::cos(omega);
    }
    for (size_t n = 0; n < kFrameSamples; ++n) {
      hann_[n] = 0.5f * (1.0f - std::cos(2.0f * 3.14159265f * float(n) / float(kFrameSamples - 1u)));
    }
    reset();
  }

  void reset() {
    noiseRms_ = 120.f;
    echoMuteActive_ = false;
    echoMuteStartMs_ = 0;
    lastAlertAtMs_ = 0;
    hasLastAlert_ = false;
    glass_.reset();
    kettle_.reset();
    hasSmoke_ = false;
    clearTrackers();
  }

  // The horn rule caught 2/40 horns on ESC-50 and fired on 39 other clips. Whoever ignores its alerts must switch
  // it off here as well: a horn "alert" starts the shared 4 s cooldown and would hide the siren behind it.
  void setHornRule(bool on) { hornRule_ = on; }

  // Features of the most recent closed glass-break candidate event (diagnostics / evaluation).
  const GlassBreakEvent& lastGlassEvent() const { return glass_.last(); }
  // Kettle tracker state (diagnostics / tests).
  const KettleTracker& kettle() const { return kettle_; }

  // Feed one 20 ms PCM frame (320 mono 16 kHz int16 samples).
  // Set speakerActive=true while REHBER is playing TTS so self-speech never triggers alerts.
  SoundAlertResult processFrame(const int16_t* samples, size_t count, uint32_t nowMs,
                                bool speakerActive = false) {
    SoundAlertResult out{};
    if (!samples || count < kFrameSamples) return out;

    if (speakerActive) {
      echoMuteActive_ = true;
      echoMuteStartMs_ = nowMs;
      clearTrackers();
      return out;
    }
    if (echoMuteActive_) {
      if (uint32_t(nowMs - echoMuteStartMs_) < kEchoTailMuteMs) {
        clearTrackers();
        return out;
      }
      echoMuteActive_ = false;
    }
    if (hasLastAlert_ && uint32_t(nowMs - lastAlertAtMs_) >= kCooldownMs) {
      hasLastAlert_ = false;
    }

    // 1. Frame energy & Hann-windowed Goertzel 10-bin spectrum (low leakage, smooth inter-bin gain),
    //    plus the glass-break primitives on the first difference d (see GlassBreakTracker).
    float totalPower = 0.f;
    float s1[kBins]{}, s2[kBins]{};
    GlassFramePrims gp;
    float xPrev = tailValid_ ? tailX_ : float(samples[0]);
    float dPrev = tailValid_ ? tailD1_ : 0.f;
    float dPrev2 = tailValid_ ? tailD2_ : 0.f;
    float dh[4];  // d[n-3] .. d[n-6]
    for (int k = 0; k < 4; ++k) dh[k] = tailValid_ ? tailDh_[k] : 0.f;
    float pd = 0.f, pdd = 0.f, r1 = 0.f, r2 = 0.f, blk = 0.f, r3 = 0.f, r4 = 0.f, r5 = 0.f, r6 = 0.f;
    for (size_t n = 0; n < kFrameSamples; ++n) {
      const float x = float(samples[n]);
      totalPower += x * x;
      const float d = x - xPrev;
      const float dd = d - dPrev;
      const float d2 = d * d;
      pd += d2;
      pdd += dd * dd;
      r1 += d * dPrev;
      r2 += d * dPrev2;
      r3 += d * dh[0];
      r4 += d * dh[1];
      r5 += d * dh[2];
      r6 += d * dh[3];
      blk += d2;
      if ((n & 15u) == 15u) {
        gp.blk[n >> 4] = blk;
        blk = 0.f;
      }
      dh[3] = dh[2];
      dh[2] = dh[1];
      dh[1] = dh[0];
      dh[0] = dPrev2;
      dPrev2 = dPrev;
      dPrev = d;
      xPrev = x;
      const float xw = x * hann_[n];
      for (size_t b = 0; b < kBins; ++b) {
        const float s0 = xw + coeff_[b] * s1[b] - s2[b];
        s2[b] = s1[b];
        s1[b] = s0;
      }
    }
    tailX_ = xPrev;
    tailD1_ = dPrev;
    tailD2_ = dPrev2;
    for (int k = 0; k < 4; ++k) tailDh_[k] = dh[k];
    tailValid_ = true;
    constexpr float kInvN = 1.0f / float(kFrameSamples);
    gp.p = totalPower * kInvN;
    gp.pd = pd * kInvN;
    gp.pdd = pdd * kInvN;
    gp.r1 = r1 * kInvN;
    gp.r2 = r2 * kInvN;
    gp.rx[0] = gp.r2;
    gp.rx[1] = r3 * kInvN;
    gp.rx[2] = r4 * kInvN;
    gp.rx[3] = r5 * kInvN;
    gp.rx[4] = r6 * kInvN;
    const bool glassHit = glass_.step(gp);
    if (doorHold_ > 0) --doorHold_;

    const float meanPower = totalPower / float(kFrameSamples);
    const float rms = std::sqrt(meanPower);
    out.rms = rms > 65535.f ? 65535u : uint16_t(rms);

    if (meanPower < 1e-3f) {
      updateNoiseFloor(rms);
      const bool chimeEnded = chimeFades(0.f, 0.f);
      advanceSilence();
      kettle_.step(0.f, false);
      if (chimeEnded) emit(SoundAlert::Doorbell, nowMs, out);
      // A glass event that dies into digital silence still closes (and may fire) here.
      if (glassHit) emit(SoundAlert::GlassBreak, nowMs, out);
      return out;
    }

    float binPower[kBins]{};
    // Exact Hann-window Parseval normalization: 8 * |X_w(k)|^2 / N^2 ~= A^2 / 2 = meanPower.
    const float invN2 = 8.0f / (float(kFrameSamples) * float(kFrameSamples));
    for (size_t b = 0; b < kBins; ++b) {
      const float p = (s1[b] * s1[b] + s2[b] * s2[b] - coeff_[b] * s1[b] * s2[b]) * invN2;
      binPower[b] = p > 0.f ? p : 0.f;
    }

    const float smokeRatio = (binPower[7] + binPower[8] + binPower[9]) / meanPower;
    const float hornRatio = (binPower[0] + binPower[1] + binPower[3] + binPower[4]) / meanPower;

    // Dominant mid-band tonal bin (bins 1..6: 523..1450 Hz)
    int bestMidBin = -1;
    float bestMidPower = 0.f;
    for (int b = 1; b <= 6; ++b) {
      if (binPower[b] > bestMidPower) {
        bestMidPower = binPower[b];
        bestMidBin = b;
      }
    }
    const float midTonalRatio = bestMidPower / meanPower;

    // Dominant 1-4 kHz tone, if any (kettle). A held tone must not pull the noise floor up with it.
    const float kettleHz = KettleTracker::toneHz(gp, float(kSampleRateHz));
    const bool kettleBand = kettleHz >= KettleTracker::kMinHz && kettleHz <= KettleTracker::kMaxHz;

    // Update adaptive ambient noise floor slowly when frame is not strongly tonal/loud
    if (rms < noiseRms_ * 2.5f && smokeRatio < 0.30f && midTonalRatio < 0.30f && !kettleBand) {
      updateNoiseFloor(rms);
    }

    SoundAlert detected = SoundAlert::None;

    // 2. UL 217 / ISO 8201 Smoke/Fire Alarm (3.0-3.3 kHz pulsing Temporal-3 cadence)
    const bool smokeActive = smokeRatio >= 0.40f && rms >= 550.f && rms >= noiseRms_ * 1.8f;
    if (smokeActive) {
      if (!smokeInOn_) {
        if (smokeOffFrames_ >= 8 && smokeOffFrames_ <= 45 && smokePulses_ > 0) {
          // Valid gap before next beep!
        } else if (smokeOffFrames_ > 45) {
          smokePulses_ = 0;
        }
        smokeInOn_ = true;
        smokeOnFrames_ = 1;
        smokeOffFrames_ = 0;
      } else {
        ++smokeOnFrames_;
        if (smokeOnFrames_ == 10) {  // 200 ms sustained beep
          ++smokePulses_;
          if (smokePulses_ >= 2) {
            detected = SoundAlert::SmokeAlarm;
            smokePulses_ = 0;
          }
        } else if (smokeOnFrames_ > 45) {  // >900 ms steady tone -> not pulsed T3
          smokePulses_ = 0;
        }
      }
    } else {
      if (smokeInOn_) {
        if (smokeOnFrames_ < 8) {
          // Too short click, ignore
          if (smokePulses_ > 0) --smokePulses_;
        }
        smokeInOn_ = false;
        smokeOnFrames_ = 0;
      }
      if (++smokeOffFrames_ > 60) smokePulses_ = 0;
    }

    // 3. Emergency Siren (sweeping tonal pitch across 660..1450 Hz, bins 2..6)
    const bool sirenTone =
        bestMidBin >= 2 && bestMidBin <= 6 && midTonalRatio >= 0.32f && rms >= 450.f;
    if (sirenTone) {
      ++sirenFrames_;
      sirenQuietFrames_ = 0;
      if (sirenLastBin_ != -1 && bestMidBin != sirenLastBin_) {
        ++sirenTransitions_;
      }
      sirenLastBin_ = bestMidBin;
      if (detected == SoundAlert::None && sirenFrames_ >= 35 && sirenTransitions_ >= 3) {
        detected = SoundAlert::Siren;
        sirenFrames_ = 0;
        sirenTransitions_ = 0;
      }
    } else {
      if (++sirenQuietFrames_ > 10) {
        sirenFrames_ = 0;
        sirenTransitions_ = 0;
        sirenLastBin_ = -1;
      }
    }

    // 4. Doorbell (clean 2-note chime transition: stable note A -> distinct stable note B -> dying away).
    //    The last step keeps a slow siren out: a wail of 3-8 s per sweep rests >= 120 ms in two bins one after
    //    the other, exactly like two notes, but it holds its level. A struck or switched-off chime does not.
    const bool chimeTone =
        bestMidBin >= 1 && bestMidBin <= 5 && midTonalRatio >= 0.48f && rms >= 420.f &&
        smokeRatio < 0.15f;
    if (doorStage_ == 3) {
      if (chimeFades(meanPower, chimeTone ? bestMidPower : 0.f) && detected == SoundAlert::None) {
        detected = SoundAlert::Doorbell;
      }
    } else if (chimeTone) {
      if (doorStage_ == 0) {
        if (doorNote1Bin_ == bestMidBin) {
          if (++doorNote1Frames_ >= 6) doorStage_ = 1;  // >=120 ms clean first note
        } else {
          doorNote1Bin_ = bestMidBin;
          doorNote1Frames_ = 1;
        }
      } else if (doorStage_ == 1) {
        if (bestMidBin == doorNote1Bin_) {
          if (++doorNote1Frames_ > 35) {  // Too long -> steady tone, not chime
            doorStage_ = 0;
            doorNote1Frames_ = 0;
          }
          doorGapFrames_ = 0;
        } else {
          // Pitch transitioned to note 2!
          doorNote2Bin_ = bestMidBin;
          doorNote2Frames_ = 1;
          doorStage_ = 2;
        }
      } else if (doorStage_ == 2) {
        if (bestMidBin == doorNote2Bin_) {
          if (++doorNote2Frames_ >= 6 && sirenTransitions_ < 3) {
            doorStage_ = 3;
            doorNote1Frames_ = doorNote2Frames_ = doorGapFrames_ = 0;
            doorPeak_ = meanPower;
            doorTone_ = bestMidPower;
            doorFade_ = doorWait_ = 0;
          }
        } else {
          doorStage_ = 0;
          doorNote1Frames_ = doorNote2Frames_ = 0;
        }
      }
    } else {
      if (doorStage_ == 1) {
        if (++doorGapFrames_ > 15) {  // >300 ms silence resets chime wait
          doorStage_ = 0;
          doorNote1Frames_ = doorGapFrames_ = 0;
        }
      } else {
        doorStage_ = 0;
        doorNote1Frames_ = doorNote2Frames_ = doorGapFrames_ = 0;
      }
    }

    // 5. Vehicle Horn (loud sustained low-mid harmonic blast, steady without siren sweeps)
    const bool hornActive =
        hornRule_ && hornRatio >= 0.42f && rms >= 1300.f && rms >= noiseRms_ * 2.5f &&
        smokeRatio < 0.15f && sirenTransitions_ < 2;
    if (hornActive) {
      if (++hornFrames_ >= 16) {  // >=320 ms sustained blast
        if (detected == SoundAlert::None) detected = SoundAlert::CarHorn;
        hornFrames_ = 0;
      }
    } else {
      hornFrames_ = 0;
    }

    // 6. Whistling kettle: a held 1-4 kHz tone (KettleTracker). Never within 10 s of a smoke alarm or
    //    while a T3 / siren pattern is building up (those own their tones).
    {
      const bool loud = rms >= kKettleMinRms && rms >= noiseRms_ * 2.f;
      const bool kettleHit = kettle_.step(kettleHz, loud);
      const bool smokeRecent = hasSmoke_ && uint32_t(nowMs - lastSmokeMs_) < kKettleAfterSmokeMs;
      if (kettleHit && detected == SoundAlert::None && !smokeRecent && smokePulses_ == 0 &&
          sirenTransitions_ < 2) {
        detected = SoundAlert::Kettle;
      }
    }
    if (detected == SoundAlert::Siren) doorHold_ = kDoorHoldFrames;   // its last sweep is no doorbell either
    if (detected == SoundAlert::SmokeAlarm) {
      hasSmoke_ = true;
      lastSmokeMs_ = nowMs;
    }

    // 7. Glass / ceramic break (event closed this frame and judged glass by GlassBreakTracker).
    //    Tonal alarms never reach it (tonality gate), so it only yields to a same-frame tonal alert.
    if (glassHit && detected == SoundAlert::None) detected = SoundAlert::GlassBreak;

    if (detected != SoundAlert::None) emit(detected, nowMs, out);
    return out;
  }

 private:
  static constexpr size_t kBins = 10;

  // Apply the shared cooldown. It never holds a danger back behind a notice (a doorbell or a kettle just now must
  // not delay the siren), and nothing but itself holds the smoke alarm back.
  void emit(SoundAlert detected, uint32_t nowMs, SoundAlertResult& out) {
    const bool inCooldown = hasLastAlert_ && uint32_t(nowMs - lastAlertAtMs_) < kCooldownMs;
    using rehber::haptics::isSafetyAlarmTacton;
    const bool outranks = isSafetyAlarmTacton(soundAlertTacton(detected)) &&
                          (!isSafetyAlarmTacton(soundAlertTacton(lastAlertType_)) ||
                           (detected == SoundAlert::SmokeAlarm && lastAlertType_ != SoundAlert::SmokeAlarm));
    if (!inCooldown || outranks) {
      hasLastAlert_ = true;
      lastAlertAtMs_ = nowMs;
      lastAlertType_ = detected;
      out.alert = detected;
      out.tacton = soundAlertTacton(detected);
    }
  }

  void updateNoiseFloor(float rms) {
    noiseRms_ = 0.98f * noiseRms_ + 0.02f * rms;
    if (noiseRms_ < 60.f) noiseRms_ = 60.f;
  }

  // Doorbell, last step: both notes were heard; true once the sound has lost 75 % of the tone's power (6 dB
  // when the tone is all there is) for 100 ms. A sound that is still at full level 3 s after the second note is
  // no chime; nothing is called a doorbell for the next 5 s, so the end of a siren is not one either.
  bool chimeFades(float power, float tonePower) {
    if (doorStage_ != 3) return false;
    if (tonePower > 0.f && power > doorPeak_) {
      doorPeak_ = power;
      doorTone_ = tonePower;
    }
    doorFade_ = power <= doorPeak_ - 0.75f * doorTone_ ? uint16_t(doorFade_ + 1u) : uint16_t(0u);
    if (doorFade_ >= 5) {
      doorStage_ = 0;
      return doorHold_ == 0;
    }
    if (++doorWait_ > kDoorMaxHoldFrames) {
      doorStage_ = 0;
      doorHold_ = kDoorHoldFrames;
    }
    return false;
  }

  void advanceSilence() {
    if (smokeInOn_) {
      smokeInOn_ = false;
      smokeOnFrames_ = 0;
    }
    if (++smokeOffFrames_ > 60) smokePulses_ = 0;
    if (++sirenQuietFrames_ > 10) {
      sirenFrames_ = 0;
      sirenTransitions_ = 0;
      sirenLastBin_ = -1;
    }
    hornFrames_ = 0;
    if (doorStage_ == 1) {
      if (++doorGapFrames_ > 15) doorStage_ = 0;
    } else if (doorStage_ == 2) {
      doorStage_ = 0;
    }
  }

  void clearTrackers() {
    smokeInOn_ = false;
    smokeOnFrames_ = smokeOffFrames_ = smokePulses_ = 0;
    sirenFrames_ = sirenQuietFrames_ = sirenTransitions_ = 0;
    sirenLastBin_ = -1;
    hornFrames_ = 0;
    doorStage_ = doorNote1Frames_ = doorNote2Frames_ = doorGapFrames_ = doorHold_ = 0;
    doorNote1Bin_ = doorNote2Bin_ = -1;
    glass_.abort();
    kettle_.reset();
    tailValid_ = false;  // frames were skipped: do not difference across the gap
  }

  static constexpr uint32_t kEchoTailMuteMs = 200u;
  float coeff_[kBins]{};
  float hann_[kFrameSamples]{};
  float noiseRms_ = 120.f;
  bool echoMuteActive_ = false;
  uint32_t echoMuteStartMs_ = 0;
  uint32_t lastAlertAtMs_ = 0;
  bool hasLastAlert_ = false;
  SoundAlert lastAlertType_ = SoundAlert::None;

  bool smokeInOn_ = false;
  uint16_t smokeOnFrames_ = 0, smokeOffFrames_ = 0, smokePulses_ = 0;
  uint16_t sirenFrames_ = 0, sirenQuietFrames_ = 0, sirenTransitions_ = 0;
  int sirenLastBin_ = -1;
  bool hornRule_ = true;
  uint16_t hornFrames_ = 0;
  uint8_t doorStage_ = 0;
  uint16_t doorNote1Frames_ = 0, doorNote2Frames_ = 0, doorGapFrames_ = 0;
  int doorNote1Bin_ = -1, doorNote2Bin_ = -1;
  static constexpr uint16_t kDoorMaxHoldFrames = 150;   // 3 s
  static constexpr uint16_t kDoorHoldFrames = 250;      // 5 s
  uint16_t doorFade_ = 0, doorWait_ = 0, doorHold_ = 0;
  float doorPeak_ = 0.f, doorTone_ = 0.f;               // frame power and tone power at the second note's peak

  GlassBreakTracker glass_;
  KettleTracker kettle_;
  static constexpr float kKettleMinRms = 200.f;
  static constexpr uint32_t kKettleAfterSmokeMs = 10000u;
  bool hasSmoke_ = false;
  uint32_t lastSmokeMs_ = 0;
  float tailX_ = 0.f, tailD1_ = 0.f, tailD2_ = 0.f;  // last sample / differences of the previous frame
  float tailDh_[4]{};
  bool tailValid_ = false;
};

}  // namespace rehber::sensors
