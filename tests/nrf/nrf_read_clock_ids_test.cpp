#include "NrfReadClock.h"
#include "Esp32ReadIds.h"
#include <cassert>
#include <set>
#include <string>
#include <cstdio>
using namespace rehber_v11;
static unsigned checks;
#define CHECK(x) do{assert(x);++checks;}while(0)
int main(){
 NrfReadClock clock;NrfPosition p{};uint64_t utc;
 CHECK(!clock.estimate(0,utc)&&utc==0);
 p.sample.state=NP_FIX;p.sample.utc_ms=1791300000123ULL;p.receivedAtMs=1000;p.utcQualified=true;
 CHECK(clock.capture(p,3499)&&clock.estimate(3499,utc)&&utc==1791300002);
 CHECK(!clock.capture(p,3500)&&!clock.estimate(3500,utc));
 p.utcQualified=false;CHECK(!clock.capture(p,1000));p.utcQualified=true;
 p.sample.state=NP_STALE;CHECK(!clock.capture(p,1000));p.sample.state=NP_FIX;
 p.sample.utc_ms=0;CHECK(!clock.capture(p,1000));p.sample.utc_ms=1791300000123ULL;
 CHECK(clock.capture(p,1000));CHECK(clock.headroom(240999));CHECK(!clock.headroom(241000));
 CHECK(clock.estimate(600999,utc)&&!clock.estimate(601000,utc));
 p.receivedAtMs=0xfffffff0u;CHECK(clock.capture(p,20));CHECK(clock.estimate(20,utc)&&utc==1791300000);
 CHECK(!clock.headroom(20,600000));clock.clear();CHECK(!clock.estimate(20,utc));
 p.sample.utc_ms=4102444799900ULL;p.receivedAtMs=1000;CHECK(clock.capture(p,1000));CHECK(!clock.estimate(1100,utc));
 Esp32ReadIds ids;char id[33];uint64_t session;
 CHECK(!ids.next(session,id)&&!session&&id[0]==0);CHECK(ids.beginEarly()&&!ids.beginEarly());
 CHECK(!entropyEnabled&&entropyEnables==1&&entropyDisables==1);
 std::set<uint64_t> sessions;std::set<std::string> requests;
 for(unsigned i=0;i<4096;i++){
  CHECK(ids.next(session,id)&&session&&strlen(id)==32);
  CHECK(sessions.insert(session).second&&requests.insert(id).second);
  for(unsigned j=0;j<32;j++)assert((id[j]>='a'&&id[j]<='f')||(id[j]>='0'&&id[j]<='9'));
 }
 CHECK(!ids.ready()&&!ids.next(session,id)&&!session&&!id[0]);CHECK(entropyEnables==1);
 {Esp32ReadIds bad;randomSeedFail=true;CHECK(!bad.beginEarly()&&!bad.ready()&&!entropyEnabled);randomSeedFail=false;}
 {Esp32ReadIds bad;CHECK(bad.beginEarly());randomGenerateFail=true;CHECK(!bad.next(session,id)&&!session&&!id[0]&&!bad.ready());randomGenerateFail=false;}
 {Esp32ReadIds bad;CHECK(bad.beginEarly());randomZero=true;CHECK(!bad.next(session,id)&&!session&&!id[0]&&!bad.ready());randomZero=false;}
 printf("PASS: %u GNSS clock/wrap/headroom and entropy lifecycle/ID mapping assertions; RNG/DRBG APIs mocked, not entropy quality proof\n",checks);
}
