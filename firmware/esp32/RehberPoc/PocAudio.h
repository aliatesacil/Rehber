#pragma once
#include <Arduino.h>
#include "../../poc/PocRuntime.h"
// PoC speech and tones on GPIO2: LEDC PWM (78 kHz carrier, 10 bit) -> 2-stage RC -> PAM8403.
// A 16 kHz hardware-timer interrupt moves one sample from a ring buffer into the LEDC duty; one
// task fills the ring buffer from
//   - the answer MP3 (16 kHz mono from the OCR service, decoded with the libhelix decoder that
//     ships inside the esp32 core),
//   - a prompt clip "/p/<n>.mp3" on LittleFS (n = Prompt number), or that prompt's tone when the
//     clip is missing (the PoC has no speech synthesiser), and
//   - earcons (AnswerWait::earconFor sweeps).
// Every request is queued; stop() drops the queue and silences the output at once.
namespace poc_audio {

bool begin(uint8_t pin, uint8_t ledcChannel);
void prompt(rehber::poc::Prompt p);
void earcon(const rehber::system::EarconSpec& e);
void playAnswer(bool replay);
void stop();
void setVolume(rehber::system::VolumeLevel v);
// Takes ownership of an MP3 buffer allocated with heap_caps_malloc (the previous one is freed).
void adoptAnswer(uint8_t* mp3, size_t len);
bool busy();
// True once after the answer finished playing (or was stopped).
bool takeAnswerDone();
bool clipsAvailable();

}  // namespace poc_audio
