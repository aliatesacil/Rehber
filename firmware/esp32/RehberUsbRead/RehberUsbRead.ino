// RehberUsbRead: bench read loop over the USB cable, no WiFi. AI-Thinker ESP32-CAM on an ESP32-CAM-MB (CH340).
// The laptop side is scripts/hardware/usb_read_bridge.py; protocol in README.md. UART0, 1 500 000 baud 8N1.
//   device -> host  "#..."\n                                  text line (ASCII)
//                   "#BTN READ|LIGHT|STOP"\n                  optional GPIO13 tactile button (to GND)
//                   "RFRM" u32 len, JPEG                       live preview (VGA), may be dropped
//                   "RIMG" u32 id, u32 len, u32 crc32, JPEG    read frame (UXGA), answers "READ <id> [F<0..255>]"
//   host -> device  "READ <id>"\n | "READ <id> F<0..255>"\n    capture one read frame (optional GPIO4 flash PWM)
//                   "LIVE 0"\n | "LIVE 1"\n                    preview off / on
//                   "FLASH <0..255>"\n                         built-in GPIO4 white LED fill (thermal-capped)
//                   "BEACON 0|1"\n                             walking dark-visibility LED blink (60 ms / 1 s)
//                   "NIGHT 0|1"\n                              low-light sensor profile (AEC2 + gain ceiling)
//                   "AE <-2..2>"\n, "WB <0..4>"\n              exposure bias / white-balance mode
//                   "MIRROR 0|1"\n, "FLIP 0|1"\n               sensor left-right mirror / upside-down; "#ORIENT ..."
//                   "CAP"\n                                    prints board capabilities ("#CAP ...")
//                   "RTXT" u32 id, u32 len, u32 crc32, UTF-8   the answer for read <id>; acked with "#TXT <id> ..."
// All integers little-endian; crc32 is the zlib/IEEE CRC (esp_rom_crc32_le(0, ...) == zlib.crc32).
#include <Arduino.h>
#include "esp_camera.h"
#include "esp_rom_crc.h"
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/semphr.h>
#include <esp_heap_caps.h>
#include <jpeg_decoder.h>   // esp_jpeg, a dependency of esp32-camera inside the core (as RehberPoc/PocCamera.cpp)
#include "../../poc/SensorGain.h"
#include "../../poc/UsbBenchControl.h"

// The CH340 on the ESP32-CAM-MB has no flow control here: at 2 Mbaud it dropped bytes (27 of 30 reads bad,
// 8 Dec 2026); 1.5 Mbaud and 921600 were clean (30/30 each). The bridge's --baud must match.
#ifndef REHBER_USB_BAUD
#define REHBER_USB_BAUD 1500000
#endif

// OV3660 on this ESP32-CAM: with the driver's default (mirror bits clear) the picture comes out mirrored left-right;
// printed "NUMARASI" was read as "IZARAMUN" (8 Dec 2026). 1 turns the sensor's mirror on, which puts it right.
// Only applied to the OV3660: the OV2640's default is already the right way round.
#ifndef REHBER_USB_HMIRROR
#define REHBER_USB_HMIRROR 1
#endif

// Built-in AI-Thinker ESP32-CAM LEDs and optional external push-button on free GPIO13 (to GND).
// GPIO0 is camera XCLK and MUST NOT be used as a button while the camera runs.
#ifndef REHBER_USB_FLASH_PIN
#define REHBER_USB_FLASH_PIN 4
#endif
#ifndef REHBER_USB_STATUS_LED
#define REHBER_USB_STATUS_LED 33
#endif
#ifndef REHBER_USB_BTN_PIN
#define REHBER_USB_BTN_PIN 13
#endif

