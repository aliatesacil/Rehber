#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>
#include "EspCamBoard.h"
#include "KeyChord.h"
#include "KeyLadder.h"
#include "NmeaTime.h"
#include "../haptics/TactonHaptic.h"
// PoC v82: the decisions of the post-assembly test firmware (firmware/esp32/RehberPocKasaTest). The sketch only
// measures; every threshold and every hint shown to the person who assembled the case lives here, Arduino-free, so
// tests/poc/assembly_check_test.cpp covers it on the host. The thresholds are starting values for a first build
// (none was measured on a finished case yet); the notes name the part to look at, as in the assembly guide's
// troubleshooting page (scripts/mechanical/guide_poc82/content.py, TROUBLE).
namespace rehber::poc::assembly {

// Ordered by severity: the summary is the worst verdict.
enum class Verdict : uint8_t { Pass = 0, Skip, Warn, Fail };

constexpr const char* verdictText(Verdict v) {
  return v == Verdict::Pass ? "GEÇTİ" : v == Verdict::Skip ? "ATLANDI" : v == Verdict::Warn ? "UYARI" : "KALDI";
}
constexpr Verdict worse(Verdict a, Verdict b) { return uint8_t(a) >= uint8_t(b) ? a : b; }

// note: a static hint for the person at the bench ("" when there is nothing to add). Never null.
struct Finding {
  Verdict verdict = Verdict::Skip;
  const char* note = "";
};

// ADS1115 count -> millivolts at the pin (PGA +/-4.096 V, 125 uV per count).
constexpr int32_t adsMilliVolts(int16_t raw) { return int32_t(raw) * espcam::adsMicroVoltsPerCount / 1000; }

// ---------------- power: Pil_SW through the 100 k / 100 k divider on ADS1115 AIN1 ----------------
constexpr uint16_t kSwitchOnMv = 2500;    // below: switch OFF (or USB only); the firmware calls it USB mode too
constexpr uint16_t kCellEmptyMv = 3300;   // a 1-cell LiPo this low is (nearly) empty
constexpr uint16_t kCellLowMv = 3450;     // the firmware's LOW_BATTERY level (README "Pil")
constexpr uint16_t kCellMaxMv = 4250;     // TP4056 stops at 4.2 V: more means a wrong divider or 5 V leaking in

constexpr bool switchOn(uint16_t cellMv) { return cellMv >= kSwitchOnMv; }

constexpr Finding cellCheck(uint16_t mv) {
  if (mv < kSwitchOnMv)
    return {Verdict::Warn,
            "Pil_SW yok: anahtar KAPALI (ya da AIN1 bölücüsü kopuk). Servo, ses, titreşim ve GPS pilden beslenir; "
            "onlar atlanır. Tam test için anahtarı AÇIN."};
  if (mv < kCellEmptyMv) return {Verdict::Fail, "Pil boş: anahtar KAPALI iken TP4056 USB-C ile şarj edin."};
  if (mv < kCellLowMv) return {Verdict::Warn, "Pil zayıf (< 3,45 V): servo ve Wi-Fi testinden önce şarj edin."};
  if (mv > kCellMaxMv)
    return {Verdict::Fail,
            "Pil_SW 4,25 V'tan yüksek: AIN1 bölücüsü 100 k / 100 k değil ya da USB 5 V Pil_SW'ye karışıyor. "
            "Anahtarı kapatıp ölçün."};
  return {Verdict::Pass, ""};
}

// ---------------- keys: one ADS1115 pin, 10 k pull-up, READ 10 k, STOP 1 k (KeyLadder.h) ----------------
constexpr uint16_t kIdleGoodAdc12 = 3700;   // ~2.98 V: the bare pull-up with no key
constexpr uint16_t kLadderMargin = 150;     // 12-bit counts kept away from KeyLadder's 1000 / 3000 thresholds

inline Finding keyIdle(int16_t raw) {
  const uint16_t a = espcam::adsToAdc12(raw);
  switch (KeyLadder::classify(a)) {
    case Key::Stop:
      return {Verdict::Fail,
              "Boşta STOP okunuyor: STOP basılı kalmış (başlık çapağı) ya da tuş hattı GND'ye değiyor."};
    case Key::Read:
      return {Verdict::Fail,
              "Boşta READ okunuyor: READ basılı kalmış ya da 10 k çekme direnci (3V3) eksik/yanlış."};
    case Key::None:
      break;
  }
  if (a < kIdleGoodAdc12)
    return {Verdict::Warn, "Boşta seviye düşük: 10 k çekme direncini ve tuş hattındaki kaçağı (lehim artığı) ölçün."};
  return {Verdict::Pass, ""};
}

// Collects one key press: which level the ladder held longest and its mean ADS count. Feed every ~5 ms.
class PressCapture {
 public:
  void reset() { *this = PressCapture{}; }
  void sample(int16_t raw, uint32_t nowMs) {
    if (done_) return;
    ladder_.sample(espcam::adsToAdc12(raw), nowMs);
    const Key st = ladder_.state();
    if (st == Key::None) {
      if (pressed_ && uint32_t(nowMs - startMs_) >= kMinPressMs) done_ = true;
      pressed_ = false;
      return;
    }
    if (!pressed_) {
      pressed_ = true;
      startMs_ = nowMs;
    }
    // only samples that agree with the debounced level: the edges of a bouncing contact stay out
    if (KeyLadder::classify(espcam::adsToAdc12(raw)) != st) return;
    Acc& acc = st == Key::Read ? read_ : stop_;
    acc.sum += raw;
    ++acc.n;
  }
  bool done() const { return done_; }
  Key key() const { return read_.n == 0 && stop_.n == 0 ? Key::None : read_.n >= stop_.n ? Key::Read : Key::Stop; }
  int16_t level() const {
    const Acc& a = key() == Key::Read ? read_ : stop_;
    return a.n ? int16_t(a.sum / int32_t(a.n)) : 0;
  }

