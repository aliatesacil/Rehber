// REHBER çok eksenli kamera: masa prototipi (docs/architecture/COK_EKSENLI_KAMERA.md).
// Separate sketch: does not touch RehberPoc or its NVS settings. Reflash RehberPoc afterwards.
//
// Bench hardware (README.md): AI-Thinker ESP32-CAM (+ ESP32-CAM-MB USB board), an MPU6050 (GY-521) fixed to the
// WRIST part (the bracket's base, not the camera), two SG90 on a pan-tilt bracket:
//   GPIO4   INNER servo: tilt = the PoC drum axis (same pin and LEDC channel 0 as RehberPoc)
//   GPIO13  OUTER servo: roll about the forearm, carries the inner one (free here: no GPS, no microphone)
//   GPIO14/15  I2C (MPU6050 0x68), as RehberPoc
// Servos from their own 5 V supply with a common GND: two SG90 starting together can brown out the ESP32-CAM.
//
// What runs:
//   core 1, 50 Hz task: MPU6050 -> AttitudeFilter -> GimbalAim -> two servo pulses. The only user of I2C.
//   loop(): web page (live camera, lock / release, 0-1-2 axes, servo direction tests, tap the picture to aim),
//           /frame.jpg with a pose tag per frame, /aim (the tap, or scripts/hardware/gimbal_bench_loop.py feeding
//           the OCR's text centre: the same path the server's X-Aim-Center takes), serial commands and a 50 Hz
//           CSV log for recording real wrist motion.
#include <Arduino.h>
#include <WebServer.h>
#include <WiFi.h>
#include <esp_camera.h>
#include <freertos/semphr.h>
#include "../RehberPoc/Config.h"
#include "../RehberPoc/PocBus.h"
#include "../../poc/EspCamBoard.h"
#include "../../poc/ServoDrum.h"   // ServoMap + pulseForDeg: degrees -> pulse width, trims and stops
#include "../../sensors/GimbalAim.h"
#include "GimbalPage.h"

#if REHBER_POC_VOICE
#error "RehberGimbalTest GPIO13'u ikinci servoya verir; mikrofonlu kartta GPIO13 mikrofon saatidir. REHBER_POC_VOICE=0 ile derleyin."
#endif

// ---- bench configuration (override with -D or edit here) ----
#ifndef GIMBAL_AP_PASS
#define GIMBAL_AP_PASS "rehbergimbal"   // the bench's own access point; not a secret (WPA2 needs >= 8 characters)
#endif
#ifndef GIMBAL_STA_SSID
#define GIMBAL_STA_SSID ""              // non-empty: join this network instead (for a remote REHBER server)
#endif
#ifndef GIMBAL_STA_PASS
#define GIMBAL_STA_PASS ""
#endif
#ifndef GIMBAL_OUTER_PIN
#define GIMBAL_OUTER_PIN 13
#endif
// Outer (roll) axis in the MPU6050 chip frame. Chip +Y points toward the hand (REHBER_IMU_TOF_AXIS), so roll about
// the forearm is about +Y; a longer pulse turning the bracket the other way is GIMBAL_OUTER_SIGN -1.
#ifndef GIMBAL_OUTER_AXIS
#define GIMBAL_OUTER_AXIS 0, 1, 0
#endif
#ifndef GIMBAL_OUTER_SIGN
#define GIMBAL_OUTER_SIGN 1
#endif
#ifndef GIMBAL_RANGE_DEG
#define GIMBAL_RANGE_DEG 45
#endif

namespace board = rehber::poc::espcam;
using rehber::sensors::AttitudeFilter;
using rehber::sensors::GimbalAim;
using rehber::sensors::GimbalMountConfig;
using rehber::sensors::Mat3f;
using rehber::sensors::Vec3f;

static_assert(GIMBAL_OUTER_PIN != board::SERVO && GIMBAL_OUTER_PIN != board::I2C_SDA && GIMBAL_OUTER_PIN != board::I2C_SCL,
              "outer servo pin collides with the inner servo or I2C");
static_assert(board::pinFree(GIMBAL_OUTER_PIN), "outer servo pin is used by the camera, PSRAM, flash or UART0");