namespace {
constexpr uint32_t kBaud = REHBER_USB_BAUD;
constexpr framesize_t kReadSize = FRAMESIZE_UXGA, kLiveSize = FRAMESIZE_VGA;   // as RehberPoc: UXGA for small print
constexpr size_t kMaxText = 2048, kMinJpeg = 2500, kMaxJpeg = 512 * 1024;
// LEDC channel 4 for the flash. Core 3.x picks the timer itself (the first free one); the camera's XCLK is set up by
// esp32-camera on channel 0 / timer 0 in the low-speed group, so they cannot share a timer.
constexpr uint8_t kFlashCh = 4;
constexpr uint32_t kFlashHz = 5000;
constexpr uint8_t kFlashBits = 8;
// The button and the beacon run in their own task: loop() blocks for 0.1-2 s while it writes a preview or read frame
// over the cable, and a 35 ms debounce, a 360 ms double tap or a 60 ms beacon pulse cannot be sampled from there.
constexpr uint32_t kBenchIoMs = 5;

bool camOk = false, live = true, nightMode = false;
framesize_t size = FRAMESIZE_INVALID;
uint8_t flashNow = 0;            // ledMtx
uint16_t sensorPid = 0;
int bootGainCeiling = -1, bootAec2 = 0;   // sensor defaults right after init (NIGHT 0 restores them)
volatile uint32_t statusLedOffMs = 0;
rehber::poc::bench::FlashGuard flashGuard;   // ledMtx
rehber::poc::bench::BenchButton benchBtn;    // bench IO task only
SemaphoreHandle_t ledMtx = nullptr;   // GPIO4 LED + flashGuard: held by a capture for its whole flash sequence
QueueHandle_t btnQ = nullptr;         // button events; only loop() writes to Serial, between frames
volatile bool thermalCut = false;     // the bench IO task saw the thermal guard cut the torch

// ledMtx held.
void setFlashRaw(uint8_t duty) {
  if (duty == flashNow) return;
  flashNow = duty;
  ledcWriteChannel(kFlashCh, duty);
}

// ledMtx held. Smooth ramp avoids photophobia shock for low-vision users and softens power rails on USB.
void rampFlash(uint8_t target, uint16_t durationMs = 110) {
  const int start = flashNow;
  const int delta = int(target) - start;
  if (delta == 0) return;
  constexpr int kSteps = 10;
  const uint16_t stepMs = durationMs / kSteps;
  for (int i = 1; i <= kSteps; ++i) {
    setFlashRaw(uint8_t(start + (delta * i) / kSteps));
    if (stepMs) delay(stepMs);
  }
}

void pulseStatusLed(uint32_t ms) {
  digitalWrite(REHBER_USB_STATUS_LED, LOW);   // active-low red LED on AI-Thinker ESP32-CAM
  statusLedOffMs = millis() + ms;
}

// Low-light profile. The gain ceiling is sensor specific (SensorGain.h): the OV3660 on this board takes the raw
// 10-bit ceiling (31x on, its own 15.5x default off); GAINCEILING_32X / _4X would have meant 4/16x and 1/16x there.
void applyNight(bool on) {
  nightMode = on;
  sensor_t* s = esp_camera_sensor_get();
  if (!s) return;
  namespace cg = rehber::poc::camgain;
  const int ceiling = on ? cg::boostCeiling(sensorPid, bootGainCeiling) : cg::normalCeiling(sensorPid, bootGainCeiling);
  s->set_aec2(s, on ? 1 : bootAec2);
  s->set_gainceiling(s, gainceiling_t(ceiling));
  s->set_ae_level(s, on ? 1 : 0);
  s->set_awb_gain(s, 1);
  Serial.printf("#NIGHT %d gain=0x%x\n", on ? 1 : 0, unsigned(ceiling));
}

void printCap() {
  Serial.printf("#CAP flash=1 night=1 beacon=1 btn=%d pid=0x%x\n", REHBER_USB_BTN_PIN, unsigned(sensorPid));
}

bool initCamera() {
  camera_config_t c{};
  c.pin_pwdn = 32;  c.pin_reset = -1; c.pin_xclk = 0;
  c.pin_sccb_sda = 26; c.pin_sccb_scl = 27;
  c.pin_d7 = 35; c.pin_d6 = 34; c.pin_d5 = 39; c.pin_d4 = 36;
  c.pin_d3 = 21; c.pin_d2 = 19; c.pin_d1 = 18; c.pin_d0 = 5;
  c.pin_vsync = 25; c.pin_href = 23; c.pin_pclk = 22;
  c.xclk_freq_hz = 20000000;
  c.ledc_timer = LEDC_TIMER_0; c.ledc_channel = LEDC_CHANNEL_0;
  c.pixel_format = PIXFORMAT_JPEG;
  c.frame_size = kReadSize;   // buffers sized for the largest frame; the preview switches down
  c.jpeg_quality = 12;
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;
  if (!psramFound() || esp_camera_init(&c) != ESP_OK) return false;
  size = kReadSize;
  sensor_t* s = esp_camera_sensor_get();
  sensorPid = s ? uint16_t(s->id.PID) : 0u;
  Serial.printf("#sensor PID 0x%x\n", unsigned(sensorPid));
  if (s) {
    bootGainCeiling = int(s->status.gainceiling);   // OV3660: read back from 0x3A18/19 by the driver
    bootAec2 = int(s->status.aec2);
  }
  if (s && s->id.PID == OV3660_PID) s->set_hmirror(s, REHBER_USB_HMIRROR);
  if (s) s->set_awb_gain(s, 1);
  return true;
}

void printOrient() {
  sensor_t* s = esp_camera_sensor_get();
  if (s) Serial.printf("#ORIENT mirror=%d flip=%d\n", s->status.hmirror, s->status.vflip);
}

// The first frames after a size switch may still be of the old size or torn: drop two (as PocCamera.cpp).
bool useSize(framesize_t fs) {
  if (size == fs) return true;
  sensor_t* s = esp_camera_sensor_get();
  size = FRAMESIZE_INVALID;
  if (!s || s->set_framesize(s, fs) != 0) return false;
  size = fs;
  for (int i = 0; i < 2; ++i) {
    camera_fb_t* fb = esp_camera_fb_get();
    if (fb) esp_camera_fb_return(fb);
  }
  return true;
}

void putU32(uint8_t* p, uint32_t v) { p[0] = v; p[1] = v >> 8; p[2] = v >> 16; p[3] = v >> 24; }
uint32_t getU32(const uint8_t* p) { return p[0] | uint32_t(p[1]) << 8 | uint32_t(p[2]) << 16 | uint32_t(p[3]) << 24; }

// 1/8-scale RGB888 of a UXGA frame, allocated once in PSRAM: the mean luma that FlashSettle watches.
constexpr size_t kRgbCap = size_t(1600 / 8 + 1) * size_t(1200 / 8 + 1) * 3u;
uint8_t* rgb8 = nullptr;

int meanLuma(const camera_fb_t* fb) {
  if (!fb || fb->format != PIXFORMAT_JPEG) return -1;
  if (size_t(fb->width / 8 + 1) * size_t(fb->height / 8 + 1) * 3u > kRgbCap) return -1;
  if (!rgb8) rgb8 = static_cast<uint8_t*>(heap_caps_malloc(kRgbCap, MALLOC_CAP_SPIRAM));
  if (!rgb8) return -1;
  esp_jpeg_image_cfg_t cfg{};
  cfg.indata = fb->buf;
  cfg.indata_size = fb->len;
  cfg.outbuf = rgb8;
  cfg.outbuf_size = kRgbCap;
  cfg.out_format = JPEG_IMAGE_FORMAT_RGB888;
  cfg.out_scale = JPEG_IMAGE_SCALE_1_8;
  esp_jpeg_image_output_t out{};
  if (esp_jpeg_decode(&cfg, &out) != ESP_OK || out.width == 0 || out.height == 0) return -1;
  const size_t n = size_t(out.width) * out.height;
  uint64_t sum = 0;
  for (size_t i = 0; i < n; ++i) sum += uint32_t(rgb8[3 * i]) + 2u * rgb8[3 * i + 1] + rgb8[3 * i + 2];
  return int(sum / (4u * n));
}

bool validJpeg(const camera_fb_t* fb) {
  return fb && fb->format == PIXFORMAT_JPEG && fb->len >= kMinJpeg && fb->len <= kMaxJpeg &&
         fb->buf[0] == 0xFF && fb->buf[1] == 0xD8;
}

void sendLive() {
  if (!useSize(kLiveSize)) return;
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) return;
  uint8_t hdr[8] = {'R', 'F', 'R', 'M'};
  putU32(hdr + 4, fb->len);
  Serial.write(hdr, sizeof hdr);
  Serial.write(fb->buf, fb->len);
  esp_camera_fb_return(fb);
}

