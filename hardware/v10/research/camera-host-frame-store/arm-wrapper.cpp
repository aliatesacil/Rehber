#include "HostFrameStore.h"
#include "BridgePowerGuard.h"
#include <new>
using namespace rehber::camera;
struct Backend {
 Receiver<HostFrameStore>* receiver;
 void* context;
 bool(*mr)(void*,bool);bool(*quiet)(void*);bool(*on)(void*,bool);
 bool request(bool b){return mr(context,b);}
 bool quietUart(){return quiet(context);}
 bool power(bool b){return on(context,b);}
 void invalidateAcquisition(){receiver->powerLost();}
};
using Guard=BridgePowerGuard<Backend>;
extern "C" {
uint8_t store_object_bytes[sizeof(HostFrameStore)];
void frame_store_init(void* place,uint8_t* ram,size_t capacity,uint64_t seed){new(place)HostFrameStore(ram,capacity,seed);}
bool frame_begin(HostFrameStore& s,Receiver<HostFrameStore>& r,Guard& g,uint64_t e,uint32_t t,uint32_t now,bool pose){return beginHostCapture(s,r,g,e,t,now,pose);}
Result frame_receive(Receiver<HostFrameStore>& r,const uint8_t* bytes,size_t n,uint32_t now){return r.accept(bytes,n,now);}
bool frame_seal(HostFrameStore& s,Receiver<HostFrameStore>& r,Guard& g,uint32_t now,bool pose,OcrJobInfo& out){return sealCaptureForOcr(s,r,g,now,pose,out);}
FrameRead frame_read(HostFrameStore& s,const OcrToken& t,uint32_t at,uint8_t* out,size_t capacity,uint32_t now,size_t& n){return s.read(t,at,out,capacity,now,n);}
bool frame_matches(HostFrameStore& s,const OcrToken& t,uint32_t now){return s.matches(t,now);}
bool frame_release(HostFrameStore& s,const OcrToken& t,uint32_t now){return s.release(t,now);}
void frame_stop(HostFrameStore& s,Receiver<HostFrameStore>& r,Guard& g){s.cancelAll();r.cancel();g.cancel();}
void frame_poll(HostFrameStore& s,uint32_t now){s.poll(now);}
}
