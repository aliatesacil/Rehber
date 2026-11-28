#pragma once
#include <cstdint>
#include <cstddef>
#include <cmath>
#include <cstring>
#include "GnssPosition.h"
#include "HapticCues.h"
namespace rehber_v10 {
inline uint32_t u32(const uint8_t* p) { return uint32_t(p[0])|(uint32_t(p[1])<<8)|(uint32_t(p[2])<<16)|(uint32_t(p[3])<<24); }
inline uint32_t crc32(const uint8_t* p,size_t n) {
 uint32_t c=0xffffffff;
 for(size_t i=0;i<n;i++){c^=p[i];for(int b=0;b<8;b++)c=(c>>1)^((c&1)?0xedb88320:0);}
 return ~c;
}
inline int32_t signed32(const uint8_t *p){const uint32_t v=u32(p);return v<=0x7fffffff?int32_t(v):int32_t(int64_t(v)-0x100000000LL);}
constexpr size_t MAX_POINTS=100,MAX_ROUTE_BYTES=12+9*MAX_POINTS;
struct Point {int32_t lat,lon;uint8_t cue; Point(int32_t a=0,int32_t b=0,uint8_t c=0):lat(a),lon(b),cue(c){}};
inline double distance(int32_t lat1,int32_t lon1,int32_t lat2,int32_t lon2){
 constexpr double k=0.0111194926644559; // metres / 1e-7 degree
 double y=(double(lat2)-lat1)*k,x=(double(lon2)-lon1)*k*cos((double(lat1)+lat2)*0.5e-7*0.0174532925199433);
 return sqrt(x*x+y*y);
}
struct RouteData {
 Point points[MAX_POINTS];uint16_t count=0;
 bool decode(const uint8_t* p,size_t n){
  count=0;
  if(n<30 || n>MAX_ROUTE_BYTES || memcmp(p,"RBR2",4) || p[6] || p[7])return false;
  uint16_t c=p[4]|uint16_t(p[5])<<8;
  if(c<2 || c>MAX_POINTS || n!=12+size_t(c)*9 || crc32(p,n-4)!=u32(p+n-4))return false;
  for(uint16_t i=0;i<c;i++){
   const uint8_t* q=p+8+i*9;Point pt{signed32(q),signed32(q+4),q[8]};
   if(pt.lat<-850000000 || pt.lat>850000000 || pt.lon<-1800000000 || pt.lon>1800000000 || pt.cue<1 || pt.cue>4)return false;
   if((i==c-1)!=(pt.cue==4) || (i==0 && pt.cue!=3))return false;
   if(i){const Point& prev=points[i-1];double d=distance(prev.lat,prev.lon,pt.lat,pt.lon);if(d<25 || d>200)return false;}
   points[i]=pt;
  }
  count=c;return true;
 }
};

inline double bearing(const Point &a,const Point &b){
 const double dx=(double(b.lon)-a.lon)*cos((double(a.lat)+b.lat)*0.5e-7*0.0174532925199433);
 const double dy=double(b.lat)-a.lat;
 double value=atan2(dx,dy)*57.29577951308232;return value<0?value+360:value;
}
inline double angleDelta(double a,double b){double d=a-b;while(d>180)d-=360;while(d<-180)d+=360;return d;}
enum class GuidanceState { Stopped, WaitingFix, WaitingHeading, OffRoute, Tracking, Arrived, Fault };
class RouteGuidance {
 public:
  explicit RouteGuidance(HapticCues &h):haptic_(h){}
  static bool decodeRoute(const uint8_t *bytes,size_t size,RouteData &candidate){
    if(!bytes)return false;
    if(!candidate.decode(bytes,size))return false;
    // A supplied turn cue must agree with the incoming/outgoing geometry.
    // U-turns need a separate cue and are deliberately unsupported here.
    for(uint16_t i=1;i+1<candidate.count;++i){
      const double turn=angleDelta(bearing(candidate.points[i],candidate.points[i+1]),bearing(candidate.points[i-1],candidate.points[i]));
      if(fabs(turn)>135)return false;
      const uint8_t expected=turn>25?2:turn<-25?1:3;
      if(candidate.points[i].cue!=expected)return false;
    }
    return true;
  }
  static bool validate(const uint8_t *bytes,size_t size){RouteData candidate;return decodeRoute(bytes,size,candidate);}
  bool load(const uint8_t *bytes,size_t size){
    stop();RouteData candidate;
    if(!decodeRoute(bytes,size,candidate))return false;
    route_=candidate;return true;
  }
  bool start(uint32_t now,bool announce=false){
    if(route_.count<2)return false;
    haptic_.begin(now);next_=near_=0;seen_=pendingAdvance_=false;active_=true;state_=GuidanceState::WaitingFix;
    announcement_=announce;
    if(announce)haptic_.request(HapticCue::ReadAccepted,now); // Two short left pulses: request accepted, never a direction.
    return true;
  }
  void stop(){haptic_.stop();active_=announcement_=false;near_=0;seen_=pendingAdvance_=false;state_=GuidanceState::Stopped;}
  void poll(const GnssFix *fix,uint32_t now,bool stopPressed=false){
    if(stopPressed){stop();return;}
    if(!active_){if(state_==GuidanceState::Arrived)haptic_.poll(now);return;}
    if(announcement_){
      haptic_.poll(now);
      if(haptic_.state()==HapticState::Fault){announcement_=false;active_=false;state_=GuidanceState::Fault;}
      else if(haptic_.state()==HapticState::Idle)announcement_=false;
      return; // No direction or waypoint advancement during the acknowledgement.
    }
    if(!fix || uint32_t(now-fix->receivedAtMs)>=GnssPosition::maxAgeMs ||
       fix->horizontalAccuracyMm==0 || fix->horizontalAccuracyMm>5000 ||
       fix->timeOfWeekMs>=GnssPosition::weekMs || fix->satellites<4 || fix->speedMmS<0 || fix->speedMmS>3500 ||
       fix->latitudeE7<-850000000 || fix->latitudeE7>850000000 ||
       fix->longitudeE7<-1800000000 || fix->longitudeE7>1800000000){hold(GuidanceState::WaitingFix);return;}
    const Point &target=route_.points[next_];
    const double uncertainty=fix->horizontalAccuracyMm/1000.0;
    const double d=distance(fix->latitudeE7,fix->longitudeE7,target.lat,target.lon);
    double cross=d;
    if(next_){
      const Point &prev=route_.points[next_-1];
      const double scale=cos((double(prev.lat)+target.lat)*0.5e-7*0.0174532925199433);
      const double dx=(double(target.lon)-prev.lon)*scale,dy=double(target.lat)-prev.lat;
      const double px=(double(fix->longitudeE7)-prev.lon)*scale,py=double(fix->latitudeE7)-prev.lat;
      double t=(px*dx+py*dy)/(dx*dx+dy*dy);if(t<0)t=0;if(t>1)t=1;
      cross=sqrt((px-t*dx)*(px-t*dx)+(py-t*dy)*(py-t*dy))*.0111194926644559;
    }
    if(cross+uncertainty>20){hold(GuidanceState::OffRoute);return;}
    if(target.cue!=4 && !pendingAdvance_){
      const double required=next_?bearing(route_.points[next_-1],target):bearing(target,route_.points[1]);
      if(fix->speedMmS<800 || fix->speedMmS>3500 || fix->speedAccuracyMmS>500 ||
         fix->courseE5<0 || fix->courseE5>=36000000 || !fix->courseAccuracyE5 ||
         fix->courseAccuracyE5>2000000 || fabs(angleDelta(fix->courseE5/100000.0,required))>45){
        hold(GuidanceState::WaitingHeading);return;
      }
    }
    haptic_.poll(now);
    if(haptic_.state()==HapticState::Fault){hold(GuidanceState::Fault);active_=false;return;}
    state_=GuidanceState::Tracking;
    if(pendingAdvance_){
      if(haptic_.state()==HapticState::Idle){pendingAdvance_=false;near_=0;if(++next_==route_.count){active_=false;state_=GuidanceState::Arrived;}}
      return;
    }
    if(seen_){const uint32_t delta=(fix->timeOfWeekMs+GnssPosition::weekMs-lastTow_)%GnssPosition::weekMs;
      if(!delta)return;
      if(delta>5000){hold(GuidanceState::WaitingFix);lastTow_=fix->timeOfWeekMs;return;}
    }
    seen_=true;lastTow_=fix->timeOfWeekMs;
    if(d+uncertainty>12){near_=0;return;}
    if(++near_<2)return;
    HapticCue cue=target.cue==1?HapticCue::Left:target.cue==2?HapticCue::Right:target.cue==3?HapticCue::Straight:HapticCue::Arrived;
    if(!haptic_.request(cue,now)){near_=1;return;}
    near_=0;pendingAdvance_=true;
  }
  uint16_t count()const{return route_.count;}
  uint16_t waypoint()const{return next_;}
  GuidanceState state()const{return state_;}
  bool active()const{return active_;}
 private:
  void hold(GuidanceState why){haptic_.stop();near_=0;pendingAdvance_=false;state_=why;}
  HapticCues &haptic_;RouteData route_;
  GuidanceState state_=GuidanceState::Stopped;
  uint16_t next_=0;uint8_t near_=0;bool active_=false,seen_=false,pendingAdvance_=false,announcement_=false;uint32_t lastTow_=0;
};
}