void doRead(uint32_t id, int flashReq = -1) {
  if (!camOk || !useSize(kReadSize)) { Serial.printf("#READ %lu fail camera\n", (unsigned long)id); return; }
  pulseStatusLed(400);
  // The capture owns the LED until the frame is taken: no beacon pulse lands in the read frame, and afterwards the
  // LED goes back to the torch (if one is on), never to whatever beacon phase it happened to be in.
  xSemaphoreTake(ledMtx, portMAX_DELAY);
  const uint8_t restore = flashGuard.torchOn() ? flashGuard.torchDuty() : uint8_t(0);
  const uint8_t shot = flashReq > 0 ? flashGuard.shotDuty(uint8_t(flashReq > 255 ? 255 : flashReq), millis()) : 0;
  const uint32_t shotStart = millis();
  camera_fb_t* fb = nullptr;
  rehber::poc::bench::FlashSettle settle;
  int settleLuma = -1;
  if (shot > 0) {
    // With the LED on, the first frames are blown out until the AEC catches up (UsbBenchControl.h FlashSettle):
    // measure each frame and send the first steady one.
    rampFlash(shot, 100);
    settle.start(millis());
    for (;;) {
      camera_fb_t* f = esp_camera_fb_get();
      if (!f) break;
      settleLuma = meanLuma(f);
      if (settle.settled(settleLuma, millis())) {
        fb = f;
        break;
      }
      esp_camera_fb_return(f);
    }
    rampFlash(restore, 80);
    flashGuard.noteShot(shot, millis() - shotStart, millis());   // counts toward the LED's heat budget
  } else {
    setFlashRaw(restore);
    fb = esp_camera_fb_get();   // GRAB_LATEST: the first buffer may be from before the request
    if (fb) esp_camera_fb_return(fb);
    fb = esp_camera_fb_get();
  }
  const uint32_t shotMs = millis() - shotStart;
  xSemaphoreGive(ledMtx);
  if (flashReq > 0 && shot == 0) Serial.println("#FLASH 0 cooling");   // asked for a flash, the LED is cooling down
  if (!validJpeg(fb)) {
    Serial.printf("#READ %lu fail frame %u\n", (unsigned long)id, fb ? unsigned(fb->len) : 0u);
    if (fb) esp_camera_fb_return(fb);
    return;
  }
  uint8_t hdr[16] = {'R', 'I', 'M', 'G'};
  putU32(hdr + 4, id);
  putU32(hdr + 8, fb->len);
  putU32(hdr + 12, esp_rom_crc32_le(0, fb->buf, fb->len));
  Serial.write(hdr, sizeof hdr);
  Serial.write(fb->buf, fb->len);
  if (shot > 0) {
    Serial.printf("\n#READ %lu sent %u B %ux%u flash=%u settle=%lums frames=%d luma=%d%s\n", (unsigned long)id,
                  unsigned(fb->len), fb->width, fb->height, unsigned(shot), (unsigned long)shotMs, settle.frames(),
                  settleLuma, settle.timedOut() ? " timeout" : "");
  } else {
    Serial.printf("\n#READ %lu sent %u B %ux%u\n", (unsigned long)id, unsigned(fb->len), fb->width, fb->height);
  }
  esp_camera_fb_return(fb);
}

