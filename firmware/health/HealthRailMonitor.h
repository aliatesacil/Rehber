#pragma once
#include <cstdint>
#include "SingleHealthAdc.h"
namespace rehber::health {
struct RailAdcIo {
 virtual ~RailAdcIo()=default;
 virtual uint32_t nowMs()const=0;
 virtual bool available()const=0;
 virtual uint32_t epoch()const=0;
 virtual uint16_t factoryReference14()const=0;
 virtual bool sample(RailInput,uint16_t&)=0;
 virtual void invalidateReading()=0;
};
// Nominal gain2 from the two10k/10k dividers. No calibrated rail-ready claim,
// LED-current/fast-brownout detection or physiological measurement is provided.
struct HealthRailSnapshot {
 uint16_t nominalLogicMv=0,nominalLedMv=0,nominalVddaMv=0;
 uint16_t rawLogic=0,rawLed=0,rawReferenceBefore=0,rawReferenceAfter=0;
 uint32_t epoch=0,sequence=0,scanStartedAtMs=0,publishedAtMs=0;
};
enum class RailAdcFault:uint8_t {None,Unavailable,Epoch,Factory,Transfer,SlowTransfer,Malformed,Spread,ReferenceDrift,ReferenceRange,ScanTimeout,ServiceGap,Stale,Sequence};
class HealthRailMonitor {
 enum class State:uint8_t {Idle,Scanning,Ready,Fault};
 RailAdcIo& io_;State state_=State::Idle;RailAdcFault fault_=RailAdcFault::None;
 HealthRailSnapshot pending_{};uint16_t average_[4]{},minimum_=16383,maximum_=0,factory_=0;
 uint32_t sum_=0,epoch_=0,sequence_=0,scanAt_=0,lastPoll_=0;uint8_t group_=0,index_=0;
 bool fail(RailAdcFault f){pending_={};state_=State::Fault;fault_=f;io_.invalidateReading();return false;}
 bool live(){
  if(io_.epoch()!=epoch_)return fail(RailAdcFault::Epoch);
  return io_.available()||fail(RailAdcFault::Unavailable);
 }
 static bool divided(uint16_t v,uint32_t vdda,uint16_t& out){
  const uint32_t mv=(uint32_t(v)*vdda*2+8191)/16383;
  if(mv>6600)return false;
  out=uint16_t(mv);return true;
 }
 bool publish(){
  const uint16_t before=average_[0],after=average_[3];
  if(!before||!after)return fail(RailAdcFault::ReferenceRange);
  const uint32_t delta=before>after?before-after:after-before;
  if(delta*100>before)return fail(RailAdcFault::ReferenceDrift); // project1% coherence policy
  const uint32_t ref=(uint32_t(before)+after+1)/2;
  const uint32_t vdda=(uint32_t(factory_)*3000+ref/2)/ref;
  // Check BOTH endpoints, not just an apparently-good average.
  const uint32_t first=(uint32_t(factory_)*3000+before/2)/before;
  const uint32_t last=(uint32_t(factory_)*3000+after/2)/after;
  if(vdda<2700||vdda>3600||first<2700||first>3600||last<2700||last>3600)return fail(RailAdcFault::ReferenceRange);
  if(sequence_==UINT32_MAX)return fail(RailAdcFault::Sequence);
  HealthRailSnapshot out{};
  if(!divided(average_[1],vdda,out.nominalLogicMv)||!divided(average_[2],vdda,out.nominalLedMv))return fail(RailAdcFault::Malformed);
  out.nominalVddaMv=uint16_t(vdda);out.rawLogic=average_[1];out.rawLed=average_[2];out.rawReferenceBefore=before;out.rawReferenceAfter=after;
  out.epoch=epoch_;out.sequence=++sequence_;out.scanStartedAtMs=scanAt_;out.publishedAtMs=io_.nowMs();pending_=out;state_=State::Ready;return true;
 }
 public:
 explicit HealthRailMonitor(RailAdcIo& io):io_(io){}
 bool begin(){
  if(state_!=State::Idle)return false;
  pending_={};epoch_=io_.epoch();factory_=io_.factoryReference14();
  if(!epoch_||epoch_==UINT32_MAX)return fail(RailAdcFault::Epoch);
  if(!factory_||factory_>=16383)return fail(RailAdcFault::Factory);
  if(!io_.available())return fail(RailAdcFault::Unavailable);
  if(sequence_==UINT32_MAX)return fail(RailAdcFault::Sequence);
  group_=index_=0;sum_=0;minimum_=16383;maximum_=0;for(auto& q:average_)q=0;
  scanAt_=lastPoll_=io_.nowMs();fault_=RailAdcFault::None;state_=State::Scanning;return true;
 }
 void cancel(){pending_={};state_=State::Idle;fault_=RailAdcFault::None;io_.invalidateReading();}
 bool failed()const{return state_==State::Fault;}
 bool busy()const{return state_==State::Scanning;}
 bool pending()const{return state_==State::Ready;}
 RailAdcFault fault()const{return fault_;}
 void poll(){
  if(state_==State::Idle||state_==State::Fault)return;
  if(!live())return;
  const uint32_t now=io_.nowMs();
  if(state_==State::Ready){if(uint32_t(now-pending_.publishedAtMs)>25)fail(RailAdcFault::Stale);return;}
  if(uint32_t(now-lastPoll_)>10){fail(RailAdcFault::ServiceGap);return;}
  if(uint32_t(now-scanAt_)>50){fail(RailAdcFault::ScanTimeout);return;}
  lastPoll_=now;
  const RailInput input=group_==0||group_==3?RailInput::Reference:group_==1?RailInput::Logic:RailInput::Led;
  uint16_t raw=0;const uint32_t at=io_.nowMs();const bool ok=io_.sample(input,raw);
  if(!live())return;
  if(uint32_t(io_.nowMs()-at)>5){fail(RailAdcFault::SlowTransfer);return;}
  if(uint32_t(io_.nowMs()-scanAt_)>50){fail(RailAdcFault::ScanTimeout);return;}
  if(!ok){fail(RailAdcFault::Transfer);return;}
  if(raw>=16383){fail(RailAdcFault::Malformed);return;}
  // Additional group warmup sample discarded; four retained samples averaged.
  // Backend must handle physical channel changes from OTHER ADC clients.
  // This is a project acquisition policy, not calibration.
  if(index_++==0)return;
  sum_+=raw;if(raw<minimum_)minimum_=raw;if(raw>maximum_)maximum_=raw;
  if(index_!=5)return;
  if(maximum_-minimum_>16){fail(RailAdcFault::Spread);return;}
  average_[group_]=uint16_t((sum_+2)/4);
  if(++group_==4){publish();return;}
  index_=0;sum_=0;minimum_=16383;maximum_=0;
 }
 bool take(HealthRailSnapshot& out){
  out={};if(state_!=State::Ready)return false;
  if(!live())return false;
  if(uint32_t(io_.nowMs()-pending_.publishedAtMs)>25)return fail(RailAdcFault::Stale);
  out=pending_;pending_={};state_=State::Idle;return true;
 }
};
}
