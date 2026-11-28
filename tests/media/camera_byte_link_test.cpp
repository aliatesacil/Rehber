#include "../../firmware/protocol/CameraByteLink.h"
#include "../../firmware/protocol/BridgePowerGuard.h"
#include <cassert>
#include <iostream>
#include <vector>
#include <algorithm>
#include <thread>
using namespace rehber::camera;
unsigned cases=0;
struct Recorder {
 unsigned controls=0,images=0,faults=0;bool reject=false;std::vector<uint8_t> last;
 bool control(const uint8_t* b,size_t n,uint32_t){Control c;if(reject||!decodeControl(b,n,c))return false;++controls;last.assign(b,b+n);return true;}
 bool image(const uint8_t* b,size_t n,uint32_t){Packet p;if(reject||!decode(b,n,p))return false;++images;last.assign(b,b+n);return true;}
 void transportFault(){++faults;}
};
std::vector<uint8_t> controlWire(){std::vector<uint8_t> b(controlBytes);assert(encodeControl({ControlOp::Request,3,5,0,0},b.data(),b.size()));return b;}
std::vector<uint8_t> imageWire(size_t n){Packet p;p.epoch=3;p.ticket=5;p.op=Op::Data;p.sequence=1;p.total=524288;p.length=n;for(size_t i=0;i<n;++i)p.data[i]=uint8_t(i);std::vector<uint8_t> b(headerBytes+n);assert(encode(p,b.data(),b.size())==b.size());return b;}
struct Driver {
 std::vector<uint8_t> b;uint64_t epoch=0;uint32_t ticket=0,at=0,delay=2000;bool ready=false,held=false;unsigned starts=0;
 explicit Driver(size_t n):b(n){for(size_t i=0;i<n;++i)b[i]=uint8_t(i*37);b[0]=255;b[1]=216;b[n-2]=255;b[n-1]=217;}
 bool begin(uint64_t e,uint32_t t,uint32_t now){epoch=e;ticket=t;at=now;ready=false;++starts;return true;}
 CaptureResult poll(uint32_t now,Control& c){if(uint32_t(now-at)<delay)return CaptureResult::Pending;ready=true;c={ControlOp::Ready,epoch,ticket,uint32_t(b.size()),crc32(b.data(),b.size())};return CaptureResult::Ready;}
 bool acquire(uint64_t e,uint32_t t,uint32_t& n,uint32_t& c){if(held||!ready||e!=epoch||t!=ticket)return false;held=true;n=b.size();c=crc32(b.data(),b.size());return true;}
 bool read(uint32_t at,uint8_t* out,size_t n){if(!held||at>b.size()||n>b.size()-at)return false;std::copy_n(b.data()+at,n,out);return true;}
 void release(){held=false;}void cancel(){ready=false;}
};
struct Link {
 CameraTxQueue<> tx;CameraIngress<>* incoming=nullptr;unsigned drops=0;
 bool sendControl(const Control& c){return tx.sendControl(c);}bool sendImage(const Packet& p){return tx.sendImage(p);}
 bool discardLink(){tx.resetQuiesced();if(incoming)incoming->resetQuiesced();++drops;return true;}
};
struct IO {Receiver<HostFrameStore>* rx;bool mr=false,on=false;bool request(bool b){mr=b;return true;}bool quietUart(){return true;}bool power(bool b){on=b;return true;}void invalidateAcquisition(){rx->powerLost();}};
using Guard=BridgePowerGuard<IO>;using Host=HostCaptureSession<Guard,Link>;using Bridge=BridgeCaptureSession<Driver,Link>;
struct HostEndpoint {Host& host;bool& pose;bool control(const uint8_t* b,size_t n,uint32_t now){return host.control(b,n,now,pose);}bool image(const uint8_t* b,size_t n,uint32_t now){return host.image(b,n,now,pose);}void transportFault(){host.transportFault();}};
struct BridgeEndpoint {Bridge& bridge;bool control(const uint8_t* b,size_t n,uint32_t now){return bridge.control(b,n,now);}bool image(const uint8_t* b,size_t n,uint32_t now){return bridge.image(b,n,now);}void transportFault(){bridge.transportFault();}};
struct Rig {
 std::vector<uint8_t> ram;HostFrameStore store;Receiver<HostFrameStore> rx;IO io;Guard guard;CameraIngress<> hRx,bRx;Link hLink,bLink;Driver driver;bool pose=true;Host host;Bridge bridge;HostEndpoint hEnd;BridgeEndpoint bEnd;CameraDispatcher<HostEndpoint> hParser;CameraDispatcher<BridgeEndpoint> bParser;
 uint32_t now=100,id=0,requestedAt=0;BridgePowerSample sample{};
 explicit Rig(size_t n,uint32_t time=100):ram(n),store(ram.data(),ram.size()),rx(store),io{&rx},guard(io),driver(n),host(store,rx,guard,hLink),bridge(driver,bLink),hEnd{host,pose},bEnd{bridge},hParser(hEnd),bParser(bEnd),now(time){
  hLink.incoming=&hRx;bLink.incoming=&bRx;sample.valid=true;sample.hostMv=3300;sample.faultN=sample.uartQuiet=true;guard.begin(now);guard.qualify({true,true,true,true,true});send();for(unsigned i=0;i<20;++i)advance();assert(guard.clearFault(now)&&guard.requestOn(now));sample.powerHigh=true;sample.bridgeMv=3300;for(unsigned i=0;i<6;++i)advance();sample.requestHigh=true;for(unsigned i=0;i<6;++i)advance();sample.ready=true;advance();assert(guard.state()==PowerState::Online);
 }
 void send(){sample.at=now;sample.id=++id;guard.poll(now,sample);}void advance(){++now;send();}
 void pump(CameraTxQueue<>& tx,CameraIngress<>& rx,size_t budget=200){uint8_t bytes[64];while(budget&&!tx.empty()){size_t n=tx.take(bytes,std::min(budget,sizeof(bytes)));assert(n);for(size_t i=0;i<n;++i)assert(rx.pushFromIsr(bytes[i],now));budget-=n;}}
 void step(){advance();host.poll(now,pose);bridge.poll(now);pump(hLink.tx,bRx);pump(bLink.tx,hRx);serviceCameraIngress(bRx,bParser,now);serviceCameraIngress(hRx,hParser,now);}
 void start(){requestedAt=now;assert(host.request(3,5,now,true));}
 void run(){for(unsigned i=0;i<11000;++i){if(host.state()==HostSessionState::Failed||host.state()==HostSessionState::Complete)return;step();}assert(false);}
 void success(){assert(host.state()==HostSessionState::Complete&&!io.on&&!driver.held&&driver.starts==1&&!hParser.failed()&&!bParser.failed());OcrJobInfo j;assert(host.job(now,j)&&j.requestedAt==requestedAt);uint8_t b[512];size_t n;for(uint32_t at=0;at<j.bytes;at+=n){assert(store.read(j.token,at,b,sizeof(b),now,n)==FrameRead::Data);assert(std::equal(b,b+n,driver.b.begin()+at));}bridge.powerLost();}
};
int main(){
 // Every split point, byte-at-a-time, mixed frames and max552-byte storage.
 for(auto bytes:{controlWire(),imageWire(0),imageWire(1),imageWire(512)})for(size_t split=0;split<=bytes.size();++split){Recorder e;CameraDispatcher<Recorder> p(e);for(size_t i=0;i<bytes.size();++i)assert(p.feed(bytes[i],i<split?100:104,104));assert(!p.pendingBytes()&&e.controls+e.images==1&&e.last==bytes);++cases;}
 {Recorder e;CameraDispatcher<Recorder> p(e);for(auto b:{controlWire(),imageWire(512),controlWire()})for(auto c:b)assert(p.feed(c,100,100));assert(e.controls==2&&e.images==1);++cases;}
 // Malformed prefix/version/oversize/reserved and bad CRC latch; no resync.
 for(unsigned mode=0;mode<9;++mode){Recorder e;CameraDispatcher<Recorder> p(e);auto b=mode>=5?controlWire():imageWire(512);if(mode<5)b[mode]^=1;if(mode==5)b[6]=1;if(mode==6)b[7]=1;if(mode==7)b.back()^=1;if(mode==8){b=imageWire(512);p16(b.data()+6,513);}for(auto c:b)if(!p.feed(c,100,100))break;assert(p.failed()&&e.faults==1&&!e.controls&&!e.images);for(auto c:controlWire())assert(!p.feed(c,100,100));p.fault();assert(e.faults==1);p.resetQuiesced();for(auto c:controlWire())assert(p.feed(c,101,101));assert(e.controls==1);++cases;}
 // Fragment deadlines apply from original arrival even if dequeue is late.
 for(uint32_t base:{100u,UINT32_MAX-10u}){
  {Recorder e;CameraDispatcher<Recorder> p(e);assert(p.feed('R',base,base));p.poll(base+19);assert(!p.failed());p.poll(base+20);assert(p.failed()&&e.faults==1);++cases;}
  for(unsigned mode=0;mode<3;++mode){Recorder e;CameraDispatcher<Recorder> p(e);if(mode==0)assert(!p.feed('R',base,base+6));if(mode==1)assert(!p.feed('R',base+1,base));if(mode==2){assert(p.feed('R',base,base));assert(!p.feed('C',base-1,base));}assert(p.failed());++cases;}
 }
 {Recorder e;e.reject=true;CameraDispatcher<Recorder> p(e);for(auto c:controlWire())if(!p.feed(c,100,100))break;assert(p.failed()&&e.faults==1);++cases;}
 // Ring full means sticky fault; no silent dropped bytes/partial recovery.
 for(uint32_t seed:{0u,UINT32_MAX-4u}){CameraIngress<8> ring(seed);ReceivedByte e;for(unsigned i=0;i<8;++i)assert(ring.pushFromIsr(i,100+i));for(unsigned i=0;i<8;++i){assert(ring.popForeground(e)&&e.byte==i&&e.at==100+i);}assert(!ring.popForeground(e));for(unsigned i=0;i<8;++i)assert(ring.pushFromIsr(i,100));assert(!ring.pushFromIsr(9,100)&&ring.failed()&&!ring.popForeground(e)&&!ring.pushFromIsr(0,101));ring.resetQuiesced(seed);assert(ring.pushFromIsr(7,102)&&ring.popForeground(e)&&e.byte==7);++cases;}
 // Concurrent producer/consumer validates FIFO and timestamps over 1000000
 // events without overwriting unread slots. No overflow is induced here.
 {CameraIngress<2048> ring(UINT32_MAX-100);constexpr unsigned total=1000000;std::atomic<unsigned> consumed{0};std::thread producer([&]{for(unsigned i=0;i<total;++i){while(i-consumed.load(std::memory_order_acquire)>=1024)std::this_thread::yield();assert(ring.pushFromIsr(uint8_t(i),i));}});for(unsigned i=0;i<total;){ReceivedByte e;if(ring.popForeground(e)){assert(e.byte==uint8_t(i)&&e.at==i);++i;consumed.store(i,std::memory_order_release);}else std::this_thread::yield();}producer.join();assert(!ring.failed());++cases;}
 // Bounded foreground service leaves remaining bytes queued; oldest timestamp
 // is never replaced with service time. Hardware fault is routed immediately.
 {CameraIngress<> r;Recorder e;CameraDispatcher<Recorder> p(e);auto b=imageWire(512);for(auto c:b)assert(r.pushFromIsr(c,100));assert(serviceCameraIngress(r,p,100)==512&&e.images==0);assert(serviceCameraIngress(r,p,100)==40&&e.images==1);++cases;}
 for(unsigned mode=0;mode<3;++mode){CameraIngress<> r;Recorder e;CameraDispatcher<Recorder> p(e);for(auto c:controlWire())assert(r.pushFromIsr(c,100));if(mode==0)r.reportFault();if(mode==1)for(unsigned i=0;i<2048;++i)r.pushFromIsr(0,100);serviceCameraIngress(r,p,mode==2?106:100);assert(p.failed()&&e.faults==1&&!e.controls);++cases;}
 // TX copies are bounded, preserve frame order through slot wrap, and reject
 // overfull queues without emitting a prefix of the new frame.
 for(size_t cap:{1u,17u,64u,1000u}){CameraTxQueue<2> tx;std::vector<uint8_t> actual,expected;auto ctrl=Control{ControlOp::Request,3,5,0,0};for(unsigned repeat=0;repeat<5;++repeat){assert(tx.sendControl(ctrl));auto b=controlWire();expected.insert(expected.end(),b.begin(),b.end());uint8_t out[1000];while(!tx.empty()){size_t n=tx.take(out,cap);assert(n&&n<=64&&n<=cap);actual.insert(actual.end(),out,out+n);}}assert(actual==expected);++cases;}
 for(unsigned mode=0;mode<4;++mode){CameraTxQueue<1> tx;assert(tx.sendControl({ControlOp::Request,3,5,0,0}));uint8_t out[64];if(mode==0)assert(!tx.sendControl({ControlOp::Request,3,6,0,0}));if(mode==1)assert(!tx.take(nullptr,64));if(mode==2)assert(!tx.take(out,0));if(mode==3)assert(!tx.take(reinterpret_cast<uint8_t*>(UINTPTR_MAX-1),64));assert(tx.failed()&&!tx.take(out,64));tx.resetQuiesced();assert(tx.empty()&&!tx.failed());++cases;}
 // Full actual session classes over serialized control+image byte stream,
 // real power guard, no whole-frame shortcuts; modeled <=200 bytes/ms/wire.
 for(size_t n:{4u,513u,524288u})for(uint32_t delay:{0u,2000u})for(uint32_t time:{100u,UINT32_MAX-10u}){Rig r(n,time);r.driver.delay=delay;r.start();r.run();r.success();++cases;}
 for(unsigned mode=0;mode<4;++mode){Rig r(513);r.start();r.step();if(mode==0)r.hRx.reportFault();if(mode==1){for(unsigned i=0;i<2049;++i)r.hRx.pushFromIsr(0,r.now);}if(mode==2)r.pose=false;if(mode==3){r.hRx.pushFromIsr('X',r.now);}r.step();assert(r.host.state()==HostSessionState::Failed&&!r.io.on&&r.store.owner()!=FrameOwner::OcrJob);r.bridge.powerLost();assert(!r.driver.held);++cases;}
 std::cout<<"{\"synthetic_cases\":"<<cases<<",\"SPSC_concurrent_events\":1000000,\"host_ingress_bytes\":"<<sizeof(CameraIngress<>)<<",\"host_tx_bytes\":"<<sizeof(CameraTxQueue<>)<<",\"host_parser_bytes\":"<<sizeof(CameraDispatcher<Recorder>)<<",\"full_512KiB_serialized_session\":true,\"physical_test\":false}\n";
}