// ---- host -> device parser: text lines, or an RTXT frame when a message starts with "RTXT" ----
uint8_t rx[16 + kMaxText];
size_t rxLen = 0;

void onLine(const char* line) {
  unsigned long id = 0;
  int val = 0;
  if (sscanf(line, "READ %lu F%d", &id, &val) == 2) doRead(uint32_t(id), val);
  else if (sscanf(line, "READ %lu", &id) == 1) doRead(uint32_t(id), -1);
  else if (!strcmp(line, "LIVE 0")) { live = false; Serial.println("#LIVE 0"); }
  else if (!strcmp(line, "LIVE 1")) { live = true; Serial.println("#LIVE 1"); }
  else if (sscanf(line, "FLASH %d", &val) == 1) {
    const uint8_t d = uint8_t(val < 0 ? 0 : val > 255 ? 255 : val);   // FlashGuard caps a torch at kFlashSoftCap
    xSemaphoreTake(ledMtx, portMAX_DELAY);
    flashGuard.setTorch(d, millis());
    const uint8_t now = flashGuard.torchDuty();
    rampFlash(now, 110);
    xSemaphoreGive(ledMtx);
    Serial.printf("#FLASH %u\n", unsigned(now));
  } else if (!strcmp(line, "BEACON 0") || !strcmp(line, "BEACON 1")) {
    xSemaphoreTake(ledMtx, portMAX_DELAY);
    flashGuard.setBeacon(line[7] == '1', millis());
    const bool on = flashGuard.beaconOn();
    xSemaphoreGive(ledMtx);
    Serial.printf("#BEACON %d\n", on ? 1 : 0);
  } else if (camOk && (!strcmp(line, "NIGHT 0") || !strcmp(line, "NIGHT 1"))) {
    applyNight(line[6] == '1');
  } else if (camOk && sscanf(line, "AE %d", &val) == 1 && val >= -2 && val <= 2) {
    sensor_t* s = esp_camera_sensor_get();
    if (s) s->set_ae_level(s, val);
    Serial.printf("#AE %d\n", val);
  } else if (camOk && sscanf(line, "WB %d", &val) == 1 && val >= 0 && val <= 4) {
    sensor_t* s = esp_camera_sensor_get();
    if (s) {
      s->set_whitebal(s, 1);
      s->set_awb_gain(s, 1);
      s->set_wb_mode(s, val);
    }
    Serial.printf("#WB %d\n", val);
  } else if (!strcmp(line, "CAP")) {
    printCap();
  } else if (camOk && (!strcmp(line, "MIRROR 0") || !strcmp(line, "MIRROR 1"))) {
    sensor_t* s = esp_camera_sensor_get();
    s->set_hmirror(s, line[7] == '1');
    printOrient();
  } else if (camOk && (!strcmp(line, "FLIP 0") || !strcmp(line, "FLIP 1"))) {
    sensor_t* s = esp_camera_sensor_get();
    s->set_vflip(s, line[5] == '1');
    printOrient();
  }
  else if (line[0]) Serial.println("#? unknown command");
}

