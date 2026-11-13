#include "CameraByteLink.h"
#include <new>
using namespace rehber::camera;
struct Endpoint {
 void* context;bool(*ctrl)(void*,const uint8_t*,size_t,uint32_t);bool(*data)(void*,const uint8_t*,size_t,uint32_t);void(*fault)(void*);
 bool control(const uint8_t* b,size_t n,uint32_t t){return ctrl(context,b,n,t);}bool image(const uint8_t* b,size_t n,uint32_t t){return data(context,b,n,t);}void transportFault(){fault(context);}
};
using Rx=CameraIngress<>;using Tx=CameraTxQueue<>;using Parser=CameraDispatcher<Endpoint>;
extern "C" {
uint8_t ingress_object_bytes[sizeof(Rx)],tx_object_bytes[sizeof(Tx)],parser_object_bytes[sizeof(Parser)];
void ingress_init(void* p){new(p)Rx;}
bool ingress_push(Rx& r,uint8_t b,uint32_t at){return r.pushFromIsr(b,at);}
void ingress_fault(Rx& r){r.reportFault();}
void ingress_reset(Rx& r){r.resetQuiesced();}
void parser_init(void* p,Endpoint& e){new(p)Parser(e);}
size_t parser_service(Rx& r,Parser& p,uint32_t now){return serviceCameraIngress(r,p,now);}
void parser_poll(Parser& p,uint32_t now){p.poll(now);}
void parser_reset(Parser& p){p.resetQuiesced();}
void tx_init(void* p){new(p)Tx;}
bool tx_control(Tx& t,const Control& c){return t.sendControl(c);}
bool tx_image(Tx& t,const Packet& p){return t.sendImage(p);}
size_t tx_copy(Tx& t,uint8_t* b,size_t n){return t.take(b,n);}
void tx_reset(Tx& t){t.resetQuiesced();}
}
