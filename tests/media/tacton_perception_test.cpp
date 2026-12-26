// Tek motorlu bileklikte tactonların birbirine karışmadığını denetler.
// Derleme (tek satır): g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I.
//   tests/media/tacton_perception_test.cpp -o /tmp/tacton_perception_test && /tmp/tacton_perception_test
#include <cstdio>
#include <cstdlib>

#include "../../firmware/haptics/AdaptiveHaptics.h"
#include "../../firmware/haptics/TactonPerception.h"

using namespace rehber::haptics;
using namespace rehber::haptics::perception;

static int g_failures = 0;
#define CHECK(cond)                                                     \
  do {                                                                  \
    if (!(cond)) {                                                      \
      std::printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);       \
      ++g_failures;                                                     \
    }                                                                   \
  } while (0)

static const char* nameOf(TactonId id) {
  switch (id) {
    case TactonId::Left: return "Left";
    case TactonId::Right: return "Right";
    case TactonId::Straight: return "Straight";
    case TactonId::PreTurnLeft: return "PreTurnLeft";
    case TactonId::PreTurnRight: return "PreTurnRight";
    case TactonId::OffRoute: return "OffRoute";
    case TactonId::GpsWeak: return "GpsWeak";
    case TactonId::Arrived: return "Arrived";
    case TactonId::ReadAccepted: return "ReadAccepted";
    case TactonId::KeyClick: return "KeyClick";
    case TactonId::WorkingTick: return "WorkingTick";
    case TactonId::ReadFailed: return "ReadFailed";
    case TactonId::Stopped: return "Stopped";
    case TactonId::SosCountdown: return "SosCountdown";
    case TactonId::SosSent: return "SosSent";
    case TactonId::ChargeStarted: return "ChargeStarted";
    case TactonId::ChargeDisconnected: return "ChargeDisconnected";
    case TactonId::ChargePoorContact: return "ChargePoorContact";
    case TactonId::ChargeFull: return "ChargeFull";
    case TactonId::AlarmSmoke: return "AlarmSmoke";
    case TactonId::AlertSiren: return "AlertSiren";
    case TactonId::AlertHorn: return "AlertHorn";
    case TactonId::AlertDoorbell: return "AlertDoorbell";
    case TactonId::WaitStageStep: return "WaitStageStep";
    case TactonId::LightFinderPing: return "LightFinderPing";
    case TactonId::FallWarning: return "FallWarning";
    case TactonId::BreakawayAlert: return "BreakawayAlert";
    case TactonId::AlertGlass: return "AlertGlass";
    case TactonId::ScanCaptured: return "ScanCaptured";
    case TactonId::ScanNothing: return "ScanNothing";
    case TactonId::SoundHeard: return "SoundHeard";
    case TactonId::Reminder: return "Reminder";
    default: return "?";
  }
}

static void printSignature(TactonId id) {
  const Signature s = signatureOf(patternFor(id));
  std::printf("  %-18s ", nameOf(id));
  for (uint8_t i = 0; i < s.count; ++i) {
    std::putchar(s.cls[i] == PulseClass::Short ? '.' : s.cls[i] == PulseClass::Long ? '-' : '?');
  }
  std::printf("%*s tempo=%s level=%s\n", 6 - s.count, "",
              s.tempo == Tempo::Single ? "tek" : s.tempo == Tempo::Fast ? "hizli"
              : s.tempo == Tempo::Slow ? "yavas" : "belirsiz",
              s.level == Level::Soft ? "yumusak" : s.level == Level::Strong ? "guclu" : "orta");
}

