// SpeechEnd.h: when nobody holds a key, the watch has to notice by itself that the sentence is over.
#include "../../firmware/sensors/SpeechEnd.h"
#include <cassert>
#include <cstdio>
#include <vector>

using rehber::sensors::SpeechEnd;
using State = rehber::sensors::SpeechEnd::State;

static unsigned checks = 0;
#define CHECK(v) \
  do { ++checks; if (!(v)) { std::fprintf(stderr, "speech_end_test line %d: %s\n", __LINE__, #v); assert(v); } } while (0)

struct Part { uint32_t ms; uint16_t level; };
struct End { State state; uint32_t ms; };
static End play(const std::vector<Part>& parts, uint32_t t0 = 1000) {
  SpeechEnd s;
  s.begin(t0);
  uint32_t t = t0;
  for (const Part& p : parts)
    for (uint32_t e = 0; e < p.ms; e += 20) {
      t += 20;
      s.level(t, uint16_t(p.level + (e / 20 % 3) * p.level / 12));   // never perfectly flat
      if (s.state(t) == State::Done || s.state(t) == State::Nothing) return {s.state(t), t - t0};
    }
  return {s.state(t), t - t0};
}

int main() {
  // quiet room, a sentence with a short pause, then silence: over about a second after the last word
  const End room = play({{500, 60}, {700, 1500}, {400, 60}, {600, 1200}, {4000, 60}});
  CHECK(room.state == State::Done && room.ms > 2200 + 900 && room.ms < 2200 + 1500);
  // the same on a street: the noise does not count as speech, and does not keep the recording open
  const End street = play({{500, 700}, {700, 5000}, {400, 700}, {600, 4500}, {4000, 700}});
  CHECK(street.state == State::Done && street.ms > 2200 + 900 && street.ms < 2200 + 1500);
  // speaking at once, with no silence before it
  const End early = play({{900, 1500}, {4000, 60}});
  CHECK(early.state == State::Done && early.ms > 900 + 900 && early.ms < 900 + 1500);
  // nobody speaks: a false alarm ends by itself and nothing was said
  for (uint16_t noise : {uint16_t(0), uint16_t(60), uint16_t(700), uint16_t(3000)}) {
    const End none = play({{12000, noise}});
    CHECK(none.state == State::Nothing && none.ms >= 3900 && none.ms <= 4200);
  }
  // one knock is not a sentence
  CHECK(play({{800, 60}, {60, 6000}, {8000, 60}}).state == State::Nothing);
  // a talker who never stops is cut at the limit, and what was said is used
  const End longest = play({{300, 60}, {20000, 1500}});
  CHECK(longest.state == State::Done && longest.ms >= 9900 && longest.ms <= 10100);
  // no level at all (microphone stalled)
  SpeechEnd dead;
  dead.begin(0);
  CHECK(dead.state(1000) == State::Waiting && dead.state(4100) == State::Nothing);
  // the clock may wrap during the sentence
  CHECK(play({{500, 60}, {900, 1500}, {4000, 60}}, 0xFFFFFFFFu - 700u).state == State::Done);
  std::printf("speech_end_test: %u kontrol geçti\n", checks);
}