 private:
  static constexpr uint32_t kMinPressMs = 60;
  struct Acc {
    int32_t sum = 0;
    uint32_t n = 0;
  };
  KeyLadder ladder_;
  Acc read_, stop_;
  bool pressed_ = false, done_ = false;
  uint32_t startMs_ = 0;
};

inline Finding judgePress(Key expected, Key got, int16_t raw) {
  if (got == Key::None) return {Verdict::Fail, "Basış algılanmadı: tuş, kablosu ya da direnci kopuk (WK / WD kanalı)."};
  if (expected == Key::Read && got == Key::Stop)
    return {Verdict::Fail,
            "READ, STOP seviyesinde okundu: READ'in 10 k direnci yerine 1 k takılmış ya da READ ile STOP hatları "
            "birbirine değiyor."};
  if (expected == Key::Stop && got == Key::Read)
    return {Verdict::Fail, "STOP, READ seviyesinde okundu: STOP'un direnci 1 k olmalı (10 k takılmış olabilir)."};
  const uint16_t a = espcam::adsToAdc12(raw);
  if (expected == Key::Read && (a < KeyLadder::stopBelow + kLadderMargin || a > KeyLadder::readBelow - kLadderMargin))
    return {Verdict::Warn, "READ seviyesi eşiğe yakın: 10 k / 10 k merdiven dirençlerini ölçün (beklenen ~1,65 V)."};
  if (expected == Key::Stop && a > KeyLadder::stopBelow - kLadderMargin)
    return {Verdict::Warn, "STOP seviyesi eşiğe yakın: 1 k direnci ölçün (beklenen ~0,30 V)."};
  return {Verdict::Pass, ""};
}

// READ added to a held STOP, through the firmware's own KeyChord (the SOS chord). Records the STOP-only level and
// the chord level so the step can be reported.
class ChordProbe {
 public:
  void reset() { *this = ChordProbe{}; }
  void sample(int16_t raw, uint32_t nowMs) {
    const KeyPair p = chord_.sample(raw, nowMs);
    if (p.stop && !p.read && raw > stopOnly_) stopOnly_ = raw;
    if (p.stop && p.read) {
      detected_ = true;
      if (both_ == 0 || raw < both_) both_ = raw;
    }
    if (!p.stop && !p.read && detected_) released_ = true;
  }
  bool detected() const { return detected_; }
  bool finished() const { return released_; }   // chord seen and both keys released
  int16_t stopOnly() const { return stopOnly_; }
  int16_t both() const { return both_; }
  // relative step of the chord in permille of the STOP-only level (KeyChord needs > 40)
  int32_t dropPermille() const {
    return stopOnly_ > 0 && both_ > 0 ? (int32_t(stopOnly_) - both_) * 1000 / stopOnly_ : 0;
  }

