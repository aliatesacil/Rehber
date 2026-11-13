#ifndef REHBER_U575_NRF_BOARD_H
#define REHBER_U575_NRF_BOARD_H
#include "NrfBoardController.h"
#include "NrfModelProbe.h"
#include "TransportHardware.h"
#include "VitalsHardware.h"
namespace rehber_v11 {
/* The inherited8bit pin identifiers are logical IDs, not STM32 pad numbers.
 * Only the three power/reset outputs and main-PG input are accepted here.
 */
class Stm32NrfBoard final:public NrfBoardHal,public NrfSerialIo {
 bool initialized_=false;
 public:
 bool begin(){if(initialized_)return false;initialized_=Rehber_TransportBegin();return initialized_;}
 uint32_t nowMs()const override{return Rehber_TransportNow();}
 bool output(uint8_t pin,bool high)override {
  if(!initialized_)return false;
  if(pin==pins::NRF_BUCK_EN)return Rehber_EndpointOutput(REHBER_EP_BUCK,high);
  if(pin==pins::NRF_MAIN_REQ)return Rehber_EndpointOutput(REHBER_EP_MAIN,high);
  if(pin==pins::IOX_RESET_N)return Rehber_EndpointOutput(REHBER_EP_IOX_RESET,high);
  return false;
 }
 bool input(uint8_t pin,bool& high)override{return initialized_&&pin==pins::NRF_MAIN_PG&&Rehber_EndpointInput(REHBER_EP_MAIN_PG,&high);}
 bool writeRegister(uint8_t a,uint8_t r,uint8_t v)override{return initialized_&&(a==pins::iox::ADDRESS||a==0x75)&&Rehber_RegisterWrite(a,r,v);}
 bool readRegister(uint8_t a,uint8_t r,uint8_t& v)override{return initialized_&&(a==pins::iox::ADDRESS||a==0x75)&&Rehber_RegisterRead(a,r,&v);}
 bool millivolts(NrfRail rail,uint16_t& v)override {
  unsigned channel=rail==NrfRail::System?17:rail==NrfRail::BeforeSwitch?15:rail==NrfRail::Main?16:0;
  return initialized_&&channel&&Rehber_RailMillivolts(channel,&v);
 }
 bool vitalsIsolate()override{return initialized_&&Rehber_VitalsIsolate();}
 bool vitalsLedOff()override{return initialized_&&Rehber_VitalsLedOff();}
 void vitalsInvalidate()override{Rehber_VitalsInvalidate();}
 bool uartLow()override{return initialized_&&Rehber_UartLow();}
 bool uartBegin()override{return initialized_&&Rehber_UartBegin();}
 bool clearRx()override{return initialized_&&Rehber_UartClearRx();}
 int transmit(const uint8_t*p,size_t n)override{return initialized_?Rehber_UartTransmit(p,n):-1;}
 int receive(uint8_t*p,size_t n)override{return initialized_?Rehber_UartReceive(p,n):-1;}
};
}
#endif
