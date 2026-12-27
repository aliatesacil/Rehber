#include "PocCamera.h"
#include "PocBoard.h"
#include <WiFi.h>
#include <esp_camera.h>
#include <esp_heap_caps.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/semphr.h>
#include <jpeg_decoder.h>   // esp_jpeg, a dependency of esp32-camera inside the core
// The core builds with -Os; the probe's Huffman loop runs ~250 000 times per UXGA frame.
#pragma GCC push_options
#pragma GCC optimize("O2")
#include "../../poc/FrameSharpness.h"
#pragma GCC pop_options
#include "../../system/FastReadPipeline.h"
#include "../../poc/ExposureSettle.h"
#include "../../poc/SensorGain.h"
#include "../../poc/ShutterGate.h"
#include "Config.h"
#include "PocSettings.h"
#include "PocUpdate.h"

namespace poc_cam {
namespace {
using rehber::poc::ReadResult;
using rehber::poc::UploadTarget;
namespace agent = rehber::poc::agent;

enum class Job : uint8_t { Preview = 0, Capture, Agent, AgentText, Resume, ScanFrame, Glass, Ping, Live, Update, Route };
struct JobMsg {
  Job kind;
  UploadTarget target;   // Capture
  bool lowLight;         // Capture: CapturePlan asked for low-light boost (dim scene)
  bool light;            // Capture: ... and for the reading light (module watch)
  uint8_t index;         // ScanFrame: slot; Glass: number of frames
  uint32_t gen;          // cancel() generation when queued
  uint8_t* pcm;          // Agent (owned by the job)
  size_t pcmLen;
  char* glassHdr;        // Glass (owned by the job, PSRAM): X-Glass-Pose value, NUL, X-Glass-Camera value, NUL
  Meta meta;
  union {
    char text[poc_net::kAgentTextMax + 1];   // AgentText (no microphone: the agent menu's question)
    struct {
      int32_t latE7, lonE7;
      uint16_t accM;
      bool again;
    } from;                                  // Route
  };
};

constexpr size_t kMaxJpeg = 512 * 1024, kMinJpeg = 2500, kMaxAps = 8;
// Reads and looks: UXGA for small print. Scan frames: SVGA, the OV2640's 2x-binned full-field mode (same view as
// UXGA, ~1/4 of the bytes, about 30-90 kB at quality 12 on a floor, not measured), so three fit in the 600 KiB body.
constexpr framesize_t kReadSize = FRAMESIZE_UXGA, kScanSize = FRAMESIZE_SVGA;
// 1/8-scale RGB888 of the largest frame (UXGA): the preview buffer is allocated once at this size.
constexpr size_t kRgbCap = size_t(1600 / 8 + 1) * size_t(1200 / 8 + 1) * 3u;
QueueHandle_t jobs_ = nullptr, results_ = nullptr;
SemaphoreHandle_t camMtx_ = nullptr;   // frame grabs, esp_camera_init / deinit
volatile uint32_t gen_ = 0;            // cancel() bumps it; jobs from an older generation are dropped
volatile uint32_t runGen_ = 0;         // generation of the job running now
bool camOk_ = false;                   // guarded by camMtx_
uint16_t sensorPid_ = 0;               // camMtx_: sensor PID from the last init
int bootGainCeiling_ = -1;             // camMtx_: sensor->status.gainceiling right after the last init
int bootAec2_ = 0;                     // camMtx_: sensor->status.aec2 right after the last init
framesize_t size_ = FRAMESIZE_INVALID;  // sensor output size now (camMtx_); INVALID = unknown, set it again
bool needInit_ = false;                // camera was taken down for the microphone, was silent, or did not start
bool silent_ = false;                  // camMtx_: the last frame did not come within kSilentMs
constexpr uint32_t kSilentMs = 1500;   // UXGA frames come every 70-500 ms
volatile bool micHold_ = false;        // the microphone owns I2S0 right now
volatile bool parked_ = false;         // SOS survival mode: the camera stays off until unpark()
#define CAMERA_STANDBY (REHBER_BOARD_V13 && !REHBER_BOARD_V14)   // v14 switches the sensor's supplies instead
bool standby_ = false;                 // guarded by camMtx_: the driver runs, the sensor sends no frames
bool cameraUp() { return camOk_ && !standby_; }
volatile bool running_ = false;        // a job (not SOS) is being processed
uint8_t* rgb_ = nullptr;               // 1/8-scale RGB888 preview for the mean luma (esp_jpeg path only)
rehber::poc::ShutterGate shutter_;     // noteMotion() on the loop task, waitForStill() on this one
char turn_[poc_net::kTurnLen + 1] = {};   // last agent turn, single use by the next Look capture (task only)
// Floor-scan frames (task only: written by ScanFrame jobs, sent and freed by the Glass job). discardScan() on the
// loop task only raises scanDrop_; the task frees the slots between jobs.
uint8_t* scan_[kScanSlots] = {};
size_t scanLen_[kScanSlots] = {};
volatile bool scanDrop_ = false;

// SOS: one slot instead of a queue entry, so a full job queue can never hold it back.
portMUX_TYPE sosMux_ = portMUX_INITIALIZER_UNLOCKED;
volatile bool sosPending_ = false;
SosInfo sosInfo_{};
Meta sosMeta_{};

bool cancelled() { return runGen_ != gen_; }
bool sosWaits() { return sosPending_; }

void post(const Result& r) {
  if (xQueueSend(results_, &r, pdMS_TO_TICKS(200)) == pdTRUE) return;
  if (r.mp3) heap_caps_free(r.mp3);
  if (r.route) heap_caps_free(r.route);
}

Result blank(ResultKind k) {
  Result r{};
  r.kind = k;
  r.gen = runGen_;
  r.answer = ReadResult::Ok;
  r.sos = agent::SosResult::Failed;
  r.live = agent::LiveStatus::Unknown;
  return r;
}

#if REHBER_BOARD_V14
uint32_t camOffMs_ = 0;   // the supplies were switched off (0: at power-on)
void cameraOff() {        // nothing may feed the sensor through its signal wires once its supplies are gone
  for (const uint8_t p : poc_board::CAMERA_PINS) pinMode(p, INPUT);
  for (const uint8_t p : {poc_board::CAM_SDA, poc_board::CAM_SCL}) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }
  digitalWrite(poc_board::CAM_PWR, LOW);
  camOffMs_ = millis();
}
#endif

bool initCamera() {
  camera_config_t c{};
#if REHBER_BOARD_V13
  c.ledc_channel = LEDC_CHANNEL_7;
  c.ledc_timer = LEDC_TIMER_3;
  c.pin_pwdn = -1;
  c.pin_reset = -1;
  c.pin_xclk = poc_board::CAM_XCLK;
  c.pin_sccb_sda = poc_board::CAM_SDA;
  c.pin_sccb_scl = poc_board::CAM_SCL;
  c.pin_d7 = poc_board::CAM_D7;
  c.pin_d6 = poc_board::CAM_D6;
  c.pin_d5 = poc_board::CAM_D5;
  c.pin_d4 = poc_board::CAM_D4;
  c.pin_d3 = poc_board::CAM_D3;
  c.pin_d2 = poc_board::CAM_D2;
  c.pin_d1 = poc_board::CAM_D1;
  c.pin_d0 = poc_board::CAM_D0;
  c.pin_vsync = poc_board::CAM_VSYNC;
  c.pin_href = poc_board::CAM_HREF;
  c.pin_pclk = poc_board::CAM_PCLK;
#if REHBER_BOARD_V14
  // OV5640 DS 2.03 section 2.7: the supplies, then RESETB, then >= 20 ms before the first command. AnaKart14.h: the waits.
  if (digitalRead(poc_board::CAM_PWR) == LOW) {
    const uint32_t off = millis() - camOffMs_;
    if (off < poc_board::CAM_OFF_MS) vTaskDelay(pdMS_TO_TICKS(poc_board::CAM_OFF_MS - off));
    pinMode(poc_board::CAM_SDA, INPUT);
    pinMode(poc_board::CAM_SCL, INPUT);
    digitalWrite(poc_board::CAM_PWR, HIGH);
    vTaskDelay(pdMS_TO_TICKS(poc_board::CAM_ON_MS));
  }
#endif
#else
  // AI-Thinker ESP32-CAM (the pins EspCamBoard.h reserves). XCLK on LEDC channel 7 / timer 3,
  // away from the servo, ERM and audio channels 0..2 (timers 0..2).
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
#endif
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG;
  c.frame_size = FRAMESIZE_UXGA;   // 1600 x 1200 for small print
  c.jpeg_quality = 12;
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;
  const bool ok = psramFound() && esp_camera_init(&c) == ESP_OK;
  if (ok) {
    sensor_t* s = esp_camera_sensor_get();
    if (s && s->id.PID == OV3660_PID) s->set_hmirror(s, REHBER_CAM_OV3660_HMIRROR);
#if REHBER_BOARD_V14
    if (s && s->id.PID == OV5640_PID) {
      s->set_hmirror(s, rehber::poc::anakart14::CAM_HMIRROR);
      s->set_vflip(s, rehber::poc::anakart14::CAM_VFLIP);
      s->set_reg(s, 0x3031, 0x08, 0x08);   // the core's 1.5 V comes from the board: the sensor's own regulator is bypassed
      s->set_reg(s, 0x302C, 0xC0, 0x00);   // weakest output drive: a 30 mm cable beside a satellite receiver
    }
#endif
    // The sensor's own gain ceiling right after init (OV3660: read back from 0x3A18/19) is what a dim capture
    // restores; a re-init after the microphone resets the sensor, so it is read again here.
    if (s) {
      sensorPid_ = uint16_t(s->id.PID);
      bootGainCeiling_ = int(s->status.gainceiling);
      bootAec2_ = int(s->status.aec2);
    }
  }
  size_ = ok ? kReadSize : FRAMESIZE_INVALID;
#if REHBER_BOARD_V14
  if (!ok) cameraOff();
#endif
  return ok;
}

// camMtx_ held. Dim-scene boost for one capture, undone right after it so previews and floor-scan frames are never
// taken with the boosted exposure. The gain ceiling value depends on the sensor (SensorGain.h): an OV3660 takes the
// raw 10-bit ceiling, so the GAINCEILING_* enum would starve its auto exposure instead of helping it.
void applyLowLight(bool on) {
  sensor_t* s = esp_camera_sensor_get();
  if (!s) return;
  namespace cg = rehber::poc::camgain;
  s->set_aec2(s, on ? 1 : bootAec2_);
  s->set_gainceiling(s, gainceiling_t(on ? cg::boostCeiling(sensorPid_, bootGainCeiling_)
                                         : cg::normalCeiling(sensorPid_, bootGainCeiling_)));
  s->set_ae_level(s, on ? 1 : 0);
}

// camMtx_ held. The next frame; nullptr when an SOS waits or the camera stays silent. The driver alone would hold this task
// for 4 s, and this task also sends the SOS. What is left: a frame lies ready, but it is a damaged JPEG. The driver throws it
// away and waits for the next good one inside its own call, at most those 4 s; an SOS given just then waits that long. Its
// public functions have no way out of that wait (esp32-camera, cam_hal.c cam_take()). stoppable: STOP and the runtime's
// time limit end it too. No frame for kSilentMs: the next camera job starts the sensor again (resumeCamera()).
camera_fb_t* nextFrame(bool stoppable = false) {
  for (const uint32_t t0 = millis();; vTaskDelay(pdMS_TO_TICKS(2))) {
    const uint32_t waited = millis() - t0;
    if (sosWaits() || waited >= 4000 || (stoppable && cancelled())) {
      if (waited >= kSilentMs) silent_ = true;   // a job that ends sooner says nothing about the camera
      return nullptr;
    }
    if (esp_camera_available_frames()) {
      camera_fb_t* fb = esp_camera_fb_get();
      silent_ = !fb;
      return fb;
    }
  }
}

void cameraDown() {   // camMtx_ held
  esp_camera_deinit();
  camOk_ = standby_ = silent_ = false;
  needInit_ = true;
#if REHBER_BOARD_V14
  cameraOff();
#endif
}

// camMtx_ held, camera on. Switches the sensor's output size (the frame buffers were sized for UXGA at init, so a
// smaller size fits). The first frames after a switch may still be of the old size or torn: two are dropped here,
// and freshFrame() drops one more.
bool useSize(framesize_t fs) {
  if (size_ == fs) return true;
  sensor_t* s = esp_camera_sensor_get();
  size_ = FRAMESIZE_INVALID;
  if (!s || s->set_framesize(s, fs) != 0) return false;
  size_ = fs;
  for (int i = 0; i < 2; ++i) {
    camera_fb_t* fb = nextFrame(true);
    if (!fb) {
      size_ = FRAMESIZE_INVALID;
      return false;
    }
    esp_camera_fb_return(fb);
  }
  return true;
}

#if CAMERA_STANDBY
int meanLuma(const camera_fb_t* fb);

// The XIAO has no wire to the sensor's PWDN pin (camera_pins.h: PWDN_GPIO_NUM -1), but the sensor has a standby of its own:
// OV5640 data sheet 2.03, section 2.9 and table 7-1: register 0x3008 bit 6, every register is kept, 20 uA typical (table 8-3).
// The project's OV3660 table uses the same register and values (Ov3660Program.h). Without it a sensor whose clock was merely stopped keeps
// drawing current: in a Seeed forum measurement of the sleeping board 104 mA with an OV5640 and 38 mA with an OV3660, 1.4 mA
// with it. camMtx_ held, the sensor's clock running. Not tried on this project's board.
bool sensorStandby(bool on) {
  sensor_t* s = esp_camera_sensor_get();
  if (!s || (s->id.PID != OV3660_PID && s->id.PID != OV5640_PID)) return false;
  return s->set_reg(s, 0x3008, 0xFF, on ? 0x42 : 0x02) == 0;
}

// camMtx_ held. After a start of the sensor: drops frames until the exposure stands still (ExposureSettle.h). An SOS does not
// wait for it (then true: not a fault). False: no frame comes.
bool settle() {
  rehber::poc::ExposureSettle light;
  const uint32_t t0 = millis();
  for (;;) {
    camera_fb_t* fb = nextFrame();
    if (!fb) return sosWaits();
    const int l = meanLuma(fb);
    esp_camera_fb_return(fb);
    if (light.done(l, millis() - t0) || sosWaits()) break;
  }
#if REHBER_POC_LOG
  Serial.printf("camera: exposure settled in %lu ms\n", (unsigned long)(millis() - t0));
#endif
  return true;
}

#endif

// After the microphone: camera back unless the mic holds I2S0 again. Two frames are dropped so exposure
// has settled before the next preview (this runs while the agent's reply plays). An SOS that waits goes first: the next
// camera job starts the camera then.
void resumeCamera() {
  xSemaphoreTake(camMtx_, portMAX_DELAY);
  if (silent_ && camOk_) cameraDown();   // it gave no frame the last time: from the beginning, below
#if CAMERA_STANDBY
  if (standby_ && !parked_) {
    standby_ = false;
    if (!sensorStandby(false) || !settle()) cameraDown();   // it does not come back: started from the beginning below
  }
#endif
  if (needInit_ && !micHold_ && !parked_ && !sosWaits()) {
    camOk_ = initCamera();
    needInit_ = !camOk_;   // a failed re-init is tried again before the next frame
#if CAMERA_STANDBY
    if (camOk_ && !settle()) cameraDown();
#else
    for (int i = 0; camOk_ && i < 2; ++i) {
      camera_fb_t* fb = nextFrame();
      if (fb) esp_camera_fb_return(fb);
      else if (silent_) cameraDown();
    }
#endif
  }
  xSemaphoreGive(camMtx_);
}

#if REHBER_POC_FAST_PROBE || REHBER_POC_READ_BURST
// Luma, blown-out share and sharpness in one pass over the Huffman data (FrameSharpness.h). False = damaged frame.
// Its 3 kB of tables live on this task's stack (12 kB, and no TLS below here), not in the scarce internal RAM.
__attribute__((noinline)) bool measure(const camera_fb_t* fb, rehber::poc::frame::FrameStats& st) {
  rehber::poc::frame::JpegProbe probe;
  return probe.run(fb->buf, fb->len, st);
}
#endif

// Mean brightness of a JPEG. Fallback and REHBER_POC_FAST_PROBE 0: decoded at 1/8 scale by esp_jpeg;
// (R + 2G + B) / 4 does not depend on R/B order.
int meanLuma(const camera_fb_t* fb) {
#if REHBER_POC_FAST_PROBE
  rehber::poc::frame::FrameStats st;
  const uint32_t t0 = millis();
  if (measure(fb, st)) {
#if REHBER_POC_LOG
    static bool logged = false;   // once per boot: what the probe really costs on this board
    if (!logged) Serial.printf("frame: probe %lu ms, %u B, luma %u clip %u sharp %u\n", (unsigned long)(millis() - t0),
                               unsigned(fb->len), unsigned(st.meanLuma), unsigned(st.clippedWhitePermille),
                               unsigned(st.sharpness));
    logged = true;
#endif
    return st.meanLuma;
  }
#endif
  // The buffer is allocated once for the largest frame: a preview may also come at the scan's smaller size.
  const size_t cap = size_t(fb->width / 8 + 1) * size_t(fb->height / 8 + 1) * 3u;
  if (cap > kRgbCap) return -1;
  if (!rgb_) rgb_ = static_cast<uint8_t*>(heap_caps_malloc(kRgbCap, MALLOC_CAP_SPIRAM));
  if (!rgb_) return -1;
  esp_jpeg_image_cfg_t cfg{};
  cfg.indata = fb->buf;
  cfg.indata_size = fb->len;
  cfg.outbuf = rgb_;
  cfg.outbuf_size = kRgbCap;
  cfg.out_format = JPEG_IMAGE_FORMAT_RGB888;
  cfg.out_scale = JPEG_IMAGE_SCALE_1_8;
  esp_jpeg_image_output_t out{};
  if (esp_jpeg_decode(&cfg, &out) != ESP_OK || out.width == 0 || out.height == 0) return -1;
  const size_t n = size_t(out.width) * out.height;
  uint64_t sum = 0;
  for (size_t i = 0; i < n; ++i) sum += uint32_t(rgb_[3 * i]) + 2u * rgb_[3 * i + 1] + rgb_[3 * i + 2];
  return int(sum / (4u * n));
}

// Returns a fresh frame: with GRAB_LATEST the first buffer may predate the drum move. camMtx_ held.
camera_fb_t* freshFrame() {
  camera_fb_t* fb = nextFrame(true);
  if (!fb) return nullptr;
  esp_camera_fb_return(fb);
  return nextFrame(true);
}

#if REHBER_POC_READ_BURST
// The sharper of `fb` and the next frame (Config.h REHBER_POC_READ_BURST), by their measured edge energy
// (FrameSharpness.h); selectSharpestBurst also drops a damaged, black or blown-out one. With fb_count 2 both buffers
// can be held at once; the other one goes back at once. camMtx_ held.
camera_fb_t* sharperOfTwo(camera_fb_t* fb) {
  if (!fb) return fb;
  camera_fb_t* next = nextFrame();
  if (!next) return fb;
  rehber::system::FrameCandidate c[2];
  camera_fb_t* const both[2] = {fb, next};
  for (int i = 0; i < 2; ++i) {
    c[i].jpeg = both[i]->buf;
    c[i].bytes = both[i]->format == PIXFORMAT_JPEG ? both[i]->len : 0;
    c[i].width = uint16_t(both[i]->width);
    c[i].height = uint16_t(both[i]->height);
    rehber::poc::frame::FrameStats st;
    if (c[i].bytes && measure(both[i], st)) {
      c[i].meanLuma = st.meanLuma;
      c[i].clippedWhitePermille = st.clippedWhitePermille;
      c[i].sharpnessScore = st.sharpness;
    }
  }
  rehber::system::FastJpegGateConfig gate;
  gate.minJpegBytes = kMinJpeg;
  gate.maxJpegBytes = kMaxJpeg;
  gate.minSharpnessScore = 0;   // the score ranks two frames of one scene; it does not say "readable"
  size_t best = rehber::system::selectSharpestBurst(c, 2, gate);
  if (best == 2) {   // both dark or both blown out: the light does not decide, the server says what is wrong
    gate.minLuma = 0;
    gate.maxLuma = 255;
    gate.maxClippedWhitePermille = 1000;
    best = rehber::system::selectSharpestBurst(c, 2, gate);
  }
#if REHBER_POC_LOG
  Serial.printf("burst: sharp %u/%u clip %u/%u luma %u/%u bytes %u/%u -> %u\n", unsigned(c[0].sharpnessScore),
                unsigned(c[1].sharpnessScore), unsigned(c[0].clippedWhitePermille), unsigned(c[1].clippedWhitePermille),
                unsigned(c[0].meanLuma), unsigned(c[1].meanLuma), unsigned(c[0].bytes), unsigned(c[1].bytes),
                unsigned(best));
#endif
  camera_fb_t* keep = best == 1 ? next : fb;   // none valid: the first, and the caller's checks fail it
  esp_camera_fb_return(keep == fb ? next : fb);
  return keep;
}
#endif

// Before a read frame: a still wrist, or the limit (ShutterGate.h; REHBER_POC_STILL_WAIT_MS 0 = no wait). STOP ends it.
void waitForStill() {
  const uint32_t since = millis();
  while (!cancelled() && !shutter_.open(millis(), since, REHBER_POC_STILL_WAIT_MS)) vTaskDelay(pdMS_TO_TICKS(10));
}

void doPreview() {
  resumeCamera();   // no-op unless a re-init after the microphone is still owed
  xSemaphoreTake(camMtx_, portMAX_DELAY);
  camera_fb_t* fb = cameraUp() ? freshFrame() : nullptr;
  const int l = fb && fb->format == PIXFORMAT_JPEG ? meanLuma(fb) : -1;
  if (fb) esp_camera_fb_return(fb);
  xSemaphoreGive(camMtx_);
  if (l >= 0 && !cancelled()) {
    Result r = blank(ResultKind::Preview);
    r.luma = uint8_t(l > 255 ? 255 : l);
    r.ok = true;
    post(r);
  }
  // no result on failure: the runtime's preview timeout reports the camera fault
}

void doCapture(const JobMsg& j) {
  resumeCamera();
  xSemaphoreTake(camMtx_, portMAX_DELAY);
  const bool boost = cameraUp() && j.lowLight;
  if (boost) applyLowLight(true);
#if REHBER_BOARD_V13
  if (boost && j.light) digitalWrite(poc_board::LIGHT, HIGH);   // before the settle frames: the exposure follows it
#endif
  camera_fb_t* fb = nullptr;
  if (cameraUp() && useSize(kReadSize)) {
    // Let the auto exposure follow the new ceiling before the read frame (SensorGain.h kSettleFrames).
    bool comes = true;
    for (int i = 0; boost && comes && i < rehber::poc::camgain::kSettleFrames; ++i) {
      camera_fb_t* settle = nextFrame(true);
      comes = settle != nullptr;
      if (settle) esp_camera_fb_return(settle);
    }
    if (comes) {
      waitForStill();
      fb = freshFrame();
    }
#if REHBER_POC_READ_BURST
    fb = sharperOfTwo(fb);
#endif
  }
  const bool valid = fb && fb->format == PIXFORMAT_JPEG && fb->len >= kMinJpeg && fb->len <= kMaxJpeg &&
                     rehber::system::hasValidJpegMarkers(fb->buf, fb->len);
  uint8_t* jpeg = nullptr;
  size_t len = 0;
  if (valid) {
    len = fb->len;
    jpeg = static_cast<uint8_t*>(heap_caps_malloc(len, MALLOC_CAP_SPIRAM));
    if (jpeg) memcpy(jpeg, fb->buf, len);
  }
  if (fb) esp_camera_fb_return(fb);
#if REHBER_BOARD_V13
  digitalWrite(poc_board::LIGHT, LOW);
#endif
  if (boost) applyLowLight(false);   // back to the sensor's defaults before any preview or scan frame
  xSemaphoreGive(camMtx_);
  Result done = blank(ResultKind::CaptureDone);
  done.ok = jpeg != nullptr;
  post(done);
  if (!jpeg) return;
  // The agent's camera turn is single use; without one a "look" is read as a plain picture.
  char turn[poc_net::kTurnLen + 1] = {};
  if (j.target == UploadTarget::Look && turn_[0]) {
    memcpy(turn, turn_, sizeof turn);
    turn_[0] = 0;
  }
  Result ans = blank(ResultKind::Answer);
  // A look reply may carry "dir=N" (the clock direction it spoke) in X-Agent-Actions.
  ans.answer = cancelled() ? ReadResult::Cancelled
                           : poc_net::postImage(jpeg, len, turn, j.meta, &cancelled, ans.mp3, ans.mp3Len, ans.actions);
  memset(jpeg, 0, len);   // the picture may show private papers
  heap_caps_free(jpeg);
  post(ans);
}

void doAgent(const JobMsg& j) {
  static poc_net::AgentReply rep;   // task only; keeps 240 bytes off the TLS stack
  const ReadResult r = j.kind == Job::AgentText ? poc_net::postAgentText(j.text, j.meta, &cancelled, rep)
                                                : poc_net::postAgent(j.pcm, j.pcmLen, j.meta, &cancelled, rep);
  if (r == ReadResult::Ok) memcpy(turn_, rep.turn, sizeof turn_);   // a reply without "look" clears the old turn
  Result res = blank(ResultKind::AgentReply);
  res.answer = r;
  res.mp3 = r == ReadResult::Ok ? rep.mp3 : nullptr;
  res.mp3Len = r == ReadResult::Ok ? rep.mp3Len : 0;
  res.asksHelp = r == ReadResult::Ok && rep.asksHelp;
  if (r == ReadResult::Ok) memcpy(res.actions, rep.actions, sizeof res.actions);
  else if (rep.mp3) heap_caps_free(rep.mp3);
  post(res);
}

// ---------------- floor scan ----------------
void freeSlot(uint8_t i) {
  if (!scan_[i]) return;
  memset(scan_[i], 0, scanLen_[i]);   // nothing of the floor (or the feet on it) is kept
  heap_caps_free(scan_[i]);
  scan_[i] = nullptr;
  scanLen_[i] = 0;
}

void freeScan() {
  for (uint8_t i = 0; i < kScanSlots; ++i) freeSlot(i);
}

// Back to the reading size once a scan is over, so the next read does not pay for the switch.
void restoreReadSize() {
  xSemaphoreTake(camMtx_, portMAX_DELAY);
  if (cameraUp() && size_ != kReadSize) useSize(kReadSize);
  xSemaphoreGive(camMtx_);
}

// Task only, between jobs: frees the slots once discardScan() asked for it.
void dropScanIfAsked() {
  if (!scanDrop_) return;
  scanDrop_ = false;
  bool had = false;
  for (uint8_t i = 0; i < kScanSlots; ++i) had = had || scan_[i];
  freeScan();
  if (had) restoreReadSize();
}

void doScanFrame(const JobMsg& j) {
  const uint8_t i = j.index;
  Result r = blank(ResultKind::ScanFrame);
  r.ok = false;
  if (i >= kScanSlots) {
    post(r);
    return;
  }
  if (i == 0) freeScan();   // a new set
  else freeSlot(i);
  size_t used = 0;
  for (uint8_t k = 0; k < i; ++k) used += scanLen_[k];
  resumeCamera();
  xSemaphoreTake(camMtx_, portMAX_DELAY);
  camera_fb_t* fb = cameraUp() && useSize(kScanSize) ? freshFrame() : nullptr;
  const bool valid = fb && fb->format == PIXFORMAT_JPEG && fb->len >= kMinJpeg && fb->len <= kMaxScanJpeg &&
                     used + fb->len <= poc_net::kGlassMaxBody && rehber::system::hasValidJpegMarkers(fb->buf, fb->len);
  uint8_t* jpeg = nullptr;
  size_t len = 0;
  if (valid) {
    len = fb->len;
    jpeg = static_cast<uint8_t*>(heap_caps_malloc(len, MALLOC_CAP_SPIRAM));
    if (jpeg) memcpy(jpeg, fb->buf, len);
  }
  if (fb) esp_camera_fb_return(fb);
  xSemaphoreGive(camMtx_);
  if (jpeg && cancelled()) {   // discarded meanwhile: the result would be dropped by poll() anyway
    memset(jpeg, 0, len);
    heap_caps_free(jpeg);
    return;
  }
  if (jpeg) {
    scan_[i] = jpeg;
    scanLen_[i] = len;
  }
  r.ok = jpeg != nullptr;
  post(r);
}

void doGlass(const JobMsg& j) {
  static poc_net::GlassReply rep;   // task only; keeps ~220 bytes off the TLS stack
  const uint8_t n = j.index;
  const uint8_t* frames[kScanSlots] = {};
  size_t lens[kScanSlots] = {};
  bool have = n >= 1 && n <= kScanSlots && j.glassHdr;
  for (uint8_t i = 0; have && i < n; ++i) {
    frames[i] = scan_[i];
    lens[i] = scanLen_[i];
    have = scan_[i] != nullptr;
  }
  Result res = blank(ResultKind::Glass);
  res.glass = agent::GlassStatus::Unavailable;
  if (!have) {
    res.answer = ReadResult::Memory;
  } else if (cancelled()) {
    res.answer = ReadResult::Cancelled;
  } else {
    const char* pose = j.glassHdr;
    const char* camera = pose + strlen(pose) + 1;
    res.answer = poc_net::postGlass(frames, lens, n, pose, camera, j.meta, &cancelled, rep);
    if (res.answer == ReadResult::Ok) {
      res.glass = agent::parseGlassStatus(rep.status);
      memcpy(res.targets, rep.targets, sizeof res.targets);
      res.mp3 = rep.mp3;
      res.mp3Len = rep.mp3Len;
    } else if (rep.mp3) {
      heap_caps_free(rep.mp3);
    }
    rep.mp3 = nullptr;
  }
  post(res);          // the answer first, the clean-up while it plays
  freeScan();
  restoreReadSize();
}

// ---------------- live look (TELEFONSUZ_AJAN.md section 4.10) ----------------
// The scan's SVGA frame (the same field of view as a read, ~1/4 of the bytes; the server wants <= 200 KiB), then the
// upload. Like doCapture: the frame result first (the runtime frees the motor), the reply after the network.
void doLive(const JobMsg& j) {
  poc_net::LiveReply rep;   // 12 bytes; the actions go straight into the result
  resumeCamera();
  xSemaphoreTake(camMtx_, portMAX_DELAY);
  camera_fb_t* fb = cameraUp() && useSize(kScanSize) ? freshFrame() : nullptr;
  const bool valid = fb && fb->format == PIXFORMAT_JPEG && fb->len >= kMinJpeg && fb->len <= agent::kLiveMaxJpeg &&
                     rehber::system::hasValidJpegMarkers(fb->buf, fb->len);
  uint8_t* jpeg = nullptr;
  size_t len = 0;
  if (valid) {
    len = fb->len;
    jpeg = static_cast<uint8_t*>(heap_caps_malloc(len, MALLOC_CAP_SPIRAM));
    if (jpeg) memcpy(jpeg, fb->buf, len);
  }
  if (fb) esp_camera_fb_return(fb);
  xSemaphoreGive(camMtx_);
  Result done = blank(ResultKind::LiveFrame);
  done.ok = jpeg != nullptr;
  post(done);
  if (!jpeg) return;
  Result res = blank(ResultKind::Live);
  res.answer = cancelled() ? ReadResult::Cancelled : poc_net::postLive(jpeg, len, j.meta, &cancelled, rep, res.actions);
  memset(jpeg, 0, len);   // the street, a face, a screen: nothing of the frame is kept
  heap_caps_free(jpeg);
  if (res.answer == ReadResult::Ok) {
    res.live = rep.status;
    res.urgent = rep.urgent;
    res.nextMs = rep.nextMs;
    res.mp3 = rep.mp3;
    res.mp3Len = rep.mp3Len;
  } else {
    if (rep.mp3) heap_caps_free(rep.mp3);
    res.actions[0] = 0;
  }
  post(res);
}

void freePcm(uint8_t* pcm, size_t len) {
  if (!pcm) return;
  memset(pcm, 0, len);   // the wearer's voice is not kept
  heap_caps_free(pcm);
}

// The strongest access points around (SOS without a GPS fix: the server may locate them).
uint8_t scanAps(agent::SosRequest::Ap* out, uint8_t cap) {
  if (WiFi.status() != WL_CONNECTED) return 0;
  const int16_t n = WiFi.scanNetworks(false, false, false, 120);   // blocking, active, ~1.6 s for 13 channels
  uint8_t count = 0;
  uint64_t taken = 0;
  const int16_t m = n > 64 ? 64 : n;
  while (count < cap) {
    int16_t best = -1;
    for (int16_t i = 0; i < m; ++i)
      if (!((taken >> i) & 1u) && (best < 0 || WiFi.RSSI(i) > WiFi.RSSI(best))) best = i;
    if (best < 0) break;
    taken |= uint64_t(1) << best;
    const uint8_t* b = WiFi.BSSID(best);
    if (!b) continue;
    memcpy(out[count].bssid, b, 6);
    const int32_t rssi = WiFi.RSSI(best);
    out[count].rssi = int8_t(rssi < -128 ? -128 : rssi > 0 ? 0 : rssi);
    ++count;
  }
  WiFi.scanDelete();
  return count;
}

void doSos(const SosInfo& in, const Meta& m) {
  static agent::SosRequest::Ap aps[kMaxAps];
  static char json[4096];   // the contract's limit is 4 KiB
  agent::SosRequest req;
  req.kind = in.kind;
  req.id = in.id;
  req.profileApi = m.profile;
  req.batteryMv = in.batteryMv;
  req.usb = in.usb;
  req.locValid = in.locValid;
  req.latE7 = in.latE7;
  req.lonE7 = in.lonE7;
  req.accM = in.accM;
  req.ageS = in.ageS;
  req.follow = in.follow;
  req.apCount = in.locValid ? 0 : scanAps(aps, kMaxAps);   // access points only when GPS has no fix
  req.aps = req.apCount ? aps : nullptr;
  poc_settings::lock();
  req.settings = &poc_settings::get();
  const size_t n = agent::formatSosJson(req, json, sizeof json);
  poc_settings::unlock();
  Result r = blank(ResultKind::Sos);
  r.sosRequest = in.request;
  r.sos = n ? poc_net::postSos(json, n, m) : agent::SosResult::Failed;
  post(r);
}

void doPing(const JobMsg& j) {
  Result r = blank(ResultKind::Ping);
  r.ping = poc_net::ping(j.meta, &sosWaits);
  post(r);
}

void doRoute(const JobMsg& j) {
  poc_net::RouteReply rep;
  Result r = blank(ResultKind::Route);
  r.answer = poc_net::postRoute(j.from.latE7, j.from.lonE7, j.from.accM, j.from.again, j.meta, &cancelled, rep);
  r.nav = rep.status;
  if (r.answer == ReadResult::Ok && rep.mp3Len) {   // the player owns its buffer: the speech gets one of its own
    r.mp3 = static_cast<uint8_t*>(heap_caps_malloc(rep.mp3Len, MALLOC_CAP_SPIRAM));
    if (r.mp3) {
      memcpy(r.mp3, rep.body + rep.routeLen, rep.mp3Len);
      r.mp3Len = rep.mp3Len;
    }
  }
  if (r.answer == ReadResult::Ok && rep.routeLen) {
    r.route = rep.body;
    r.routeLen = rep.routeLen;
  } else if (rep.body) {
    heap_caps_free(rep.body);
  }
  post(r);
}

void doUpdate(const JobMsg& j) {
  Result r = blank(ResultKind::Update);
  r.ok = poc_update::load(j.meta, &cancelled);
  post(r);
}

bool takeSos(SosInfo& info, Meta& meta) {
  bool pending = false;
  portENTER_CRITICAL(&sosMux_);
  if (sosPending_) {
    info = sosInfo_;
    meta = sosMeta_;
    sosPending_ = false;
    pending = true;
  }
  portEXIT_CRITICAL(&sosMux_);
  return pending;
}

void task(void*) {
  static JobMsg j;          // task only (one at a time)
  static SosInfo sos;
  static Meta sosMeta;
  for (;;) {
    dropScanIfAsked();
    if (takeSos(sos, sosMeta)) {
      runGen_ = gen_;
      doSos(sos, sosMeta);
      continue;
    }
    // A short wait, so an SOS set while the queue is idle starts within 50 ms.
    if (xQueueReceive(jobs_, &j, pdMS_TO_TICKS(50)) != pdTRUE) continue;
    running_ = true;
    dropScanIfAsked();   // a discard raised while this job waited in the queue comes first
    runGen_ = j.gen;
    const bool stale = j.gen != gen_;
    switch (j.kind) {
      case Job::Preview:
        if (!stale) doPreview();
        break;
      case Job::Capture:
        if (!stale) doCapture(j);
        break;
      case Job::Agent:
        if (!stale) doAgent(j);
        freePcm(j.pcm, j.pcmLen);
        j.pcm = nullptr;
        resumeCamera();
        break;
      case Job::AgentText:   // no microphone, so the camera was never paused
        if (!stale) doAgent(j);
        break;
      case Job::Resume:
        resumeCamera();
        break;
      case Job::ScanFrame:
        if (!stale) doScanFrame(j);
        break;
      case Job::Ping:   // never stale: STOP during the check does not make the server wrong
        doPing(j);
        break;
      case Job::Live:
        if (!stale) doLive(j);
        break;
      case Job::Update:
        if (!stale) doUpdate(j);
        break;
      case Job::Route:
        if (!stale) doRoute(j);
        memset(&j.from, 0, sizeof j.from);
        break;
      case Job::Glass:
        if (!stale) doGlass(j);
        else freeScan();   // never sent: not kept either
        heap_caps_free(j.glassHdr);
        j.glassHdr = nullptr;
        break;
    }
    running_ = false;
  }
}

bool queue(const JobMsg& j) { return jobs_ && xQueueSend(jobs_, &j, 0) == pdTRUE; }
}  // namespace

