#ifndef REHBER_V11_COMPACT_TARGET_CAMERASESSION_H
#define REHBER_V11_COMPACT_TARGET_CAMERASESSION_H
#include "NrfSystemController.h"
#include "CameraPower.h"
namespace rehber_v11 {
enum class ShotState {Idle,Starting,Capturing,Stopping,Done,Fault};
enum class ShotFault {None,Cancelled,Timeout,Power,Capture,Cleanup};
// Capture exposes request/cancel/busy/quiescent/result/release. Only the worker
// owns SDK teardown. A stuck worker keeps the session inhibited indefinitely;
// the timeout cancels work, it cannot prove hardware cleanup has completed.
template<class Capture> class CameraSession {
 public:
  CameraSession(NrfSystemController& p,rehber_v10::CameraPower& c,Capture& capture):power_(p),camera_(c),capture_(capture){}
  bool start(uint32_t now){
    if(active()||!capture_.quiescent()||power_.state()!=NrfBoardState::Off||!power_.peripheralsSafe())return false;
    capture_.release();fault_=ShotFault::None;stopIssued_=false;at_=now;
    state_=ShotState::Starting;
    if(!camera_.begin(now)){fault_=ShotFault::Power;state_=ShotState::Stopping;return false;}
    return true;
  }
  void cancel(){if(active()){capture_.cancel();fault_=ShotFault::Cancelled;state_=ShotState::Stopping;}else capture_.release();}
  bool active()const{return state_==ShotState::Starting||state_==ShotState::Capturing||state_==ShotState::Stopping;}
  ShotState state()const{return state_;}
  ShotFault fault()const{return fault_;}
  void poll(uint32_t now){
    if(!active())return;
    // Consume STOP before advancing any startup phase. Otherwise one more
    // rail could turn on in the same loop that begins reverse shutdown.
    if(state_==ShotState::Stopping&&!stopIssued_&&capture_.quiescent()){
      stopIssued_=true;camera_.stop(now);
      // stop() timestamps acknowledged I/O. Do not reuse the older caller's
      // now in poll(); that would underflow elapsed time on a nonzero-latency bus.
      return;
    }
    camera_.poll(now);
    if(camera_.state()==rehber_v10::CameraPowerState::Fault || power_.state()!=NrfBoardState::Off){
      if(fault_==ShotFault::None)fault_=ShotFault::Power;
      capture_.cancel();state_=ShotState::Stopping;
    }
    if(state_!=ShotState::Stopping && uint32_t(now-at_)>=12000){
      fault_=ShotFault::Timeout;capture_.cancel();state_=ShotState::Stopping;
    }
    if(state_==ShotState::Starting&&camera_.interfaceReady()){
      if(!capture_.request()){fault_=ShotFault::Capture;state_=ShotState::Stopping;}
      else state_=ShotState::Capturing;
    }
    if(state_==ShotState::Capturing&&!capture_.busy()){
      if(!capture_.successful())fault_=ShotFault::Capture;
      state_=ShotState::Stopping;
    }
    if(state_!=ShotState::Stopping || capture_.busy())return;
    if(!capture_.quiescent()){
      fault_=ShotFault::Cleanup;
      if(!cleanupHeld_){cleanupHeld_=true;power_.peripheralFault();}
      return; // No reset release or automatic retry after ambiguous DMA cleanup.
    }
    if(camera_.state()==rehber_v10::CameraPowerState::Fault){
      capture_.release();state_=ShotState::Fault;return;
    }
    if(!stopIssued_){stopIssued_=true;camera_.stop(now);}
    if(camera_.state()==rehber_v10::CameraPowerState::Off){
      if(fault_!=ShotFault::None)capture_.release();
      state_=fault_==ShotFault::None?ShotState::Done:ShotState::Fault;
    }
  }
 private:
  NrfSystemController& power_;rehber_v10::CameraPower& camera_;Capture& capture_;
  ShotState state_=ShotState::Idle;ShotFault fault_=ShotFault::None;
  uint32_t at_=0;bool stopIssued_=false,cleanupHeld_=false;
};
}

#endif // REHBER_V11_COMPACT_TARGET_CAMERASESSION_H
