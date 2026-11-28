#pragma once
#include "BridgeHardware.h"
#include "BridgeMeasurement.h"
#include "SerialCameraUart.h"
#include "TransportHardware.h"
#include "../../protocol/BridgePowerGuard.h"
class Stm32BridgeGuard {
 bool command_=false,configured_=false,started_=false;uint32_t sequence_=0;
 BridgeCalibration calibration_{};rehber::camera::PowerQualification qualification_{};
 struct Io {
  bool& command;
  bool write(unsigned pin,bool high){command=true;bool ok=Rehber_BridgeOutput(pin,high);command=false;return ok;}
  bool request(bool high){return write(1,high);}bool power(bool high){return write(0,high);}
  bool quietUart(){Rehber_SerialUartClose();return Rehber_SerialUartQuiet();}
  void invalidateAcquisition(){Rehber_SerialImageReceiver().powerLost();}
 } io_{command_};
 rehber::camera::BridgePowerGuard<Io> guard_{io_};
 static bool same(const BridgePins& a,const BridgePins& b){return a.powerHigh==b.powerHigh&&a.requestHigh==b.requestHigh&&a.ready==b.ready&&a.faultN==b.faultN&&a.uartQuiet==b.uartQuiet;}
 public:
 bool commandAuthorized()const{return command_&&configured_&&qualification_.accepted()&&Rehber_BridgeMonitorAllow();}
 bool online()const{return guard_.state()==rehber::camera::PowerState::Online;}
 bool uartReady(){guard_.tick(Rehber_TransportNow());return online();}
 bool powered()const{auto s=guard_.state();return s==rehber::camera::PowerState::Rising||s==rehber::camera::PowerState::ReadyWait||s==rehber::camera::PowerState::Online;}
 void begin(){if(!started_){started_=true;guard_.begin(Rehber_TransportNow());}}
 bool configure(const BridgeCalibration& c,const rehber::camera::PowerQualification& q){
  if(!started_||powered()||!c.valid()||!q.accepted()){guard_.cancel();calibration_={};qualification_={};configured_=false;guard_.qualify({});return false;}
  calibration_=c;qualification_=q;configured_=true;guard_.qualify(q);guard_.begin(Rehber_TransportNow());return true;
 }
 void cancel(){guard_.cancel();}
 void finish(){guard_.finish();}
 bool canAcquire(uint32_t now,bool pose,bool lease){return configured_&&Rehber_BridgeMonitorAllow()&&guard_.canAcquire(now,pose,lease);}
 void poll(bool stop){
  uint32_t now=Rehber_TransportNow();if(!started_)return;
  if(stop){Rehber_SerialImageStore().cancelAll();guard_.cancel();return;}
  if(!configured_){guard_.tick(now);return;}
  if(!Rehber_BridgeMonitorAllow()){guard_.cancel();return;}
  BridgePins before{},after{};BridgeAdcRaw raw{};
  if(!Rehber_BridgeReadPins(&before)||!Rehber_BridgeAdcSnapshot(&raw)||!Rehber_BridgeReadPins(&after)){guard_.powerLost();return;}
  now=Rehber_TransportNow();
  if(!same(before,after)||uint32_t(after.at-before.at)>2){guard_.tick(now);return;} // bounded transition ambiguity; never invent a valid sample
  uint16_t host=0,bridge=0;if(!bridgeConvert(raw,calibration_,host,bridge)){guard_.powerLost();return;}
  rehber::camera::BridgePowerSample s{};s.valid=true;s.at=before.at;s.id=++sequence_;s.hostMv=host;s.bridgeMv=bridge;s.powerHigh=after.powerHigh;s.requestHigh=after.requestHigh;s.ready=after.ready;s.faultN=after.faultN;s.uartQuiet=after.uartQuiet;guard_.poll(now,s);
 }
 bool clear(){return configured_&&guard_.clearFault(Rehber_TransportNow());}
 bool on(){return configured_&&guard_.requestOn(Rehber_TransportNow());}
 void retryShutdown(){guard_.retryShutdown();}
 uint32_t state()const{return uint32_t(guard_.state());}uint32_t fault()const{return uint32_t(guard_.fault());}
 bool shutdownAcknowledged()const{return guard_.shutdownAcknowledged();}
};