bool begin(bool camera) {
  camMtx_ = xSemaphoreCreateMutex();
  camOk_ = camera && initCamera();
  needInit_ = camera && !camOk_;   // the next picture tries again
  // setup / phone mode: no camera, the job task still carries the network jobs
  jobs_ = xQueueCreate(4, sizeof(JobMsg));
  results_ = xQueueCreate(6, sizeof(Result));
  if (camMtx_ && jobs_ && results_)
    xTaskCreatePinnedToCore(task, "poc_cam", 12288, nullptr, 3, nullptr, 0);   // TLS handshake stack
  return camOk_;
}

void requestPreview() {
  unpark();   // parked in a warm case until somebody reads (PocRuntime cameraOff); the runtime refuses what must not be
  JobMsg j{};
  j.kind = Job::Preview;
  j.gen = gen_;
  queue(j);
}

void requestCapture(UploadTarget target, const Meta& m, bool lowLight, bool light) {
  JobMsg j{};
  j.kind = Job::Capture;
  j.target = target;
  j.lowLight = lowLight;
  j.light = light;
  j.gen = gen_;
  j.meta = m;
  queue(j);
}

bool pauseForMic(uint32_t waitMs) {
#if REHBER_BOARD_V13
  (void)waitMs;
  return true;   // the ESP32-S3's camera is not on I2S0: both can run
#endif
  if (!camMtx_ || xSemaphoreTake(camMtx_, pdMS_TO_TICKS(waitMs)) != pdTRUE) return false;
  if (camOk_) {
    esp_camera_deinit();   // frees the camera's I2S0 interrupt, DMA, frame buffers, XCLK and SCCB
    camOk_ = false;
    needInit_ = true;
  }
  micHold_ = true;
  xSemaphoreGive(camMtx_);
  return true;
}

