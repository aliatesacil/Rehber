#ifndef REHBER_V11_COMPACT_TARGET_NRFREADCLOCK_H
#define REHBER_V11_COMPACT_TARGET_NRFREADCLOCK_H
#include "NrfPositionClient.h"
#include "NrfCellPolicy.h"
namespace rehber_v11 {
// A bounded GNSS calendar snapshot for TLS certificate dates, not authenticated
// time or a measured time-accuracy guarantee. Require the client's two advancing
// qualified PVT epochs. Reacquire on every read instead of reusing across boots.
class NrfReadClock {
 public:
  void clear(){utcMs_=0;at_=0;}
  bool capture(const NrfPosition& p,uint32_t now){
    clear();uint32_t age=now-p.receivedAtMs;
    if(!p.utcQualified||p.sample.state!=NP_FIX||age>=2500||!cell_utc_valid(p.sample.utc_ms/1000))return false;
    utcMs_=p.sample.utc_ms;at_=p.receivedAtMs;return true;
  }
  bool estimate(uint32_t now,uint64_t& seconds)const{
    seconds=0;if(!utcMs_||uint32_t(now-at_)>=600000)return false;
    seconds=(utcMs_+uint32_t(now-at_))/1000;
    return cell_utc_valid(seconds);
  }
  bool headroom(uint32_t now,uint32_t required=360000)const{
    uint64_t utc;return required<600000&&estimate(now,utc)&&uint32_t(now-at_)<600000-required;
  }
 private:uint64_t utcMs_=0;uint32_t at_=0;
};
}

#endif // REHBER_V11_COMPACT_TARGET_NRFREADCLOCK_H
