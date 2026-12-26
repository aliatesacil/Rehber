// Rev A power rules: who may run beside the radio, what a weak cell still allows, SOS, and the
// OV3660 power order. Every order of requests and releases is walked, not only the listed cases.
#include "../../firmware/system/RevAPower.h"
#include <cassert>
#include <cstdio>
#include <vector>
using namespace rehber::system::reva;
static unsigned checks = 0, cases = 0;
#define CHECK(v) do { ++checks; if (!(v)) { std::fprintf(stderr, "line %d: %s\n", __LINE__, #v); assert(v); } } while (0)

static int beside(const PowerGate &g) { return g.active(Load::Camera) + g.active(Load::Speech) + g.active(Load::Haptic); }
static void invariants(const PowerGate &g) {
  if (g.active(Load::Radio)) CHECK(beside(g) <= 1);                       // the voltage budget assumes this
  CHECK(!(g.active(Load::Camera) && g.active(Load::Haptic)));             // vibration blurs the picture
}
static PowerGate at(uint16_t mv) { PowerGate g; CHECK(g.restingCell(mv, 0)); return g; }

// Depth-first over all request/release/SOS orders.
static void walk(PowerGate g, int depth, uint16_t mv) {
  invariants(g);
  if (mv < kReadMv && !g.sos()) CHECK(!g.active(Load::Radio) && !g.active(Load::Camera));
  if (!depth) return;
  for (uint8_t i = 0; i < 4; i++) {
    PowerGate a = g; a.request(Load(i), 1000); walk(a, depth - 1, mv);
    PowerGate b = g; b.release(Load(i)); walk(b, depth - 1, mv);
  }
  PowerGate s = g; s.startSos(); CHECK(s.active(Load::Radio) && beside(s) == 0); walk(s, depth - 1, mv);
  if (g.sos()) { g.endSos(); walk(g, depth - 1, mv); }
}

struct Pins final : CameraPins {
  struct Event { char what; bool on; uint32_t at; };
  std::vector<Event> log; uint32_t now = 0;
  bool power = false, pwdn = false, clock = false, driven = false;
  void setPower(bool on) override {
    if (!on) CHECK(!clock && !driven);                                    // never feed an unpowered sensor through its pins
    power = on; log.push_back({'P', on, now});
  }
  void setPowerDown(bool on) override { CHECK(power || !on); pwdn = on; log.push_back({'D', on, now}); }
  void setClock(bool on) override { CHECK(power || !on); clock = on; if (on) driven = true; log.push_back({'C', on, now}); }
  void releaseSignals() override { CHECK(!clock); driven = false; pwdn = false; log.push_back({'R', true, now}); }
  uint32_t when(char what, bool on) const { for (auto i = log.rbegin(); i != log.rend(); ++i) if (i->what == what && i->on == on) return i->at; assert(false); return 0; }
};

