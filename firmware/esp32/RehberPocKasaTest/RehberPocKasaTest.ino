// REHBER PoC kasa testi: v82 kasası birleştirildikten sonra her parçayı tek tek dener.
// Ayrı bir sketch: RehberPoc'a dokunmaz, NVS'teki ayarlara yazmaz. Test bitince RehberPoc yeniden yüklenir.
// Kararlar ve eşikler firmware/poc/AssemblyCheck.h içinde (host testi: tests/poc/assembly_check_test.cpp);
// bu dosya yalnız ölçer, sorar ve gösterir. Pinler RehberPoc ile aynı (firmware/poc/EspCamBoard.h):
//   GPIO14/15 I2C (ADS1115 0x48, MPU6050 0x68, MAX30102 0x57, VL53L1X 0x29 isteğe bağlı)
//   GPIO4 SG90 tambur   GPIO12 ERM (BC337)   GPIO2 PWM ses -> PAM8403   GPIO13 GPS (UART2, 9600)
// Akış:
//   1. Kendiliğinden (≈10 s): önceki reset nedeni, PSRAM, I2C hattı ve adresleri, pil, tuş hattı, MPU6050,
//      MAX30102, VL53L1X, kamera, GPS, Wi-Fi erişim noktası.
//   2. Sorularla: READ, STOP, READ + STOP (SOS akoru), hoparlör, titreşim, tambur ±45° (beslemedeki düşüşle),
//      tambur yönü, kol ekseni. Cevaplar tuşlarla (READ = evet, STOP = hayır), seri porttan ya da web sayfasından.
//   3. Özet; web sayfası açık kalır: kamera karesi, tambur düğmeleri, yük testi (Wi-Fi + kamera + servo).
// Ayrıntı ve sonuçların anlamı: README.md.
#include <Arduino.h>
#include <WebServer.h>
#include <WiFi.h>
#include <driver/ledc.h>
#include <esp_attr.h>
#include <esp_camera.h>
#include <esp_heap_caps.h>
#include <esp_system.h>
#include <jpeg_decoder.h>   // esp_jpeg, a dependency of esp32-camera inside the core
#include <math.h>
#include <stdarg.h>
#include "../RehberPoc/Config.h"
#include "../../poc/AssemblyCheck.h"
#include "../../poc/PocRuntime.h"   // ermDutyPermille: the firmware's own ERM duty cap
#include "../../poc/ServoDrum.h"
#include "../../sensors/ObstacleRanger.h"
#include "../RehberPoc/PocBus.h"
#include "../RehberPoc/Vl53l1x.h"
#include "KasaPage.h"

#if REHBER_POC_VOICE
#error "RehberPocKasaTest yalniz v82 (mikrofonsuz) kasasi icindir: REHBER_POC_VOICE=0 ile derleyin."
#endif

// The test's own access point. WPA2 needs >= 8 characters; not a secret (a bench network for the test page).
#ifndef KASA_AP_PASS
#define KASA_AP_PASS "rehberkasa"
#endif

namespace board = rehber::poc::espcam;
namespace chk = rehber::poc::assembly;
using chk::Answer;
using chk::Finding;
using chk::Verdict;
using rehber::poc::Key;

// LEDC exactly as RehberPoc.ino: channels 0..2 (high-speed group); the camera XCLK takes channel 7 / timer 3.
constexpr uint8_t CH_SERVO = 0, CH_ERM = 1, CH_AUDIO = 2;
constexpr uint8_t SERVO_BITS = 16, ERM_BITS = 10;
constexpr uint32_t ERM_HZ = 20000;
constexpr uint16_t AUDIO_IDLE = 1u << (board::AUDIO_BITS - 1);
constexpr uint32_t ANSWER_MS = 20000, PRESS_MS = 20000, CHORD_MS = 25000, TILT_MS = 20000, STRESS_MS = 20000;
constexpr uint32_t STA_WAIT_MS = 12000;

// ---------------- results ----------------
enum Row : uint8_t {
  R_BOOT, R_PSRAM, R_BUS, R_ADS, R_MPU, R_MAX, R_TOF, R_CELL, R_KEYIDLE, R_IMUREST, R_IMUFLAT, R_CAM, R_GPS, R_WIFI,
  R_KREAD, R_KSTOP, R_CHORD, R_SOUND, R_ERM, R_DRUM, R_SAG, R_DRUMDIR, R_TILT, R_STRESS, R_COUNT
};
// Test stage, kept in RTC memory so a brownout or panic reset can say where it happened.
enum Stage : uint8_t { ST_NONE, ST_SETUP, ST_CAMERA, ST_WIFI, ST_SOUND, ST_ERM, ST_SERVO, ST_STRESS, ST_IDLE, ST_COUNT };
// The questions, in order (declared before any function: the .ino preprocessor puts its prototypes there).
enum class Step : uint8_t { KeyRead, KeyStop, Chord, Sound, Erm, Drum, DrumDir, Tilt, Done };
struct Result {
  const char* id;
  const char* title;
  bool set;
  Verdict v;
  const char* note;
  char detail[120];
};
Result res[R_COUNT] = {
    {"onceki_reset", "Önceki açılış", false, Verdict::Skip, "", ""},
    {"psram", "PSRAM", false, Verdict::Skip, "", ""},
    {"i2c", "I²C hattı", false, Verdict::Skip, "", ""},
    {"ads1115", "ADS1115 (tuş + pil)", false, Verdict::Skip, "", ""},
    {"mpu6050", "MPU6050", false, Verdict::Skip, "", ""},
    {"max30102", "MAX30102 (nabız)", false, Verdict::Skip, "", ""},
    {"vl53l1x", "VL53L1X (engel)", false, Verdict::Skip, "", ""},
    {"pil", "Pil (Pil_SW)", false, Verdict::Skip, "", ""},
    {"tus_bosta", "Tuş hattı boşta", false, Verdict::Skip, "", ""},
    {"imu_durgun", "İvmeölçer durgun", false, Verdict::Skip, "", ""},
    {"imu_yon", "MPU6050 yönü (kapak yukarı)", false, Verdict::Skip, "", ""},
    {"kamera", "Kamera", false, Verdict::Skip, "", ""},
    {"gps", "GPS", false, Verdict::Skip, "", ""},
    {"wifi", "Wi-Fi", false, Verdict::Skip, "", ""},
    {"read", "READ tuşu", false, Verdict::Skip, "", ""},
    {"stop", "STOP tuşu", false, Verdict::Skip, "", ""},
    {"akor", "READ + STOP (SOS akoru)", false, Verdict::Skip, "", ""},
    {"ses", "Hoparlör", false, Verdict::Skip, "", ""},
    {"titresim", "Titreşim motoru", false, Verdict::Skip, "", ""},
    {"tambur", "Tambur −45°…+45°", false, Verdict::Skip, "", ""},
    {"besleme", "Servo dönerken Pil_SW", false, Verdict::Skip, "", ""},
    {"tambur_yon", "Tambur yönü", false, Verdict::Skip, "", ""},
    {"egim", "Kol ekseni (eğim)", false, Verdict::Skip, "", ""},
    {"yuk", "Yük testi (Wi-Fi + kamera + servo)", false, Verdict::Skip, "", ""},
};

