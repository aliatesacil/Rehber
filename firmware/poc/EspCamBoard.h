#pragma once
#include <cstdint>
#include "KeyLadder.h"
// PoC v72: AI-Thinker ESP32-CAM (ESP32, 4 MB PSRAM) + ESP32-CAM-MB, the only camera board with a 75 mm
// OV2640 in stock in Turkey (2026-11-06). The camera, PSRAM and UART0 take most pins; with the microSD
// slot unused, GPIO 2, 4, 12, 13, 14, 15 are free. None of them is on ADC1 (ADC2 stops working while
// WiFi is on), so the READ/STOP ladder and the cell voltage go through an ADS1115 on I2C.
// v75 (2026-11-13): the GY-NEO6MV2 GPS needs one input pin. The board's white LED on GPIO4 sits inside the
// case and cannot light the camera's view (the camera is out in the drum on its 75 mm cable), so GPIO4 now
// drives the servo and GPIO13 receives the GPS (UART2 RX, 9600 baud NMEA; the GPS's own RX is not wired).
// Side effect: the white LED flickers inside the case while the servo is pulsed (about 1.5 ms per 20 ms);
// stop the servo pulses before a WiFi upload so the LED and WiFi current peaks never add up on the 3.3 V
// regulator (v76: TPS7333, 500 mA; was the 400 mA LR9102).
namespace rehber::poc::espcam {
// ---- pin map ----
constexpr uint8_t I2C_SDA=14,I2C_SCL=15;   // MPU6050 0x68, MAX30102 0x57, ADS1115 0x48 (module pull-ups)
constexpr uint8_t SERVO=4;                 // LEDC 50 Hz, SG90 on the cell; shares the board's white LED (see above)
constexpr uint8_t GPS_RX=13;               // UART2 RX <- GY-NEO6MV2 TX, 9600 baud
constexpr uint8_t ERM=12;                  // LEDC -> 1 k -> BC337 base. Strapping pin MTDI: must be LOW at reset
                                           // (high = 1.8 V flash, no boot): keep the 100 k pull-down
constexpr uint8_t AUDIO=2;                 // LEDC PWM -> 2-stage RC (1 k / 10 nF x2) -> 10 k / 1 k divider (/11) -> PAM8403.
                                           // Strapping: must be low/floating for download mode. The RC capacitors give no
                                           // DC path; the divider does (~13 k to GND against the board's pull-up). If an
                                           // upload still fails with a boot-mode error, fit 10 k from GPIO2 to GND.
// pins the board already uses (AI-Thinker): camera DVP/SCCB, PSRAM CS, UART0
constexpr uint8_t RESERVED[]={0,5,18,19,21,22,23,25,26,27,32,34,35,36,39, 16, 1,3, 6,7,8,9,10,11};
constexpr uint8_t USED[]={I2C_SDA,I2C_SCL,SERVO,ERM,AUDIO,GPS_RX};
constexpr bool pinFree(uint8_t p){for(uint8_t r:RESERVED)if(r==p)return false;return true;}
constexpr bool allFreeAndDistinct(){
 for(unsigned i=0;i<sizeof USED;++i){if(!pinFree(USED[i]))return false;
  for(unsigned j=i+1;j<sizeof USED;++j)if(USED[i]==USED[j])return false;}
 return true;}
static_assert(allFreeAndDistinct(),"PoC pin map collides with a pin the ESP32-CAM already uses");
// ESP32 strapping pins: 0, 2, 5, 12, 15. A GPS TX idles HIGH, so its input must not be one of them,
// and the servo line (driven only after boot) is kept off them too.
constexpr bool strapping(uint8_t p){return p==0||p==2||p==5||p==12||p==15;}
static_assert(!strapping(GPS_RX),"GPS TX idles high: it would change the boot mode on a strapping pin");
static_assert(!strapping(SERVO),"servo signal must not sit on a strapping pin");
// ---- ADS1115 (single-ended, PGA +/-4.096 V: 125 uV per count) ----
constexpr uint8_t ADS_KEYS=0,ADS_CELL=1;   // AIN0: key ladder node; AIN1: cell through a 100 k / 100 k divider
constexpr int32_t adsMicroVoltsPerCount=125;
// ADS1115 count -> the 12-bit 0..3.3 V scale KeyLadder's thresholds are written in
constexpr uint16_t adsToAdc12(int16_t raw){
 if(raw<=0)return 0;
 int64_t a=(int64_t(raw)*adsMicroVoltsPerCount*4095+1650000)/3300000;   // rounded; 64-bit: 26400*125*4095 overflows int32
 return a>4095?4095:uint16_t(a);}
inline Key classifyAds(int16_t raw){return KeyLadder::classify(adsToAdc12(raw));}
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
