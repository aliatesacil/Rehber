#include "../../firmware/esp32/RehberV10/HapticCues.h"
#include <cassert>
#include <iostream>
#include <vector>
using namespace rehber_v10;
struct Fake final:HapticIo {
 bool left=false,right=false,fail=false;int offCalls=0;std::vector<HapticSide> history;
 void allOff() override {left=right=false;++offCalls;}
 bool drive(HapticSide side) override {assert(!left&&!right);left=side==HapticSide::Left;right=!left;history.push_back(side);return !fail;}
};
int main(){int tests=0;
 {Fake f;HapticCues h(f);assert(!h.request(HapticCue::Left,0));h.stop();assert(!f.left&&!f.right);assert(h.state()==HapticState::Off);++tests;}
 for(auto cue:{HapticCue::Left,HapticCue::Right,HapticCue::Straight,HapticCue::Arrived,HapticCue::ReadAccepted,HapticCue::ReadFailed}){
  Fake f;HapticCues h(f);h.begin(0);assert(h.request(cue,0));
  for(uint32_t t=0;t<=1200;t+=10){h.poll(t);assert(!(f.left&&f.right));if(t<100)assert(!f.left&&!f.right);}
  assert(h.state()==HapticState::Idle);assert(!f.left&&!f.right);
  std::vector<HapticSide> expected;
  if(cue==HapticCue::Left)expected={HapticSide::Left};
  if(cue==HapticCue::Right)expected={HapticSide::Right};
  if(cue==HapticCue::Straight)expected={HapticSide::Left,HapticSide::Right};
  if(cue==HapticCue::Arrived)expected={HapticSide::Left,HapticSide::Right,HapticSide::Left,HapticSide::Right};
  if(cue==HapticCue::ReadAccepted)expected={HapticSide::Left,HapticSide::Left};
  if(cue==HapticCue::ReadFailed)expected={HapticSide::Right,HapticSide::Right,HapticSide::Right};
  assert(f.history==expected);++tests;
 }
 {Fake f;HapticCues h(f);h.begin(0);h.request(HapticCue::Left,0);for(uint32_t t=10;t<=290;t+=10)h.poll(t);assert(f.left);h.poll(300);assert(!f.left);assert(h.state()==HapticState::Idle);++tests;}
 {Fake f;HapticCues h(f);h.begin(0);h.request(HapticCue::Arrived,0);for(uint32_t t=10;t<=240;t+=10)h.poll(t);assert(!f.left&&!f.right);for(uint32_t t=250;t<=330;t+=10){h.poll(t);assert(!f.left&&!f.right);}h.poll(340);assert(f.right);++tests;}
 // STOP at every millisecond of the complete pattern must silence and cancel it.
 {for(uint32_t stop=0;stop<=960;++stop){Fake f;HapticCues h(f);h.begin(0);h.request(HapticCue::Arrived,0);for(uint32_t t=0;t<=stop;++t)h.poll(t);h.stop();assert(!f.left&&!f.right);size_t count=f.history.size();for(uint32_t t=stop;t<=1200;++t)h.poll(t);assert(f.history.size()==count);}++tests;}
 {Fake f;HapticCues h(f);h.begin(0);h.request(HapticCue::Left,0);assert(!h.request(HapticCue::Right,20));for(uint32_t t=30;t<=500;t+=10)h.poll(t);assert((f.history==std::vector<HapticSide>{HapticSide::Left}));++tests;}
 for(uint32_t offset:{0u,100u}){Fake f;HapticCues h(f);h.begin(0);h.request(HapticCue::Left,0);for(uint32_t t=0;t<=offset;t+=10)h.poll(t);h.poll(offset+51);assert(h.fault()==HapticFault::LatePoll);assert(!f.left&&!f.right);assert(!h.request(HapticCue::Right,offset+52));h.stop();assert(h.state()==HapticState::Fault);++tests;}
 {Fake f;HapticCues h(f);h.begin(0);h.request(HapticCue::Left,0);h.poll(50);h.poll(100);assert(f.left);++tests;}
 {Fake f;HapticCues h(f);h.begin(0);assert(!h.request(static_cast<HapticCue>(99),0));assert(h.fault()==HapticFault::InvalidCue);assert(!f.left&&!f.right);++tests;}
 {Fake f;HapticCues h(f);h.begin(0);f.fail=true;h.request(HapticCue::Right,0);for(uint32_t t=10;t<=100;t+=10)h.poll(t);assert(h.fault()==HapticFault::Output);assert(!f.left&&!f.right);++tests;}
 {Fake f;HapticCues h(f);h.begin(0);h.request(HapticCue::Left,0);h.poll(51);h.begin(60);assert(h.fault()==HapticFault::None);assert(h.request(HapticCue::Right,60));++tests;}
 {Fake f;HapticCues h(f);const uint32_t base=UINT32_MAX-80;h.begin(base);h.request(HapticCue::Left,base);for(uint32_t t=0;t<=400;t+=10)h.poll(base+t);assert(f.history.size()==1);assert(h.state()==HapticState::Idle);++tests;}
 {Fake f;HapticCues h(f);h.begin(0);h.request(HapticCue::Left,0);for(uint32_t t=0;t<=100;t+=10)h.poll(t);h.stop();assert(h.request(HapticCue::Right,100));for(uint32_t t=110;t<200;t+=10){h.poll(t);assert(!f.left&&!f.right);}h.poll(200);assert(f.right);++tests;}
 for(auto cue:{HapticCue::ReadAccepted,HapticCue::ReadFailed}){Fake f;HapticCues h(f);h.begin(0);h.request(cue,0);const uint32_t width=cue==HapticCue::ReadAccepted?50:80;for(uint32_t t=0;t<100+width;++t)h.poll(t);assert(f.left||f.right);h.poll(100+width);assert(!f.left&&!f.right);h.stop();for(uint32_t t=100+width;t<800;++t)h.poll(t);assert(f.history.size()==1);++tests;}
 std::cout<<"PASS "<<tests<<" haptic scenarios; STOP swept across961 times; host-only, no physical timing or perception proof\n";
}
