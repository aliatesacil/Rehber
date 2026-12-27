// The satellite receiver of the v14 board (firmware/poc/GnssReceiver.h) against a simulated MAX-M10S: found at start, put to
// sleep, woken for a question, never left awake. Message layouts: u-blox UBX-21035062 R03.
#include "../../firmware/poc/GnssReceiver.h"
#include <cstdio>
#include <deque>
#include <string>
#include <vector>
using namespace rehber::poc;
static unsigned checks=0,bad=0;
#define CHECK(v) do{++checks;if(!(v)){++bad;std::printf("FAIL line %d: %s\n",__LINE__,#v);}}while(0)
static std::string nmea(const std::string& body){unsigned s=0;for(char c:body)s^=uint8_t(c);char e[8];std::snprintf(e,sizeof e,"*%02X\r\n",s);return "$"+body+e;}
static std::string rmc(char st,char mode,const char* sec="19"){return nmea(std::string("GNRMC,1235")+sec+","+st+(st=='A'?",4100.0000,N,02900.0000,E":",,,,")+",0.1,,251226,,,"+mode+",V");}
static std::string gga(int q,int sats){char b[96];std::snprintf(b,sizeof b,"GNGGA,123519,4100.0000,N,02900.0000,E,%d,%02d,1.2,50.0,M,40.0,M,,",q,sats);return nmea(b);}

