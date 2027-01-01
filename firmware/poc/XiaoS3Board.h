#pragma once
#include <cstdint>
#include "EspCamBoard.h"
// Module watch (hardware/v13-modullu): Seeed XIAO ESP32-S3 Sense. Its camera, PDM microphone, 8 MB PSRAM and charger
// are on the module; the ten wires below go to the pads on its edge. The numbers are those of hardware/v13-modullu/dizme.json
// (tests/placement/v13_module_fit_test.py compares them). Built with REHBER_BOARD_V13=1 (Config.h). NOT TRIED ON A
// BOARD YET: written before the parts were ordered.
namespace rehber::poc::xiaos3 {
// The Sense board ties GPIO8 and GPIO9 to 3.3 V through 4.7 k (its SD card slot: R4, R5, bridge J3 closed at the factory).
// Only lines that rest high may sit there, so the two keys do. Until 25 Dec 2026 the dock sense was on GPIO8: it read
// "in the dock" for ever, which keeps fall detection off and the watch awake. Do NOT cut J3: the two pads would then hang
// together and one key would press the other. The card slot stays empty.
constexpr uint8_t KEY_READ=8,KEY_STOP=9;   // each key to GND, pulled up on the module; both can wake the chip
constexpr uint8_t CELL=4;                  // ADC1: battery through 100 k / 100 k
constexpr uint8_t I2C_SDA=5,I2C_SCL=6;     // MPU6050 0x68
constexpr uint8_t MOTOR=7;                 // LEDC -> transistor -> coin motor fed from the cell, duty capped by ermDutyPermille()
constexpr uint8_t DOCK=1;                  // the station's 5 V, before the thermal switch and the diode, through 4.7 k / 10 k: HIGH = in the dock
constexpr uint8_t LIGHT=2;                 // white LED beside the lens, straight from the pin through 22 R (at most 13 mA); plain on/off (PWM would draw stripes in a frame)
constexpr uint8_t AUDIO=43;                // LEDC PWM -> RC -> PAM8403. UART0 TX: the boot ROM talks on it, so the
                                           // amplifier must stay off until setup() runs (4.7 k holds AMP_ON low: the chip pulls
                                           // GPIO44 up weakly at reset and 10 k would let the line reach 0.82 V; devre.json)
constexpr uint8_t AMP_ON=44;               // transistor in the amplifier's ground; HIGH = on
constexpr uint8_t USED[]={KEY_READ,KEY_STOP,CELL,I2C_SDA,I2C_SCL,MOTOR,DOCK,LIGHT,AUDIO,AMP_ON};
// On the module itself (Seeed's Sense board): PDM microphone and the DVP camera.
constexpr uint8_t MIC_CLK=42,MIC_DATA=41;
namespace voice{using xiaos3::MIC_CLK;using xiaos3::MIC_DATA;}
constexpr uint8_t CAM_XCLK=10,CAM_SDA=40,CAM_SCL=39,CAM_D7=48,CAM_D6=11,CAM_D5=12,CAM_D4=14,CAM_D3=16,CAM_D2=18,CAM_D1=17,
                  CAM_D0=15,CAM_VSYNC=38,CAM_HREF=47,CAM_PCLK=13;
constexpr uint8_t CAMERA_PINS[]={CAM_XCLK,CAM_SDA,CAM_SCL,CAM_D7,CAM_D6,CAM_D5,CAM_D4,CAM_D3,CAM_D2,CAM_D1,CAM_D0,CAM_VSYNC,
                                 CAM_HREF,CAM_PCLK};
// Free on the edge pads: 1..9, 43, 44; GPIO3 is left alone (strapping pin). 26..37 flash and PSRAM, 19/20 USB, 21 LED.
constexpr bool pinFree(uint8_t p){return p==1||p==2||(p>=4&&p<=9)||p==43||p==44;}
constexpr bool allFreeAndDistinct(){
 for(unsigned i=0;i<sizeof USED;++i){if(!pinFree(USED[i]))return false;
  for(unsigned j=i+1;j<sizeof USED;++j)if(USED[i]==USED[j])return false;}
 return true;}
static_assert(allFreeAndDistinct(),"module watch pin map collides with a pin the XIAO already uses");
// The second motor (REHBER_POC_TWO_MOTORS, Config.h; docs/architecture/YOL_TARIFI.md section 2) takes GPIO3 (pad D2), the last
// free pad. The chip looks at that pin at reset only to choose a debug port, and only if a fuse was burnt for it; the
// transistor's pull-down keeps it low then and the motor still. Not in USED: a watch with one motor leaves the pad empty.
// It sits on the right side (hardware/v13-modullu/yon-motoru.json); the motor in the case, on MOTOR, is in the left half.
constexpr uint8_t MOTOR_RIGHT=3;
constexpr bool motorRightFree(){
 for(uint8_t p:USED)if(p==MOTOR_RIGHT)return false;
 for(uint8_t p:CAMERA_PINS)if(p==MOTOR_RIGHT)return false;
 return MOTOR_RIGHT!=MIC_CLK&&MOTOR_RIGHT!=MIC_DATA;}
static_assert(motorRightFree(),"module watch: the second motor's pin is taken");
constexpr bool pulledUp(uint8_t p){return p==8||p==9;}
constexpr bool restsHigh(uint8_t p){return p==KEY_READ||p==KEY_STOP||p==I2C_SDA||p==I2C_SCL;}
constexpr bool pulledUpPadsRestHigh(){
 for(uint8_t p:USED)if(pulledUp(p)&&!restsHigh(p))return false;
 return true;}
static_assert(pulledUpPadsRestHigh(),"GPIO8 and GPIO9 are pulled to 3.3 V on the Sense board: keys only");
constexpr bool wakes(uint8_t p){return p<=21;}            // RTC GPIO of the ESP32-S3: ends deep sleep
constexpr bool onAdc1(uint8_t p){return p>=1&&p<=10;}     // ADC2 stops while Wi-Fi is on
static_assert(wakes(KEY_READ)&&wakes(KEY_STOP)&&wakes(DOCK)&&onAdc1(CELL),"keys and dock must wake it, the cell needs ADC1");
constexpr uint16_t cellMilliVolts(uint32_t padMv){return uint16_t(padMv*2u);}
using espcam::AUDIO_BITS;
using espcam::audioDuty;
// How the MPU6050 board (GY-521) lies in the drawn case (hardware/v13-modullu/kasa; dizme.json "ivme_yonu"): on the back
// cover, parts up, VCC end toward the hand, its two holes on the pegs at the thumb side. The pegs refuse the other ways round
// except face down. Chip axes in the watch: +Y to the hand, +Z out of the lid, +X to the thumb (left wrist). That is what
// Config.h already assumes (REHBER_IMU_TOF_AXIS 1, SIGN 1), so nothing is remapped. NOT TRIED ON A BOARD: the first
// assembled watch must pass AssemblyCheck.h's TiltProbe ("point the hand at the floor").
constexpr int8_t IMU_TO_HAND[3]={0,1,0},IMU_OUT_OF_LID[3]={0,0,1},IMU_TO_THUMB[3]={1,0,0};
constexpr bool imuAxesRightHanded(){   // hand x out = thumb, or the drawing shows a mirrored board
 return IMU_TO_HAND[1]*IMU_OUT_OF_LID[2]-IMU_TO_HAND[2]*IMU_OUT_OF_LID[1]==IMU_TO_THUMB[0]
  &&IMU_TO_HAND[2]*IMU_OUT_OF_LID[0]-IMU_TO_HAND[0]*IMU_OUT_OF_LID[2]==IMU_TO_THUMB[1]
  &&IMU_TO_HAND[0]*IMU_OUT_OF_LID[1]-IMU_TO_HAND[1]*IMU_OUT_OF_LID[0]==IMU_TO_THUMB[2];}
static_assert(imuAxesRightHanded(),"module watch: the motion sensor cannot lie like this");
constexpr uint8_t imuHandAxis(){return IMU_TO_HAND[0]?0:IMU_TO_HAND[1]?1:2;}
constexpr int8_t imuHandSign(){return IMU_TO_HAND[imuHandAxis()];}
// The amplifier takes current all the time it is fed, so it is fed only while something sounds. Both times are starting
// values, not measured: long enough that the first syllable is not cut, and that a pause between sentences does not click.
constexpr uint32_t AMP_WAKE_MS=80,AMP_HOLD_MS=600;
class AmpPower{
 bool on_=false;uint32_t since_=0,lastUse_=0;
 public:
 bool on(bool sounding,uint32_t nowMs){   // call often; returns the level for AMP_ON
  if(sounding){if(!on_){on_=true;since_=nowMs;}lastUse_=nowMs;}
  else if(on_&&uint32_t(nowMs-lastUse_)>=AMP_HOLD_MS)on_=false;
  return on_;}
 bool ready(uint32_t nowMs)const{return on_&&uint32_t(nowMs-since_)>=AMP_WAKE_MS;}
};
}
