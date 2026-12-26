#pragma once
#include <cstdint>
// Rhythmic temporal tactons (Jones & Sarter, 2008) for a single wrist LRA/ERM actuator.
// Replaces frequency-only Left/Right coding (which suffers ~14x perceived intensity skew on ERM)
// with unmistakable temporal pulse patterns and intensity levels suitable for blind street navigation.
namespace rehber::haptics {

enum class TactonId : uint8_t {
  None = 0,
  Left,          // core: 2 short fast taps        . .
  Right,         // core: short, slow gap, long    .  -   (never starts long: would feel like Stop)
  Straight,      // ack: 1 gentle tap              .
  PreTurnLeft,   // notice: soft  -  -  + speech "20 metre sonra sola" (25-30 m ahead)
  PreTurnRight,  // notice: soft  -  -  + speech "20 metre sonra sağa" (25-30 m ahead)
  OffRoute,      // core: long then 2 fast shorts  - . .
  GpsWeak,       // notice: soft  -  -  + speech
  Arrived,       // core: short-long-short         . - .
  ReadAccepted,  // 1 crisp confirmation tap
  KeyClick,      // ultra-crisp 15 ms immediate LRA press feedback (<20 ms perceived lag)
  WorkingTick,   // very light 25 ms progress heartbeat during OCR upload
  ReadFailed,    // notice:  -  -  + speech
  Stopped,       // core: 1 long firm pulse (350 ms) -
  SosCountdown,  // alarm family: - - - (strong) + speech/sound
  SosSent,       // alarm family: - - - --
  ChargeStarted,       // rising double pulse (soft -> firm): unmistakable docked confirmation
  ChargeDisconnected,  // single crisp falling tap when lifted off dock
  ChargePoorContact,   // 3 rapid alert taps if VBUS chatters/drops right after docking
  ChargeFull,          // gentle double pulse when battery reaches 100%
  AlarmSmoke,          // urgent 4-pulse max-intensity smoke/fire alarm (non-interruptible)
  AlertSiren,          // alternating long-short-long-short siren warning
  AlertHorn,           // 2 heavy vehicle horn warning blasts
  AlertDoorbell,       // gentle distinct 2-chime doorbell cue
  WaitStageStep,       // gentle 25 ms breath/stage transition tap (distinct from danger alerts)
  LightFinderPing,     // crisp 18 ms brightness ping for ambient light finder
  FallWarning,         // urgent long-short-long fall pre-alarm (non-interruptible)
  BreakawayAlert,      // urgent 4-pulse child breakaway/strap-open alert (non-interruptible)
  // Glass / floor-shard additions (append only). Checked by TactonPerception.h (mustStandAlone).
  AlertGlass,          // glass break heard: 5 fast strong shorts . . . . . ("shards"), alarm family,
                       // recognisable WITHOUT speech
  ScanCaptured,        // floor scan: one frame taken (ack, single short)
  ScanNothing,         // floor scan: no shard seen, slow . . — — (never "safe"); recognisable without speech
  // Sound Recognition (append only): an information sound was recognised (doorbell, knock, cough, baby,
  // dog ...). Three quick taps then a long, . . . —, never strong: information, not danger. It is the
  // marker of the silent sound code (SoundCode.h): alone + the spoken name, or in quiet mode marker,
  // pause, the sound's number. Recognisable without speech (TactonPerception.h, mustStandAlone).
  SoundHeard,
  // Reminders (append only, 8 Dec 2026): a reminder or timer the wearer set by voice is due. A member of
  // the speech-paired notice family (soft — —, TactonPerception.h isSpeechPairedNotice): no new rhythm to
  // learn; "Hatırlatma zamanı." and the wearer's own words follow (TELEFONSUZ_AJAN.md §4.8).
  Reminder,
};

constexpr bool isSafetyAlarmTacton(TactonId id) {
  return id == TactonId::Stopped || id == TactonId::SosCountdown || id == TactonId::SosSent ||
         id == TactonId::AlarmSmoke || id == TactonId::AlertSiren || id == TactonId::AlertHorn ||
         id == TactonId::FallWarning || id == TactonId::BreakawayAlert || id == TactonId::AlertGlass;
}

struct TactonStep {
  uint16_t onMs;
  uint16_t gapMs;
  uint16_t intensityPermille;  // 0..1000 drive amplitude / duty
};

struct TactonPattern {
  const TactonStep* steps;
  uint8_t count;
  bool interruptible;
};

struct TactonOutput {
  virtual ~TactonOutput() = default;
  virtual bool setDrive(uint16_t permille) = 0;  // 0 = motor off
};

enum class TactonState : uint8_t { Idle, On, Gap, Fault };

template <uint8_t N>
constexpr uint8_t countOf(const TactonStep (&)[N]) { return N; }

inline TactonPattern patternFor(TactonId id) {
  // Sözlük (5 Aralık 2026, TactonPerception.h ile denetlenir): kısa "." = 70 ms, uzun "—" = 260 ms,
  // hızlı aralık 90 ms, ağır aralık 300 ms. Çekirdek yön tactonları yalnız vuruş sayısı ve
  // kısa/uzun ritmiyle ayrışır; şiddet farkına güvenilmez (ERM'de zayıf ipucu).
  //   Devam .      Dur —      Sol . .      Sağ .  —      Vardın . — .      Rotadan çıktın — . .
  //   Bildirim —  — (yumuşak, ardından konuşma)      Alarm — — — (güçlü, ardından ses)
  static constexpr TactonStep kLeft[] = {{70, 90, 900}, {70, 0, 900}};
  static constexpr TactonStep kRight[] = {{70, 300, 900}, {260, 0, 900}};
  static constexpr TactonStep kStraight[] = {{70, 0, 650}};
  // Dönüş öncesi uyarı artık bir bildirimdir: yön konuşmayla söylenir ("20 metre sonra sola").
  // Eski tasarımda dönüşün yumuşak kopyasıydı ve yalnız şiddetle ayrışıyordu (erken dönme riski).
  static constexpr TactonStep kPreLeft[] = {{260, 300, 500}, {260, 0, 500}};
  static constexpr TactonStep kPreRight[] = {{260, 300, 500}, {260, 0, 500}};
  static constexpr TactonStep kOffRoute[] = {{260, 90, 1000}, {70, 90, 1000}, {70, 0, 1000}};
  static constexpr TactonStep kGpsWeak[] = {{260, 300, 450}, {260, 0, 450}};
  static constexpr TactonStep kArrived[] = {{70, 90, 850}, {260, 90, 850}, {70, 0, 850}};
  static constexpr TactonStep kReadAcc[] = {{50, 0, 700}};
  static constexpr TactonStep kKeyClick[] = {{15, 0, 600}};
  static constexpr TactonStep kWorkTick[] = {{20, 0, 220}};
  static constexpr TactonStep kReadFail[] = {{260, 300, 750}, {260, 0, 750}};
  static constexpr TactonStep kStopped[] = {{350, 0, 950}};
  // Alarm ailesi "— — —" ile başlar; aile içi ayrım her zaman birlikte çalan sesle yapılır.
  static constexpr TactonStep kSosCount[] = {{260, 90, 1000}, {260, 90, 1000}, {260, 0, 1000}};
  static constexpr TactonStep kSosSent[] = {{260, 90, 1000}, {260, 90, 1000}, {260, 90, 1000}, {400, 0, 1000}};
  static constexpr TactonStep kChgStart[] = {{260, 300, 450}, {260, 0, 900}};
  static constexpr TactonStep kChgOff[] = {{65, 0, 600}};
  static constexpr TactonStep kChgPoor[] = {{260, 300, 800}, {260, 0, 800}};
  static constexpr TactonStep kChgFull[] = {{260, 300, 450}, {260, 0, 450}};
  static constexpr TactonStep kSmoke[] = {{240, 80, 1000}, {240, 80, 1000}, {240, 80, 1000}, {240, 0, 1000}};
  static constexpr TactonStep kSiren[] = {{260, 90, 950}, {70, 90, 800}, {260, 90, 950}, {70, 0, 800}};
  static constexpr TactonStep kHorn[] = {{260, 90, 1000}, {260, 90, 1000}, {260, 0, 1000}};
  static constexpr TactonStep kDoor[] = {{260, 300, 650}, {260, 0, 550}};
  static constexpr TactonStep kWaitStep[] = {{25, 0, 280}};
  static constexpr TactonStep kLightPing[] = {{18, 0, 520}};
  static constexpr TactonStep kFallWarn[] = {{300, 90, 1000}, {300, 90, 1000}, {300, 0, 1000}};
  static constexpr TactonStep kBreakaway[] = {{260, 80, 1000}, {260, 80, 1000}, {260, 80, 1000}, {260, 0, 1000}};
  // Cam kırılması (7 Aralık 2026). Sessiz kipte konuşmasız tanınmalı; alarm ailesinin "— — —"
  // başlangıcını bilerek kullanmaz (aile içi ayrım sese dayanır, burada ses yok). Beş hızlı güçlü
  // kısa vuruş: kırılan camın tıkırtısı gibi. Her tactondan ≥ 1,5 sağlam ipucu uzak (en yakın:
  // Sol ". ." ve Vardın ". — ."; 2 ipucu).
  // Since SoundHeard (. . . —, same first three shorts) the nearest is SoundHeard at 1.5 cues: it
  // differs at the 4th pulse (a 420 ms long vs a 70 ms short) and in level (urgent >= 900 vs normal).
  static constexpr TactonStep kGlass[] = {{70, 90, 1000}, {70, 90, 1000}, {70, 90, 1000}, {70, 90, 1000}, {70, 0, 1000}};
  // Tarama karesi çekildi: onay sınıfı, tek kısa (kol dururken çalar; LRA'da Tap::Click).
  static constexpr TactonStep kScanCap[] = {{40, 0, 750}};
  // Taramada parça görülmedi. "Temiz" ya da "tamam" gibi hissettirmemeli: onaylardan (tek kısa) ve
  // Vardın'dan (". — .") uzak; ağır tempoda iki kısa, sonra iki uzun: ". . — —". Her tactondan
  // ≥ 2 sağlam ipucu uzak. Konuşma (sessiz kip kapalıysa) "kaçırabilirim" der.
  // Since SoundHeard: >= 2 cues from acks and Arrived, 1.5 from SoundHeard (never in the same
  // situation: information sounds are held during a scan answer, TactonPerception.h StandAlone).
  static constexpr TactonStep kScanNone[] = {{70, 300, 650}, {70, 300, 650}, {260, 300, 650}, {260, 0, 650}};
  // Sound heard (Sound Recognition, 7 Dec 2026): . . . — fast, mid level ("ta-ta-ta-taaam", Morse V).
  // Step for step the sound code's marker at ClockTiming::standard() (SoundCode.h), so the wearer feels
  // the same head with speech and in quiet mode. Starts with light shorts and never reaches the alarm
  // level: information, not danger. 1.5 robust cues from every tacton (nearest OffRoute, Arrived,
  // AlertGlass, ScanNothing) and 3 from the direction marker . — — . (TactonPerception.h).
  static constexpr TactonStep kSoundHeard[] = {{70, 90, 700}, {70, 90, 700}, {70, 90, 700}, {420, 0, 700}};
  // Reminder due: the notice shape (— — soft, slow gap) like the doorbell and "okunamadı"; speech says what.
  static constexpr TactonStep kReminder[] = {{260, 300, 650}, {260, 0, 650}};
  switch (id) {
    case TactonId::Left: return {kLeft, countOf(kLeft), true};
    case TactonId::Right: return {kRight, countOf(kRight), true};
    case TactonId::Straight: return {kStraight, countOf(kStraight), true};
    case TactonId::PreTurnLeft: return {kPreLeft, countOf(kPreLeft), true};
    case TactonId::PreTurnRight: return {kPreRight, countOf(kPreRight), true};
    case TactonId::OffRoute: return {kOffRoute, countOf(kOffRoute), false};
    case TactonId::GpsWeak: return {kGpsWeak, countOf(kGpsWeak), true};
    case TactonId::Arrived: return {kArrived, countOf(kArrived), false};
    case TactonId::ReadAccepted: return {kReadAcc, countOf(kReadAcc), true};
    case TactonId::KeyClick: return {kKeyClick, countOf(kKeyClick), true};
    case TactonId::WorkingTick: return {kWorkTick, countOf(kWorkTick), true};
    case TactonId::ReadFailed: return {kReadFail, countOf(kReadFail), true};
    case TactonId::Stopped: return {kStopped, countOf(kStopped), false};
    case TactonId::SosCountdown: return {kSosCount, countOf(kSosCount), false};
    case TactonId::SosSent: return {kSosSent, countOf(kSosSent), false};
    case TactonId::ChargeStarted: return {kChgStart, countOf(kChgStart), true};
    case TactonId::ChargeDisconnected: return {kChgOff, countOf(kChgOff), true};
    case TactonId::ChargePoorContact: return {kChgPoor, countOf(kChgPoor), false};
    case TactonId::ChargeFull: return {kChgFull, countOf(kChgFull), true};
    case TactonId::AlarmSmoke: return {kSmoke, countOf(kSmoke), false};
    case TactonId::AlertSiren: return {kSiren, countOf(kSiren), false};
    case TactonId::AlertHorn: return {kHorn, countOf(kHorn), false};
    case TactonId::AlertDoorbell: return {kDoor, countOf(kDoor), true};
    case TactonId::WaitStageStep: return {kWaitStep, countOf(kWaitStep), true};
    case TactonId::LightFinderPing: return {kLightPing, countOf(kLightPing), true};
    case TactonId::FallWarning: return {kFallWarn, countOf(kFallWarn), false};
    case TactonId::BreakawayAlert: return {kBreakaway, countOf(kBreakaway), false};
    case TactonId::AlertGlass: return {kGlass, countOf(kGlass), false};
    case TactonId::ScanCaptured: return {kScanCap, countOf(kScanCap), true};
    case TactonId::ScanNothing: return {kScanNone, countOf(kScanNone), true};
    case TactonId::SoundHeard: return {kSoundHeard, countOf(kSoundHeard), true};
    case TactonId::Reminder: return {kReminder, countOf(kReminder), true};
    default: return {nullptr, 0, true};
  }
}

class TactonPlayer {
 public:
  explicit TactonPlayer(TactonOutput& out) : out_(out) {}

