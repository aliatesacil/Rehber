// Wristband stand-in for the phone-free end-to-end run (scripts/tests/e2e_telefonsuz.py).
// Every decision is made by the real firmware/poc/PocRuntime.h and AgentLink.h; this program only
// replaces the board: keys, time, the BLE setup characteristic, the mic's alarm detector input and the
// results of camera / network jobs come in as lines on stdin, and everything the runtime asks the
// hardware to do goes out as lines on stdout. The Python side does the real HTTP to the real server.
//
// stdin  (one command per line, answered by "ok"):
//   tick <ms>                     advance time in 10 ms steps with the current keys
//   keys <read> <stop>            0/1
//   setupframe <hex>              one write on the BLE SETUP characteristic
//   agent <result> <audio> <acts> onAgentReply (acts "-" = none)
//   preview <luma> | capture <ok> | answer <result> | played
//   sos <status>                  onSosResult from X-Sos-Status (or "network")
//   ping <n>                      onPingResult (link::Ping) for the link check after a setup
//   alarm <file.raw>              16 kHz s16le PCM through SoundAlertDetector, as PocMic does
//   state                         prints "state <X-Device-State>" and "settings <url> <token> <contacts>"
// stdout events:
//   listen | stoplisten <send> | previewreq | capture <read|look> | play <replay> | stopaudio | cancel
//   say <n> <text> | volume <v> | save <...> | sos <kind> | ble <event> <result> | watch <0|1> | earcon <hz> | ping
#include "../../firmware/poc/AgentLink.h"
#include "../../firmware/poc/PocRuntime.h"
#include "../../firmware/sensors/SoundAlertDetector.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

using namespace rehber;
using namespace rehber::poc;

namespace {
int16_t ads(float volts) {
  const float c = volts / 125e-6f;
  return int16_t(c > 32767 ? 32767 : c < 0 ? 0 : std::lround(c));
}
int16_t ladder(bool read, bool stop) {   // 10 k pull-up, READ 10 k, STOP 1 k, 3.3 V (EspCamBoard.h)
  if (!read && !stop) return ads(3.3f);
  const float r = read && stop ? 1.f / (1.f / 10000.f + 1.f / 1000.f) : read ? 10000.f : 1000.f;
  return ads(3.3f * r / (r + 10000.f));
}

struct SimIo final : PocIo {
  agent::StoredSettings* settings = nullptr;
  void motor(uint16_t) override {}
  void requestPreview() override { std::puts("previewreq"); }
  void requestCapture(const system::CapturePlan&, UploadTarget t) override {
    std::printf("capture %s\n", t == UploadTarget::Look ? "look" : "read");
  }
  void cancelRead() override { std::puts("cancel"); }
  void playAnswer(bool replay) override { std::printf("play %d\n", replay ? 1 : 0); }
  void stopAudio() override { std::puts("stopaudio"); }
  void prompt(Prompt p) override { std::printf("say %u %s\n", unsigned(p), promptText(p)); }
  void earcon(const system::EarconSpec& e) override { std::printf("earcon %u\n", unsigned(e.freqHz)); }
  void setVolume(system::VolumeLevel v) override { std::printf("volume %u\n", unsigned(v)); }
  void drumTo(float) override {}
  void drumStop() override {}
  void bleEvent(const uint8_t p[8]) override { std::printf("ble %u %u\n", unsigned(p[1]), unsigned(p[6])); }
  bool startListening() override { std::puts("listen"); return true; }
  void stopListening(bool send) override { std::printf("stoplisten %d\n", send ? 1 : 0); }
  void sendAgentText(const char* text) override { std::printf("agenttext %s\n", text); }
  void pingServer() override { std::puts("ping"); }   // the Python side does POST /v1/ping
  void sendSos(agent::SosKind k) override {
    // the body the sketch sends (PocCamera.cpp doSos): name and contacts from NVS, battery, position
    agent::SosRequest r;
    r.kind = k;
    r.settings = settings;
    r.profileApi = "yasli";
    r.batteryMv = 3880;
    r.locValid = true;
    r.latE7 = 410123456;
    r.lonE7 = 289765432;
    r.accM = 25;
    r.ageS = 3;
    char json[1024];
    agent::formatSosJson(r, json, sizeof json);
    std::printf("sos %s %s\n", agent::sosKindName(k), json);
  }
  void savePrefs(const PocPrefs& p) override {
    // the sketch writes these into the stored settings (NVS)
    settings->profile = uint8_t(p.profile);
    settings->fallMode = uint8_t(p.fallMode);
    settings->quiet = p.quiet;
    settings->volume = uint8_t(p.volume);
    settings->rateWpm = p.rateWpm;
    settings->obstacle = p.obstacle;
    settings->cloud = p.cloud;
    settings->soundWatch = p.soundWatch;
    std::printf("save profile=%u quiet=%d volume=%u rate=%u fall=%u cloud=%d alerts=%d\n", unsigned(p.profile), p.quiet,
                unsigned(p.volume), unsigned(p.rateWpm), unsigned(p.fallMode), p.cloud, p.soundWatch);
  }
  void setSoundWatch(bool on) override { std::printf("watch %d\n", on ? 1 : 0); }
};

std::vector<uint8_t> unhex(const std::string& h) {
  std::vector<uint8_t> out;
  for (size_t i = 0; i + 1 < h.size(); i += 2) out.push_back(uint8_t(std::strtoul(h.substr(i, 2).c_str(), nullptr, 16)));
  return out;
}
}  // namespace