bool park(uint32_t waitMs, bool standby) {
  if (!camMtx_ || xSemaphoreTake(camMtx_, pdMS_TO_TICKS(waitMs)) != pdTRUE) return false;
  parked_ = true;
#if CAMERA_STANDBY
  if (camOk_ && !standby_) standby_ = sensorStandby(true);
  if (standby && standby_) {   // driver, clock and frame buffers stay: the next picture comes without a new start
    xSemaphoreGive(camMtx_);
    return true;
  }
  standby_ = false;   // deeper: the clock stops as well, the sensor itself stays in its standby
#else
  (void)standby;
#endif
  if (camOk_) {
    esp_camera_deinit();   // sensor clock, DMA and frame buffers off: the sensor no longer streams
    camOk_ = false;
    needInit_ = true;
  }
#if !REHBER_BOARD_V13   // the XIAO has no power-down wire to the camera
  // OV2640 PWDN (AI-Thinker GPIO32) high: sensor power-down. esp_camera_init() drives it low again before the probe.
  pinMode(32, OUTPUT);
  digitalWrite(32, HIGH);
#elif REHBER_BOARD_V14
  cameraOff();
#endif
  xSemaphoreGive(camMtx_);
  return true;
}

void unpark() {
  if (!parked_) return;
  parked_ = false;
  JobMsg j{};
  j.kind = Job::Resume;
  j.gen = gen_;
  queue(j);   // as resumeAfterMic(): if the queue is full, the next camera job re-initialises it
}

