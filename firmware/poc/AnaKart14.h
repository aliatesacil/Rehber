#pragma once
#include <cstdint>
#include "AnaKart14Pins.h"
#include "XiaoS3Board.h"
// The v14 main board (hardware/v14-anakart): ESP32-S3-WROOM-1-N16R8, everything on one board. Pin numbers come from
// AnaKart14Pins.h, which scripts/hardware/v14_pins.py writes from the schematic. Built with REHBER_BOARD_V14=1 (Config.h).
// NO SUCH BOARD EXISTS YET: compiled and tested on the host only.
namespace rehber::poc::anakart14 {
constexpr uint8_t KEY_READ=pins::KEY_READ_N,KEY_STOP=pins::KEY_STOP_N;
constexpr uint8_t CELL=pins::CELL,DOCK=pins::DOCK,LIGHT=pins::LIGHT,I2C_SDA=pins::I2C_SDA,I2C_SCL=pins::I2C_SCL;
constexpr uint8_t AMP_ON=pins::AMP_SD;               // the amplifier; also joins the pulse sensor's wires to the I2C bus
constexpr uint8_t I2S_BCLK=pins::I2S_BCLK,I2S_LRCK=pins::I2S_LRCLK,I2S_DOUT=pins::I2S_DIN;   // I2S1: the PDM microphone needs I2S0
constexpr uint8_t GPS_RX=pins::GPS_RX,GPS_TX=pins::GPS_TX;   // GPS_TX is the BOOT pin: high whenever nothing is sent
constexpr uint8_t CAM_PWR=pins::CAM_EN,IMU_INT=pins::IMU_INT;
constexpr uint8_t MIC_CLK=pins::MIC_CLK_M,MIC_DATA=pins::MIC_DATA;
namespace voice{using anakart14::MIC_CLK;using anakart14::MIC_DATA;}
constexpr uint8_t CAM_XCLK=pins::CAM_XCLK_M,CAM_SDA=pins::CAM_SDA,CAM_SCL=pins::CAM_SCL,CAM_D7=pins::CAM_D7,CAM_D6=pins::CAM_D6,
                  CAM_D5=pins::CAM_D5,CAM_D4=pins::CAM_D4,CAM_D3=pins::CAM_D3,CAM_D2=pins::CAM_D2,CAM_D1=pins::CAM_D1,
                  CAM_D0=pins::CAM_D0,CAM_VSYNC=pins::CAM_VSYNC,CAM_HREF=pins::CAM_HREF,CAM_PCLK=pins::CAM_PCLK_M;
constexpr uint8_t CAMERA_PINS[]={CAM_XCLK,CAM_SDA,CAM_SCL,CAM_D7,CAM_D6,CAM_D5,CAM_D4,CAM_D3,CAM_D2,CAM_D1,CAM_D0,CAM_VSYNC,
                                 CAM_HREF,CAM_PCLK};
constexpr uint8_t USED[]={KEY_READ,KEY_STOP,CELL,DOCK,LIGHT,I2C_SDA,I2C_SCL,AMP_ON,I2S_BCLK,I2S_LRCK,I2S_DOUT,GPS_RX,GPS_TX,
                          CAM_PWR,IMU_INT,MIC_CLK,MIC_DATA};
static_assert(xiaos3::wakes(KEY_READ)&&xiaos3::wakes(KEY_STOP)&&xiaos3::onAdc1(CELL)&&xiaos3::onAdc1(DOCK),"keys must wake it; the two voltages need ADC1");
constexpr uint16_t cellMilliVolts(uint32_t padMv){return uint16_t(padMv*16u/5u);}   // 220k / 100k
using xiaos3::AmpPower;using xiaos3::AMP_WAKE_MS;using xiaos3::AMP_HOLD_MS;

// The camera's supplies: its reset is held low for 7-57 ms after power by a resistor and a capacitor, which need the same
// time to empty again (calculated, not measured).
constexpr uint32_t CAM_ON_MS=80,CAM_OFF_MS=250;
// The maker's AF module note 2.13, 4.6: mirrored unless hmirror is set, and upright with the cable at the BOTTOM of the
// picture. In this case (kasa.scad) the cable leaves the head at the top, so the picture is turned half a turn: both
// directions change. Worked out from drawings; to be checked with one photo of a printed word.
constexpr int CAM_HMIRROR=0,CAM_VFLIP=1;

struct Axes{float x,y,z;};
constexpr Axes toWatch(float x,float y,float z){
 const auto& m=pins::IMU_TO_WATCH;
 return {m[0][0]*x+m[0][1]*y+m[0][2]*z,m[1][0]*x+m[1][1]*y+m[1][2]*z,m[2][0]*x+m[2][1]*y+m[2][2]*z};}

// One analogue wire for both questions: is the watch in the station, and is it still charging? Below 1.5 V it is not in the
// station; the charger pulls the wire to 2.2-2.6 V while it charges and lets it go to 2.8-3.3 V when it has ended. A single
// reading is not enough: with a fault the charger's output blinks at 2 Hz. "Full" needs charging seen in the same sitting and
// then three seconds without it.
class DockWire{
 bool docked_=false,charged_=false,full_=false;uint32_t since_=0;
 public:
 static constexpr uint16_t kStationMv=1500,kChargingMv=2700;static constexpr uint32_t kFullMs=3000;
 void sample(uint16_t mv,uint32_t nowMs){
  if(mv<kStationMv){docked_=charged_=full_=false;return;}
  if(!docked_){docked_=true;since_=nowMs;}
  if(mv<kChargingMv){charged_=true;full_=false;since_=nowMs;}
  else full_=charged_&&uint32_t(nowMs-since_)>=kFullMs;}
 bool docked()const{return docked_;}
 bool full()const{return full_;}
};
}
