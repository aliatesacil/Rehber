#include "PocCamera.h"
#include <HTTPClient.h>
#include <NetworkClientSecure.h>
#include <WiFi.h>
#include <esp_camera.h>
#include <esp_heap_caps.h>
#include <esp_random.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <jpeg_decoder.h>   // esp_jpeg, a dependency of esp32-camera inside the core
#include "Config.h"
#include "../../system/FastReadPipeline.h"

namespace poc_cam {
namespace {
using rehber::poc::ReadResult;
enum class Job : uint8_t { Preview = 0, Capture };

constexpr size_t kMaxJpeg = 512 * 1024, kMaxAudio = 256000, kMinJpeg = 2500;
QueueHandle_t jobs_ = nullptr, results_ = nullptr;
volatile bool cancel_ = false;
bool camOk_ = false;
char profile_[12] = "yetiskin";
uint8_t* rgb_ = nullptr;   // 1/8-scale RGB888 preview for the mean luma

void post(const Result& r) {
  if (xQueueSend(results_, &r, pdMS_TO_TICKS(50)) != pdTRUE && r.mp3) heap_caps_free(r.mp3);
}

// Mean brightness of a JPEG decoded at 1/8 scale; (R + 2G + B) / 4 does not depend on R/B order.
int meanLuma(const camera_fb_t* fb) {
  const size_t cap = size_t(fb->width / 8 + 1) * size_t(fb->height / 8 + 1) * 3u;
  if (!rgb_) rgb_ = static_cast<uint8_t*>(heap_caps_malloc(cap, MALLOC_CAP_SPIRAM));
  if (!rgb_) return -1;
  esp_jpeg_image_cfg_t cfg{};
  cfg.indata = fb->buf;
  cfg.indata_size = fb->len;
  cfg.outbuf = rgb_;
  cfg.outbuf_size = cap;
  cfg.out_format = JPEG_IMAGE_FORMAT_RGB888;
  cfg.out_scale = JPEG_IMAGE_SCALE_1_8;
  esp_jpeg_image_output_t out{};
  if (esp_jpeg_decode(&cfg, &out) != ESP_OK || out.width == 0 || out.height == 0) return -1;
  const size_t n = size_t(out.width) * out.height;
  uint64_t sum = 0;
  for (size_t i = 0; i < n; ++i) sum += uint32_t(rgb_[3 * i]) + 2u * rgb_[3 * i + 1] + rgb_[3 * i + 2];
  return int(sum / (4u * n));
}

// Returns a fresh frame: with GRAB_LATEST the first buffer may predate the drum move.
camera_fb_t* freshFrame() {
  camera_fb_t* fb = esp_camera_fb_get();
  if (fb) esp_camera_fb_return(fb);
  return esp_camera_fb_get();
}

ReadResult upload(const uint8_t* jpeg, size_t len, uint8_t*& mp3, size_t& mp3Len) {
  mp3 = nullptr;
  mp3Len = 0;
  if (!credentialsValid()) return ReadResult::Config;
  if (WiFi.status() != WL_CONNECTED) return ReadResult::Network;
  NetworkClientSecure tls;
  tls.setCACert(REHBER_ROOT_CA);
  tls.setHandshakeTimeout(15);
  tls.setTimeout(1000);
  HTTPClient http;
  http.setConnectTimeout(15000);
  http.setTimeout(30000);
  http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
  if (!http.begin(tls, REHBER_URL)) return ReadResult::Http;
  char id[33];
  for (int i = 0; i < 4; ++i) snprintf(id + i * 8, 9, "%08lx", (unsigned long)esp_random());
  const char* names[] = {"X-Audio-Format", "X-Request-Id"};
  http.collectHeaders(names, 2);
  http.addHeader("Content-Type", "image/jpeg");
  http.addHeader("Authorization", String("Bearer ") + REHBER_TOKEN);
  http.addHeader("X-Request-Id", id);
  http.addHeader("X-Profile", profile_);
  http.addHeader("X-Guidance-Audio", "1");   // "no text" comes back as a spoken hint, not silence
  if (cancel_) {
    http.end();
    return ReadResult::Cancelled;
  }
  const int code = http.POST(const_cast<uint8_t*>(jpeg), len);
  const int size = http.getSize();
  if (code != 200 || size <= 0 || size > int(kMaxAudio) || http.header("X-Audio-Format") != "mp3_16000_mono" ||
      http.header("X-Request-Id") != id) {
    http.end();
    return code < 0 ? ReadResult::Network : ReadResult::Http;
  }
  uint8_t* audio = static_cast<uint8_t*>(heap_caps_malloc(size_t(size), MALLOC_CAP_SPIRAM));
  if (!audio) {
    http.end();
    return ReadResult::Memory;
  }
  NetworkClient* stream = http.getStreamPtr();
  size_t got = 0;
  uint32_t lastByte = millis();
  const uint32_t start = millis();
  while (got < size_t(size) && !cancel_ && millis() - lastByte < 15000u && millis() - start < 60000u) {
    const int avail = stream->available();
    if (avail > 0) {
      const int r = stream->read(audio + got, min(size_t(avail), size_t(size) - got));
      if (r > 0) {
        got += size_t(r);
        lastByte = millis();
      }
    } else if (!stream->connected()) {
      break;
    } else {
      delay(2);
    }
  }
  http.end();
  if (cancel_ || got != size_t(size)) {
    heap_caps_free(audio);
    return cancel_ ? ReadResult::Cancelled : ReadResult::Network;
  }
  mp3 = audio;
  mp3Len = got;
  return ReadResult::Ok;
}

void doCapture() {
  camera_fb_t* fb = camOk_ ? freshFrame() : nullptr;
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
  post(Result{ResultKind::CaptureDone, 0, jpeg != nullptr, ReadResult::Ok, nullptr, 0});
  if (!jpeg) return;
  uint8_t* mp3 = nullptr;
  size_t mp3Len = 0;
  const ReadResult r = cancel_ ? ReadResult::Cancelled : upload(jpeg, len, mp3, mp3Len);
  memset(jpeg, 0, len);   // the picture may show private papers
  heap_caps_free(jpeg);
  post(Result{ResultKind::Answer, 0, r == ReadResult::Ok, r, mp3, mp3Len});
}

void task(void*) {
  Job j;
  for (;;) {
    if (xQueueReceive(jobs_, &j, portMAX_DELAY) != pdTRUE) continue;
    cancel_ = false;
    if (j == Job::Preview) {
      camera_fb_t* fb = camOk_ ? freshFrame() : nullptr;
      const int l = fb && fb->format == PIXFORMAT_JPEG ? meanLuma(fb) : -1;
      if (fb) esp_camera_fb_return(fb);
      if (l >= 0 && !cancel_) post(Result{ResultKind::Preview, uint8_t(l > 255 ? 255 : l), true, ReadResult::Ok, nullptr, 0});
      // no result on failure: the runtime's preview timeout reports the camera fault
    } else {
      doCapture();
    }
  }
}
}  // namespace

bool begin() {
  camera_config_t c{};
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
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG;
  c.frame_size = FRAMESIZE_UXGA;   // 1600 x 1200 for small print
  c.jpeg_quality = 12;
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;
  camOk_ = psramFound() && esp_camera_init(&c) == ESP_OK;
  if (!jobs_) jobs_ = xQueueCreate(2, sizeof(Job));
  if (!results_) results_ = xQueueCreate(4, sizeof(Result));
  if (jobs_ && results_) xTaskCreatePinnedToCore(task, "poc_cam", 12288, nullptr, 3, nullptr, 0);   // TLS handshake stack
  return camOk_;
}

bool credentialsValid() {
  return strlen(REHBER_WIFI_SSID) > 0 && strncmp(REHBER_URL, "https://", 8) == 0 && strlen(REHBER_TOKEN) >= 32 &&
         strlen(REHBER_ROOT_CA) >= 128;
}

void setProfileCode(const char* code) { snprintf(profile_, sizeof profile_, "%s", code ? code : "yetiskin"); }

void requestPreview() {
  const Job j = Job::Preview;
  if (jobs_) xQueueSend(jobs_, &j, 0);
}

void requestCapture() {
  const Job j = Job::Capture;
  if (jobs_) xQueueSend(jobs_, &j, 0);
}

void cancel() {
  cancel_ = true;
  if (jobs_) xQueueReset(jobs_);
}

bool poll(Result& out) { return results_ && xQueueReceive(results_, &out, 0) == pdTRUE; }

}  // namespace poc_cam