bool parked() { return parked_; }
bool off() { return parked_ && !camOk_; }

bool requestAgent(uint8_t* pcm, size_t len, const Meta& m, bool micKeeps) {
  micHold_ = micKeeps && !REHBER_BOARD_V13;
  JobMsg j{};
  j.kind = Job::Agent;
  j.gen = gen_;
  j.pcm = pcm;
  j.pcmLen = len;
  j.meta = m;
  if (queue(j)) return true;
  freePcm(pcm, len);
  if (!micKeeps) resumeAfterMic();   // the sound watch still holds I2S0: the camera must stay down
  return false;
}

bool requestAgentText(const char* text, const Meta& m) {
  JobMsg j{};
  j.kind = Job::AgentText;
  j.gen = gen_;
  j.meta = m;
  snprintf(j.text, sizeof j.text, "%s", text ? text : "");
  return queue(j);
}

void resumeAfterMic() {
  micHold_ = false;
  JobMsg j{};
  j.kind = Job::Resume;
  j.gen = gen_;
  queue(j);   // if the queue is full, the next preview or capture re-initialises the camera first
}

bool requestPing(const Meta& m) {
  JobMsg j{};
  j.kind = Job::Ping;
  j.gen = gen_;
  j.meta = m;
  return queue(j);
}