constexpr uint8_t CH_INNER = 0, CH_OUTER = 1;   // LEDC; the camera XCLK takes channel 7 / timer 3
constexpr uint8_t SERVO_BITS = 16;
constexpr uint32_t PERIOD_MS = 20;              // 50 Hz: the MPU6050 rate in PocBus and the servo frame
constexpr uint32_t IDLE_OFF_MS = 600;           // released and centred this long: stop the pulses (no buzz)
constexpr uint32_t TEST_MS = 1500;
constexpr uint8_t RING = 8;                     // pose tags of the last frames served

// ---- shared state (mtx) ----
SemaphoreHandle_t mtx;
AttitudeFilter att;
GimbalAim aim;
// Only their pulseForDeg() is used (the same mapping, trims and stops as the PoC drum); GimbalAim plans the motion.
rehber::poc::ServoMap servoMap(int8_t sign) {
  rehber::poc::ServoMap m;
  m.sign = sign;
  return m;
}
const rehber::poc::ServoDrum innerMap(servoMap(int8_t(REHBER_POC_DRUM_SIGN)));
const rehber::poc::ServoDrum outerMap(servoMap(int8_t(GIMBAL_OUTER_SIGN)));
poc_hw::Mpu6050 imu;
struct Tag {
  uint32_t id = 0;
  Mat3f camToWorld;
};
Tag ring[RING];
uint32_t nextFrameId = 1;
bool manualOn = false;
uint32_t manualUntil = 0;
float manualOuter = 0, manualInner = 0;
bool freezeServos = false;   // a "read" frame is exposing: hold the pulses
bool recordCsv = false;
uint32_t imuOk = 0, imuFail = 0, frames = 0;
float lastOuterCmd = 0, lastInnerCmd = 0;
bool pulsing = false;
uint32_t idleSince = 0;
bool imuPresent = false, camOk = false;

WebServer web(80);

void servoWriteUs(uint8_t ch, uint16_t us) {
  ledcWriteChannel(ch, us ? uint32_t(us) * ((1u << SERVO_BITS) - 1u) / 20000u : 0u);
}

GimbalMountConfig mountFromConfig() {
  GimbalMountConfig m;
  m.opticalAxis = Vec3f{REHBER_CAM_OPTICAL_AXIS};
  m.imageRight = Vec3f{REHBER_CAM_IMAGE_RIGHT};
  m.innerAxis = Vec3f{REHBER_CAM_DRUM_AXIS};
  m.outerAxis = Vec3f{GIMBAL_OUTER_AXIS};
  m.innerMinDeg = m.outerMinDeg = -float(GIMBAL_RANGE_DEG);
  m.innerMaxDeg = m.outerMaxDeg = float(GIMBAL_RANGE_DEG);
  m.hfovDeg = REHBER_CAM_HFOV_DEG;
  m.vfovDeg = REHBER_CAM_VFOV_DEG;
  return m;
}

// Camera -> world for the angles the servos are actually being driven to (the last pulse written). While a read
// frame is exposing the pulses are frozen but GimbalAim's commands keep moving with the wrist, so a pose tag must
// use these, not aim.cameraToWorld(). Caller holds mtx.
Mat3f heldCameraToWorld() {
  return att.bodyToWorld() * rehber::sensors::gimbalCameraToBody(aim.mount(), lastOuterCmd, lastInnerCmd);
}

