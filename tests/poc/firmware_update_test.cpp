// Wireless update of the module watch (firmware/poc/FirmwareUpdate.h with PocRuntime.h), on the host: only a signed,
// newer package for this board is written, nothing is switched over before the whole image has the signed hash, the
// new program has to prove itself, and an alarm, an SOS or a lifted watch always comes before the update.
#include "../../firmware/poc/FirmwareUpdate.h"
#include "../../firmware/poc/PocRuntime.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
using namespace rehber;
using namespace rehber::poc;
namespace up = rehber::poc::update;
static unsigned checks = 0, cases = 0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);abort();}}while(0)

// The chip's side: flash slot, hash and signature check (the hash here is a simple sum; the board uses mbedTLS).
struct Port : up::UpdatePort {
  std::vector<uint8_t> slot;
  uint32_t sum = 0, begun = 0, activated = 0, aborted = 0, verified = 0;
  bool beginOk = true, writeOk = true, activateOk = true;
  bool verify(const uint8_t* m, size_t n, const uint8_t* sig, size_t sn) override {
    ++verified;
    uint8_t x = 0; for (size_t i = 0; i < n; ++i) x = uint8_t(x * 31 + m[i]);
    return sn == 8 && sig[0] == x;
  }
  bool begin(uint32_t) override { ++begun; slot.clear(); sum = 7; return beginOk; }
  bool write(const uint8_t* p, size_t n) override {
    for (size_t i = 0; i < n; ++i) sum = sum * 33 + p[i];
    slot.insert(slot.end(), p, p + n); return writeOk;
  }
  void digest(uint8_t out[32]) override { std::memset(out, 0, 32); std::memcpy(out, &sum, 4); }
  bool activate() override { ++activated; return activateOk; }
  void abort() override { ++aborted; }
};
static std::vector<uint8_t> package(uint32_t build, uint32_t size, uint8_t board = up::kBoardModule) {
  std::vector<uint8_t> v(up::kHeaderBytes + size);
  for (uint32_t i = 0; i < size; ++i) v[up::kHeaderBytes + i] = uint8_t(i * 7 + 1);
  std::memcpy(v.data(), "RHFW", 4); v[4] = 1; v[5] = board;
  for (int i = 0; i < 4; ++i) { v[8 + i] = uint8_t(build >> (8 * i)); v[12 + i] = uint8_t(size >> (8 * i)); }
  uint32_t sum = 7; for (uint32_t i = 0; i < size; ++i) sum = sum * 33 + v[up::kHeaderBytes + i];
  std::memcpy(v.data() + 16, &sum, 4);
  return v;
}
static void sign(std::vector<uint8_t>& v) {
  uint8_t x = 0; for (size_t i = 0; i < up::kSignedBytes; ++i) x = uint8_t(x * 31 + v[i]);
  v[48] = 8; v[56] = x;
}
static up::UpdateResult run(Port& p, const std::vector<uint8_t>& v, size_t chunk = 1000, uint32_t mine = 5, uint32_t slot = 100000) {
  up::UpdateReceiver r(p, up::kBoardModule, mine, slot);
  for (size_t i = 0; i < v.size(); i += chunk) {
    const up::UpdateResult e = r.feed(v.data() + i, std::min(chunk, v.size() - i));
    if (e != up::UpdateResult::Ok) return e;
  }
  return r.finish();
}

struct Io : PocIo {
  std::vector<Prompt> prompts; std::vector<agent::SosKind> sos;
  unsigned updates = 0, cancels = 0, restarts = 0;
  void motor(uint16_t) override {}
  void requestPreview() override {}
  void requestCapture(const system::CapturePlan&, UploadTarget) override {}
  void cancelRead() override { ++cancels; }
  void playAnswer(bool) override {}
  void stopAudio() override {}
  void prompt(Prompt p) override { prompts.push_back(p); }
  void earcon(const system::EarconSpec&) override {}
  void setVolume(system::VolumeLevel) override {}
  void drumTo(float) override {}
  void drumStop() override {}
  void bleEvent(const uint8_t*) override {}
  bool startListening() override { return true; }
  void stopListening(bool) override {}
  void sendAgentText(const char*) override {}
  void sendSos(agent::SosKind k) override { sos.push_back(k); }
  void savePrefs(const PocPrefs&) override {}
  bool startUpdate() override { ++updates; return true; }
  void restart() override { ++restarts; }
};
struct Watch {
  Io io; PocRuntime rt{io}; PocSensors s; uint32_t t = 1000, from = 0;
  explicit Watch(PocConfig c = {}) {
    c.micPresent = true; c.provisioned = true; c.wifiCount = 1;
    s.wifiReady = s.sosIds = true; s.docked = true; s.cellMv = 4100; s.clockValid = true; s.localMin = 1000 * 1440 + 600;
    s.keysDirect = true; s.azMg = 1000; from = s.localMin;
    rt.begin(t, c); run(6000);
  }
  void run(uint32_t ms) {
    for (const uint32_t end = t + ms; int32_t(end - t) > 0; t += 10) { s.keyFresh = s.imuFresh = true; s.localMin = from + t / 60000; rt.step(t, s); }
  }
  void reply(const char* actions) {
    s.keys.read = true; run(1500); s.keys.read = false; run(100);
    CHECK(rt.readState() == ReadState::AgentWait);
    rt.onAgentReply(ReadResult::Ok, actions, false, t); run(1500);
  }
};