 private:
  KeyChord chord_;
  int16_t stopOnly_ = 0, both_ = 0;
  bool detected_ = false, released_ = false;
};

constexpr int32_t kChordComfortPermille = 55;   // KeyChord's threshold is 40; nominal 83 (10 k || 1 k vs 1 k)

inline Finding judgeChord(const ChordProbe& c) {
  if (!c.detected())
    return {Verdict::Fail,
            "READ + STOP birlikte algılanmadı: SOS akoru çalışmaz. İki tuş aynı hatta mı, READ'in 10 k'u yerinde mi?"};
  // READ pressed first: KeyChord saw the order, but the STOP-only level (and so the step) was never measured
  if (c.stopOnly() == 0) return {Verdict::Pass, "Akor görüldü; adımı ölçmek için önce STOP'u basılı tutup sonra READ'e basın."};
  if (c.dropPermille() < kChordComfortPermille)
    return {Verdict::Warn, "Akor adımı küçük (eşik %4): direnç toleransı sınırda, SOS bazen kaçabilir."};
  return {Verdict::Pass, ""};
}

// ---------------- IMU (MPU6050 flat on the floor, parts up: chip Z = case +Z; Config.h) ----------------
inline Finding imuRest(uint16_t meanMagMg, float meanGyroDps) {
  if (meanMagMg < 700 || meanMagMg > 1300)
    return {Verdict::Fail, "İvme büyüklüğü 1 g değil: MPU6050 arızalı ya da ölçek yanlış (yazılım ±8 g bekler)."};
  if (meanMagMg < 900 || meanMagMg > 1100)
    return {Verdict::Warn, "Kasa ölçüm sırasında hareket etti: masaya bırakıp testi yeniden başlatın."};
  if (!(meanGyroDps <= 25.0f))
    return {Verdict::Warn,
            "Jiroskop durgunken > 25 °/s: kasa sallanıyordu ya da çipin sıfır kayması yüksek (yazılım durgunken "
            "öğrenir)."};
  return {Verdict::Pass, ""};
}

// The case lies on the table lid up: gravity's reaction must come out of the chip's +Z.
inline Finding imuFlat(int16_t axMg, int16_t ayMg, int16_t azMg) {
  const float n = std::sqrt(float(axMg) * axMg + float(ayMg) * ayMg + float(azMg) * azMg);
  if (!(n > 100.0f)) return {Verdict::Fail, "İvme ölçülemedi."};
  const float z = float(azMg) / n;
  if (z >= 0.9f) return {Verdict::Pass, ""};
  if (z <= -0.9f)
    return {Verdict::Fail,
            "Kapak yukarıyken MPU6050'nin Z'si aşağı bakıyor: kart ters yapıştırılmış (parçalar yukarı olmalı) ya da "
            "kasa ters duruyor. Kart ters ise Config.h'deki kamera eksenleri bu kasaya uymaz."};
  return {Verdict::Warn, "Kasa masada kapak yukarı düz durmuyor (ya da MPU6050 eğik): düz koyup yeniden başlatın."};
}

// Elevation of a signed IMU axis above the horizontal (the firmware's sensors::axisElevationDeg).
inline float axisElevation(float ax, float ay, float az, uint8_t axis, int8_t sign) {
  const float n = std::sqrt(ax * ax + ay * ay + az * az);
  if (!(n > 1e-3f)) return 0.0f;
  float c = (axis == 0 ? ax : axis == 1 ? ay : az) * float(sign < 0 ? -1 : 1) / n;
  if (c > 1.0f) c = 1.0f;
  if (c < -1.0f) c = -1.0f;
  return std::asin(c) * 57.2957795f;
}

// "Hold the forearm level, then point the hand at the floor like a torch." Finds which signed chip axis went down
// (it must have started level) and compares it with Config.h's REHBER_IMU_TOF_AXIS / _SIGN.
class TiltProbe {
 public:
  static constexpr float kLevelDeg = 25.0f;   // an axis counts only if it started within +/-25 deg of level
  static constexpr float kDownDeg = -30.0f;
  static constexpr uint32_t kHoldMs = 300;

