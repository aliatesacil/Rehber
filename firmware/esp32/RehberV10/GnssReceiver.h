#pragma once
#include "GnssPower.h"
#include "GnssPosition.h"
namespace rehber_v10 {
struct GnssSerialIo {
  virtual ~GnssSerialIo()=default;
  virtual bool begin()=0;
  virtual void end()=0;
  virtual bool discardInput()=0;
  virtual int read(uint8_t *bytes,size_t capacity)=0; // no blocking; negative=fault
  virtual bool pollPosition()=0; // bounded NAV-PVT poll, no persistent config
};
enum class GnssReceiverFault { None, Power, Serial };
class GnssReceiver {
 public:
  GnssReceiver(GnssPower &power,GnssSerialIo &serial):power_(power),serial_(serial){}
  bool begin(uint32_t now) {
    if(active_)return false;
    position_.reset();fault_=GnssReceiverFault::None;
    power_.begin(now);
    if(power_.state()==GnssPowerState::Fault){fault_=GnssReceiverFault::Power;return false;}
    if(!serial_.begin()){fail(GnssReceiverFault::Serial);return false;}
    active_=true;wasReady_=false;lastService_=now;return true;
  }
  void stop() {
    if(active_)power_.stop(); // isolate UART before releasing its pins
    serial_.end();active_=wasReady_=false;position_.reset();
  }
  void poll(uint32_t now) {
    if(!active_)return;
    position_.expire(now);
    power_.poll(now);
    if(power_.state()==GnssPowerState::Fault){fail(GnssReceiverFault::Power);return;}
    const bool delayed=uint32_t(now-lastService_)>=200;lastService_=now;
    if(!power_.interfaceReady())return;
    if(!wasReady_ || delayed){
      position_.reset();
      if(!serial_.discardInput()){fail(GnssReceiverFault::Serial);return;}
      wasReady_=true;lastPoll_=now-1000;
    }
    uint8_t bytes[128];const int n=serial_.read(bytes,sizeof(bytes));
    if(n<0 || n>int(sizeof(bytes))){fail(GnssReceiverFault::Serial);return;}
    for(int i=0;i<n;++i)position_.feed(bytes[i],now);
    if(uint32_t(now-lastPoll_)>=1000){
      lastPoll_=now;
      if(!serial_.pollPosition()){fail(GnssReceiverFault::Serial);return;}
    }
  }
  bool fix(uint32_t now,GnssFix &out)const{return active_ && power_.interfaceReady() && position_.fix(now,out);}
  bool utc(uint32_t now,GnssUtcSample &out)const{return active_ && power_.interfaceReady() && position_.utc(now,out);}
  bool active()const{return active_;}
  GnssReceiverFault fault()const{return fault_;}
 private:
  void fail(GnssReceiverFault f){power_.stop();serial_.end();active_=wasReady_=false;position_.reset();fault_=f;}
  GnssPower &power_;GnssSerialIo &serial_;GnssPosition position_;
  bool active_=false,wasReady_=false;
  uint32_t lastService_=0,lastPoll_=0;
  GnssReceiverFault fault_=GnssReceiverFault::None;
};
}
