#include "../../firmware/esp32/RehberV10/GnssReceiver.h"
#include <cassert>
#include <ctime>
#include <iostream>
#include <vector>
using namespace rehber_v10;
using Bytes=std::vector<uint8_t>;
void put(Bytes &p,size_t at,uint32_t v){for(unsigned i=0;i<4;++i)p[at+i]=uint8_t(v>>(8*i));}
Bytes payload(uint32_t tow,unsigned second){Bytes p(92);put(p,0,tow);p[4]=0xe8;p[5]=7;p[6]=2;p[7]=29;p[8]=12;p[10]=uint8_t(second);p[11]=7;put(p,12,1000);return p;}
Bytes frame(const Bytes &p){Bytes f{0xb5,0x62,1,7,uint8_t(p.size()),uint8_t(p.size()>>8)};f.insert(f.end(),p.begin(),p.end());uint8_t a=0,b=0;for(size_t i=2;i<f.size();++i){a=uint8_t(a+f[i]);b=uint8_t(b+a);}f.push_back(a);f.push_back(b);return f;}
void feed(GnssPosition &g,const Bytes &p,uint32_t now){for(uint8_t v:frame(p))g.feed(v,now);}
void ready(GnssPosition &g,uint32_t now=100){feed(g,payload(1000,1),now);feed(g,payload(2000,2),now+1000);GnssUtcSample u;assert(g.utc(now+1000,u));}
struct Power:GnssPowerIo{
 bool on=false,io=false;bool interfaceEnable(bool b)override{io=b;return true;}bool receiverEnable(bool b)override{on=b;return true;}
 bool switchReady(bool &v)override{v=true;return true;}void emergencyReset()override{on=io=false;}
};
struct Serial:GnssSerialIo{
 Bytes bytes;bool begin()override{return true;}void end()override{bytes.clear();}bool discardInput()override{bytes.clear();return true;}
 bool pollPosition()override{return true;}int read(uint8_t *p,size_t n)override{size_t take=bytes.size()<n?bytes.size():n;for(size_t i=0;i<take;++i)p[i]=bytes[i];bytes.erase(bytes.begin(),bytes.begin()+take);return int(take);}
};
int main(){unsigned cases=0;
 {GnssPosition g;GnssUtcSample u;u.epochMs=42;assert(!g.utc(0,u)&&u.epochMs==42);feed(g,payload(1000,1),100);assert(!g.utc(100,u));feed(g,payload(2000,2),1100);assert(g.utc(1100,u)&&u.epochMs==1709208002000LL&&u.accuracyNs==1000&&!u.receiverReportsAuthenticated);GnssFix f;assert(!g.fix(1100,f));++cases;}
 // Independent libc Gregorian oracle: every day in supported century.
 unsigned dates=0;
 for(int64_t seconds=946684800;seconds<4102444800LL;seconds+=86400){time_t t=static_cast<time_t>(seconds);tm date{};assert(gmtime_r(&t,&date));int64_t out=0;assert(GnssUtc::calendarMs(date.tm_year+1900,date.tm_mon+1,date.tm_mday,0,0,0,out)&&out==seconds*1000);++dates;}
 assert(dates==36525);++cases;
 for(unsigned mutation=0;mutation<18;++mutation){GnssPosition g;ready(g);Bytes p=payload(3000,3);
  switch(mutation){case 0:p[11]&=~1;break;case 1:p[11]&=~2;break;case 2:p[11]&=~4;break;
   case 3:p[22]=32;break;case 4:p[22]=96;break;case 5:p[22]=160;break;case 6:p[6]=0;break;case 7:p[6]=13;break;
   case 8:p[7]=30;break;case 9:p[4]=0xe7;break;case 10:p[8]=24;break;case 11:p[9]=60;break;case 12:p[10]=60;break;
   case 13:put(p,12,100000001);break;case 14:put(p,16,1000000001);break;case 15:put(p,16,uint32_t(-1000000001));break;
   case 16:put(p,0,GnssUtc::weekMs);break;case 17:p.resize(91);break;}
  feed(g,p,2100);GnssUtcSample u;assert(!g.utc(2100,u));feed(g,payload(4000,4),3100);assert(!g.utc(3100,u));feed(g,payload(5000,5),4100);assert(g.utc(4100,u));++cases;
 }
 for(unsigned flag:{0u,224u}){GnssPosition g;auto p=payload(1000,1);p[22]=flag;p[79]=32;feed(g,p,100);put(p,0,2000);p[10]=2;feed(g,p,1100);GnssUtcSample u;assert(g.utc(1100,u)&&u.receiverReportsAuthenticated);++cases;}
 for(int nano:{-1000000000,-999999999,-1,0,1,999999999,1000000000}){GnssPosition g;auto p=payload(1000,1);put(p,16,uint32_t(nano));feed(g,p,100);put(p,0,2000);p[10]=2;feed(g,p,1100);GnssUtcSample u;assert(g.utc(1100,u));const int64_t floor=nano>=0?nano/1000000:-((-int64_t(nano)+999999)/1000000);assert(u.epochMs==1709208002000LL+floor);++cases;}
 {GnssPosition g;ready(g);feed(g,payload(2000,2),3500);GnssUtcSample u;assert(g.utc(3599,u)&&!g.utc(3600,u));++cases;}
 {GnssPosition g;ready(g);feed(g,payload(2000,3),2100);GnssUtcSample u;assert(!g.utc(2100,u));++cases;}
 {GnssPosition g;ready(g);feed(g,payload(3000,9),2100);GnssUtcSample u;assert(!g.utc(2100,u));++cases;}
 {GnssPosition g;feed(g,payload(1000,1),100);feed(g,payload(2000,2),100);GnssUtcSample u;assert(!g.utc(100,u));++cases;}
 {GnssPosition g;feed(g,payload(GnssUtc::weekMs-500,1),100);feed(g,payload(500,2),1100);GnssUtcSample u;assert(g.utc(1100,u));++cases;}
 {GnssPosition g;ready(g,0xffffff00);GnssUtcSample u;assert(g.utc(uint32_t(0xffffff00u+1000),u)&&!g.utc(uint32_t(0xffffff00u+3500),u));++cases;}
 {GnssPosition g;ready(g);g.reset();GnssUtcSample u;assert(!g.utc(1200,u));++cases;}
 {GnssPosition g;ready(g);g.expire(3600);GnssUtcSample u;assert(!g.utc(1100,u));++cases;}
 {GnssPosition g;ready(g);auto f=frame(payload(3000,3));f.back()^=1;for(auto b:f)g.feed(b,2100);GnssUtcSample u;assert(!g.utc(2100,u));++cases;}
 {GnssPosition g;ready(g);auto f=frame(payload(3000,3));for(size_t i=0;i<f.size();++i)g.feed(f[i],i<30?2100:2400);GnssUtcSample u;assert(!g.utc(2400,u));++cases;}
 {Power io;GnssPower power(io);Serial serial;GnssReceiver r(power,serial);GnssUtcSample u;assert(!r.utc(0,u));assert(r.begin(0));r.poll(2);r.poll(22);r.poll(27);
  for(uint32_t t=100;t<=1200;t+=100){if(t==200)serial.bytes=frame(payload(1000,1));if(t==1200)serial.bytes=frame(payload(2000,2));r.poll(t);}
  assert(r.utc(1200,u));r.poll(1500);assert(!r.utc(1500,u));r.stop();assert(!r.utc(1200,u)&&!io.on&&!io.io);++cases;}
 std::cout<<cases<<" UTC scenarios + "<<dates<<" independent Gregorian dates PASS; no receiver or RTC hardware\n";
}