  void start(float ax, float ay, float az) {
    *this = TiltProbe{};
    for (uint8_t i = 0; i < 3; ++i) level_[i] = std::fabs(axisElevation(ax, ay, az, i, 1)) <= kLevelDeg;
    started_ = true;
  }
  // true once an axis has pointed down long enough
  bool update(float ax, float ay, float az, uint32_t nowMs) {
    if (!started_ || done_) return done_;
    int8_t bestAxis = -1, bestSign = 1;
    float best = kDownDeg;
    const int8_t signs[2] = {1, -1};
    for (uint8_t i = 0; i < 3; ++i) {
      if (!level_[i]) continue;
      for (int8_t s : signs) {
        const float e = axisElevation(ax, ay, az, i, s);
        if (e <= best) {
          best = e;
          bestAxis = int8_t(i);
          bestSign = s;
        }
      }
    }
    if (bestAxis < 0 || bestAxis != candAxis_ || bestSign != candSign_) {
      candAxis_ = bestAxis;
      candSign_ = bestSign;
      sinceMs_ = nowMs;
      return false;
    }
    if (uint32_t(nowMs - sinceMs_) >= kHoldMs) {
      done_ = true;
      axis_ = uint8_t(bestAxis);
      sign_ = bestSign;
    }
    return done_;
  }
  bool done() const { return done_; }
  uint8_t axis() const { return axis_; }   // valid when done()
  int8_t sign() const { return sign_; }

