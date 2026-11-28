#include "IdlePower.h"

#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <deque>
#include <limits>
#include <vector>

using rehber_v11::IdlePower;
using rehber_v11::IdlePowerIo;

namespace {

enum class EventKind { Clock, CpuRead, ApbRead, Wake, Audit, Wait };
struct Event {
  EventKind kind;
  uint32_t value;
  uint32_t cpu;
};

struct FakeIo final : IdlePowerIo {
  uint32_t now = 0;
  uint64_t elapsed = 0;
  uint32_t cpu = 240;
  uint32_t apb = 80000000;
  bool wake = false;
  uint64_t wakeAt = std::numeric_limits<uint64_t>::max();
  bool acceptLow = true;
  bool applyRejectedLow = false;
  uint32_t lowCpu = 80;
  uint32_t lowApb = 80000000;
  bool acceptHigh = true;
  bool applyRejectedHigh = false;
  uint32_t highCpu = 240;
  uint32_t highApb = 80000000;
  std::deque<bool> auditResults;
  mutable std::vector<Event> events;

  uint32_t nowMs() const override { return now; }
  void advance(uint32_t ms) {
    now += ms;
    elapsed += ms;
  }
  bool clock(uint32_t mhz) override {
    events.push_back({EventKind::Clock, mhz, cpu});
    assert(mhz == 80 || mhz == 240);
    const bool low = mhz == 80;
    const bool accepted = low ? acceptLow : acceptHigh;
    if (accepted || (low ? applyRejectedLow : applyRejectedHigh)) {
      cpu = low ? lowCpu : highCpu;
      apb = low ? lowApb : highApb;
    }
    return accepted;
  }
  uint32_t cpuMhz() const override {
    events.push_back({EventKind::CpuRead, cpu, cpu});
    return cpu;
  }
  uint32_t apbHz() const override {
    events.push_back({EventKind::ApbRead, apb, cpu});
    return apb;
  }
  bool wakeRequested() override {
    const bool result = wake || elapsed >= wakeAt;
    events.push_back({EventKind::Wake, result ? 1U : 0U, cpu});
    return result;
  }
  bool auditOff() override {
    bool result = true;
    if (!auditResults.empty()) {
      result = auditResults.front();
      auditResults.pop_front();
    }
    events.push_back({EventKind::Audit, result ? 1U : 0U, cpu});
    return result;
  }
  void waitMs(uint32_t ms) override {
    // Runtime tasks must never be left at the reduced CPU frequency by poll().
    assert(cpu == 80);
    assert(apb == 80000000);
    assert(ms > 0 && ms <= 10);
    events.push_back({EventKind::Wait, ms, cpu});
    advance(ms);
  }