bool requestRoute(int32_t latE7, int32_t lonE7, uint16_t accM, bool again, const Meta& m) {
  JobMsg j{};
  j.kind = Job::Route;
  j.gen = gen_;
  j.meta = m;
  j.from = {latE7, lonE7, accM, again};
  return queue(j);
}

bool requestUpdate(const Meta& m) {
  JobMsg j{};
  j.kind = Job::Update;
  j.gen = gen_;
  j.meta = m;
  return queue(j);
}

void requestSos(const SosInfo& s, const Meta& m) {
  portENTER_CRITICAL(&sosMux_);
  sosInfo_ = s;
  sosMeta_ = m;
  sosPending_ = true;
  portEXIT_CRITICAL(&sosMux_);
}

bool requestScanFrame(uint8_t index) {
  unpark();
  JobMsg j{};
  j.kind = Job::ScanFrame;
  j.index = index;
  j.gen = gen_;
  return queue(j);
}

bool requestGlass(uint8_t frames, const char* pose, const char* camera, const Meta& m) {
  const size_t pl = strnlen(pose ? pose : "", poc_net::kGlassHdrCap);
  const size_t cl = strnlen(camera ? camera : "", poc_net::kGlassHdrCap);
  if (pl + cl + 2 > poc_net::kGlassHdrCap) return false;
  JobMsg j{};
  j.kind = Job::Glass;
  j.index = frames;
  j.gen = gen_;
  j.meta = m;
  j.glassHdr = static_cast<char*>(heap_caps_malloc(pl + cl + 2, MALLOC_CAP_SPIRAM));
  if (!j.glassHdr) return false;
  memcpy(j.glassHdr, pose ? pose : "", pl);
  j.glassHdr[pl] = 0;
  memcpy(j.glassHdr + pl + 1, camera ? camera : "", cl);
  j.glassHdr[pl + 1 + cl] = 0;
  if (queue(j)) return true;
  heap_caps_free(j.glassHdr);
  return false;
}

void discardScan() {
  gen_ = gen_ + 1u;   // a queued frame or upload is dropped, a running one stops at its next check
  scanDrop_ = true;
}

bool requestLive(const Meta& m) {
  unpark();
  JobMsg j{};
  j.kind = Job::Live;
  j.gen = gen_;
  j.meta = m;
  return queue(j);
}

void cancel() { gen_ = gen_ + 1u; }

void noteMotion(float rateDps) { shutter_.sample(rateDps, millis()); }

bool idle() { return jobs_ && !running_ && uxQueueMessagesWaiting(jobs_) == 0; }

bool busy() { return jobs_ && (running_ || uxQueueMessagesWaiting(jobs_) > 0); }

bool poll(Result& out) {
  while (results_ && xQueueReceive(results_, &out, 0) == pdTRUE) {
    if (out.kind == ResultKind::Sos || out.kind == ResultKind::Ping || out.gen == gen_) return true;
    if (out.mp3) heap_caps_free(out.mp3);   // stale: the runtime has already left that state
    if (out.route) heap_caps_free(out.route);
  }
  return false;
}

}  // namespace poc_cam