__attribute__((format(printf, 3, 4))) void setRow(Row r, Finding f, const char* fmt, ...) {
  Result& x = res[r];
  x.set = true;
  x.v = f.verdict;
  x.note = f.note ? f.note : "";
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(x.detail, sizeof x.detail, fmt, ap);
  va_end(ap);
  // one machine-readable line per result: KASA|id|verdict|title|detail|note
  Serial.printf("KASA|%s|%s|%s|%s|%s\n", x.id, chk::verdictText(x.v), x.title, x.detail, x.note);
}

Verdict overallVerdict() {
  Verdict w = Verdict::Pass;
  for (const Result& x : res)
    if (x.set) w = chk::worse(w, x.v);
  return w;
}

// ---------------- stage marker: survives a brownout / panic reset in RTC memory ----------------
const char* const kStageName[ST_COUNT] = {"bilinmiyor", "açılış ölçümleri", "kamera", "Wi-Fi",     "hoparlör",
                                          "titreşim",   "servo taraması",   "yük testi", "bekleme"};
RTC_NOINIT_ATTR uint32_t rtcStage;
RTC_NOINIT_ATTR uint32_t rtcCheck;
constexpr uint32_t kRtcMagic = 0x4B415341u;   // "KASA"
void stage(Stage s) {
  rtcStage = s;
  rtcCheck = kRtcMagic ^ s;
}
Stage storedStage() { return rtcCheck == (kRtcMagic ^ rtcStage) && rtcStage < ST_COUNT ? Stage(rtcStage) : ST_NONE; }

// ---------------- hardware ----------------
poc_hw::Ads1115 ads;
poc_hw::Mpu6050 imu;
Vl53l1x tof;
WebServer server(80);
HardwareSerial& gpsPort = Serial2;

rehber::poc::ServoDrum drum([] {
  rehber::poc::ServoMap m;
  m.sign = REHBER_POC_DRUM_SIGN < 0 ? int8_t(-1) : int8_t(1);
  return m;
}());

bool busOk = false, adsOk = false, mpuOk = false, camOk = false, pilOn = true, apOk = false, staWanted = false;
bool staDone = false, gpsStarted = false;
uint16_t cellMv = 0, cellMinMv = 0xFFFF;
int16_t keyRaw = 26400;   // ladder at 3.3 V: no key
bool keyFresh = false;
uint32_t cellPeriodMs = 1000, staStartMs = 0;
char apName[24] = "";
chk::NmeaCounter gps;

void servoWriteUs(uint16_t us) {
  // 50 Hz period = 20000 us; 0 = no pulse (an idle servo neither buzzes nor holds current)
  ledcWriteChannel(CH_SERVO, us ? uint32_t(us) * ((1u << SERVO_BITS) - 1u) / 20000u : 0u);
}

void ermDrive(uint16_t drivePermille) {
  const uint16_t mv = cellMv >= 3000 ? cellMv : 4200;   // unknown: assume a full cell (lowest duty cap)
  ledcWriteChannel(CH_ERM, uint32_t(rehber::poc::ermDutyPermille(drivePermille, mv)) * ((1u << ERM_BITS) - 1u) / 1000u);
}
void buzz(uint16_t ms) {
  ermDrive(1000);
  delay(ms);
  ermDrive(0);
}

// The five core patterns of Experiment E through the product's own player and level map (worn, at rest: no walking
// boost, factory threshold). Blocking on purpose (<= 0.7 s): the web server must not stretch a 70 ms pulse.
struct ErmOutput final : rehber::haptics::TactonOutput {
  bool setDrive(uint16_t permille) override {
    ermDrive(permille);
    return true;
  }
} ermOutput;
rehber::haptics::AdaptiveTactonOutput tactonOutput(ermOutput);
rehber::haptics::TactonPlayer tactons(tactonOutput);
bool playCore(rehber::haptics::TactonId id) {
  tactons.begin(millis());
  if (!rehber::haptics::playAdaptive(tactons, tactonOutput, id, millis())) return false;
  while (tactons.busy()) {
    delay(1);
    tactons.poll(millis());
  }
  return tactons.state() == rehber::haptics::TactonState::Idle;
}

// Sine tones through the firmware's own audio path: 78 kHz PWM carrier on GPIO2, a 16 kHz timer moves one sample
// into the duty (PocAudio.cpp), RC filter, divider, PAM8403. Medium volume (Q8 gain 160) as the firmware's default.
hw_timer_t* audioTimer = nullptr;
uint16_t sineDuty[64];
volatile uint32_t tonePhase = 0, toneStep = 0, toneLeft = 0;
volatile uint16_t lastDuty = AUDIO_IDLE;
void onAudioTick() {
  uint16_t d = AUDIO_IDLE;
  if (toneLeft) {
    toneLeft = toneLeft - 1u;
    tonePhase = tonePhase + toneStep;
    d = sineDuty[tonePhase >> 26];
  }
  if (d == lastDuty) return;
  lastDuty = d;
  ledc_set_duty(LEDC_HIGH_SPEED_MODE, ledc_channel_t(CH_AUDIO), d);
  ledc_update_duty(LEDC_HIGH_SPEED_MODE, ledc_channel_t(CH_AUDIO));
}
bool audioBegin() {
  for (int i = 0; i < 64; ++i) sineDuty[i] = board::audioDuty(int16_t(lroundf(16000.0f * sinf(i * 6.2831853f / 64))), 160);
  if (!ledcAttachChannel(board::AUDIO, 80000000u >> board::AUDIO_BITS, board::AUDIO_BITS, CH_AUDIO)) return false;
  ledcWriteChannel(CH_AUDIO, AUDIO_IDLE);
  audioTimer = timerBegin(16000000u);   // 16 MHz tick, alarm every 1000 ticks = 16 kHz
  if (!audioTimer) return false;
  timerAttachInterrupt(audioTimer, &onAudioTick);
  timerAlarm(audioTimer, 1000, true, 0);
  return true;
}
void beep(uint16_t hz, uint16_t ms) {
  toneLeft = 0;
  toneStep = uint32_t((uint64_t(hz) << 32) / 16000u);
  toneLeft = uint32_t(ms) * 16u;
  delay(ms + 15);
}
void cue() {
  if (pilOn) beep(880, 70);
}

// ---------------- ADS1115: keys (AIN0) and Pil_SW (AIN1), one single-shot conversion at a time ----------------
bool adsRead(uint8_t ch, int16_t& v) {
  if (!ads.start(ch)) return false;
  for (int i = 0; i < 10; ++i) {
    delay(2);
    if (ads.result(v)) return true;
  }
  return false;
}
bool adsAverage(uint8_t ch, int16_t& v) {
  int32_t sum = 0;
  for (int i = 0; i < 4; ++i) {
    int16_t x = 0;
    if (!adsRead(ch, x)) return false;
    sum += x;
  }
  v = int16_t(sum / 4);
  return true;
}
bool adsPending = false;
uint32_t adsStartMs = 0, lastCellMs = 0;
void pollAds(uint32_t now) {
  keyFresh = false;
  if (!adsOk) return;
  if (adsPending && now - adsStartMs >= 2) {
    int16_t v = 0;
    if (ads.result(v)) {
      if (ads.channel() == board::ADS_KEYS) {
        keyRaw = v;
        keyFresh = true;
      } else {
        cellMv = board::cellMilliVolts(v);
        if (cellMv < cellMinMv) cellMinMv = cellMv;
      }
      adsPending = false;
    } else if (now - adsStartMs > 20) {
      adsPending = false;
    }
  }
  if (!adsPending) {
    const bool cell = now - lastCellMs >= cellPeriodMs;
    if (cell) lastCellMs = now;
    adsPending = ads.start(cell ? board::ADS_CELL : board::ADS_KEYS);
    adsStartMs = now;
  }
}

