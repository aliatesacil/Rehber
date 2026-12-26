#pragma once
#include <cstdint>

#include "TactonHaptic.h"

// Tek bilek ERM/LRA'sı için algısal karışma modeli.
//
// Neden: Tek motorlu bileklikte kullanıcı titreşimi "kaç vuruş" ve "kısa mı uzun mu" diye
// tanır; şiddet farkı zayıf ve güvenilmez bir ipucudur (ERM'de şiddet ile frekans birlikte
// değişir, kayış sıkılığı ve bilek dokusu algıyı kaydırır). Kaynaklar:
//  - Jones & Sarter 2008, Human Factors 50(1): ritim/zaman örüntüsü en belirgin ipucu;
//    şiddet en fazla 2–3 düzeyde ve güvenilmez.
//  - "Learning Vibes", IEEE WHC 2021 (tek bilek aktüatörü): kullanıcılar 8 varyasyondan en az
//    5'ini ayırt etti; tanıma eğitimle arttı.
//  - Wang vd. 2018 (arXiv 1811.03888): 5 örüntü laboratuvarda %95,7, dışarıda ≈%90, tepki 1,8 sn.
// Bu yüzden iki tacton ancak sağlam bir ipucuyla (vuruş sayısı ya da kısa/uzun ritmi)
// ayrışıyorsa "ayırt edilebilir" sayılır; şiddet ve tempo yalnız yardımcıdır.
//
// Mesafe birimi: 100 = bir sağlam ipucu farkı. Aynı bağlamda çalabilen iki tacton arasında
// mesafe en az kDistinctX100 olmalıdır. Model tasarım denetimi içindir; gerçek tanıma oranı
// kullanıcı denemesiyle ölçülmelidir (docs/verification/V84_KONFOR_DENEMESI.md, ≥%95 hedefi).
namespace rehber::haptics::perception {

// Kısa ("dit") ≤ 100 ms, uzun ("dah") ≥ 200 ms. Arası belirsizdir: kullanıcı iki türlü de
// algılayabilir, bu yüzden belirsiz vuruş hiçbir ritim farkı sağlamaz. Mors alfabesi 1:3 oranı
// kullanır; burada en az 1:2 şartı aranır.
constexpr uint16_t kShortMaxMs = 100;
constexpr uint16_t kLongMinMs = 200;
// Ortalama aralık ≤ 120 ms hızlı, ≥ 250 ms yavaş.
constexpr uint16_t kFastGapMaxMs = 120;
constexpr uint16_t kSlowGapMinMs = 250;
// Şiddet: ≤ 550‰ yumuşak, ≥ 800‰ güçlü.
constexpr uint16_t kSoftMaxPermille = 550;
constexpr uint16_t kStrongMinPermille = 800;

constexpr uint16_t kDistinctX100 = 100;
constexpr uint8_t kMaxPulses = 8;

enum class PulseClass : uint8_t { Short, Ambiguous, Long };
enum class Tempo : uint8_t { Single, Fast, Ambiguous, Slow };
enum class Level : uint8_t { Soft, Mid, Strong };

struct Signature {
  uint8_t count = 0;
  PulseClass cls[kMaxPulses] = {};
  Tempo tempo = Tempo::Single;
  Level level = Level::Mid;
};

constexpr PulseClass classifyPulse(uint16_t onMs) {
  return onMs <= kShortMaxMs ? PulseClass::Short
         : onMs >= kLongMinMs ? PulseClass::Long
                              : PulseClass::Ambiguous;
}

inline Signature signatureOf(const TactonPattern& p) {
  Signature s;
  if (!p.steps || p.count == 0) return s;
  s.count = p.count > kMaxPulses ? kMaxPulses : p.count;
  uint32_t gapSum = 0;
  uint32_t levelSum = 0;
  for (uint8_t i = 0; i < s.count; ++i) {
    s.cls[i] = classifyPulse(p.steps[i].onMs);
    levelSum += p.steps[i].intensityPermille;
    if (i + 1 < s.count) gapSum += p.steps[i].gapMs;
  }
  if (s.count >= 2) {
    const uint32_t meanGap = gapSum / (s.count - 1u);
    s.tempo = meanGap <= kFastGapMaxMs ? Tempo::Fast
              : meanGap >= kSlowGapMinMs ? Tempo::Slow
                                         : Tempo::Ambiguous;
  }
  const uint32_t meanLevel = levelSum / s.count;
  s.level = meanLevel <= kSoftMaxPermille ? Level::Soft
            : meanLevel >= kStrongMinPermille ? Level::Strong
                                              : Level::Mid;
  return s;
}

// Algısal mesafe (×100). Sağlam ipuçları:
//  - Vuruş sayısı: biri en fazla 2 vuruşsa her fark 100; ikisi de ≥ 3 vuruşsa hızlı vuruşları
//    saymak hataya açık olduğundan fark başına 50.
//  - Ritim: ortak başlangıç dizisinde kısa↔uzun her konum 100 (insan örüntünün başını en iyi
//    yakalar). Belirsiz vuruş fark üretmez.
// Yardımcı ipuçları: hızlı↔yavaş tempo 50, yumuşak↔güçlü şiddet 25.
inline uint16_t distanceX100(const Signature& a, const Signature& b) {
  uint32_t d = 0;
  const uint8_t lo = a.count < b.count ? a.count : b.count;
  const uint8_t hi = a.count < b.count ? b.count : a.count;
  if (hi != lo) {
    const uint32_t perStep = lo <= 2 ? 100u : 50u;
    const uint32_t diff = uint32_t(hi - lo);
    d += perStep * (diff > 2u ? 2u : diff);
  }
  for (uint8_t i = 0; i < lo; ++i) {
    const bool shortLong = (a.cls[i] == PulseClass::Short && b.cls[i] == PulseClass::Long) ||
                           (a.cls[i] == PulseClass::Long && b.cls[i] == PulseClass::Short);
    if (shortLong) d += 100;
  }
  const bool tempoSplit = (a.tempo == Tempo::Fast && b.tempo == Tempo::Slow) ||
                          (a.tempo == Tempo::Slow && b.tempo == Tempo::Fast);
  if (tempoSplit) d += 50;
  const bool levelSplit = (a.level == Level::Soft && b.level == Level::Strong) ||
                          (a.level == Level::Strong && b.level == Level::Soft);
  if (levelSplit) d += 25;
  return d > 0xFFFFu ? 0xFFFFu : uint16_t(d);
}

inline uint16_t distanceX100(TactonId a, TactonId b) {
  return distanceX100(signatureOf(patternFor(a)), signatureOf(patternFor(b)));
}

// Bir tactonun çalabildiği bağlamlar. Aynı bağlamda çalabilen iki tacton karışmamalıdır.
enum ContextMask : uint8_t {
  kWalk = 1u << 0,  // rota, yürüme güvenliği, dış ortam uyarıları
  kRead = 1u << 1,  // okuma, soru-cevap, ışık bulma
  kHome = 1u << 2,  // şarj, ev uyarıları
};

// Tactonlar dört sınıftadır. Yalnız çekirdek yönlendirme ve alarm sınıfı titreşimden tek
// başına tanınmak zorundadır; diğerleri ya zamanlamadan (onay) ya da hemen ardından gelen
// konuşmadan (bildirim) anlam alır. Araştırma tek aktüatörde güvenilir tanınan örüntü
// sayısını ≈5–8 ile sınırlar; 27 ayrı örüntüyü ezberletmek yerine bu sınıflama kullanılır.
// Patterns recognised without speech are counted per situation (StandAlone below, at most 8 in any
// situation; tested). Acknowledgements and notices are one class each and are not memorised.
//
// Onay: tuşa basınca, okuma kabul edilince, beklerken, rotada "devam". Kendi aralarında
// tanınmaları gerekmez ama hiçbir uyarı ya da yönle karışmamalıdırlar.
constexpr bool isAckTacton(TactonId id) {
  return id == TactonId::KeyClick || id == TactonId::ReadAccepted || id == TactonId::WorkingTick ||
         id == TactonId::WaitStageStep || id == TactonId::LightFinderPing ||
         id == TactonId::ChargeDisconnected || id == TactonId::Straight || id == TactonId::ScanCaptured;
}

// Bildirim: "dinle, söyleyeceğim" anlamında tek ortak dokunsal aile; ne olduğunu hemen ardından
// gelen konuşma söyler (ör. "20 metre sonra sola", "GPS zayıf", "okuyamadım"). Sessiz kipte
// bildirimler ertelenir; bu yüzden kendi aralarında ayrışmaları gerekmez.
constexpr bool isSpeechPairedNotice(TactonId id) {
  return id == TactonId::PreTurnLeft || id == TactonId::PreTurnRight || id == TactonId::GpsWeak ||
         id == TactonId::ReadFailed || id == TactonId::ChargeStarted || id == TactonId::ChargeFull ||
         id == TactonId::ChargePoorContact || id == TactonId::AlertDoorbell || id == TactonId::Reminder;
}

// Alarm ailesi: her zaman sesli alarm/konuşmayla birlikte çalar ve sessiz kipte de susmaz.
// Aile içi ayrım sesle yapılır; aileden dışarıya karşı ise geniş payla ayrışmalıdır.
constexpr bool isAlarmFamily(TactonId id) {
  return isSafetyAlarmTacton(id) && id != TactonId::Stopped;
}

// Çekirdek yönlendirme: konuşma olmadan, yürürken ve gürültüde tanınması gerekenler.
constexpr bool isCoreNavTacton(TactonId id) {
  return id == TactonId::Left || id == TactonId::Right || id == TactonId::Stopped ||
         id == TactonId::Arrived || id == TactonId::OffRoute;
}

// Çekirdek çiftler arasında ve alarm ile alarm olmayan (onay dışı) her tacton arasında
// istenen pay: bir sağlam ipucu + bir yardımcı ipucu.
constexpr uint16_t kCoreMarginX100 = 150;

// Tek başına tanınması gerekenler (7 Aralık 2026): sessiz kipte (toplu taşıma, ders) hiçbir ses
// ya da konuşma eşlik etmez, kullanıcı yalnız titreşimden anlamalıdır.
//  - AlertGlass: cam kırılma alarmı. Alarm ailesi aile içinde sesle ayrışır; bu tacton ise sessiz
//    kipte de ayrışmalı, bu yüzden alarm ailesi muafiyeti ona uygulanmaz.
//  - ScanNothing: "bu taramada parça görmedim". Asla "temiz/tamam" sanılmamalı.
// Bu ikisi için bağlam ve sınıf muafiyeti yoktur: her tactondan (alarmlar, onaylar, bildirimler
// dahil) en az kCoreMarginX100 uzak olmalıdırlar. Model gevşetilmedi; diğer çiftlerin kuralları aynı.
//  - SoundHeard (sound recognition): an information sound was heard. In quiet mode and for deafblind
//    wearers no speech follows, only the sound's number (SoundCode.h), so the cue itself must say
//    "a sound, not a direction / an alarm / a time". Same rule, no exemption.
constexpr bool mustStandAlone(TactonId id) {
  return id == TactonId::AlertGlass || id == TactonId::ScanNothing || id == TactonId::SoundHeard;
}

// ---- How many patterns the wearer must tell apart without speech (7 Dec 2026) ----
// The research limit (one wrist actuator: ~5-8 patterns recognised reliably; "Learning Vibes" WHC
// 2021, Wang et al. 2018) is a limit on the set the wearer chooses from at that moment: absolute
// identification gets worse with the number of alternatives (Miller 1956; Brown, Brewster & Purchase,
// WHC 2005: 3 rhythms 93 %, 3 x 3 rhythm-roughness tactons 71 %). The same idea is behind contextsOf().
// So the stand-alone patterns are listed with the situations they can occur in, and no situation may
// hold more than kMaxStandAlonePerSituation. The total is a ratchet: adding a pattern is a decision
// (update the test and firmware/haptics/README.md), never a side effect.
//
// The two code markers share one grammar with the haptic clock ("short, then at once long = not a
// time but a code; after the pause comes a clock number"), so the number part adds nothing to learn.
// The markers themselves are patterns and are counted: the direction marker . — — . (DirectionCode.h,
// not a TactonId) and the sound marker . . . — (SoundHeard, SoundCode.h).
enum Situation : uint8_t {
  kNavigating = 1u << 0,  // route guidance running: the core direction cues
  kScanAnswer = 1u << 1,  // the answer to the wearer's own floor scan: ScanNothing or the direction code.
                          // The runtime holds information sounds (SoundHeard / sound code) until the
                          // scan, the direction code and the pointer are over; the scan is done standing
                          // still ("olduğun yerde dur"), not while route guidance turns the wearer.
  kOtherwise = 1u << 2,   // home, reading, waiting, idle
};
constexpr uint8_t kEverySituation = kNavigating | kScanAnswer | kOtherwise;
constexpr uint8_t kMaxStandAlonePerSituation = 8;

enum class StandAlone : uint8_t {
  Left,
  Right,
  Stopped,
  Arrived,
  OffRoute,
  AlarmFamily,      // — — — and its variants: one pattern; which alarm is said (smoke, siren, horn ...)
  Glass,            // AlertGlass . . . . .
  ScanNothing,      // . . — — slow
  DirectionMarker,  // . — — .  then the clock hour (DirectionCode.h)
  SoundMarker,      // . . . —  = SoundHeard, then the sound's number in quiet mode (SoundCode.h)
  Count,            // also "not a stand-alone pattern"
};
constexpr uint8_t kStandAloneTotal = uint8_t(StandAlone::Count);

constexpr StandAlone standAloneOf(TactonId id) {
  switch (id) {
    case TactonId::Left: return StandAlone::Left;
    case TactonId::Right: return StandAlone::Right;
    case TactonId::Stopped: return StandAlone::Stopped;
    case TactonId::Arrived: return StandAlone::Arrived;
    case TactonId::OffRoute: return StandAlone::OffRoute;
    case TactonId::AlertGlass: return StandAlone::Glass;
    case TactonId::ScanNothing: return StandAlone::ScanNothing;
    case TactonId::SoundHeard: return StandAlone::SoundMarker;
    default: return isAlarmFamily(id) ? StandAlone::AlarmFamily : StandAlone::Count;
  }
}

constexpr uint8_t situationsOf(StandAlone p) {
  switch (p) {
    case StandAlone::Left:
    case StandAlone::Right:
    case StandAlone::Arrived:
    case StandAlone::OffRoute:
      return kNavigating;
    case StandAlone::Stopped:
    case StandAlone::AlarmFamily:
    case StandAlone::Glass:
      return kEverySituation;  // can come at any moment
    case StandAlone::ScanNothing:
    case StandAlone::DirectionMarker:
      return kScanAnswer;      // only as the answer to the wearer's own scan
    case StandAlone::SoundMarker:
      return kNavigating | kOtherwise;  // unsolicited, but held during a scan answer
    default:
      return 0;
  }
}

constexpr uint8_t standAloneCountIn(Situation s) {
  uint8_t n = 0;
  for (uint8_t i = 0; i < kStandAloneTotal; ++i) {
    if (situationsOf(StandAlone(i)) & s) ++n;
  }
  return n;
}
static_assert(standAloneCountIn(kNavigating) <= kMaxStandAlonePerSituation &&
                  standAloneCountIn(kScanAnswer) <= kMaxStandAlonePerSituation &&
                  standAloneCountIn(kOtherwise) <= kMaxStandAlonePerSituation,
              "too many stand-alone patterns in one situation (research limit ~5-8)");

constexpr uint8_t contextsOf(TactonId id) {
  switch (id) {
    case TactonId::Left:
    case TactonId::Right:
    case TactonId::Straight:
    case TactonId::PreTurnLeft:
    case TactonId::PreTurnRight:
    case TactonId::OffRoute:
    case TactonId::GpsWeak:
    case TactonId::Arrived:
    case TactonId::AlertHorn:
    case TactonId::BreakawayAlert:
      return kWalk;
    case TactonId::ReadAccepted:
    case TactonId::WorkingTick:
    case TactonId::ReadFailed:
    case TactonId::WaitStageStep:
    case TactonId::LightFinderPing:
    case TactonId::ScanCaptured:
      return kRead;
    case TactonId::ChargeStarted:
    case TactonId::ChargeDisconnected:
    case TactonId::ChargePoorContact:
    case TactonId::ChargeFull:
    case TactonId::AlertDoorbell:
      return kHome;
    case TactonId::AlarmSmoke:
      return kHome | kRead;
    case TactonId::KeyClick:
    case TactonId::Stopped:
    case TactonId::SosCountdown:
    case TactonId::SosSent:
    case TactonId::AlertSiren:
    case TactonId::FallWarning:
    case TactonId::AlertGlass:
    case TactonId::ScanNothing:
    case TactonId::SoundHeard:
    case TactonId::Reminder:   // a timer runs out wherever the wearer is
      return kWalk | kRead | kHome;
    default:
      return 0;
  }
}

// İki tacton aynı anda karşılaşılabilir mi? Güvenlik alarmları her an gelebilir; bu yüzden
// bağlamdan bağımsız olarak her (onay dışı) tactonla karşılaştırılır. Aynı sınıftaki onaylar,
// bildirimler ve alarmlar kendi aralarında muaftır (anlamı zamanlama ya da ses taşır).
inline bool mustBeDistinct(TactonId a, TactonId b) {
  if (a == b) return false;
  if (mustStandAlone(a) || mustStandAlone(b)) return true;
  if (isAckTacton(a) && isAckTacton(b)) return false;
  if (isSpeechPairedNotice(a) && isSpeechPairedNotice(b)) return false;
  if (isAlarmFamily(a) && isAlarmFamily(b)) return false;
  if (isSafetyAlarmTacton(a) || isSafetyAlarmTacton(b)) return true;
  return (contextsOf(a) & contextsOf(b)) != 0;
}

// Çifte uygulanacak en küçük mesafe.
inline uint16_t requiredDistanceX100(TactonId a, TactonId b) {
  if (mustStandAlone(a) || mustStandAlone(b)) return kCoreMarginX100;
  if (isCoreNavTacton(a) && isCoreNavTacton(b)) return kCoreMarginX100;
  const bool alarmVsOther = (isAlarmFamily(a) != isAlarmFamily(b)) && !isAckTacton(a) && !isAckTacton(b);
  if (alarmVsOther) return kCoreMarginX100;
  return kDistinctX100;
}

struct Conflict {
  TactonId a = TactonId::None;
  TactonId b = TactonId::None;
  uint16_t distanceX100 = 0;
  uint16_t requiredX100 = 0;
};

constexpr TactonId kFirstTacton = TactonId::Left;
constexpr TactonId kLastTacton = TactonId::Reminder;

// Karışan çiftleri bulur; dönen değer toplam çift sayısıdır (out kapasitesinden fazla olabilir).
inline uint16_t findConflicts(Conflict* out, uint16_t capacity) {
  uint16_t total = 0;
  for (uint8_t i = uint8_t(kFirstTacton); i <= uint8_t(kLastTacton); ++i) {
    for (uint8_t j = uint8_t(i + 1); j <= uint8_t(kLastTacton); ++j) {
      const TactonId a = TactonId(i);
      const TactonId b = TactonId(j);
      if (!mustBeDistinct(a, b)) continue;
      const uint16_t d = distanceX100(a, b);
      if (d >= requiredDistanceX100(a, b)) continue;
      if (out && total < capacity) out[total] = Conflict{a, b, d, requiredDistanceX100(a, b)};
      ++total;
    }
  }
  return total;
}

}  // namespace rehber::haptics::perception
