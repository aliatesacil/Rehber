#ifndef REHBER_U575_PERSISTENT_APPLICATION_H
#define REHBER_U575_PERSISTENT_APPLICATION_H
#include "Stm32NrfBoard.h"
#include "Stm32NavHaptic.h"
#include "NrfRouteAdapter.h"
#include "ReadSession.h"
#include "RouteStore.h"
namespace rehber_v11 {
struct HostStatus {
 NrfBoardState power=NrfBoardState::Uninitialized;NrfBoardFault powerFault=NrfBoardFault::None;NrfProbeState identity=NrfProbeState::Idle;NrfPositionState gnss=NrfPositionState::Idle;
 bool fix=false,utcQualified=false;int32_t lat_e7=0,lon_e7=0;uint32_t accuracy_mm=0;
 rehber_v10::GuidanceState route=rehber_v10::GuidanceState::Stopped;rehber_v10::HapticState haptic=rehber_v10::HapticState::Off;
 uint16_t waypoint=0,routeCount=0;bool motorHealthy=false,navigationFault=false,routeCompleted=false;
 rehber_v10::StoreResult storedRoute=rehber_v10::StoreResult::Missing;bool restoreAttempted=false;
};
class NrfHostApplication {
 NrfBoardController power_;NrfModelProbe probe_;NrfPositionClient gps_;NrfBoardHal& io_;NavigationMotorIo& motor_;
 rehber_v10::HapticCues haptic_;rehber_v10::RouteGuidance route_;rehber_v10::ReadButton button_;
 HostStatus status_{};bool initialized_=false,requested_=false,probeStarted_=false,gpsStarted_=false,navigationPending_=false,navigationFault_=false,completed_=false;
 rehber_v10::RouteStore* store_;bool restored_=false;rehber_v10::StoreResult storeResult_=rehber_v10::StoreResult::Missing;
 uint32_t readyAt_=0;NrfBoardState previous_=NrfBoardState::Uninitialized;
 bool modemIdle()const{return power_.state()==NrfBoardState::Off||power_.state()==NrfBoardState::AuxiliaryReady;}
 void stop(){route_.stop();probe_.cancel();gps_.cancel();requested_=probeStarted_=gpsStarted_=navigationPending_=false;power_.stop();}
 bool start(bool navigation){
  if(!initialized_||!motor_.healthy()||!modemIdle()||(navigation&&route_.count()<2))return false;
  route_.stop();probe_.cancel();gps_.cancel();completed_=false;navigationFault_=false;
  requested_=power_.start();probeStarted_=gpsStarted_=false;navigationPending_=requested_&&navigation;return requested_;
 }
 public:
 NrfHostApplication(NrfBoardHal& io,NrfSerialIo& serial,NavigationMotorIo& motor,rehber_v10::RouteStore* store=nullptr):power_(io),probe_(serial),gps_(serial),io_(io),motor_(motor),haptic_(motor),route_(haptic_),store_(store){}
 bool begin(bool readPressed,bool stopPressed){
  if(initialized_||!motor_.healthy())return false;
  motor_.allOff();if(!motor_.healthy())return false;
  haptic_.begin(io_.nowMs());if(!motor_.healthy())return false;
  button_.gesture(io_.nowMs(),readPressed,stopPressed,false,false);initialized_=power_.begin();return initialized_;
 }
 bool vitalsAcquire(){return initialized_&&power_.vitalsAcquire();}
 bool vitalsRelease(){return power_.vitalsRelease();}
 bool vitalsLeaseActive()const{return power_.vitalsLeaseActive();}
 bool vitalsPreReady()const{return power_.vitalsPreReady();}
 bool cameraLeaseActive()const{return power_.cameraLeaseActive();}
 bool cameraAcquire(){return false;} // Serial target: legacy DVP rails cannot acquire.
 bool cameraRelease(){return !requested_&&power_.cameraRelease();}
 bool cameraPeripheralsSafe()const{return power_.peripheralsSafe();}
 bool cameraPeripheralHealthy(){return !requested_&&power_.peripheralHealthy();}
 bool cameraPeripheralOutput(uint8_t bit,bool high){(void)bit;(void)high;return false;}
 void cameraPeripheralFault(){stop();power_.peripheralFault();}
 bool serviceReady()const{return initialized_&&motor_.healthy()&&!requested_&&power_.state()==NrfBoardState::Off&&power_.peripheralsSafe()&&!power_.cameraLeaseActive()&&(!store_||restored_);}
 bool loadRoute(const uint8_t* bytes,size_t size){return serviceReady()&&route_.load(bytes,size);}
 bool saveRoute(const uint8_t* bytes,size_t size){
  if(!serviceReady()||!store_||!store_->save(bytes,size))return false;
  if(!route_.load(bytes,size))return false;
  storeResult_=rehber_v10::StoreResult::Ok;completed_=false;return motor_.healthy();
 }
 void cancel(){stop();}
 bool requestNavigation(){return initialized_&&motor_.healthy()&&!requested_&&modemIdle()&&power_.peripheralsSafe()&&!power_.cameraLeaseActive()&&(!store_||restored_)&&start(true);}
 bool readFeedback(rehber_v10::HapticCue cue){
  if(!initialized_||requested_||power_.state()!=NrfBoardState::Off||!motor_.healthy()||route_.state()!=rehber_v10::GuidanceState::Stopped)return false;
  return haptic_.request(cue,io_.nowMs())&&motor_.healthy();
 }
 bool feedbackBusy()const{return haptic_.state()==rehber_v10::HapticState::Gap||haptic_.state()==rehber_v10::HapticState::On;}
 void stopFeedback(){if(!requested_)haptic_.stop();}
 const HostStatus& status()const{return status_;}
 void poll(bool readPressed,bool stopPressed,bool serviceBusy=false,bool externalReadOwner=false,bool externalVitalsOwner=false){
  if(!initialized_)return;
  if(stopPressed||!motor_.healthy()){if(!motor_.healthy())navigationFault_=true;if(power_.vitalsLeaseActive()&&!externalVitalsOwner)power_.vitalsRelease();stop();}
  power_.poll();
  if(store_&&!restored_&&power_.state()==NrfBoardState::Off){restored_=true;storeResult_=store_->restore(route_);}
  if(power_.state()!=previous_){previous_=power_.state();if(power_.ready())readyAt_=io_.nowMs();}
  if(power_.state()==NrfBoardState::Fault||power_.state()==NrfBoardState::Held)stop();
  const auto gesture=button_.gesture(io_.nowMs(),readPressed,externalReadOwner||stopPressed||serviceBusy||!motor_.healthy()||!modemIdle(),false,route_.count()>=2);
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
  if(!requested_&&power_.state()==NrfBoardState::Off&&route_.state()==rehber_v10::GuidanceState::Stopped)haptic_.poll(io_.nowMs());
  if(route_.state()==rehber_v10::GuidanceState::Fault||!motor_.healthy()){navigationFault_=true;stop();}
  else if(route_.state()==rehber_v10::GuidanceState::Arrived&&haptic_.state()==rehber_v10::HapticState::Idle){completed_=true;stop();}
  status_={};status_.storedRoute=storeResult_;status_.restoreAttempted=restored_;status_.power=power_.state();status_.powerFault=power_.fault();status_.identity=probe_.state();status_.gnss=gps_.state();
  NrfPosition p;if(gps_.fix(now,p)){status_.fix=true;status_.utcQualified=p.utcQualified;status_.lat_e7=p.sample.lat_e7;status_.lon_e7=p.sample.lon_e7;status_.accuracy_mm=p.sample.accuracy_mm;}
  status_.route=route_.state();status_.haptic=haptic_.state();status_.waypoint=route_.waypoint();status_.routeCount=route_.count();status_.motorHealthy=motor_.healthy();status_.navigationFault=navigationFault_;status_.routeCompleted=completed_;
 }
};
}
#endif
