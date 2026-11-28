// v63 load arbiter: image rule (no drum/ERM during exposure) and peak-current rule (modem bursts
// first, speech halves, drum pauses), exhaustively over every order of requests and modem states.
#include "../../firmware/system/LoadArbiter.h"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <vector>
using namespace rehber::system;
static unsigned checks=0,cases=0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line%d %s\n",__LINE__,#v);assert(v);}}while(0)
static void invariants(const LoadArbiter& a,const LoadBudget& b){
 CHECK(!(a.active(Load::Camera)&&(a.active(Load::Drum)||a.active(Load::Haptic))));      // image rule
 CHECK(a.drawMa()<=b.limitMa);}                                                            // current rule, always
int main(){
 LoadBudget b;
 {++cases;LoadArbiter a;CHECK(a.request(Load::Camera)==Decision::Grant);CHECK(a.request(Load::Drum)==Decision::Defer&&a.request(Load::Haptic)==Decision::Defer);
  a.release(Load::Camera);CHECK(a.request(Load::Drum)==Decision::Grant);CHECK(a.request(Load::Camera)==Decision::Defer);}   // capture waits for the drum
 {++cases;LoadArbiter a;CHECK(a.request(Load::Haptic)==Decision::Grant);CHECK(a.request(Load::Camera)==Decision::Defer);a.release(Load::Haptic);CHECK(a.request(Load::Camera)==Decision::Grant);}
 {++cases;LoadArbiter a;CHECK(a.request(Load::Speech)==Decision::Grant&&!a.speechReduced());                                 // 90+250
  Throttle t=a.modemBurst(true);CHECK(t.speechReduced&&a.speechReduced()&&a.drawMa()<=b.limitMa);                           // 90+350+125
  a.modemBurst(false);CHECK(!a.speechReduced());}                                                                            // full volume again
 {++cases;LoadArbiter a;a.modemBurst(true);CHECK(a.request(Load::Speech)==Decision::GrantReduced);CHECK(a.request(Load::Drum)==Decision::Defer);CHECK(a.request(Load::Haptic)==Decision::Defer);}
 {++cases;LoadArbiter a;CHECK(a.request(Load::Drum)==Decision::Grant&&a.request(Load::Speech)==Decision::Grant);              // 90+130+250
  Throttle t=a.modemBurst(true);CHECK(t.speechReduced&&t.drumPaused&&!a.active(Load::Drum));}
 {++cases;LoadArbiter a;CHECK(a.request(Load::Camera)==Decision::Grant&&a.request(Load::Speech)==Decision::Grant);            // 90+140+250
  Throttle t=a.modemBurst(true);CHECK(t.speechPaused&&!a.active(Load::Speech)&&a.active(Load::Camera)&&a.drawMa()==580);       // capture survives the burst
  a.modemBurst(false);CHECK(a.request(Load::Speech)==Decision::Grant&&!a.speechReduced());}
 // Exhaustive: every sequence of 6 actions over {request X, release X, modem on/off} keeps both invariants.
 std::vector<int> acts;for(int i=0;i<12;i++)acts.push_back(i);   // 0-4 request, 5-9 release, 10 modem on, 11 modem off
 const Load L[5]={Load::Speech,Load::Haptic,Load::Drum,Load::Camera,Load::Modem};
 unsigned seqs=0;
 for(int s=0;s<12*12*12*12*12*12;s++){int v=s;LoadArbiter a;
  for(int k=0;k<6;k++){int act=v%12;v/=12;
   if(act<4)a.request(L[act]);else if(act==4)a.request(Load::Base);else if(act<9)a.release(L[act-5]);else if(act==9)a.release(Load::Base);
   else a.modemBurst(act==10);
   invariants(a,b);}
  seqs++;}
 cases+=seqs;
 std::printf("{\"limit_mA\":%u,\"sequences\":%u,\"scenarios\":%u,\"assertions\":%u}\n",b.limitMa,seqs,cases,checks);
}
