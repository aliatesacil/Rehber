#include <cassert>
#include <cstdio>
#include <string>
#include <vector>
#include "NrfPositionClient.h"
#include "NrfRouteAdapter.h"
using namespace rehber_v11;
unsigned checks=0;
#define CHECK(x) do{assert(x);++checks;}while(0)
struct Peer: NrfSerialIo {
 uint32_t now=5000;std::string tx,rx;bool running=false,drop=false,crcBad=false,wrongId=false,searching=false,failRx=false,noMotion=false,stale=false,frozen=false,extra=false;
 uint32_t frozenSeq=0,frozenTime=0;unsigned receiveChunk=13,sendChunk=4;
 np_frame last{};
 uint32_t nowMs()const override{return now;}
 bool clearRx()override{rx.clear();return true;}
 int receive(uint8_t *p,size_t n)override{
  if(failRx)return -1;
  n=std::min(n,std::min(rx.size(),size_t(receiveChunk)));memcpy(p,rx.data(),n);rx.erase(0,n);return int(n);
 }
 int transmit(const uint8_t *p,size_t n)override{
  n=std::min(n,size_t(sendChunk));tx.append(reinterpret_cast<const char*>(p),n);
  if(tx.back()=='\r'){
   tx.pop_back();uint32_t id;unsigned action;assert(np_request(tx.c_str(),&id,&action));tx.clear();
   if(action<2)running=action==1;
   np_frame f{};f.request=id+(wrongId?1:0);f.state=running?(searching?NP_SEARCHING:NP_FIX):NP_OFF;
   if(f.state==NP_FIX){
    f.sequence=now/1000+1;f.uptime_ms=now-now%1000;
    if(frozen){if(!frozenSeq){frozenSeq=f.sequence;frozenTime=f.uptime_ms;}f.sequence=frozenSeq;f.uptime_ms=frozenTime;}
    f.lat_e7=410000000;f.lon_e7=290000000;f.accuracy_mm=1000;f.age_ms=stale?2400:now-f.uptime_ms;
    if(f.age_ms>3000){f={};f.request=id;f.state=NP_STALE;}
    else {f.utc_ms=1791288000000ULL+f.uptime_ms;f.satellites=6;f.motion_valid=noMotion?0:1;
      if(!noMotion){f.speed_mm_s=1000;f.speed_accuracy_mm_s=100;f.course_e5=0;f.course_accuracy_e5=100000;}}
   }
   last=f;char line[256];assert(np_encode(line,sizeof(line),&f)>0);
   if(crcBad)line[12]=line[12]=='0'?'1':'0';
   if(!drop)rx=std::string(line)+"\r\nOK\r\n"+(extra?"unexpected\r\n":"");
  }
  return int(n);
 }
};
void advance(Peer &p,NrfPositionClient &c,unsigned ms){for(unsigned i=0;i<ms;i+=5){p.now+=5;c.poll();}}
struct Motor:rehber_v10::HapticIo{unsigned pulses=0;bool on=false;void allOff()override{on=false;}bool drive(rehber_v10::HapticSide)override{on=true;++pulses;return true;}};
std::vector<uint8_t> routeBlob(){
 std::vector<uint8_t>b(30);memcpy(b.data(),"RBR2",4);b[4]=2;
 auto put=[&](unsigned at,uint32_t v){for(unsigned j=0;j<4;++j)b[at+j]=uint8_t(v>>(8*j));};
 put(8,410000000);put(12,290000000);b[16]=3;put(17,410003000);put(21,290000000);b[25]=4;
 put(26,rehber_v10::crc32(b.data(),26));return b;
}
int main(){
 CHECK(np_crc("123456789",9)==0xcbf43926u);
 uint32_t id;unsigned action;CHECK(np_request("AT#RPOS2=4294967295,2",&id,&action)&&id==UINT32_MAX&&action==2);
 for(auto s:{"AT#RPOS2=0,2","AT#RPOS2=4294967296,2","AT#RPOS2=1,3","AT#RPOS2=-1,2","AT#RPOS2=1,2junk"})CHECK(!np_request(s,&id,&action));
 Peer p;NrfPositionClient c(p);NrfPosition fix;CHECK(c.begin());CHECK(!c.begin());
 advance(p,c,700);CHECK(!c.fix(p.now,fix));advance(p,c,1000);CHECK(c.fix(p.now,fix));CHECK(fix.utcQualified);
 CHECK(fix.sample.lat_e7==410000000&&fix.sample.satellites==6&&fix.sample.speed_mm_s==1000);
 char line[256];CHECK(np_encode(line,sizeof(line),&fix.sample)>0);np_frame decoded{};CHECK(np_decode(line,&decoded));
 for(size_t i=0;i<strlen(line);++i){std::string altered=line;altered[i]^=1;CHECK(!np_decode(altered.c_str(),&decoded));}
 CHECK(np_encode(line,10,&fix.sample)<0);
 rehber_v10::GnssFix mapped;CHECK(routeFix(c,p.now,mapped));CHECK(mapped.timeOfWeekMs==fix.sample.uptime_ms%rehber_v10::GnssPosition::weekMs);
 Motor m;rehber_v10::HapticCues h(m);rehber_v10::RouteGuidance r(h);auto blob=routeBlob();CHECK(r.load(blob.data(),blob.size()));CHECK(r.start(p.now));
 for(unsigned i=0;i<2500;i+=5){advance(p,c,5);bool usable=routeFix(c,p.now,mapped);r.poll(usable?&mapped:nullptr,p.now);}
 CHECK(m.pulses==2);CHECK(r.waypoint()==1);
 p.failRx=true;advance(p,c,1100);CHECK(c.state()==NrfPositionState::Fault);CHECK(!routeFix(c,p.now,mapped));r.poll(nullptr,p.now);CHECK(!m.on);
 for(unsigned mode=0;mode<6;++mode){Peer x;NrfPositionClient n(x);x.crcBad=mode==0;x.wrongId=mode==1;x.drop=mode==2;x.failRx=mode==3;x.extra=mode==4;CHECK(n.begin());if(mode==5)x.now+=201;advance(x,n,2800);CHECK(n.state()==NrfPositionState::Fault);CHECK(!n.fix(x.now,fix));}
 for(unsigned mode=0;mode<4;++mode){Peer x;NrfPositionClient n(x);CHECK(n.begin());advance(x,n,1700);CHECK(n.fix(x.now,fix));
  x.searching=mode==0;x.stale=mode==1;x.frozen=mode==2;x.noMotion=mode==3;advance(x,n,4000);
  if(mode==3){CHECK(n.fix(x.now,fix));CHECK(!routeFix(n,x.now,mapped));}
  else CHECK(!n.fix(x.now,fix));
 }
 Peer x;NrfPositionClient n(x);CHECK(n.begin());advance(x,n,1700);CHECK(n.stop());advance(x,n,500);CHECK(n.state()==NrfPositionState::Idle&&!n.fix(x.now,fix));
 Peer wrap;wrap.now=UINT32_MAX-1500;NrfPositionClient wc(wrap);CHECK(wc.begin());advance(wrap,wc,3000);CHECK(wc.state()==NrfPositionState::Running); // uptime reset requires reacquisition
 c.cancel();CHECK(!c.fix(p.now,fix));CHECK(c.state()==NrfPositionState::Idle);
 printf("PASS: %u wire/client/route assertions including CRC byte mutations, partial I/O, stale/duplicate/failed replies and stop\n",checks);
}