// ---------------- servo drum: a queue of targets, each reached on the firmware's trajectory ----------------
const float kSweep[] = {-45, 45, -45, 45, 0};
const float kSweepLoop[] = {-45, 45};
const float kHome[] = {0};
const float kLeft[] = {-45};
const float kRight[] = {45};
const float kGlass[] = {float(REHBER_POC_GLASS_DRUM_DEG)};
const float* seq = nullptr;
uint8_t seqN = 0, seqI = 0;
bool seqLoop = false, seqFirst = false;
uint32_t seqDwellMs = 0, lastServoMs = 0;
void startSeq(const float* s, uint8_t n, bool loop = false) {
  seq = s;
  seqN = n;
  seqI = 0;
  seqLoop = loop;
  seqFirst = true;
  seqDwellMs = 0;
}
bool seqBusy() { return seq != nullptr || drum.motion().moving(); }
void servoTick(uint32_t now) {
  if (now - lastServoMs < 20) return;
  lastServoMs = now;
  servoWriteUs(drum.frame(micros()));
  if (!seq || drum.motion().moving()) return;
  if (!seqFirst) {   // 250 ms at each end, so the eye (and the camera cable) can follow
    if (!seqDwellMs) {
      seqDwellMs = now;
      return;
    }
    if (now - seqDwellMs < 250) return;
  }
  seqFirst = false;
  seqDwellMs = 0;
  if (seqI >= seqN) {
    if (!seqLoop) {
      seq = nullptr;
      return;
    }
    seqI = 0;
  }
  drum.moveTo(seq[seqI++], micros());
}

// ---------------- camera (RehberPoc's PocCamera configuration) ----------------
bool initCamera() {
  camera_config_t c{};
  c.ledc_channel = LEDC_CHANNEL_7;
  c.ledc_timer = LEDC_TIMER_3;
  c.pin_pwdn = 32;
  c.pin_reset = -1;
  c.pin_xclk = 0;
  c.pin_sccb_sda = 26;
  c.pin_sccb_scl = 27;
  c.pin_d7 = 35;
  c.pin_d6 = 34;
  c.pin_d5 = 39;
  c.pin_d4 = 36;
  c.pin_d3 = 21;
  c.pin_d2 = 19;
  c.pin_d1 = 18;
  c.pin_d0 = 5;
  c.pin_vsync = 25;
  c.pin_href = 23;
  c.pin_pclk = 22;
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG;
  c.frame_size = FRAMESIZE_UXGA;   // the size the firmware reads at
  c.jpeg_quality = 12;
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;
  const bool ok = psramFound() && esp_camera_init(&c) == ESP_OK;
  if (ok) {
    sensor_t* s = esp_camera_sensor_get();
    if (s && s->id.PID == OV3660_PID) s->set_hmirror(s, REHBER_CAM_OV3660_HMIRROR);
  }
  return ok;
}

uint8_t* lumaBuf = nullptr;
constexpr size_t kLumaCap = 201u * 151u * 3u;   // UXGA at 1/8
// Mean brightness of a JPEG decoded at 1/8 scale; (R + 2G + B) / 4 does not depend on R/B order (PocCamera.cpp).
int meanLuma(const camera_fb_t* fb) {
  if (size_t(fb->width / 8 + 1) * size_t(fb->height / 8 + 1) * 3u > kLumaCap) return -1;
  if (!lumaBuf) lumaBuf = static_cast<uint8_t*>(heap_caps_malloc(kLumaCap, MALLOC_CAP_SPIRAM));
  if (!lumaBuf) return -1;
  esp_jpeg_image_cfg_t cfg{};
  cfg.indata = fb->buf;
  cfg.indata_size = fb->len;
  cfg.outbuf = lumaBuf;
  cfg.outbuf_size = kLumaCap;
  cfg.out_format = JPEG_IMAGE_FORMAT_RGB888;
  cfg.out_scale = JPEG_IMAGE_SCALE_1_8;
  esp_jpeg_image_output_t out{};
  if (esp_jpeg_decode(&cfg, &out) != ESP_OK || out.width == 0 || out.height == 0) return -1;
  const size_t n = size_t(out.width) * out.height;
  uint64_t sum = 0;
  for (size_t i = 0; i < n; ++i) sum += uint32_t(lumaBuf[3 * i]) + 2u * lumaBuf[3 * i + 1] + lumaBuf[3 * i + 2];
  return int(sum / (4u * n));
}

// A fresh frame: with GRAB_LATEST the first buffer may be old.
camera_fb_t* freshFrame() {
  camera_fb_t* fb = esp_camera_fb_get();
  if (fb) esp_camera_fb_return(fb);
  return esp_camera_fb_get();
}

// ---------------- phase 1: automatic checks ----------------
const char* resetText(esp_reset_reason_t r) {
  switch (r) {
    case ESP_RST_POWERON: return "güç verildi";
    case ESP_RST_EXT: return "dış reset";
    case ESP_RST_SW: return "yazılım";
    case ESP_RST_PANIC: return "panik";
    case ESP_RST_INT_WDT:
    case ESP_RST_TASK_WDT:
    case ESP_RST_WDT: return "bekçi";
    case ESP_RST_BROWNOUT: return "brownout";
    case ESP_RST_DEEPSLEEP: return "derin uyku";
    default: return "diğer";
  }
}
void checkBoot() {
  const esp_reset_reason_t r = esp_reset_reason();
  const Stage last = storedStage();
  const chk::Boot b = r == ESP_RST_BROWNOUT ? chk::Boot::Brownout
                      : r == ESP_RST_PANIC || r == ESP_RST_INT_WDT || r == ESP_RST_TASK_WDT || r == ESP_RST_WDT
                          ? chk::Boot::Crash
                      : r == ESP_RST_SW ? chk::Boot::Software
                      : r == ESP_RST_POWERON || r == ESP_RST_EXT ? chk::Boot::PowerOn
                                                                  : chk::Boot::Other;
  setRow(R_BOOT, chk::judgeBoot(b), "neden: %s; testte son aşama: %s", resetText(r), kStageName[last]);
}

void checkPsram() {
  const uint32_t ps = psramFound() ? ESP.getPsramSize() : 0;
  setRow(R_PSRAM, chk::judgePsram(ps), "%lu KB PSRAM, %lu MB flaş, %s", (unsigned long)(ps / 1024),
         (unsigned long)(ESP.getFlashChipSize() >> 20), ESP.getChipModel());
}

