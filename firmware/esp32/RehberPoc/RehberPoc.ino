// REHBER PoC firmware: AI-Thinker ESP32-CAM in the v82 case (mechanical/v82-poc-dilimlenmis).
// Thin hardware glue around firmware/poc/PocRuntime.h, which holds every decision and is tested
// on the host (tests/poc/poc_runtime_test.cpp). Pins come from firmware/poc/EspCamBoard.h:
//   GPIO14/15 I2C (ADS1115 0x48: keys + cell, MPU6050 0x68, MAX30102 0x57, VL53L1X 0x29 optional)
//   GPIO4 SG90 drum (LEDC 50 Hz)   GPIO12 ERM via BC337 (LEDC 20 kHz, <= 75 % duty)
//   GPIO2 PWM audio -> RC -> PAM8403   GPIO13 GPS NMEA in (UART2, 9600)
//   camera DVP/SCCB, PSRAM and UART0 (USB serial log) as on every AI-Thinker board.
// Board: esp32:esp32:esp32cam (core 3.3.2, partition huge_app). Secrets: ConfigPrivate.h.
#include <Arduino.h>
#include <WiFi.h>
#include <esp_heap_caps.h>
#include <sys/time.h>
#include <time.h>
#include "Config.h"
#include "../../poc/NmeaTime.h"
#include "../../poc/PocRuntime.h"
#include "../../poc/ServoDrum.h"
#include "PocAudio.h"
#include "PocBle.h"
#include "PocBus.h"
#include "PocCamera.h"
#include "Vl53l1x.h"

namespace board = rehber::poc::espcam;
using rehber::poc::PocRuntime;
using rehber::poc::Prompt;

// LEDC: channels 0..2 in the high-speed group, each on its own timer; the camera XCLK uses
// low-speed channel 7 / timer 3 (PocCamera.cpp).
constexpr uint8_t CH_SERVO = 0, CH_ERM = 1, CH_AUDIO = 2;
constexpr uint8_t SERVO_BITS = 16, ERM_BITS = 10;
constexpr uint32_t ERM_HZ = 20000;   // above hearing; the felt tone is the motor's own speed

poc_hw::Ads1115 ads;
poc_hw::Mpu6050 imu;
Vl53l1x tof;
rehber::poc::ServoDrum drum;
uint16_t cellMv = 0;
float drumTarget = 0.0f;
uint32_t lastErmDuty = 0xFFFFFFFFu;

void servoWriteUs(uint16_t us) {
  // 50 Hz period = 20000 us; 0 = no pulse (the idle servo neither buzzes nor holds current)
  ledcWriteChannel(CH_SERVO, us ? uint32_t(us) * ((1u << SERVO_BITS) - 1u) / 20000u : 0u);
}

class Io final : public rehber::poc::PocIo {
 public:
  void motor(uint16_t drive) override {
    const uint16_t mv = cellMv >= 3000 ? cellMv : 4200;   // unknown / USB: assume a full cell (lowest duty cap)
    const uint32_t duty = uint32_t(rehber::poc::ermDutyPermille(drive, mv)) * ((1u << ERM_BITS) - 1u) / 1000u;
    if (duty != lastErmDuty) {
      ledcWriteChannel(CH_ERM, duty);
      lastErmDuty = duty;
    }
  }
  void requestPreview() override { poc_cam::requestPreview(); }
  void requestCapture(const rehber::system::CapturePlan&) override { poc_cam::requestCapture(); }
  void cancelRead() override { poc_cam::cancel(); }
  void playAnswer(bool replay) override { poc_audio::playAnswer(replay); }
  void stopAudio() override { poc_audio::stop(); }
  void prompt(Prompt p) override {
#if REHBER_POC_LOG
    Serial.printf("[say] %s\n", rehber::poc::promptText(p));
#endif
    poc_audio::prompt(p);
  }
  void earcon(const rehber::system::EarconSpec& e) override { poc_audio::earcon(e); }
  void setVolume(rehber::system::VolumeLevel v) override { poc_audio::setVolume(v); }
  void drumTo(float deg) override {
    if (fabsf(deg - drumTarget) < 0.5f) return;
    if (drum.moveTo(deg, micros())) drumTarget = deg;
  }
  void drumStop() override { drum.stop(micros()); }
  void bleEvent(const uint8_t p[8]) override { poc_ble::send(p); }
};

Io io;
PocRuntime rt(io);
rehber::poc::PocSensors sensors;

// ---------------- GPS: UTC from $GxRMC (clock source without WiFi) ----------------
char gpsLine[100];
size_t gpsLen = 0;
uint32_t gpsFixUntil = 0, lastGpsClockSet = 0;
bool gpsClockSet = false;

