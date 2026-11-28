#pragma once
#include "HallOneShot.h"
#include "LidHardware.h"
#include "LidPwmBounds.h"
#include "LidSliderFeedback.h"
#include <cmath>
namespace rehber::lid {
struct MotionProfile {
 RehberLidPwmProfile pwm{};HallCalibration hall{};SliderProfile slider{};
 bool guardVerified=false,clutchVerified=false,adcVerified=false;
 // Physical passive holding over wrist orientations, temperature and loads.
 // A short Hall settle or the guard/clutch flag does not qualify this.
 bool passiveHoldVerified=false;
 uint16_t softwareTrip_mA=0;float currentGain=1,currentOffset_mA=0,railGain=1;
};
struct MotionSample {HallValue hall{};RehberLidElectrical electrical{};bool edge=false,stopReleased=false,healthy=false,q=false,valid=false;SliderValue slider{};};
struct MotionIo {
 virtual ~MotionIo()=default;virtual uint32_t now()const=0;
 virtual bool acquire()=0;virtual bool release()=0;
 virtual bool output(RehberLidOutput,bool)=0;
 virtual bool pwmStart(const RehberLidPwmProfile&,uint16_t)=0;virtual bool pwmPulse(uint16_t)=0;virtual bool pwmHealthy()const=0;
 virtual bool cut()=0;virtual bool quiet()const=0;
 virtual bool sensorBegin(const HallCalibration&)=0;virtual void sensorPoll()=0;virtual bool sensorFailed()const=0;virtual bool sensorStop()=0;
 virtual bool sample(MotionSample&,bool electrical)=0;
};
enum class MotionPhase:uint8_t {Disabled,SensorInit,OffCheck,Preparing,Arming,Ramping,Moving,Coasting,Settling,Ready,Stopping,Held};
enum class MotionFault:uint8_t {None,Unqualified,Io,Sensor,Stale,Contact,Supply,Overcurrent,Feedback,ServiceGap,Deadline,Drift,Cleanup,SliderFeedback,SliderRange,CouplingSlip};
class LidMotion {
 MotionIo& io_;MotionProfile profile_{};MotionPhase phase_=MotionPhase::Disabled;MotionFault fault_=MotionFault::None;
 bool configured_=false,lease_=false,heartbeat_=false,cancelled_=false;float target_=0,command_=0,originSlider_=0,originAngle_=0;bool originValid_=false;
 uint32_t began_=0,last_=0,phaseAt_=0,hbAt_=0,settleAt_=0,sampleAt_=0;uint8_t arrivalCounter_=0;unsigned arrivalFrames_=0;
 MotionSample lastSample_{};
 bool qualified(const MotionProfile& p)const{
  return pwmQualified(p.pwm)&&sliderQualified(p.slider)&&
   p.hall.verified&&std::isfinite(p.hall.zeroDeg)&&p.hall.zeroDeg>=0&&p.hall.zeroDeg<360&&std::isfinite(p.hall.scale)&&p.hall.scale>=.2f&&p.hall.scale<=5&&
   (p.hall.direction==1||p.hall.direction==-1)&&p.hall.minimumField>=100&&p.hall.maximumField>p.hall.minimumField&&p.hall.maximumField<=32000&&
   p.guardVerified&&p.clutchVerified&&p.adcVerified&&p.passiveHoldVerified&&p.softwareTrip_mA>=50&&p.softwareTrip_mA<=390&&
   std::isfinite(p.currentGain)&&p.currentGain>=.5f&&p.currentGain<=1.5f&&std::isfinite(p.railGain)&&p.railGain>=.8f&&p.railGain<=1.2f&&
   std::isfinite(p.currentOffset_mA)&&std::fabs(p.currentOffset_mA)<=50;
 }
 uint16_t pulse(float angle)const{
  float stroke=originSlider_+lidTravelMm(angle-originAngle_);
  float value=profile_.pwm.pulse_zero_us+(int(profile_.pwm.pulse_nine_us)-int(profile_.pwm.pulse_zero_us))*stroke/9.f;
  return uint16_t(value+.5f);
 }
 void phase(MotionPhase p){phase_=p;phaseAt_=io_.now();}
 void stopWith(MotionFault f,bool cancelled=false){
  if(fault_==MotionFault::None)fault_=f;
  cancelled_=cancelled;
  // No bus transaction comes before physical RUN/REG/timer cut.
  bool ok=io_.cut();heartbeat_=false;arrivalFrames_=0;
  if(!ok){fault_=MotionFault::Cleanup;phase(MotionPhase::Held);return;}
  phase(MotionPhase::Stopping);
 }
 bool fresh(const MotionSample& s,bool electrical,uint32_t now){
  if(!s.valid||!s.hall.valid||!std::isfinite(s.hall.angle)||s.hall.angle<-.5f||s.hall.angle>45.5f||uint32_t(now-s.hall.at)>60){stopWith(MotionFault::Stale);return false;}
  if(!sliderFresh(profile_.slider,s.slider,s.hall.at,now)){stopWith(MotionFault::SliderFeedback);return false;}
  if(originValid_&&std::fabs((s.slider.mm-originSlider_)-lidTravelMm(s.hall.angle-originAngle_))>profile_.slider.maxCouplingDeltaMm){stopWith(MotionFault::CouplingSlip);return false;}
  if(originValid_&&(phase_==MotionPhase::Preparing||phase_==MotionPhase::Arming)&&(std::fabs(s.slider.mm-originSlider_)>profile_.slider.maxStartDriftMm||std::fabs(lidTravelMm(s.hall.angle-originAngle_))>profile_.slider.maxStartDriftMm)){stopWith(MotionFault::SliderFeedback);return false;}
  if(!s.edge||!s.stopReleased){stopWith(MotionFault::Contact);return false;}
  if(electrical&&uint32_t(now-s.electrical.at)>20){stopWith(MotionFault::Stale);return false;}
  if(electrical&&s.electrical.reg_mV*profile_.railGain>4400){stopWith(MotionFault::Supply);return false;}
  return true;
 }
 bool heartbeat(uint32_t now){
  if(uint32_t(now-hbAt_)<10)return true; // Toggle every10ms -> falling edge every20ms, foreground only.
  if(!io_.output(LID_HEARTBEAT,!heartbeat_)){stopWith(MotionFault::Io);return false;}
  heartbeat_=!heartbeat_;hbAt_=io_.now();return true;
 }
 bool releaseLease(){if(lease_){if(!io_.release()){fault_=MotionFault::Cleanup;phase(MotionPhase::Held);return false;}lease_=false;}return true;}
 public:
 explicit LidMotion(MotionIo& io):io_(io){}
 bool configure(const MotionProfile& p){
  if(phase_!=MotionPhase::Disabled||lease_||!io_.quiet())return false;
  if(!qualified(p)){configured_=false;profile_={};return false;}
  profile_=p;configured_=true;return true;
 }
 bool begin(float target){
  if(!configured_||!qualified(profile_)||!std::isfinite(target)||target<0||target>45||lease_||
     (phase_!=MotionPhase::Disabled&&phase_!=MotionPhase::Ready)||!io_.acquire())return false;
  lease_=true;fault_=MotionFault::None;cancelled_=false;target_=target;began_=last_=hbAt_=io_.now();lastSample_={};arrivalFrames_=0;heartbeat_=false;originValid_=false;
  if(!io_.cut()||!io_.output(LID_ADC_ENABLE,false)){stopWith(MotionFault::Io);return false;}
  if(phase_==MotionPhase::Ready&&!io_.sensorStop()){stopWith(MotionFault::Sensor);return false;}
  if(!io_.sensorBegin(profile_.hall)){stopWith(MotionFault::Sensor);return false;}
  phase(MotionPhase::SensorInit);return true;
 }
 void stop(){if(phase_!=MotionPhase::Disabled&&phase_!=MotionPhase::Held&&phase_!=MotionPhase::Stopping)stopWith(MotionFault::None,true);}
 void poll(bool cancel=false){
  if(phase_==MotionPhase::Disabled||phase_==MotionPhase::Held)return;
  uint32_t now=io_.now();
  if(cancel||(phase_==MotionPhase::Ready&&uint32_t(now-phaseAt_)>=30000)){stop();now=io_.now();}
  if(phase_!=MotionPhase::Stopping&&uint32_t(now-last_)>50){stopWith(MotionFault::ServiceGap);now=io_.now();}
  uint32_t dt=uint32_t(now-last_);last_=now;
  if(phase_==MotionPhase::Stopping){
   MotionSample s{};
   // Keep ADC enabled while proving post-switch rail discharge. Missing proof holds the lease.
   if(!io_.output(LID_ADC_ENABLE,true)||!io_.sample(s,true)){if(uint32_t(now-phaseAt_)>500){fault_=MotionFault::Cleanup;phase(MotionPhase::Held);}return;}
   if(s.valid&&uint32_t(io_.now()-s.electrical.at)<=20&&io_.quiet()&&!s.q&&s.electrical.post_mV*profile_.railGain<200){
    if(!io_.sensorStop()||!io_.output(LID_ADC_ENABLE,false)||!releaseLease()){fault_=MotionFault::Cleanup;phase(MotionPhase::Held);return;}
    if(cancelled_&&fault_==MotionFault::None)phase(MotionPhase::Disabled);else phase(MotionPhase::Held);
   }else if(uint32_t(now-phaseAt_)>500){fault_=MotionFault::Cleanup;phase(MotionPhase::Held);}
   return;
  }
  io_.sensorPoll();if(io_.sensorFailed()){stopWith(MotionFault::Sensor);return;}
  MotionSample s{};bool electrical=phase_!=MotionPhase::SensorInit;
  if(!io_.sample(s,electrical)){stopWith(MotionFault::Io);return;}
  now=io_.now();if(uint32_t(now-last_)>20){stopWith(MotionFault::ServiceGap);return;}
  if(phase_==MotionPhase::SensorInit){
   if(!s.edge||!s.stopReleased){stopWith(MotionFault::Contact);return;}
   if(!s.hall.valid||!s.slider.valid){if(uint32_t(now-began_)>600)stopWith(!s.slider.valid?MotionFault::SliderFeedback:MotionFault::Sensor);return;}
   if(!fresh(s,false,now))return;
   if(!io_.output(LID_ADC_ENABLE,true)){stopWith(MotionFault::Io);return;}
   phase(MotionPhase::OffCheck);return;
  }
  if(!fresh(s,true,now))return;
  lastSample_=s;sampleAt_=s.hall.at;
  if(phase_!=MotionPhase::Ready&&uint32_t(now-began_)>12000){stopWith(MotionFault::Deadline);return;}
  if(phase_==MotionPhase::OffCheck){
   if(uint32_t(now-phaseAt_)<2)return;
   if(!io_.quiet()||s.q||s.electrical.post_mV*profile_.railGain>=200){stopWith(MotionFault::Feedback);return;}
   // Observe BOTH sides while the servo is electrically off. A clutch can
   // retain an arbitrary offset after a slip or manual unpowered movement.
   // Never infer its input position from the camera Hall sensor.
   const float targetSlider=s.slider.mm+lidTravelMm(target_-s.hall.angle);
   if(!std::isfinite(targetSlider)||targetSlider<0||targetSlider>9){stopWith(MotionFault::SliderRange);return;}
   originSlider_=s.slider.mm;originAngle_=s.hall.angle;originValid_=true;
   command_=s.hall.angle;
   if(!io_.pwmStart(profile_.pwm,pulse(command_))||!io_.output(LID_REG,true)||!io_.output(LID_RUN,true)){stopWith(MotionFault::Io);return;}
   phase(MotionPhase::Preparing);return;
  }
  if(phase_==MotionPhase::Preparing){
   if(s.q||s.electrical.post_mV*profile_.railGain>=200){stopWith(MotionFault::Feedback);return;}
   if(!io_.pwmHealthy()){stopWith(MotionFault::Io);return;}
   if(!heartbeat(now))return;
   if(s.healthy&&s.electrical.reg_mV*profile_.railGain>=3700){
    if(!io_.pwmPulse(pulse(command_))||!io_.output(LID_ARM,true)){stopWith(MotionFault::Io);return;}
    phase(MotionPhase::Arming);
   }else if(uint32_t(now-phaseAt_)>750)stopWith(MotionFault::Supply);
   return;
  }
  if(phase_==MotionPhase::Arming){
   if(!s.healthy||!io_.pwmHealthy()){stopWith(MotionFault::Feedback);return;}
   if(!heartbeat(now))return;
   if(uint32_t(now-phaseAt_)>=1){if(!io_.output(LID_ARM,false)||!s.q){stopWith(MotionFault::Feedback);return;}phase(MotionPhase::Ramping);}
   return;
  }
  if(phase_==MotionPhase::Ramping||phase_==MotionPhase::Moving){
   float current=s.electrical.current_mA*profile_.currentGain+profile_.currentOffset_mA;
   if(current< -5||current>profile_.softwareTrip_mA){stopWith(MotionFault::Overcurrent);return;}
   if(!s.q||!s.healthy||!io_.pwmHealthy()){stopWith(MotionFault::Feedback);return;}
   if(s.electrical.reg_mV*profile_.railGain<3700){stopWith(MotionFault::Supply);return;}
   if(!heartbeat(now))return;
   float post=s.electrical.post_mV*profile_.railGain;
   if(phase_==MotionPhase::Ramping){if(post>=3700&&post<=4400)phase(MotionPhase::Moving);else if(uint32_t(now-phaseAt_)>500)stopWith(MotionFault::Supply);return;}
   if(post<3700||post>4400){stopWith(MotionFault::Supply);return;}
   float step=8.f*float(dt)/1000.f;
   command_=command_<target_?std::fmin(target_,command_+step):std::fmax(target_,command_-step);
   if(!io_.pwmPulse(pulse(command_))){stopWith(MotionFault::Io);return;}
   if(std::fabs(command_-target_)<.001f&&std::fabs(s.hall.angle-target_)<=.8f){
    if(!arrivalFrames_||s.hall.counter!=arrivalCounter_){arrivalCounter_=s.hall.counter;++arrivalFrames_;}
    if(arrivalFrames_>=2){if(!io_.cut()){fault_=MotionFault::Cleanup;phase(MotionPhase::Held);return;}heartbeat_=false;phase(MotionPhase::Coasting);}
   }else arrivalFrames_=0;
   return;
  }
  if(phase_==MotionPhase::Coasting){
   if(io_.quiet()&&!s.q&&s.electrical.post_mV*profile_.railGain<200){settleAt_=now;phase(MotionPhase::Settling);}
   else if(uint32_t(now-phaseAt_)>500)stopWith(MotionFault::Feedback);
   return;
  }
  if(phase_==MotionPhase::Settling||phase_==MotionPhase::Ready){
   if(!io_.quiet()||s.q||s.electrical.post_mV*profile_.railGain>=200){stopWith(MotionFault::Feedback);return;}
   if(std::fabs(s.hall.angle-target_)>.8f){stopWith(MotionFault::Drift);return;}
   if(phase_==MotionPhase::Settling&&uint32_t(now-settleAt_)>=500){if(releaseLease())phase(MotionPhase::Ready);}
  }
 }
 MotionPhase phase()const{return phase_;}MotionFault fault()const{return fault_;}
 bool busy()const{return phase_!=MotionPhase::Disabled&&phase_!=MotionPhase::Ready&&!(phase_==MotionPhase::Held&&!lease_);}
 bool imageAllowed(uint32_t now)const{return phase_==MotionPhase::Ready&&uint32_t(now-phaseAt_)<30000&&uint32_t(now-sampleAt_)<=60&&uint32_t(now-last_)<=50&&lastSample_.hall.valid&&lastSample_.valid&&uint32_t(now-lastSample_.electrical.at)<=20&&sliderFresh(profile_.slider,lastSample_.slider,lastSample_.hall.at,now);}
 bool configured()const{return configured_;}
};
}