bool acked[128] = {};   // 7-bit I2C addresses that acknowledged
void checkBusAndDevices() {
  // idle lines before the driver takes them: the modules' pull-ups must hold both high
  pinMode(board::I2C_SDA, INPUT);
  pinMode(board::I2C_SCL, INPUT);
  delay(5);
  const bool sda = digitalRead(board::I2C_SDA) == HIGH, scl = digitalRead(board::I2C_SCL) == HIGH;
  busOk = poc_hw::busBegin(board::I2C_SDA, board::I2C_SCL, 400000);
  char list[100] = "";
  size_t len = 0;
  if (busOk)
    for (uint8_t a = 0x08; a < 0x78; ++a) {
      acked[a] = poc_hw::present(a);
      if (acked[a] && len + 6 < sizeof list) len += snprintf(list + len, sizeof list - len, "%s0x%02X", len ? " " : "", a);
    }
  const Finding bus = busOk ? chk::judgeBus(sda, scl, acked) : Finding{Verdict::Fail, "Wire başlatılamadı."};
  setRow(R_BUS, bus, "SDA %s, SCL %s; yanıt veren: %s", sda ? "yüksek" : "DÜŞÜK", scl ? "yüksek" : "DÜŞÜK",
         len ? list : "yok");

  // ADS1115: present, then real conversions on both inputs
  Finding f = chk::judgeDevice(chk::kBus[0], acked);
  int16_t cellRaw = 0, idleRaw = 0;
  adsOk = f.verdict == Verdict::Pass && ads.begin();
  if (adsOk && !(adsAverage(board::ADS_CELL, cellRaw) && adsAverage(board::ADS_KEYS, idleRaw))) {
    adsOk = false;
    f = {Verdict::Fail, "ADS1115 yanıt veriyor ama dönüşüm vermiyor: kart arızalı ya da besleme düşük."};
  }
  if (adsOk)
    setRow(R_ADS, f, "AIN0 %ld mV, AIN1 %ld mV", long(chk::adsMilliVolts(idleRaw)), long(chk::adsMilliVolts(cellRaw)));
  else
    setRow(R_ADS, f, "0x48 %s", acked[0x48] ? "yanıt veriyor" : "yanıt yok");
  if (adsOk) {
    cellMv = board::cellMilliVolts(cellRaw);
    pilOn = chk::switchOn(cellMv);
    keyRaw = idleRaw;
    setRow(R_CELL, chk::cellCheck(cellMv), "Pil_SW %u,%02u V (AIN1 × 2)", cellMv / 1000u, (cellMv % 1000u) / 10u);
    setRow(R_KEYIDLE, chk::keyIdle(idleRaw), "%ld mV (beklenen ≈3300 mV)", long(chk::adsMilliVolts(idleRaw)));
  } else {
    pilOn = true;   // unknown: try the outputs anyway
    setRow(R_CELL, Finding{Verdict::Skip, "ADS1115 yok: pil ölçülemedi."}, "-");
    setRow(R_KEYIDLE, Finding{Verdict::Skip, "ADS1115 yok: tuşlar ölçülemedi."}, "-");
  }

  // MPU6050: identity, then 0.5 s lying still, lid up
  f = chk::judgeDevice(chk::kBus[1], acked);
  mpuOk = f.verdict == Verdict::Pass && imu.begin();
  if (f.verdict == Verdict::Pass && !mpuOk)
    f = {Verdict::Fail, "MPU6050 yanıt veriyor ama başlatılamadı (WHO_AM_I ayrıntıda)."};
  setRow(R_MPU, f, "WHO_AM_I 0x%02X", imu.whoAmI());
  if (mpuOk) {
    poc_hw::ImuReading r;
    for (int i = 0; i < 5; ++i) {   // let the 50 Hz filter settle
      imu.read(r);
      delay(20);
    }
    int32_t sx = 0, sy = 0, sz = 0, smag = 0, n = 0;
    float sg = 0;
    for (int i = 0; i < 25; ++i, delay(20)) {
      if (!imu.read(r)) continue;
      sx += r.axMg;
      sy += r.ayMg;
      sz += r.azMg;
      smag += lroundf(sqrtf(float(r.axMg) * r.axMg + float(r.ayMg) * r.ayMg + float(r.azMg) * r.azMg));
      sg += r.gyroDps;
      ++n;
    }
    if (n == 0) {
      setRow(R_IMUREST, Finding{Verdict::Fail, "MPU6050 okunamıyor."}, "-");
    } else {
      const int16_t ax = int16_t(sx / n), ay = int16_t(sy / n), az = int16_t(sz / n);
      setRow(R_IMUREST, chk::imuRest(uint16_t(smag / n), sg / n), "|a| %ld mg, jiroskop %.1f °/s", long(smag / n),
             double(sg / n));
      setRow(R_IMUFLAT, chk::imuFlat(ax, ay, az), "x %d, y %d, z %d mg", ax, ay, az);
    }
  } else {
    setRow(R_IMUREST, Finding{Verdict::Skip, "MPU6050 yok."}, "-");
    setRow(R_IMUFLAT, Finding{Verdict::Skip, "MPU6050 yok."}, "-");
  }

  // MAX30102: fitted, not used by the firmware yet; its part id
  f = chk::judgeDevice(chk::kBus[2], acked);
  uint8_t partId = 0;
  if (f.verdict == Verdict::Pass) f = chk::judgeMaxPartId(poc_hw::readReg8(0x57, 0xFF, &partId, 1), partId);
  setRow(R_MAX, f, "PART_ID 0x%02X", partId);

  // VL53L1X (optional): one second of ranging, long mode
  const bool tofHere = acked[Vl53l1x::kAddr];
  bool tofStarted = false;
  uint8_t readings = 0, valid = 0;
  uint16_t lastMm = 0;
  if (tofHere) {
    tofStarted = tof.begin(Vl53l1x::Mode::Long, 33, 50) && tof.start();
    for (uint32_t t0 = millis(); tofStarted && millis() - t0 < 1200;) {
      bool ready = false;
      if (tof.dataReady(ready) && ready) {
        uint16_t mm = 0;
        uint8_t st = 0;
        if (tof.read(mm, st)) {
          ++readings;
          if (rehber::sensors::vl53l1xUldStatus(st) == 0) {
            ++valid;
            lastMm = mm;
          }
        }
        tof.clearInterrupt();
      }
      delay(5);
    }
    if (tofStarted) tof.stop();
  }
  setRow(R_TOF, chk::judgeTof(tofHere, tofStarted, readings, valid), "%u ölçüm, %u geçerli, son %u mm", readings, valid,
         lastMm);
}

void checkCamera() {
  stage(ST_CAMERA);
  chk::CameraProbe p;
  p.psram = psramFound();
  p.init = camOk = p.psram && initCamera();
  uint16_t w = 0, h = 0;
  if (camOk) {
    sensor_t* s = esp_camera_sensor_get();
    p.pid = s ? s->id.PID : 0;
    for (int i = 0; i < 2; ++i) {   // exposure settles
      camera_fb_t* fb = esp_camera_fb_get();
      if (fb) esp_camera_fb_return(fb);
    }
    for (int i = 0; i < 4; ++i) {
      camera_fb_t* fb = esp_camera_fb_get();
      ++p.frames;
      if (fb && fb->format == PIXFORMAT_JPEG && chk::jpegFramed(fb->buf, fb->len)) {
        ++p.good;
        p.lastLen = fb->len;
        w = fb->width;
        h = fb->height;
        p.luma = meanLuma(fb);
      }
      if (fb) esp_camera_fb_return(fb);
    }
    // the web page gets VGA frames (faster over the air); reading stays UXGA in RehberPoc
    if (s && s->set_framesize(s, FRAMESIZE_VGA) == 0)
      for (int i = 0; i < 2; ++i) {
        camera_fb_t* fb = esp_camera_fb_get();
        if (fb) esp_camera_fb_return(fb);
      }
  }
  setRow(R_CAM, chk::judgeCamera(p), "PID 0x%02X, %u/%u kare tam, son %lu KB (%ux%u), parlaklık %d", p.pid, p.good,
         p.frames, (unsigned long)(p.lastLen / 1024), w, h, p.luma);
  stage(ST_SETUP);
}