void onText(uint32_t id, const uint8_t* text, size_t len, uint32_t crc) {
  if (esp_rom_crc32_le(0, text, len) != crc) { Serial.printf("#TXT %lu bad crc\n", (unsigned long)id); return; }
  // On the bench the answer is acknowledged with a short red LED blink; in RehberPoc speaker/haptics take over.
  pulseStatusLed(120);
  Serial.printf("#TXT %lu ok %u B crc %08lx\n", (unsigned long)id, unsigned(len), (unsigned long)crc);
}

void pollHost() {
  while (Serial.available()) {
    if (rxLen >= sizeof rx) rxLen = 0;   // overflow: drop and resync
    rx[rxLen++] = uint8_t(Serial.read());
    const bool framed = rxLen >= 4 ? !memcmp(rx, "RTXT", 4) : !memcmp(rx, "RTXT", rxLen);
    if (framed) {
      if (rxLen < 16) continue;
      const uint32_t id = getU32(rx + 4), len = getU32(rx + 8);
      if (len > kMaxText) { Serial.printf("#TXT %lu too long %lu\n", (unsigned long)id, (unsigned long)len); rxLen = 0; continue; }
      if (rxLen < 16 + len) continue;
      onText(id, rx + 16, len, getU32(rx + 12));
      rxLen = 0;
    } else if (rx[rxLen - 1] == '\n') {
      rx[rxLen - 1] = 0;
      if (rxLen >= 2 && rx[rxLen - 2] == '\r') rx[rxLen - 2] = 0;
      onLine(reinterpret_cast<const char*>(rx));
      rxLen = 0;
    }
  }
}
// Own task, every kBenchIoMs: status LED timeout, torch thermal guard and beacon pulse (when no capture holds the
// LED), button sampling. It never writes to Serial: a "#BTN" line in the middle of a JPEG would break the framing.
void benchIoTask(void*) {
  using rehber::poc::bench::BenchBtnEvent;
  TickType_t last = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&last, pdMS_TO_TICKS(kBenchIoMs));
    const uint32_t now = millis();
    const uint32_t off = statusLedOffMs;
    if (off && int32_t(now - off) >= 0) {
      statusLedOffMs = 0;
      digitalWrite(REHBER_USB_STATUS_LED, HIGH);
    }
    if (xSemaphoreTake(ledMtx, 0) == pdTRUE) {
      bool timedOut = false;
      setFlashRaw(flashGuard.pollIdle(now, &timedOut));
      xSemaphoreGive(ledMtx);
      if (timedOut) thermalCut = true;
    }
    const BenchBtnEvent ev = benchBtn.update(digitalRead(REHBER_USB_BTN_PIN) == LOW, now);
    if (ev != BenchBtnEvent::None) {
      const uint8_t e = uint8_t(ev);
      xQueueSend(btnQ, &e, 0);   // queue full: the oldest presses are kept, this one is dropped
    }
  }
}

