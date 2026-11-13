#pragma once
#include "Tmag3001Pair.h"
#include <cmath>
#include <cstdint>
namespace rehber::sensor {
struct SliderCalibrationNode {float mm=0,angle=0,amplitudeMin=0,amplitudeMax=0;};
struct SliderAxisCorrection {float xx=1,xz=0,zx=0,zz=1,biasX=0,biasZ=0;};
struct SliderCalibration {
 static constexpr unsigned capacity=129;
 bool physicalVerified=false;
 uint32_t calibrationId=0,mechanismId=0;
 // Must describe THIS raw driver's A1/range0/AVG32/XZ setup, device order,
 // magnet/mount/steel/temperature/dynamic envelope and measured reference.
 uint32_t acquisitionRevision=0x4131585a;
 uint8_t sensorAddress[2]{0x34,0x37};
 float measuredWorstErrorMm=0;
 SliderAxisCorrection axis[2]{};
 unsigned count=0;SliderCalibrationNode node[capacity]{};
};
struct SliderEstimate {float mm=0,errorBoundMm=0;uint32_t at=0,calibrationId=0;bool valid=false;};
// Copies the caller's table. No pointers into mutable calibration memory and
// no temporal angle unwrapping: first sample after a slip must be absolute.
class CalibratedSlider {
 SliderCalibration calibration_{};bool configured_=false,increasing_=false;
 static constexpr float pi=3.14159265358979323846f;
 static bool finite(float x){return std::isfinite(x);}
 public:
 void clear(){configured_=false;}
 bool configured()const{return configured_;}
 bool configure(const SliderCalibration& c,uint32_t expectedMechanism){
  clear();
  if(!c.physicalVerified||!c.calibrationId||!expectedMechanism||c.mechanismId!=expectedMechanism||c.acquisitionRevision!=0x4131585a||c.sensorAddress[0]!=0x34||c.sensorAddress[1]!=0x37||c.count<3||c.count>SliderCalibration::capacity||
     !finite(c.measuredWorstErrorMm)||c.measuredWorstErrorMm<=0||c.measuredWorstErrorMm>.01f)return false;
  for(const auto& a:c.axis){
   const float terms[]={a.xx,a.xz,a.zx,a.zz,a.biasX,a.biasZ};for(float v:terms)if(!finite(v))return false;
   if(std::fabs(a.xx)>4||std::fabs(a.xz)>4||std::fabs(a.zx)>4||std::fabs(a.zz)>4||std::fabs(a.biasX)>4096||std::fabs(a.biasZ)>4096)return false;
   float determinant=a.xx*a.zz-a.xz*a.zx;if(!finite(determinant)||std::fabs(determinant)<.0625f)return false;
  }
  if(c.node[0].mm!=0||c.node[c.count-1].mm!=9)return false;
  bool direction=c.node[c.count-1].angle>c.node[0].angle;
  for(unsigned i=0;i<c.count;++i){
   const auto& n=c.node[i];
   if(!finite(n.mm)||!finite(n.angle)||!finite(n.amplitudeMin)||!finite(n.amplitudeMax)||n.mm<0||n.mm>9||std::fabs(n.angle)>4*pi||n.amplitudeMin<16||n.amplitudeMax<=n.amplitudeMin||n.amplitudeMax>200000)return false;
   if(i){float delta=n.angle-c.node[i-1].angle;if(n.mm<=c.node[i-1].mm||std::fabs(delta)<.00001f||(delta>0)!=direction)return false;}
  }
  const float span=std::fabs(c.node[c.count-1].angle-c.node[0].angle);
  if(span<.1f||span>2*pi-.05f)return false;
  calibration_=c;increasing_=direction;configured_=true;return true;
 }
 bool estimate(const TmagRawPair& pair,uint32_t now,SliderEstimate& out)const {
  out={};if(!configured_||!pair.fresh(now)||uint32_t(pair.sensor[1].triggerAt-pair.sensor[0].triggerAt)>5)return false;
  float x[2]{},z[2]{};
  for(unsigned i=0;i<2;++i){const auto& s=pair.sensor[i];const auto& a=calibration_.axis[i];
   if(s.counter>7||s.x<=-30000||s.x>=30000||s.z<=-30000||s.z>=30000)return false;
   const float rx=s.x-a.biasX,rz=s.z-a.biasZ;
   x[i]=a.xx*rx+a.xz*rz;z[i]=a.zx*rx+a.zz*rz;
  }
  const float dx=x[0]-x[1],dz=z[0]-z[1],amp=std::hypot(dx,dz);
  if(!finite(amp)||amp<16)return false;
  const auto& c=calibration_;const float mid=(c.node[0].angle+c.node[c.count-1].angle)*.5f;
  const float angle=mid+std::remainder(std::atan2(dx,dz)-mid,2*pi);
  const float lo=increasing_?c.node[0].angle:c.node[c.count-1].angle;
  const float hi=increasing_?c.node[c.count-1].angle:c.node[0].angle;
  if(!finite(angle)||angle<lo||angle>hi)return false; // never clamp or extrapolate
  unsigned left=0,right=c.count-1;
  while(right-left>1){unsigned m=(left+right)/2;if((angle>=c.node[m].angle)==increasing_)left=m;else right=m;}
  const auto& a=c.node[left];const auto& b=c.node[right];float t=(angle-a.angle)/(b.angle-a.angle);
  if(!finite(t)||t<0||t>1)return false;
  float minAmp=a.amplitudeMin+t*(b.amplitudeMin-a.amplitudeMin),maxAmp=a.amplitudeMax+t*(b.amplitudeMax-a.amplitudeMax);
  if(amp<minAmp||amp>maxAmp)return false;
  float mm=a.mm+t*(b.mm-a.mm);if(!finite(mm)||mm<0||mm>9)return false;
  out={mm,c.measuredWorstErrorMm,pair.sensor[0].triggerAt,c.calibrationId,true};return true;
 }
};
}
