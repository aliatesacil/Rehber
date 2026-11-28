#pragma once
#include <stdint.h>
#include <stddef.h>
#include <math.h>
#include <string.h>
namespace rehber {
inline uint32_t u32(const uint8_t* p) { return uint32_t(p[0])|(uint32_t(p[1])<<8)|(uint32_t(p[2])<<16)|(uint32_t(p[3])<<24); }
inline uint32_t crc32(const uint8_t* p,size_t n) {
 uint32_t c=0xffffffff;
 for(size_t i=0;i<n;i++){c^=p[i];for(int b=0;b<8;b++)c=(c>>1)^((c&1)?0xedb88320:0);}
 return ~c;
}
struct Fix {
 int32_t lat=0,lon=0,speed=0; uint32_t accuracy=0,tow=0,received=0; bool valid=false;
 bool usable(uint32_t now) const {return valid && uint32_t(now-received)<=5000 && accuracy>0 && accuracy<=12000 && speed>=0 && speed<=3500;}
};
// Fixed storage, bounds before every write, checksum before decoding. Ignore NMEA.
class UbxParser {
 uint8_t state=0,cls=0,id=0,a=0,b=0,checkA=0,payload[92]{};
 uint16_t length=0,index=0; uint32_t lastByte=0;
 void sum(uint8_t v){a+=v;b+=a;}
 public:
 void reset(){state=0;}
 bool feed(uint8_t v,uint32_t now,Fix& fix){
  if(state && uint32_t(now-lastByte)>250)state=0;
  lastByte=now;
  switch(state){
   case 0: if(v==0xb5)state=1;break;
   case 1: state=v==0x62?2:(v==0xb5?1:0);a=b=0;break;
   case 2: cls=v;sum(v);state=3;break;
   case 3: id=v;sum(v);state=4;break;
   case 4: length=v;sum(v);state=5;break;
   case 5: length|=uint16_t(v)<<8;sum(v);index=0;state=length>1024?0:(length?6:7);break;
   case 6: if(index<sizeof(payload))payload[index]=v;index++;sum(v);if(index==length)state=7;break;
   case 7: checkA=v;state=8;break;
   case 8:
    state=0;
    if(checkA!=a || v!=b || cls!=1 || id!=7 || length!=92)return false;
    fix.tow=u32(payload);fix.lon=int32_t(u32(payload+24));fix.lat=int32_t(u32(payload+28));
    fix.accuracy=u32(payload+40);fix.speed=int32_t(u32(payload+60));fix.received=now;
    fix.valid=payload[20]==3 && (payload[21]&1) && !(payload[78]&1) && payload[23]>=5 && fix.tow<604800000 &&
       fix.lat>=-850000000 && fix.lat<=850000000 && fix.lon>=-1800000000 && fix.lon<=1800000000;
    return true;
  }
  return false;
 }
};
constexpr size_t MAX_POINTS=100,MAX_ROUTE_BYTES=12+9*MAX_POINTS;
struct Point {int32_t lat,lon;uint8_t cue; Point(int32_t a=0,int32_t b=0,uint8_t c=0):lat(a),lon(b),cue(c){}};
inline double distance(int32_t lat1,int32_t lon1,int32_t lat2,int32_t lon2){
 constexpr double k=0.0111194926644559; // metres / 1e-7 degree
 double y=(double(lat2)-lat1)*k,x=(double(lon2)-lon1)*k*cos((double(lat1)+lat2)*0.5e-7*0.0174532925199433);
 return sqrt(x*x+y*y);
}
struct Route {
 Point points[MAX_POINTS];uint16_t count=0;
 bool decode(const uint8_t* p,size_t n){
  count=0;
  if(n<30 || n>MAX_ROUTE_BYTES || memcmp(p,"RBR2",4) || p[6] || p[7])return false;
  uint16_t c=p[4]|uint16_t(p[5])<<8;
  if(c<2 || c>MAX_POINTS || n!=12+size_t(c)*9 || crc32(p,n-4)!=u32(p+n-4))return false;
  for(uint16_t i=0;i<c;i++){
   const uint8_t* q=p+8+i*9;Point pt{int32_t(u32(q)),int32_t(u32(q+4)),q[8]};
   if(pt.lat<-850000000 || pt.lat>850000000 || pt.lon<-1800000000 || pt.lon>1800000000 || pt.cue<1 || pt.cue>4)return false;
   if((i==c-1)!=(pt.cue==4) || (i==0 && pt.cue!=3))return false;
   if(i){const Point& prev=points[i-1];double d=distance(prev.lat,prev.lon,pt.lat,pt.lon);if(d<25 || d>200)return false;}
   points[i]=pt;
  }
  count=c;return true;
 }
};
class OfflineNavigation {
 const Route* route=nullptr;uint16_t next=0;uint8_t nearCount=0;
 bool seen=false;uint32_t lastTow=0,lastGood=0;
 public:
 bool active=false,holding=true,arrived=false;
 uint8_t lastCue=0;
 void start(const Route& r){route=&r;next=0;nearCount=0;seen=false;active=r.count>=2;holding=true;arrived=false;lastCue=0;}
 void stop(){active=false;holding=true;lastCue=0;}
 uint16_t waypoint()const{return next;}
 void invalidate(){holding=true;nearCount=0;}
 void tick(uint32_t now){if(!seen || uint32_t(now-lastGood)>5000){holding=true;nearCount=0;}}
 uint8_t update(const Fix& f,uint32_t now){
  if(!active || !route)return 0;
  if(!f.usable(now)){holding=true;nearCount=0;return 0;}
  if(seen){
   uint32_t delta=(f.tow+604800000-lastTow)%604800000;
   if(delta==0 || delta>10000){if(delta) {holding=true;nearCount=0;lastTow=f.tow;} return 0;}
  }
  seen=true;lastTow=f.tow;lastGood=now;
  const Point& target=route->points[next];
  double d=distance(f.lat,f.lon,target.lat,target.lon);
  bool corridor=true;
  if(next==0)corridor=d<=20;
  else {
   const Point& prev=route->points[next-1];
   double scale=cos((double(prev.lat)+target.lat)*0.5e-7*0.0174532925199433);
   double dx=(double(target.lon)-prev.lon)*scale,dy=double(target.lat)-prev.lat;
   double px=(double(f.lon)-prev.lon)*scale,py=double(f.lat)-prev.lat;
   double t=(px*dx+py*dy)/(dx*dx+dy*dy);if(t<0)t=0;if(t>1)t=1;
   double ex=px-t*dx,ey=py-t*dy;corridor=sqrt(ex*ex+ey*ey)*0.0111194926644559<=25;
  }
  holding=!corridor;
  if(holding){nearCount=0;return 0;}
  if(d>12){nearCount=0;return 0;}
  if(++nearCount<2)return 0;
  nearCount=0;lastCue=target.cue;next++;
  if(next>=route->count){active=false;arrived=true;}
  return lastCue;
 }
};
}
