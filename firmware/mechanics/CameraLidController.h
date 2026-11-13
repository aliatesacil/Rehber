#pragma once
#include <cmath>
#include <cstdint>

// Portable prototype only. No board pin, PWM profile or safety qualification implied.
// Foreground calls only; platform must cut power independently on watchdog/CPU failure.
namespace rehber::lid {
struct Config {
  bool strokeCalibrated=false, guardQualified=false, clutchQualified=false;
  float tripCurrentA=0; // Measured/calibrated limit; not inferred from stall force.
};
struct Sample {
  uint32_t at=0;
  float angleDeg=0, supplyV=0, currentA=0;
  bool valid=false, contact=false;
};
struct Io {
  virtual ~Io()=default;
  virtual bool power(bool enabled)=0;
  // Platform maps millimeters to a supplier-verified/calibrated PWM profile.
  virtual bool stroke(float millimeters)=0;
};
enum class Phase { Disabled, Moving, Settling, Ready, Fault };
enum class Fault { None, Unqualified, Input, Stale, Contact, Supply, Current, Output, Deadline, ServiceGap, Drift };
class Controller {
 public:
  explicit Controller(Io& io):io_(io) {}
  static constexpr float maxAngle=45, radiusMm=3, rateDegPerS=8;
  static constexpr uint32_t freshMs=100, serviceMs=50, timeoutMs=12000, settleMs=500;
  static float strokeFor(float degrees) { return radiusMm*degrees*0.017453292519943295f; }
  bool arm(const Config& c) {
    // Explicit reset only. Cut first; never automatically move to closed position.
    config_=c; phase_=Phase::Disabled; fault_=Fault::None; powered_=false;
    if(!io_.power(false)) { phase_=Phase::Fault; fault_=Fault::Output; return false; }
    if(!qualified()) { phase_=Phase::Fault; fault_=Fault::Unqualified; return false; }
    return true;
  }
  bool request(float target, uint32_t now, const Sample& s) {
    if(phase_!=Phase::Disabled && phase_!=Phase::Ready) return false;
    if(!qualified()) return fail(Fault::Unqualified);
    if(!std::isfinite(target) || target<0 || target>maxAngle) return fail(Fault::Input);
    if(!check(now,s)) return false;
    target_=target; command_=s.angleDeg<0?0:(s.angleDeg>maxAngle?maxAngle:s.angleDeg);
    started_=last_=now; sampleAt_=s.at;
    // Load the present position with power off before enabling, minimizing an initial jump.
    if(!io_.stroke(strokeFor(command_)) || !io_.power(true)) return fail(Fault::Output);
    powered_=true; phase_=Phase::Moving; return true;
  }
  void poll(uint32_t now, const Sample& s) {
    if(phase_==Phase::Disabled || phase_==Phase::Fault) return;
    if(uint32_t(now-last_)>serviceMs) { fail(Fault::ServiceGap); return; }
    if(!check(now,s)) return;
    sampleAt_=s.at;
    if(phase_==Phase::Ready) {
      last_=now;
      if(std::fabs(s.angleDeg-target_)>.8f) fail(Fault::Drift);
      return;
    }
    if(uint32_t(now-started_)>=timeoutMs) { fail(Fault::Deadline); return; }
    float step=rateDegPerS*float(uint32_t(now-last_))/1000;
    last_=now;
    if(phase_==Phase::Moving) {
      if(command_<target_) command_=std::fmin(target_,command_+step);
      else command_=std::fmax(target_,command_-step);
      if(!io_.stroke(strokeFor(command_))) { fail(Fault::Output); return; }
      if(std::fabs(command_-target_)<.001f && std::fabs(s.angleDeg-target_)<=.8f) {
        if(!io_.power(false)) { fail(Fault::Output); return; }
        powered_=false; phase_=Phase::Settling; settledAt_=now;
      }
    } else if(phase_==Phase::Settling) {
      // Passive friction hinge must hold with power off; re-driving after drift is forbidden.
      if(std::fabs(s.angleDeg-target_)>.8f) { fail(Fault::Drift); return; }
      if(uint32_t(now-settledAt_)>=settleMs) phase_=Phase::Ready;
    }
  }
  void stop() {
    bool cut=io_.power(false); powered_=false;
    if(!cut) { phase_=Phase::Fault; fault_=Fault::Output; }
    else if(phase_!=Phase::Fault) phase_=Phase::Disabled;
  }
  bool imageAllowed(uint32_t now) const {
    return phase_==Phase::Ready && uint32_t(now-last_)<=serviceMs && uint32_t(now-sampleAt_)<=freshMs;
  }
  Phase phase()const{return phase_;}
  Fault fault()const{return fault_;}
  // Requested output state only. A failed switch requires independent rail feedback.
  bool powerRequested()const{return powered_;}
 private:
  bool qualified() const {
    return config_.strokeCalibrated && config_.guardQualified && config_.clutchQualified &&
      std::isfinite(config_.tripCurrentA) && config_.tripCurrentA>0;
  }
  bool fail(Fault f) {
    fault_=f; phase_=Phase::Fault; powered_=false;
    if(!io_.power(false)) fault_=Fault::Output;
    return false;
  }
  bool check(uint32_t now,const Sample& s) {
    if(!s.valid || !std::isfinite(s.angleDeg) || !std::isfinite(s.supplyV) || !std::isfinite(s.currentA) ||
       s.angleDeg<-.5f || s.angleDeg>45.5f || s.currentA<0) return fail(Fault::Input);
    if(uint32_t(now-s.at)>freshMs) return fail(Fault::Stale);
    if(s.contact) return fail(Fault::Contact);
    if(s.supplyV<3.7f || s.supplyV>4.4f) return fail(Fault::Supply);
    if(s.currentA>config_.tripCurrentA) return fail(Fault::Current);
    return true;
  }
  Io& io_; Config config_{}; Phase phase_=Phase::Disabled; Fault fault_=Fault::None;
  bool powered_=false; float target_=0,command_=0;
  uint32_t started_=0,last_=0,sampleAt_=0,settledAt_=0;
};
} // namespace rehber::lid
