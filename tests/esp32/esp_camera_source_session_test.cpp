#include "esp_camera_source_fixture.h"
#include <deque>
struct Link {
 std::deque<Control> controls;std::deque<Packet> images;
 bool sendControl(const Control& c){controls.push_back(c);return true;}bool sendImage(const Packet& p){images.push_back(p);return true;}
 bool discardLink(){controls.clear();images.clear();return true;}
};
struct Sink {
 std::vector<uint8_t> image;bool committed=false;
 void invalidate(){image.clear();committed=false;}bool begin(uint32_t n){image.resize(n);return true;}
 bool write(uint32_t at,const uint8_t* p,size_t n){assert(at+n<=image.size());std::memcpy(image.data()+at,p,n);return true;}
 bool commit(uint64_t,uint32_t,uint32_t,uint32_t){committed=true;return true;}
};
bool control(BridgeCaptureSession<CameraSource<Backend>,Link>& remote,const Control& c,uint32_t now){uint8_t b[32];assert(encodeControl(c,b,sizeof(b)));return remote.control(b,sizeof(b),now);}
int main(){unsigned cases=0;
 for(size_t n:{4u,513u,imageLimit})for(unsigned loss=0;loss<3;++loss){Backend b(n);CameraSource<Backend>s(b);assert(s.configure(pins(),qualified()));Link link;BridgeCaptureSession<CameraSource<Backend>,Link> session(s,link);uint32_t now=100;
  assert(control(session,{ControlOp::Request,42,7},now));std::thread w([&]{s.work();});until([&]{return s.phase()==SourcePhase::Ready;});session.poll(now);assert(link.controls.size()==1);Control ready=link.controls.front();link.controls.pop_front();assert(ready.op==ControlOp::Ready&&ready.bytes==n&&ready.crc==crc32(b.bytes.data(),n));
  assert(control(session,{ControlOp::Request,42,7},now));assert(b.gets==3);link.controls.clear();Sink sink;Receiver<Sink> rx(sink);assert(rx.arm(42,7,now));ready.op=ControlOp::Go;assert(control(session,ready,now));bool lost=false;unsigned packets=0;
  while(session.state()==BridgeSessionState::Streaming){session.poll(now);assert(!link.images.empty());Packet packet=link.images.front();link.images.pop_front();uint8_t wire[packetBytes];auto size=encode(packet,wire,sizeof(wire));assert(size);auto r=rx.accept(wire,size,now);assert(r==Result::Ack||r==Result::Duplicate);Packet ack;assert(rx.takeAck(ack));
   if(!lost&&((loss==1&&packet.op==Op::Data)||(loss==2&&packet.op==Op::End))){lost=true;now+=200;continue;}
   size=encode(ack,wire,sizeof(wire));assert(session.image(wire,size,now));now+=3;++packets;assert(packets<1100);
  }
  assert(session.state()==BridgeSessionState::Done&&sink.committed&&sink.image==b.bytes&&rx.ready(now));assert(link.controls.size()==1&&link.controls.front().op==ControlOp::Done);w.join();assert(s.phase()==SourcePhase::Idle&&b.puts==3&&b.deinits==1);++cases;
 }
 for(unsigned stage=0;stage<3;++stage){Backend b;CameraSource<Backend>s(b);assert(s.configure(pins(),qualified()));Link link;BridgeCaptureSession<CameraSource<Backend>,Link> session(s,link);assert(control(session,{ControlOp::Request,42,7},100));std::thread w([&]{s.work();});until([&]{return s.phase()==SourcePhase::Ready;});session.poll(100);if(stage==1){auto go=link.controls.front();go.op=ControlOp::Go;assert(control(session,go,100));}if(stage==2)session.transportFault();else assert(control(session,{ControlOp::Cancel,42,7},101));w.join();assert(session.state()==BridgeSessionState::Failed&&s.phase()==SourcePhase::Idle&&b.puts==3&&b.deinits==1);++cases;}
 std::cout<<"{\"bridge_source_session_scenarios\":"<<cases<<",\"largest_payload_bytes\":524288,\"optical_frame\":false,\"physical_UART\":false}\n";
}