  void begin(uint32_t nowMs) {
    out_.setDrive(0);
    state_ = TactonState::Idle;
    active_ = TactonId::None;
    index_ = 0;
    atMs_ = lastMs_ = nowMs;
  }

  // Stop always has unconditional safety priority and clears non-fault playback immediately.
  void stop(uint32_t nowMs) {
    if (!out_.setDrive(0)) state_ = TactonState::Fault;
    else if (state_ != TactonState::Fault) state_ = TactonState::Idle;
    active_ = TactonId::None;
    index_ = 0;
    atMs_ = lastMs_ = nowMs;
  }

  bool play(TactonId id, uint32_t nowMs) {
    if (state_ == TactonState::Fault) return false;
    const TactonPattern p = patternFor(id);
    if (!p.steps || p.count == 0) return false;
    // Safety cues (Stopped / SOS / life-safety alarms) always preempt non-alarm cues;
    // WorkingTick and WaitStageStep never preempt an active pattern.
    if (state_ != TactonState::Idle) {
      if (id == TactonId::WorkingTick || id == TactonId::WaitStageStep) return false;
      const TactonPattern cur = patternFor(active_);
      if (!cur.interruptible) {
        const bool incomingEmergency = isSafetyAlarmTacton(id);
        const bool currentEmergency = isSafetyAlarmTacton(active_);
        if (id != TactonId::Stopped && (!incomingEmergency || (currentEmergency && id != TactonId::SosSent && id != TactonId::AlarmSmoke))) {
          return false;
        }
      }
    }
    active_ = id;
    index_ = 0;
    atMs_ = lastMs_ = nowMs;
    if (!out_.setDrive(p.steps[0].intensityPermille)) {
      fail();
      return false;
    }
    state_ = TactonState::On;
    return true;
  }