void judgeGpsRow() {
  char fix[48] = "yok";
  if (gps.fix()) {
    const rehber::poc::NmeaUtc& u = gps.lastFix();
    snprintf(fix, sizeof fix, "%.5f, %.5f", u.latE7 / 1e7, u.lonE7 / 1e7);
  }
  setRow(R_GPS, chk::judgeGps(gps, pilOn), "%lu bayt, %lu satır, %lu geçerli; konum %s", (unsigned long)gps.bytes(),
         (unsigned long)gps.lines(), (unsigned long)gps.valid(), fix);
}
void checkGps() {
  if (!pilOn) {
    judgeGpsRow();
    return;
  }
  gpsPort.begin(9600, SERIAL_8N1, board::GPS_RX, -1);
  gpsStarted = true;
  for (uint32_t t0 = millis(); millis() - t0 < 3000;) {
    while (gpsPort.available()) gps.feed(char(gpsPort.read()));
    delay(5);
  }
  judgeGpsRow();
}

void startWifi() {
  stage(ST_WIFI);
  const uint64_t mac = ESP.getEfuseMac();
  snprintf(apName, sizeof apName, "REHBER-KASA-%02X%02X", unsigned((mac >> 32) & 0xFF), unsigned((mac >> 40) & 0xFF));
  staWanted = strlen(REHBER_WIFI_SSID) > 0;
  WiFi.persistent(false);   // nothing of this test goes to flash
  WiFi.mode(staWanted ? WIFI_AP_STA : WIFI_AP);
  apOk = WiFi.softAP(apName, KASA_AP_PASS, 6, 0, 2);
  WiFi.setTxPower(WIFI_POWER_13dBm);   // as RehberPoc
  if (staWanted) {
    WiFi.begin(REHBER_WIFI_SSID, REHBER_WIFI_PASS);
    staStartMs = millis();
  } else {
    staDone = true;
    setRow(R_WIFI, chk::judgeWifi(apOk, false, false, 0), "erişim noktası %s", apOk ? apName : "açılamadı");
  }
  stage(ST_SETUP);
}
void pollSta(uint32_t now) {
  if (staDone) return;
  const bool up = WiFi.status() == WL_CONNECTED;
  if (!up && now - staStartMs < STA_WAIT_MS) return;
  staDone = true;
  const int rssi = up ? WiFi.RSSI() : 0;
  setRow(R_WIFI, chk::judgeWifi(apOk, true, up, rssi), "erişim noktası %s; %s: %s, %d dBm", apOk ? apName : "açılamadı",
         REHBER_WIFI_SSID, up ? "bağlandı" : "bağlanamadı", rssi);
}

// ---------------- phase 2: questions ----------------
Step step = Step::KeyRead;
bool stepEnter = true, keyAnswers = false;
uint8_t phase = 0;
uint32_t stepT0 = 0, askedMs = 0, lastImuMs = 0;
uint16_t sagRestMv = 0;
char prompt[240] = "Açılış ölçümleri sürüyor…";
Answer pending = Answer::None;
chk::PressCapture press;
chk::ChordProbe chord;
chk::TiltProbe tilt;
rehber::poc::KeyLadder answerKeys;

void ask(const char* text, bool keysAnswer) {
  snprintf(prompt, sizeof prompt, "%s", text);
  Serial.printf("\n>>> %s\n", text);
  pending = Answer::None;
  keyAnswers = keysAnswer;
  askedMs = millis();
}
void next(Step s) {
  step = s;
  stepEnter = true;
  keyAnswers = false;
  phase = 0;
}
const char* answerText(Answer a) {
  return a == Answer::Yes ? "evet" : a == Answer::No ? "hayır" : a == Answer::Skip ? "geçildi" : "cevap yok";
}
const char* keyText(Key k) { return k == Key::Read ? "READ" : k == Key::Stop ? "STOP" : "yok"; }
// a yes/no (or skip) answer, or None while waiting; times out after ANSWER_MS
bool answered(uint32_t now, Answer& a) {
  if (pending != Answer::None) {
    a = pending;
    pending = Answer::None;
    return true;
  }
  if (now - askedMs < ANSWER_MS) return false;
  a = Answer::None;
  return true;
}
bool skipAsked() {
  if (pending != Answer::Skip) {
    if (pending != Answer::None) pending = Answer::None;   // yes / no mean nothing while a key is awaited
    return false;
  }
  pending = Answer::None;
  return true;
}

void printSummary();

void stepKey(uint32_t now, Key want, Row row) {
  if (stepEnter) {
    if (!adsOk) {
      setRow(row, Finding{Verdict::Skip, "ADS1115 yok: tuşlar okunamıyor."}, "-");
      return next(Step(uint8_t(step) + 1));
    }
    press.reset();
    ask(want == Key::Read ? "READ tuşuna (noktalı başlık) bir kez basıp bırakın."
                          : "STOP tuşuna (iki çizgili başlık) bir kez basıp bırakın.",
        false);
    cue();
    return;
  }
  if (keyFresh) press.sample(keyRaw, now);
  if (press.done()) {
    setRow(row, chk::judgePress(want, press.key(), press.level()), "%s seviyesinde, %ld mV", keyText(press.key()),
           long(chk::adsMilliVolts(press.level())));
    return next(Step(uint8_t(step) + 1));
  }
  if (skipAsked()) {
    setRow(row, chk::judgeAnswer(Answer::Skip, ""), "-");
    return next(Step(uint8_t(step) + 1));
  }
  if (now - stepT0 >= PRESS_MS) {
    setRow(row, chk::judgePress(want, Key::None, 0), "%lu s içinde basış yok", (unsigned long)(PRESS_MS / 1000));
    next(Step(uint8_t(step) + 1));
  }
}

void stepChord(uint32_t now) {
  if (stepEnter) {
    if (!adsOk) {
      setRow(R_CHORD, Finding{Verdict::Skip, "ADS1115 yok."}, "-");
      return next(Step::Sound);
    }
    chord.reset();
    ask("SOS akoru: önce STOP'u basılı tutun, sonra READ'e de basın; ikisini 1 saniye tutup birlikte bırakın.", false);
    cue();
    return;
  }
  if (keyFresh) chord.sample(keyRaw, now);
  const bool skip = skipAsked();
  if (!chord.finished() && !skip && now - stepT0 < CHORD_MS) return;
  if (skip) {
    setRow(R_CHORD, chk::judgeAnswer(Answer::Skip, ""), "-");
  } else {
    const int32_t d = chord.dropPermille();
    setRow(R_CHORD, chk::judgeChord(chord), "STOP %ld mV, ikisi %ld mV, adım %%%ld,%ld", long(chk::adsMilliVolts(chord.stopOnly())),
           long(chk::adsMilliVolts(chord.both())), long(d / 10), long(d % 10));
  }
  next(Step::Sound);
}