// loop() only: report what the bench IO task saw.
void reportBenchIo() {
  using rehber::poc::bench::BenchBtnEvent;
  if (thermalCut) {
    thermalCut = false;
    Serial.println("#FLASH 0 thermal");
  }
  uint8_t e = 0;
  while (xQueueReceive(btnQ, &e, 0) == pdTRUE) {
    const BenchBtnEvent ev = BenchBtnEvent(e);
    if (ev == BenchBtnEvent::Read) Serial.println("#BTN READ");
    else if (ev == BenchBtnEvent::Light) Serial.println("#BTN LIGHT");
    else if (ev == BenchBtnEvent::Stop) Serial.println("#BTN STOP");
  }
}
}  // namespace

void setup() {
  pinMode(REHBER_USB_STATUS_LED, OUTPUT);
  digitalWrite(REHBER_USB_STATUS_LED, HIGH);   // off (active-low)
  pinMode(REHBER_USB_BTN_PIN, INPUT_PULLUP);
  ledcAttachChannel(REHBER_USB_FLASH_PIN, kFlashHz, kFlashBits, kFlashCh);
  ledcWriteChannel(kFlashCh, 0);
  ledMtx = xSemaphoreCreateMutex();
  btnQ = xQueueCreate(8, sizeof(uint8_t));
  // Core 0 (loop() runs on core 1), above loop()'s priority so a frame write never starves it.
  xTaskCreatePinnedToCore(benchIoTask, "benchio", 3072, nullptr, 2, nullptr, 0);
  Serial.setRxBufferSize(4096);   // a whole RTXT answer fits while a preview frame is being written
  Serial.setTxBufferSize(16384);
  Serial.begin(kBaud);
  delay(200);
  Serial.printf("\n#RehberUsbRead psram=%d\n", psramFound());
  camOk = initCamera();
  if (camOk) {
    printOrient();
    printCap();
  }
  Serial.println(camOk ? "#ready" : "#camera init failed");
}

void loop() {
  pollHost();
  reportBenchIo();
  if (camOk && live) sendLive();
  else delay(5);
}