struct Chip:GnssPort {   // awake: one epoch a second; asleep: any edge wakes it, the first bytes are lost
 bool there=true,awake=true,deaf=false;int fixAfter=5,secs=0,aopBusy=0,sleeps=0,wakes=0,configs=0;uint32_t next=1000;std::deque<uint8_t> out;std::vector<uint8_t> in;
 void put(const std::string&s){for(char c:s)out.push_back(uint8_t(c));}
 void send(const uint8_t*p,size_t n)override{
  if(!there)return;
  if(!awake){awake=true;wakes++;secs=0;next+=0;in.clear();return;}
  in.insert(in.end(),p,p+n);
  for(size_t i=0;i+8<=in.size();){
   if(in[i]!=0xB5||in[i+1]!=0x62){i++;continue;}
   const size_t len=in[i+4]|in[i+5]<<8;if(i+8+len>in.size())return;
   uint8_t a=0,b=0;for(size_t k=i+2;k<i+6+len;k++){a=uint8_t(a+in[k]);b=uint8_t(b+a);}
   CHECK(a==in[i+6+len]&&b==in[i+7+len]);
   const uint8_t*d=&in[i+6];const int id=in[i+2]<<8|in[i+3];
   if(id==0x0241){CHECK(len==16&&d[0]==0&&d[4]==0&&d[8]==6&&d[12]==8);if(!deaf){awake=false;sleeps++;out.clear();}}
   if(id==0x068A){configs++;CHECK(len==9&&d[1]==3&&d[4]==0x01&&d[5]==0x00&&d[6]==0x23&&d[7]==0x10&&d[8]==1);}
   if(id==0x0160&&len==0){std::string r;const uint8_t body[20]={0x01,0x60,16,0,0,0,0,0,1,uint8_t(aopBusy>0),};uint8_t x=0,y=0;r+="\xB5\x62";for(uint8_t c:body){r+=char(c);x=uint8_t(x+c);y=uint8_t(y+x);}r+=char(x);r+=char(y);put(r);if(aopBusy)aopBusy--;}
   in.erase(in.begin(),in.begin()+long(i+8+len));i=0;}}
 void tick(uint32_t t){if(!there||!awake||int32_t(t-next)<0)return;next=t+1000;secs++;const bool f=secs>fixAfter;put(rmc(f?'A':'V',f?'A':'N'));put(gga(f?1:0,f?7:0));}
};
struct World{Chip c;GnssReceiver r{c,3};uint32_t t=0;int clocks=0;
 World(){}
 void run(uint32_t ms){for(uint32_t e=t+ms;t<e;t+=10){c.tick(t);while(!c.out.empty()){uint8_t b=c.out.front();c.out.pop_front();if(r.feed(b,t))clocks++;}r.step(t);}}
};
int main(){
 {World w;w.r.begin(0);w.run(4000);                                      // found at start, set up and put to sleep
  CHECK(w.r.present()&&w.r.asleep()&&w.c.sleeps==1&&!w.c.awake&&w.c.configs==1);
  w.run(60000);CHECK(w.c.sleeps==1&&w.c.wakes==0);
  w.r.want(true,w.t);w.run(5000);CHECK(w.c.awake&&w.c.wakes==1&&!w.r.asleep()&&!w.r.position().fresh(w.t,60000));
  w.run(5000);const GnssPosition&p=w.r.position();CHECK(p.fresh(w.t,2000)&&p.latE7==410000000&&p.lonE7==290000000&&p.accM==6&&w.clocks>0);
  w.r.want(false,w.t);w.run(5000);CHECK(!w.c.awake&&w.r.asleep());
  CHECK(w.r.position().fresh(w.t,60000)&&w.r.position().ageMs(w.t)>=2000);   // the last position stays, with its age
  w.run(3700000);CHECK(!w.r.position().have);}                                // ... for an hour
 {World w;w.r.begin(0);w.run(4000);w.c.fixAfter=0;w.r.want(true,w.t);        // the first seconds of a fix are not used
  int n=0;while(!w.r.position().have&&n<100){w.run(100);n++;}CHECK(w.c.secs>=3&&w.c.secs<=5);}
 {World w;w.c.awake=false;w.r.begin(0);w.run(6000);                          // the ESP restarted, the receiver slept on
  CHECK(w.r.present()&&w.c.wakes==1&&w.c.sleeps==1&&!w.c.awake);}
 {World w;w.c.there=false;w.r.begin(0);w.run(8000);CHECK(!w.r.present()&&w.r.asleep());
  w.r.want(true,w.t);w.run(20000);CHECK(!w.r.position().have);w.r.want(false,w.t);w.run(3000);CHECK(w.r.asleep());}
 {World w;w.r.begin(0);w.run(4000);w.r.want(true,w.t);w.run(12000);w.c.aopBusy=6;   // the orbit forecast is finished first
  w.r.want(false,w.t);w.run(3000);CHECK(w.c.awake);w.run(12000);CHECK(!w.c.awake&&w.r.asleep());
  w.r.want(true,w.t);w.run(12000);w.c.aopBusy=1000;w.r.want(false,w.t);w.run(35000);CHECK(!w.c.awake);}   // but not for ever
 {World w;w.c.deaf=true;w.r.begin(0);w.run(20000);CHECK(w.c.awake&&!w.r.asleep());   // it did not go to sleep: asked again
  w.c.deaf=false;w.run(70000);CHECK(!w.c.awake&&w.r.asleep());}
 {World w;w.r.begin(0);w.run(20000);CHECK(!w.c.awake&&w.r.asleep());   // a stray edge woke it: noticed, back to sleep
  w.c.awake=true;w.run(8000);CHECK(!w.c.awake&&w.r.asleep());}
 {World w;w.r.begin(0);w.run(4000);w.r.want(true,w.t);w.run(8000);w.r.want(false,w.t);w.run(1100);w.r.want(true,w.t);w.run(9000);   // changed its mind
  CHECK(w.c.awake&&!w.r.asleep());w.r.want(false,w.t);w.run(6000);CHECK(!w.c.awake);}
 {World w;w.r.begin(0);w.run(4000);w.r.want(true,w.t);w.run(9000);w.c.awake=false;w.c.sleeps=0;   // lost power for a moment, or slept by itself
  w.run(20000);CHECK(w.c.awake&&w.r.position().fresh(w.t,3000));}
 {struct P:GnssPort{void send(const uint8_t*,size_t)override{}}p;GnssReceiver r(p,1);   // an estimated position is no position
  auto say=[&](const std::string&s){for(char c:s)r.feed(uint8_t(c),1000);};
  say(gga(6,5)+rmc('A','E'));CHECK(!r.position().have);say(gga(1,3)+rmc('A','A'));CHECK(!r.position().have);
  say(gga(1,6)+rmc('A','D'));CHECK(r.position().have);}
 {struct P:GnssPort{void send(const uint8_t*,size_t)override{}}p;GnssReceiver r(p,1);   // walking: speed and course come with the position
  auto say=[&](const std::string&s,uint32_t at){for(char c:s)r.feed(uint8_t(c),at);};
  const auto step=[&](const char*sec,const char*way,uint32_t at){say(gga(1,9)+nmea(std::string("GNRMC,1235")+sec+",A,4100.0000,N,02900.0000,E,"+way+",251226,,,A,V"),at);};
  for(int i=0;i<6;++i)step(("1"+std::to_string(i)).c_str(),"2.4,271.5",1000u+1000u*unsigned(i));
  CHECK(r.position().have&&r.position().moving&&r.position().speedCms==123&&r.position().courseDeci==2715&&r.position().atMs==6000);
  step("16","0.05,",7000);CHECK(r.position().atMs==7000&&!r.position().moving);}
 std::printf("gnss_receiver_test: %u checks, %u failed\n",checks,bad);return bad!=0;}