static void testModel() {
  CHECK(classifyPulse(65) == PulseClass::Short);
  CHECK(classifyPulse(100) == PulseClass::Short);
  CHECK(classifyPulse(150) == PulseClass::Ambiguous);
  CHECK(classifyPulse(200) == PulseClass::Long);

  static constexpr TactonStep kSS[] = {{70, 90, 900}, {70, 0, 900}};
  static constexpr TactonStep kSSsoft[] = {{70, 90, 450}, {70, 0, 450}};
  static constexpr TactonStep kLS[] = {{260, 90, 900}, {70, 0, 900}};
  static constexpr TactonStep kSSslow[] = {{70, 300, 900}, {70, 0, 900}};
  static constexpr TactonStep kSSS[] = {{70, 90, 900}, {70, 90, 900}, {70, 0, 900}};
  static constexpr TactonStep kSSSS[] = {{70, 90, 900}, {70, 90, 900}, {70, 90, 900}, {70, 0, 900}};
  static constexpr TactonStep kAA[] = {{150, 90, 900}, {150, 0, 900}};
  const Signature ss = signatureOf({kSS, 2, true});
  const Signature ssSoft = signatureOf({kSSsoft, 2, true});
  const Signature ls = signatureOf({kLS, 2, true});
  const Signature ssSlow = signatureOf({kSSslow, 2, true});
  const Signature sss = signatureOf({kSSS, 3, true});
  const Signature ssss = signatureOf({kSSSS, 4, true});
  const Signature aa = signatureOf({kAA, 2, true});

  // Yalnız şiddet farkı yetmez (eski "dönüş öncesi" ile "dönüş" sorunu).
  CHECK(distanceX100(ss, ssSoft) == 25);
  // Yalnız tempo farkı da yetmez.
  CHECK(distanceX100(ss, ssSlow) == 50);
  // Kısa↔uzun ritim tek başına yeter.
  CHECK(distanceX100(ss, ls) >= kDistinctX100);
  // 2 ile 3 vuruş ayrılır; 3 ile 4 hızlı vuruşu saymak güvenilmez.
  CHECK(distanceX100(ss, sss) >= kDistinctX100);
  CHECK(distanceX100(sss, ssss) < kDistinctX100);
  // Belirsiz süreli vuruş hiçbir ritim farkı üretmez.
  CHECK(distanceX100(aa, ss) < kDistinctX100);
  CHECK(distanceX100(aa, ls) < kDistinctX100);
  // Simetri.
  CHECK(distanceX100(ls, ss) == distanceX100(ss, ls));

  CHECK(mustBeDistinct(TactonId::FallWarning, TactonId::Arrived));
  CHECK(mustBeDistinct(TactonId::Left, TactonId::PreTurnLeft));
  CHECK(!mustBeDistinct(TactonId::KeyClick, TactonId::ReadAccepted));
  CHECK(!mustBeDistinct(TactonId::ReadFailed, TactonId::OffRoute));  // farklı bağlam
  CHECK(!mustBeDistinct(TactonId::PreTurnLeft, TactonId::GpsWeak));   // ikisi de konuşmayla gelir
  CHECK(!mustBeDistinct(TactonId::AlarmSmoke, TactonId::SosSent));    // alarm ailesi sesle ayrışır
  CHECK(mustBeDistinct(TactonId::FallWarning, TactonId::PreTurnLeft));
  CHECK(requiredDistanceX100(TactonId::Left, TactonId::Right) == kCoreMarginX100);
  CHECK(requiredDistanceX100(TactonId::FallWarning, TactonId::GpsWeak) == kCoreMarginX100);
  for (uint8_t i = uint8_t(kFirstTacton); i <= uint8_t(kLastTacton); ++i) {
    CHECK(contextsOf(TactonId(i)) != 0);  // yeni tacton bağlama atanmadan eklenemez
  }
}

static void testVocabulary() {
  std::printf("Tacton imzalari (. kisa, - uzun, ? belirsiz):\n");
  for (uint8_t i = uint8_t(kFirstTacton); i <= uint8_t(kLastTacton); ++i) printSignature(TactonId(i));

  Conflict conflicts[64];
  const uint16_t n = findConflicts(conflicts, 64);
  for (uint16_t i = 0; i < n && i < 64; ++i) {
    std::printf("KARISIR: %-16s ~ %-16s mesafe=%u (gereken %u)\n", nameOf(conflicts[i].a),
                nameOf(conflicts[i].b), unsigned(conflicts[i].distanceX100),
                unsigned(conflicts[i].requiredX100));
  }
  std::printf("Karisan cift: %u\n", unsigned(n));
  CHECK(n == 0);

  // Çekirdek yön kümesi küçük kalmalı (araştırma: tek aktüatörde ≈5 örüntü %90–95 tanınır).
  int coreCount = 0;
  for (uint8_t i = uint8_t(kFirstTacton); i <= uint8_t(kLastTacton); ++i) {
    if (isCoreNavTacton(TactonId(i))) ++coreCount;
  }
  CHECK(coreCount <= 5);
  // "Sağ" ve "Rotadan çıktın" uzun vuruşla başlamamalı mı? Dur (tek uzun) ile başlangıçta
  // karışmaması için yalnız Dur ve Rotadan çıktın (ardından hızlı çift) uzunla başlayabilir.
  const Signature right = signatureOf(patternFor(TactonId::Right));
  CHECK(right.count >= 1 && right.cls[0] == PulseClass::Short);
}

