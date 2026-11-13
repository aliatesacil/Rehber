#include "BridgePowerGuard.h"
using namespace rehber::camera;
struct Backend {
 void* context;
 bool(*mr)(void*,bool);
 bool(*quiet)(void*);
 bool(*on)(void*,bool);
 void(*invalidate)(void*);
 bool request(bool high){return mr(context,high);}
 bool quietUart(){return quiet(context);}
 bool power(bool high){return on(context,high);}
 void invalidateAcquisition(){invalidate(context);}
};
extern "C" {
uint8_t guard_object_bytes[sizeof(BridgePowerGuard<Backend>)];
void power_guard_begin(BridgePowerGuard<Backend>& g,uint32_t now){g.begin(now);}
void power_guard_qualification(BridgePowerGuard<Backend>& g,const PowerQualification& q){g.qualify(q);}
void power_guard_poll(BridgePowerGuard<Backend>& g,uint32_t now,const BridgePowerSample& s){g.poll(now,s);}
void power_guard_tick(BridgePowerGuard<Backend>& g,uint32_t now){g.tick(now);}
bool power_guard_clear(BridgePowerGuard<Backend>& g,uint32_t now){return g.clearFault(now);}
bool power_guard_on(BridgePowerGuard<Backend>& g,uint32_t now){return g.requestOn(now);}
bool power_guard_can_acquire(BridgePowerGuard<Backend>& g,uint32_t now,bool pose,bool lease){return g.canAcquire(now,pose,lease);}
void power_guard_cancel(BridgePowerGuard<Backend>& g){g.cancel();}
void power_guard_finish(BridgePowerGuard<Backend>& g){g.finish();}
void power_guard_retry_shutdown(BridgePowerGuard<Backend>& g){g.retryShutdown();}
void power_guard_destroy(BridgePowerGuard<Backend>& g){g.~BridgePowerGuard();}
}
