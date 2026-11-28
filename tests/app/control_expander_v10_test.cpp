#include "../../firmware/esp32/RehberV10/ControlExpander.h"
#include <array>
#include <cassert>
#include <iostream>
#include <vector>
using namespace rehber_v10;
struct Fake : ExpanderIo {
  std::array<uint8_t,8> regs{};
  bool reset = true, hazardousStartup = false;
  int calls = 0, failAt = -1, corruptAt = -1;
  bool startup = true;
  std::vector<int> writes;
  Fake() { resetAsserted(true); }
  void resetAsserted(bool asserted) override {
    reset = asserted;
    if (asserted) regs = {0,0,0xff,0xff,0,0,0xff,0xff};
  }
  bool writeRegister(uint8_t addr, uint8_t reg, uint8_t value) override {
    assert(addr == 0x74 && reg >= 2 && reg < 8 && !reset);
    ++calls;
    regs[reg] = value;  // A timed-out write may already have taken effect.
    writes.push_back(reg);
    const uint16_t enabled = uint16_t(~(uint16_t(regs[6]) | uint16_t(regs[7]) << 8));
    const uint16_t high = uint16_t(regs[2]) | uint16_t(regs[3]) << 8;
    if (startup && (enabled & high & uint16_t(~ControlExpander::safeLatch))) hazardousStartup = true;
    return calls != failAt;
  }
  bool readRegister(uint8_t addr, uint8_t reg, uint8_t &value) override {
    assert(addr == 0x74 && reg < 8 && !reset);
    ++calls;
    if (calls == failAt) return false;
    value = uint8_t(regs[reg] ^ (calls == corruptAt ? 1 : 0));
    return true;
  }
};
int cases = 0;
void start(ControlExpander &d, uint32_t now = 0) {
  d.begin(now); d.poll(now+1); assert(!d.ready());
  d.poll(now+2); assert(!d.ready()); d.poll(now+3); assert(!d.ready()); d.poll(now+4);
}
void faulted(ControlExpander &d, Fake &f, ExpanderFault why) {
  assert(d.state() == ExpanderState::Fault && d.fault() == why && f.reset);
  assert(f.regs[6] == 0xff && f.regs[7] == 0xff);
  int calls = f.calls; d.poll(1000); assert(f.calls == calls);
  assert(!d.setOutput(0,true)); assert(f.calls == calls);
  assert(!f.hazardousStartup); ++cases;
}
int main() {
  {
    Fake f; ControlExpander d(f); assert(!d.setOutput(0,true));
    uint16_t sentinel=0xbeef; assert(!d.readInputs(sentinel) && sentinel==0xbeef);
    start(d); assert(d.ready() && f.regs[2]==8 && f.regs[3]==0);
    assert(f.regs[6]==0 && f.regs[7]==0xf4 && !f.hazardousStartup);
    assert((f.writes==std::vector<int>{2,3,4,5,6,7}));
    f.startup=false;
    for (uint8_t b : {0,1,2,3,4,5,6,7,8,9,11}) {
      assert(d.setOutput(b,true)); assert((uint16_t(f.regs[2]) | uint16_t(f.regs[3])<<8) & (1u<<b));
      assert(d.setOutput(b,false)); ++cases;
    }
    f.regs[0]=f.regs[1]=0xff;
    assert(d.readInputs(sentinel) && sentinel==0xf400);
    d.stop(); assert(f.reset && d.state()==ExpanderState::Off); ++cases;
  }
  // Every one of the fourteen startup transactions can fail, including a
  // write applied by the slave before the host notices the error.
  for (int n=1;n<=14;++n) {
    Fake f; f.failAt=n; ControlExpander d(f); start(d);
    faulted(d,f,ExpanderFault::Bus);
    f.failAt=-1; start(d,1100); assert(d.ready()); ++cases;
  }
  for (int n : {1,2,4,6,8,10,12,14}) {
    Fake f; f.corruptAt=n; ControlExpander d(f); start(d);
    faulted(d,f,ExpanderFault::RegisterMismatch);
  }
  // Runtime reset or unexpected changes to either output, polarity, direction.
  for (int r=2;r<8;++r) {
    Fake f; ControlExpander d(f); start(d); f.regs[r]^=1; d.poll(54);
    faulted(d,f,ExpanderFault::RegisterMismatch);
  }
  for (int n=1;n<=8;++n) {
    Fake f; ControlExpander d(f); start(d); f.startup=false;
    f.failAt=f.calls+n; assert(!d.setOutput(9,true));
    faulted(d,f,ExpanderFault::Bus);
  }
  for (int n=1;n<=8;++n) {
    Fake f; ControlExpander d(f); start(d); f.failAt=f.calls+n;
    uint16_t v=0xbeef; assert(!d.readInputs(v) && v==0xbeef);
    faulted(d,f,ExpanderFault::Bus);
  }
  for (uint8_t b : {10,12,13,14,15,16,255}) {
    Fake f; ControlExpander d(f); start(d); assert(!d.setOutput(b,true));
    faulted(d,f,ExpanderFault::InvalidOutput);
  }
  {
    Fake f; ControlExpander d(f); start(d,0xfffffffd); assert(d.ready());
    f.regs[6]=0xff; d.poll(51); faulted(d,f,ExpanderFault::RegisterMismatch);
  }
  {
    Fake f; ControlExpander d(f); start(d); f.startup=false;
    assert(d.setOutput(0,true)); assert(d.setOutput(7,true));
    f.startup=true; start(d,100); assert(d.ready() && f.regs[2]==8 && !f.hazardousStartup); ++cases;
  }
  std::cout << cases << " scenarios PASS: default bias, startup ordering, partial writes, readback, runtime loss, invalid bits, reset and wrap\n";
}