// ---- 50 Hz control task (core 1) ----
void controlTask(void*) {
  TickType_t wake = xTaskGetTickCount();
  uint32_t prevUs = micros();
  for (;;) {
    vTaskDelayUntil(&wake, pdMS_TO_TICKS(PERIOD_MS));
    poc_hw::ImuReading r;
    const bool ok = imuPresent && imu.read(r);
    const uint32_t nowUs = micros();
    const float dt = (nowUs - prevUs) * 1e-6f;
    prevUs = nowUs;

    xSemaphoreTake(mtx, portMAX_DELAY);
    if (ok) {
      att.update(Vec3f{float(r.axMg), float(r.ayMg), float(r.azMg)}, Vec3f{r.gxDps, r.gyDps, r.gzDps}, dt);
      ++imuOk;
    } else {
      ++imuFail;
    }
    aim.update(att, dt);
    float o = aim.outerDeg(), i = aim.innerDeg();
    if (manualOn) {
      if (int32_t(millis() - manualUntil) >= 0) {
        manualOn = false;
      } else {
        o = manualOuter;
        i = manualInner;
      }
    }
    const bool freeze = freezeServos;
    const bool centred = !aim.locked() && !manualOn && fabsf(o) < 0.1f && fabsf(i) < 0.1f;
    const float err = aim.errorDeg();
    const bool steady = aim.steady();
    if (!freeze) {
      lastOuterCmd = o;
      lastInnerCmd = i;
    }
    xSemaphoreGive(mtx);

    const uint32_t nowMs = millis();
    if (!centred) idleSince = nowMs;
    const bool wantPulse = !centred || nowMs - idleSince < IDLE_OFF_MS;
    if (!freeze) {
      if (wantPulse) {
        servoWriteUs(CH_INNER, innerMap.pulseForDeg(i));
        servoWriteUs(CH_OUTER, outerMap.pulseForDeg(o));
      } else if (pulsing) {
        servoWriteUs(CH_INNER, 0);
        servoWriteUs(CH_OUTER, 0);
      }
      pulsing = wantPulse;
    }
    if (recordCsv && ok) {
      // t_ms, ax, ay, az [mg], gx, gy, gz [deg/s], outer, inner [deg], err [deg], steady
      Serial.printf("%lu,%d,%d,%d,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%d\n", (unsigned long)nowMs, r.axMg, r.ayMg, r.azMg,
                    r.gxDps, r.gyDps, r.gzDps, o, i, err, steady ? 1 : 0);
    }
  }
}

// ---- camera ----
bool cameraBegin() {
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
  c.frame_size = FRAMESIZE_VGA;   // 640 x 480: a few frames per second over Wi-Fi; same field of view as UXGA
  c.jpeg_quality = 12;
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;
  const bool ok = psramFound() && esp_camera_init(&c) == ESP_OK;
  if (ok) {
    sensor_t* s = esp_camera_sensor_get();
    // OV3660 is horizontally mirrored by default; same switch as RehberPoc (Config.h REHBER_CAM_OV3660_HMIRROR).
    if (s && s->id.PID == OV3660_PID) s->set_hmirror(s, REHBER_CAM_OV3660_HMIRROR);
  }
  return ok;
}

// ---- web ----
void sendJson(const char* body) {
  web.sendHeader("Cache-Control", "no-store");
  web.send(200, "application/json", body);
}

void handleStatus() {
  char b[420];
  xSemaphoreTake(mtx, portMAX_DELAY);
  const Mat3f cw = heldCameraToWorld();
  const Vec3f z{cw.m[0][2], cw.m[1][2], cw.m[2][2]};
  snprintf(b, sizeof b,
           "{\"imu\":%d,\"cam\":%d,\"ready\":%d,\"bias\":%d,\"still\":%d,\"locked\":%d,\"axes\":%u,\"outer\":%.1f,"
           "\"inner\":%.1f,\"err\":%.1f,\"reach\":%d,\"steady\":%d,\"el\":%.1f,\"az\":%.1f,\"manual\":%d,"
           "\"imuOk\":%lu,\"imuFail\":%lu,\"frames\":%lu}",
           imuPresent, camOk, att.ready(), att.biasLearned(), att.still(), aim.locked(), aim.config().axes,
           lastOuterCmd, lastInnerCmd, aim.errorDeg(), aim.reachable(), aim.steady(),
           rehber::sensors::attitude_detail::elevationOf(z), rehber::sensors::attitude_detail::azimuthOf(z), manualOn,
           (unsigned long)imuOk, (unsigned long)imuFail, (unsigned long)frames);
  xSemaphoreGive(mtx);
  sendJson(b);
}