// Sessiz kipte konuşmasız tanınması gereken tactonlar: alarm ailesi dahil herkesten ayrışır.
static void testStandAlone() {
  for (uint8_t i = uint8_t(kFirstTacton); i <= uint8_t(kLastTacton); ++i) {
    CHECK(nameOf(TactonId(i))[0] != '?');  // isim tablosu eksiksiz
  }
  const TactonId alone[] = {TactonId::AlertGlass, TactonId::ScanNothing, TactonId::SoundHeard};
  for (TactonId s : alone) {
    CHECK(mustStandAlone(s));
    uint16_t nearest = 0xFFFF;
    TactonId nearestId = TactonId::None;
    for (uint8_t i = uint8_t(kFirstTacton); i <= uint8_t(kLastTacton); ++i) {
      const TactonId o = TactonId(i);
      if (o == s) continue;
      CHECK(mustBeDistinct(s, o) && mustBeDistinct(o, s));  // bağlam ve sınıf muafiyeti yok
      CHECK(requiredDistanceX100(s, o) >= kCoreMarginX100);
      const uint16_t d = distanceX100(s, o);
      if (d < kCoreMarginX100) std::printf("YAKIN: %s ~ %s %u\n", nameOf(s), nameOf(o), unsigned(d));
      CHECK(d >= kCoreMarginX100);
      if (d < nearest) {
        nearest = d;
        nearestId = o;
      }
    }
    std::printf("  %-12s en yakin: %-14s mesafe=%u\n", nameOf(s), nameOf(nearestId), unsigned(nearest));
  }
  // Alarm ailesinin kendi içindeki muafiyet diğer alarmlar için aynen duruyor (model gevşetilmedi).
  CHECK(!mustBeDistinct(TactonId::AlarmSmoke, TactonId::SosSent));
  CHECK(!mustBeDistinct(TactonId::AlertHorn, TactonId::FallWarning));
  CHECK(mustBeDistinct(TactonId::AlertGlass, TactonId::AlarmSmoke));
  CHECK(mustBeDistinct(TactonId::AlertGlass, TactonId::AlertSiren));
  CHECK(mustBeDistinct(TactonId::ScanNothing, TactonId::ScanCaptured));   // onay sınıfı muaf değil
  CHECK(mustBeDistinct(TactonId::ScanNothing, TactonId::ReadFailed));     // bildirim sınıfı muaf değil
  // "Parça yok" hiçbir zaman "tamam/vardın" gibi hissettirmez: tek kısa onaydan ve Vardın'dan ≥ 2 ipucu.
  CHECK(distanceX100(TactonId::ScanNothing, TactonId::Arrived) >= 200);
  CHECK(distanceX100(TactonId::ScanNothing, TactonId::Straight) >= 200);
  CHECK(distanceX100(TactonId::ScanNothing, TactonId::ReadAccepted) >= 200);
  // Cam alarmı bir güvenlik tactonudur: STOP dışında kesilmez, sessiz kipte de çalar.
  CHECK(isSafetyAlarmTacton(TactonId::AlertGlass) && isAlarmFamily(TactonId::AlertGlass));
  CHECK(!patternFor(TactonId::AlertGlass).interruptible);
  CHECK(isAckTacton(TactonId::ScanCaptured));
  CHECK(signatureOf(patternFor(TactonId::ScanCaptured)).count == 1);
  // "Ses duydum" bilgidir, tehlike değil: alarm değil, kesilebilir, güçlü değil, uzunla başlamaz
  // (alarm ailesinin "— — —" başı), Dur'la başlangıçta karışmaz.
  {
    const TactonPattern p = patternFor(TactonId::SoundHeard);
    const Signature s = signatureOf(p);
    CHECK(!isSafetyAlarmTacton(TactonId::SoundHeard) && !isAlarmFamily(TactonId::SoundHeard));
    CHECK(!isAckTacton(TactonId::SoundHeard) && !isSpeechPairedNotice(TactonId::SoundHeard));
    CHECK(p.interruptible);
    CHECK(s.level != Level::Strong && s.cls[0] == PulseClass::Short);
    for (uint8_t i = 0; i < p.count; ++i) CHECK(p.steps[i].intensityPermille < kStrongMinPermille);
    // . . . — fast: three shorts then a long ("a short right before a long": a code, never a clock group).
    CHECK(s.count == 4 && s.cls[1] == PulseClass::Short && s.cls[2] == PulseClass::Short &&
          s.cls[3] == PulseClass::Long && s.tempo == Tempo::Fast);
    // Information sounds are told in quiet mode at the softest reliable level, not dropped (Ambient).
    CHECK(contextsOf(TactonId::SoundHeard) == (kWalk | kRead | kHome));
  }
}

