#pragma once
#include <Arduino.h>
#include "../../poc/PocRuntime.h"
// PoC speech and tones on GPIO2: LEDC PWM (78 kHz carrier, 10 bit) -> 2-stage RC -> PAM8403.
// A 16 kHz hardware-timer interrupt moves one sample from a ring buffer into the LEDC duty; one
// task fills the ring buffer from
//   - the answer MP3 (16 kHz mono from the OCR service, decoded with the libhelix decoder that
//     ships inside the esp32 core),
//   - a prompt clip from LittleFS: the pack "/prompts.rpk" (firmware/poc/PromptPack.h), else a loose
//     "/p/<n>.mp3" (n = Prompt number), else that prompt's tone (the PoC has no speech synthesiser), and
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
#if REHBER_BOARD_V14
// The amplifier's enable line also joins the skin-side pulse sensor to the I2C bus: held on (silent) while it is used.
void holdAmp(bool on);
#endif
// Deney B trace (RehberPoc.ino "ttfa:"): millis() when the answer playing last reached the speaker with its first
// sample, and with its first sample louder than ~-30 dBFS (the first syllable after the MP3's lead-in silence).
// 0 = not (yet) reached. Reset when an answer (or a replay) starts.
uint32_t answerStartMs();
uint32_t answerVoiceMs();

}  // namespace poc_audio