  size_t count(EventKind kind) const {
    return static_cast<size_t>(std::count_if(
        events.begin(), events.end(),
        [kind](const Event &event) { return event.kind == kind; }));
  }
  size_t clocks(uint32_t mhz) const {
    return static_cast<size_t>(std::count_if(
        events.begin(), events.end(), [mhz](const Event &event) {
          return event.kind == EventKind::Clock && event.value == mhz;
        }));
  }
  uint64_t waited() const {
    uint64_t total = 0;
    for (const auto &event : events)
      if (event.kind == EventKind::Wait) total += event.value;
    return total;
  }
  void assertNoWork() const {
    assert(count(EventKind::Clock) == 0);
    assert(count(EventKind::Audit) == 0);
    assert(count(EventKind::Wait) == 0);
  }
  void assertRestoredAndVerified() const {
    assert(cpu == 240 && apb == 80000000);
    size_t lastHigh = events.size();
    for (size_t i = 0; i < events.size(); ++i)
      if (events[i].kind == EventKind::Clock && events[i].value == 240)
        lastHigh = i;
    assert(lastHigh < events.size());
    bool cpuChecked = false, apbChecked = false;
    for (size_t i = lastHigh + 1; i < events.size(); ++i) {
      cpuChecked |= events[i].kind == EventKind::CpuRead &&
                    events[i].value == 240;
      apbChecked |= events[i].kind == EventKind::ApbRead &&
                    events[i].value == 80000000;
    }
    assert(cpuChecked && apbChecked);
  }
};

struct Fixture {
  FakeIo io;
  IdlePower power{io};
  void begin() {
    assert(power.begin());
    assert(power.healthy());
    assert(power.enabled());
    assert(power.entries() == 0);
    assert(power.reducedMs() == 0);
    assert(io.cpu == 240 && io.apb == 80000000);
    io.events.clear();
  }
  void arm() {
    assert(!power.poll(true));
    io.advance(1000);
  }
  void assertLatchedFault() {
    assert(!power.healthy());
    io.events.clear();
    assert(!power.begin());  // Reinitialization cannot bypass a latched fault.
    for (int i = 0; i != 4; ++i) {
      io.advance(2000);
      assert(!power.poll(true));
      assert(!power.poll(false));
    }
    io.assertNoWork();
  }
};

void startupAndInactive() {
  Fixture f;
  f.io.cpu = 80;
  f.begin();
  for (uint32_t gap : {0U, 999U, 1000U, 50000U}) {
    f.io.advance(gap);
    assert(!f.power.poll(false));
  }
  f.io.assertNoWork();
  assert(f.power.entries() == 0 && f.power.reducedMs() == 0);
}

void continuousDwellAndFullBudget() {
  Fixture f;
  f.begin();
  assert(!f.power.poll(true));  // Starting at millis() == 0 is valid.
  f.io.advance(999);
  assert(!f.power.poll(true));
  f.io.assertNoWork();
  f.io.advance(1);
  assert(f.power.poll(true));
  assert(f.power.healthy() && f.power.enabled());
  assert(f.power.entries() == 1);
  assert(f.power.reducedMs() == 1000);
  assert(f.io.waited() == 1000);
  assert(f.io.clocks(80) == 1);
  assert(f.io.count(EventKind::Audit) >= 2);
  f.io.assertRestoredAndVerified();
  // The off-state audit is never run while the CPU is reduced.
  for (const auto &event : f.io.events)
    if (event.kind == EventKind::Audit) assert(event.cpu == 240);
}

void interruptedDwell() {
  Fixture f;
  f.begin();
  assert(!f.power.poll(true));
  f.io.advance(999);
  assert(!f.power.poll(false));
  f.io.advance(4000);
  assert(!f.power.poll(true));
  f.io.advance(999);
  assert(!f.power.poll(true));
  f.io.assertNoWork();
  f.io.advance(1);
  assert(f.power.poll(true));
  assert(f.power.entries() == 1);
  f.io.assertRestoredAndVerified();
}

void pendingWakePreventsEntryAndRestartsDwell() {
  Fixture f;
  f.begin();
  f.arm();
  f.io.wake = true;  // READ, STOP, or a USB request uses the same gate.
  assert(!f.power.poll(true));
  f.io.assertNoWork();
  f.io.wake = false;
  assert(!f.power.poll(true));
  f.io.advance(999);
  assert(!f.power.poll(true));
  f.io.assertNoWork();
  f.io.advance(1);
  assert(f.power.poll(true));
  f.io.assertRestoredAndVerified();
}

void wakeLatencyAndAccounting() {
  for (uint32_t after : {1U, 10U, 11U, 999U}) {
    Fixture f;
    f.begin();
    f.arm();
    f.io.wakeAt = f.io.elapsed + after;
    const uint64_t start = f.io.elapsed;
    assert(f.power.poll(true));
    const uint64_t actual = f.io.elapsed - start;
    assert(actual >= after && actual - after < 10);
    assert(actual <= 1000);
    assert(f.io.waited() == actual);
    assert(f.power.reducedMs() == actual);
    assert(f.power.entries() == 1);
    f.io.assertRestoredAndVerified();
    f.io.events.clear();
    assert(!f.power.poll(true));
    f.io.assertNoWork();
  }
}

void rollover() {
  Fixture f;
  f.begin();
  f.io.now = std::numeric_limits<uint32_t>::max() - 500;
  assert(!f.power.poll(true));
  f.io.advance(999);
  assert(!f.power.poll(true));
  f.io.advance(1);
  assert(f.power.poll(true));
  assert(f.power.reducedMs() == 1000);
  f.io.assertRestoredAndVerified();

  // Also cross the counter rollover while inside the reduced-frequency wait.
  Fixture second;
  second.begin();
  second.io.now = std::numeric_limits<uint32_t>::max() - 1500;
  second.arm();
  assert(second.power.poll(true));
  assert(second.power.reducedMs() == 1000);
  second.io.assertRestoredAndVerified();
}

void entryAuditFailure() {
  Fixture f;
  f.begin();
  f.arm();
  f.io.auditResults = {false};
  assert(!f.power.poll(true));
  assert(f.io.count(EventKind::Audit) == 1);
  assert(f.io.count(EventKind::Clock) == 0);
  assert(f.io.count(EventKind::Wait) == 0);
  assert(f.power.healthy() && f.power.enabled());
  assert(f.power.entries() == 0);
  f.io.events.clear();
  assert(!f.power.poll(true));
  f.io.advance(999);
  assert(!f.power.poll(true));
  f.io.assertNoWork();
  f.io.advance(1);
  assert(f.power.poll(true));
  f.io.assertRestoredAndVerified();
}

void exitAuditFailure() {
  Fixture f;
  f.begin();
  f.arm();
  f.io.auditResults = {true, false};
  assert(f.power.poll(true));
  assert(f.power.healthy() && f.power.enabled());
  assert(f.power.entries() == 1 && f.power.reducedMs() == 1000);
  f.io.assertRestoredAndVerified();
  f.io.events.clear();
  assert(!f.power.poll(true));
  f.io.advance(999);
  assert(!f.power.poll(true));
  f.io.assertNoWork();
}

void lowFrequencyFailureDisablesOptimization() {
  for (int mode = 0; mode != 4; ++mode) {
    Fixture f;
    f.begin();
    f.arm();
    if (mode == 0) f.io.acceptLow = false;
    if (mode == 1) {
      f.io.acceptLow = false;
      f.io.applyRejectedLow = true;
    }
    if (mode == 2) f.io.lowCpu = 160;
    if (mode == 3) f.io.lowApb = 40000000;
    // A driver failure can still have partially applied the frequency change.
    // Unverified transitions are not counted, but restoration is still due.
    assert(!f.power.poll(true));
    assert(f.power.entries() == 0 && f.power.reducedMs() == 0);
    assert(!f.power.enabled());
    assert(f.power.healthy());
    assert(f.io.count(EventKind::Wait) == 0);
    f.io.assertRestoredAndVerified();
    f.io.events.clear();
    for (int retry = 0; retry != 3; ++retry) {
      f.io.advance(2000);
      assert(!f.power.poll(true));
    }
    f.io.assertNoWork();
  }
}

void restorationFaultsLatch() {
  for (int mode = 0; mode != 4; ++mode) {
    Fixture f;
    f.begin();
    f.arm();
    if (mode == 0) f.io.acceptHigh = false;
    if (mode == 1) {
      f.io.acceptHigh = false;
      f.io.applyRejectedHigh = true;
    }
    if (mode == 2) f.io.highCpu = 160;
    if (mode == 3) f.io.highApb = 40000000;
    assert(f.power.poll(true));
    assert(f.power.entries() == 1 && f.power.reducedMs() == 1000);
    assert(f.io.clocks(240) >= 1);
    f.assertLatchedFault();
  }
}

void failedLowAndFailedRestoreLatch() {
  Fixture f;
  f.begin();
  f.arm();
  f.io.acceptLow = false;
  f.io.applyRejectedLow = true;
  f.io.acceptHigh = false;
  assert(!f.power.poll(true));
  assert(f.io.count(EventKind::Wait) == 0);
  assert(f.io.clocks(240) >= 1);
  f.assertLatchedFault();
}

void startupReadbackFailures() {
  for (int mode = 0; mode != 3; ++mode) {
    Fixture f;
    f.io.cpu = 80;
    if (mode == 0) f.io.acceptHigh = false;
    if (mode == 1) f.io.highCpu = 160;
    if (mode == 2) f.io.highApb = 40000000;
    assert(!f.power.begin());
    assert(f.power.entries() == 0 && f.power.reducedMs() == 0);
    f.assertLatchedFault();
  }
}

void accountingAcrossEntries() {
  Fixture f;
  f.begin();
  uint64_t total = 0;
  for (uint32_t after : {23U, 91U, 250U}) {
    // An active pass always starts a new idle qualification interval.
    assert(!f.power.poll(false));
    f.io.wakeAt = std::numeric_limits<uint64_t>::max();
    f.arm();
    f.io.wakeAt = f.io.elapsed + after;
    const uint64_t start = f.io.elapsed;
    assert(f.power.poll(true));
    total += f.io.elapsed - start;
    assert(f.power.reducedMs() == total);
    f.io.assertRestoredAndVerified();
  }
  assert(f.power.entries() == 3);
  assert(f.power.reducedMs() == 380);
}

}  // namespace

int main() {
  startupAndInactive();
  continuousDwellAndFullBudget();
  interruptedDwell();
  pendingWakePreventsEntryAndRestartsDwell();
  wakeLatencyAndAccounting();
  rollover();
  entryAuditFailure();
  exitAuditFailure();
  lowFrequencyFailureDisablesOptimization();
  restorationFaultsLatch();
  failedLowAndFailedRestoreLatch();
  startupReadbackFailures();
  accountingAcrossEntries();
  std::puts("IdlePower policy: 13 scenario groups passed");
}
