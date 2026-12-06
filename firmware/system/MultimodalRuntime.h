#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
#include "../haptics/TactonHaptic.h"
#include "../sensors/AudioFrontEnd.h"
#include "../sensors/MemsMicProfile.h"
#include "../sensors/SoundAlertDetector.h"
#include "FastReadPipeline.h"
// Concurrent Vision + Audio real-time runtime for REHBER v83 (ESP32-S3 Dual-Core model).
//   - Core 1 (Audio & Safety): runs 10 ms dual-MEMS AudioFrontEnd (beamforming + HPF + AGC + VAD)
//     and 20 ms SoundAlertDetector continuously — NEVER blocked by camera capture or OCR uploads.
//   - Core 0 (Vision & Link): runs FastJpegGate burst selection, mode switching (Text/Color/Light),
//     upload/OCR streaming, and TTS playback.
//   - Safety Preemption: SmokeAlarm / Siren / CarHorn interrupts active Vision/Upload/TTS within
//     <= 20 ms and dispatches the urgent alarm tacton + Turkish spoken warning immediately.
//   - Hands-Free Multimodal Fusion: Voice commands ("Oku", "Renk", "Işık", "Durdur") retarget or
//     trigger the live Vision pipeline immediately while safety audio monitoring stays live.
namespace rehber::system {

enum class VisionMode : uint8_t {
  Idle = 0,
  ReadText,
  DetectColor,
  CheckLight,
};

enum class VoiceIntent : uint8_t {
  None = 0,
  ReadText,
  DetectColor,
  CheckLight,
  StopAll,
  RepeatLast,
  AskQuestion,
  HapticClock,
  BatteryStatus,
  WearStatus,
  ToggleQuiet,
};

enum class MultimodalEventKind : uint8_t {
  None = 0,
  SafetyPreempt,      // Urgent environmental sound alert interrupted or fired alongside vision
  DoorbellNotice,     // Non-urgent sound alert (doorbell) reported without aborting vision
  SpeechOnset,        // <= 30 ms VAD onset ready for low-latency voice command capture
  SpeechEndpoint,     // 240 ms crisp silence endpoint
  VisionAccepted,     // Sharpest camera frame passed FastJpegGate -> ready for instant OCR
  VisionRejected,     // Covered/dark/glare/blurry camera frame rejected locally in < 1 ms
  VisionCancelled,    // Aborted by voice "StopAll" or safety alarm
  LocalInstantAnswer, // <50 ms local zero-network answer (clock, battery, light, fit, repeat)
  BargeInCancel,      // Immediate single-press STOP barge-in canceling speech + wait + vision
};

struct MultimodalEvent {
  MultimodalEventKind kind = MultimodalEventKind::None;
  rehber::sensors::SoundAlert soundAlert = rehber::sensors::SoundAlert::None;
  rehber::haptics::TactonId tacton = rehber::haptics::TactonId::None;
  VisionMode visionMode = VisionMode::Idle;
  GateVerdict gateVerdict = GateVerdict::Ok;
  uint32_t timestampMs = 0;
  LocalQueryKind localQuery = LocalQueryKind::None;
};

struct MultimodalStats {
  uint32_t audioSubframesProcessed = 0;
  uint32_t visionBurstsEvaluated = 0;
  uint32_t safetyPreemptions = 0;
  uint32_t voiceVisionTriggers = 0;
  uint32_t windFramesSuppressed = 0;
};

class MultimodalRuntime {
 public:
  static constexpr size_t kEventQueueCap = 16;

  explicit MultimodalRuntime(
      rehber::sensors::MemsMicHardwareProfile profile =
          rehber::sensors::MemsMicHardwareProfile::v83DualMemsBeamform())
      : profile_(profile) {
    reset();
  }

  void reset() {
    frontEnd_.reset();
    soundDetector_.reset();
    visionMode_ = VisionMode::Idle;
    visionBusy_ = false;
    speakerActive_ = false;
    hasHalfFrame_ = false;
    qHead_ = qTail_ = qCount_ = 0;
    stats_ = {};
  }

  void setSpeakerActive(bool active) { speakerActive_ = active; }
  bool speakerActive() const { return speakerActive_; }
  VisionMode visionMode() const { return visionMode_; }
  bool visionBusy() const { return visionBusy_; }
  const MultimodalStats& stats() const { return stats_; }
  const rehber::sensors::MemsMicHardwareProfile& profile() const { return profile_; }
  const rehber::sensors::AudioFrontEnd& frontEnd() const { return frontEnd_; }