int main(int argc, char** argv) {
  const bool noMic = argc > 1 && std::strcmp(argv[1], "nomic") == 0;   // today's v82 board
  std::setvbuf(stdout, nullptr, _IOLBF, 0);
  static agent::StoredSettings stored;   // a fresh wristband: nothing in NVS
  static agent::SetupAssembler assembler;
  static agent::SetupData parsed;
  static sensors::SoundAlertDetector detector;
  SimIo io;
  io.settings = &stored;
  PocRuntime rt(io);
  PocSensors s;
  PocConfig cfg;
  cfg.micPresent = !noMic;   // the voice PoC (REHBER_POC_VOICE=1) unless "nomic"
  cfg.provisioned = agent::serverConfigured(stored);
  uint32_t now = 1000;
  bool read = false, stop = false;
  s.cellMv = 3880;
  s.phoneConnected = false;   // phone-free from here on
  s.clockValid = true;
  s.hour24 = 14;
  s.minute = 35;
  rt.begin(now, cfg);

  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream in(line);
    std::string cmd;
    in >> cmd;
    if (cmd == "quit") break;
    if (cmd == "tick") {
      uint32_t ms = 0;
      in >> ms;
      for (uint32_t e = 0; e < ms; e += 10) {
        now += 10;
        s.keyFresh = true;
        s.keyRaw = ladder(read, stop);
        s.imuFresh = now % 20 == 0;
        s.azMg = 1000;
        s.cellFresh = now % 1000 == 0;
        // the sketch: WiFi associated and a server configured
        s.wifiReady = agent::serverConfigured(stored) && stored.wifiCount > 0;
        s.wifiRssi = -58;
        rt.step(now, s);
      }
    } else if (cmd == "keys") {
      int r = 0, st = 0;
      in >> r >> st;
      read = r != 0;
      stop = st != 0;
    } else if (cmd == "setupframe") {
      std::string hex;
      in >> hex;
      const std::vector<uint8_t> f = unhex(hex);
      const agent::SetupStep step = assembler.feed(f.data(), f.size());
      if (step == agent::SetupStep::Error) {
        rt.onSetupResult(assembler.error(), now);
      } else if (step == agent::SetupStep::Ready) {   // RehberPoc.ino handleSetup()
        agent::SetupCode c = rt.setupWindowOpen(now) ? agent::parseSetupBlob(assembler.blob(), assembler.size(), parsed)
                                                     : agent::SetupCode::WindowClosed;
        assembler.reset();
        if (c == agent::SetupCode::Ok) {
          agent::mergeSetup(stored, parsed);
          std::memset(static_cast<void*>(&parsed), 0, sizeof parsed);
          rt.applySettings(stored);
        }
        rt.onSetupResult(c, now);
      }
    } else if (cmd == "agent") {
      int result = 0, audio = 0;
      std::string acts;
      in >> result >> audio >> acts;
      rt.onAgentReply(ReadResult(result), acts == "-" ? nullptr : acts.c_str(), audio != 0, now);
    } else if (cmd == "preview") {
      int luma = 0;
      in >> luma;
      rt.onPreview(uint8_t(luma), now);
    } else if (cmd == "capture") {
      int ok = 0;
      in >> ok;
      rt.onCaptureDone(ok != 0, now);
    } else if (cmd == "answer") {
      int result = 0;
      in >> result;
      rt.onAnswer(ReadResult(result), now);
    } else if (cmd == "played") {
      rt.onPlaybackDone(now);
    } else if (cmd == "ping") {
      int p = 0;
      in >> p;
      rt.onPingResult(link::Ping(p), now);
    } else if (cmd == "sos") {
      std::string status;
      in >> status;
      rt.onSosResult(status == "network" ? agent::SosResult::Network : agent::parseSosStatus(status.c_str()), now);
    } else if (cmd == "alarm") {   // PocMic's reader task: 20 ms frames into the detector
      std::string path;
      in >> path;
      FILE* f = std::fopen(path.c_str(), "rb");
      int16_t frame[sensors::SoundAlertDetector::kFrameSamples];
      uint32_t t = now;
      while (f && std::fread(frame, sizeof frame, 1, f) == 1) {
        t += 20;
        const sensors::SoundAlertResult r = detector.processFrame(frame, sensors::SoundAlertDetector::kFrameSamples, t, false);
        if (r.alert != sensors::SoundAlert::None) rt.onSoundAlert(r.alert, now);
      }
      if (f) std::fclose(f);
    } else if (cmd == "state") {
      char st[240];
      rt.deviceState(st, sizeof st, "poc-0.6v");
      std::printf("state %s\n", st);
      std::printf("settings %s %s %u %u\n", stored.url[0] ? stored.url : "-", stored.token[0] ? stored.token : "-",
                  unsigned(stored.contactCount), unsigned(stored.wifiCount));
      std::printf("readstate %u sosstate %u\n", unsigned(rt.readState()), unsigned(rt.sosState()));
    }
    std::puts("ok");
  }
  return 0;
}
