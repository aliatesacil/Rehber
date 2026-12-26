// The factory reset (firmware/poc/FactoryWipe.h) with the power cut before every single flash write, also while the next
// boot finishes the job: never the old contacts beside half of the new settings.
#include <cstdint>
#include <cstdio>
#include <map>
#include <string>
#include "../../firmware/poc/FactoryWipe.h"

using namespace rehber::poc;
static unsigned checks = 0;
#define CHECK(x) do { ++checks; if (!(x)) { std::printf("line %d: %s\n", __LINE__, #x); return 1; } } while (0)

struct Cut {};
struct Nvs {   // what Preferences offers, each write whole or not at all (as ESP-IDF's NVS keeps it)
  std::map<std::string, std::string> kv;
  int left = 1 << 20;
  bool broken = false;          // writes are refused (flash full)
  void write() { if (left-- <= 0) throw Cut{}; }
  bool isKey(const char* k) const { return kv.count(k) != 0; }
  bool remove(const char* k) { write(); return !broken && kv.erase(k) != 0; }
  size_t putUChar(const char* k, uint8_t v) { write(); if (broken) return 0; kv[k] = std::string(1, char(v)); return 1; }
  bool put(const char* k, const char* v) { write(); if (broken) return false; kv[k] = v; return true; }
};

int main() {
  std::map<std::string, std::string> old;
  for (const char* k : kWearerKeys) old[k] = "old";
  old["hcal"] = "motor"; old["sos"] = "2";
  auto fresh = [](Nvs& n) { return n.put("wifi", "new") && n.put("ct", "new") && n.put("prefs", "new"); };
  auto rest = [](Nvs n) { n.kv.erase("hcal"); n.kv.erase("sos"); return n.kv; };
  const std::map<std::string, std::string> done{{"wifi", "new"}, {"ct", "new"}, {"prefs", "new"}};

  Nvs whole; whole.kv = old;
  CHECK(wipeAndWrite(whole, fresh) && rest(whole) == done);
  CHECK(whole.kv.at("hcal") == "motor" && whole.kv.at("sos") == "2");      // the part's own, and an alarm on its way
  const int writes = (1 << 20) - whole.left;
  CHECK(writes >= int(sizeof kWearerKeys / sizeof *kWearerKeys) + 5);

  unsigned untouched = 0, empty = 0, complete = 0;
  for (int cut = 0; cut <= writes; ++cut) {
    for (int second = 0; second <= writes; ++second) {                     // and the boot after it loses power as well
      Nvs n; n.kv = old; n.left = cut;
      try { wipeAndWrite(n, fresh); } catch (Cut&) {}
      n.left = second;
      try { finishWipe(n); } catch (Cut&) {}
      n.left = 1 << 20;
      CHECK(finishWipe(n) && !n.isKey(kWipeKey));
      Nvs before; before.kv = old;
      if (n.kv == old) ++untouched;                                        // cut before the first write: nothing happened
      else if (rest(n).empty()) ++empty;
      else if (rest(n) == done) ++complete;
      else CHECK(false && "old and new mixed");
      CHECK(n.kv.at("hcal") == "motor" && n.kv.at("sos") == "2");
    }
  }
  CHECK(untouched == unsigned(writes + 1) && empty > 0 && complete == unsigned(writes + 1));

  // a flash that refuses: said (false), and the mark is not claimed to be gone
  Nvs full; full.kv = old; full.broken = true;
  CHECK(!wipeAndWrite(full, fresh));
  // writing the new settings fails with the power on: the phone hears it and sends them again, as an ordinary setup. The old
  // ones are gone, and what is written then must not be deleted by the next boot
  Nvs half; half.kv = old;
  CHECK(!wipeAndWrite(half, [](Nvs& n) { n.put("wifi", "new"); return false; }) && !half.isKey(kWipeKey));
  CHECK(fresh(half) && finishWipe(half) && rest(half) == done);
  // deleting itself failed: the mark stays, and whoever writes next deletes first (PocSettings save())
  Nvs stuck; stuck.kv = old; stuck.left = 1;
  try { wipeAndWrite(stuck, fresh); } catch (Cut&) {}
  stuck.left = 1 << 20; CHECK(stuck.isKey(kWipeKey));
  CHECK(finishWipe(stuck) && fresh(stuck) && finishWipe(stuck) && rest(stuck) == done);
  // no reset going on: a boot touches nothing
  Nvs calm; calm.kv = old; calm.left = 0;
  CHECK(finishWipe(calm) && calm.kv == old);
  std::printf("factory_wipe_test: %d cut points, %u checks passed\n", writes, checks);
  return 0;
}