// Returns a short result word for the page / serial.
const char* command(const String& c) {
  xSemaphoreTake(mtx, portMAX_DELAY);
  const char* res = "ok";
  if (c == "lock") {
    res = aim.lock(att) ? "kilitlendi" : "imu-hazir-degil";
  } else if (c == "unlock") {
    aim.unlock();
  } else if (c == "axes0" || c == "axes1" || c == "axes2") {
    GimbalAim::Config cfg = aim.config();
    cfg.axes = uint8_t(c[4] - '0');
    aim.setConfig(cfg);
  } else if (c.startsWith("test")) {   // test_inner+ / test_inner- / test_outer+ / test_outer-
    if (aim.locked()) {
      res = "once-birak";
    } else {
      const bool outer = c.indexOf("outer") >= 0;
      const float v = c.endsWith("-") ? -20.0f : 20.0f;
      manualOuter = outer ? v : 0.0f;
      manualInner = outer ? 0.0f : v;
      manualUntil = millis() + TEST_MS;
      manualOn = true;
    }
  } else {
    res = "bilinmeyen";
  }
  xSemaphoreGive(mtx);
  return res;
}

void handleCmd() {
  char b[64];
  snprintf(b, sizeof b, "{\"result\":\"%s\"}", command(web.arg("c")));
  sendJson(b);
}

// GET /frame.jpg[?steady=1]. steady=1 (the OCR bridge): wait up to 600 ms for GimbalAim::steady(), hold the servo
// pulses, drop the frame already in the buffer and take a fresh one, so the frame was exposed with the pose in its
// tag. Without it (the live view) the newest frame is sent and tagged with the pose at hand-over (~100 ms off).
void handleFrame() {
  if (!camOk) {
    web.send(503, "text/plain", "kamera yok");
    return;
  }
  const bool read = web.arg("steady") == "1";
  bool steady = false;
  if (read) {
    const uint32_t t0 = millis();
    for (;;) {
      xSemaphoreTake(mtx, portMAX_DELAY);
      steady = aim.steady();
      if (steady || millis() - t0 > 600) freezeServos = true;
      xSemaphoreGive(mtx);
      if (freezeServos) break;
      delay(10);
    }
    camera_fb_t* old = esp_camera_fb_get();
    if (old) esp_camera_fb_return(old);
  }
  camera_fb_t* fb = esp_camera_fb_get();
  xSemaphoreTake(mtx, portMAX_DELAY);
  const uint32_t id = nextFrameId++;
  Tag& t = ring[id % RING];
  t.id = id;
  t.camToWorld = heldCameraToWorld();   // before freezeServos is cleared: the pulses the frame was exposed with
  freezeServos = false;
  if (!read) steady = aim.steady();
  const float err = aim.errorDeg();
  ++frames;
  xSemaphoreGive(mtx);
  if (!fb) {
    web.send(503, "text/plain", "kare alinamadi");
    return;
  }
  char idText[12], errText[12];
  snprintf(idText, sizeof idText, "%lu", (unsigned long)id);
  snprintf(errText, sizeof errText, "%.1f", err);
  web.sendHeader("Cache-Control", "no-store");
  web.sendHeader("X-Frame-Id", idText);
  web.sendHeader("X-Steady", steady ? "1" : "0");
  web.sendHeader("X-Aim-Error-Deg", errText);
  web.sendHeader("Access-Control-Expose-Headers", "X-Frame-Id, X-Steady, X-Aim-Error-Deg");
  web.send_P(200, "image/jpeg", reinterpret_cast<const char*>(fb->buf), fb->len);
  esp_camera_fb_return(fb);
}

// GET /aim?f=<frame id>&x=<0..1>&y=<0..1>: aim at that point of that frame (pose tag), and hold it.
void handleAim() {
  const uint32_t id = uint32_t(web.arg("f").toInt());
  const float x = web.arg("x").toFloat(), y = web.arg("y").toFloat();
  const char* res = "kare-yok";
  xSemaphoreTake(mtx, portMAX_DELAY);
  const Tag& t = ring[id % RING];
  if (id != 0 && t.id == id) {
    res = !att.ready() ? "imu-hazir-degil" : (aim.lockOnImagePoint(t.camToWorld, x, y) ? "hedeflendi" : "gecersiz-nokta");
  }
  xSemaphoreGive(mtx);
  char b[64];
  snprintf(b, sizeof b, "{\"result\":\"%s\"}", res);
  sendJson(b);
}

