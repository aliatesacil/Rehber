#include "../../firmware/health/VitalReadingGate.h"
#include <cassert>
#include <limits>
#include <initializer_list>
using namespace rehber::health;
int main(){
 VitalReadingGate g;Reading r{72,98,100,true,false,true};
 auto read=[&](uint32_t now=100,bool servo=false,bool charge=false,bool motion=false,bool contact=true){return g.read(now,servo,charge,motion,contact);};
 g.publish(r);assert(read().reason==Reason::Unqualified);
 g.qualify(true);assert(read().reason==Reason::Missing);
 g.publish(r);assert(read().valid()&&read().bpm==72&&read().spo2==98);
 assert(read(2100).valid());assert(read(2101).reason==Reason::Stale);
 for(int i=0;i<4;i++){auto x=read(100,i==0,i==1,i==2,i!=3);assert(!x.valid()&&x.bpm==0&&x.spo2==0);}
 r.quality=false;g.publish(r);assert(read().reason==Reason::Quality);
 r.quality=true;r.motion=true;g.publish(r);assert(read().reason==Reason::Motion);
 r.motion=false;r.contact=false;g.publish(r);assert(read().reason==Reason::Contact);
 r.contact=true;
 for(float f:{std::numeric_limits<float>::quiet_NaN(),std::numeric_limits<float>::infinity(),-1.f,0.f,101.f}){r.spo2=f;g.publish(r);assert(read().reason==Reason::Range);}
 r.spo2=98;r.bpm=301;g.publish(r);assert(read().reason==Reason::Range);
 r.bpm=72;r.at=0xfffffff0U;g.publish(r);assert(read(0x20).valid());assert(read(0x1000).reason==Reason::Stale);
 g.invalidate();assert(read().reason==Reason::Missing);
 g.publish(r);g.qualify(false);assert(read().reason==Reason::Unqualified);
}