int main() {
  { ++cases;                                                              // healthy cell, radio on: one load at a time
    PowerGate g = at(3900);
    CHECK(g.request(Load::Radio, 1) == Answer::Grant && g.request(Load::Camera, 1) == Answer::Grant);
    CHECK(g.request(Load::Speech, 1) == Answer::Busy && g.request(Load::Haptic, 1) == Answer::Busy);
    g.release(Load::Camera);
    CHECK(g.request(Load::Speech, 1) == Answer::Grant && g.request(Load::Camera, 1) == Answer::Busy);
    CHECK(g.request(Load::Speech, 1) == Answer::Grant); }                 // asking again is harmless
  { ++cases;                                                              // the radio waits for a second load to stop
    PowerGate g = at(3900);
    CHECK(g.request(Load::Speech, 1) == Answer::Grant && g.request(Load::Haptic, 1) == Answer::Grant);
    CHECK(g.request(Load::Radio, 1) == Answer::Busy);
    g.release(Load::Haptic); CHECK(g.request(Load::Radio, 1) == Answer::Grant); }
  { ++cases;                                                              // the cut-off itself
    PowerGate low = at(kReadMv - 1), ok = at(kReadMv);
    CHECK(low.request(Load::Radio, 1) == Answer::BatteryLow && low.request(Load::Camera, 1) == Answer::BatteryLow);
    CHECK(ok.request(Load::Radio, 1) == Answer::Grant && ok.request(Load::Camera, 1) == Answer::Grant); }
  { ++cases;                                                              // a weak cell is never silent: it says so, radio off
    PowerGate g = at(kReadMv - 1);
    CHECK(g.request(Load::Speech, 1) == Answer::Grant && g.request(Load::Haptic, 1) == Answer::Busy);
    g.release(Load::Speech); CHECK(g.request(Load::Haptic, 1) == Answer::Grant);
    PowerGate empty = at(kLocalMv - 1);
    CHECK(empty.request(Load::Speech, 1) == Answer::BatteryLow && empty.request(Load::Haptic, 1) == Answer::BatteryLow); }
  { ++cases;                                                              // no reading, or an old one, is not a good one
    PowerGate g;
    CHECK(g.request(Load::Radio, 1) == Answer::BatteryUnknown && g.request(Load::Camera, 1) == Answer::BatteryUnknown);
    CHECK(g.request(Load::Speech, 1) == Answer::Grant); g.release(Load::Speech);
    CHECK(g.restingCell(4000, 100) && g.request(Load::Radio, 100 + kReadingValidMs) == Answer::Grant); g.release(Load::Radio);
    CHECK(g.request(Load::Radio, 101 + kReadingValidMs) == Answer::BatteryUnknown);
    PowerGate w; CHECK(w.restingCell(4000, 0xFFFFFF00u) && w.request(Load::Radio, 0x10u) == Answer::Grant); }   // clock wrap
  { ++cases;                                                              // a reading under load, or nonsense, is refused
    PowerGate g = at(3900); CHECK(g.request(Load::Radio, 1) == Answer::Grant);
    CHECK(!g.restingCell(3500, 2) && g.request(Load::Camera, 2) == Answer::Grant);
    PowerGate n; for (uint16_t mv : {uint16_t(0), uint16_t(2499), uint16_t(4301), uint16_t(65535)}) CHECK(!n.restingCell(mv, 1));
    CHECK(n.request(Load::Radio, 1) == Answer::BatteryUnknown);
    PowerGate broken = at(3900); CHECK(!broken.restingCell(0, 5));        // a failed measurement also drops the old value
    CHECK(broken.request(Load::Radio, 5) == Answer::BatteryUnknown); }
  { ++cases;                                                              // SOS goes out on any cell and stops the rest first
    for (uint16_t mv : {uint16_t(0), uint16_t(3000), uint16_t(kLocalMv), uint16_t(3900)}) {
      PowerGate g; if (mv) CHECK(g.restingCell(mv, 0));
      g.request(Load::Speech, 1);
      const bool spoke = g.active(Load::Speech);
      const SosStart s = g.startSos();
      CHECK(g.active(Load::Radio) && beside(g) == 0 && s.stopSpeech == spoke && !s.stopCamera);
      CHECK(s.mayReset == (mv < kSosMv));                                 // the caller stores the SOS before sending
      if (mv && mv < kLocalMv) CHECK(g.request(Load::Speech, 2) == Answer::BatteryLow);
      else if (mv < kReadMv) CHECK(g.request(Load::Speech, 2) == Answer::Busy);          // it may speak once the radio is off
      g.endSos(); CHECK(!g.active(Load::Radio) && !g.sos()); } }
  { ++cases;                                                              // the reset warning: exact limit, and no trust in a failed reading
    PowerGate a = at(kSosMv), b = at(kSosMv - 1), c = at(3900);
    CHECK(!a.startSos().mayReset && b.startSos().mayReset);
    CHECK(!c.restingCell(65535, 1) && c.startSos().mayReset); }
  { ++cases;                                                              // ending an SOS never stops a radio it did not start
    PowerGate g = at(3900); CHECK(g.request(Load::Radio, 1) == Answer::Grant); g.startSos(); g.endSos();
    CHECK(g.active(Load::Radio)); g.startSos(); g.release(Load::Radio); CHECK(g.active(Load::Radio)); }   // nor can others stop its radio
  for (uint16_t mv : {uint16_t(kLocalMv - 1), uint16_t(kReadMv - 1), uint16_t(3900)}) { ++cases; walk(at(mv), 5, mv); }

  { ++cases;                                                              // power order and every minimum wait, 1 ms steps
    Pins p; CameraSequence s(p); s.begin(0);
    for (p.now = 0; p.now < 600 && !s.ready(); p.now++) s.poll(p.now);
    CHECK(s.ready());
    const uint32_t on = p.when('P', true);
    CHECK(kCamOffMs >= 220 && on >= kCamOffMs);                                              // after a reset the capacitor may still be charged
    CHECK(p.when('D', true) - on >= 2 && p.when('D', false) - on >= 15 && p.when('C', true) >= p.when('D', false));
    CHECK(p.now - 1 - p.when('C', true) >= 110);
    s.stop(p.now); CHECK(!p.power && !p.clock && !p.driven && !s.ready());
    const uint32_t off = p.now; s.begin(p.now);
    for (; p.now < off + 600 && !s.ready(); p.now++) s.poll(p.now);
    CHECK(s.ready() && p.when('P', true) - off >= kCamOffMs); }
  { ++cases;                                                              // slow and irregular polling never shortens a wait
    for (uint32_t step : {1u, 3u, 7u, 40u, 95u, 333u}) for (uint32_t start : {0u, 0xFFFFFFA0u}) {
      Pins p; CameraSequence s(p); p.now = start; s.begin(p.now);
      for (int i = 0; i < 2000 && !s.ready(); i++, p.now += step) s.poll(p.now);
      CHECK(s.ready());
      const uint32_t on = p.when('P', true);
      CHECK(on - start >= kCamOffMs && p.when('D', true) - on >= 2 && p.when('D', false) - on >= 15);
      CHECK(p.when('D', false) - p.when('D', true) >= 1 && p.now - step - p.when('C', true) >= 110); } }
  { ++cases;                                                              // stopping in the middle of any step is clean
    for (uint32_t cut = 0; cut < 300; cut++) {
      Pins p; CameraSequence s(p); s.begin(0);
      for (p.now = 0; p.now < cut; p.now++) s.poll(p.now);
      s.stop(p.now); CHECK(!p.power && !p.clock && !p.driven);
      for (; p.now < cut + 400; p.now++) s.poll(p.now);
      CHECK(!p.power && !s.ready()); } }                                  // and it does not start again by itself
  std::printf("PASS rev_a_power: %u cases, %u checks\n", cases, checks);
}