void serialCommands() {
  while (Serial.available()) {
    const char ch = char(Serial.read());
    switch (ch) {
      case 'l': Serial.printf("lock: %s\n", command("lock")); break;
      case 'u': Serial.printf("unlock: %s\n", command("unlock")); break;
      case '0': case '1': case '2': {
        const String c = String("axes") + ch;
        Serial.printf("%s: %s\n", c.c_str(), command(c));
        break;
      }
      case 'i': Serial.printf("test_inner+: %s\n", command("test_inner+")); break;
      case 'o': Serial.printf("test_outer+: %s\n", command("test_outer+")); break;
      case 'r':
        recordCsv = !recordCsv;
        if (recordCsv) Serial.println("t_ms,ax_mg,ay_mg,az_mg,gx_dps,gy_dps,gz_dps,outer_deg,inner_deg,err_deg,steady");
        break;
      case 's': {
        xSemaphoreTake(mtx, portMAX_DELAY);
        Serial.printf("ready=%d bias=%d locked=%d axes=%u outer=%.1f inner=%.1f err=%.1f reach=%d steady=%d imu %lu/%lu\n",
                      att.ready(), att.biasLearned(), aim.locked(), aim.config().axes, lastOuterCmd, lastInnerCmd,
                      aim.errorDeg(), aim.reachable(), aim.steady(), (unsigned long)imuOk, (unsigned long)imuFail);
        xSemaphoreGive(mtx);
        break;
      }
      default: break;
    }
  }
}

void setup() {
  // GPIO12 is the MTDI strapping pin with a 10 k pull-down on the PoC; nothing drives it here.
  Serial.begin(115200);
  mtx = xSemaphoreCreateMutex();
  aim.setMount(mountFromConfig());

  ledcAttachChannel(board::SERVO, 50, SERVO_BITS, CH_INNER);
  ledcAttachChannel(GIMBAL_OUTER_PIN, 50, SERVO_BITS, CH_OUTER);
  servoWriteUs(CH_INNER, innerMap.pulseForDeg(0));   // positions are unknown after power-up: home both
  delay(400);
  servoWriteUs(CH_OUTER, outerMap.pulseForDeg(0));   // one after the other: smaller start-up current peak
  delay(400);

  imuPresent = poc_hw::busBegin(board::I2C_SDA, board::I2C_SCL, 400000) && imu.begin();
  camOk = cameraBegin();
  Serial.printf("RehberGimbalTest: MPU6050 %s, kamera %s\n", imuPresent ? "var" : "YOK", camOk ? "var" : "YOK");

  if (strlen(GIMBAL_STA_SSID) > 0) {
    WiFi.mode(WIFI_STA);
    WiFi.begin(GIMBAL_STA_SSID, GIMBAL_STA_PASS);
    for (uint32_t t0 = millis(); WiFi.status() != WL_CONNECTED && millis() - t0 < 15000;) delay(200);
    Serial.printf("Wi-Fi: %s  http://%s/\n", WiFi.status() == WL_CONNECTED ? "bagli" : "BAGLANAMADI",
                  WiFi.localIP().toString().c_str());
  } else {
    char ap[24];
    snprintf(ap, sizeof ap, "rehber-gimbal-%04X", uint16_t(ESP.getEfuseMac() & 0xFFFF));
    WiFi.mode(WIFI_AP);
    WiFi.softAP(ap, GIMBAL_AP_PASS);
    Serial.printf("Erisim noktasi %s (parola %s): http://%s/\n", ap, GIMBAL_AP_PASS, WiFi.softAPIP().toString().c_str());
  }
  WiFi.setSleep(false);

  web.on("/", [] { web.send_P(200, "text/html; charset=utf-8", kGimbalPage); });
  web.on("/status", handleStatus);
  web.on("/cmd", handleCmd);
  web.on("/frame.jpg", handleFrame);
  web.on("/aim", handleAim);
  web.begin();

  // Higher priority than loop() (1): a frame being sent never delays a servo update.
  xTaskCreatePinnedToCore(controlTask, "gimbal", 4096, nullptr, 5, nullptr, 1);
  Serial.println("Komutlar: l kilitle, u birak, 0/1/2 eksen, i/o servo yon testi, r CSV kaydi, s durum");
  Serial.println("Ilk 2 s bilegi kipirdatmadan tut: jiroskop sapmasi ogreniliyor.");
}

void loop() {
  web.handleClient();
  serialCommands();
  delay(2);
}
