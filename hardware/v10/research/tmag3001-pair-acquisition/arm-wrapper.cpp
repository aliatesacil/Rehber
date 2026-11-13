#include "Tmag3001Pair.h"
using namespace rehber::sensor;
extern "C" bool rehber_pair_request(Tmag3001Pair& d){return d.begin();}
extern "C" void rehber_pair_poll(Tmag3001Pair& d){d.poll();}
extern "C" void rehber_pair_cancel(Tmag3001Pair& d){d.cancel();}
extern "C" bool rehber_pair_raw_fresh(Tmag3001Pair& d,uint32_t t){return d.value().fresh(t);}