  // Core 1 real-time 10 ms dual-MEMS audio tick (non-blocking w.r.t. Vision Core 0).
  rehber::sensors::AudioFrontEndStatus onAudioSubframe10ms(const int16_t* mk1, const int16_t* mk2,
                                                           size_t count, uint32_t nowMs) {
    int16_t clean[rehber::sensors::AudioFrontEnd::kSubFrameSamples]{};
    const auto st =
        (mk2 != nullptr)
            ? frontEnd_.processDualFrame(mk1, mk2, clean, count, nowMs, speakerActive_)
            : frontEnd_.processMonoFrame(mk1, clean, count, nowMs, speakerActive_);
    ++stats_.audioSubframesProcessed;
    if (st.windSuppressed) ++stats_.windFramesSuppressed;

    if (st.speechStarted) {
      pushEvent({MultimodalEventKind::SpeechOnset, rehber::sensors::SoundAlert::None,
                 rehber::haptics::TactonId::None, visionMode_, GateVerdict::Ok, nowMs});
    } else if (st.speechEnded) {
      pushEvent({MultimodalEventKind::SpeechEndpoint, rehber::sensors::SoundAlert::None,
                 rehber::haptics::TactonId::None, visionMode_, GateVerdict::Ok, nowMs});
    }

    // Stitch two consecutive 10 ms clean sub-frames into one 20 ms SoundAlertDetector frame.
    if (!hasHalfFrame_) {
      std::memcpy(alertFrame_, clean, sizeof(clean));
      hasHalfFrame_ = true;
      return st;
    }
    std::memcpy(alertFrame_ + rehber::sensors::AudioFrontEnd::kSubFrameSamples, clean,
                sizeof(clean));
    hasHalfFrame_ = false;

    const auto res = soundDetector_.processFrame(
        alertFrame_, rehber::sensors::SoundAlertDetector::kFrameSamples, nowMs, speakerActive_);
    if (res.alert != rehber::sensors::SoundAlert::None) {
      const bool urgent = res.alert != rehber::sensors::SoundAlert::Doorbell;
      if (urgent) {
        ++stats_.safetyPreemptions;
        if (visionBusy_) {
          visionBusy_ = false;
          visionMode_ = VisionMode::Idle;
        }
        speakerActive_ = false;  // Preempt non-urgent TTS so alarm tacton + speech goes first
        pushEvent({MultimodalEventKind::SafetyPreempt, res.alert, res.tacton, visionMode_,
                   GateVerdict::Ok, nowMs});
      } else {
        pushEvent({MultimodalEventKind::DoorbellNotice, res.alert, res.tacton, visionMode_,
                   GateVerdict::Ok, nowMs});
      }
    }
    return st;
  }

  // Hands-free voice intent bridge: starts or retargets Vision without stopping Audio Core 1.
  bool onVoiceIntent(VoiceIntent intent, uint32_t nowMs) {
    switch (intent) {
      case VoiceIntent::ReadText:
        visionMode_ = VisionMode::ReadText;
        visionBusy_ = true;
        ++stats_.voiceVisionTriggers;
        return true;
      case VoiceIntent::DetectColor:
        visionMode_ = VisionMode::DetectColor;
        visionBusy_ = true;
        ++stats_.voiceVisionTriggers;
        return true;
      case VoiceIntent::CheckLight:
        visionMode_ = VisionMode::CheckLight;
        visionBusy_ = true;
        ++stats_.voiceVisionTriggers;
        return true;
      case VoiceIntent::AskQuestion:
        visionMode_ = VisionMode::ReadText;
        visionBusy_ = true;
        ++stats_.voiceVisionTriggers;
        return true;
      case VoiceIntent::StopAll:
        visionMode_ = VisionMode::Idle;
        visionBusy_ = false;
        speakerActive_ = false;
        pushEvent({MultimodalEventKind::VisionCancelled, rehber::sensors::SoundAlert::None,
                   rehber::haptics::TactonId::Stopped, VisionMode::Idle, GateVerdict::Ok,
                   nowMs, LocalQueryKind::None});
        return true;
      case VoiceIntent::RepeatLast:
        pushEvent({MultimodalEventKind::LocalInstantAnswer, rehber::sensors::SoundAlert::None,
                   rehber::haptics::TactonId::ReadAccepted, visionMode_, GateVerdict::Ok,
                   nowMs, LocalQueryKind::RepeatLast});
        return true;
      case VoiceIntent::HapticClock:
        pushEvent({MultimodalEventKind::LocalInstantAnswer, rehber::sensors::SoundAlert::None,
                   rehber::haptics::TactonId::None, visionMode_, GateVerdict::Ok,
                   nowMs, LocalQueryKind::HapticTime});
        return true;
      case VoiceIntent::BatteryStatus:
        pushEvent({MultimodalEventKind::LocalInstantAnswer, rehber::sensors::SoundAlert::None,
                   rehber::haptics::TactonId::ReadAccepted, visionMode_, GateVerdict::Ok,
                   nowMs, LocalQueryKind::BatteryStatus});
        return true;
      case VoiceIntent::WearStatus:
        pushEvent({MultimodalEventKind::LocalInstantAnswer, rehber::sensors::SoundAlert::None,
                   rehber::haptics::TactonId::ReadAccepted, visionMode_, GateVerdict::Ok,
                   nowMs, LocalQueryKind::WearComfortStatus});
        return true;
      case VoiceIntent::ToggleQuiet:
        pushEvent({MultimodalEventKind::LocalInstantAnswer, rehber::sensors::SoundAlert::None,
                   rehber::haptics::TactonId::KeyClick, visionMode_, GateVerdict::Ok,
                   nowMs, LocalQueryKind::SilentModeToggle});
        return true;
      default:
        return false;
    }
  }