 private:
  bool level_[3] = {false, false, false};
  bool started_ = false, done_ = false;
  int8_t candAxis_ = -1, candSign_ = 1;
  uint32_t sinceMs_ = 0;
  uint8_t axis_ = 0;
  int8_t sign_ = 1;
};

inline Finding judgeTilt(const TiltProbe& t, uint8_t cfgAxis, int8_t cfgSign) {
  if (!t.done()) return {Verdict::Skip, "Eğim görülmedi (kasa eğilmedi ya da başlangıçta düz değildi)."};
  if (t.axis() == cfgAxis && (t.sign() < 0) == (cfgSign < 0)) return {Verdict::Pass, ""};
  // the parts work; the build setting does not match this case
  return {Verdict::Warn,
          "Ele doğru eksen Config.h'dekinden farklı: REHBER_IMU_TOF_AXIS / REHBER_IMU_TOF_SIGN'ı ayrıntıdaki "
          "değerlerle düzeltin (engel uyarısı ve cam taraması bu eksene güvenir)."};
}

// ---------------- I2C ----------------
enum class Need : uint8_t { Required, Expected, Optional };
struct I2cExpect {
  uint8_t addr;
  const char* name;
  Need need;
  const char* missing;   // note when it does not answer
};
// v82 bus (EspCamBoard.h): the firmware needs ADS1115 and MPU6050; MAX30102 is fitted but only probed;
// VL53L1X is an optional add-on.
constexpr I2cExpect kBus[] = {
    {0x48, "ADS1115", Need::Required,
     "ADS1115 yanıt vermiyor: tuşlar ve pil ölçümü çalışmaz. 3V3, GND, SDA (GPIO14), SCL (GPIO15) ve ADDR→GND."},
    {0x68, "MPU6050", Need::Required,
     "MPU6050 yanıt vermiyor: düşme algısı ve cam taraması çalışmaz. 3V3, GND, SDA, SCL ve AD0→GND."},
    {0x57, "MAX30102", Need::Expected,
     "MAX30102 yanıt vermiyor (yazılım henüz kullanmıyor): kablolar ya da 1,8 V çekme dirençleri (v74 notu)."},
    {0x29, "VL53L1X", Need::Optional, "VL53L1X takılı değil (isteğe bağlı engel sensörü)."},
};

inline bool expectedAddr(uint8_t a) {
  for (const I2cExpect& e : kBus)
    if (e.addr == a) return true;
  return false;
}

// present[128]: which 7-bit addresses acknowledged.
inline Finding judgeDevice(const I2cExpect& e, const bool* present) {
  if (present[e.addr]) return {Verdict::Pass, ""};
  if (e.addr == 0x48 && (present[0x49] || present[0x4A] || present[0x4B]))
    return {Verdict::Fail, "ADS1115 0x48'de değil (0x49–0x4B): ADDR ucu GND'ye bağlanmalı."};
  if (e.addr == 0x68 && present[0x69])
    return {Verdict::Fail, "MPU6050 0x69'da: AD0 ucu GND'ye bağlanmalı (yazılım 0x68 bekler)."};
  return {e.need == Need::Required ? Verdict::Fail : e.need == Need::Expected ? Verdict::Warn : Verdict::Skip,
          e.missing};
}

// Bus health before any device: lines idle high (pull-ups on the modules), and not every address answering.
inline Finding judgeBus(bool sdaHigh, bool sclHigh, const bool* present) {
  if (!sdaHigh || !sclHigh)
    return {Verdict::Fail,
            "SDA/SCL boşta düşük: hat GND'ye değiyor ya da modüllerin 3V3'ü yok (çekme dirençleri modüllerin üstünde)."};
  unsigned acked = 0, unknown = 0;
  for (unsigned a = 0x08; a < 0x78; ++a)
    if (present[a]) {
      ++acked;
      if (!expectedAddr(uint8_t(a)) && a != 0x49 && a != 0x4A && a != 0x4B && a != 0x69) ++unknown;
    }
  if (acked > 16) return {Verdict::Fail, "Neredeyse her adres yanıt veriyor: SDA ile SCL kısa devre olabilir."};
  if (unknown) return {Verdict::Warn, "Beklenmeyen I²C adresi var (ayrıntıya bakın): yanlış modül ya da adres ucu."};
  return {Verdict::Pass, ""};
}

// MAX30102 PART_ID (register 0xFF) is 0x15; a clone that answers with something else is reported.
constexpr Finding judgeMaxPartId(bool read, uint8_t id) {
  return !read     ? Finding{Verdict::Warn, "MAX30102 PART_ID okunamadı."}
         : id == 0x15 ? Finding{Verdict::Pass, ""}
                      : Finding{Verdict::Warn, "MAX30102 PART_ID 0x15 değil: farklı ya da klon sensör."};
}

// ---------------- VL53L1X ----------------
// readings: how many ranges arrived in the window, valid: how many had ULD status 0 (sensors/ObstacleRanger.h).
constexpr Finding judgeTof(bool present, bool started, uint8_t readings, uint8_t valid) {
  return !present  ? Finding{Verdict::Skip, "VL53L1X takılı değil (isteğe bağlı)."}
         : !started ? Finding{Verdict::Fail, "VL53L1X yanıt veriyor ama başlatılamadı (model kimliği 0xEACC değil mi?)."}
         : readings == 0 ? Finding{Verdict::Fail, "VL53L1X ölçüm vermiyor."}
         : valid == 0 ? Finding{Verdict::Warn,
                                "Geçerli mesafe yok: sensörün önü kapalı ya da 4 m içinde hedef yok. Elinizi 20 cm "
                                "önüne tutup yeniden deneyin."}
                      : Finding{Verdict::Pass, ""};
}

// ---------------- camera ----------------
constexpr uint16_t kOv2640Pid = 0x26;

// JPEG start (FF D8) at the front and end (FF D9) in the last bytes (the driver may pad a few zeros).
inline bool jpegFramed(const uint8_t* b, size_t n) {
  if (!b || n < 64 || b[0] != 0xFF || b[1] != 0xD8) return false;
  const size_t from = n > 32 ? n - 32 : 2;
  for (size_t i = n - 1; i > from; --i)
    if (b[i - 1] == 0xFF && b[i] == 0xD9) return true;
  return false;
}

struct CameraProbe {
  bool psram = false;
  bool init = false;
  uint16_t pid = 0;
  uint8_t frames = 0;   // grabbed
  uint8_t good = 0;     // complete JPEGs
  uint32_t lastLen = 0;
  int luma = -1;        // mean brightness 0..255 of the last good frame, -1 = not decoded
};

constexpr uint32_t kMinJpegBytes = 4000;

inline Finding judgeCamera(const CameraProbe& c) {
  if (!c.psram) return {Verdict::Fail, "PSRAM bulunamadı: kamera çalışmaz (ESP32-CAM kartı arızalı ya da PSRAM'siz)."};
  if (!c.init)
    return {Verdict::Fail,
            "Kamera açılmadı: enerjiyi kesin; FFC'nin yüzünü, pin 1 kenarını ve 4524 + kart soketindeki kilitleri "
            "kontrol edin."};
  if (c.good == 0)
    return {Verdict::Fail, "Kare alınamadı: FFC'deki veri hatları (D0–D7, PCLK) temas etmiyor ya da katlar kırık."};
  if (c.good < c.frames) return {Verdict::Warn, "Bazı kareler bozuk: FFC temasını ve katlarını kontrol edin."};
  if (c.pid != kOv2640Pid) return {Verdict::Warn, "Sensör OV2640 değil: görüş açısı varsayımları (Config.h) uymaz."};
  if (c.lastLen < kMinJpegBytes) return {Verdict::Warn, "JPEG çok küçük: lens kapalı ya da görüntü boş olabilir."};
  if (c.luma < 0) return {Verdict::Warn, "JPEG çözülemedi (parlaklık ölçülemedi)."};
  if (c.luma < 12) return {Verdict::Warn, "Görüntü çok karanlık: lens kapalı, tambur ters ya da ortam karanlık."};
  if (c.luma > 245) return {Verdict::Warn, "Görüntü aşırı parlak: lense doğrudan ışık geliyor olabilir."};
  return {Verdict::Pass, ""};
}

// ---------------- GPS (GY-NEO6MV2 TX -> GPIO13, 9600 baud, VCC from Pil_SW) ----------------
class NmeaCounter {
 public:
  void feed(char ch) {
    ++bytes_;
    if (ch == '$') {
      len_ = 0;
      inLine_ = true;
    }
    if (!inLine_) return;
    if (ch == '\r' || ch == '\n') {
      if (len_ > 0) finish();
      inLine_ = false;
      len_ = 0;
      return;
    }
    if (len_ >= sizeof(line_)) {   // longer than NMEA's 82 characters: noise or a wrong baud rate
      inLine_ = false;
      len_ = 0;
      ++lines_;
      return;
    }
    line_[len_++] = ch;
  }
  uint32_t bytes() const { return bytes_; }
  uint32_t lines() const { return lines_; }
  uint32_t valid() const { return valid_; }
  bool fix() const { return fix_; }
  const NmeaUtc& lastFix() const { return utc_; }

