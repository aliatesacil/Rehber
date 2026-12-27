// The walking route inside the runtime (docs/architecture/YOL_TARIFI.md): "nav=start" -> position -> route -> vibration on the
// side to turn to -> arrival. WalkGuide's own decisions are tested in walk_guide_test.cpp; here it is who may vibrate when,
// what ends the guidance, and that nothing of it gets in the way of an SOS. No hardware, no network.
#include "../../firmware/poc/PocRuntime.h"
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>
using namespace rehber;
using namespace rehber::poc;
static unsigned checks = 0, bad = 0;
#define CHECK(v)                                             \
  do {                                                       \
    ++checks;                                                \
    if (!(v)) {                                              \
      ++bad;                                                 \
      std::printf("FAIL line %d: %s\n", __LINE__, #v);       \
    }                                                        \
  } while (0)

using Bytes = std::vector<uint8_t>;
constexpr double kM = 0.0111194926644559;   // metres per 1e-7 degree
constexpr int32_t kLat = 410000000, kLon = 290000000;
static int32_t latOf(double y) { return kLat + int32_t(std::lround(y / kM)); }
static int32_t lonOf(double x) { return kLon + int32_t(std::lround(x / kM / std::cos(41.0 * 3.14159265358979 / 180))); }

struct P { double x, y; walk::Kind k; };
static Bytes packet(const std::vector<P>& pts) {
  Bytes b{'R', 'B', 'N', '1'};
  const auto put = [&b](uint32_t v, int n) { for (int i = 0; i < n; ++i) b.push_back(uint8_t(v >> (8 * i))); };
  put(uint32_t(pts.size()), 2), put(0, 2);
  double len = 0;
  for (size_t i = 1; i < pts.size(); ++i) len += std::hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
  put(uint32_t(len), 4);
  for (const P& p : pts) put(uint32_t(latOf(p.y)), 4), put(uint32_t(lonOf(p.x)), 4), b.push_back(uint8_t(p.k));
  put(walk::Route::crc32(b.data(), b.size()), 4);
  return b;
}
using walk::Kind;
// north 80 m, right (east) 80 m, left (north) 80 m
static const std::vector<P> kWay{{0, 0, Kind::Shape}, {0, 80, Kind::Right}, {80, 80, Kind::Left}, {80, 160, Kind::Arrive}};

struct Felt { uint32_t at; MotorSpot where; uint32_t ms; };
struct Io : PocIo {
  std::vector<Prompt> p;
  std::vector<std::string> asked;
  std::vector<Felt> felt;   // one entry per motor pulse
  std::vector<Bytes> events;
  std::vector<bool> routes;   // requestRoute's `again`
  walk::Fix from;
  unsigned sos = 0, start = 0, stop = 0, cap = 0, bt = 0, btOff = 0, cancel = 0, played = 0;
  bool has = true;
  uint32_t now = 0;
  uint32_t* clock = nullptr;   // set: starting and stopping Bluetooth holds the loop up, as on the board
  uint16_t last = 0;
  void motor(uint16_t) override { ++bad; }   // the runtime must use motorAt
  void motorAt(uint16_t d, MotorSpot w) override {
    if (d && (!last || felt.empty())) felt.push_back({now, w, 0});
    if (d) felt.back().ms += 10;
    if (d && felt.back().where != w) ++bad;   // a pulse does not wander
    last = d;
  }
  void requestPreview() override {}
  void requestCapture(const system::CapturePlan&, UploadTarget) override { ++cap; }
  void cancelRead() override { ++cancel; }
  void playAnswer(bool) override { ++played; }
  void stopAudio() override {}
  void prompt(Prompt q) override { p.push_back(q); }
  void earcon(const system::EarconSpec&) override {}
  void setVolume(system::VolumeLevel) override {}
  void drumTo(float) override {}
  void drumStop() override {}
  void bleEvent(const uint8_t e[8]) override { events.emplace_back(e, e + 8); }
  bool startListening() override { return true; }
  void stopListening(bool) override {}
  void sendAgentText(const char* t) override { asked.push_back(t); }
  void sendSos(agent::SosKind) override { ++sos; }
  void savePrefs(const PocPrefs&) override {}
  bool startLocate() override { ++start; return has; }
  void stopLocate() override { ++stop; }
  bool startPhonePosition() override {
    ++bt;
    if (clock) *clock += 300;
    return has;
  }
  void stopPhonePosition() override {
    ++btOff;
    if (clock) *clock += 500;
  }
  void requestRoute(const walk::Fix& f, bool again) override { from = f; routes.push_back(again); }
  unsigned said(Prompt q) const { unsigned n = 0; for (Prompt x : p) n += x == q; return n; }
  unsigned wanted(uint8_t result) const {
    unsigned n = 0;
    for (const Bytes& e : events) n += e[1] == uint8_t(protocol::BleEvent::LocationWanted) && e[6] == result;
    return n;
  }
};

struct W {
  Io io;
  PocRuntime rt{io};
  PocSensors s;
  uint32_t t = 1000;
  double x = 0, y = 0, course = 0, speed = 0;   // the wearer
  float acc = 6;
  bool sky = false;   // positions come
  double wander = 0;  // and are wrong by up to this much
  static PocConfig config(bool gps, bool phone, system::WristSide w, bool two = false) {
    PocConfig c;
    c.micPresent = true;
    c.gpsPresent = gps;
    c.phonePosition = phone;
    c.twoMotors = two;
    c.fallMode = FallMode::On;
    c.wifiCount = 1;
    c.wrist = w;
    return c;
  }
  explicit W(bool gps = true, bool phone = false, system::WristSide w = system::WristSide::Left, bool two = false) {
    s.cellMv = 3900;
    s.keysDirect = true;
    s.wifiReady = s.sosIds = true;
    rt.begin(t, config(gps, phone, w, two));
    run(300);
  }
  void run(uint32_t ms) {
    for (const uint32_t e = t + ms; t < e; t += 10) {
      s.keyFresh = true;
      s.imuFresh = t % 20 == 0;
      s.cellFresh = t % 1000 == 0;
      s.posFresh = sky && t % 1000 == 0;
      const double a = course * 3.14159265358979 / 180;
      x += std::sin(a) * speed * 0.01;
      y += std::cos(a) * speed * 0.01;
      if (s.posFresh) s.pos = walk::Fix{latOf(y + wander * std::sin(t / 23000.0)), lonOf(x + wander * std::cos(t / 31000.0)), acc, speed > 0.5, float(speed), float(course)};
      io.now = t;
      rt.step(t, s);
    }
  }
  void answer(const char* actions, bool audio = true) {
    s.keys = {true, false};
    run(1300);
    s.keys = {};
    run(100);
    rt.onAgentReply(ReadResult::Ok, actions, audio, t);
    run(50);
    rt.onPlaybackDone(t);
    run(30);
  }
  void route(const std::vector<P>& pts, bool audio = true) {
    const Bytes b = packet(pts);
    rt.onRoute(ReadResult::Ok, agent::NavStatus::Ok, b.data(), b.size(), audio, t);
    run(50);
    rt.onPlaybackDone(t);
    run(30);
  }
  void started() {   // standing at the start of kWay with the route in hand
    sky = true;
    answer("nav=start");
    run(1100);
    route(kWay);
    io.felt.clear();
  }
  void walkTo(double tx, double ty) {
    speed = 1.2;
    course = std::atan2(tx - x, ty - y) * 180 / 3.14159265358979;
    if (course < 0) course += 360;
    run(uint32_t(std::hypot(tx - x, ty - y) / speed * 100) * 10);
    speed = 0;
  }
  std::string state() const {
    char o[400];
    rt.deviceState(o, sizeof o);
    return o;
  }
  bool has(const char* k) const { return state().find(k) != std::string::npos; }
  // The pulses since `from` with their place: l left, r right, m main; capital = long.
  std::string cues(size_t from = 0) const {
    std::string r;
    uint32_t end = 0;
    for (size_t i = from; i < io.felt.size(); ++i) {
      const Felt& f = io.felt[i];
      if (f.ms < 40) continue;   // ticks and clicks
      if (!r.empty() && f.at - end > 600) r += ' ';
      const char c = f.where == MotorSpot::Left ? 'l' : f.where == MotorSpot::Right ? 'r' : 'm';
      r += f.ms > 150 ? char(c - 32) : c;
      end = f.at + f.ms;
    }
    return r;
  }
  void stopKey() {
    s.keys = {false, true};
    run(100);
    s.keys = {};
    run(400);
  }
  void fall() {   // free, hard, then lying still until "did you fall?"
    s.azMg = 250;
    run(200);
    s.azMg = 3600;
    run(40);
    s.azMg = 1000;
    for (int i = 0; i < 100 && rt.fall().state() != health::FallState::PreAlarm; ++i) run(100);
  }
  void chord() {
    s.keys = {true, true};
    run(3300);
    s.keys = {};
    run(200);
  }
};

// A packet the server made from the map services' answer, walked from "nav=start" to the arrival with the whole runtime: at
// every corner the motor of that side, and no other. By default the recorded way Taksim - Galatasaray; REHBER_ROUTE names
// another packet (any way fetched live). wander: the position is wrong by up to this much, slowly changing.
static void realRoute(const std::string& path, bool phone, double wander) {
  std::ifstream f(path, std::ios::binary);
  const Bytes b((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
  CHECK(b.size() >= 34);
  if (b.size() < 34) return;
  const auto i32 = [&b](size_t i) { return int32_t(uint32_t(b[i]) | uint32_t(b[i + 1]) << 8 | uint32_t(b[i + 2]) << 16 | uint32_t(b[i + 3]) << 24); };
  std::vector<P> way;
  std::string want, got;
  for (size_t i = 12; i + 13 <= b.size(); i += 9) {
    way.push_back({(double(i32(i + 4)) - kLon) * kM * std::cos(41.0 * 3.14159265358979 / 180), (double(i32(i)) - kLat) * kM, Kind(b[i + 8])});
    if (way.back().k == Kind::Left) want += 'L';
    if (way.back().k == Kind::Right) want += 'R';
  }
  W w(!phone, phone, system::WristSide::Left, true);
  w.wander = wander;
  w.s.phoneConnected = phone;
  w.x = way[0].x, w.y = way[0].y;
  w.sky = true;
  w.answer("nav=start");
  w.run(1100);
  CHECK(w.rt.readState() == ReadState::Routing);
  w.rt.onRoute(ReadResult::Ok, agent::NavStatus::Ok, b.data(), b.size(), true, w.t);
  w.run(50);
  w.rt.onPlaybackDone(w.t);
  w.run(3000);
  w.io.felt.clear();
  for (size_t i = 1; i < way.size() && w.rt.guiding(); ++i) w.walkTo(way[i].x, way[i].y);
  w.run(3000);
  const std::string felt = w.cues();
  // "ll" and "rR" are the turns; "LL" / "RR" get ready
  for (size_t i = 0; i + 1 < felt.size(); ++i) {
    if (felt[i] == 'l' && felt[i + 1] == 'l') got += 'L', ++i;
    else if (felt[i] == 'r' && felt[i + 1] == 'R') got += 'R', ++i;
  }
  std::printf("map route, %s, position %.0f m wrong: turns %s, felt %s, %s\n", phone ? "phone" : "own receiver", wander, want.c_str(), got.c_str(),
              w.rt.guiding() ? "NOT ARRIVED" : "arrived");
  CHECK(got == want && !w.rt.guiding() && w.io.asked.size() == 1 && w.io.asked[0] == "Vardım" && w.io.routes.size() == 1);
}

int main() {
  const char* other = std::getenv("REHBER_ROUTE");
  for (const bool phone : {false, true})
    for (const double wander : {0.0, 5.0}) realRoute(other ? other : "tests/poc/fixtures/rota_ornek.rbn", phone, wander);
  {   // the whole way on the left wrist: right turn on the right, left turn on the left
    W w;
    CHECK(w.has(";nav=0") && w.rt.restAllowed());
    w.answer("nav=start");
    CHECK(w.rt.guiding() && w.has(";nav=1") && w.io.start == 1 && w.io.routes.empty() && !w.rt.restAllowed());
    w.run(5000);
    CHECK(w.io.routes.empty() && w.rt.readState() == ReadState::Idle);   // no position yet; the keys stay free
    w.sky = true;
    w.run(1100);
    CHECK(w.io.routes == std::vector<bool>{false} && w.rt.readState() == ReadState::Routing && w.io.from.latE7 == kLat);
    w.route(kWay);
    CHECK(w.rt.guide().active() && w.io.played == 2);
    w.io.felt.clear();
    w.walkTo(0, 80);
    w.walkTo(80, 80);
    w.walkTo(80, 160);
    w.run(1500);
    // on the way (main .), get ready (right — —), right (. —), on the way, get ready (left — —), left (. .), on the way, arrived
    CHECK(w.cues() == "m RR rR m LL ll m mMm m");   // the last one is the question's own click, well after "arrived"
    if (std::getenv("REHBER_SHOW")) std::printf("left wrist:  %s\n", w.cues().c_str());
    CHECK(!w.rt.guiding() && w.has(";nav=0") && w.io.stop == 1);
    CHECK(w.io.asked.size() == 1 && w.io.asked[0] == "Vardım");
    CHECK(w.io.routes.size() == 1);
  }
  {   // right wrist: the same motors, for the camera looks to the fingers there too
    W w(true, false, system::WristSide::Right);
    w.started();
    w.walkTo(0, 80);
    w.walkTo(80, 80);
    w.walkTo(80, 160);
    CHECK(w.cues().find("RR rR m LL ll m mMm") != std::string::npos);
    if (std::getenv("REHBER_SHOW")) std::printf("right wrist: %s\n", w.cues().c_str());
  }
  {   // two motors: the route begins with one tap on the left and one on the right, before any cue; a new way does not repeat it
    W w(true, false, system::WristSide::Left, true);
    w.sky = true;
    w.answer("nav=start");
    w.run(1100);
    w.io.felt.clear();
    w.route(kWay);
    w.run(3000);
    if (std::getenv("REHBER_SHOW")) std::printf("two motors: %s\n", w.cues().c_str());
    CHECK(w.cues() == "l r");
    w.walkTo(0, 80);
    w.walkTo(80, 80);
    if (std::getenv("REHBER_SHOW")) std::printf("two motors: %s\n", w.cues().c_str());
    CHECK(w.cues() == "l r m RR rR m LL ll");
    w.io.felt.clear();
    w.stopKey();
    CHECK(!w.rt.guiding());
  }
  // The first corner only 7 m from the start, inside the position's error: its own cue may be missed. Who turns there anyway
  // loses nothing; who walks straight on has to be told the side within some 30 m.
  for (int k = 0; k < 24; ++k) {
    const bool right = k % 2 == 0;
    W w(true, false, system::WristSide::Left, true);
    w.wander = 5;
    w.sky = true;
    w.run(uint32_t(k) * 6100);   // another part of the error's wave
    w.answer("nav=start");
    w.run(1100);
    w.route({{0, 0, Kind::Shape}, {0, 7, right ? Kind::Right : Kind::Left}, {right ? 150.0 : -150.0, 7, Kind::Arrive}});
    w.run(3000);
    w.io.felt.clear();
    double told = -1;
    for (int m = 1; m <= 45 && told < 0; ++m) {
      w.walkTo(0, m);
      const std::string c = w.cues();
      CHECK(c.find(right ? "ll" : "rR") == std::string::npos);   // never the other side
      if (c.find(right ? "rR" : "ll") != std::string::npos) told = m;
    }
    if (std::getenv("REHBER_SHOW")) std::printf("corner after 7 m, walking on: told after %.0f m\n", told);
    CHECK(told > 0 && told <= 30);
  }
  {   // the position is lost: felt once and said, for "get ready" feels the same; not said in quiet mode
    for (const bool quiet : {false, true}) {
      W w;
      w.started();
      if (quiet) w.answer("quiet=1");
      w.run(2000);
      w.io.felt.clear();
      w.io.p.clear();
      w.sky = false;
      w.run(15000);
      CHECK(w.cues() == "MM" && w.io.said(Prompt::LocateFailed) == (quiet ? 0u : 1u) && w.rt.guiding());
      w.sky = true;
      w.walkTo(0, 20);
      w.walkTo(0, 40);
      CHECK(w.rt.guiding() && w.cues().find('l') == std::string::npos && w.cues().find('r') == std::string::npos);
    }
  }
  {   // the phone's own LEFT / RIGHT commands use the same places
    W w;
    uint8_t p[4];
    w.s.phoneConnected = true;
    w.run(50);
    protocol::packBleCommand(protocol::BleCommand::Left, 1, p);
    w.rt.onBleCommand(p, 4, w.t);
    w.run(1500);
    protocol::packBleCommand(protocol::BleCommand::Right, 2, p);
    w.rt.onBleCommand(p, 4, w.t);
    w.run(1500);
    CHECK(w.cues() == "ll rR");
    w.started();   // while the watch shows a way the app's directions are refused, and its STOP does not cut the watch's cue
    w.x = w.y = 0;
    protocol::packBleCommand(protocol::BleCommand::Left, 3, p);
    CHECK(!w.rt.onBleCommand(p, 4, w.t));
    w.run(500);
    w.walkTo(0, 68);
    w.io.felt.clear();
    w.speed = 1.2;
    for (int i = 0; i < 2000 && w.io.felt.empty(); ++i) w.run(10);
    protocol::packBleCommand(protocol::BleCommand::Stop, 5, p);   // while the watch's own "right" runs
    CHECK(w.rt.onBleCommand(p, 4, w.t));
    w.run(1000);
    CHECK(w.cues().find("rR") != std::string::npos);
    protocol::packBleCommand(protocol::BleCommand::StopAll, 6, p);   // "stop everything" in the app is that
    w.rt.onBleCommand(p, 4, w.t);
    CHECK(!w.rt.guiding());
  }
  {   // STOP ends it for good; "yolu bitir" too; two turns of the arm (not a key) are not a reason
    W w;
    w.started();
    w.walkTo(0, 30);
    CHECK(w.rt.guiding());
    w.stopKey();
    CHECK(!w.rt.guiding() && w.io.stop == 1 && w.has(";nav=0"));
    w.io.felt.clear();
    w.walkTo(0, 120);
    CHECK(w.cues().empty() && w.io.routes.size() == 1);
    W v;
    v.started();
    v.answer("nav=stop");
    CHECK(!v.rt.guiding() && v.io.stop == 1 && v.io.asked.empty());
  }
  {   // STOP while the route is on its way: a late reply starts nothing
    W w;
    w.sky = true;
    w.answer("nav=start");
    w.run(1100);
    CHECK(w.rt.readState() == ReadState::Routing);
    w.stopKey();
    CHECK(!w.rt.guiding() && w.io.cancel >= 1 && w.rt.readState() == ReadState::Idle);
    w.route(kWay);
    CHECK(!w.rt.guiding() && !w.rt.guide().active());
  }
  {   // no position: said once, receiver asleep again; ticks meanwhile
    W w;
    w.answer("nav=start");
    w.run(91000);
    CHECK(!w.rt.guiding() && w.io.said(Prompt::LocateFailed) == 1 && w.io.stop == 1 && w.io.routes.empty());
  }
  {   // a position too rough to start from: 20 s of patience for a better one, never one of 80 m
    W w;
    w.sky = true;
    w.acc = 45;
    w.answer("nav=start");
    w.run(15000);
    CHECK(w.io.routes.empty());
    w.run(8000);
    CHECK(w.io.routes.size() == 1);
    W v;
    v.sky = true;
    v.acc = 80;
    v.answer("nav=start");
    v.run(91000);
    CHECK(v.io.routes.empty() && v.io.said(Prompt::LocateFailed) == 1);
  }
  {   // position but no network
    W w;
    w.answer("nav=start");
    w.s.wifiReady = false;
    w.sky = true;
    w.run(91000);
    CHECK(!w.rt.guiding() && w.io.said(Prompt::AgentNoLink) == 1 && w.io.said(Prompt::LocateFailed) == 0);
  }
  {   // the server's reasons are spoken by the server; a broken packet or no answer by the watch
    W w;
    w.sky = true;
    w.answer("nav=start");
    w.run(1100);
    const unsigned n = w.io.played;
    w.rt.onRoute(ReadResult::Ok, agent::NavStatus::NotFound, nullptr, 0, true, w.t);
    CHECK(!w.rt.guiding() && w.io.played == n + 1 && w.io.said(Prompt::AgentFailed) == 0 && w.io.stop == 1);
    W v;
    v.sky = true;
    v.answer("nav=start");
    v.run(1100);
    Bytes b = packet(kWay);
    b[20] ^= 1;
    v.rt.onRoute(ReadResult::Ok, agent::NavStatus::Ok, b.data(), b.size(), true, v.t);
    CHECK(!v.rt.guiding() && v.io.said(Prompt::AgentFailed) == 1);
    W u;
    u.sky = true;
    u.answer("nav=start");
    u.run(1100);
    u.run(30000);
    CHECK(u.rt.readState() == ReadState::Routing);   // two map services one after the other: longer than an ordinary question
    u.run(20000);
    CHECK(!u.rt.guiding() && u.io.said(Prompt::AgentFailed) == 1 && u.rt.readState() == ReadState::Idle);
  }
  {   // off the way: felt, a new way is asked for, not oftener than every 25 s; the old one stays when that fails
    W w;
    w.started();
    w.walkTo(0, 30);
    w.speed = 1.2;
    w.course = 270;
    for (int i = 0; i < 60 && w.io.routes.size() < 2; ++i) w.run(1000);
    w.run(600);
    CHECK(w.cues().find("Mmm") != std::string::npos && w.io.routes.size() == 2 && w.io.routes[1]);
    CHECK(w.rt.readState() == ReadState::Routing);
    const unsigned n = w.io.p.size();
    w.rt.onRoute(ReadResult::Network, agent::NavStatus::Unknown, nullptr, 0, false, w.t);
    CHECK(w.rt.guiding() && w.rt.guide().active() && w.io.p.size() == n);   // silently
    w.run(20000);
    CHECK(w.io.routes.size() == 2);
    w.speed = 0;
    w.run(20000);
    CHECK(w.io.routes.size() == 3 && w.io.routes[2]);
    w.route({{-80, 30, Kind::Shape}, {-80, 160, Kind::Right}, {80, 160, Kind::Arrive}});
    CHECK(w.rt.guide().active() && w.rt.guide().turnKind() == uint8_t(Kind::Right) && w.has(";nav=1"));
  }
  {   // a picture is being taken at the corner: no motor, the turn comes right after it
    W w;
    w.started();
    w.walkTo(0, 71);
    w.s.keys = {true, false};
    w.run(100);
    w.s.keys = {};
    w.run(500);
    w.rt.onPreview(120, w.t);
    w.run(50);
    CHECK(w.rt.readState() == ReadState::Capturing && w.io.cap == 1);
    w.io.felt.clear();
    w.speed = 1.2;
    w.run(3500);
    w.speed = 0;
    CHECK(w.io.felt.empty());
    w.run(3000);
    CHECK(w.cues().find("rR") != std::string::npos);
  }
  {   // an SOS goes before the way: no cue while it is counted down or sent, the receiver stays on, the way goes on after it
    W w;
    w.started();
    w.walkTo(0, 40);
    w.s.locValid = true;
    w.chord();
    CHECK(w.io.sos == 1 && w.rt.guiding());
    w.io.felt.clear();
    w.walkTo(0, 78);
    CHECK(w.cues().find('r') == std::string::npos && w.cues().find('R') == std::string::npos);
    w.rt.onSosResult(agent::SosResult::Sent, w.t);
    w.run(100);
    w.walkTo(80, 80);
    CHECK(w.cues().find("ll") != std::string::npos && w.io.stop == 0);
    W v;   // while the first request runs: the network is freed, the request comes again
    v.sky = true;
    v.answer("nav=start");
    v.run(1100);
    CHECK(v.io.routes.size() == 1);
    v.chord();
    CHECK(v.io.sos == 1 && v.io.cancel >= 1 && v.io.routes.size() == 1);
    v.rt.onSosResult(agent::SosResult::Sent, v.t);
    v.run(3000);
    CHECK(v.io.routes.size() == 2 && !v.io.routes[1]);
  }
  {   // an SOS without a position and the way share the receiver
    W w;
    w.answer("nav=start");
    w.chord();
    w.rt.onSosResult(agent::SosResult::Sent, w.t);
    w.run(500);
    w.answer("nav=stop");
    CHECK(!w.rt.guiding() && w.io.stop == 0);   // the SOS still wants it
    w.s.locValid = true;
    w.run(100);
    CHECK(w.io.sos == 2 && w.io.stop == 1);
  }
  {   // a question on the way does not end it; "beni oraya götür" to another place replaces it
    W w;
    w.started();
    w.answer("");
    CHECK(w.rt.guiding() && w.rt.guide().active());
    w.answer("nav=start");
    CHECK(w.rt.guiding() && !w.rt.guide().active());
    w.run(1100);
    CHECK(w.io.routes.size() == 2 && !w.io.routes[1]);
  }
  {   // the battery is nearly empty: what is left belongs to the fall alarm and the SOS
    W w(false, true);
    w.s.phoneConnected = true;
    w.started();
    w.walkTo(0, 30);
    CHECK(w.rt.guiding());
    w.s.cellMv = 3300;
    w.run(200000);
    CHECK(w.io.said(Prompt::SurvivalOn) >= 1 && !w.rt.guiding() && w.io.btOff == 1);
  }
  {   // no position for a long time (indoors, or the phone's app is gone): told now and then, and in the end it is over
    W w;
    w.started();
    w.walkTo(0, 30);
    w.sky = false;
    w.io.p.clear();
    w.run(11000);
    CHECK(w.io.said(Prompt::LocateFailed) == 1);
    w.run(4 * 60000);
    CHECK(w.rt.guiding() && w.io.said(Prompt::LocateFailed) == 2);
    w.run(7 * 60000);
    CHECK(!w.rt.guiding() && w.io.stop == 1 && w.has(";nav=0"));
    const unsigned n = w.io.said(Prompt::LocateFailed);
    w.run(600000);
    CHECK(w.io.said(Prompt::LocateFailed) == n && n <= 5);
  }
  {   // Bluetooth starts and stops for some tenths of a second: the vibration works after it, whatever was running
    for (uint32_t gap = 0; gap < 700; gap += 50) {
      W w(false, true);
      w.io.clock = &w.t;
      w.s.phoneConnected = true;
      w.s.keys = {true, false};
      w.run(1300);
      w.s.keys = {};
      w.run(100);
      w.rt.onAgentReply(ReadResult::Ok, "nav=start", false, w.t);
      uint8_t p[4];
      protocol::packBleCommand(protocol::BleCommand::Right, 1, p);   // a cue of the app is still running
      w.rt.onBleCommand(p, 4, w.t);
      w.run(gap + 10);
      w.run(1500);
      CHECK(w.rt.guiding() && w.io.bt == 1);
      w.io.felt.clear();
      w.sky = true;
      w.run(2100);
      w.route(kWay);
      w.walkTo(0, 80);
      CHECK(w.cues().find("rR") != std::string::npos);
      w.rt.onBleCommand(p, 4, w.t);
      w.stopKey();
      w.run(5000);
      CHECK(w.io.btOff == 1);
      w.io.felt.clear();
      w.chord();
      CHECK(!w.io.felt.empty());   // the SOS is felt
    }
  }
  {   // lost and off the way, a new one is on its way: the keys work at once, and the way is asked for again later
    W w;
    w.started();
    w.walkTo(0, 30);
    w.speed = 1.2;
    w.course = 270;
    for (int i = 0; i < 60 && w.io.routes.size() < 2; ++i) w.run(1000);
    w.speed = 0;
    CHECK(w.rt.readState() == ReadState::Routing);
    w.s.keys = {true, false};
    w.run(1300);
    CHECK(w.rt.readState() == ReadState::Listening && w.io.cancel >= 1);
    w.s.keys = {};
    w.run(100);
    w.rt.onAgentReply(ReadResult::Ok, "", true, w.t);
    w.run(50);
    CHECK(w.io.routes.size() == 2);
    w.rt.onPlaybackDone(w.t);
    w.run(2000);
    CHECK(w.rt.guiding() && w.io.routes.size() == 3 && w.io.routes[2]);
    W v;   // the first request too
    v.sky = true;
    v.answer("nav=start");
    v.run(1100);
    v.s.keys = {true, false};
    v.run(1300);
    CHECK(v.rt.readState() == ReadState::Listening);
    v.s.keys = {};
    v.run(100);
    v.rt.onAgentReply(ReadResult::Ok, "", false, v.t);
    v.run(3000);
    CHECK(v.rt.guiding() && v.io.routes.size() == 2 && !v.io.routes[1]);
  }
  {   // "did you fall?" is being asked when the way arrives: it is taken, but nobody talks into the question
    for (const bool ok : {true, false}) {
      W w;
      w.sky = true;
      w.answer("nav=start");
      w.run(1100);
      CHECK(w.rt.readState() == ReadState::Routing);
      w.fall();
      CHECK(w.rt.fall().state() == health::FallState::PreAlarm && w.rt.readState() == ReadState::Routing);
      const unsigned played = w.io.played;
      const size_t words = w.io.p.size();
      if (ok) w.route(kWay);
      else w.rt.onRoute(ReadResult::Ok, agent::NavStatus::Unavailable, nullptr, 0, true, w.t);
      CHECK(w.io.played == played && w.io.p.size() == words && w.rt.guiding());
      w.stopKey();   // "no": that is all this press does
    }
  }
  {   // the map service is down while off the way: said once, not every half minute
    W w;
    w.started();
    w.walkTo(0, 30);
    w.speed = 1.2;
    w.course = 270;
    const unsigned n = w.io.played;
    unsigned asked = 0;
    for (int i = 0; i < 240; ++i) {
      w.run(1000);
      if (w.rt.readState() != ReadState::Routing) continue;
      ++asked;
      w.rt.onRoute(ReadResult::Ok, agent::NavStatus::Unavailable, nullptr, 0, true, w.t);
      w.run(50);
      w.rt.onPlaybackDone(w.t);
    }
    CHECK(asked >= 4 && w.io.played == n + 1 && w.rt.guiding());
  }
  {   // an SOS that takes two minutes during the search: the search goes on after it, and nothing false is said
    W w;
    w.sky = true;
    w.answer("nav=start");
    w.run(1100);
    w.chord();
    w.run(60000);
    for (int i = 0; i < 40 && w.rt.sosState() != SosState::Idle; ++i) {
      w.rt.onSosResult(i < 3 ? agent::SosResult::Network : agent::SosResult::Sent, w.t);
      w.run(20000);
    }
    CHECK(w.rt.sosState() == SosState::Idle);
    w.run(3000);
    CHECK(w.rt.guiding() && w.io.said(Prompt::AgentNoLink) == 0 && w.io.said(Prompt::LocateFailed) == 0 && w.io.routes.size() >= 2);
  }
  {   // into the charging station: over
    W w;
    w.started();
    w.s.docked = true;
    w.run(4000);
    CHECK(!w.rt.guiding() && w.io.stop == 1);
    w.answer("nav=start");
    CHECK(!w.rt.guiding());
  }
  {   // the module watch has no receiver: Bluetooth on, the phone is asked every 20 s, told when it is over, Bluetooth off
    W w(false, true);
    CHECK(w.has(";nav=0") && w.has("gps=0"));
    w.answer("nav=start");
    CHECK(w.io.bt == 1 && w.io.start == 0 && w.io.wanted(1) == 0);
    w.run(4000);
    w.s.phoneConnected = true;
    w.run(100);
    CHECK(w.io.wanted(1) == 1);
    w.sky = true;
    w.run(1100);
    CHECK(w.io.routes.size() == 1);
    w.route(kWay);
    w.run(41000);
    CHECK(w.io.wanted(1) == 3);
    w.s.phoneConnected = false;   // lost and back: asked at once, Bluetooth was never off
    w.run(2000);
    w.s.phoneConnected = true;
    w.run(50);
    CHECK(w.io.wanted(1) == 4 && w.io.bt == 1);
    w.stopKey();
    CHECK(w.io.wanted(0) == 1 && w.io.btOff == 0);
    w.run(2500);
    CHECK(w.io.btOff == 1);
    w.s.phoneConnected = w.sky = false;
    w.answer("nav=start");
    CHECK(w.io.bt == 2);
    w.run(95000);
    CHECK(w.io.said(Prompt::LocateFailed) == 1 && w.io.btOff == 2);
  }
  {   // neither receiver nor phone: the server is told that it cannot (no nav key), and the action does nothing but say so
    W w(false, false);
    CHECK(!w.has("nav="));
    w.answer("nav=start");
    CHECK(!w.rt.guiding() && w.io.said(Prompt::LocateFailed) == 1);
    W v(false, true);
    v.io.has = false;   // Bluetooth did not start
    v.answer("nav=start");
    CHECK(!v.rt.guiding() && v.io.said(Prompt::LocateFailed) == 1 && v.io.btOff == 0);
  }
  {   // the longest device state keeps every key, the position too
    agent::DeviceState d;
    d.batteryMv = 4200, d.usb = d.low = d.quiet = d.fall = d.cloud = d.alerts = d.phone = d.gpsFix = d.clockValid = d.haveAnswer = d.mic = true;
    d.obstacle = 1, d.rateWpm = 300, d.volume = 2, d.contacts = 3, d.reminders = 4, d.fast = d.live = d.ringing = d.pulse = true;
    d.profile = 1, d.fw = "poc-0.6m.4294967295", d.wifiRssi = -127, d.soundMask = agent::kSoundMaskAll, d.nav = 1;
    d.heard = 13, d.heardAgeS = 600, d.locValid = true, d.latE7 = -899999999, d.lonE7 = -1799999999, d.accM = 65535, d.locAgeS = 3600;
    d.alarmCount = kAlarmSlots;
    for (auto& a : d.alarms) a = kAlarmMaxSpec;
    char o[agent::kStateCap];
    const size_t n = agent::formatDeviceState(d, o, sizeof o);
    std::printf("longest device state: %zu of %zu\n", n, sizeof o - 1);
    CHECK(std::strstr(o, ";nav=1") && std::strstr(o, ";loc=-89.999999,-179.999999,65535;lage=3600"));
  }
  {   // the phone's 18 bytes
    uint8_t b[18] = {1, 3};
    const auto put = [&b](size_t at, uint32_t v, int n) { for (int i = 0; i < n; ++i) b[at + size_t(i)] = uint8_t(v >> (8 * i)); };
    put(2, uint32_t(kLat), 4), put(6, uint32_t(-kLon), 4), put(10, 65, 2), put(12, 130, 2), put(14, 3599, 2);
    b[16] = 7;
    b[17] = protocol::bleChecksum(b, 17);
    protocol::PhonePosition q;
    CHECK(protocol::parsePhonePosition(b, 18, q) && q.latE7 == kLat && q.lonE7 == -kLon && q.accDm == 65 && q.speedCms == 130 &&
          q.courseDeci == 3599 && q.ageDs == 7 && q.speedValid && q.courseValid);
    CHECK(!protocol::parsePhonePosition(b, 17, q) && !protocol::parsePhonePosition(nullptr, 18, q));
    for (int i = 0; i < 18; ++i) {
      b[i] ^= 4;
      CHECK(!protocol::parsePhonePosition(b, 18, q));
      b[i] ^= 4;
    }
  }
  {   // packets made by the app (PhonePositionTest.java, thePacketHasTheBytesOfTheContract)
    const auto parse = [](const char* hex, protocol::PhonePosition& q) {
      uint8_t b[18];
      for (int i = 0; i < 18; ++i) {
        unsigned v = 0;
        std::sscanf(hex + 2 * i, "%2x", &v);
        b[i] = uint8_t(v);
      }
      return protocol::parsePhonePosition(b, 18, q);
    };
    protocol::PhonePosition q;
    CHECK(parse("01033abf75183ec44611530086009b0a04a2", q) && q.latE7 == 410369850 && q.lonE7 == 289850430 && q.accDm == 83 &&
          q.speedValid && q.speedCms == 134 && q.courseValid && q.courseDeci == 2715 && q.ageDs == 4);
    CHECK(parse("01005cddd1eb7960dea5ffff00000000ff82", q) && q.latE7 == -338567844 && q.lonE7 == -1512152967 && q.accDm == 65535 &&
          !q.speedValid && !q.courseValid && q.ageDs == 255);
  }
  std::printf("nav_flow_test: %u checks, %u failed\n", checks, bad);
  return bad != 0;
}