void pumpGps(uint32_t now) {
  while (Serial2.available()) {
    const char c = char(Serial2.read());
    if (c == '\r') continue;
    if (c != '\n') {
      if (gpsLen < sizeof gpsLine - 1) gpsLine[gpsLen++] = c;
      continue;
    }
    gpsLine[gpsLen] = 0;
    rehber::poc::NmeaUtc u;
    if (rehber::poc::parseRmc(gpsLine, gpsLen, u)) {
      gpsFixUntil = now + 5000;
      const bool clockKnown = time(nullptr) > 1767225600;   // 2026-01-01
      if (!clockKnown || !gpsClockSet || now - lastGpsClockSet > 600000u) {
        timeval tv{time_t(rehber::poc::unixSeconds(u)), 0};
        settimeofday(&tv, nullptr);
        gpsClockSet = true;
        lastGpsClockSet = now;
      }
    }
    gpsLen = 0;
  }
}

// ---------------- WiFi ----------------
bool wifiWas = false;
void wifiStep() {
  const bool up = WiFi.status() == WL_CONNECTED;
  if (up && !wifiWas) configTzTime("<+03>-3", "pool.ntp.org", "time.cloudflare.com");   // Turkey: UTC+3 all year
  wifiWas = up;
}

// ---------------- sensors ----------------
bool adsPending = false;
uint32_t adsStartMs = 0, lastCellMs = 0, lastImuMs = 0;

void readSensors(uint32_t now) {
  sensors.keyFresh = sensors.imuFresh = sensors.tofFresh = sensors.cellFresh = false;
  if (ads.ok()) {
    if (adsPending && now - adsStartMs >= 2) {
      int16_t v = 0;
      if (ads.result(v)) {
        if (ads.channel() == board::ADS_KEYS) {
          sensors.keyRaw = v;
          sensors.keyFresh = true;
        } else {
          cellMv = board::cellMilliVolts(v);
          sensors.cellMv = cellMv;
          sensors.cellFresh = true;
        }
        adsPending = false;
      } else if (now - adsStartMs > 20) {
        adsPending = false;
      }
    }
    if (!adsPending) {
      const bool cell = now - lastCellMs >= 1000;
      if (cell) lastCellMs = now;
      adsPending = ads.start(cell ? board::ADS_CELL : board::ADS_KEYS);
      adsStartMs = now;
    }
  }
  if (imu.ok() && now - lastImuMs >= 20) {
    lastImuMs = now;
    poc_hw::ImuReading r;
    if (imu.read(r)) {
      sensors.axMg = r.axMg;
      sensors.ayMg = r.ayMg;
      sensors.azMg = r.azMg;
      sensors.gyroDps = r.gyroDps;
      sensors.imuFresh = true;
    }
  }
  if (tof.ok()) {
    bool ready = false;
    if (tof.dataReady(ready) && ready) {
      uint16_t mm = 0;
      uint8_t reg = 0;
      if (tof.read(mm, reg)) {
        sensors.tof = rehber::sensors::TofSample{mm, rehber::sensors::vl53l1xUldStatus(reg)};
        sensors.tofFresh = true;
      }
      tof.clearInterrupt();
    }
  }
  sensors.wifiReady = poc_cam::credentialsValid() && WiFi.status() == WL_CONNECTED;
  sensors.phoneConnected = poc_ble::connected();
  sensors.gpsFix = int32_t(gpsFixUntil - now) > 0;
  const time_t t = time(nullptr);
  sensors.clockValid = t > 1767225600;
  if (sensors.clockValid) {
    tm lt;
    localtime_r(&t, &lt);
    sensors.hour24 = uint8_t(lt.tm_hour);
    sensors.minute = uint8_t(lt.tm_min);
  }
  sensors.drumMoving = drum.motion().moving();
  sensors.audioBusy = poc_audio::busy();
}

void handleCameraResults(uint32_t now) {
  poc_cam::Result r;
  while (poc_cam::poll(r)) {
    switch (r.kind) {
      case poc_cam::ResultKind::Preview: rt.onPreview(r.luma, now); break;
      case poc_cam::ResultKind::CaptureDone: rt.onCaptureDone(r.ok, now); break;
      case poc_cam::ResultKind::Answer:
        if (rt.readState() == rehber::poc::ReadState::Uploading) {
          if (r.mp3) poc_audio::adoptAnswer(r.mp3, r.mp3Len);
          rt.onAnswer(r.mp3 ? r.answer : (r.answer == rehber::poc::ReadResult::Ok ? rehber::poc::ReadResult::Memory : r.answer), now);
        } else if (r.mp3) {
          heap_caps_free(r.mp3);   // stopped or timed out meanwhile
        }
        break;
    }
  }
}

// ---------------- setup / loop ----------------
uint32_t lastStepMs = 0, lastServoMs = 0, lastLogMs = 0;

