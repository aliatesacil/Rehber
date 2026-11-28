#include "esp_serial_bridge_fixture.h"
#include "../../firmware/esp32/RehberSerialBridge/BridgeRuntime.h"
#include <deque>
struct Hardware {
 UartSink* sink=nullptr;bool opened=false,enabled=false,tx=false,openOK=true,rxOK=true,idle=true;unsigned closes=0,opens=0,disables=0;std::vector<uint8_t> sent;
 bool open(UartSink& s){++opens;sink=&s;return opened=openOK;}bool enableRx(){enabled=rxOK;return rxOK;}void enableTx(){tx=true;}void disableTx(){tx=false;++disables;}bool txIdle()const{return idle;}
 void close(){++closes;opened=enabled=tx=false;sink=nullptr;}
};
struct Store {std::vector<uint8_t> image;bool committed=false;void invalidate(){image.clear();committed=false;}bool begin(uint32_t n){image.resize(n);return true;}bool write(uint32_t at,const uint8_t* p,size_t n){assert(at+n<=image.size());std::memcpy(image.data()+at,p,n);return true;}bool commit(uint64_t,uint32_t,uint32_t,uint32_t){committed=true;return true;}};
struct Host {
 Store store;Receiver<Store> rx{store};std::deque<uint8_t> sending;bool ready=false,done=false;Control frame{};
 void send(const Control& c){uint8_t b[32];assert(encodeControl(c,b,sizeof(b)));sending.insert(sending.end(),b,b+32);}
 bool control(const uint8_t* b,size_t n,uint32_t now){Control c;assert(decodeControl(b,n,c));if(c.op==ControlOp::Ready){if(!ready){ready=true;frame=c;assert(rx.arm(c.epoch,c.ticket,now));}c.op=ControlOp::Go;send(c);return true;}if(c.op==ControlOp::Done){assert(ready&&sameFrame(c,frame)&&store.committed);done=true;return true;}return false;}
 bool image(const uint8_t* b,size_t n,uint32_t now){auto r=rx.accept(b,n,now);assert(r==Result::Ack||r==Result::Duplicate);Packet ack;assert(rx.takeAck(ack));uint8_t wire[packetBytes];auto count=encode(ack,wire,sizeof(wire));sending.insert(sending.end(),wire,wire+count);return true;}
 void transportFault(){assert(false);}
};
int main(){unsigned cases=0;
 for(unsigned mask=0;mask<16;++mask){Backend b;Hardware h;BridgeRuntime<Backend,Hardware>r(b,h);SerialQualification q{bool(mask&1),bool(mask&2),bool(mask&4),bool(mask&8)};assert(r.open(pins(),qualified(),q,100)==(mask==15));assert(h.opens==(mask==15?1u:0u));r.stop();++cases;}
 for(unsigned fail=0;fail<2;++fail){Backend b;Hardware h;if(fail)h.rxOK=false;else h.openOK=false;BridgeRuntime<Backend,Hardware>r(b,h);assert(!r.open(pins(),qualified(),{true,true,true,true},100)&&!r.online()&&h.closes==1);assert(!r.open(pins(),qualified(),{true,true,true,true},100)&&h.opens==1);++cases;}
 for(uint32_t start:{100u,UINT32_MAX-10u})for(size_t n:{4u,513u,imageLimit}){
  Backend b(n);b.now_=start;Hardware h;BridgeRuntime<Backend,Hardware>r(b,h);assert(r.open(pins(),qualified(),{true,true,true,true},start));Host host;CameraDispatcher<Host>parser(host);host.send({ControlOp::Request,77,8});uint32_t now=start;
  // REQUEST passes actual runtime ingress/parser before waking modeled camera.
  while(!host.sending.empty()){assert(r.rxFromIsr(host.sending.front(),now-2));host.sending.pop_front();}r.poll(now);assert(r.sourcePhase()==SourcePhase::Working);std::thread worker([&]{r.work();});until([&]{return r.sourcePhase()==SourcePhase::Ready;});
  for(unsigned ticks=0;!host.done&&ticks<7900;++ticks){++now;b.now_=now;r.poll(now);size_t count=0;uint8_t out=0;while(h.tx&&count<200){if(!r.txFromIsr(out)){h.tx=false;break;}assert(parser.feed(out,now-2,now));++count;}
   for(size_t i=0;i<200&&!host.sending.empty();++i){assert(r.rxFromIsr(host.sending.front(),now-2));host.sending.pop_front();}
  }
  assert(host.done&&r.online()&&host.store.image==b.bytes&&b.gets==3);worker.join();assert(b.puts==3&&b.deinits==1);r.stop();assert(!r.online()&&h.closes==1);++cases;
 }
 for(uint32_t at:{100u,UINT32_MAX-1u}){Backend b;Hardware h;BridgeRuntime<Backend,Hardware>r(b,h);assert(r.open(pins(),qualified(),{true,true,true,true},at));r.poll(at+3);assert(!r.online()&&r.fault()==SerialFault::Gap);++cases;}
 {Backend b;Hardware h;BridgeRuntime<Backend,Hardware>r(b,h);assert(r.open(pins(),qualified(),{true,true,true,true},100));assert(r.rxFromIsr('R',94));r.poll(100);assert(!r.online());++cases;}
 {Backend b;Hardware h;BridgeRuntime<Backend,Hardware>r(b,h);assert(r.open(pins(),qualified(),{true,true,true,true},100));r.faultFromIsr();r.poll(100);assert(!r.online()&&r.fault()==SerialFault::Transport);++cases;}
 {Backend b;Hardware h;BridgeRuntime<Backend,Hardware>r(b,h);assert(r.open(pins(),qualified(),{true,true,true,true},100));for(unsigned i=0;i<2048;++i)assert(r.rxFromIsr('R',100));assert(!r.rxFromIsr('R',100));r.poll(100);assert(!r.online());++cases;}
 {Backend b;Hardware h;BridgeRuntime<Backend,Hardware>r(b,h);assert(r.open(pins(),qualified(),{true,true,true,true},100));uint8_t wire[32];assert(encodeControl({ControlOp::Request,1,1},wire,32));wire[31]^=1;for(auto x:wire)assert(r.rxFromIsr(x,98));r.poll(100);assert(!r.online()&&b.inits==0);++cases;}
 {Backend b;Hardware h;h.idle=false;BridgeRuntime<Backend,Hardware>r(b,h);assert(r.open(pins(),qualified(),{true,true,true,true},100));uint8_t wire[32];assert(encodeControl({ControlOp::Request,1,1},wire,32));for(auto x:wire)assert(r.rxFromIsr(x,98));r.poll(100);assert(!r.online()&&b.inits==0);++cases;}
 for(unsigned action=0;action<3;++action){Backend b;Hardware h;BridgeRuntime<Backend,Hardware>r(b,h);assert(r.open(pins(),qualified(),{true,true,true,true},100));uint8_t wire[32];assert(encodeControl({ControlOp::Request,1,1},wire,32));for(auto x:wire)assert(r.rxFromIsr(x,98));r.poll(100);std::thread w([&]{r.work();});until([&]{return r.sourcePhase()==SourcePhase::Ready;});if(action==0)r.stop();if(action==1){r.faultFromIsr();r.poll(100);}if(action==2)r.poll(103);w.join();assert(!r.online()&&b.puts==3&&b.deinits==1);++cases;}
 for(uint32_t seed:{0u,UINT32_MAX-1000}){SameCoreIngress q;q.resetQuiesced(seed);for(unsigned round=0;round<4;++round){for(unsigned i=0;i<2048;++i)assert(q.pushFromIsr(uint8_t(i),i));ReceivedByte e;for(unsigned i=0;i<2048;++i)assert(q.popForeground(e)&&e.byte==uint8_t(i)&&e.at==i);assert(!q.popForeground(e));}++cases;}
 std::cout<<"{\"runtime_scenarios\":"<<cases<<",\"largest_serial_payload\":524288,\"wire_model_bytes_per_ms_per_direction\":200,\"same_core_ISR_interleaving_model\":true,\"physical_UART_camera\":false}\n";
}
