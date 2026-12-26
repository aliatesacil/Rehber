// Runs firmware/sensors/SpeechEnd.h over recordings given as levels; the driver is scripts/tests/eval_speech_end.py.
// stdin: one recording per line, "level level ..." (mean absolute sample of each 20 ms). stdout: "state ms" per line.
#include "../../firmware/sensors/SpeechEnd.h"
#include <iostream>
#include <sstream>
#include <string>

int main() {
  using rehber::sensors::SpeechEnd;
  for (std::string line; std::getline(std::cin, line);) {
    std::istringstream in(line);
    SpeechEnd s;
    s.begin(0);
    uint32_t t = 0;
    for (unsigned v; in >> v && s.state(t) < SpeechEnd::State::Done;) s.level(t += 20, uint16_t(v > 65535 ? 65535 : v));
    std::cout << int(s.state(t)) << ' ' << t << '\n';
  }
}
