#pragma once
#include <Arduino.h>
#include "../../poc/PocRuntime.h"
// PoC camera and OCR upload, the documented PoC path (v68/v72: "the device only takes the
// photo and sends it; the phone/cloud reads it"): OV2640 JPEG on the AI-Thinker pins ->
// WiFi -> HTTPS POST to the REHBER OCR service (/v1/read, same contract as RehberKamera.ino:
// Bearer token, X-Request-Id, image/jpeg in, mp3_16000_mono out; X-Guidance-Audio asks the
// service to speak why a picture had no text). Runs in its own task on core 0; results come
// back through poll() on the loop task, which forwards them to PocRuntime.
namespace poc_cam {

enum class ResultKind : uint8_t { Preview = 0, CaptureDone, Answer };
struct Result {
  ResultKind kind;
  uint8_t luma;                     // Preview
  bool ok;                          // CaptureDone
  rehber::poc::ReadResult answer;   // Answer
  uint8_t* mp3;                     // Answer (heap_caps; ownership passes to the receiver)
  size_t mp3Len;
};

bool begin();                       // camera init (pins from the AI-Thinker map)
bool credentialsValid();            // SSID, https URL, token >= 32, CA PEM present
void setProfileCode(const char* apiCode);
void requestPreview();
void requestCapture();
void cancel();
bool poll(Result& out);

}  // namespace poc_cam
