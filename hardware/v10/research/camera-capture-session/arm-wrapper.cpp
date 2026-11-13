#include "CameraCaptureSession.h"
#include "BridgePowerGuard.h"
#include <new>
using namespace rehber::camera;
struct Backend {
 Receiver<HostFrameStore>* receiver;void* context;
 bool(*mr)(void*,bool);bool(*quiet)(void*);bool(*on)(void*,bool);
 bool request(bool b){return mr(context,b);}bool quietUart(){return quiet(context);}bool power(bool b){return on(context,b);}void invalidateAcquisition(){receiver->powerLost();}
};
struct Link {
 void* context;bool(*ctrl)(void*,const Control&);bool(*data)(void*,const Packet&);bool(*discard)(void*);
 bool sendControl(const Control& c){return ctrl(context,c);}bool sendImage(const Packet& p){return data(context,p);}bool discardLink(){return discard(context);}
};
struct Driver {
 void* context;
 bool(*start)(void*,uint64_t,uint32_t,uint32_t);CaptureResult(*progress)(void*,uint32_t,Control&);void(*stop)(void*);
 bool(*pin)(void*,uint64_t,uint32_t,uint32_t&,uint32_t&);bool(*copy)(void*,uint32_t,uint8_t*,size_t);void(*unpin)(void*);
 bool begin(uint64_t e,uint32_t t,uint32_t n){return start(context,e,t,n);}CaptureResult poll(uint32_t n,Control& c){return progress(context,n,c);}void cancel(){stop(context);}
 bool acquire(uint64_t e,uint32_t t,uint32_t& n,uint32_t& c){return pin(context,e,t,n,c);}bool read(uint32_t o,uint8_t* b,size_t n){return copy(context,o,b,n);}void release(){unpin(context);}
};
using Guard=BridgePowerGuard<Backend>;using Host=HostCaptureSession<Guard,Link>;using Bridge=BridgeCaptureSession<Driver,Link>;
extern "C" {
uint8_t host_session_bytes[sizeof(Host)],bridge_session_bytes[sizeof(Bridge)];
void host_init(void* p,HostFrameStore& s,Receiver<HostFrameStore>& r,Guard& g,Link& l){new(p)Host(s,r,g,l);}
bool host_request(Host& h,uint64_t e,uint32_t t,uint32_t n,bool pose){return h.request(e,t,n,pose);}
void host_poll(Host& h,uint32_t n,bool pose){h.poll(n,pose);}
bool host_control(Host& h,const uint8_t* b,size_t size,uint32_t n,bool pose){return h.control(b,size,n,pose);}
bool host_image(Host& h,const uint8_t* b,size_t size,uint32_t n,bool pose){return h.image(b,size,n,pose);}
bool host_job(Host& h,uint32_t n,OcrJobInfo& j){return h.job(n,j);}
void host_stop(Host& h){h.stop();}
void host_fault(Host& h){h.transportFault();}
void host_destroy(Host& h){h.~Host();}
void bridge_init(void* p,Driver& d,Link& l){new(p)Bridge(d,l);}
void bridge_poll(Bridge& b,uint32_t n){b.poll(n);}
bool bridge_control(Bridge& b,const uint8_t* p,size_t size,uint32_t n){return b.control(p,size,n);}
bool bridge_image(Bridge& b,const uint8_t* p,size_t size,uint32_t n){return b.image(p,size,n);}
void bridge_off(Bridge& b){b.powerLost();}
void bridge_fault(Bridge& b){b.transportFault();}
void bridge_destroy(Bridge& b){b.~Bridge();}
bool control_encode(const Control& c,uint8_t* b,size_t n){return encodeControl(c,b,n);}
}