constexpr const char* kNoSound =
    "Ses yok: GPIO2 → RC süzgeci (1 k / 10 nF × 2) → 10 k / 1 k bölücü → PAM8403 INL hattı, PAM8403 beslemesi, "
    "hoparlör kabloları; INR GND'de olmalı.";
constexpr const char* kNoBuzz =
    "Titreşim yok: GPIO12 → 1 k → BC337 tabanı, BC337'nin yönü (E-B-C), motorun Pil_SW ucu ve ters diyot. Motor "
    "dönüyor ama hissedilmiyorsa yapıştırması gevşek.";
constexpr const char* kNoDrum =
    "Tambur takılıyor: kol eksenden kaçık yapışmış, kısa şerit tambura dolanmış, U yuvasında çapak ya da servo "
    "tabana tam oturmamış (rehberin sorun sayfası). Anahtarı kapatıp kapaksız bakın.";

// Sound and motor: play, then ask.
void stepOutput(uint32_t now, Row row, Step after) {
  const bool sound = row == R_SOUND;
  if (stepEnter) {
    if (!pilOn) {
      setRow(row, Finding{Verdict::Skip, "Pil_SW kapalı: anahtarı açıp testi yeniden başlatın."}, "-");
      return next(after);
    }
    ask(sound ? "Hoparlör: üç yükselen ton çalıyor…" : "Titreşim: üç kez titreşiyor…", false);
    stage(sound ? ST_SOUND : ST_ERM);
    for (int i = 0; i < 3; ++i) {
      if (sound) {
        beep(i == 0 ? 523 : i == 1 ? 659 : 784, 300);
        delay(100);
      } else {
        buzz(400);
        delay(300);
      }
    }
    stage(ST_IDLE);
    ask(sound ? "Üç tonu duydunuz mu? READ = evet, STOP = hayır."
              : "Üç titreşimi hissettiniz mi? READ = evet, STOP = hayır.",
        true);
    return;
  }
  Answer a;
  if (!answered(now, a)) return;
  setRow(row, chk::judgeAnswer(a, sound ? kNoSound : kNoBuzz), "%s", answerText(a));
  next(after);
}

void stepDrum(uint32_t now) {
  if (stepEnter) {
    if (!pilOn) {
      setRow(R_DRUM, Finding{Verdict::Skip, "Pil_SW kapalı: servo pilden beslenir. Anahtarı açın."}, "-");
      setRow(R_SAG, chk::judgeSag(0, 0), "-");
      return next(Step::DrumDir);
    }
    stage(ST_SERVO);
    sagRestMv = cellMv;
    cellMinMv = 0xFFFF;
    cellPeriodMs = 20;   // Pil_SW every 20 ms while the servo pulls current
    startSeq(kSweep, sizeof kSweep / sizeof kSweep[0]);
    ask("Tambur −45° ile +45° arasında iki kez gidip geliyor; izleyin.", false);
    return;
  }
  if (phase == 0) {
    if (seqBusy()) return;
    stage(ST_IDLE);
    cellPeriodMs = 1000;
    const uint16_t lo = cellMinMv == 0xFFFF ? sagRestMv : cellMinMv;
    if (adsOk)
      setRow(R_SAG, chk::judgeSag(sagRestMv, lo), "önce %u,%02u V, en düşük %u,%02u V", sagRestMv / 1000u,
             (sagRestMv % 1000u) / 10u, lo / 1000u, (lo % 1000u) / 10u);
    else
      setRow(R_SAG, Finding{Verdict::Skip, "ADS1115 yok: ölçülemedi."}, "-");
    phase = 1;
    ask("Tambur takılmadan, sürtmeden ve şerit gerilmeden döndü mü? READ = evet, STOP = hayır.", true);
    return;
  }
  Answer a;
  if (!answered(now, a)) return;
  setRow(R_DRUM, chk::judgeAnswer(a, kNoDrum), "%s", answerText(a));
  next(Step::DrumDir);
}

void stepDrumDir(uint32_t now) {
  if (stepEnter) {
    if (!pilOn) {
      setRow(R_DRUMDIR, Finding{Verdict::Skip, "Pil_SW kapalı."}, "-");
      return next(Step::Tilt);
    }
    startSeq(kGlass, 1);
    char q[220];
    snprintf(q, sizeof q,
             "Tambur cam taraması açısına (+%d°) döndü. Mercek ELE doğru mu eğildi? El tarafı: READ/STOP tuşlarının "
             "yakın olduğu ön duvar; Micro-USB deliği dirsek tarafında. READ = evet, STOP = hayır.",
             int(REHBER_POC_GLASS_DRUM_DEG));
    ask(q, true);
    return;
  }
  Answer a;
  if (!answered(now, a)) return;
  const int8_t sign = REHBER_POC_DRUM_SIGN < 0 ? -1 : 1;
  setRow(R_DRUMDIR, chk::judgeDrumDir(a), "+%d°: %s; REHBER_POC_DRUM_SIGN şimdi %d, olması gereken %d",
         int(REHBER_POC_GLASS_DRUM_DEG), answerText(a), sign, chk::drumSignAfter(a, sign));
  startSeq(kHome, 1);
  next(Step::Tilt);
}

void stepTilt(uint32_t now) {
  if (stepEnter) {
    if (!mpuOk) {
      setRow(R_TILT, Finding{Verdict::Skip, "MPU6050 yok."}, "-");
      return next(Step::Done);
    }
    ask("Kasayı bileğinizdeymiş gibi tutun: kapak yukarı, tuşlar ele, Micro-USB dirseğe doğru. Kolunuzu yere paralel "
        "tutup bekleyin (3 bip).",
        false);
    return;
  }
  if (phase == 0) {   // three beeps a second apart, then take the level pose
    const uint32_t s = (now - stepT0) / 1000;
    static uint32_t beeped = 99;
    if (s < 3 && s != beeped) {
      beeped = s;
      cue();
    }
    if (now - stepT0 < 3000) return;
    beeped = 99;
    poc_hw::ImuReading r;
    if (!imu.read(r)) return;
    tilt.start(r.axMg, r.ayMg, r.azMg);
    phase = 1;
    stepT0 = now;
    ask("Şimdi elinizi el feneri gibi yere doğru indirin ve 1 saniye tutun.", false);
    if (pilOn) beep(1320, 120);
    return;
  }
  if (skipAsked()) {
    setRow(R_TILT, chk::judgeAnswer(Answer::Skip, ""), "-");
    return next(Step::Done);
  }
  if (now - lastImuMs >= 20) {
    lastImuMs = now;
    poc_hw::ImuReading r;
    if (imu.read(r)) tilt.update(r.axMg, r.ayMg, r.azMg, now);
  }
  if (!tilt.done() && now - stepT0 < TILT_MS) return;
  const char axis[] = "XYZ";
  if (tilt.done())
    setRow(R_TILT, chk::judgeTilt(tilt, REHBER_IMU_TOF_AXIS, REHBER_IMU_TOF_SIGN),
           "ele doğru eksen: %c (%+d) → REHBER_IMU_TOF_AXIS %u, REHBER_IMU_TOF_SIGN %d; Config.h: %d, %d",
           axis[tilt.axis()], tilt.sign(), unsigned(tilt.axis()), tilt.sign(), int(REHBER_IMU_TOF_AXIS),
           int(REHBER_IMU_TOF_SIGN));
  else
    setRow(R_TILT, chk::judgeTilt(tilt, REHBER_IMU_TOF_AXIS, REHBER_IMU_TOF_SIGN), "%lu s içinde eğim yok",
           (unsigned long)(TILT_MS / 1000));
  next(Step::Done);
}