  void poll(uint32_t nowMs) {
    if (state_ != TactonState::On && state_ != TactonState::Gap) return;
    if (uint32_t(nowMs - lastMs_) > 100u) {
      fail();
      return;
    }
    lastMs_ = nowMs;
    const TactonPattern p = patternFor(active_);
    if (!p.steps || index_ >= p.count) {
      stop(nowMs);
      return;
    }
    const TactonStep& step = p.steps[index_];
    if (state_ == TactonState::On) {
      const uint32_t scaledOnMs = (uint32_t(step.onMs) * pulseScaleX100_ + 50u) / 100u;
      if (uint32_t(nowMs - atMs_) < scaledOnMs) return;
      if (!out_.setDrive(0)) {
        fail();
        return;
      }
      atMs_ = nowMs;
      if (index_ + 1 >= p.count || step.gapMs == 0) {
        state_ = TactonState::Idle;
        active_ = TactonId::None;
      } else {
        state_ = TactonState::Gap;
      }
      return;
    }
    if (uint32_t(nowMs - atMs_) < step.gapMs) return;
    ++index_;
    atMs_ = nowMs;
    if (!out_.setDrive(p.steps[index_].intensityPermille)) {
      fail();
      return;
    }
    state_ = TactonState::On;
  }

  TactonState state() const { return state_; }
  TactonId active() const { return active_; }
  bool busy() const { return state_ == TactonState::On || state_ == TactonState::Gap; }

  // Neuropathy compensation: stretches pulse durations (100 = 1.0x default, up to 160 = 1.6x).
  void setPulseWidthScaleX100(uint16_t scaleX100) {
    if (scaleX100 < 100u) scaleX100 = 100u;
    if (scaleX100 > 160u) scaleX100 = 160u;
    pulseScaleX100_ = scaleX100;
  }
  uint16_t pulseWidthScaleX100() const { return pulseScaleX100_; }

 private:
  void fail() {
    out_.setDrive(0);
    state_ = TactonState::Fault;
    active_ = TactonId::None;
  }

  TactonOutput& out_;
  TactonState state_ = TactonState::Idle;
  TactonId active_ = TactonId::None;
  uint8_t index_ = 0;
  uint16_t pulseScaleX100_ = 100;
  uint32_t atMs_ = 0;
  uint32_t lastMs_ = 0;
};

}  // namespace rehber::haptics
