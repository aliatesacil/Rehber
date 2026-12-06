// Tek motorlu bileklikte tactonların birbirine karışmadığını denetler.
// Derleme (tek satır): g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I.
//   tests/media/tacton_perception_test.cpp -o /tmp/tacton_perception_test && /tmp/tacton_perception_test
#include <cstdio>
#include <cstdlib>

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

int main() {
  testModel();
  testVocabulary();
  if (g_failures) {
    std::printf("%d hata\n", g_failures);
    return EXIT_FAILURE;
  }
  std::printf("tacton_perception_test: OK\n");
  return EXIT_SUCCESS;
}
