#pragma once
#include "CameraSource.h"
#include "CameraByteLink.h"
#include "SerialTxStage.h"
namespace rehber::bridge {
struct SerialQualification {
 bool boardPins=false,railAndIO=false,IRQlatency=false,foregroundSchedule=false;
 bool all()const{return boardPins&&railAndIO&&IRQlatency&&foregroundSchedule;}
};
struct UartSink {
 virtual bool rxFromIsr(uint8_t,uint32_t)=0;
 virtual bool txFromIsr(uint8_t&)=0;
 virtual void faultFromIsr()=0;
};
enum class SerialFault:uint32_t {None,Open,Gap,Transport,Protocol,Stop};
// Hardware contract: open configures a cold UART1, no stock RX/TX driver;
// disableTx interrupts before stage reset; close masks/quiesces its sole same-
// core ISR and requests pad isolation (not a measured quiet ACK). Only one foreground caller on that core.
template<class Backend,class Hardware> class BridgeRuntime final:public UartSink {
 Hardware& hw_;CameraSource<Backend> source_;
 SameCoreIngress ingress_;CameraTxQueue<> tx_;SerialTxStage stage_;
 SameCoreWord active_,irqFault_;bool attempted_=false;uint32_t last_=0;SerialFault fault_=SerialFault::None;
 struct Link {
  BridgeRuntime& owner;
  bool sendControl(const Control& c){return owner.online()&&owner.tx_.sendControl(c);}
  bool sendImage(const Packet& p){return owner.online()&&owner.tx_.sendImage(p);}
  bool discardLink(){return owner.discardTx();}
 } link_;
 BridgeCaptureSession<CameraSource<Backend>,Link> session_;
 CameraDispatcher<BridgeRuntime> parser_;
 bool discardTx(){hw_.disableTx();bool idle=hw_.txIdle();stage_.resetQuiesced();tx_.resetQuiesced();return idle;}
 void shutdown(SerialFault f){
  active_.store(0);hw_.close();
  // HW close must be quiescent BEFORE resetting ISR-shared queues or stage.
  session_.powerLost();stage_.resetQuiesced();tx_.resetQuiesced();ingress_.resetQuiesced();fault_=f;
 }
 public:
 BridgeRuntime(Backend& b,Hardware& h):hw_(h),source_(b),link_{*this},session_(source_,link_),parser_(*this){}
 BridgeRuntime(const BridgeRuntime&)=delete;BridgeRuntime& operator=(const BridgeRuntime&)=delete;
 bool open(const CameraPins& p,const Qualification& cq,const SerialQualification& sq,uint32_t now){
  if(attempted_||!sq.all()||!source_.configure(p,cq))return false;
  attempted_=true;parser_.resetQuiesced();ingress_.resetQuiesced();tx_.resetQuiesced();stage_.resetQuiesced();irqFault_.store(0);
  if(!hw_.open(*this)){shutdown(SerialFault::Open);return false;}
  last_=now;fault_=SerialFault::None;active_.store(1);if(!hw_.enableRx()){shutdown(SerialFault::Open);return false;}return true;
 }
 bool online()const{return active_.load()!=0;}
 SerialFault fault()const{return fault_;}SourcePhase sourcePhase()const{return source_.phase();}
 BridgeSessionState sessionState()const{return session_.state();}
 void work(){source_.work();} // Sole camera worker task.
 void stop(){if(online())shutdown(SerialFault::Stop);else source_.cancel();}
 bool rxFromIsr(uint8_t b,uint32_t at)override{return online()&&ingress_.pushFromIsr(b,at);}
 bool txFromIsr(uint8_t& b)override{return online()&&stage_.nextFromIsr(b);}
 void faultFromIsr()override{irqFault_.store(1);ingress_.reportFault();}
 bool control(const uint8_t* b,size_t n,uint32_t now){return online()&&session_.control(b,n,now);}
 bool image(const uint8_t* b,size_t n,uint32_t now){return online()&&session_.image(b,n,now);}
 void transportFault(){irqFault_.store(1);}
 void poll(uint32_t now){
  if(!online())return;
  if(uint32_t(now-last_)>2){shutdown(SerialFault::Gap);return;}last_=now;
  if(irqFault_.load()){shutdown(SerialFault::Transport);return;}
  parser_.poll(now);if(ingress_.failed())parser_.fault();
  ReceivedByte e;for(size_t count=0;count<ingressServiceBytes&&!parser_.failed()&&ingress_.popForeground(e);++count){if(ingress_.failed()){parser_.fault();break;}if(!parser_.feed(e.byte,e.at,now))break;}
  if(ingress_.failed())parser_.fault();
  if(irqFault_.load()||parser_.failed()||ingress_.failed()){shutdown(SerialFault::Transport);return;}
  session_.poll(now);
  if(session_.state()==BridgeSessionState::Failed){shutdown(SerialFault::Protocol);return;}
  if(tx_.failed()){shutdown(SerialFault::Transport);return;}
  if(!stage_.busy()&&stage_.fill(tx_))hw_.enableTx();
  if(tx_.failed())shutdown(SerialFault::Transport);
 }
};
}
