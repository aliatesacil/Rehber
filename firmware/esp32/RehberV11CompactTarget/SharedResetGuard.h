#ifndef REHBER_V11_COMPACT_TARGET_SHAREDRESETGUARD_H
#define REHBER_V11_COMPACT_TARGET_SHAREDRESETGUARD_H
#include "NrfBoardController.h"
namespace rehber_v11 {
struct PeripheralQuiet {
  virtual ~PeripheralQuiet()=default;
  // Loop task only; bounded. Cancel worker, detach clocks, inspect cleanup.
  // Must never access the expander or call back into this HAL.
  virtual bool quiet()=0;
};
// All controller-initiated physical IOX resets go through this guard. The
// initial board.begin() reset is allowed only before peripheral tasks exist.
class SharedResetGuard final:public NrfBoardHal {
 public:
  SharedResetGuard(NrfBoardHal& board,PeripheralQuiet& quiet):board_(board),quiet_(quiet){}
  bool output(uint8_t pin,bool high)override {
    if(pin!=pins::IOX_RESET_N)return board_.output(pin,high);
    if(high)return !pending_ && board_.output(pin,true);
    pending_=true;return finish();
  }
  void poll(){if(pending_)finish();}
  bool pending()const{return pending_;}
  uint32_t nowMs()const override{return board_.nowMs();}
  bool input(uint8_t p,bool& v)override{return board_.input(p,v);}
  bool writeRegister(uint8_t a,uint8_t r,uint8_t v)override{return !pending_&&board_.writeRegister(a,r,v);}
  bool readRegister(uint8_t a,uint8_t r,uint8_t& v)override{return !pending_&&board_.readRegister(a,r,v);}
  bool millivolts(NrfRail r,uint16_t& v)override{return board_.millivolts(r,v);}
  bool uartLow()override{return board_.uartLow();}
  bool uartBegin()override{return !pending_&&board_.uartBegin();}
 private:
  bool finish(){
    if(!quiet_.quiet())return false;
    if(!board_.output(pins::IOX_RESET_N,false))return false;
    pending_=false;return true;
  }
  NrfBoardHal& board_;PeripheralQuiet& quiet_;bool pending_=false;
};
}

#endif // REHBER_V11_COMPACT_TARGET_SHAREDRESETGUARD_H
