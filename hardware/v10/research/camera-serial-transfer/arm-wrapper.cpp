#include "CameraTransfer.h"
using namespace rehber::camera;
struct Storage {
 void* context;
 void (*clear)(void*);
 bool (*start)(void*,uint32_t);
 bool (*append)(void*,uint32_t,const uint8_t*,size_t);
 bool (*publish)(void*,uint64_t,uint32_t,uint32_t,uint32_t);
 void invalidate(){clear(context);}
 bool begin(uint32_t n){return start(context,n);}
 bool write(uint32_t o,const uint8_t* p,size_t n){return append(context,o,p,n);}
 bool commit(uint64_t e,uint32_t t,uint32_t n,uint32_t c){return publish(context,e,t,n,c);}
};
extern "C" {
uint8_t receiver_object_bytes[sizeof(Receiver<Storage>)];
uint8_t stream_object_bytes[sizeof(Stream<Storage>)];
bool camera_arm(Receiver<Storage>& r,uint64_t e,uint32_t t,uint32_t now){return r.arm(e,t,now);}
void camera_cancel(Receiver<Storage>& r){r.cancel();}
bool camera_ready(Receiver<Storage>& r,uint32_t now){return r.ready(now);}
Result camera_accept(Receiver<Storage>& r,const uint8_t* p,size_t n,uint32_t now){return r.accept(p,n,now);}
Result camera_feed(Stream<Storage>& s,uint8_t b,uint32_t now){return s.feed(b,now);}
void camera_poll(Stream<Storage>& s,uint32_t now){s.tick(now);}
void camera_reset(Stream<Storage>& s){s.reset();}
bool camera_ack(Receiver<Storage>& r,Packet& p){return r.takeAck(p);}
size_t camera_encode(const Packet& p,uint8_t* out,size_t n){return encode(p,out,n);}
}
