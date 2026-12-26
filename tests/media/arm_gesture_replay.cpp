// Runs the watch's own detector over a recorded arm; the driver is scripts/tests/eval_arm_recordings.py.
//   replay            stdin "ms ax ay az gx gy gz" at 50 Hz (mg, deg/s); stdout "ms twist|shown raised" per event
//   replay --ornek N  prints a made-up recording in the phone's format (arm_model.h, seed N), for the tests
#include "../../firmware/sensors/ArmGesture.h"
#include "arm_model.h"
#include <cstring>
#include <iostream>

using namespace rehber::sensors;

static void example(uint64_t seed) {
  arm::Rng r(seed);
  arm::Track t(r);
  std::string out = "# rehber-kol-kaydi 1\n# tur=deneme\n# kol=sol\n# yuz=dis\n# birim=mg;0.1dps\n";
  std::vector<std::pair<double, std::string>> marks;
  int n = 0;
  t.now = arm::armDown(r);
  t.hold(2);
  for (int k = 0; k < 3; ++k) {
    marks.push_back({t.seconds(), "cevir-asagi"});
    t.hold(0.7);
    arm::doubleTwist(t, 80, 0.25);
    t.hold(2.5);
  }
  t.go(arm::showFront(r, false), 0.8);
  t.hold(1);
  for (int k = 0; k < 3; ++k) {
    marks.push_back({t.seconds(), "cevir-yukari"});
    t.hold(0.7);
    if (k < 2) arm::doubleTwist(t, 80, 0.25);   // the third one is forgotten
    t.hold(3.5);
  }
  marks.push_back({t.seconds(), "kapak"});
  t.hold(4);
  const auto in = arm::sense(t.p, arm::Wearing{}, r);
  size_t m = 0;
  for (size_t i = 0; i < in.size(); ++i) {
    const double s = double(i) * 0.02;
    const long us = 5000000 + long(s * 1e6);
    for (; m < marks.size() && marks[m].first <= s; ++m)
      out += "i," + std::to_string(us) + "," + marks[m].second + "," + std::to_string(++n) + "\n";
    char row[160];
    std::snprintf(row, sizeof row, "a,%ld,%.0f,%.0f,%.0f\ng,%ld,%.0f,%.0f,%.0f\n", us, in[i].a[0], in[i].a[1], in[i].a[2],
                  us + 300, in[i].g[0] * 10, in[i].g[1] * 10, in[i].g[2] * 10);
    out += row;
  }
  std::cout << out << "b," << 5000000 + long(double(in.size()) * 20000) << "\n";
}

int main(int argc, char** argv) {
  if (argc == 3 && !std::strcmp(argv[1], "--ornek")) {
    example(std::strtoull(argv[2], nullptr, 10));
    return 0;
  }
  ArmGesture g;
  AttitudeFilter f;   // learns the gyro's zero, as on the watch
  uint32_t ms = 0;
  for (Vec3f a, w; std::cin >> ms >> a.x >> a.y >> a.z >> w.x >> w.y >> w.z;) {
    f.update(a, w, 0.02f);
    const Vec3f b = f.gyroBiasDps();
    const ArmEvent e = g.update(ms, a, Vec3f{w.x - b.x, w.y - b.y, w.z - b.z});
    if (e != ArmEvent::None) std::cout << ms << (e == ArmEvent::Shown ? " shown " : " twist ") << g.raised() << "\n";
  }
}
