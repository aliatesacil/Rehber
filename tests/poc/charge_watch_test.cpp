// ChargeWatch.h and what PocRuntime does with it: a watch that stands in its station and does not charge (thermal switch open)
// says so; a normal charge is never called a bad one. The cell is a calculation (CellGauge.h's general curve, an inner
// resistance, noise and the converter's error), not a measurement; no board was tried.
#include "../../firmware/poc/ChargeWatch.h"
#include "../../firmware/poc/PocRuntime.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
using namespace rehber;
using namespace rehber::poc;
static unsigned checks = 0, cases = 0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);std::abort();}}while(0)

struct Cell {
  double soc = 0.3, mAh = 450, chargeMa = 100, loadMa = 60, r = 0.15, rp = 0.15, vp = 0;   // vp: slow part (5 min)
  double offset = 0, gain = 1;                                                            // converter and divider
  uint32_t noise = 12345;
  double curve() const {
    const double p = soc * 100;
    for (unsigned i = 1; i < kLipoCurvePoints; ++i)
      if (p >= kLipoCurve[i].pct)
        return kLipoCurve[i].mv + double(kLipoCurve[i - 1].mv - kLipoCurve[i].mv) * (p - kLipoCurve[i].pct) / (kLipoCurve[i - 1].pct - kLipoCurve[i].pct);
    return 3270;
  }
  uint16_t second(bool charging) {   // one second; the reading at its end
    double ma = -loadMa;
    if (charging) {
      ma = chargeMa;
      const double room = (4200 - curve() - vp) / r;   // the charger holds 4.2 V
      if (ma > room) ma = room > 0 ? room : 0;
    }
    soc += ma / 3600 / mAh;
    if (soc > 1) soc = 1;
    if (soc < 0) soc = 0;
    vp += (ma * rp - vp) / 300;
    noise = noise * 1664525u + 1013904223u;
    const double jitter = double(noise >> 16) / 65535 * 40 - 20;
    const double v = (curve() + vp + ma * r) * gain + offset + jitter;
    return uint16_t(v < 0 ? 0 : v);
  }
};

struct Io : PocIo {
  std::vector<Prompt> prompts;
  void motor(uint16_t d) override { driven += d > 0; }
  unsigned driven = 0;
  void requestPreview() override {}
  void requestCapture(const system::CapturePlan&, UploadTarget) override {}
  void cancelRead() override {}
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
  void sendSos(agent::SosKind) override {}
  void setSoundWatch(bool) override {}
  void savePrefs(const PocPrefs&) override {}
  unsigned count(Prompt p) const { unsigned n = 0; for (Prompt q : prompts) n += q == p; return n; }
};

struct Watch {
  Io io;
  PocRuntime rt{io};
  PocSensors s;
  Cell cell;
  bool charging = true;
  uint32_t t = 1000;
  explicit Watch(double soc, PocConfig c = config()) {
    cell.soc = soc;
    s.keysDirect = true; s.wifiReady = true; s.clockValid = true; s.localMin = 1000 * 1440 + 12 * 60;
    rt.begin(t, c);
  }
  static PocConfig config() { PocConfig c; c.chargeWatch = true; c.fallMode = FallMode::On; return c; }
  void run(uint32_t seconds) {
    for (uint32_t i = 0; i < seconds; ++i) {
      s.cellMv = cell.second(s.docked && charging);
      for (int k = 0; k < 20; ++k) {
        t += 50; s.keyFresh = true; s.imuFresh = true; s.cellFresh = k == 0;
        rt.step(t, s);
      }
      if (++sec_ % 60 == 0) ++s.localMin;
    }
  }
  void hours(double h) { run(uint32_t(h * 3600)); }
 private:
  uint32_t sec_ = 0;
};

