#include "../../firmware/protocol/CameraCaptureSession.h"
#include "../../firmware/protocol/BridgePowerGuard.h"
#include <cassert>
#include <iostream>
#include <vector>
#include <deque>
#include <algorithm>
using namespace rehber::camera;
unsigned cases=0;
struct Wire {bool control;std::vector<uint8_t> bytes;};
struct Link {
 std::deque<Wire> queue;bool failControl=false,failImage=false,failDiscard=false;
 unsigned dropRequest=0,dropReady=0,dropGo=0,dropDone=0,dropEndAck=0,duplicateReady=0;
 bool sendControl(const Control& c){if(failControl)return false;uint8_t b[controlBytes];assert(encodeControl(c,b,sizeof(b)));unsigned* drop=nullptr;
  switch(c.op){case ControlOp::Request:drop=&dropRequest;break;case ControlOp::Ready:drop=&dropReady;break;case ControlOp::Go:drop=&dropGo;break;case ControlOp::Done:drop=&dropDone;break;default:break;}
  if(drop&&*drop){--*drop;return true;}queue.push_back({true,{b,b+sizeof(b)}});if(c.op==ControlOp::Ready&&duplicateReady){--duplicateReady;queue.push_back(queue.back());}return true;
 }
 bool sendImage(const Packet& p){if(failImage)return false;if(p.op==Op::Ack&&p.offset==p.total&&p.sequence==(p.total+chunkBytes-1)/chunkBytes+1&&dropEndAck){--dropEndAck;return true;}uint8_t b[packetBytes];auto n=encode(p,b,sizeof(b));assert(n);queue.push_back({false,{b,b+n}});return true;}
 bool discardLink(){queue.clear();return !failDiscard;}
};
struct Driver {
 std::vector<uint8_t> bytes;uint32_t delay=2000,started=0,ticket=0;uint64_t epoch=0;unsigned begins=0,acquires=0,releases=0,cancels=0;bool begun=false,ready=false,held=false,beginFail=false,pollFail=false,acquireFail=false,readFail=false;unsigned badReady=0,badSource=0;
 explicit Driver(size_t n):bytes(n){for(size_t i=0;i<n;++i)bytes[i]=uint8_t(i*19+7);bytes[0]=255;bytes[1]=216;bytes[n-2]=255;bytes[n-1]=217;}
 bool begin(uint64_t e,uint32_t t,uint32_t now){++begins;epoch=e;ticket=t;started=now;begun=true;ready=false;return !beginFail;}
 CaptureResult poll(uint32_t now,Control& out){if(pollFail)return CaptureResult::Failed;if(!begun||uint32_t(now-started)<delay)return CaptureResult::Pending;ready=true;out={ControlOp::Ready,epoch,ticket,uint32_t(bytes.size()),crc32(bytes.data(),bytes.size())};if(badReady==1)++out.ticket;if(badReady==2)out.bytes=0;if(badReady==3)out.op=ControlOp::Go;return CaptureResult::Ready;}
 void cancel(){++cancels;begun=ready=false;}
 bool acquire(uint64_t e,uint32_t t,uint32_t& total,uint32_t& crc){++acquires;if(acquireFail||!ready||held||e!=epoch||t!=ticket)return false;held=true;total=bytes.size();crc=crc32(bytes.data(),bytes.size());if(badSource==1)--total;if(badSource==2)crc^=1;return true;}
 bool read(uint32_t offset,uint8_t* out,size_t n){if(readFail||!held||offset>bytes.size()||n>bytes.size()-offset)return false;std::copy_n(bytes.data()+offset,n,out);return true;}
 void release(){++releases;held=false;}
};
struct PowerIO {Receiver<HostFrameStore>* rx;bool mr=false,powerOn=false;bool request(bool v){mr=v;return true;}bool quietUart(){return true;}bool power(bool v){powerOn=v;return true;}void invalidateAcquisition(){rx->powerLost();}};
using Guard=BridgePowerGuard<PowerIO>;
struct Rig {
 std::vector<uint8_t> ram;HostFrameStore store;Receiver<HostFrameStore> rx;PowerIO io;Guard guard;Link hLink,bLink;Driver driver;HostCaptureSession<Guard,Link> host;BridgeCaptureSession<Driver,Link> bridge;
 uint32_t now=100,id=0,requestedAt=0;BridgePowerSample sample{};bool pose=true;unsigned pace=1;
 explicit Rig(size_t n=513,uint32_t time=100):ram(n),store(ram.data(),ram.size()),rx(store),io{&rx},guard(io),driver(n),host(store,rx,guard,hLink),bridge(driver,bLink),now(time){
  sample.valid=true;sample.hostMv=3300;sample.faultN=sample.uartQuiet=true;guard.begin(now);guard.qualify({true,true,true,true,true});send();for(unsigned i=0;i<20;++i)advance();assert(guard.clearFault(now));assert(guard.requestOn(now));sample.powerHigh=true;sample.bridgeMv=3300;for(unsigned i=0;i<6;++i)advance();sample.requestHigh=true;for(unsigned i=0;i<6;++i)advance();sample.ready=true;advance();assert(guard.state()==PowerState::Online);
 }
 void send(){sample.id=++id;sample.at=now;guard.poll(now,sample);}
 void advance(){++now;send();}
 bool start(uint64_t e=3,uint32_t t=5){requestedAt=now;return host.request(e,t,now,pose);}
 void deliverHost(){if(bLink.queue.empty())return;auto w=bLink.queue.front();bLink.queue.pop_front();if(w.control)host.control(w.bytes.data(),w.bytes.size(),now,pose);else host.image(w.bytes.data(),w.bytes.size(),now,pose);}
 void deliverBridge(){if(hLink.queue.empty())return;auto w=hLink.queue.front();hLink.queue.pop_front();if(w.control)bridge.control(w.bytes.data(),w.bytes.size(),now);else bridge.image(w.bytes.data(),w.bytes.size(),now);}
 void step(){advance();host.poll(now,pose);bridge.poll(now);if(now%pace==0){deliverBridge();deliverHost();}}
 void run(unsigned max=11000){for(unsigned i=0;i<max;++i){if(host.state()==HostSessionState::Complete||host.state()==HostSessionState::Failed)return;step();}assert(false);}
 void success(){assert(host.state()==HostSessionState::Complete&&!io.powerOn&&!driver.held&&driver.begins==1&&driver.acquires==1);OcrJobInfo job;assert(host.job(now,job)&&job.requestedAt==requestedAt&&job.bytes==driver.bytes.size());uint8_t out[512];size_t n;for(uint32_t at=0;at<job.bytes;at+=n){assert(store.read(job.token,at,out,sizeof(out),now,n)==FrameRead::Data);assert(std::equal(out,out+n,driver.bytes.begin()+at));}bridge.powerLost();assert(host.job(now,job));}
 void failed(){if(host.state()!=HostSessionState::Failed||io.powerOn||store.owner()==FrameOwner::OcrJob)std::cerr<<"failed assertion after cases="<<cases<<" host="<<int(host.state())<<" time="<<now-requestedAt<<" bridge="<<int(bridge.state())<<"\n";assert(host.state()==HostSessionState::Failed&&!io.powerOn&&store.owner()!=FrameOwner::OcrJob);bridge.powerLost();assert(!driver.held);OcrJobInfo j;assert(!host.job(now,j));}
};
std::vector<uint8_t> wire(Control c){std::vector<uint8_t> b(controlBytes);assert(encodeControl(c,b.data(),b.size()));return b;}
int main(int argc,char**){
 if(argc>1){std::cout<<"[";for(unsigned op=1;op<=6;++op){Control c{ControlOp(op),0x123456789abcdef0ull,0x89abcdef,0,0};if(op>=2&&op<=4){c.bytes=524288;c.crc=0xfedcba98;}auto b=wire(c);if(op>1)std::cout<<",";std::cout<<"\"";const char* h="0123456789abcdef";for(auto v:b)std::cout<<h[v>>4]<<h[v&15];std::cout<<"\"";}std::cout<<"]\n";return 0;}
 // Capture exceeding the old 1500ms receiver idle limit now succeeds. Actual
 // guard samples advance every ms, image/ACK each travel at most once/ms.
 for(size_t n:{4u,513u,524288u})for(uint32_t delay:{0u,2000u,3900u})for(uint32_t time:{100u,UINT32_MAX-100u}){Rig r(n,time);r.driver.delay=delay;assert(r.start());r.run();r.success();assert(r.now-r.requestedAt>=delay);++cases;}
 // Control loss/duplication never re-captures, extends request age, or rearms
 // an already receiving image. Final ACK loss keeps source powered until DONE.
 for(unsigned mode=0;mode<8;++mode){Rig r;switch(mode){case 0:r.hLink.dropRequest=1;break;case 1:r.bLink.dropReady=1;break;case 2:r.hLink.dropGo=1;break;case 3:r.bLink.dropDone=1;break;case 4:r.hLink.dropEndAck=1;break;case 5:r.hLink.dropEndAck=4;break;case 6:r.bLink.duplicateReady=3;break;case 7:r.hLink.dropRequest=2;r.hLink.dropGo=2;r.bLink.dropReady=2;r.bLink.dropDone=2;break;}assert(r.start());r.run();r.success();++cases;}
 for(unsigned mode=0;mode<7;++mode){Rig r(mode==6?524288:513);switch(mode){case 0:r.driver.delay=4000;break;case 1:r.hLink.dropRequest=100;break;case 2:r.bLink.dropReady=100;break;case 3:r.hLink.dropGo=100;break;case 4:r.hLink.dropEndAck=100;break;case 5:r.bLink.dropDone=100;break;case 6:r.driver.delay=3000;r.pace=8;break;}assert(r.start());r.run();r.failed();if(mode==6)assert(r.now-r.requestedAt==sessionMs);++cases;}
 // A lost final END ACK cannot trigger premature power-off or OCR handoff.
 {Rig r;r.driver.delay=0;r.hLink.dropEndAck=4;assert(r.start());while(r.host.state()!=HostSessionState::AwaitDone)r.step();uint32_t endAt=r.now;
  while(r.now-endAt<799){assert(r.io.powerOn&&r.store.owner()==FrameOwner::Published);OcrJobInfo j;assert(!r.host.job(r.now,j));r.step();}r.run();r.success();++cases;}
 // DONE, mismatched metadata, and data faults at the final boundary.
 for(unsigned mode=0;mode<4;++mode){Rig r;r.driver.delay=0;assert(r.start());while(r.host.state()!=HostSessionState::AwaitDone)r.step();Control c{ControlOp::Done,3,5,513,crc32(r.driver.bytes.data(),513)};
  if(mode==0)++c.ticket;
  if(mode==1)++c.bytes;
  if(mode==2)c.crc^=1;
  if(mode==3){r.host.transportFault();r.failed();}else{auto b=wire(c);assert(!r.host.control(b.data(),b.size(),r.now,true));r.failed();}++cases;}
 // Exact original timestamp survives late capture; 60s total job lifetime.
 {Rig r;r.driver.delay=3500;assert(r.start());r.run();r.success();OcrJobInfo j;assert(r.host.job(r.now,j));assert(r.store.matches(j.token,r.requestedAt+59999));assert(!r.host.job(r.requestedAt+60000,j));++cases;}
 // STOP and power/pose fault at every meaningful capture/transfer phase.
 for(unsigned phase=0;phase<4;++phase)for(unsigned mode=0;mode<3;++mode){Rig r;r.driver.delay=10;assert(r.start());
  if(phase>=1){while(r.host.state()!=HostSessionState::Receiving)r.step();}
  if(phase>=2){while(r.host.state()!=HostSessionState::AwaitDone)r.step();}
  if(phase>=3){r.run();r.success();}
  if(mode==0){r.host.stop();assert(r.host.state()==HostSessionState::Idle&&r.store.available());}
  else if(phase<3){if(mode==1)r.pose=false;else r.sample.faultN=false;r.step();r.failed();}
  else {r.guard.powerLost();r.host.poll(r.now,false);OcrJobInfo j;assert(r.host.job(r.now,j));r.host.stop();assert(!r.host.job(r.now,j));}
  r.bridge.powerLost();assert(!r.driver.held);++cases;
 }
 // Capturing only checks RAM availability, not a Receiver lease; it never arms
 // before READY. Unexpected data before READY fails instead of being buffered.
 {Rig r;assert(r.start());assert(r.rx.state()==State::Idle&&r.store.available());Packet p;p.epoch=3;p.ticket=5;p.total=4;uint8_t b[packetBytes];auto n=encode(p,b,sizeof(b));assert(!r.host.image(b,n,r.now,true));r.failed();++cases;}
 // Failures from capture, immutable acquisition, or bounded link queues.
 for(unsigned mode=0;mode<10;++mode){Rig r;switch(mode){case 0:r.driver.beginFail=true;break;case 1:r.driver.pollFail=true;break;case 2:r.driver.acquireFail=true;break;case 3:r.driver.readFail=true;break;case 4:r.driver.badReady=1;break;case 5:r.driver.badReady=2;break;case 6:r.driver.badReady=3;break;case 7:r.driver.badSource=1;break;case 8:r.driver.badSource=2;break;case 9:r.bLink.failImage=true;break;}assert(r.start());r.run();r.failed();++cases;}
 for(unsigned side=0;side<2;++side)for(unsigned mode=0;mode<3;++mode){Rig r;Link& l=side?r.bLink:r.hLink;if(mode==0)l.failControl=true;if(mode==1)l.failImage=true;if(mode==2)l.failDiscard=true;bool began=r.start();if(!began)r.failed();else{r.run();r.failed();}++cases;}
 // Mismatching READY/DONE/GO never changes identity or published frame CRC.
 for(unsigned mode=0;mode<6;++mode){Rig r;assert(r.start());Control c{ControlOp::Ready,3,5,513,0};if(mode==0)c.ticket=6;if(mode==1)c.epoch=4;if(mode==2)c.op=ControlOp::Done;if(mode==3)c.op=ControlOp::Go;if(mode==4)c.op=ControlOp::Error;if(mode==5)c.op=ControlOp::Cancel;if(mode>=4)c.bytes=c.crc=0;auto b=wire(c);assert(!r.host.control(b.data(),b.size(),r.now,true));r.failed();++cases;}
 // Runtime uniqueness and existing OCR ownership prevent request replacement.
 {Rig r;assert(r.start());auto count=r.hLink.queue.size();assert(!r.start(3,6)&&r.hLink.queue.size()==count);r.run();r.success();assert(!r.start(4,1));r.host.stop();assert(!r.start(3,5)&&!r.start(2,9));++cases;}
 // Codec shape, CRC, reserved fields, invalid sizes and zero identity.
 for(unsigned bit=0;bit<controlBytes*8;++bit){auto b=wire({ControlOp::Ready,3,5,513,17});b[bit/8]^=uint8_t(1u<<(bit%8));Control c;assert(!decodeControl(b.data(),b.size(),c));++cases;}
 for(unsigned mode=0;mode<8;++mode){auto b=wire({ControlOp::Ready,3,5,513,17});if(mode==0)b[4]=2;if(mode==1)b[5]=7;if(mode==2)b[6]=1;if(mode==3)b[7]=1;if(mode==4)p64(b.data()+8,0);if(mode==5)p32(b.data()+16,0);if(mode==6)p32(b.data()+20,3);if(mode==7)p32(b.data()+20,imageLimit+1);p32(b.data()+28,crc32(b.data(),28));Control c;assert(!decodeControl(b.data(),b.size(),c));++cases;}
 {uint8_t b[controlBytes];Control c;assert(!decodeControl(nullptr,32,c)&&!decodeControl(b,31,c)&&!decodeControl(b,33,c));assert(!encodeControl({},b,32)&&!encodeControl({ControlOp::Request,1,1,4,0},b,32)&&!encodeControl({ControlOp::Ready,1,1,4,0},b,31)&&!encodeControl({ControlOp::Ready,1,1,4,0},nullptr,32));++cases;}
 std::cout<<"{\"synthetic_cases\":"<<cases<<",\"host_session_bytes\":"<<sizeof(HostCaptureSession<Guard,Link>)<<",\"bridge_session_bytes\":"<<sizeof(BridgeCaptureSession<Driver,Link>)<<",\"actual_power_guard_receiver_sender_store_joint_test\":true,\"physical_test\":false}\n";
}
