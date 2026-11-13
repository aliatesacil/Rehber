#ifndef REHBER_U575_NAVIGATION_APPLICATION_H
#define REHBER_U575_NAVIGATION_APPLICATION_H
#include "Stm32NrfBoard.h"
#include "Stm32NavHaptic.h"
#include "NrfRouteAdapter.h"
#include "ReadSession.h"
namespace rehber_v11 {
struct HostStatus {
 NrfBoardState power=NrfBoardState::Uninitialized;NrfBoardFault powerFault=NrfBoardFault::None;NrfProbeState identity=NrfProbeState::Idle;NrfPositionState gnss=NrfPositionState::Idle;
 bool fix=false,utcQualified=false;int32_t lat_e7=0,lon_e7=0;uint32_t accuracy_mm=0;
 rehber_v10::GuidanceState route=rehber_v10::GuidanceState::Stopped;rehber_v10::HapticState haptic=rehber_v10::HapticState::Off;
 uint16_t waypoint=0,routeCount=0;bool motorHealthy=false,navigationFault=false,routeCompleted=false;
};
class NrfHostApplication {
 NrfBoardController power_;NrfModelProbe probe_;NrfPositionClient gps_;NrfBoardHal& io_;NavigationMotorIo& motor_;
 rehber_v10::HapticCues haptic_;rehber_v10::RouteGuidance route_;rehber_v10::ReadButton button_;
 HostStatus status_{};bool initialized_=false,requested_=false,probeStarted_=false,gpsStarted_=false,navigationPending_=false,navigationFault_=false,completed_=false;
 uint32_t readyAt_=0;NrfBoardState previous_=NrfBoardState::Uninitialized;
 void stop(){route_.stop();probe_.cancel();gps_.cancel();requested_=probeStarted_=gpsStarted_=navigationPending_=false;power_.stop();}
 bool start(bool navigation){
  if(!initialized_||!motor_.healthy()||power_.state()!=NrfBoardState::Off||(navigation&&route_.count()<2))return false;
  route_.stop();probe_.cancel();gps_.cancel();completed_=false;navigationFault_=false;
  requested_=power_.start();probeStarted_=gpsStarted_=false;navigationPending_=requested_&&navigation;return requested_;
 }
 public:
 NrfHostApplication(NrfBoardHal& io,NrfSerialIo& serial,NavigationMotorIo& motor):power_(io),probe_(serial),gps_(serial),io_(io),motor_(motor),haptic_(motor),route_(haptic_){}
 bool begin(bool readPressed,bool stopPressed){
  if(initialized_||!motor_.healthy())return false;
  motor_.allOff();if(!motor_.healthy())return false;
  button_.gesture(io_.nowMs(),readPressed,stopPressed,false,false);initialized_=power_.begin();return initialized_;
 }
 bool loadRoute(const uint8_t* bytes,size_t size){return initialized_&&!requested_&&power_.state()==NrfBoardState::Off&&route_.load(bytes,size);}
 void cancel(){stop();}
 const HostStatus& status()const{return status_;}
 void poll(bool readPressed,bool stopPressed){
  if(!initialized_)return;
  if(stopPressed||!motor_.healthy()){if(!motor_.healthy())navigationFault_=true;stop();}
  power_.poll();
  if(power_.state()!=previous_){previous_=power_.state();if(power_.ready())readyAt_=io_.nowMs();}
  if(power_.state()==NrfBoardState::Fault||power_.state()==NrfBoardState::Held)stop();
  const auto gesture=button_.gesture(io_.nowMs(),readPressed,stopPressed||!motor_.healthy()||power_.state()!=NrfBoardState::Off,false,route_.count()>=2);
  if(gesture==rehber_v10::ReadGesture::Short)start(false); // GPS-only diagnostic; OCR port remains separate work.
  else if(gesture==rehber_v10::ReadGesture::Navigation)start(true);
  if(requested_&&power_.ready()){
   if(!probeStarted_&&uint32_t(io_.nowMs()-readyAt_)>=500){probeStarted_=true;if(!probe_.begin())stop();}
   if(probeStarted_)probe_.poll();
   if(probe_.state()==NrfProbeState::Failed)stop();
   if(probe_.state()==NrfProbeState::Matched&&!gpsStarted_){gpsStarted_=true;if(!gps_.begin())stop();}
   if(gpsStarted_)gps_.poll();
   if(gps_.state()==NrfPositionState::Fault)stop();
   if(navigationPending_&&gps_.state()==NrfPositionState::Running){navigationPending_=false;if(!route_.start(io_.nowMs(),true)){navigationFault_=true;stop();}}
  }
  rehber_v10::GnssFix fix;const uint32_t now=io_.nowMs();const bool usable=power_.ready()&&routeFix(gps_,now,fix);
  route_.poll(usable?&fix:nullptr,now,stopPressed||!motor_.healthy());
  if(route_.state()==rehber_v10::GuidanceState::Fault||!motor_.healthy()){navigationFault_=true;stop();}
  else if(route_.state()==rehber_v10::GuidanceState::Arrived&&haptic_.state()==rehber_v10::HapticState::Idle){completed_=true;stop();}
  status_={};status_.power=power_.state();status_.powerFault=power_.fault();status_.identity=probe_.state();status_.gnss=gps_.state();
  NrfPosition p;if(gps_.fix(now,p)){status_.fix=true;status_.utcQualified=p.utcQualified;status_.lat_e7=p.sample.lat_e7;status_.lon_e7=p.sample.lon_e7;status_.accuracy_mm=p.sample.accuracy_mm;}
  status_.route=route_.state();status_.haptic=haptic_.state();status_.waypoint=route_.waypoint();status_.routeCount=route_.count();status_.motorHealthy=motor_.healthy();status_.navigationFault=navigationFault_;status_.routeCompleted=completed_;
 }
};
}
#endif
