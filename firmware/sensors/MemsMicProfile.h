#pragma once
#include <cstdint>
// v83 waterproof digital MEMS microphone hardware & privacy profile for ESP32-S3FH4R2.
// Primary v83 configuration uses DUAL high-SNR (69 dBA) IP67 top-port MEMS microphones
// (MK1 distal-right + MK2 mid-left, 37.3 mm beamforming baseline) sharing a single I2S bus
// (L/R=GND for MK1 Left slot, L/R=VDD for MK2 Right slot -> ZERO extra GPIOs) coupled via
// sealed silicone acoustic boots to wind-chamfered top ePTFE IP67 ports.
namespace rehber::sensors {

enum class MicBusType : uint8_t {
  I2sSharedClock = 0,       // Single TDK ICS-43434 sharing I2S_BCLK/LRCLK (+1 GPIO: DIN)
  PdmZeroPower = 1,         // Vesper VM3011 ZeroPower Listening (10 uA wake-on-sound + PDM)
  I2sStereoDualMems = 2,    // Dual IM73A135/ICS-43434 (MK1=L, MK2=R) on same 3 I2S pins (0 extra GPIO)
};

struct MemsMicHardwareProfile {
  MicBusType bus = MicBusType::I2sStereoDualMems;
  uint8_t gpioBclk = 38;       // Shared with BoardPins::I2S_BCLK
  uint8_t gpioLrclk = 39;      // Shared with BoardPins::I2S_LRCLK
  uint8_t gpioDin = 8;         // Reclaimed from MOTOR_R_PWM (v83 uses single Z-axis LRA on GPIO 7)
  uint8_t gpioWakeInt = 46;    // Optional VM3011 Wake-on-Sound IRQ (255 = unused)
  uint32_t sampleRateHz = 16000;
  uint8_t bitsPerSample = 16;
  bool ramOnlyPrivacy = true;        // Audio frames stay in volatile RAM only; never stored to flash
  bool muteDuringSpeakerOut = true;  // Suppress acoustic triggers while REHBER TTS is speaking
  uint16_t echoTailMuteMs = 200;     // Extra post-speech acoustic decay guard
  uint8_t channelCount = 2;          // 2 = dual-MEMS stereo beamforming (MK1 + MK2)
  uint16_t dmaFrameSamples = 160;    // 10 ms low-latency real-time audio sub-frame @ 16 kHz
  uint8_t nominalSnrDba = 69;        // High-SNR acoustic spec (e.g., IM73A135 / ICS-43434 class)
  uint16_t baselineMmTenths = 373;   // 37.3 mm diagonal spacing between MK1 and MK2
  uint8_t audioCoreId = 1;           // ESP32-S3 Core 1 dedicated to real-time audio + safety DSP
  uint8_t visionCoreId = 0;          // ESP32-S3 Core 0 dedicated to camera + link + MP3 streaming

  static constexpr MemsMicHardwareProfile v83DualMemsBeamform() {
    return {MicBusType::I2sStereoDualMems, 38, 39, 8, 255, 16000, 16, true, true, 200,
            2, 160, 69, 373, 1, 0};
  }

  static constexpr MemsMicHardwareProfile v83Ics43434() {
    return {MicBusType::I2sSharedClock, 38, 39, 8, 255, 16000, 16, true, true, 200,
            1, 160, 65, 0, 1, 0};
  }

  static constexpr MemsMicHardwareProfile v83Vm3011LowPower() {
    return {MicBusType::PdmZeroPower, 38, 39, 8, 46, 16000, 16, true, true, 200,
            1, 160, 62, 0, 1, 0};
  }
};

}  // namespace rehber::sensors
