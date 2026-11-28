#include "../../firmware/esp32/RehberV10/GnssReceiver.h"
#include <cassert>
#include <vector>
#include <deque>
#include <iostream>
#include <algorithm>
using namespace rehber_v10;
using Bytes=std::vector<uint8_t>;
void put(Bytes &p,size_t at,uint32_t v){for(unsigned i=0;i<4;++i)p[at+i]=uint8_t(v>>(8*i));}
Bytes payload(uint32_t tow=1000){Bytes p(92);put(p,0,tow);p[20]=3;p[21]=1;p[23]=8;put(p,24,1512098765);put(p,28,uint32_t(-339865432));put(p,40,2500);return p;}
Bytes frame(const Bytes &p,uint8_t cls=1,uint8_t id=7){Bytes f{0xb5,0x62,cls,id,uint8_t(p.size()),uint8_t(p.size()>>8)};f.insert(f.end(),p.begin(),p.end());uint8_t a=0,b=0;for(size_t i=2;i<f.size();++i){a=uint8_t(a+f[i]);b=uint8_t(b+a);}f.push_back(a);f.push_back(b);return f;}
void feed(GnssPosition &p,const Bytes &f,uint32_t now){for(auto b:f)p.feed(b,now);}
void ready(GnssPosition &p){feed(p,frame(payload(1000)),100);feed(p,frame(payload(2000)),1100);GnssFix f;assert(p.fix(1100,f));}
struct Power: GnssPowerIo {
 bool gate=true,on=false,io=false,broken=false;
 bool interfaceEnable(bool b)override{if(broken)return false;io=b;return true;}
 bool receiverEnable(bool b)override{assert(!io);if(broken)return false;on=b;return true;}
 bool switchReady(bool &v)override{if(broken)return false;v=gate;return true;}
 void emergencyReset()override{on=io=false;}
};
struct Serial: GnssSerialIo {
 std::deque<uint8_t> q;int opens=0,closes=0,reads=0,polls=0,purges=0;bool beginOk=true,readOk=true,pollOk=true,purgeOk=true;
 bool begin()override{++opens;return beginOk;}
 void end()override{++closes;q.clear();}
 bool discardInput()override{++purges;q.clear();return purgeOk;}
 int read(uint8_t *b,size_t n)override{++reads;if(!readOk)return -1;size_t count=std::min(n,q.size());for(size_t i=0;i<count;++i){b[i]=q.front();q.pop_front();}return int(count);}
 bool pollPosition()override{++polls;return pollOk;}
 void push(const Bytes &f){q.insert(q.end(),f.begin(),f.end());}
};
int cases=0;
int main(){
 {GnssPosition p;GnssFix f;assert(!p.fix(0,f));feed(p,frame(payload()),100);assert(!p.fix(100,f));feed(p,frame(payload(2000)),1100);assert(p.fix(1100,f));assert(f.latitudeE7==-339865432&&f.longitudeE7==1512098765&&f.horizontalAccuracyMm==2500&&f.satellites==8);++cases;
  assert(p.fix(3599,f)&&!p.fix(3600,f));f.latitudeE7=99;assert(!p.fix(3600,f)&&f.latitudeE7==99);++cases;}
 // Complete but unqualified updates immediately revoke the old position.
 for(int mutation=0;mutation<12;++mutation){GnssPosition p;ready(p);Bytes v=payload(3000);
  switch(mutation){case 0:v[20]=2;break;case 1:v[20]=4;break;case 2:v[21]=0;break;case 3:v[78]=1;break;case 4:v[23]=3;break;case 5:put(v,40,10001);break;case 6:put(v,40,0);break;case 7:put(v,24,1800000001);break;case 8:put(v,28,900000001);break;case 9:put(v,0,GnssPosition::weekMs);break;case 10:v.resize(91);break;case 11:v.resize(93);break;}
  feed(p,frame(v),2100);GnssFix f;assert(!p.fix(2100,f));++cases;}
 for(size_t i:{size_t(25),size_t(98),size_t(99)}){GnssPosition p;ready(p);auto f=frame(payload(3000));f[i]^=1;feed(p,f,2100);GnssFix fix;assert(!p.fix(2100,fix));++cases;}
 {GnssPosition p;ready(p);feed(p,frame(payload(2000)),3500);GnssFix f;assert(!p.fix(3600,f));++cases;}
 {GnssPosition p;feed(p,frame(payload(1000)),100);feed(p,frame(payload(2000)),100);GnssFix f;assert(!p.fix(100,f));feed(p,frame(payload(3000)),1100);assert(p.fix(1100,f));++cases;}
 {GnssPosition p;feed(p,frame(payload(GnssPosition::weekMs-500)),100);feed(p,frame(payload(500)),1100);GnssFix f;assert(p.fix(1100,f)&&f.timeOfWeekMs==500);++cases;}
 {GnssPosition p;ready(p);feed(p,frame(payload(1000)),2100);GnssFix f;assert(!p.fix(2100,f));++cases;}
 {GnssPosition p;ready(p);feed(p,frame(payload(100000)),2100);GnssFix f;assert(!p.fix(2100,f));++cases;}
 {GnssPosition p;feed(p,frame(payload(1000)),0xffffff00);feed(p,frame(payload(2000)),uint32_t(0xffffff00u+1000));GnssFix f;assert(p.fix(uint32_t(0xffffff00u+1000),f));assert(!p.fix(uint32_t(0xffffff00u+3500),f));++cases;}
 {GnssPosition p;ready(p);feed(p,frame(Bytes(92),2,7),1200);GnssFix f;assert(p.fix(1200,f));++cases;}
 {GnssPosition p;ready(p);p.reset();GnssFix f;assert(!p.fix(1200,f));feed(p,frame(payload(3000)),2100);assert(!p.fix(2100,f));++cases;}
 {GnssPosition p;const Bytes f=frame(payload());feed(p,Bytes(f.begin(),f.begin()+30),100);feed(p,Bytes(f.begin()+30,f.end()),400);GnssFix v;assert(!p.fix(400,v));feed(p,frame(payload(2000)),1000);feed(p,frame(payload(3000)),2000);assert(p.fix(2000,v));++cases;}
 {GnssPosition p;feed(p,Bytes{0xb5,0x62,1,7,0xff,0xff},100);feed(p,frame(payload(1000)),200);feed(p,frame(payload(2000)),1200);GnssFix v;assert(p.fix(1200,v));++cases;}
 {GnssPosition p;auto v=payload();put(v,24,0x00b56200);feed(p,frame(v),100);put(v,0,2000);feed(p,frame(v),1100);GnssFix f;assert(p.fix(1100,f)&&f.longitudeE7==0x00b56200);++cases;}
 {GnssPosition p;uint32_t random=5;for(unsigned i=0;i<200000;++i){random=random*1664525u+1013904223u;p.feed(uint8_t(random>>24),i);}GnssFix f;assert(!p.fix(200000,f));p.reset();ready(p);++cases;}
 {Power io;GnssPower power(io);Serial serial;GnssReceiver r(power,serial);assert(r.begin(0)&&serial.opens==1&&!io.io);assert(!r.begin(1));r.poll(2);r.poll(22);assert(serial.reads==0);r.poll(27);assert(io.io&&serial.purges==1&&serial.polls==1);
  for(uint32_t t=100;t<=1200;t+=100){if(t==200)serial.push(frame(payload(1000)));if(t==1200)serial.push(frame(payload(2000)));r.poll(t);}
  GnssFix f;assert(r.fix(1200,f));++cases;
  serial.push(frame(payload(3000)));r.poll(1500);assert(!r.fix(1500,f)&&serial.purges==2);++cases;
  r.stop();assert(!r.active()&&!r.fix(1500,f)&&!io.on&&!io.io&&serial.closes==1);++cases;}
 for(int fault=0;fault<5;++fault){Power io;GnssPower power(io);Serial serial;GnssReceiver r(power,serial);
  if(fault==0)serial.beginOk=false;
  const bool started=r.begin(0);assert(started==(fault!=0));
  if(started){r.poll(2);r.poll(22);if(fault==1)serial.purgeOk=false;if(fault==2)serial.readOk=false;if(fault==3)serial.pollOk=false;if(fault==4)io.broken=true;r.poll(27);}
  assert(!r.active()&&!io.io&&!io.on&&serial.closes>0);assert(r.fault()==(fault==4?GnssReceiverFault::Power:GnssReceiverFault::Serial));++cases;}
 {GnssPosition p;ready(p);p.expire(3600);GnssFix f;assert(!p.fix(1100,f));feed(p,frame(payload(3000)),4100);assert(!p.fix(4100,f));feed(p,frame(payload(4000)),5100);assert(p.fix(5100,f));++cases;}
 {Power io;GnssPower power(io);Serial serial;GnssReceiver r(power,serial);assert(r.begin(0));r.poll(2);r.poll(22);r.poll(27);io.gate=false;r.poll(77);assert(!r.active()&&!io.on&&!io.io&&r.fault()==GnssReceiverFault::Power);++cases;}
 {GnssPosition p;Bytes v=payload(1000);put(v,60,1000);put(v,64,9000000);put(v,68,100);put(v,72,1000000);feed(p,frame(v),100);put(v,0,2000);feed(p,frame(v),1100);GnssFix f;assert(p.fix(1100,f));assert(f.speedMmS==1000&&f.courseE5==9000000&&f.speedAccuracyMmS==100&&f.courseAccuracyE5==1000000);++cases;}
 std::cout<<cases<<" GNSS parser/receiver scenarios PASS; simulated serial and power only\n";
}