void stepDone() {
  if (!stepEnter) return;
  const Verdict v = overallVerdict();
  snprintf(prompt, sizeof prompt, "Test bitti: %s. Ayrıntı seri günlükte ve bu sayfada.", chk::verdictText(v));
  printSummary();
  if (!pilOn) return;
  if (v == Verdict::Pass || v == Verdict::Skip) {
    beep(523, 150);
    beep(659, 150);
    beep(784, 300);
    buzz(150);
  } else if (v == Verdict::Warn) {
    beep(659, 200);
    delay(150);
    beep(659, 200);
  } else {
    for (int i = 0; i < 3; ++i) {
      beep(220, 500);
      delay(200);
    }
    buzz(600);
  }
}

// Each step's first call (stepEnter) asks and starts; later calls wait for its result. A step moves on with next(),
// which sets stepEnter again for the following step.
void runStep(uint32_t now) {
  const Step before = step;
  const bool entering = stepEnter;
  if (entering) stepT0 = now;
  switch (step) {
    case Step::KeyRead: stepKey(now, Key::Read, R_KREAD); break;
    case Step::KeyStop: stepKey(now, Key::Stop, R_KSTOP); break;
    case Step::Chord: stepChord(now); break;
    case Step::Sound: stepOutput(now, R_SOUND, Step::Erm); break;
    case Step::Erm: stepOutput(now, R_ERM, Step::Drum); break;
    case Step::Drum: stepDrum(now); break;
    case Step::DrumDir: stepDrumDir(now); break;
    case Step::Tilt: stepTilt(now); break;
    case Step::Done: stepDone(); break;
  }
  if (entering && step == before) stepEnter = false;
}

// ---------------- load test: Wi-Fi + camera + servo for 20 s (from the page or the serial port) ----------------
bool stressOn = false;
uint32_t stressT0 = 0, lastShotMs = 0;
uint16_t stressRestMv = 0;
const char* startStress(uint32_t now) {
  if (step != Step::Done) return "Önce sorular bitmeli.";
  if (stressOn) return "Yük testi zaten sürüyor.";
  if (!pilOn) return "Pil_SW kapalı: yük testi pille yapılır.";
  stage(ST_STRESS);
  stressOn = true;
  stressT0 = lastShotMs = now;
  stressRestMv = cellMv;
  cellMinMv = 0xFFFF;
  cellPeriodMs = 20;
  startSeq(kSweepLoop, 2, true);
  Serial.println("\n>>> Yük testi: 20 s tambur taraması + kamera + Wi-Fi.");
  return "Yük testi başladı (20 s). Sayfa açık kalsın: kareler Wi-Fi'yi de yükler.";
}
void stressTick(uint32_t now) {
  if (!stressOn) return;
  if (camOk && now - lastShotMs >= 400) {   // camera load even when no page is fetching
    lastShotMs = now;
    camera_fb_t* fb = esp_camera_fb_get();
    if (fb) esp_camera_fb_return(fb);
  }
  if (now - stressT0 < STRESS_MS) return;
  stressOn = false;
  startSeq(kHome, 1);
  cellPeriodMs = 1000;
  stage(ST_IDLE);
  const uint16_t lo = cellMinMv == 0xFFFF ? stressRestMv : cellMinMv;
  if (adsOk)
    setRow(R_STRESS, chk::judgeSag(stressRestMv, lo), "20 s, reset yok; Pil_SW önce %u,%02u V, en düşük %u,%02u V",
           stressRestMv / 1000u, (stressRestMv % 1000u) / 10u, lo / 1000u, (lo % 1000u) / 10u);
  else
    setRow(R_STRESS, Finding{Verdict::Pass, "Reset yok (Pil_SW ölçülemedi: ADS1115 yok)."}, "20 s, reset yok");
}

// ---------------- summary ----------------
void printSummary() {
  const Verdict v = overallVerdict();
  Serial.printf("\n================ REHBER PoC kasa testi: %s ================\n", chk::verdictText(v));
  for (const Result& x : res) {
    if (!x.set) continue;
    Serial.printf(" [%-7s] %s — %s\n", chk::verdictText(x.v), x.title, x.detail);
    if (x.note && x.note[0]) Serial.printf("           → %s\n", x.note);
  }
  Serial.printf("Web: %s ağına bağlanın (parola %s), http://%s açın.\n", apName, KASA_AP_PASS,
                WiFi.softAPIP().toString().c_str());
  Serial.println("Seri komutlar: e/h/g cevap · t ses · v titreşim · d tarama · y yük testi · p özet · r yeniden");
  Serial.println("Bitince RehberPoc'u yeniden yükleyin.");
}

// ---------------- commands: serial port and web page ----------------
const char* command(char c, uint32_t now) {
  switch (c) {
    case 'e': case 'E': pending = Answer::Yes; return "Evet.";
    case 'h': case 'H': pending = Answer::No; return "Hayır.";
    case 'g': case 'G': pending = Answer::Skip; return "Geçildi.";
    case 'p': case 'P': printSummary(); return "Özet yazıldı.";
    case 'r': case 'R':
      stage(ST_NONE);
      Serial.println("Yeniden başlıyor…");
      delay(100);
      ESP.restart();
      return "";
    case 'y': case 'Y': return startStress(now);
    default: break;
  }
  if (step != Step::Done) return "Önce sorular bitmeli.";
  if (stressOn) return "Yük testi sürüyor.";
  if (const auto core = chk::coreTacton(c); core != rehber::haptics::TactonId::None) {
    if (!pilOn) return "Anahtar kapalı: motor pilden beslenir.";
    return playCore(core) ? "Desen çalındı." : "Desen çalınamadı.";
  }
  switch (c) {
    case 't': case 'T': beep(523, 200); beep(659, 200); beep(784, 300); return "Ses çalındı.";
    case 'v': case 'V': buzz(400); return "Titreşti.";
    case 'd': case 'D': startSeq(kSweep, sizeof kSweep / sizeof kSweep[0]); return "Tarama ±45°.";
    case 'l': case 'L': startSeq(kLeft, 1); return "Tambur −45°.";
    case 'o': case 'O': startSeq(kHome, 1); return "Tambur 0°.";
    case 'a': case 'A': startSeq(kRight, 1); return "Tambur +45°.";
    default: return "Bilinmeyen komut.";
  }
}

