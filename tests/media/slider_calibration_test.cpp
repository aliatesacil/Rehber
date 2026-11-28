#include "../../firmware/sensors/SliderCalibration.h"
#include <cassert>
#include <cmath>
#include <iostream>
#include <random>
#include <algorithm>
#include <vector>
#include <limits>
using namespace rehber::sensor;
static unsigned cases=0;
static SliderCalibration profile(bool increasing=false){
 SliderCalibration c;c.physicalVerified=true;c.calibrationId=123;c.mechanismId=456;c.measuredWorstErrorMm=.005f;c.count=65;
 for(unsigned i=0;i<c.count;++i){float mm=9.f*i/(c.count-1);c.node[i]={mm,increasing?-4.f+4.8f*mm/9.f:.8f-4.8f*mm/9.f,9000,11000};}return c;
}
static TmagRawPair pair(float angle,uint32_t at=100){TmagRawPair p;p.valid=true;int16_t x=int16_t(std::lround(5000*std::sin(angle))),z=int16_t(std::lround(5000*std::cos(angle)));p.sensor[0]={x,z,at,7};p.sensor[1]={int16_t(-x),int16_t(-z),at+2,0};return p;}
static void reject(const SliderCalibration& bad){CalibratedSlider d;assert(d.configure(profile(),456));assert(!d.configure(bad,456)&&!d.configured());SliderEstimate out;out.valid=true;assert(!d.estimate(pair(-1),105,out)&&!out.valid);++cases;}
int main(){
 {CalibratedSlider d;SliderEstimate out;out.valid=true;assert(!d.estimate(pair(-1),105,out)&&!out.valid);++cases;}
 for(bool increasing:{false,true}){
  auto c=profile(increasing);CalibratedSlider d;assert(d.configure(c,456));c.node[32].mm=8; // private snapshot must be unaffected
  std::vector<unsigned> order(1001);for(unsigned i=0;i<order.size();++i)order[i]=i;std::shuffle(order.begin(),order.end(),std::mt19937(5273));
  for(auto i:order){float mm=.01f+8.98f*i/1000.f;float angle=increasing?-4.f+4.8f*mm/9.f:.8f-4.8f*mm/9.f;auto p=pair(angle);SliderEstimate out;assert(d.estimate(p,105,out));assert(out.valid&&std::fabs(out.mm-mm)<.001f&&out.at==100&&out.errorBoundMm==.005f&&out.calibrationId==123);++cases;}
 }
 {auto c=profile();c.count=129;for(unsigned i=0;i<c.count;++i){float mm=9.f*i/128.f;c.node[i]={mm,.8f-4.8f*mm/9.f,9000,11000};}CalibratedSlider full;assert(full.configure(c,456));SliderEstimate out;assert(full.estimate(pair(-1),105,out)&&std::fabs(out.mm-3.375f)<.001f);++cases;}
 for(float shift:{6.28318530718f,-6.28318530718f}){auto c=profile();for(unsigned i=0;i<c.count;++i)c.node[i].angle+=shift;CalibratedSlider shifted;assert(shifted.configure(c,456));SliderEstimate out;assert(shifted.estimate(pair(-1),105,out)&&std::fabs(out.mm-3.375f)<.001f);++cases;}
 // Exact raw endpoints on a symmetric table, with no extrapolation.
 {auto p=pair(1);float end=std::atan2(float(p.sensor[0].x-p.sensor[1].x),float(p.sensor[0].z-p.sensor[1].z));auto c=profile();c.count=3;c.node[0]={0,end,9000,11000};c.node[1]={4.5,0,9000,11000};c.node[2]={9,-end,9000,11000};CalibratedSlider d;assert(d.configure(c,456));SliderEstimate out;assert(d.estimate(p,105,out)&&out.mm==0);p=pair(-1);assert(d.estimate(p,105,out)&&out.mm==9);++cases;}
 for(unsigned field=0;field<9;++field){auto c=profile();switch(field){case 0:c.physicalVerified=false;break;case 1:c.calibrationId=0;break;case 2:c.mechanismId=457;break;case 3:c.acquisitionRevision++;break;case 4:c.count=2;break;case 5:c.count=130;break;case 6:c.measuredWorstErrorMm=0;break;case 7:c.measuredWorstErrorMm=.01001f;break;case 8:std::swap(c.sensorAddress[0],c.sensorAddress[1]);break;}reject(c);}
 for(float bad:{std::numeric_limits<float>::quiet_NaN(),std::numeric_limits<float>::infinity(),-std::numeric_limits<float>::infinity()}){
  auto c=profile();c.measuredWorstErrorMm=bad;reject(c);
  for(unsigned f=0;f<4;++f)for(unsigned i:{0u,32u,64u}){c=profile();auto& n=c.node[i];if(f==0)n.mm=bad;if(f==1)n.angle=bad;if(f==2)n.amplitudeMin=bad;if(f==3)n.amplitudeMax=bad;reject(c);}
  for(unsigned device=0;device<2;++device)for(unsigned f=0;f<6;++f){c=profile();auto& a=c.axis[device];if(f==0)a.xx=bad;if(f==1)a.xz=bad;if(f==2)a.zx=bad;if(f==3)a.zz=bad;if(f==4)a.biasX=bad;if(f==5)a.biasZ=bad;reject(c);}
 }
 for(unsigned bad=0;bad<10;++bad){auto c=profile();switch(bad){case 0:c.node[0].mm=.01;break;case 1:c.node[64].mm=8.99;break;case 2:c.node[32].mm=c.node[31].mm;break;case 3:c.node[32].angle=c.node[31].angle;break;case 4:c.node[32].angle=c.node[31].angle+.1f;break;case 5:c.node[32].amplitudeMin=0;break;case 6:c.node[32].amplitudeMax=9000;break;case 7:c.node[32].amplitudeMax=200001;break;case 8:c.axis[0].zz=0;break;case 9:c.axis[1].biasX=4097;break;}reject(c);}
 {auto c=profile();for(unsigned i=0;i<c.count;++i)c.node[i].angle=float(i)*.001f;reject(c);for(unsigned i=0;i<c.count;++i)c.node[i].angle=float(i)*.1f;reject(c);}
 {CalibratedSlider d;auto c=profile();assert(!d.configure(c,0));assert(d.configure(c,456));d.clear();SliderEstimate out;assert(!d.estimate(pair(-1),105,out));++cases;}
 CalibratedSlider d;assert(d.configure(profile(),456));
 for(unsigned fault=0;fault<13;++fault){auto p=pair(-1);uint32_t now=105;switch(fault){case 0:p.valid=false;break;case 1:p.sensor[0].counter=8;break;case 2:p.sensor[1].counter=8;break;case 3:p.sensor[0].x=30000;break;case 4:p.sensor[1].z=-30000;break;case 5:now=121;break;case 6:p.sensor[1].triggerAt=106;now=110;break;case 7:p.sensor[1].triggerAt=99;break;case 8:p.sensor[1].triggerAt=110;break;case 9:p.sensor[0].x=p.sensor[1].x;p.sensor[0].z=p.sensor[1].z;break;case 10:p=pair(1.0);break;case 11:p=pair(-1);for(auto& s:p.sensor){s.x/=2;s.z/=2;}break;case 12:p=pair(-1);for(auto& s:p.sensor){s.x*=2;s.z*=2;}break;}
  SliderEstimate out;out.valid=true;assert(!d.estimate(p,now,out)&&!out.valid&&out.mm==0);++cases;
 }
 {auto p=pair(-1,0xfffffffeu);SliderEstimate out;assert(d.estimate(p,3,out)&&out.at==0xfffffffeu);assert(d.estimate(p,18,out));assert(!d.estimate(p,19,out));++cases;}
 // Known independent per-device rotation/offset corrections recover the reference.
 {auto c=profile();c.axis[1]={0,1,-1,0,23,-41};CalibratedSlider corrected;assert(corrected.configure(c,456));auto p=pair(-1);int16_t x=p.sensor[1].x,z=p.sensor[1].z;p.sensor[1].x=int16_t(-z+23);p.sensor[1].z=int16_t(x-41);SliderEstimate a,b;assert(d.estimate(pair(-1),105,a)&&corrected.estimate(p,105,b)&&std::fabs(a.mm-b.mm)<.0001);++cases;}
 std::cout<<"{\"synthetic_scenarios\":"<<cases<<",\"physical_calibration_data_used\":false,\"physical_test\":false}\n";
}