 private:
  void finish() {
    ++lines_;
    size_t star = 0;
    uint8_t sum = 0;
    for (size_t i = 1; i < len_; ++i) {
      if (line_[i] == '*') {
        star = i;
        break;
      }
      sum = uint8_t(sum ^ uint8_t(line_[i]));
    }
    if (star == 0 || star + 3 > len_) return;
    const int hi = nmea_detail::hex(line_[star + 1]), lo = nmea_detail::hex(line_[star + 2]);
    if (hi < 0 || lo < 0 || uint8_t(hi * 16 + lo) != sum) return;
    ++valid_;
    NmeaUtc u;
    if (parseRmc(line_, len_, u) && u.posValid) {
      fix_ = true;
      utc_ = u;
    }
  }
  char line_[100] = {};
  size_t len_ = 0;
  bool inLine_ = false, fix_ = false;
  uint32_t bytes_ = 0, lines_ = 0, valid_ = 0;
  NmeaUtc utc_{};
};

inline Finding judgeGps(const NmeaCounter& n, bool powered) {
  if (!powered) return {Verdict::Skip, "Pil_SW kapalı: GPS pilden beslenir. Anahtarı açıp yeniden deneyin."};
  if (n.bytes() == 0)
    return {Verdict::Fail,
            "GPS'ten veri gelmiyor: GPIO13 (yeşil) GPS'in TX ucunda mı, GPS'in VCC'si Pil_SW'de mi, GND ortak mı?"};
  if (n.valid() == 0)
    return {Verdict::Fail, "Veri var ama geçerli NMEA yok: hız 9600 değil, hat gürültülü ya da kablo gevşek."};
  return {Verdict::Pass, n.fix() ? "" : "Konum henüz yok: açık havada ilk konum 1–2 dk sürer (veri hattı sağlam)."};
}

// ---------------- supply sag while the servo moves (Pil_SW min vs before) ----------------
constexpr Finding judgeSag(uint16_t restMv, uint16_t minMv) {
  return !switchOn(restMv) ? Finding{Verdict::Skip, "Pil_SW kapalı."}
         : minMv + 600 < restMv || minMv < 3200
             ? Finding{Verdict::Fail,
                       "Servo dönerken Pil_SW çok düştü: pil zayıf ya da güç kabloları ince/uzun. Wi-Fi ile "
                       "birlikte reset atabilir."}
         : minMv + 300 < restMv ? Finding{Verdict::Warn, "Servo dönerken Pil_SW 0,3 V'tan çok düştü: pili şarj edin."}
                                : Finding{Verdict::Pass, ""};
}

// ---------------- questions answered with the keys (READ = yes, STOP = no) ----------------
enum class Answer : uint8_t { None, Yes, No, Skip };

constexpr Finding judgeAnswer(Answer a, const char* noNote) {
  return a == Answer::Yes  ? Finding{Verdict::Pass, ""}
         : a == Answer::No ? Finding{Verdict::Fail, noNote}
         : a == Answer::Skip ? Finding{Verdict::Skip, "Atlandı."}
                             : Finding{Verdict::Skip, "Cevap gelmedi (20 s)."};
}

// Servo direction (Config.h REHBER_POC_DRUM_SIGN): +glassDrumDeg must tilt the lens toward the hand (the front wall by
// the READ/STOP keys; the Micro-USB hole is in the back wall, toward the elbow). "No" means the sign is the wrong one.
constexpr int8_t drumSignAfter(Answer towardHand, int8_t configured) {
  return towardHand == Answer::No ? int8_t(configured < 0 ? 1 : -1) : configured;
}
constexpr Finding judgeDrumDir(Answer towardHand) {
  return towardHand == Answer::Yes ? Finding{Verdict::Pass, ""}
         : towardHand == Answer::No
             ? Finding{Verdict::Warn,
                       "Servo öbür yöne dönüyor: Config.h'de REHBER_POC_DRUM_SIGN'ı ayrıntıdaki değere çevirin "
                       "(cam taramasının kamera duruşu buna güvenir)."}
             : judgeAnswer(towardHand, "");
}

// ---------------- PSRAM and Wi-Fi ----------------
constexpr uint32_t kPsramMinBytes = 3u * 1024u * 1024u;   // AI-Thinker: 4 MB (~4.0 MB reported); the camera needs it

constexpr Finding judgePsram(uint32_t bytes) {
  return bytes >= kPsramMinBytes ? Finding{Verdict::Pass, ""}
         : bytes == 0 ? Finding{Verdict::Fail, "PSRAM yok: kamera, okuma ve cam taraması çalışmaz (kart PSRAM'siz ya da arızalı)."}
                      : Finding{Verdict::Fail, "PSRAM 3 MB'tan küçük: kart AI-Thinker ESP32-CAM değil."};
}

constexpr int kRssiWeakDbm = -80;

// ap: the test's own access point started. staWanted: ConfigPrivate.h names a network; staUp: joined it.
constexpr Finding judgeWifi(bool ap, bool staWanted, bool staUp, int rssiDbm) {
  return !ap ? Finding{Verdict::Fail, "Wi-Fi erişim noktası açılamadı: radyo ya da besleme sorunu."}
         : staWanted && !staUp
             ? Finding{Verdict::Warn,
                       "ConfigPrivate.h'deki ağa bağlanılamadı: SSID/parola, menzil ya da anten (ESP32-CAM'in "
                       "anten seçme köprüsü)."}
         : staUp && rssiDbm < kRssiWeakDbm
             ? Finding{Verdict::Warn, "Sinyal zayıf (< -80 dBm): kasanın içinde anten metal/pil yanında mı?"}
             : Finding{Verdict::Pass, staWanted ? "" : "Kayıtlı ağ yok (ConfigPrivate.h); yalnız test erişim noktası denendi."};
}

// ---------------- previous reset ----------------
enum class Boot : uint8_t { PowerOn, Software, Brownout, Crash, Other };

constexpr Finding judgeBoot(Boot b) {
  return b == Boot::Brownout
             ? Finding{Verdict::Fail,
                       "Önceki çalışma besleme çökmesiyle (brownout) bitti: ayrıntıdaki aşamada akım tepesi 3V3'ü "
                       "düşürüyor. Pil, MOSFET düşümü ve 470 µF'ları kontrol edin."}
         : b == Boot::Crash ? Finding{Verdict::Fail, "Önceki çalışma çöktü (panik / bekçi): seri günlüğü saklayın."}
                            : Finding{Verdict::Pass, ""};
}

// ---------------- Experiment E (DENEY_PROTOKOLLERI.md, section E) ----------------
// The key that plays each core pattern on the bench: serial command and page button. Same order as DESENLER in
// scripts/tubitak/deney_e_liste.py, whose form prints these numbers (tests/tubitak/test_deney_e_liste.py).
constexpr haptics::TactonId coreTacton(char c) {
  return c == '1'   ? haptics::TactonId::Left
         : c == '2' ? haptics::TactonId::Right
         : c == '3' ? haptics::TactonId::Stopped
         : c == '4' ? haptics::TactonId::Arrived
         : c == '5' ? haptics::TactonId::OffRoute
                    : haptics::TactonId::None;
}

// ---------------- summary ----------------
template <size_t N>
constexpr Verdict overall(const Verdict (&v)[N]) {
  Verdict w = Verdict::Pass;
  for (Verdict x : v) w = worse(w, x);
  return w;
}

}  // namespace rehber::poc::assembly
