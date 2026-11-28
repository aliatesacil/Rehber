#include "u575_capture_identity_fixture.h"
#include "../../firmware/stm32u575/RehberU575CaptureIdentity/Stm32CaptureHost.h"
#include <vector>
#include <algorithm>
#include "../../firmware/protocol/CaptureIdentity.h"
#include <array>
using namespace rehber::camera;
static Stm32BridgeGuard* runtime=nullptr;static bool ownerAllow=true,quietBroken=false,linkActive=false,poseValid=true,dispatching=false,openFails=false;static unsigned opens=0,opensInCallback=0,dropEndAck=0;static SerialCameraCallbacks hooks;
static uint8_t ram[imageLimit];static HostFrameStore memoryOwner(ram,sizeof(ram));static Receiver<HostFrameStore> imageRx(memoryOwner);
static CameraTxQueue<> hostTx;static CameraIngress<> hostRx;
extern "C" bool Rehber_BoardStartupReady(){return startOK;}
bool Rehber_HealthAdcPinsReady(){return true;}
extern "C" bool Rehber_BridgeMonitorAllow(){return ownerAllow;}
extern "C" bool Rehber_BridgeCommandAuthorized(){return runtime&&runtime->commandAuthorized();}
extern "C" bool Rehber_LidImageAllowed(){return poseValid;}
extern "C" bool Rehber_SerialUartActive(){return linkActive;}
extern "C" void Rehber_SerialUartClose(){linkActive=false;imageRx.powerLost();hostTx.resetQuiesced();hostRx.resetQuiesced();}
extern "C" bool Rehber_SerialUartQuiet(){return !linkActive&&!quietBroken;}
HostFrameStore& Rehber_SerialImageStore(){return memoryOwner;}
Receiver<HostFrameStore>& Rehber_SerialImageReceiver(){return imageRx;}
struct HostEndpoint {
 bool control(const uint8_t* b,size_t n,uint32_t now){CHECK(linkActive&&hooks.complete());dispatching=true;bool ok=hooks.control(hooks.context,b,n,now);dispatching=false;return ok;}
 bool image(const uint8_t* b,size_t n,uint32_t now){CHECK(linkActive&&hooks.complete());dispatching=true;bool ok=hooks.image(hooks.context,b,n,now);dispatching=false;return ok;}
 void transportFault(){if(hooks.fault)hooks.fault(hooks.context);}
};
static HostEndpoint endpoint;static CameraDispatcher<HostEndpoint> parser(endpoint);
extern "C" bool Rehber_SerialUartRegister(const SerialCameraCallbacks* c){if(linkActive)return false;if(!c){hooks={};return true;}if(!c->complete())return false;hooks=*c;return true;}
extern "C" bool Rehber_SerialUartOpen(const SerialUartQualification* q){if(dispatching)++opensInCallback;if(openFails||!q||!q->all()||!hooks.complete()||!runtime||!runtime->uartReady()||!ownerAllow)return false;parser.resetQuiesced();hostRx.resetQuiesced();linkActive=true;++opens;return true;}
extern "C" bool Rehber_SerialUartControl(const Control* c){return linkActive&&c&&hostTx.sendControl(*c);}
extern "C" bool Rehber_SerialUartImage(const Packet* p){if(!linkActive||!p)return false;if(p->op==Op::Ack&&p->offset==p->total&&p->sequence==(p->total+chunkBytes-1)/chunkBytes+1&&dropEndAck){--dropEndAck;return true;}return hostTx.sendImage(*p);}
struct Driver {
 std::vector<uint8_t> data;uint32_t ticket=0,started=0,delay=2000;uint64_t epoch=0;bool ready=false,held=false;unsigned starts=0;
 Driver(size_t n):data(n){for(size_t i=0;i<n;++i)data[i]=uint8_t(i*61);data[0]=255;data[1]=216;data[n-2]=255;data[n-1]=217;}
 bool begin(uint64_t e,uint32_t t,uint32_t now){++starts;epoch=e;ticket=t;started=now;ready=false;return true;}
 CaptureResult poll(uint32_t now,Control& c){if(uint32_t(now-started)<delay)return CaptureResult::Pending;ready=true;c={ControlOp::Ready,epoch,ticket,uint32_t(data.size()),crc32(data.data(),data.size())};return CaptureResult::Ready;}
 void cancel(){ready=false;}bool acquire(uint64_t e,uint32_t t,uint32_t& n,uint32_t& c){if(!ready||held||e!=epoch||t!=ticket)return false;held=true;n=data.size();c=crc32(data.data(),data.size());return true;}
 bool read(uint32_t at,uint8_t* out,size_t n){if(!held||at>data.size()||n>data.size()-at)return false;std::copy_n(data.data()+at,n,out);return true;}void release(){held=false;}
};
struct Link {CameraTxQueue<> tx;bool sendControl(const Control& c){return tx.sendControl(c);}bool sendImage(const Packet& p){return tx.sendImage(p);}bool discardLink(){tx.resetQuiesced();return true;}};
using Remote=BridgeCaptureSession<Driver,Link>;
struct RemoteEndpoint {Remote& b;bool control(const uint8_t* p,size_t n,uint32_t now){return b.control(p,n,now);}bool image(const uint8_t* p,size_t n,uint32_t now){return b.image(p,n,now);}void transportFault(){b.transportFault();}};
struct IdentityMemory {
 std::array<std::array<uint8_t,16>,64> records_;
 IdentityMemory(){for(auto& row:records_)row.fill(255);}
 bool supported()const{return true;}uint32_t records()const{return records_.size();}
 IdentityRead read(uint32_t i,uint8_t* out){std::copy(records_[i].begin(),records_[i].end(),out);return IdentityRead::Ok;}
 bool program(uint32_t i,const uint8_t* in){for(unsigned j=0;j<16;++j){CHECK(records_[i][j]==255);records_[i][j]=in[j];}return true;}
};
static IdentityMemory identityMemory;
static uint64_t previousEpoch=0;
struct Rig {
 Stm32BridgeGuard guard;Stm32CaptureHost capture;Driver driver;Link remoteLink;Remote remote;RemoteEndpoint remoteEndpoint;CameraDispatcher<RemoteEndpoint> remoteParser;CameraIngress<> remoteRx;uint64_t epoch=0;uint32_t requestAt=0;
 Rig(size_t n=513,uint32_t base=100):capture(guard,memoryOwner,imageRx),driver(n),remote(driver,remoteLink),remoteEndpoint{remote},remoteParser(remoteEndpoint){
  inputReset();test_now=base;bridgePins=false;ownerAllow=poseValid=true;quietBroken=linkActive=dispatching=openFails=false;runtime=&guard;opens=opensInCallback=dropEndAck=0;hooks={};hostTx.resetQuiesced();hostRx.resetQuiesced();parser.resetQuiesced();memoryOwner.cancelAll();imageRx.cancel();adc.Instance=ADC1;adc.Instance->CR=0;adcState=adcConversions=adcStops=advanceAt=extraDelay=0;nestedADC=toggleReady=false;GPIOC->IDR=GPIO_PIN_8;CHECK(Rehber_BridgePinsBegin());guard.begin();CHECK(capture.begin());CaptureIdentity<IdentityMemory> identity(identityMemory);uint32_t ticket=0;CHECK(identity.reserve()&&identity.next(epoch,ticket)&&ticket==1&&epoch>previousEpoch);previousEpoch=epoch;
 }
 ~Rig(){remote.powerLost();capture.stop();}
 void powered(){BridgeCalibration c;c.referenceAndEnvironmentVerified=true;c.host=c.bridge={2000000,0,10,true};CHECK(guard.configure(c,{true,true,true,true,true}));for(unsigned i=0;i<21;++i){++test_now;guard.poll(false);}CHECK(guard.clear()&&guard.on());for(unsigned i=0;i<12;++i){++test_now;guard.poll(false);}GPIOC->IDR|=GPIO_PIN_9;++test_now;guard.poll(false);CHECK(guard.online());}
 void configured(){powered();CHECK(capture.configure({true,true,true,true}));}
 void request(){requestAt=test_now;CHECK(capture.request(epoch,1));}
 static void pump(CameraTxQueue<>& tx,CameraIngress<>& rx){uint8_t b[64];size_t budget=200;while(budget&&!tx.empty()){size_t n=tx.take(b,std::min(sizeof(b),budget));CHECK(n>0);for(size_t i=0;i<n;++i)CHECK(rx.pushFromIsr(b[i],test_now-2));budget-=n;}}
 void step(bool stop=false){++test_now;guard.poll(stop);capture.poll(stop);remote.poll(test_now);if(linkActive){pump(hostTx,remoteRx);pump(remoteLink.tx,hostRx);serviceCameraIngress(remoteRx,remoteParser,test_now);serviceCameraIngress(hostRx,parser,test_now);}}
 void run(){for(unsigned i=0;i<12000;++i){if(capture.state()==uint32_t(HostSessionState::Complete)||capture.state()==uint32_t(HostSessionState::Failed))return;step();}CHECK(false);}
 void success(){CHECK(capture.state()==uint32_t(HostSessionState::Complete)&&!guard.powered()&&!linkActive&&opensInCallback==0&&driver.starts==1);OcrJobInfo j;CHECK(capture.job(j)&&j.bytes==driver.data.size()&&j.requestedAt==requestAt);uint8_t out[512];size_t n;for(uint32_t at=0;at<j.bytes;at+=n){CHECK(capture.read(j.token,at,out,sizeof(out),n)==FrameRead::Data);CHECK(std::equal(out,out+n,driver.data.begin()+at));}CHECK(capture.read(j.token,j.bytes,nullptr,0,n)==FrameRead::End&&n==0);remote.powerLost();CHECK(capture.matches(j.token));guard.cancel();CHECK(capture.matches(j.token));CHECK(capture.release(j.token)&&!capture.matches(j.token));}
 void failed(){CHECK(capture.state()==uint32_t(HostSessionState::Failed)&&!guard.powered()&&!linkActive&&!memoryOwner.captureLeaseHeld()&&opensInCallback==0);remote.powerLost();CHECK(!driver.held);OcrJobInfo j;CHECK(!capture.job(j));}
};
int main(){
 for(size_t n:{4u,513u,524288u})for(uint32_t delay:{0u,2000u})for(uint32_t base:{100u,UINT32_MAX-10u}){Rig r(n,base);r.driver.delay=delay;r.configured();r.request();r.run();r.success();++cases;}
 for(unsigned drops:{1u,4u}){Rig r;r.configured();dropEndAck=drops;r.request();r.run();r.success();++cases;}
 for(unsigned stage=0;stage<3;++stage)for(unsigned fault=0;fault<4;++fault){Rig r;r.driver.delay=10;r.configured();r.request();if(stage>=1)while(r.capture.state()!=uint32_t(HostSessionState::Receiving))r.step();if(stage>=2)while(r.capture.state()!=uint32_t(HostSessionState::AwaitDone))r.step();if(fault==0)poseValid=false;if(fault==1)GPIOC->IDR&=~GPIO_PIN_8;if(fault==2)ownerAllow=false;if(fault==3)hooks.fault(hooks.context);r.step();r.failed();++cases;}
 {Rig r;CHECK(!r.capture.request(r.epoch,1));r.powered();CHECK(!r.capture.request(r.epoch,1));CHECK(!r.capture.configure({}));CHECK(!r.guard.powered()&&!linkActive);++cases;}
 {Rig r;r.configured();poseValid=false;CHECK(!r.capture.request(r.epoch,1)&&opens==0);++cases;}
 {Rig r;r.configured();openFails=true;CHECK(!r.capture.request(r.epoch,1));r.failed();++cases;}
 {Rig r;r.configured();r.request();CHECK(!r.capture.request(r.epoch,2));CHECK(!r.capture.configure({true,true,true,true}));r.step(true);CHECK(r.capture.state()==uint32_t(HostSessionState::Idle)&&!linkActive&&!r.guard.powered());++cases;}
 {Rig r;r.configured();r.request();r.run();OcrJobInfo j;CHECK(r.capture.job(j));CHECK(!r.capture.request(r.epoch,2));OcrToken stale=j.token;++stale.generation;uint8_t out[8];size_t n=12;CHECK(!r.capture.matches(stale)&&!r.capture.release(stale));CHECK(r.capture.read(stale,0,out,8,n)==FrameRead::Invalid&&n==0);r.capture.stop();CHECK(!r.capture.matches(j.token));++cases;}
 {Rig r;r.configured();r.request();r.run();OcrJobInfo j;CHECK(r.capture.job(j));test_now=r.requestAt+60000;CHECK(!r.capture.job(j));++cases;}
 {Rig r;r.configured();r.request();r.run();OcrJobInfo j;CHECK(r.capture.job(j));CHECK(r.capture.release(j.token));CHECK(!r.capture.request(r.epoch,1)&&!linkActive);++cases;}
 // Wrong incoming identity fails the real registered callback and never reopens
 // the parser from that callback. This is a synthetic cooperating peer only.
 {Rig r;r.configured();r.request();uint8_t b[32];CHECK(encodeControl({ControlOp::Ready,r.epoch+1,1,513,123},b,32));for(auto c:b)CHECK(hostRx.pushFromIsr(c,test_now));serviceCameraIngress(hostRx,parser,test_now);r.failed();++cases;}
 {Rig r;r.configured();r.request();CHECK(!r.capture.configure({}));r.failed();++cases;}
 std::cout<<"{\"native_capture_scenarios\":"<<cases<<",\"assertions\":"<<checks<<",\"native_GPIO_ADC_guard_and_registered_capture_callbacks\":true,\"serialized_512KiB_transfer\":true,\"wire_model_bytes_per_ms\":200,\"main_cpp_executed\":false,\"physical_test\":false}\n";
}