void setup() {
  // GPIO12 is the MTDI strapping pin (10 k to GND on the board): drive it low at once.
  ledcAttachChannel(board::ERM, ERM_HZ, ERM_BITS, CH_ERM);
  ledcWriteChannel(CH_ERM, 0);
  Serial.begin(115200);
  ledcAttachChannel(board::SERVO, 50, SERVO_BITS, CH_SERVO);
  servoWriteUs(drum.pulseForDeg(0));   // the servo's position is unknown after power-up: home it
  delay(600);
  servoWriteUs(0);
  setenv("TZ", "<+03>-3", 1);
  tzset();

  const bool audioOk = poc_audio::begin(board::AUDIO, CH_AUDIO);
  const bool busOk = poc_hw::busBegin(board::I2C_SDA, board::I2C_SCL, 400000);
  const bool adsOk = busOk && ads.begin();
  const bool imuOk = busOk && imu.begin();
  bool tofOk = false;
#if REHBER_POC_OBSTACLE
  tofOk = busOk && tof.begin(Vl53l1x::Mode::Long, 33, 50) && tof.start();   // 20 Hz, long range
#endif
  const bool ppg = busOk && poc_hw::present(0x57);
  const bool camOk = poc_cam::begin();
#if REHBER_POC_BLE
  const bool bleOk = poc_ble::begin("Rehber PoC");
#else
  const bool bleOk = false;
#endif
  if (poc_cam::credentialsValid()) {
    WiFi.mode(WIFI_STA);
    WiFi.setSleep(true);                     // modem sleep: required while BLE runs, and saves power
    WiFi.setAutoReconnect(true);
    WiFi.begin(REHBER_WIFI_SSID, REHBER_WIFI_PASS);
    WiFi.setTxPower(WIFI_POWER_13dBm);       // lower peak current on the 500 mA TPS7333 (v72 note)
  }
  Serial2.begin(9600, SERIAL_8N1, board::GPS_RX, -1);

  rehber::poc::PocConfig cfg;
  cfg.profile = rehber::system::UserProfileKind(REHBER_POC_PROFILE);
  cfg.fallMode = rehber::poc::FallMode(REHBER_POC_FALL_MODE);
  cfg.tofPresent = tofOk;
  cfg.obstacleWanted = REHBER_POC_OBSTACLE != 0;
  cfg.readAngleDeg = float(REHBER_POC_READ_ANGLE);
  cfg.tofAxis = REHBER_IMU_TOF_AXIS;
  cfg.tofAxisSign = REHBER_IMU_TOF_SIGN;
  rt.begin(millis(), cfg);
  poc_cam::setProfileCode(rehber::system::profileApiCode(rt.profileKind()));
  Serial.printf("REHBER PoC: audio %d, i2c %d, ads %d, imu %d (who 0x%02X), tof %d, max3010x %d, camera %d, ble %d, wifi cfg %d, clips %d, psram %u\n",
                audioOk, busOk, adsOk, imuOk, imu.whoAmI(), tofOk, ppg, camOk, bleOk, poc_cam::credentialsValid(),
                poc_audio::clipsAvailable(), unsigned(ESP.getPsramSize()));
  lastStepMs = lastServoMs = lastLogMs = millis();
}

void loop() {
  const uint32_t now = millis();
  uint8_t cmd[4];
  while (poc_ble::popCommand(cmd)) {
    rt.onBleCommand(cmd, 4, now);
    poc_cam::setProfileCode(rehber::system::profileApiCode(rt.profileKind()));
  }
  handleCameraResults(now);
  if (poc_audio::takeAnswerDone()) rt.onPlaybackDone(now);
  pumpGps(now);
  wifiStep();

  if (now - lastStepMs >= 10) {
    lastStepMs = now;
    readSensors(now);
    rt.step(now, sensors);
  }
  if (now - lastServoMs >= 20) {   // one servo frame (50 Hz)
    lastServoMs = now;
    servoWriteUs(drum.frame(micros()));
  }
#if REHBER_POC_LOG
  if (now - lastLogMs >= 1000) {
    lastLogMs = now;
    const auto& o = rt.obstacle();
    Serial.printf("cell %u mV%s | read %u | wifi %d ble %d gps %d | pitch %.0f walk %d | tof %s %u mm%s supp %u\n",
                  cellMv, rt.lowBattery() ? " LOW" : "", unsigned(rt.readState()), sensors.wifiReady, sensors.phoneConnected,
                  sensors.gpsFix, double(rt.pitchDeg()), rt.walking(), rehber::sensors::obstacleZoneName(o.zone), o.filteredMm,
                  o.headHeight ? " head" : "", unsigned(o.suppressed));
  }
#endif
  delay(1);
}
