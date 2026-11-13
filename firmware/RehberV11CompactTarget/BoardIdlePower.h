#ifndef REHBER_V11_COMPACT_TARGET_BOARDIDLEPOWER_H
#define REHBER_V11_COMPACT_TARGET_BOARDIDLEPOWER_H
// Included after the application globals, before setup/loop.
bool idleEligible(){
 const auto hs=haptic.state();
 return initialized&&power.state()==NrfBoardState::Off&&power.fault()==NrfBoardFault::None&&
  power.peripheralsSafe()&&peripheralsIdle()&&!readSession.active()&&!transfer.active()&&
  !gps.active()&&!route.active()&&!probePending&&!routePending&&!readHaptic&&
  !upload.active()&&!settingsUpload.active()&&!draining&&
  (hs==rehber_v10::HapticState::Idle||hs==rehber_v10::HapticState::Off);
}
class BoardIdlePower final:public IdlePowerIo {
 public:
 uint32_t nowMs()const override{return millis();}
 bool clock(uint32_t mhz)override{return setCpuFrequencyMhz(mhz);}
 uint32_t cpuMhz()const override{return getCpuFrequencyMhz();}
 uint32_t apbHz()const override{return getApbFrequency();}
 bool wakeRequested()override{
  bool readHigh=false,stopHigh=false;
  // SOF observation is only an activity hint. Correctness never depends on
  // treating its absence as proof of an unplugged cable; USB stays clocked.
  return !board.input(9,readHigh)||!board.input(10,stopHigh)||!readHigh||!stopHigh||
   Serial.available()||Serial.isPlugged()||bool(Serial);
 }
 bool auditOff()override{return idleEligible()&&power.peripheralHealthy();}
 void waitMs(uint32_t ms)override{delay(ms);}
};
BoardIdlePower idleIo;
IdlePower idlePower(idleIo);

#endif // REHBER_V11_COMPACT_TARGET_BOARDIDLEPOWER_H
