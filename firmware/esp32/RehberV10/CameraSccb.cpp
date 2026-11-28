#include "CameraSccb.h"
#include "CameraBoardProfile.h"
#include <driver/i2c_master.h>
#include <esp_err.h>
#include <cstdint>
extern "C" int SCCB_Deinit();

namespace {
std::atomic<bool> cancelled{false},failed{false};
i2c_master_dev_handle_t cameraDevice=nullptr;
bool permitted(uint8_t address) {
  return address==rehber_v10::CameraBoardProfile::address && cameraDevice && !cancelled.load() && !failed.load();
}
int reject(){failed.store(true);return -1;}
}
namespace rehber_v10 {
void cameraSccbBeginRequest(){cancelled.store(false);failed.store(false);}
void cameraSccbCancel(){cancelled.store(true);}
bool cameraSccbCancelled(){return cancelled.load();}
bool cameraSccbFailed(){return failed.load();}
bool cameraSccbCleanup(){return SCCB_Deinit()==ESP_OK;}
}
// Application-owned implementations of the pinned esp32-camera SCCB ABI.
// Defining every entry prevents extraction of the SDK's one-second SCCB driver.
extern "C" {
int SCCB_Init(int,int){return reject();}  // require externally owned bus0
int SCCB_Deinit(){
  if(!cameraDevice)return ESP_OK;
  const esp_err_t result=i2c_master_bus_rm_device(cameraDevice);
  if(result==ESP_OK)cameraDevice=nullptr;else failed.store(true);
  return result;
}
int SCCB_Use_Port(int port){
  if(port!=0 || cancelled.load() || cameraDevice)return reject();
  i2c_master_bus_handle_t bus=nullptr;
  if(i2c_master_get_bus_handle(port,&bus)!=ESP_OK)return reject();
  i2c_device_config_t config={};
  config.dev_addr_length=I2C_ADDR_BIT_LEN_7;
  config.device_address=rehber_v10::CameraBoardProfile::address;config.scl_speed_hz=100000;
  if(i2c_master_bus_add_device(bus,&config,&cameraDevice)!=ESP_OK)return reject();
  return ESP_OK;
}
int SCCB_Install_Device(uint8_t address){return permitted(address)?ESP_OK:-1;}
int SCCB_Probe(uint8_t address){
  if(!permitted(address))return ESP_ERR_NOT_FOUND;
  // Only probe the selected camera address; do not scan the charger/expander bus.
  i2c_master_bus_handle_t bus=nullptr;
  if(i2c_master_get_bus_handle(0,&bus)!=ESP_OK)return reject();
  const esp_err_t result=i2c_master_probe(bus,address,5);
  if(result!=ESP_OK)failed.store(true);
  return result;
}
uint8_t SCCB_Read(uint8_t address,uint8_t reg){
  if(rehber_v10::CameraBoardProfile::ov3660 || !permitted(address)){reject();return 0xff;}
  uint8_t value=0xff;
  // Separate STOP phases match the sensor's SCCB register-read procedure.
  if(i2c_master_transmit(cameraDevice,&reg,1,5)!=ESP_OK || cancelled.load() ||
     i2c_master_receive(cameraDevice,&value,1,5)!=ESP_OK){reject();return 0xff;}
  return value;
}
int SCCB_Write(uint8_t address,uint8_t reg,uint8_t value){
  if(rehber_v10::CameraBoardProfile::ov3660 || !permitted(address))return reject();
  const uint8_t data[2]={reg,value};
  return i2c_master_transmit(cameraDevice,data,2,5)==ESP_OK?0:reject();
}
// Register width is explicit: a request from an unexpected sensor cannot be
// silently truncated. OV3660 register addresses are transmitted MSB first.
uint8_t SCCB_Read16(uint8_t address,uint16_t reg){
  if(!rehber_v10::CameraBoardProfile::ov3660 || !permitted(address)){reject();return 0xff;}
  const uint8_t bytes[2]={uint8_t(reg>>8),uint8_t(reg)};
  uint8_t value=0xff;
  if(i2c_master_transmit_receive(cameraDevice,bytes,2,&value,1,5)!=ESP_OK){reject();return 0xff;}
  return value;
}
int SCCB_Write16(uint8_t address,uint16_t reg,uint8_t value){
  if(!rehber_v10::CameraBoardProfile::ov3660 || !permitted(address))return reject();
  const uint8_t bytes[3]={uint8_t(reg>>8),uint8_t(reg),value};
  return i2c_master_transmit(cameraDevice,bytes,3,5)==ESP_OK?0:reject();
}
uint16_t SCCB_Read_Addr16_Val16(uint8_t,uint16_t){reject();return 0xffff;}
int SCCB_Write_Addr16_Val16(uint8_t,uint16_t,uint16_t){return reject();}
}
