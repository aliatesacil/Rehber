#include "../../firmware/esp32/RehberV11/NrfPowerSequence.h"
#include <cassert>
#include <iostream>
using namespace rehber_v11;
struct Clocked:NrfPowerIo {
  uint32_t now=0;bool held=false;
  bool hostTxRtsLow()override{return true;}
  bool uartOutputEnable(bool)override{return true;}
  bool flowOutputEnable(bool)override{return true;}
  bool gpioRequest(bool)override{return true;}
  bool mainPower(bool)override{return true;}
  bool prepareHostUart()override{return true;}
  void holdIoExpanderReset()override{held=true;}
  bool readSupply(NrfSupplySample& s)override{
    ++now;s.sampledAt=now;s.mainMillivolts=0;s.mainPowerGood=s.gpioPowerGood=false;return true;
  }
};
int main(){Clocked io;NrfPowerSequence old(io);assert(old.initialize(io.now));io.now=10;old.poll(io.now);
  assert(io.held&&old.state()==NrfPowerState::FaultHeld&&old.fault()==NrfPowerFault::Sense);
  std::cout<<"PASS: historical policy rejects a fresh sample completed1ms after poll timestamp; new clock-aware controller is covered by delayed-I/O integration scenarios\n";
}
