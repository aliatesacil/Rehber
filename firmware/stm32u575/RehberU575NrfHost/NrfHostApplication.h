#ifndef REHBER_U575_NRF_HOST_APPLICATION_H
#define REHBER_U575_NRF_HOST_APPLICATION_H
#include "Stm32NrfBoard.h"
#include "NrfPositionClient.h"
namespace rehber_v11 {
struct HostStatus {NrfBoardState power=NrfBoardState::Uninitialized;NrfBoardFault powerFault=NrfBoardFault::None;NrfProbeState identity=NrfProbeState::Idle;NrfPositionState gnss=NrfPositionState::Idle;bool fix=false,utcQualified=false;int32_t lat_e7=0,lon_e7=0;uint32_t accuracy_mm=0;};
class NrfHostApplication {
 NrfBoardController power_;NrfModelProbe probe_;NrfPositionClient gps_;NrfBoardHal& io_;
 HostStatus status_{};bool initialized_=false,lastRead_=false,lastStop_=false,rawRead_=false,rawStop_=false;
 uint32_t readAt_=0,stopAt_=0,readyAt_=0;bool requested_=false,probeStarted_=false,gpsStarted_=false;NrfBoardState previous_=NrfBoardState::Uninitialized;
 void stop(){probe_.cancel();gps_.cancel();requested_=probeStarted_=gpsStarted_=false;power_.stop();}
 public:
 NrfHostApplication(NrfBoardHal& io,NrfSerialIo& serial):power_(io),probe_(serial),gps_(serial),io_(io){}
 bool begin(bool readPressed,bool stopPressed){if(initialized_)return false;rawRead_=lastRead_=readPressed;rawStop_=lastStop_=stopPressed;readAt_=stopAt_=io_.nowMs();initialized_=power_.begin();return initialized_;}
 const HostStatus& status()const{return status_;}
 void poll(bool readPressed,bool stopPressed){
  if(!initialized_)return;
  const uint32_t now=io_.nowMs();
  if(readPressed!=rawRead_){rawRead_=readPressed;readAt_=now;}
  if(stopPressed!=rawStop_){rawStop_=stopPressed;stopAt_=now;}
  bool readEdge=false,stopEdge=false;
  if(rawRead_!=lastRead_&&uint32_t(now-readAt_)>=20){lastRead_=rawRead_;readEdge=lastRead_;}
  if(rawStop_!=lastStop_&&uint32_t(now-stopAt_)>=20){lastStop_=rawStop_;stopEdge=lastStop_;}
  if(stopEdge||lastStop_)stop();
  else if(readEdge&&power_.state()==NrfBoardState::Off){requested_=power_.start();probeStarted_=gpsStarted_=false;}
  power_.poll();
  if(power_.state()!=previous_){previous_=power_.state();if(power_.ready())readyAt_=io_.nowMs();}
  if(power_.state()==NrfBoardState::Fault||power_.state()==NrfBoardState::Held){probe_.cancel();gps_.cancel();requested_=probeStarted_=gpsStarted_=false;}
  if(requested_&&power_.ready()){
   if(!probeStarted_&&uint32_t(io_.nowMs()-readyAt_)>=500){probeStarted_=true;if(!probe_.begin())stop();}
   if(probeStarted_)probe_.poll();
   if(probe_.state()==NrfProbeState::Failed)stop();
   if(probe_.state()==NrfProbeState::Matched&&!gpsStarted_){gpsStarted_=true;if(!gps_.begin())stop();}
   if(gpsStarted_)gps_.poll();
   if(gps_.state()==NrfPositionState::Fault)stop();
  }
  status_={};status_.power=power_.state();status_.powerFault=power_.fault();status_.identity=probe_.state();status_.gnss=gps_.state();
  NrfPosition p;if(gps_.fix(io_.nowMs(),p)){status_.fix=true;status_.utcQualified=p.utcQualified;status_.lat_e7=p.sample.lat_e7;status_.lon_e7=p.sample.lon_e7;status_.accuracy_mm=p.sample.accuracy_mm;}
 }
};
}
#endif
