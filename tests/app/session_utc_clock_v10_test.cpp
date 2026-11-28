#include "../../firmware/esp32/RehberV10/SessionUtcClock.h"
#include <cassert>
#include <ctime>
#include <iostream>
#include <string>
using namespace rehber_v10;
int main(){unsigned cases=0,dates=0;int64_t out=0;char text[64];
 {SessionUtcClock c;assert(!c.estimate(0,out)&&!c.command(0,text,sizeof(text)));++cases;}
 for(int64_t sec=946684800;sec<4102444800LL;sec+=86400){
  SessionUtcClock c;assert(c.capture({(sec+45296)*1000,100,1000,false},100));assert(c.command(100,text,sizeof(text)));
  time_t t=static_cast<time_t>(sec+45296);tm date{};assert(gmtime_r(&t,&date));char iso[64];assert(strftime(iso,sizeof(iso),"%y/%m/%d,%H:%M:%S",&date));
  assert(text==std::string("AT+CCLK=\"")+iso+"+00\"\r");++dates;
 }assert(dates==36525);++cases;
 for(int kind=0;kind<5;++kind){SessionUtcClock c;GnssUtcSample s{1709208002000LL,100,1000,false};
  switch(kind){case 0:s.epochMs=946684799999LL;break;case 1:s.epochMs=4102444800000LL;break;case 2:s.accuracyNs=100000001;break;case 3:s.receivedAtMs=101;break;case 4:s.receivedAtMs=uint32_t(100u-2500);break;}
  assert(!c.capture(s,100)&&!c.estimate(100,out));++cases;
 }
 for(uint32_t start:{100u,0xfffff000u}){SessionUtcClock c;assert(c.capture({1709208002000LL,start,1000,false},start));
  assert(c.reusable(start+239999)&&!c.reusable(start+240000));
  assert(c.estimate(start+299999,out)&&out==1709208301999LL);assert(!c.estimate(start+300000,out));c.expire(start+300000);assert(!c.estimate(start,out));++cases;
 }
 {SessionUtcClock c;assert(c.capture({4102444799999LL,0,1000,false},0));assert(!c.command(1,text,sizeof(text)));++cases;}
 {SessionUtcClock c;assert(c.capture({1709251199999LL,0,1000,false},0));assert(c.command(1,text,sizeof(text))&&std::string(text)=="AT+CCLK=\"24/03/01,00:00:00+00\"\r");++cases;}
 {SessionUtcClock c;assert(c.capture({1709208002000LL,100,1000,false},2599));assert(c.estimate(2599,out)&&out==1709208004499LL);c.clear();assert(!c.estimate(2599,out));++cases;}
 {SessionUtcClock c;assert(c.capture({1709208002000LL,0,1000,false},0));assert(!c.command(0,nullptr,5));assert(!c.command(0,text,0));assert(!c.command(0,text,8)&&text[0]==0);++cases;}
 {SessionUtcClock c;assert(c.capture({1709208002000LL,0,1000,false},0));assert(c.matches("+CCLK: \"24/02/29,12:00:02+00\"",0));assert(c.matches("+CCLK: \"24/02/29,12:00:00+00\"",0));assert(c.matches("+CCLK: \"24/02/29,12:00:04+00\"",0));++cases;
  for(const char *bad:{"", "+CCLK: \"24/02/29,12:00:05+00\"", "+CCLK: \"24/02/29,12:00:02+12\"", "+CCLK: \"24/02/29,12:00:02-00\"", "+CCLK: \"23/02/29,12:00:02+00\"", "+CCLK: \"24/02/30,12:00:02+00\"", "+CCLK: \"24/02/29,12:00:60+00\"", "+CCLK: \"24/02/29,24:00:02+00\"", "+CCLK: \"24/02/29,12:00:02+00\"garbage"}){assert(!c.matches(bad,0));++cases;}
 }
 std::cout<<cases<<" session clock scenarios + "<<dates<<" libc AT date encodings PASS; holdover/RTC precision not physically measured\n";
}