void pollSerial(uint32_t now) {
  while (Serial.available()) {
    const char c = char(Serial.read());
    if (c == '\r' || c == '\n' || c == ' ') continue;
    if (c == '?') {
      Serial.println("e evet · h hayır · g geç · t ses · v titreşim · 1-5 Deney E desenleri · d tarama · l/o/a −45/0/+45° · y yük testi · p özet · r yeniden");
      continue;
    }
    Serial.printf("[%c] %s\n", c, command(c, now));
  }
}

void jsonStr(String& o, const char* s) {
  o += '"';
  for (; s && *s; ++s) {
    const char c = *s;
    if (c == '"' || c == '\\') {
      o += '\\';
      o += c;
    } else if (uint8_t(c) < 0x20) {
      o += ' ';
    } else {
      o += c;
    }
  }
  o += '"';
}
const char* cssClass(const Result& x) {
  if (!x.set) return "wait";
  return x.v == Verdict::Pass ? "pass" : x.v == Verdict::Warn ? "warn" : x.v == Verdict::Fail ? "fail" : "skip";
}
void handleStatus() {
  String o;
  o.reserve(6144);
  const bool done = step == Step::Done;
  o += "{\"bitti\":";
  o += done ? "true" : "false";
  o += ",\"yuk\":";
  o += stressOn ? "true" : "false";
  o += ",\"soruVar\":";
  o += done ? "false" : "true";
  o += ",\"soru\":";
  jsonStr(o, prompt);
  o += ",\"genel\":";
  jsonStr(o, done ? chk::verdictText(overallVerdict()) : "");
  o += ",\"pilMv\":";
  o += String(unsigned(cellMv));
  o += ",\"pilAcik\":";
  o += pilOn ? "true" : "false";
  o += ",\"satirlar\":[";
  bool first = true;
  for (const Result& x : res) {
    if (!first) o += ',';
    first = false;
    o += "{\"baslik\":";
    jsonStr(o, x.title);
    o += ",\"sonuc\":";
    jsonStr(o, x.set ? chk::verdictText(x.v) : "bekliyor");
    o += ",\"sinif\":";
    jsonStr(o, cssClass(x));
    o += ",\"ayrinti\":";
    jsonStr(o, x.set ? x.detail : "");
    o += ",\"not\":";
    jsonStr(o, x.set ? x.note : "");
    o += '}';
  }
  o += "]}";
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json; charset=utf-8", o);
}
void handlePhoto() {
  if (!camOk) {
    server.send(503, "text/plain; charset=utf-8", "Kamera yok");
    return;
  }
  camera_fb_t* fb = freshFrame();
  if (!fb) {
    server.send(503, "text/plain; charset=utf-8", "Kare alınamadı");
    return;
  }
  server.sendHeader("Cache-Control", "no-store");
  server.send_P(200, "image/jpeg", reinterpret_cast<const char*>(fb->buf), fb->len);
  esp_camera_fb_return(fb);
}
void handleCommand() {
  const String k = server.arg("k");
  const uint32_t now = millis();
  if (k == "yeniden") {
    server.send(200, "application/json; charset=utf-8", "{\"mesaj\":\"Yeniden başlıyor…\"}");
    delay(200);
    command('r', now);   // does not return
    return;
  }
  const char* msg = k == "sol"        ? command('l', now)
                    : k == "orta"     ? command('o', now)
                    : k == "sag"      ? command('a', now)
                    : k == "tarama"   ? command('d', now)
                    : k == "ses"      ? command('t', now)
                    : k == "titresim" ? command('v', now)
                    : k == "yuk"      ? command('y', now)
                    : k.length() == 2 && k[0] == 'e' && k[1] >= '1' && k[1] <= '5' ? command(k[1], now)
                                      : "Bilinmeyen komut.";
  String o = "{\"mesaj\":";
  jsonStr(o, msg);
  o += '}';
  server.send(200, "application/json; charset=utf-8", o);
}
void handleAnswer() {
  const String c = server.arg("c");
  if (c == "e") pending = Answer::Yes;
  else if (c == "h") pending = Answer::No;
  else if (c == "g") pending = Answer::Skip;
  server.send(200, "application/json", "{}");
}

// ---------------- Arduino ----------------
void setup() {
  // GPIO12 is the MTDI strapping pin (10 k to GND on the board): drive it low at once, as RehberPoc does.
  ledcAttachChannel(board::ERM, ERM_HZ, ERM_BITS, CH_ERM);
  ledcWriteChannel(CH_ERM, 0);
  Serial.begin(115200);
  ledcAttachChannel(board::SERVO, 50, SERVO_BITS, CH_SERVO);
  servoWriteUs(drum.pulseForDeg(0));   // the servo's position is unknown after power-up: home it
  delay(600);
  servoWriteUs(0);
  Serial.printf("\nREHBER PoC kasa testi (%s yazılımının kasası, v82). Kasayı kapağı yukarı masaya koyun.\n",
                REHBER_FW_TAG);
  checkBoot();
  stage(ST_SETUP);
  const bool audioOk = audioBegin();
  checkPsram();
  checkBusAndDevices();
  if (!audioOk) Serial.println("UYARI: ses zamanlayıcısı başlatılamadı; ses adımı sessiz kalır.");
  checkCamera();
  checkGps();
  startWifi();
  server.on("/", HTTP_GET, [] { server.send_P(200, "text/html; charset=utf-8", kKasaPage); });
  server.on("/durum", HTTP_GET, handleStatus);
  server.on("/foto.jpg", HTTP_GET, handlePhoto);
  server.on("/komut", HTTP_GET, handleCommand);
  server.on("/cevap", HTTP_GET, handleAnswer);
  server.onNotFound([] { server.send(404, "text/plain; charset=utf-8", "Yok"); });
  server.begin();
  Serial.printf("\nWeb: telefonu %s ağına bağlayın (parola %s), http://%s açın.\n", apName, KASA_AP_PASS,
                WiFi.softAPIP().toString().c_str());
  Serial.println("Cevaplar: READ = evet, STOP = hayır (ya da seri porttan e / h, geçmek için g).");
  stage(ST_IDLE);
  lastServoMs = lastCellMs = millis();
}

void loop() {
  const uint32_t now = millis();
  pollAds(now);
  if (keyFresh) {
    const Key e = answerKeys.sample(board::adsToAdc12(keyRaw), now);
    // a key answers a question only after it was asked (and not with the press that answered the last one)
    if (keyAnswers && e != Key::None && now - askedMs > 300) pending = e == Key::Read ? Answer::Yes : Answer::No;
  }
  pollSerial(now);
  server.handleClient();
  if (gpsStarted) {
    static uint32_t lastGpsMs = 0;
    static bool lastFix = gps.fix();          // the state the setup window already reported
    static uint32_t lastValid = gps.valid();
    while (gpsPort.available()) gps.feed(char(gpsPort.read()));
    // the row follows the receiver: a first fix (or the first sentences) after the 3 s window updates it
    if (now - lastGpsMs >= 2000) {
      lastGpsMs = now;
      if (gps.fix() != lastFix || (lastValid == 0 && gps.valid() > 0)) judgeGpsRow();
      lastFix = gps.fix();
      lastValid = gps.valid();
    }
  }
  pollSta(now);
  servoTick(now);
  runStep(now);
  stressTick(now);
  delay(1);
}