int main() {
  {++cases;  // a good package, in any chunk size
   for (size_t chunk : {size_t(1), size_t(127), size_t(128), size_t(129), size_t(4096)}) {
     auto v = package(6, 5000); sign(v); Port p; CHECK(run(p, v, chunk) == up::UpdateResult::Ok);
     CHECK(p.activated == 1 && p.slot.size() == 5000 && p.verified == 1 && p.aborted == 0);
     CHECK(std::memcmp(p.slot.data(), v.data() + up::kHeaderBytes, 5000) == 0);
   }}
  {++cases;  // refused before a single byte reaches the flash
   auto good = package(6, 5000); sign(good);
   auto v = good; v[56] ^= 1; Port a; CHECK(run(a, v) == up::UpdateResult::Signature && !a.begun);
   v = good; v[8] = 9; Port b; CHECK(run(b, v) == up::UpdateResult::Signature && !b.begun);          // build raised after signing
   v = good; v[0] = 'X'; Port c; CHECK(run(c, v) == up::UpdateResult::Format && !c.begun && !c.verified);
   v = good; v[4] = 2; Port d; CHECK(run(d, v) == up::UpdateResult::Format);
   v = good; v[48] = 73; Port e; CHECK(run(e, v) == up::UpdateResult::Format && !e.verified);        // longer than its field
   v = package(6, 5000, 9); sign(v); Port f; CHECK(run(f, v) == up::UpdateResult::Board && !f.begun);
   for (uint32_t old : {5u, 4u, 0u}) { v = package(old, 5000); sign(v); Port g; CHECK(run(g, v) == up::UpdateResult::NotNewer && !g.begun); }
   v = package(6, 5000); sign(v); Port h; CHECK(run(h, v, 1000, 5, 4999) == up::UpdateResult::Size && !h.begun);
   v = package(6, 0); sign(v); Port i; CHECK(run(i, v) == up::UpdateResult::Size && !i.begun);}
  {++cases;  // cut short, changed on the way, too long, flash trouble: the running program stays
   auto good = package(6, 5000); sign(good);
   auto v = good; v.resize(v.size() - 1); Port a; CHECK(run(a, v) == up::UpdateResult::Short && !a.activated && a.aborted == 1);
   v = good; v[3000] ^= 1; Port b; CHECK(run(b, v) == up::UpdateResult::Hash && !b.activated && b.aborted == 1);
   v = good; v.push_back(0); Port c; CHECK(run(c, v) == up::UpdateResult::Size && !c.activated && c.aborted == 1);
   Port d; d.writeOk = false; CHECK(run(d, good) == up::UpdateResult::Flash && !d.activated && d.aborted == 1);
   Port e; e.beginOk = false; CHECK(run(e, good) == up::UpdateResult::Flash && !e.activated);
   Port f; f.activateOk = false; CHECK(run(f, good) == up::UpdateResult::Flash);
   Port g; up::UpdateReceiver r(g, up::kBoardModule, 5, 100000); CHECK(r.feed(good.data(), 60) == up::UpdateResult::Ok);
   CHECK(r.finish() == up::UpdateResult::Short && !g.begun);
   Port h; { up::UpdateReceiver q(h, up::kBoardModule, 5, 100000); q.feed(good.data(), 2000); } CHECK(h.aborted == 1);}
  {++cases;  // the new program: kept when all that worked before works and the server answers; else back
   up::UpdateTrial t; t.begin(true, 0x1F, 0); CHECK(t.running());
   CHECK(t.step(20000, 0x1F, true, true) == up::Verdict::Wait);                                       // too early
   CHECK(t.step(31000, 0x1F, false, true) == up::Verdict::Wait && t.step(32000, 0x0F, true, true) == up::Verdict::Wait);
   CHECK(t.step(33000, 0x3F, true, true) == up::Verdict::Keep && !t.running());
   CHECK(t.step(34000, 0, false, true) == up::Verdict::Wait);
   up::UpdateTrial b; b.begin(true, 0x1F, 0); CHECK(b.step(599000, 0x0F, true, true) == up::Verdict::Wait);
   CHECK(b.step(601000, 0x0F, true, false) == up::Verdict::Wait);                                     // not in the middle of something
   CHECK(b.step(602000, 0x0F, true, true) == up::Verdict::GoBack);
   up::UpdateTrial n; n.begin(false, 0, 0); CHECK(!n.running() && n.step(700000, 0, false, true) == up::Verdict::Wait);}
  {++cases;  // asked for by voice in the station: loads, then restarts
   Watch w; w.reply("update"); CHECK(w.io.updates == 1 && w.rt.readState() == ReadState::Updating);
   w.run(60000); CHECK(!w.io.restarts);
   w.rt.onUpdateResult(true, w.t); w.run(3000); CHECK(w.io.restarts == 1);}
  {++cases;  // both keys go down just as it is loaded: the three seconds end in the call, the restart waits for its end
   Watch w; w.reply("update"); w.rt.onUpdateResult(true, w.t); w.s.keys.read = w.s.keys.stop = true; w.run(3300);
   CHECK(!w.io.restarts && w.io.sos.size() == 1); w.s.keys.read = w.s.keys.stop = false; w.run(5000); CHECK(!w.io.restarts);
   w.rt.onSosResult(agent::SosResult::Sent, w.t); w.run(5000); CHECK(w.io.restarts == 1);}
  {++cases;  // it fails: felt, and everything goes on as before
   Watch w; w.reply("update"); w.rt.onUpdateResult(false, w.t); w.run(3000);
   CHECK(!w.io.restarts && w.rt.readState() == ReadState::Idle); w.reply("update"); CHECK(w.io.updates == 2);}
  {++cases;  // not on the wrist, not with a reminder waiting (a restart would lose it), not right before an alarm
   Watch a; a.s.docked = false; a.run(3000); a.reply("update"); CHECK(!a.io.updates && a.rt.readState() == ReadState::Idle);
   Watch b; b.reply("remind=30"); b.reply("update"); CHECK(!b.io.updates);
   PocConfig c; c.alarms.slot[0].spec = 608 + 1440 * 127; Watch d(c); d.reply("update"); CHECK(!d.io.updates);
   PocConfig e; e.alarms.slot[0].spec = 640 + 1440 * 127; Watch f(e); f.reply("update"); CHECK(f.io.updates == 1);}
  {++cases;  // not while a call for help still tries once a minute
   Watch w; w.s.keys.read = w.s.keys.stop = true; w.run(3300); w.s.keys.read = w.s.keys.stop = false; w.run(100);
   for (int i = 0; i < 1300 && !w.rt.sosLate(); ++i) { if (w.rt.sosState() == SosState::Sending) w.rt.onSosResult(agent::SosResult::Network, w.t); w.run(100); }
   CHECK(w.rt.sosLate()); w.run(3000); w.reply("update"); CHECK(!w.io.updates && w.rt.sosLate());}
  {++cases;  // lifted off the station, a key, or ten minutes: it stops, the old program stays
   Watch a; a.reply("update"); a.s.docked = false; a.run(3000);
   CHECK(a.io.cancels == 1 && a.rt.readState() == ReadState::Idle);
   a.rt.onUpdateResult(true, a.t); a.run(3000); CHECK(!a.io.restarts);                                // a late "done" does not restart
   Watch b; b.reply("update"); b.s.keys.stop = true; b.run(80); b.s.keys.stop = false; b.run(1500);
   CHECK(b.io.cancels >= 1 && b.rt.readState() == ReadState::Idle);
   Watch c; c.reply("update"); c.s.keys.read = true; c.run(80); c.s.keys.read = false; c.run(1500);
   CHECK(c.io.cancels >= 1 && c.rt.readState() == ReadState::Idle);
   Watch d; d.reply("update"); d.run(601000); CHECK(d.io.cancels == 1 && d.rt.readState() == ReadState::Idle);}
  {++cases;  // help comes first: the call goes out at once, the update is dropped
   Watch w; w.reply("update"); w.s.keys.read = w.s.keys.stop = true; w.run(3300); w.s.keys.read = w.s.keys.stop = false; w.run(500);
   CHECK(w.io.sos.size() == 1 && w.io.cancels >= 1 && w.rt.readState() != ReadState::Updating);
   w.rt.onUpdateResult(true, w.t); w.run(3000); CHECK(!w.io.restarts);}
  std::printf("firmware_update_test: %u scenarios, %u checks passed\n", cases, checks);
}