// Konuşmasız tanınan desen sayısı (7 Aralık 2026, ses tanıma). Araştırmanın sınırı (≈5–8) kullanıcının o
// anda aralarından seçtiği küme içindir; bu yüzden desenler karşılaşılabildikleri durumlarla sayılır.
static void testStandAloneCount() {
  // Every tacton that must be recognised without speech is listed (a new one cannot slip in uncounted),
  // and nothing else is.
  for (uint8_t i = uint8_t(kFirstTacton); i <= uint8_t(kLastTacton); ++i) {
    const TactonId id = TactonId(i);
    const bool alone = isCoreNavTacton(id) || mustStandAlone(id) || isAlarmFamily(id);
    CHECK(alone == (standAloneOf(id) != StandAlone::Count));
  }
  CHECK(standAloneOf(TactonId::SoundHeard) == StandAlone::SoundMarker);
  CHECK(standAloneOf(TactonId::AlertGlass) == StandAlone::Glass);
  CHECK(standAloneOf(TactonId::AlarmSmoke) == StandAlone::AlarmFamily);
  CHECK(standAloneOf(TactonId::FallWarning) == StandAlone::AlarmFamily);
  CHECK(standAloneOf(TactonId::KeyClick) == StandAlone::Count);
  CHECK(standAloneOf(TactonId::AlertDoorbell) == StandAlone::Count);  // a notice: speech says what
  // Reminder (8 Dec 2026): a notice like the doorbell, not a new pattern to learn; felt in quiet mode
  CHECK(isSpeechPairedNotice(TactonId::Reminder) && standAloneOf(TactonId::Reminder) == StandAlone::Count);
  CHECK(!mustBeDistinct(TactonId::Reminder, TactonId::AlertDoorbell));
  CHECK(classOf(TactonId::Reminder) == CueClass::Normal);
  for (uint8_t i = 0; i < kStandAloneTotal; ++i) CHECK(situationsOf(StandAlone(i)) != 0);
  // Ratchet: adding a stand-alone pattern is a decision (README + this line), never a side effect.
  CHECK(kStandAloneTotal == 10);
  // The research limit holds in every situation.
  const Situation all[] = {kNavigating, kScanAnswer, kOtherwise};
  const char* names[] = {"yol tarifi", "tarama cevabi", "diger"};
  for (uint8_t i = 0; i < 3; ++i) {
    const uint8_t n = standAloneCountIn(all[i]);
    std::printf("Konusmasiz taninan desen (%s): %u / %u\n", names[i], unsigned(n),
                unsigned(kMaxStandAlonePerSituation));
    CHECK(n <= kMaxStandAlonePerSituation);
  }
  CHECK(standAloneCountIn(kNavigating) == 8);   // 5 core + alarm family + glass + sound marker
  CHECK(standAloneCountIn(kScanAnswer) == 5);   // Stop + alarm family + glass + ScanNothing + direction
  CHECK(standAloneCountIn(kOtherwise) == 4);    // Stop + alarm family + glass + sound marker
  // The two code markers never share a situation: a code after the wearer's own scan is a direction,
  // otherwise a sound (and the markers differ in 3 of 4 pulses anyway: sound_code_test.cpp).
  CHECK((situationsOf(StandAlone::SoundMarker) & situationsOf(StandAlone::DirectionMarker)) == 0);
  // Safety cues can come at any moment.
  CHECK(situationsOf(StandAlone::AlarmFamily) == kEverySituation);
  CHECK(situationsOf(StandAlone::Glass) == kEverySituation);
  CHECK(situationsOf(StandAlone::Stopped) == kEverySituation);
  std::printf("Konusmasiz taninan desen (toplam): %u\n", unsigned(kStandAloneTotal));
}

int main() {
  testModel();
  testVocabulary();
  testStandAlone();
  testStandAloneCount();
  if (g_failures) {
    std::printf("%d hata\n", g_failures);
    return EXIT_FAILURE;
  }
  std::printf("tacton_perception_test: OK\n");
  return EXIT_SUCCESS;
}
