#include "CameraSender.h"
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

struct Frame {
 void* context;
 bool (*pin)(void*,uint64_t,uint32_t,uint32_t&,uint32_t&);
 bool (*copy)(void*,uint32_t,uint8_t*,size_t);
 void (*unpin)(void*);
 bool acquire(uint64_t e,uint32_t t,uint32_t& n,uint32_t& c){return pin(context,e,t,n,c);}
 bool read(uint32_t o,uint8_t* p,size_t n){return copy(context,o,p,n);}
 void release(){unpin(context);}
};
extern "C" {
uint8_t sender_object_bytes[sizeof(Sender<Frame>)];
uint8_t ack_stream_object_bytes[sizeof(AckStream<Frame>)];
bool camera_sender_start(Sender<Frame>& s,uint64_t e,uint32_t t,uint32_t now){return s.start(e,t,now);}
bool camera_sender_next(Sender<Frame>& s,Packet& p,uint32_t now){return s.next(p,now);}
AckResult camera_sender_ack(Sender<Frame>& s,const uint8_t* p,size_t n,uint32_t now){return s.acceptAck(p,n,now);}
void camera_sender_cancel(Sender<Frame>& s){s.cancel();}
void camera_sender_power_lost(Sender<Frame>& s){s.powerLost();}
void camera_sender_destroy(Sender<Frame>& s){s.~Sender();}
void camera_sender_fault(Sender<Frame>& s){s.transportFault();}
bool camera_sender_abort(Sender<Frame>& s,Packet& p){return s.takeAbort(p);}
void camera_sender_tick(Sender<Frame>& s,uint32_t now){s.tick(now);}
bool camera_ack_byte(AckStream<Frame>& s,uint8_t b,uint32_t now){return s.feed(b,now);}
void camera_ack_tick(AckStream<Frame>& s,uint32_t now){s.tick(now);}
void camera_ack_reset(AckStream<Frame>& s){s.reset();}
void camera_ack_fault(AckStream<Frame>& s){s.fault();}
}
