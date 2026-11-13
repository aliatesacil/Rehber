// ARM compile smoke test; no board adapter and no executable firmware entry point.
#include "CameraLidController.h"
namespace rehber::lid::compilecheck {
bool request(Controller& c,float angle,uint32_t now,const Sample& sample) {
  return c.request(angle,now,sample);
}
void poll(Controller& c,uint32_t now,const Sample& sample) { c.poll(now,sample); }
bool arm(Controller& c,const Config& config) { return c.arm(config); }
void stop(Controller& c) { c.stop(); }
bool imageAllowed(const Controller& c,uint32_t now) { return c.imageAllowed(now); }
}
