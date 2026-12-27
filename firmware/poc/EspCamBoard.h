#pragma once
#include <cstdint>
#include "KeyLadder.h"
// PoC v72: AI-Thinker ESP32-CAM (ESP32, 4 MB PSRAM) + ESP32-CAM-MB (CH340C Micro-USB). The camera, PSRAM
// and UART0 take most pins; with the microSD slot unused, GPIO 2, 4, 12, 13, 14, 15 are free. None of them
// is on ADC1 (ADC2 stops working while WiFi is on), so the READ/STOP ladder and cell voltage use ADS1115.
// v75 (2026-11-13): GPIO4 drives the SG90 servo and GPIO13 receives GY-NEO6MV2 (UART2 RX, 9600 baud NMEA).
// v82 rev3 electrical hardening (2026-11-23):
// - Desolder SMD resistor R13 (1 kOhm, flash LED transistor Q1 base) on ESP32-CAM so GPIO4 servo pulses
//   never fire the resistorless 150-300 mA white flash LED on 3V3 or brown out TPS7333 during WiFi.
// - Feed GY-NEO6MV2 VCC from switched battery Pil_SW (3.5-4.2 V) rather than 3.3 V to prevent dual-LDO
//   dropout and unload 45-67 mA from TPS7333 (its onboard LDO keeps GPS TX at 3.3 V for GPIO13).
// - Isolate TPS7333 OUT -> ESP32-CAM 3V3 with IRLML6401TRPBF P-MOSFET (driven by Q_BAT/Q_USB + 3.3 V Zener)
//   so USB power never backfeeds TPS7333's un-limited body diode or collides with onboard AMS1117-3.3.
namespace rehber::poc::espcam {
// ---- pin map ----
constexpr uint8_t I2C_SDA=14,I2C_SCL=15;   // MPU6050 0x68, MAX30102 0x57, ADS1115 0x48 (test MAX30102 alone for 3.3 V pull-ups first)
constexpr uint8_t SERVO=4;                 // LEDC 50 Hz, SG90 on 5 V boost; desolder ESP32-CAM SMD R13 (1 k) to disable flash LED
constexpr uint8_t GPS_RX=13;               // UART2 RX <- GY-NEO6MV2 TX, 9600 baud (module VCC from switched battery Pil_SW)
constexpr uint8_t ERM=12;                  // LEDC -> 1 k -> BC337 base; cap PWM duty at ERM_MAX_DUTY_PCT (75 %) for 3 V ERM on 4.2 V Li-Po.
                                           // Strapping pin MTDI: must be LOW at reset (high = 1.8 V flash, no boot). AI-Thinker has an
                                           // onboard R8 = 47 k pull-up, so fit 10 k (NOT 100 k) from GPIO12 to GND (~0.5 V boot, 0 uA leakage).
constexpr uint8_t ERM_MAX_DUTY_PCT=75;
constexpr uint8_t AUDIO=2;                 // LEDC PWM -> 2-stage RC (1 k / 10 nF x2) -> 10 k (or 4.7 k if quiet) / 1 k divider -> PAM8403 INL.
                                           // HW-104 has onboard 10 k input resistors (~10x gain); tie unused INR input to GND against RF hum.
                                           // Strapping: must be low/floating for download mode. The RC capacitors give no DC path; the divider
                                           // does (~13 k or ~7.7 k to GND). If upload still fails with a boot-mode error, fit 10 k GPIO2 -> GND.
// pins the board already uses (AI-Thinker): camera DVP/SCCB, PSRAM CS, UART0
constexpr uint8_t RESERVED[]={0,5,18,19,21,22,23,25,26,27,32,34,35,36,39, 16, 1,3, 6,7,8,9,10,11};
constexpr uint8_t USED[]={I2C_SDA,I2C_SCL,SERVO,ERM,AUDIO,GPS_RX};
constexpr bool pinFree(uint8_t p){for(uint8_t r:RESERVED)if(r==p)return false;return true;}
template<unsigned N>constexpr bool freeAndDistinct(const uint8_t(&u)[N]){
 for(unsigned i=0;i<N;++i){if(!pinFree(u[i]))return false;
  for(unsigned j=i+1;j<N;++j)if(u[i]==u[j])return false;}
 return true;}
constexpr bool allFreeAndDistinct(){return freeAndDistinct(USED);}
static_assert(allFreeAndDistinct(),"PoC pin map collides with a pin the ESP32-CAM already uses");
// ESP32 strapping pins: 0, 2, 5, 12, 15. A GPS TX idles HIGH, so its input must not be one of them,
// and the servo line (driven only after boot) is kept off them too.
constexpr bool strapping(uint8_t p){return p==0||p==2||p==5||p==12||p==15;}
static_assert(!strapping(GPS_RX),"GPS TX idles high: it would change the boot mode on a strapping pin");
static_assert(!strapping(SERVO),"servo signal must not sit on a strapping pin");
// ---- voice PoC (firmware built with REHBER_POC_VOICE=1; docs/architecture/TELEFONSUZ_AJAN.md section 2) ----
// The GY-NEO6MV2 and the BC337 ERM stage come off. GPIO13/12 carry a 3.3 V PDM MEMS microphone (MP34DT05 /
// SPH0641 class, L/R select pin to GND = left slot) and the same ERM is driven by a DRV2605L on the shared I2C
// bus (VDD from Pil_SW, EN tied high, IN/TRIG to GND). Declared in every build so the host test checks both maps.
namespace voice{
constexpr uint8_t MIC_CLK=13;      // PDM clock OUT: I2S0 in PDM RX mode, 128 x 16 kHz = 2.048 MHz while recording,
                                   // driven low otherwise. Not a strapping pin.
constexpr uint8_t MIC_DATA=12;     // PDM data IN on MTDI (strapping: must be LOW at reset). Allowed only because it is
                                   // an input and a PDM mic leaves DATA high-Z while it has no clock (none before the
                                   // first recording), so the same 10 k GPIO12 -> GND resistor as in the v82 build
                                   // keeps MTDI low (~0.5 V against the board's 47 k pull-up). Never drive it.
constexpr uint8_t HAPTIC_ADDR=0x5A;  // DRV2605L: ERM, open loop, real-time playback (RTP)
constexpr uint8_t USED[]={I2C_SDA,I2C_SCL,SERVO,AUDIO,MIC_CLK,MIC_DATA};
constexpr uint8_t I2C_ADDRS[]={0x48,0x68,0x57,0x29,HAPTIC_ADDR};   // ADS1115, MPU6050, MAX30102, VL53L1X, DRV2605L
template<unsigned N>constexpr bool distinct(const uint8_t(&a)[N]){
 for(unsigned i=0;i<N;++i)for(unsigned j=i+1;j<N;++j)if(a[i]==a[j])return false;
 return true;}
}
static_assert(freeAndDistinct(voice::USED),"voice PoC pin map collides with a pin the ESP32-CAM already uses");
static_assert(!strapping(voice::MIC_CLK),"PDM clock is an output: it must not sit on a strapping pin");
static_assert(!strapping(voice::MIC_DATA)||voice::MIC_DATA==12,
              "PDM data may only use MTDI (GPIO12), whose 10 k pull-down holds it low while the mic is high-Z");
static_assert(voice::distinct(voice::I2C_ADDRS),"DRV2605L address collides with another device on the PoC I2C bus");
// ---- ADS1115 (single-ended, PGA +/-4.096 V: 125 uV per count) ----
constexpr uint8_t ADS_KEYS=0,ADS_CELL=1;   // AIN0: key ladder node; AIN1: switched battery Pil_SW through 100 k / 100 k divider (0 uA off-state ESD leakage)
constexpr int32_t adsMicroVoltsPerCount=125;
// ADS1115 count -> the 12-bit 0..3.3 V scale KeyLadder's thresholds are written in
constexpr uint16_t adsToAdc12(int16_t raw){
 if(raw<=0)return 0;
 int64_t a=(int64_t(raw)*adsMicroVoltsPerCount*4095+1650000)/3300000;   // rounded; 64-bit: 26400*125*4095 overflows int32
 return a>4095?4095:uint16_t(a);}
inline Key classifyAds(int16_t raw){return KeyLadder::classify(adsToAdc12(raw));}
// The converter reads both keys: one failed I2C transfer must not end READ, STOP and the SOS chord until the next power-on.
// step() once per 10 ms loop step, answered() with every count. Counted in steps: a loop that was held up is not a silent part.
// But a bus that hangs slows the loop itself: ten silent steps in half a second are enough.
enum class AdcStep:uint8_t{Fine=0,Ask,FreeBus};
class AdcWatch{
public:
 void answered(){silent_=0;}
 AdcStep step(uint32_t nowMs){
  if(!silent_)sinceMs_=nowMs;
  if(silent_<550)++silent_;else silent_=51;      // around again: free the bus every 5 s
  if(silent_>=10&&silent_<50&&uint32_t(nowMs-sinceMs_)>=500)silent_=50;
  if(silent_==50||silent_==550)return AdcStep::FreeBus;
  return silent_%20==10?AdcStep::Ask:AdcStep::Fine;}
 bool lost()const{return silent_>=50;}           // half a second: a key held then counts as let go
private:uint16_t silent_=0;uint32_t sinceMs_=0;
};
// cell voltage in mV from the AIN1 count (divider halves it)
constexpr uint16_t cellMilliVolts(int16_t raw,uint8_t divider=2){
 return raw<=0?0:uint16_t(int32_t(raw)*adsMicroVoltsPerCount*divider/1000);}
// ---- PWM audio: 16-bit PCM sample -> LEDC duty, centred, with Q8 gain and clipping ----
// 80 MHz / 2^10 = 78 kHz carrier, far above the speech band; the RC filter and PAM8403 do the rest.
constexpr uint8_t AUDIO_BITS=10;
constexpr uint16_t audioDuty(int16_t s,uint16_t gainQ8=256){
 int32_t v=int32_t(s)*gainQ8/256;
 if(v>32767)v=32767;
 if(v<-32768)v=-32768;
 return uint16_t((v+32768)>>(16-AUDIO_BITS));}
}