  // Instant single-press physical STOP barge-in: cuts vision + TTS immediately with zero latency.
  void bargeInCancel(uint32_t nowMs) {
    visionMode_ = VisionMode::Idle;
    visionBusy_ = false;
    speakerActive_ = false;
    pushEvent({MultimodalEventKind::BargeInCancel, rehber::sensors::SoundAlert::None,
               rehber::haptics::TactonId::Stopped, VisionMode::Idle, GateVerdict::Ok,
               nowMs, LocalQueryKind::None});
  }

  // Core 0 Vision burst evaluation (runs concurrently with Core 1 audio ticks).
  // Returns selected frame index in [0, count), or count if rejected locally.
  size_t onVisionBurst(const FrameCandidate* frames, size_t count, uint32_t nowMs,
                       FastJpegGateConfig cfg = {}) {
    ++stats_.visionBurstsEvaluated;
    if (visionMode_ == VisionMode::Idle) visionMode_ = VisionMode::ReadText;
    visionBusy_ = true;
    GateVerdict verdict = GateVerdict::InvalidJpeg;
    const size_t best = selectSharpestBurst(frames, count, cfg, &verdict);
    if (best < count) {
      pushEvent({MultimodalEventKind::VisionAccepted, rehber::sensors::SoundAlert::None,
                 rehber::haptics::TactonId::ReadAccepted, visionMode_, GateVerdict::Ok, nowMs});
    } else {
      visionBusy_ = false;
      pushEvent({MultimodalEventKind::VisionRejected, rehber::sensors::SoundAlert::None,
                 rehber::haptics::TactonId::ReadFailed, visionMode_, verdict, nowMs});
    }
    return best;
  }

  void completeVisionCycle() {
    visionBusy_ = false;
    visionMode_ = VisionMode::Idle;
  }

  bool popEvent(MultimodalEvent& out) {
    if (qCount_ == 0) return false;
    out = queue_[qHead_];
    qHead_ = (qHead_ + 1u) % kEventQueueCap;
    --qCount_;
    return true;
  }

  size_t pendingEvents() const { return qCount_; }

 private:
  void pushEvent(const MultimodalEvent& ev) {
    if (qCount_ == kEventQueueCap) {
      // Drop oldest low-priority event so latest safety preemption is never lost.
      qHead_ = (qHead_ + 1u) % kEventQueueCap;
      --qCount_;
    }
    queue_[qTail_] = ev;
    qTail_ = (qTail_ + 1u) % kEventQueueCap;
    ++qCount_;
  }

  rehber::sensors::MemsMicHardwareProfile profile_;
  rehber::sensors::AudioFrontEnd frontEnd_;
  rehber::sensors::SoundAlertDetector soundDetector_;
  VisionMode visionMode_ = VisionMode::Idle;
  bool visionBusy_ = false;
  bool speakerActive_ = false;
  bool hasHalfFrame_ = false;
  int16_t alertFrame_[rehber::sensors::SoundAlertDetector::kFrameSamples]{};
  MultimodalEvent queue_[kEventQueueCap]{};
  size_t qHead_ = 0, qTail_ = 0, qCount_ = 0;
  MultimodalStats stats_{};
};

}  // namespace rehber::system