int main() {
  // ================= a normal charge is never "not charging" =================
  // Every start, the slowest and the fastest current, a small and a large cell, the converter's worst error each way.
  double least = 1e9;
  for (int start = 0; start <= 100; start += 2)
    for (double ma : {80., 100., 111.})
      for (double r : {0.10, 0.30})
        for (double mAh : {450., 500.})
          for (double off : {-100., 0., 100.}) {
            ++cases;
            Cell c; c.soc = start / 100.0; c.chargeMa = ma; c.r = c.rp = r; c.mAh = mAh; c.offset = off;
            c.gain = off < 0 ? 0.99 : off > 0 ? 1.01 : 1;
            ChargeWatch w;
            bool ever = false;
            uint16_t hour[13] = {};
            for (uint32_t s = 1; s <= 8 * 3600; ++s) {
              w.add(c.second(true), s * 1000);
              ever |= w.stalled();
              if (s % 300 == 1 && s > 300) {
                for (int i = 1; i < 13; ++i) hour[i - 1] = hour[i];
                hour[12] = w.cellMv();
                if (hour[0] && hour[12] < ChargeWatch::kFlatMv && hour[12] - hour[0] < least) least = hour[12] - hour[0];
              }
            }
            CHECK(!ever);
          }
  std::fprintf(stderr, "smallest rise in an hour of a normal charge: %.0f mV (limit %u)\n", least, ChargeWatch::kRiseMv);
  CHECK(least >= 3 * ChargeWatch::kRiseMv);

  // ================= the switch is open from the start, or opens later: found within two hours =================
  uint32_t latest = 0;
  for (int start = 10; start <= 100; start += 2)
    for (uint32_t cut : {0u, 1800u, 5400u})
      for (double load : {30., 60., 120.})
        for (double before : {0., 150.})     // the camera worked just before: the cell creeps up afterwards
          for (double off : {-100., 0., 100.}) {
            ++cases;
            Cell c; c.soc = start / 100.0; c.loadMa = load; c.offset = off; c.gain = off < 0 ? 0.99 : off > 0 ? 1.01 : 1;
            c.vp = -before * c.rp;
            ChargeWatch w;
            uint32_t found = 0, below = 0, s = 1;    // below: since when the cell reads less than kFlatMv without a charge
            for (; s <= 24 * 3600 && !found && c.soc > 0.02; ++s) {
              const uint16_t mv = c.second(s < cut);
              w.add(mv, s * 1000);
              if (s >= cut && !below && mv < ChargeWatch::kFlatMv - 20) below = s;
              if (w.stalled() && s >= cut) found = s;
            }
            if (!found) CHECK(s - below <= 1500);   // nearly empty when the switch opened: no time is left to see it
            else if (below && found - below > latest) latest = found - below;
          }
  std::fprintf(stderr, "found at the latest after: %u min\n", latest / 60);
  CHECK(latest / 60 <= 65);

  // ================= full: the charger lets go and the cell sinks back by itself, for a day =================
  // Up to 100 mV in some hours, read with every error the converter, the divider and the charger can add up to.
  for (double drop : {10., 20., 40., 60., 100.})
    for (double tau : {1200., 3600., 5400.})
      for (double err : {-184., -150., -120., -100., -50., 0., 100., 184.})
        for (uint32_t top : {1500u, 1800u, 7200u})        // how long the charger held 4.2 V
          for (double from : {0., 300.}) {                // put in full, or after a charge from below
            ++cases;
            ChargeWatch w; bool ever = false; uint32_t n = 77;
            const uint32_t rise = uint32_t(from / 60 * 3600), end = rise + top;   // 60 mV an hour
            for (uint32_t s = 1; s <= 24 * 3600; ++s) {
              const double v = s < rise ? 4200 - from + s / 60. : s < end ? 4200 : 4200 - drop * (1 - std::exp(-double(s - end) / tau));
              n = n * 1664525u + 1013904223u;
              w.add(uint16_t(v + err + double(n >> 16) / 65535 * 40 - 20), s * 1000);
              ever |= w.stalled();
            }
            CHECK(!ever);
          }
  // Full and then cut off: the watch lives on the cell. It is told while more than half is left.
  double leastLeft = 100;
  for (double load : {16., 30., 60., 120.})
    for (double off : {-142., -100., 0., 100.}) {
      ++cases;
      Cell c; c.soc = 0.9; c.offset = off;
      ChargeWatch w; uint32_t s = 1;
      for (; s <= 3 * 3600; ++s) w.add(c.second(true), s * 1000);
      CHECK(!w.stalled()); c.loadMa = load;
      for (; s <= 48 * 3600 && !w.stalled(); ++s) w.add(c.second(false), s * 1000);
      CHECK(w.stalled()); if (c.soc * 100 < leastLeft) leastLeft = c.soc * 100;
    }
  std::fprintf(stderr, "cut off after a full charge: told with %.0f %% left or more\n", leastLeft);
  CHECK(leastLeft >= 50);

  // ================= the runtime =================
  {++cases;  // told once, with the charge; repeated once an hour; never while it charges
   Watch w(0.45); w.run(5); w.s.docked = true; w.hours(1.5);
   CHECK(w.rt.docked() && w.rt.usbPowered() && w.io.count(Prompt::NotCharging) == 0);
   w.charging = false; w.run(60); w.io.prompts.clear(); w.hours(1.2);
   CHECK(w.io.count(Prompt::NotCharging) == 1 && !w.rt.usbPowered());
   CHECK(w.io.prompts.size() >= 2 && w.io.prompts[0] == Prompt::NotCharging && w.io.prompts[1] == Prompt::BatteryGood);
   w.hours(1); CHECK(w.io.count(Prompt::NotCharging) == 2);
   w.charging = true; w.hours(1.3); CHECK(w.rt.usbPowered());   // it charges again: nothing more to say
   w.io.prompts.clear(); w.hours(1.5); CHECK(w.io.count(Prompt::NotCharging) == 0);
   w.s.docked = false; w.run(3); CHECK(w.io.count(Prompt::ChargeRemoved) == 1 && w.io.count(Prompt::NotCharging) == 0);}
  {++cases;  // lifted out of a station that did not charge: not "ready for use"
   Watch w(0.45); w.run(5); w.s.docked = true; w.charging = false; w.hours(1.2); CHECK(w.io.count(Prompt::NotCharging) == 1);
   w.io.prompts.clear(); w.s.docked = false; w.run(3);
   CHECK(w.io.count(Prompt::ChargeRemoved) == 0 && w.io.count(Prompt::NotCharging) == 1 && w.io.prompts.size() == 2);
   CHECK(w.rt.worn());}
  {++cases;  // the contact itself is lost: the old sentence, nothing about warmth
   Watch w(0.45); w.run(5); w.s.docked = true; w.run(1); w.s.docked = false; w.run(3);
   CHECK(w.io.count(Prompt::ChargePoor) == 1 && w.io.count(Prompt::NotCharging) == 0);
   CHECK(std::string(promptText(Prompt::NotCharging)).find("olabilir") != std::string::npos && promptTone(Prompt::NotCharging) == PromptTone::Warn);}
  {++cases;  // quiet mode: no word and no vibration in the station; the hand that lifts it feels it
   PocConfig c = Watch::config(); c.quiet = true;
   Watch w(0.6, c); w.run(5); w.s.docked = true; w.charging = false; w.run(10);
   w.io.prompts.clear(); w.io.driven = 0; w.hours(1.5);
   CHECK(w.io.prompts.empty() && w.io.driven == 0 && !w.rt.usbPowered());
   w.s.docked = false; w.run(3); CHECK(w.io.prompts.empty() && w.io.driven > 0);}
  {++cases;  // at night it waits for the morning
   Watch w(0.75); w.s.localMin = 1000 * 1440 + 22 * 60 + 30; w.cell.loadMa = 25;
   w.run(5); w.s.docked = true; w.charging = false; w.run(10); w.io.prompts.clear();
   w.hours(8); CHECK(w.io.prompts.empty() && !w.rt.usbPowered());
   w.hours(0.6); CHECK(w.io.count(Prompt::NotCharging) == 1);}
  {++cases;  // empty in a station that does not charge: the ordinary low warnings come back, in quiet mode as well
   PocConfig c = Watch::config(); c.quiet = true;
   Watch w(0.2, c); w.run(5); w.s.docked = true; w.charging = false; w.hours(3);
   CHECK(w.io.count(Prompt::SurvivalOn) == 1);}
  {++cases;  // lifted out with a low cell: always said, also in quiet mode and after a charge that was too short
   for (bool quiet : {false, true}) {
     PocConfig c = Watch::config(); c.quiet = quiet;
     Watch w(0.12, c); w.run(5); w.s.docked = true; w.run(900); w.io.prompts.clear();
     w.s.docked = false; w.run(30); CHECK(w.io.count(Prompt::BatteryLowWarn) == 1);
     w.run(120); CHECK(w.io.count(Prompt::BatteryLowWarn) == 1);
     Watch f(0.6, c); f.run(5); f.s.docked = true; f.run(900); f.io.prompts.clear();
     f.s.docked = false; f.run(60); CHECK(f.io.count(Prompt::BatteryLowWarn) == 0);}}
  {++cases;  // another board (no thermal switch in the way): as before
   PocConfig c = Watch::config(); c.chargeWatch = false;
   Watch w(0.45, c); w.run(5); w.s.docked = true; w.charging = false; w.hours(2.5);
   CHECK(w.io.count(Prompt::NotCharging) == 0 && w.rt.usbPowered());}
  std::printf("charge_watch_test: %u scenarios, %u checks\n", cases, checks);
}
