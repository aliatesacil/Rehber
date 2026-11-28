#pragma once
#include "Stm32BridgeGuard.h"
#include "../../protocol/CameraCaptureSession.h"
extern "C" bool Rehber_LidImageAllowed(void);
// Foreground only. The sole callback owner outlives UART use; no copies/moves.
// Epoch/ticket must be externally persistent/unique; no such provider supplied.
class Stm32CaptureHost {
 Stm32BridgeGuard& guard_;rehber::camera::HostFrameStore& store_;
 SerialUartQualification uart_{};bool initialized_=false,configured_=false,inCallback_=false;
 struct Link {
  Stm32CaptureHost& owner;
  bool sendControl(const rehber::camera::Control& c){return Rehber_SerialUartControl(&c);}
  bool sendImage(const rehber::camera::Packet& p){return Rehber_SerialUartImage(&p);}
  bool discardLink(){return owner.discard();}
 } link_{*this};
 rehber::camera::HostCaptureSession<Stm32BridgeGuard,Link> session_;
 bool pose(){return Rehber_LidImageAllowed();}
 bool discard(){
  Rehber_SerialUartClose();
  // A fault callback/STOP may close a link while the parser is dispatching.
  // Never reset/reopen that parser from its own callback stack.
  if(inCallback_||!configured_||!guard_.uartReady())return Rehber_SerialUartQuiet();
  return Rehber_SerialUartOpen(&uart_);
 }
 static bool control(void* context,const uint8_t* bytes,size_t n,uint32_t){
  auto& self=*static_cast<Stm32CaptureHost*>(context);if(self.inCallback_)return false;
  self.inCallback_=true;bool ok=self.session_.control(bytes,n,Rehber_TransportNow(),self.pose());self.inCallback_=false;return ok;
 }
 static bool image(void* context,const uint8_t* bytes,size_t n,uint32_t){
  auto& self=*static_cast<Stm32CaptureHost*>(context);if(self.inCallback_)return false;
  self.inCallback_=true;bool ok=self.session_.image(bytes,n,Rehber_TransportNow(),self.pose());self.inCallback_=false;return ok;
 }
 static void fault(void* context){
  auto& self=*static_cast<Stm32CaptureHost*>(context);
  bool previous=self.inCallback_;self.inCallback_=true;self.session_.transportFault();self.inCallback_=previous;
 }
 public:
 Stm32CaptureHost(Stm32BridgeGuard& g,rehber::camera::HostFrameStore& s,rehber::camera::Receiver<rehber::camera::HostFrameStore>& r):guard_(g),store_(s),session_(s,r,g,link_){}
 Stm32CaptureHost(const Stm32CaptureHost&)=delete;Stm32CaptureHost& operator=(const Stm32CaptureHost&)=delete;
 Stm32CaptureHost(Stm32CaptureHost&&)=delete;Stm32CaptureHost& operator=(Stm32CaptureHost&&)=delete;
 ~Stm32CaptureHost(){if(initialized_){session_.stop();Rehber_SerialUartRegister(nullptr);}}
 bool begin(){
  if(initialized_||Rehber_SerialUartActive()||!Rehber_SerialUartQuiet())return false;
  SerialCameraCallbacks c{this,control,image,fault};initialized_=Rehber_SerialUartRegister(&c);return initialized_;
 }
 bool busy()const{auto s=session_.state();return s==rehber::camera::HostSessionState::Capturing||s==rehber::camera::HostSessionState::Receiving||s==rehber::camera::HostSessionState::AwaitDone;}
 bool configure(const SerialUartQualification& q){
  if(!initialized_)return false;
  if(!q.all()){configured_=false;session_.transportFault();guard_.cancel();Rehber_SerialUartClose();return false;}
  if(busy()||!store_.available())return false;
  Rehber_SerialUartClose();uart_=q;configured_=true;return true;
 }
 bool request(uint64_t epoch,uint32_t ticket){return initialized_&&configured_&&!inCallback_&&session_.request(epoch,ticket,Rehber_TransportNow(),pose());}
 void poll(bool stop){if(!initialized_)return;if(stop){session_.stop();return;}session_.poll(Rehber_TransportNow(),pose());}
 void stop(){if(initialized_)session_.stop();}
 bool job(rehber::camera::OcrJobInfo& out){out={};return initialized_&&session_.job(Rehber_TransportNow(),out);}
 rehber::camera::FrameRead read(const rehber::camera::OcrToken& t,uint32_t at,uint8_t* out,size_t capacity,size_t& n){return store_.read(t,at,out,capacity,Rehber_TransportNow(),n);}
 bool matches(const rehber::camera::OcrToken& t){return store_.matches(t,Rehber_TransportNow());}
 bool release(const rehber::camera::OcrToken& t){return store_.release(t,Rehber_TransportNow());}
 uint32_t state()const{return uint32_t(session_.state());}
};
