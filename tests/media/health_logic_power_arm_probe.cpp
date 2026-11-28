#include "../../firmware/health/LogicPowerSequence.h"
using namespace rehber::health;
extern "C" bool Rehber_LogicProbeConfigure(LogicPowerSequence* p,const LogicPowerProfile* c){return p&&c&&p->configure(*c);}
extern "C" bool Rehber_LogicProbeBegin(LogicPowerSequence* p){return p&&p->begin();}
extern "C" void Rehber_LogicProbePoll(LogicPowerSequence* p){if(p)p->poll();}
extern "C" bool Rehber_LogicProbeReady(LogicPowerSequence* p){return p&&p->ready();}
extern "C" void Rehber_LogicProbeStop(LogicPowerSequence* p){if(p)p->stop();}
