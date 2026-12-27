// REHBER PoC firmware: AI-Thinker ESP32-CAM in the v82 case (mechanical/v82-poc-dilimlenmis).
// Thin hardware glue around firmware/poc/PocRuntime.h, which holds every decision and is tested
// on the host (tests/poc/poc_runtime_test.cpp). Pins come from firmware/poc/EspCamBoard.h:
//   GPIO14/15 I2C (ADS1115 0x48: keys + cell, MPU6050 0x68, MAX30102 0x57, VL53L1X 0x29 optional)
//   GPIO4 SG90 drum (LEDC 50 Hz)   GPIO12 ERM via BC337 (LEDC 20 kHz, <= 75 % duty)
//   GPIO2 PWM audio -> RC -> PAM8403   GPIO13 GPS NMEA in (UART2, 9600)
//   camera DVP/SCCB, PSRAM and UART0 (USB serial log) as on every AI-Thinker board.
// Voice PoC (REHBER_POC_VOICE=1, docs/architecture/TELEFONSUZ_AJAN.md section 2): no GPS; PDM microphone
// CLK GPIO13 / DATA GPIO12 (PocMic, shares I2S0 with the camera); the ERM on a DRV2605L at I2C 0x5A
// (PocHaptic). The phone is needed for the first setup only (BLE SETUP characteristic -> NVS, PocSettings);
// daily use is the keys and the push-to-talk agent on the server (PocCamera / PocNet jobs).
// Floor scan for broken glass (docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md): the runtime aims and poses the frames
// (MPU6050 gyro + accelerometer, camera mount from Config.h); this file stores them (PocCamera scan slots) and sends
// them to /v1/glass. Voice PoC: short acknowledgements and the haptic pointer's ticks are DRV2605L ROM effects.
// Board: esp32:esp32:esp32cam (core 3.3.2). Partitions: partitions.csv in this folder (huge_app with a 1280 KiB
// LittleFS for the prompt pack; app limit 2,752,512 bytes, although arduino-cli still prints 3 MB). Developer
// defaults: ConfigPrivate.h.
// 11 Dec 2026 (compiled and host-tested only, not run on hardware): MAX30102 low-duty IR bursts for wear detection
// and its die temperature for the comfort guard (firmware/health/Max30102Wear.h), MPU6050 die temperature, GGA HDOP
// accuracy, the load-masked battery estimate and SOS survival mode (camera parked), CPU clock 240/80 MHz from
// PocRuntime::cpuMhz(), the "ttfa:" Deney B line per read, and the vibration calibration (READ held at power-on).
// 16 Dec 2026 (compiled and host-tested only): the live look / panel guide loop (TELEFONSUZ_AJAN.md section 4.10: SVGA
// frames from PocCamera -> /v1/agent/live), the answer speed (NVS "spd", sent as "spd") and "forget" (drops the stored
// answer MP3).
#include <Arduino.h>
#include <WiFi.h>
#include <esp_bt.h>
#include <esp_heap_caps.h>
#include <esp_random.h>
#include <driver/gpio.h>
#include <esp_sleep.h>
#include <esp_sntp.h>
#include <sys/time.h>
#include <time.h>
#include "Config.h"
#include "../../health/Max30102Wear.h"
#include "../../health/PulseMeter.h"
#include "../../poc/BluetoothStart.h"
#include "../../poc/GnssReceiver.h"
#include "../../poc/ImuTemp.h"
#include "../../poc/NmeaTime.h"
#include "../../poc/PocRuntime.h"
#include "../../poc/RestSleep.h"
#include "../../poc/ServoDrum.h"
#include "PocAudio.h"
#include "PocBoard.h"
#include "PocBle.h"
#include "PocBus.h"
#include "PocCamera.h"
#include "PocHaptic.h"
#include "PocMic.h"
#include "PocNet.h"
#include "PocSettings.h"
#include "PocUpdate.h"
#include "Vl53l1x.h"

// setup() and the BLE setup merge run on the loop task (8 kB by default): parseSetupBlob / mergeSetup
// may build a 3.5 kB StoredSettings temporary.
SET_LOOP_TASK_STACK_SIZE(12 * 1024);

namespace board = poc_board;
namespace agent = rehber::poc::agent;
using rehber::poc::PocRuntime;
using rehber::poc::Prompt;
using rehber::poc::ReadResult;
using rehber::poc::ReadState;

// LEDC: channels 0..2 in the high-speed group, each on its own timer; the camera XCLK uses
// low-speed channel 7 / timer 3 (PocCamera.cpp). The voice PoC does not use CH_ERM.
constexpr uint8_t CH_SERVO = 0, CH_ERM = 1, CH_AUDIO = 2;
constexpr uint8_t CH_ERM_RIGHT = 0;   // two motors: the module watch has no servo, and channels 0 and 1 share the motor's timer
constexpr uint8_t SERVO_BITS = 16, ERM_BITS = 10;
constexpr uint32_t ERM_HZ = 20000;     // above hearing; the felt tone is the motor's own speed

poc_hw::Ads1115 ads;
#if REHBER_BOARD_V14
poc_hw::Lsm6ds3trc imu;
board::DockWire dockWire;
#else
poc_hw::Mpu6050 imu;
#endif
Vl53l1x tof;
poc_hw::Max30102Bus ppgBus;
rehber::health::Max30102Wear wearSensor(ppgBus);   // 4 Hz IR bursts + die temperature every 10 s
rehber::poc::ServoMap drumMap() {
  rehber::poc::ServoMap m;
  m.sign = REHBER_POC_DRUM_SIGN < 0 ? int8_t(-1) : int8_t(1);   // which way a positive drum angle turns (Config.h)
  return m;
}
rehber::poc::ServoDrum drum(drumMap());
uint16_t cellMv = 0;
float drumTarget = 0.0f;
uint32_t lastErmDuty = 0xFFFFFFFFu;
bool motorAtRight = false;   // two motors (REHBER_POC_TWO_MOTORS): the one that runs now

void servoWriteUs(uint16_t us) {
#if REHBER_BOARD_V13
  (void)us;   // no servo: the camera is fixed
  return;
#endif
  // 50 Hz period = 20000 us; 0 = no pulse (the idle servo neither buzzes nor holds current)
  ledcWriteChannel(CH_SERVO, us ? uint32_t(us) * ((1u << SERVO_BITS) - 1u) / 20000u : 0u);
}

uint8_t partsOk = 0;     // one bit per part that answered at boot (setup()); a new program must find the same ones
uint16_t motorNow = 0;   // the last drive: the chip does not sleep over a running motor

class Io final : public rehber::poc::PocIo {
 public:
  void motor(uint16_t drive) override {
    motorNow = drive;
#if REHBER_POC_DRV2605
    poc_haptic::setDrive(drive);   // the DRV2605L clamp holds the ERM at <= 3 V on any cell voltage
    poc_mic::setMotorActive(poc_haptic::active());   // the motor reaches the mic: no sound recognition over it
#else
    const uint16_t mv = cellMv >= 3000 ? cellMv : 4200;   // unknown / USB: assume a full cell (lowest duty cap)
    const uint32_t duty = uint32_t(rehber::poc::ermDutyPermille(drive, mv)) * ((1u << ERM_BITS) - 1u) / 1000u;
    if (duty != lastErmDuty) {
#if REHBER_POC_TWO_MOTORS
      ledcWriteChannel(motorAtRight ? CH_ERM_RIGHT : CH_ERM, duty);
#else
      ledcWriteChannel(CH_ERM, duty);
#endif
      lastErmDuty = duty;
    }
#if REHBER_POC_VOICE
    poc_mic::setMotorActive(duty > 0);   // the motor reaches the mic: no sound recognition over it
#endif
#endif
  }
#if REHBER_POC_TWO_MOTORS
  // One motor at a time: the cell and the load budget (LoadArbiter) are those of one.
  void motorAt(uint16_t drive, rehber::poc::MotorSpot where) override {
    const bool right = where == rehber::poc::MotorSpot::Right;
    if (right != motorAtRight) {
      motor(0);
      motorAtRight = right;
    }
    motor(drive);
  }
#endif
  void requestPreview() override;
  void requestCapture(const rehber::system::CapturePlan&, rehber::poc::UploadTarget target) override;
  void cancelRead() override { poc_cam::cancel(); }
  void playAnswer(bool replay) override { poc_audio::playAnswer(replay); }
  void stopAudio() override { poc_audio::stop(); }
  void prompt(Prompt p) override {
#if REHBER_POC_LOG
    if (p < Prompt::Num1 || p > Prompt::Num100) Serial.printf("[say] %s\n", rehber::poc::promptText(p));   // a pulse is not logged
#endif
    poc_audio::prompt(p);
  }
  void earcon(const rehber::system::EarconSpec& e) override { poc_audio::earcon(e); }
  void setVolume(rehber::system::VolumeLevel v) override { poc_audio::setVolume(v); }
  void drumTo(float deg) override {
#if REHBER_BOARD_V13
    (void)deg;
    return;
#endif
    if (fabsf(deg - drumTarget) < 0.5f) return;
    if (drum.moveTo(deg, micros())) drumTarget = deg;
  }
  void drumStop() override { drum.stop(micros()); }
  void bleEvent(const uint8_t p[8]) override { poc_ble::send(p); }
  bool bleAccepted() override { return poc_ble::accepted(); }
  bool tap(rehber::haptics::Tap t, uint16_t levelPermille) override {
#if REHBER_POC_DRV2605
    const bool played = poc_haptic::playTap(t, levelPermille);   // false without a working DRV2605L: the runtime pulses motor()
    poc_mic::setMotorActive(poc_haptic::active());
    return played;
#else
    (void)t;
    (void)levelPermille;
    return false;   // BC337 + ERM: no brake, the runtime's short fallback pulse it is
#endif
  }
  void requestScanFrame(uint8_t index) override;
  void sendGlassScan(uint8_t frames, const char* pose, const char* camera) override;
  void discardScan() override;
  bool startListening() override;
  uint8_t wakeLevels(uint16_t* out, uint8_t max) override { return poc_mic::wakeLevels(out, max); }
  void stopListening(bool send) override;
  void sendAgentText(const char* text) override;
  void sendSos(agent::SosKind kind) override { alert(kind, false); }
  void followSos(agent::SosKind kind) override { alert(kind, true); }
  void alert(agent::SosKind kind, bool follow);
#if REHBER_POC_GPS
  bool startLocate() override;
  void stopLocate() override;
#endif
#if REHBER_POC_PHONE_POS
  bool startPhonePosition() override;
  void stopPhonePosition() override;
#endif
  void requestRoute(const rehber::poc::walk::Fix& from, bool again) override;
#if REHBER_POC_PULSE
  bool startPulse() override;
  void stopPulse() override;
#endif
  void keepSos(uint32_t record) override;
  uint32_t newSosId() override { return esp_random(); }
  void savePrefs(const rehber::poc::PocPrefs& p) override;
  void saveAlarms(const rehber::poc::AlarmTable& t) override {
    if (!poc_settings::saveAlarms(t)) Serial.println("alarms: NVS write failed");
  }
  void keepReminders(const rehber::poc::agent::ReminderNote& n) override {
    if (!poc_settings::keepReminders(n)) Serial.println("reminders: NVS write failed");
  }
  void setSoundWatch(bool on) override;
  void setSoundMask(uint16_t mask) override { poc_mic::setSoundMask(mask); }   // NVS: savePrefs()
  void pingServer() override;
  bool startUpdate() override;
  void restart() override { poc_update::restart(partsOk); }
  void requestLiveFrame() override;
  void forgetAnswer() override { poc_audio::adoptAnswer(nullptr, 0); }   // zeroes and frees the stored MP3
};

bool trialAsked = false;   // trialStep(): our ping is on its way
Io io;
PocRuntime rt(io);
uint16_t hapticThresholdSaved = 0;   // NVS "hthr" as loaded / last written
rehber::poc::PocSensors sensors;
bool serverOk = false;           // stored settings name a server, a token and a CA
bool bleMode = false;            // setup / phone mode: Bluetooth on, camera off (setup()); else daily mode
bool agentFailPending = false;   // the recording could not be handed to the network task
bool scanFailPending = false;    // a scan frame / the glass upload could not be queued: the runtime hears "failed"
bool glassFailPending = false;
bool liveFailPending = false;    // a live frame could not be queued: the runtime hears "no frame"
bool routeFailPending = false;   // the question for the way could not be queued


// Request headers from the runtime's state now (built on the loop task, copied into the job).
poc_cam::Meta makeMeta() {
  poc_cam::Meta m{};
  snprintf(m.profile, sizeof m.profile, "%s", rehber::system::profileApiCode(rt.profileKind()));
  m.rateWpm = rt.speechRate();
  m.cloud = rt.cloudConsent();
  rt.deviceState(m.state, sizeof m.state, REHBER_FW_TAG);
  return m;
}

// ---------------- satellite receiver: position, and the time where there is no Wi-Fi (poc/GnssReceiver.h) ----------------
#if REHBER_POC_GPS
#if REHBER_BOARD_V14
HardwareSerial& gpsUart = Serial1;
constexpr uint32_t LOC_FRESH_MS = 60000;   // it sleeps between questions: a minute-old position still answers one
#else
HardwareSerial& gpsUart = Serial2;         // NEO-6M, always on; nothing is connected to its receive line
constexpr uint32_t LOC_FRESH_MS = 5000;
#endif
struct GpsPort final : rehber::poc::GnssPort {
  void send(const uint8_t* p, size_t n) override {
#if REHBER_BOARD_V14
    gpsUart.write(p, n);
#else
    (void)p;
    (void)n;
#endif
  }
} gpsPort;
rehber::poc::GnssReceiver gnss(gpsPort, REHBER_BOARD_V14 ? 3 : 1);
uint32_t lastGpsClockSet = 0;
bool gpsClockSet = false;

void gpsBegin(uint32_t now) {
#if REHBER_BOARD_V14
  gpsUart.begin(9600, SERIAL_8N1, board::GPS_RX, board::GPS_TX);   // GPS_TX is the BOOT pin: the UART keeps it high
  gnss.begin(now);                                                  // finds the receiver and puts it to sleep
#else
  gpsUart.begin(9600, SERIAL_8N1, board::GPS_RX, -1);
  gnss.begin(now);
  gnss.want(true, now);
#endif
}

void gpsStep(uint32_t now) {
  while (gpsUart.available()) {
    if (!gnss.feed(uint8_t(gpsUart.read()), now)) continue;
    const bool clockKnown = time(nullptr) > 1767225600;   // 2026-01-01
    if (clockKnown && gpsClockSet && now - lastGpsClockSet <= 600000u) continue;
    timeval tv{time_t(rehber::poc::unixSeconds(gnss.utc())), 0};
    settimeofday(&tv, nullptr);
    gpsClockSet = true;
    lastGpsClockSet = now;
  }
  gnss.step(now);
}

bool Io::startLocate() {
#if REHBER_BOARD_V14
  if (!gnss.present()) return false;
  gnss.want(true, millis());
#endif
  return true;
}

void Io::stopLocate() {
#if REHBER_BOARD_V14
  gnss.want(false, millis());
#endif
}
#endif

#if REHBER_POC_PHONE_POS
// ---------------- the phone's position, while the watch shows the way (YOL_TARIFI.md section 5) ----------------
uint32_t phonePosMs = 0;   // the last one; 0 = none

bool Io::startPhonePosition() {
  if (bleMode) return true;   // the setup mode has it already
  motor(0);                   // both wait for the Bluetooth host, some tenths of a second: no vibration may stand meanwhile
  logHeap("nav");
  const bool on = poc_ble::begin("Rehber PoC", true);
  logHeap("nav ble");
  return on;
}

void Io::stopPhonePosition() {
  motor(0);
  if (!bleMode) poc_ble::end();
  phonePosMs = 0;
  sensors.pos = rehber::poc::walk::Fix{};   // where the wearer was is nobody's business once the way is over
  sensors.latE7 = sensors.lonE7 = 0;
  sensors.accM = 0;
}

void phonePositionStep(uint32_t now) {
  rehber::protocol::PhonePosition q;
  if (poc_ble::popPosition(q) && q.ageDs <= 30 && rt.guiding()) {
    phonePosMs = now ? now : 1;
    sensors.posFresh = true;
    sensors.pos = rehber::poc::walk::Fix{q.latE7, q.lonE7, float(q.accDm) * 0.1f, q.speedValid && q.courseValid,
                                         float(q.speedCms) * 0.01f, float(q.courseDeci) * 0.1f};
    sensors.latE7 = q.latE7;
    sensors.lonE7 = q.lonE7;
    sensors.accM = uint16_t((q.accDm + 9u) / 10u);
  }
  // "ne kadar kaldı?" and an SOS on the way carry it too; it is gone when the way ends.
  sensors.locValid = phonePosMs && now - phonePosMs <= 30000u;
  sensors.locAgeS = sensors.locValid ? uint16_t((now - phonePosMs) / 1000u) : uint16_t(0);
}
#endif

void Io::requestRoute(const rehber::poc::walk::Fix& from, bool again) {
  const float acc = ceilf(from.accM);
  if (!poc_cam::requestRoute(from.latE7, from.lonE7, uint16_t(acc < 1.0f ? 1.0f : acc > 999.0f ? 999.0f : acc), again, makeMeta()))
    routeFailPending = true;
}

#if REHBER_POC_PULSE
// ---------------- pulse (health/PulseMeter.h; v14 board) ----------------
// The sensor sits behind two transistors that follow the amplifier's enable line, so that a broken one cannot hold the bus
// while the watch does anything else. 100 kHz while it is on: ~30 cm of thin wire to the back cover.
rehber::health::PulseMeter pulse(ppgBus);
bool pulseOn = false;

void pulseEnd() {
  pulseOn = false;
  pulse.stop();
  poc_audio::holdAmp(false);
  poc_hw::busSpeed(400000);
}

bool Io::startPulse() {
  poc_audio::holdAmp(true);
  delay(5);
  poc_hw::busSpeed(100000);
  pulseOn = pulse.begin(millis());
  if (!pulseOn) pulseEnd();
  return pulseOn;
}

void Io::stopPulse() {
  if (pulseOn) pulseEnd();
}

void pulseStep(uint32_t now) {
  sensors.pulseBpm = 0;
  sensors.pulseLost = false;
  if (!pulseOn) return;
  const float g = sqrtf(float(sensors.axMg) * sensors.axMg + float(sensors.ayMg) * sensors.ayMg +
                        float(sensors.azMg) * sensors.azMg) / 1000.0f;
  pulse.step(now, fabsf(g - 1.0f));
  sensors.pulseBpm = pulse.bpm();
  if (!pulse.lost()) return;
  sensors.pulseLost = true;
  pulseEnd();
  poc_hw::busRecover();
}
#endif

// ---------------- WiFi: up to 3 stored networks, tried in turn ----------------
bool wifiOn = false, wifiWas = false;
uint8_t wifiIdx = 0;
uint32_t wifiTryMs = 0;
// Why the last attempt failed (esp_wifi wifi_err_reason_t; 0 after an IP): the link check and "no connection"
// prompts tell a wrong password from a network that is not there (firmware/poc/LinkCheck.h). Written on the
// event task. ASSOC_LEAVE (8) is our own disconnect when the next stored network is tried: it says nothing.
volatile uint16_t wifiReason = 0;
bool wifiQuick = false;             // this try goes to the access point used before the rest, without a scan
volatile bool wifiAbsent = false;   // the network being tried is not in range (this attempt only)

void onWifiEvent(arduino_event_id_t e, arduino_event_info_t info) {
  if (e == ARDUINO_EVENT_WIFI_STA_GOT_IP) {
    wifiReason = 0;
    wifiAbsent = false;   // the core may have found it again by itself
  } else if (e == ARDUINO_EVENT_WIFI_STA_DISCONNECTED) {
    const uint16_t r = info.wifi_sta_disconnected.reason;
    wifiReason = rehber::poc::link::keepReason(wifiReason, r);
    if (r == WIFI_REASON_NO_AP_FOUND) wifiAbsent = true;
  }
}

void wifiConnect(uint8_t i, uint32_t now) {
  const agent::WifiNet& n = poc_settings::get().wifi[i];
  WiFi.begin(n.ssid, n.pass[0] ? n.pass : nullptr);
  WiFi.setTxPower(WIFI_POWER_13dBm);   // lower peak current on the 500 mA TPS7333 (v72 note)
  wifiAbsent = wifiQuick = false;
  wifiTryMs = now;
}

void wifiRadioOn() {
  if (wifiOn) return;
#if REHBER_POC_REST
  WiFi.persistent(false);             // on and off many times a day: our own NVS keeps the networks
#endif
  static bool events = false;
  if (!events) {
    WiFi.onEvent(onWifiEvent);
    events = true;
  }
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(true);                // modem sleep: required while BLE runs, and saves power
  WiFi.setAutoReconnect(true);
  wifiOn = true;
}

// Boot, or the phone changed the network list: start again with the first network.
void wifiStart(uint32_t now) {
  if (poc_settings::get().wifiCount == 0) {
    if (wifiOn) {
      WiFi.disconnect(true);
      WiFi.mode(WIFI_OFF);
      wifiOn = false;
    }
    return;
  }
  wifiRadioOn();
  wifiIdx = 0;
  wifiReason = 0;   // a new list: an old reason no longer applies
  wifiConnect(0, now);
}

// What the core's configTzTime() does, without its setenv("TZ") + tzset(): newlib's time zone code lives in IRAM on this
// chip and did not leave room for the microphone's I2S driver (README.md, "IRAM"). The system clock is UTC; the only
// local time this firmware needs is the hour and minute (NmeaTime.h localHourMinute, Turkey = UTC+3 all year).
void startSntp() {
  if (esp_sntp_enabled()) esp_sntp_stop();
  esp_sntp_setoperatingmode(ESP_SNTP_OPMODE_POLL);
  esp_sntp_setservername(0, "pool.ntp.org");
  esp_sntp_setservername(1, "time.cloudflare.com");
  esp_sntp_init();
}

#if REHBER_POC_REST
// ---------------- rest mode (poc/RestSleep.h; module watch) ----------------
rehber::poc::RestSleep rest;
rehber::poc::RestPhase restWas = rehber::poc::RestPhase::Awake;
volatile bool clockSet = false;       // the time server answered since Wi-Fi last came up
uint8_t apBssid[6] = {};
int32_t apChannel = 0;                // the access point before the rest: the first try goes straight to it, without a scan

void onClockSet(struct timeval*) { clockSet = true; }

void wifiRest() {
  apChannel = 0;
  if (WiFi.status() == WL_CONNECTED && WiFi.BSSID()) {
    memcpy(apBssid, WiFi.BSSID(), sizeof apBssid);
    apChannel = WiFi.channel();
  }
  if (esp_sntp_enabled()) esp_sntp_stop();
  poc_net::expectLink(UINT32_MAX);   // a request made in the step that ends the rest waits too; restStep() sets the limit
  WiFi.mode(WIFI_OFF);
  wifiOn = wifiWas = false;
}

void wifiWake(uint32_t now) {
  if (wifiOn || !poc_settings::get().wifiCount) return;
  wifiRadioOn();
  clockSet = false;
  wifiReason = 0;
  if (!apChannel) {
    wifiConnect(wifiIdx, now);
    return;
  }
  const agent::WifiNet& net = poc_settings::get().wifi[wifiIdx];
  WiFi.begin(net.ssid, net.pass[0] ? net.pass : nullptr, apChannel, apBssid);
  WiFi.setTxPower(WIFI_POWER_13dBm);
  wifiAbsent = false;
  wifiTryMs = now;
  wifiQuick = true;
}
#endif

void wifiStep(uint32_t now) {
  const bool up = wifiOn && WiFi.status() == WL_CONNECTED;
  if (up && !wifiWas) startSntp();
  wifiWas = up;
  if (!wifiOn) return;
  if (up) {
    wifiTryMs = now;
    return;
  }
  const uint8_t n = poc_settings::get().wifiCount;
  if (n && rehber::poc::link::tryNextNetwork(now - wifiTryMs, wifiAbsent, wifiQuick ? 2 : n)) {
    if (!wifiQuick) wifiIdx = uint8_t((wifiIdx + 1u) % n);   // the access point moved: the same network again, with a scan
    wifiConnect(wifiIdx, now);
  }
}

// ---------------- Io: phone-free additions ----------------
// Sound watch ("alarm dinle"): the mic keeps I2S0 between reads; a camera job takes it back.
bool soundWatchWanted = false;
bool wokenByName = false;   // the question being started follows "Rehber" (Io::startListening)
uint32_t lastCameraUseMs = 0;

void releaseMicForCamera() {
  lastCameraUseMs = millis();
  if (REHBER_BOARD_V13 || !poc_mic::watching() || poc_mic::capturing()) return;   // V13: they do not share a peripheral
  poc_mic::suspendForCamera();
  if (!poc_mic::recording()) poc_cam::resumeAfterMic();   // the camera comes back before the frame
}

void Io::requestPreview() {
  releaseMicForCamera();
  poc_cam::requestPreview();
}

void Io::requestCapture(const rehber::system::CapturePlan& plan, rehber::poc::UploadTarget target) {
  releaseMicForCamera();
  const bool lowLight = plan.aid == rehber::system::CaptureAid::HoldSteady ||
                        plan.aid == rehber::system::CaptureAid::LedPulse;
  poc_cam::requestCapture(target, makeMeta(), lowLight, plan.ledPermille > 0);
}

void Io::requestScanFrame(uint8_t index) {
  releaseMicForCamera();   // the same I2S0 rule as a read (the LoadArbiter has already stilled motor and drum)
  if (!poc_cam::requestScanFrame(index)) scanFailPending = true;
}

void Io::sendGlassScan(uint8_t frames, const char* pose, const char* camera) {
  if (!poc_cam::requestGlass(frames, pose, camera, makeMeta())) glassFailPending = true;
}

void Io::requestLiveFrame() {
  releaseMicForCamera();   // the same I2S0 rule as a read
  if (!poc_cam::requestLive(makeMeta())) liveFailPending = true;
}

void Io::discardScan() {
  scanFailPending = glassFailPending = false;
  poc_cam::discardScan();
}

bool Io::startListening() {
  if (!poc_mic::present()) return false;
  // Watching already: the open channel is used as it is. Otherwise I2S0 belongs to the camera until it is down.
  if (!poc_mic::recording() && !poc_cam::pauseForMic(300)) return false;
  if (poc_mic::start(wokenByName)) return true;
  if (!poc_mic::recording()) poc_cam::resumeAfterMic();
  return false;
}

void Io::sendAgentText(const char* text) {
  if (!poc_cam::requestAgentText(text, makeMeta())) agentFailPending = true;   // queue full: the runtime hears "failed"
}

void Io::setSoundWatch(bool on) {
  soundWatchWanted = on && poc_mic::canWatch();   // no recognition buffers: never pause the camera for it
  if (soundWatchWanted || !poc_mic::watching()) return;
  poc_mic::watchStop();
  if (!poc_mic::recording()) poc_cam::resumeAfterMic();
}

// Alarms heard on the wrist go to the runtime; the watch comes back when the runtime says the camera can spare I2S0
// (idle and rested, or between two live-look frames: PocRuntime::soundWatchMayResume) and the camera task is idle.
// The next camera job takes it back (releaseMicForCamera).
void soundWatchStep(uint32_t now) {
  rehber::sensors::SoundAlert a;
  while (poc_mic::pollAlert(a)) rt.onSoundAlert(a, now);
  if (poc_mic::pollWake()) {
    wokenByName = true;
    rt.onWakeWord(now);
    wokenByName = false;
  }
  if (!soundWatchWanted || poc_mic::recording()) return;
  if (!rt.soundWatchMayResume(now, now - lastCameraUseMs) || !poc_cam::idle()) return;
  if (!poc_cam::pauseForMic(20)) return;
  if (!poc_mic::watchStart()) poc_cam::resumeAfterMic();
}

void Io::stopListening(bool send) {
  size_t len = 0;
  uint8_t* pcm = poc_mic::stop(len);   // I2S0 is free (and reset) again
  if (send && pcm && len) {
    // With the sound watch on, the channel stays open: the camera waits for the next camera job.
    if (!poc_cam::requestAgent(pcm, len, makeMeta(), poc_mic::recording())) agentFailPending = true;
    return;
  }
  if (pcm) {
    memset(pcm, 0, len);
    heap_caps_free(pcm);
  }
  if (!poc_mic::recording()) poc_cam::resumeAfterMic();   // only once I2S0 is really free
  if (send) agentFailPending = true;
}

// Link check after a setup: POST /v1/ping on the network task. A full job queue gives no result; the runtime's
// own deadline then reports the server as unreachable.
void Io::pingServer() { poc_cam::requestPing(makeMeta()); }
bool Io::startUpdate() { return poc_update::available() && poc_cam::requestUpdate(makeMeta()); }

void Io::alert(agent::SosKind kind, bool follow) {
  poc_cam::SosInfo s{};
  s.follow = follow;
  s.request = rt.sosRequest();
  s.id = rt.sosId();
  s.kind = kind;
  s.usb = rt.usbPowered();
  s.batteryMv = s.usb ? 0 : cellMv;
#if REHBER_POC_GPS
  const rehber::poc::GnssPosition& at = gnss.position();   // up to an hour old: the message says how old
  s.locValid = at.have;
  if (at.have) {
    s.latE7 = at.latE7;
    s.lonE7 = at.lonE7;
    s.accM = at.accM;
    s.ageS = uint16_t(at.ageMs(millis()) / 1000u);
  }
#elif REHBER_POC_PHONE_POS
  s.locValid = sensors.locValid;   // only while the watch shows the way
  s.latE7 = sensors.latE7;
  s.lonE7 = sensors.lonE7;
  s.accM = sensors.accM;
  s.ageS = sensors.locAgeS;
#endif
  poc_cam::requestSos(s, makeMeta());
}

void Io::keepSos(uint32_t record) {
  if (!poc_settings::keepSos(record)) Serial.println("sos: NVS write failed");   // the SOS itself still goes out
}

void Io::savePrefs(const rehber::poc::PocPrefs& p) {
  poc_settings::Settings& s = poc_settings::get();
  poc_settings::lock();
  s.profile = uint8_t(p.profile);
  s.fallMode = uint8_t(p.fallMode);
  s.quiet = p.quiet ? 1 : 0;
  s.volume = uint8_t(p.volume);
  s.rateWpm = p.rateWpm;
  s.obstacle = p.obstacle ? 1 : 0;
  s.cloud = p.cloud ? 1 : 0;
  s.wrist = uint8_t(p.wrist);
  s.soundWatch = p.soundWatch ? 1 : 0;
  poc_settings::unlock();
  poc_settings::setSoundMask(p.soundMask);   // own NVS key, outside StoredSettings
  poc_settings::setFastAnswers(p.fastAnswers);   // own NVS key "spd", outside StoredSettings
  if (!poc_settings::savePrefs()) Serial.println("prefs: NVS write failed");
  if (p.hapticThresholdPermille && p.hapticThresholdPermille != hapticThresholdSaved) {   // own key "hthr"
    if (poc_settings::saveHapticThreshold(p.hapticThresholdPermille)) hapticThresholdSaved = p.hapticThresholdPermille;
    else Serial.println("prefs: haptic threshold NVS write failed");
  }
}

// ---------------- sensors ----------------
bool adsPending = false, bootKeyHeld = false;
uint32_t adsStartMs = 0, lastCellMs = 0, lastImuMs = 0, lastRssiMs = 0, lastCaseTempMs = 0, lastChipTempMs = 0;
constexpr int16_t KEY_IDLE_RAW = 26400;   // ADS1115 count of the ladder at 3.3 V (no key)
#if !REHBER_BOARD_V13
rehber::poc::espcam::AdcWatch adsWatch;
#endif

#if REHBER_BOARD_V13
rehber::poc::KeyPair keysNow() {   // a key pulls its pin to GND
  return {digitalRead(board::KEY_READ) == LOW, digitalRead(board::KEY_STOP) == LOW};
}
#endif

void readSensors(uint32_t now) {
  sensors.keyFresh = sensors.imuFresh = sensors.tofFresh = sensors.cellFresh = sensors.wearFresh = sensors.posFresh = false;
#if REHBER_BOARD_V13
  if (bootKeyHeld && !keysNow().read && !keysNow().stop) bootKeyHeld = false;   // as below: not a key press as well
  sensors.keysDirect = true;
  sensors.keys = bootKeyHeld ? rehber::poc::KeyPair{} : keysNow();
  sensors.keyFresh = true;
#if REHBER_BOARD_V14
  dockWire.sample(uint16_t(analogReadMilliVolts(board::DOCK)), now);
  sensors.docked = dockWire.docked();
  sensors.chargeDone = dockWire.full();
#else
  sensors.docked = digitalRead(board::DOCK) == HIGH;
#endif
  if (now - lastCellMs >= 1000) {
    lastCellMs = now;
    cellMv = board::cellMilliVolts(analogReadMilliVolts(board::CELL));
    sensors.cellMv = cellMv;
    sensors.cellFresh = true;
  }
#else
  const auto ask = adsWatch.step(now);
  if (ask != rehber::poc::espcam::AdcStep::Fine) {
    if (ask == rehber::poc::espcam::AdcStep::FreeBus) Serial.printf("ads: silent, bus freed %d\n", poc_hw::busRecover());
    ads.begin();
    adsPending = false;
  }
  if (adsWatch.lost()) {
    sensors.keyRaw = KEY_IDLE_RAW;
    sensors.keyFresh = true;
  }
  if (ads.ok()) {
    if (adsPending && now - adsStartMs >= 2) {
      int16_t v = 0;
      if (ads.result(v)) {
        adsWatch.answered();
        if (ads.channel() == board::ADS_KEYS) {
          // STOP held at power-on asked for the setup window, READ for the vibration calibration; that press is not
          // a key press as well.
          if (bootKeyHeld && board::classifyAds(v) == rehber::poc::Key::None) bootKeyHeld = false;
          sensors.keyRaw = bootKeyHeld ? KEY_IDLE_RAW : v;
          sensors.keyFresh = true;
        } else {
          cellMv = board::cellMilliVolts(v);
          sensors.cellMv = cellMv;
          sensors.cellFresh = true;
        }
        adsPending = false;
      } else if (now - adsStartMs > 20) {
        adsPending = false;
      }
    }
    if (!adsPending) {
      const bool cell = now - lastCellMs >= 1000;
      if (cell) lastCellMs = now;
      adsPending = ads.start(cell ? board::ADS_CELL : board::ADS_KEYS);
      adsStartMs = now;
    }
  }
#endif
  if (imu.ok() && now - lastImuMs >= 20) {
    lastImuMs = now;
    poc_hw::ImuReading r;
    if (imu.read(r)) {
      sensors.axMg = r.axMg;
      sensors.ayMg = r.ayMg;
      sensors.azMg = r.azMg;
      sensors.gyroDps = r.gyroDps;
      sensors.gxDps = r.gxDps;
      sensors.gyDps = r.gyDps;
      sensors.gzDps = r.gzDps;
      sensors.imuTempC = r.tempC;
#if !REHBER_BOARD_V14   // its IMU has no usable temperature
      if (rehber::poc::imuTempKnown(imu.whoAmI())) {
        sensors.caseTempC = r.tempC;
        lastCaseTempMs = now;
      }
#endif
      sensors.imuFresh = true;
    }
    static uint8_t misses = 0;
    misses = sensors.imuFresh ? 0 : uint8_t(misses + 1);
    if (misses >= 25) {   // half a second of silence, and with it no fall detection
      misses = 0;
#if REHBER_BOARD_V14
      Serial.printf("i2c: stuck, freed %d\n", poc_hw::busRecover());   // a part holds the bus
#else
      Serial.printf("imu: silent, set up again %d\n", imu.configure());   // a supply dip put it to sleep
#endif
    }
  }
#if REHBER_POC_PULSE
  pulseStep(now);
#endif
  // MAX30102: one short IR burst every 250 ms (non-blocking), die temperature every 10 s. Lost = always worn.
  if (wearSensor.ok() && wearSensor.poll(now)) {
    sensors.wearFresh = true;
    sensors.wearIr = wearSensor.ir();
  }
  sensors.wearSensor = REHBER_POC_WEAR_GATE && wearSensor.ok();   // Config.h: 0 = always worn, as before
  sensors.skinTempC = wearSensor.ok() && wearSensor.tempValid() && now - wearSensor.tempMs() <= 30000u
                          ? wearSensor.tempC()
                          : NAN;
  if (now - lastCaseTempMs > 30000u) sensors.caseTempC = NAN;   // neither: the camera rests by the clock (PocRuntime.h)
#if CONFIG_IDF_TARGET_ESP32S3
  if (now - lastChipTempMs >= 5000 && (!resting() || rt.coolingDown())) {   // inside the processor; its driver's error is 1 degC from -10 to 80
    lastChipTempMs = now;
    sensors.chipTempC = temperatureRead();
  }
#endif
  if (tof.ok()) {
    bool ready = false;
    if (tof.dataReady(ready) && ready) {
      uint16_t mm = 0;
      uint8_t reg = 0;
      if (tof.read(mm, reg)) {
        sensors.tof = rehber::sensors::TofSample{mm, rehber::sensors::vl53l1xUldStatus(reg)};
        sensors.tofFresh = true;
      }
      tof.clearInterrupt();
    }
  }
  const bool wifiUp = wifiOn && WiFi.status() == WL_CONNECTED;
  sensors.micFresh = poc_mic::level(sensors.micLevel);
  sensors.wifiReady = serverOk && wifiUp;
  const uint32_t server = agent::serverMark(poc_settings::get().url), heard = poc_net::sosIdServer();
  if (heard == server || heard == agent::kNoSosIds) poc_settings::keepSosIdServer(heard);   // not one of the server before a new set-up
  sensors.sosIds = poc_settings::sosIdServer() == server;
#if REHBER_POC_REST
  sensors.wifiJoining = serverOk && !wifiUp && (rest.phase() != rehber::poc::RestPhase::Awake || rest.joining(now));
#endif
  sensors.wifiFail = wifiUp ? rehber::poc::link::WifiFail::None : rehber::poc::link::wifiFailFromReason(wifiReason);
  if (!wifiUp) {
    sensors.wifiRssi = 0;
  } else if (now - lastRssiMs >= 1000) {
    lastRssiMs = now;
    const int32_t rssi = WiFi.RSSI();
    sensors.wifiRssi = int8_t(rssi < -127 ? -127 : rssi > -1 ? -1 : rssi);
  }
  sensors.phoneConnected = poc_ble::connected();
#if REHBER_POC_GPS
  const rehber::poc::GnssPosition& at = gnss.position();
  sensors.gpsFix = sensors.locValid = at.fresh(now, LOC_FRESH_MS);
  if (sensors.locValid) {
    sensors.latE7 = at.latE7;
    sensors.lonE7 = at.lonE7;
    sensors.accM = at.accM;
    sensors.locAgeS = uint16_t(at.ageMs(now) / 1000u);
  }
  static uint32_t posMs = 0;
  if (at.have && at.atMs != posMs) {   // a new one: the walking route follows it
    posMs = at.atMs;
    sensors.posFresh = true;
    sensors.pos = rehber::poc::walk::Fix{at.latE7, at.lonE7, float(at.accM), at.moving, float(at.speedCms) * 0.01f,
                                         float(at.courseDeci) * 0.1f};
  }
#elif REHBER_POC_PHONE_POS
  phonePositionStep(now);
#endif
  const time_t t = time(nullptr);
  sensors.clockValid = t > 1767225600;
  if (sensors.clockValid) rehber::poc::localHourMinute(int64_t(t), sensors.hour24, sensors.minute);
  sensors.localMin = sensors.clockValid ? rehber::poc::localMinutes(int64_t(t)) : 0;   // the alarm clock
  sensors.drumMoving = drum.motion().moving();
  sensors.audioBusy = poc_audio::busy();
  sensors.netBusy = poc_cam::busy();   // a camera / network job: the cell is loaded (CellGauge.h)
}

void handleCameraResults(uint32_t now) {
  poc_cam::Result r;
  while (poc_cam::poll(r)) {
    switch (r.kind) {
      case poc_cam::ResultKind::Preview: rt.onPreview(r.luma, now); break;
      case poc_cam::ResultKind::CaptureDone: rt.onCaptureDone(r.ok, now); break;
      case poc_cam::ResultKind::Answer:
        if (rt.readState() == ReadState::Uploading) {
          if (r.mp3) poc_audio::adoptAnswer(r.mp3, r.mp3Len);
          rt.onAnswer(r.mp3 ? r.answer : (r.answer == ReadResult::Ok ? ReadResult::Memory : r.answer), now,
                      r.actions[0] ? r.actions : nullptr);   // a look's "dir=N"
        } else if (r.mp3) {
          heap_caps_free(r.mp3);   // stopped or timed out meanwhile
        }
        break;
      case poc_cam::ResultKind::AgentReply:
        if (rt.readState() == ReadState::AgentWait) {
          if (r.mp3) poc_audio::adoptAnswer(r.mp3, r.mp3Len);
          rt.onAgentReply(r.answer, r.actions, r.mp3 != nullptr, now, r.asksHelp);
        } else if (r.mp3) {
          heap_caps_free(r.mp3);
        }
        break;
      case poc_cam::ResultKind::Sos: rt.onSosResult(r.sos, now, r.sosRequest); break;
      case poc_cam::ResultKind::Ping:
        if (poc_update::onTrial()) {
          if (r.ping == rehber::poc::link::Ping::Ok) poc_update::serverAnswered();
          if (trialAsked) {   // our own question, not the link check's
            trialAsked = false;
            break;
          }
        }
        rt.onPingResult(r.ping, now);
        break;
      case poc_cam::ResultKind::Update: rt.onUpdateResult(r.ok, now); break;
      case poc_cam::ResultKind::Route: {
        const bool waited = rt.readState() == ReadState::Routing;
        if (waited && r.mp3) poc_audio::adoptAnswer(r.mp3, r.mp3Len);
        else if (r.mp3) heap_caps_free(r.mp3);
        if (waited) rt.onRoute(r.answer, r.nav, r.route, r.routeLen, r.mp3 != nullptr, now);
        if (r.route) {
          memset(r.route, 0, r.routeLen);   // the way holds where the wearer is and goes
          heap_caps_free(r.route);
        }
        break;
      }
      case poc_cam::ResultKind::LiveFrame: rt.onLiveFrame(r.ok, now); break;
      case poc_cam::ResultKind::Live:
        if (rt.readState() == ReadState::LiveUpload) {
          const bool audio = r.answer == ReadResult::Ok && r.mp3;
          if (audio) poc_audio::adoptAnswer(r.mp3, r.mp3Len);   // played (not in quiet mode) and kept for 2 x READ
          else if (r.mp3) heap_caps_free(r.mp3);
          rt.onLiveReply(r.answer, r.live, r.urgent, r.nextMs, r.actions[0] ? r.actions : nullptr, audio, now);
        } else if (r.mp3) {
          heap_caps_free(r.mp3);   // stopped, paused or timed out meanwhile
        }
        break;
      case poc_cam::ResultKind::ScanFrame: rt.onScanFrame(r.ok, now); break;
      case poc_cam::ResultKind::Glass:
        if (rt.readState() == ReadState::GlassUpload) {
          const bool audio = r.answer == ReadResult::Ok && r.mp3;
          if (audio) poc_audio::adoptAnswer(r.mp3, r.mp3Len);   // played (not in quiet mode) and kept for 2 x READ
          else if (r.mp3) heap_caps_free(r.mp3);
          rt.onGlassResult(r.answer, r.glass, r.targets[0] ? r.targets : nullptr, audio, now);
        } else if (r.mp3) {
          heap_caps_free(r.mp3);
        }
        break;
    }
  }
  if (agentFailPending) {
    agentFailPending = false;
    if (rt.readState() == ReadState::AgentWait) rt.onAgentReply(ReadResult::Memory, nullptr, false, now);
  }
  if (scanFailPending) {   // the runtime ignores it unless a frame is outstanding
    scanFailPending = false;
    rt.onScanFrame(false, now);
  }
  if (liveFailPending) {   // the runtime ignores it unless a live frame is outstanding
    liveFailPending = false;
    rt.onLiveFrame(false, now);
  }
  if (routeFailPending) {
    routeFailPending = false;
    rt.onRoute(ReadResult::Memory, agent::NavStatus::Unknown, nullptr, 0, false, now);
  }
  if (glassFailPending) {
    glassFailPending = false;
    poc_cam::discardScan();   // never sent: the runtime's failure path does not discard, so the frames go here
    rt.onGlassResult(ReadResult::Memory, agent::GlassStatus::Unavailable, nullptr, false, now);
  }
}

// ---------------- BLE first setup (TELEFONSUZ_AJAN.md section 3) ----------------
agent::SetupData setupData;   // 3.5 kB: static, not on the loop stack

void handleSetup(uint32_t now) {
  agent::SetupCode code = agent::SetupCode::Ok;
  const poc_ble::SetupEvent ev = poc_ble::popSetup(code);
  if (ev == poc_ble::SetupEvent::None) return;
  if (ev == poc_ble::SetupEvent::Error) {
    rt.onSetupResult(code, now);
    return;
  }
  const uint8_t* blob = nullptr;
  size_t len = 0;
  if (!poc_ble::lockSetupBlob(blob, len)) {   // a new BEGIN replaced the finished transfer
    rt.onSetupResult(agent::SetupCode::Frame, now);
    return;
  }
  code = rt.setupWindowOpen(now) ? agent::parseSetupBlob(blob, len, setupData) : agent::SetupCode::WindowClosed;
  poc_ble::unlockSetupBlob();
  if (code != agent::SetupCode::Ok) {
    rt.onSetupResult(code, now);
    return;
  }
  poc_settings::Settings& st = poc_settings::get();
  const bool factoryReset = (setupData.present & agent::kFactoryReset) != 0;
  const bool wifiChanged = (setupData.present & agent::kHasWifi) || factoryReset;
  poc_settings::lock();
  agent::mergeSetup(st, setupData);
  poc_settings::unlock();
  memset(static_cast<void*>(&setupData), 0, sizeof setupData);   // passwords, token
  const bool saved = factoryReset ? poc_settings::resetAndSave() : poc_settings::save();
  if (factoryReset) {   // and the wearer's data in memory: alarms, reminders, last answer, vibration threshold
    rt.eraseWearer(now);
    hapticThresholdSaved = 0;
  }
  serverOk = agent::serverConfigured(st);
  rt.applySettings(st);   // live even if NVS failed: the phone is told (Storage) and may send again
  if (factoryReset) {   // kept outside StoredSettings (own NVS keys)
    rt.setSoundMask(agent::kSoundMaskDefault);
    rt.setFastAnswers(false);
  }
  if (wifiChanged) wifiStart(now);
  Serial.printf("setup: %s, wifi %u, server %d, contacts %u, profile %u\n", saved ? "saved" : "NVS write FAILED",
                unsigned(st.wifiCount), serverOk, unsigned(st.contactCount), unsigned(st.profile));
  rt.onSetupResult(saved ? agent::SetupCode::Ok : agent::SetupCode::Storage, now);
}

// ---------------- power: CPU clock and the SOS survival mode ----------------
// PocRuntime::cpuMhz() asks for 80 MHz when idle 2 min, off the wrist, hot or in survival mode, and 240 at the first
// key, wrist motion or job. setCpuFrequencyMhz() keeps APB at 80 MHz for 80..240 MHz, so LEDC (servo, ERM, audio PWM),
// the audio timer, I2C, UART and Wi-Fi keep their clocks; it is linked already (Arduino sets F_CPU with it at boot),
// so this costs no IRAM. Automatic light sleep is not possible with this core: its prebuilt IDF has CONFIG_PM_ENABLE
// off (and so no tickless idle), so esp_pm_configure() is not available. Bluetooth (setup mode) keeps the boot clock.
uint16_t cpuNow = 240;   // REHBER_POC_DFS: Config.h
bool survivalOn = false, heatOff = false;

void powerStep() {
#if REHBER_POC_DFS
  const uint16_t want = rt.cpuMhz();
  if (!bleMode && want != cpuNow && setCpuFrequencyMhz(want)) {
    cpuNow = want;
#if REHBER_POC_LOG
    Serial.printf("power: cpu %u MHz\n", unsigned(cpuNow));
#endif
  }
#endif
  // A camera that only waits still streams, and warms the case: while it has to rest it is off (as soon as nothing uses it).
  // On the module watch it is off whenever nothing needs a picture (PocRuntime cameraHoldMs).
  const bool heat = rt.cameraOff() && (heatOff || rt.cameraIdle());
  if (heat != heatOff && !rt.survival() && !resting() && !(heat && rt.holdCamera())) {
    if (heat && !poc_cam::park(20, true)) return;    // a frame grab holds the camera: next pass
    if (!heat) poc_cam::unpark();
    heatOff = heat;
    Serial.printf("power: camera %s\n", heat ? "off, it rests" : "on again");
  }
  const bool surv = rt.survival();
  if (surv == survivalOn) return;
  if (surv) {
    if (!poc_cam::park(20)) return;            // a frame grab holds the camera: next pass
    if (wifiOn) WiFi.setSleep(WIFI_PS_MAX_MODEM);   // the radio wakes less often; the SOS still goes out
  } else {
    if (!heatOff) poc_cam::unpark();
    if (wifiOn) WiFi.setSleep(true);
  }
  survivalOn = surv;
  Serial.printf("power: survival mode %s\n", surv ? "on (camera parked)" : "off");
}

// The first start of a new program (PocUpdate.h): ask the server every 30 s until it is kept or left again.
void trialStep(uint32_t now) {
  static uint32_t askedMs = 0;
  if (!poc_update::onTrial()) return;
  const bool quiet = rt.quietMs(now) >= 10000 && rt.mayRestart(now);
  if (wifiWas && quiet && !trialAsked && uint32_t(now - askedMs) >= 30000) {
    askedMs = now;
    trialAsked = poc_cam::requestPing(makeMeta());
  }
  if (!poc_update::step(now, partsOk, quiet)) return;
  rt.beforeRestart(now);
  poc_update::goBack();
}

#if REHBER_POC_REST
void restSetup() {
  // Both keys end a slice when pressed, the station when the watch is put into it. The pins keep their setting asleep.
  for (const uint8_t p : {board::KEY_READ, board::KEY_STOP}) gpio_wakeup_enable(gpio_num_t(p), GPIO_INTR_LOW_LEVEL);
#if REHBER_BOARD_V14
  for (const uint8_t p : board::CAMERA_PINS) gpio_sleep_sel_dis(gpio_num_t(p));   // off and held low, see PocCamera.cpp
#else   // v14: the station's voltage is no logic level while it charges; it is measured after every slice
  gpio_wakeup_enable(gpio_num_t(board::DOCK), GPIO_INTR_HIGH_LEVEL);
#endif
  for (const uint8_t p : board::USED) gpio_sleep_sel_dis(gpio_num_t(p));
  esp_sleep_enable_gpio_wakeup();
  esp_sntp_set_time_sync_notification_cb(onClockSet);
}

bool resting() { return restWas != rehber::poc::RestPhase::Awake; }

// After rt.step(). Everything that sounds, vibrates or sends is work to the runtime, so a rest never cuts it off; the
// checks before the slice cover what this same pass has just started.
void restStep(uint32_t now) {
  using rehber::poc::RestPhase;
#if ARDUINO_USB_MODE && ARDUINO_USB_CDC_ON_BOOT
  const bool bench = HWCDC::isPlugged();   // a computer on the USB port: stay awake, or its serial line drops
#else
  const bool bench = false;
#endif
#if REHBER_POC_GPS
  const bool listening = !gnss.asleep();   // its bytes would be lost, and it must be seen to fall asleep
#else
  const bool listening = false;
#endif
  const RestPhase p = rest.step(now, rt.quietMs(now), !bleMode && !bench && !listening && !poc_update::onTrial() && rt.restAllowed(), rt.minutesToAlarm(),
                                wifiOn && clockSet, rt.idleMs(), rt.moving(now));
  if (p != restWas) {
    if (p == RestPhase::Rest) {
      wifiRest();
    } else {
      wifiWake(now);
      if (survivalOn && wifiOn) WiFi.setSleep(WIFI_PS_MAX_MODEM);
    }
    if (p == RestPhase::Awake) {
      poc_net::expectLink(rest.config().joinMs);
      if (!survivalOn && !heatOff) poc_cam::unpark();
    }
    restWas = p;
  }
  if (p == RestPhase::Awake || !rest.sliceMs() || rt.moving(now)) return;
  if (!poc_cam::off() && !poc_cam::park(20)) return;   // a frame grab holds the camera: next pass
  if (poc_audio::busy() || poc_cam::busy() || motorNow) return;
#if !REHBER_BOARD_V14   // the change ends a slice, not the level that is there anyway (in the station it never slept)
  gpio_wakeup_enable(gpio_num_t(board::DOCK), sensors.docked ? GPIO_INTR_LOW_LEVEL : GPIO_INTR_HIGH_LEVEL);
#endif
  esp_sleep_enable_timer_wakeup(uint64_t(rest.sliceMs()) * 1000u);
  esp_light_sleep_start();
}
#else
constexpr bool resting() { return false; }
#endif

// ---------------- Deney B: one "ttfa:" line per camera read (format: firmware/esp32/RehberPoc/README.md) ----------------
#if REHBER_POC_LOG
uint32_t traceCount = 0;
uint16_t readMinMv = 0;   // lowest cell reading while a read ran (0 = none)

long traceRel(const rehber::poc::ReadTrace& t, uint32_t at, uint32_t from) {
  // a moment of this read: not before `from`, not after the read ended (+50 ms for the audio ring's rounding)
  if (!at || int32_t(at - from) < 0 || int32_t(at - (t.doneMs + 50u)) > 0) return -1;
  return long(at - t.pressMs);
}

void traceStep() {
  if (rt.readState() != ReadState::Idle && cellMv >= 2500 && (!readMinMv || cellMv < readMinMv)) readMinMv = cellMv;
  rehber::poc::ReadTrace t;
  if (!rt.takeReadTrace(t)) return;
  const float skin = sensors.skinTempC;
  Serial.printf("ttfa: n=%lu res=%u tgt=%s dim=%d key=%d press=%lu ack=%ld cap=%ld sent=%ld head=%ld reply=%ld audio=%ld "
                "voice=%ld total=%ld mv=%u mv_min=%u pct=%d cpu=%u skin=%.1f\n",
                (unsigned long)++traceCount, unsigned(t.result), t.target == rehber::poc::UploadTarget::Look ? "look" : "read",
                t.dim, t.fromKey, (unsigned long)t.pressMs, traceRel(t, t.startMs, t.pressMs),
                traceRel(t, t.captureMs, t.startMs), traceRel(t, poc_net::lastSentMs(), t.captureMs ? t.captureMs : t.doneMs + 1u),
                traceRel(t, poc_net::lastHeadMs(), t.captureMs ? t.captureMs : t.doneMs + 1u),
                traceRel(t, t.answerMs, t.startMs), traceRel(t, poc_audio::answerStartMs(), t.answerMs ? t.answerMs : t.doneMs + 1u),
                traceRel(t, poc_audio::answerVoiceMs(), t.answerMs ? t.answerMs : t.doneMs + 1u),
                traceRel(t, t.doneMs, t.pressMs), unsigned(rt.cellRestMv()), unsigned(readMinMv), int(rt.cellPercent()),
                unsigned(cpuNow), std::isfinite(skin) ? double(skin) : -1.0);
  readMinMv = 0;
}
#endif

// ---------------- setup / loop ----------------
uint32_t lastStepMs = 0, lastServoMs = 0, lastLogMs = 0, lastSoundLogMs = 0;

#if REHBER_POC_DRV2605
// DRV2605L start. LRA build: the chip's auto-calibration is stored in NVS (PocSettings "hcal": layout 1, then
// A_CAL_COMP, A_CAL_BEMF, FEEDBACK), so it vibrates ~1.2 s for calibration only on the first boot, or when the stored
// values no longer fit; a new good result replaces the stored one.
bool hapticBegin() {
#if REHBER_POC_HAPTIC_LRA
  constexpr uint8_t kCalLayout = 1;
  uint8_t b[4] = {};
  poc_haptic::Cal stored;
  const bool have = poc_settings::loadHapticCal(b, sizeof b) && b[0] == kCalLayout;
  if (have) {
    stored.compensation = b[1];
    stored.backEmf = b[2];
    stored.feedback = b[3];
    stored.ok = true;
  }
  const bool ok = poc_haptic::begin(have ? &stored : nullptr);
  const poc_haptic::Cal& c = poc_haptic::cal();
  const bool changed = !have || c.compensation != stored.compensation || c.backEmf != stored.backEmf ||
                       c.feedback != stored.feedback;
  bool saved = false;
  if (ok && c.ok && changed) {
    const uint8_t out[4] = {kCalLayout, c.compensation, c.backEmf, c.feedback};
    saved = poc_settings::saveHapticCal(out, sizeof out);
  }
  const char* how = !ok        ? "-"
                    : !c.ok     ? "not stored, again next boot"
                    : !changed  ? "from NVS"
                    : saved     ? "new, saved"
                                : "new, NVS write FAILED";
  Serial.printf("haptic: LRA %s, cal %s comp 0x%02X bemf 0x%02X feedback 0x%02X (%s)\n", ok ? "ok" : "absent",
                c.ok ? "ok" : "default", c.compensation, c.backEmf, c.feedback, how);
  return ok;
#else
  return poc_haptic::begin();
#endif
}
#endif

// A key held while the wristband is switched on: STOP opens the BLE setup window (TELEFONSUZ_AJAN.md 3.3), READ
// starts the vibration calibration (PocRuntime, PerceptionStaircase).
rehber::poc::Key keyHeldAtBoot() {
  uint8_t stops = 0, reads = 0;
#if REHBER_BOARD_V13
  for (int i = 0; i < 5; ++i, delay(13)) {
    const rehber::poc::KeyPair k = keysNow();
    stops += k.stop;
    reads += k.read && !k.stop;
  }
#else
  for (int i = 0; i < 5; ++i) {
    int16_t v = 0;
    if (ads.start(board::ADS_KEYS)) {
      delay(3);   // 860 SPS: one conversion takes ~1.2 ms
      if (ads.result(v)) {
        const rehber::poc::Key k = board::classifyAds(v);
        stops += k == rehber::poc::Key::Stop;
        reads += k == rehber::poc::Key::Read;
      }
    }
    delay(10);
  }
#endif
  return stops >= 4 ? rehber::poc::Key::Stop : reads >= 4 ? rehber::poc::Key::Read : rehber::poc::Key::None;
}

// Boot diagnostics: internal RAM before each subsystem takes its share (Bluedroid needs a large block; 10 Dec 2026
// the first run on a board crashed inside BLE init when it was short).
void logHeap(const char* where) {
  Serial.printf("heap %-6s internal free %u largest %u, psram free %u\n", where,
                unsigned(heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT)),
                unsigned(heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT)),
                unsigned(heap_caps_get_free_size(MALLOC_CAP_SPIRAM)));
  Serial.flush();   // a crash right after must not eat the line
}

void setup() {
#if REHBER_BOARD_V13
  pinMode(board::KEY_READ, INPUT_PULLUP);
  pinMode(board::KEY_STOP, INPUT_PULLUP);
#if REHBER_BOARD_V14
  pinMode(board::DOCK, INPUT);   // the divider pulls it down
#else
  pinMode(board::DOCK, INPUT_PULLDOWN);
#endif
  pinMode(board::LIGHT, OUTPUT);
  digitalWrite(board::LIGHT, LOW);
#if REHBER_BOARD_V14
  pinMode(board::CAM_PWR, OUTPUT);
  digitalWrite(board::CAM_PWR, LOW);
  pinMode(board::IMU_INT, INPUT);
  analogSetPinAttenuation(board::CELL, ADC_6db);   // at most 1.4 V there: the finer range
#else
  ledcAttachChannel(board::MOTOR, ERM_HZ, ERM_BITS, CH_ERM);
  ledcWriteChannel(CH_ERM, 0);
#if REHBER_POC_TWO_MOTORS
  ledcAttachChannel(board::MOTOR_RIGHT, ERM_HZ, ERM_BITS, CH_ERM_RIGHT);
  ledcWriteChannel(CH_ERM_RIGHT, 0);
#endif
#endif
#elif REHBER_POC_VOICE
  // GPIO12 is the mic's DATA input (MTDI strapping pin, held low by its 10 k); no clock on GPIO13 yet.
  pinMode(board::voice::MIC_DATA, INPUT);
  pinMode(board::voice::MIC_CLK, OUTPUT);
  digitalWrite(board::voice::MIC_CLK, LOW);
#else
  // GPIO12 is the MTDI strapping pin (10 k to GND on the board): drive it low at once.
  ledcAttachChannel(board::ERM, ERM_HZ, ERM_BITS, CH_ERM);
  ledcWriteChannel(CH_ERM, 0);
#endif
  Serial.begin(115200);
#if !REHBER_BOARD_V13
  ledcAttachChannel(board::SERVO, 50, SERVO_BITS, CH_SERVO);
  servoWriteUs(drum.pulseForDeg(0));   // the servo's position is unknown after power-up: home it
  delay(600);
  servoWriteUs(0);
#endif

  const uint8_t nvsGroups = poc_settings::begin();
  const poc_settings::Settings& st = poc_settings::get();
  serverOk = agent::serverConfigured(st);

  logHeap("boot");
#if REHBER_BOARD_V14
  const bool busOk = poc_hw::busBegin(board::I2C_SDA, board::I2C_SCL, 400000);   // first: the sound task shares its lock
  const bool audioOk = poc_audio::begin(board::I2S_DOUT, CH_AUDIO);
#else
  const bool audioOk = poc_audio::begin(board::AUDIO, CH_AUDIO);
  const bool busOk = poc_hw::busBegin(board::I2C_SDA, board::I2C_SCL, 400000);
#endif
#if REHBER_BOARD_V13
  const bool adsOk = true;   // the chip's own ADC and pins
#else
  const bool adsOk = busOk && ads.begin();
#endif
  const bool imuOk = busOk && imu.begin();
  const rehber::poc::Key bootKey = adsOk ? keyHeldAtBoot() : rehber::poc::Key::None;
  const bool setupAtBoot = bootKey == rehber::poc::Key::Stop;
  const bool calibAtBoot = bootKey == rehber::poc::Key::Read;
  bootKeyHeld = setupAtBoot || calibAtBoot;
  // Two modes: camera, Bluetooth and Wi-Fi do not fit into the ESP32's internal RAM together (first run on hardware,
  // 10 Dec 2026: ~57 KB camera + ~46 KB Bluedroid left 24 KB, and Wi-Fi could not create its task).
  //   daily (Wi-Fi and server stored): camera + Wi-Fi; Bluetooth never starts and its reserved RAM goes back to the heap;
  //   setup / phone (nothing stored, STOP held at boot, or a setup asked for before a restart): Bluetooth + Wi-Fi, no
  //   camera (the link check needs no camera, and without Wi-Fi the phone's camera reads).
  const bool setupBoot = poc_settings::takeSetupBoot();
  const bool configured = serverOk && st.wifiCount > 0;
  const auto plan = rehber::poc::bluetoothStart(configured, setupAtBoot || setupBoot, poc_ble::hangs());
  if (plan.refused) poc_ble::keepHangs(0);   // switched off and on, it is tried again
  bleMode = plan.on || !configured;
#if REHBER_POC_BLE && !REHBER_POC_PHONE_POS   // for good, until a restart: not where the walking route needs Bluetooth later
  if (!bleMode) esp_bt_controller_mem_release(ESP_BT_MODE_BTDM);
#endif
  bool tofOk = false;
#if REHBER_POC_OBSTACLE
  tofOk = busOk && tof.begin(Vl53l1x::Mode::Long, 33, 50) && tof.start();   // 20 Hz, long range
#endif
#if REHBER_POC_PULSE
  const bool pulseOk = busOk && io.startPulse();   // is it there? The measurement itself waits for the question
  io.stopPulse();
#else
  const bool pulseOk = false;
#endif
  const bool ppg = !REHBER_BOARD_V13 && busOk && wearSensor.begin();   // a MAX3010x (PART_ID 0x15), shut down until its first burst
#if REHBER_POC_DRV2605
  const bool hapticOk = busOk && hapticBegin();
#else
  const bool hapticOk = true;            // LEDC and a transistor
#endif
#if REHBER_POC_VOICE
  const bool micOk = poc_mic::begin();   // before the camera: the probe needs I2S0
#else
  const bool micOk = false;
#endif
  logHeap("pre-cam");
  const bool camOk = poc_cam::begin(!bleMode);
  logHeap("cam");
#if REHBER_POC_BLE
  const bool bleOk = plan.on && poc_ble::begin("Rehber PoC");
#else
  const bool bleOk = false;
#endif
  logHeap("ble");
  wifiStart(millis());
  logHeap("wifi");
#if REHBER_POC_GPS
  gpsBegin(millis());
#endif

  rehber::poc::PocConfig cfg;
  cfg.profile = rehber::system::UserProfileKind(st.profile <= 3 ? st.profile : 1);
  cfg.fallMode = rehber::poc::FallMode(st.fallMode <= 2 ? st.fallMode : 0);
  cfg.tofPresent = tofOk;
  cfg.obstacleWanted = st.obstacle != 0;
  cfg.gpsPresent = REHBER_POC_GPS;
  cfg.twoMotors = REHBER_POC_TWO_MOTORS;
  cfg.phonePosition = REHBER_POC_PHONE_POS && REHBER_POC_BLE && !plan.refused;
  cfg.pulsePresent = pulseOk;
  cfg.micPresent = micOk;
  cfg.provisioned = serverOk;
  cfg.wifiCount = st.wifiCount;
  cfg.setupAtBoot = setupAtBoot || setupBoot || plan.refused;
  cfg.setupLink = !plan.refused && (!bleMode || bleOk);   // (the daily mode restarts into Bluetooth when the setup is asked for)
  cfg.contacts = st.contactCount;
  cfg.quiet = st.quiet != 0;
  cfg.volume = st.volume <= 2 ? int8_t(st.volume) : int8_t(-1);
  cfg.rateWpm = st.rateWpm;
  cfg.cloudConsent = st.cloud != 0;
  cfg.keptSos = poc_settings::keptSos();
  poc_settings::loadAlarms(cfg.alarms);
  poc_settings::takeReminders(cfg.keptReminders);
  cfg.soundWatch = st.soundWatch != 0;
  cfg.soundMask = poc_settings::soundMask();
  cfg.fastAnswers = poc_settings::fastAnswers();
  cfg.wrist = st.wrist ? rehber::system::WristSide::Right : rehber::system::WristSide::Left;
  cfg.readAngleDeg = float(REHBER_POC_READ_ANGLE);
  cfg.tofAxis = REHBER_IMU_TOF_AXIS;
  cfg.tofAxisSign = REHBER_IMU_TOF_SIGN;
  cfg.armControl = REHBER_POC_ARM_CONTROL;
  cfg.wakeWord = REHBER_POC_WAKE_WORD;
  cfg.hasCaptureLed = REHBER_BOARD_V13;
  cfg.chargeWatch = REHBER_BOARD_V13 && !REHBER_BOARD_V14;
#if REHBER_BOARD_V13 && !REHBER_BOARD_V14
  rehber::poc::closedCase(cfg);   // starting values from the heat calculation, renewed after the heating test
#endif
#if REHBER_POC_DRV2605
  cfg.hapticEffects = poc_haptic::ok();   // DRV2605L ROM taps (the v82 BC337 ERM has none: fallback pulses)
#endif
  cfg.calibrateAtBoot = calibAtBoot;
  hapticThresholdSaved = poc_settings::loadHapticThreshold();
  cfg.hapticThresholdPermille = hapticThresholdSaved;
  cfg.camMount.opticalAxis = rehber::sensors::Vec3f{REHBER_CAM_OPTICAL_AXIS};
  cfg.camMount.imageRight = rehber::sensors::Vec3f{REHBER_CAM_IMAGE_RIGHT};
  cfg.camMount.drumAxis = rehber::sensors::Vec3f{REHBER_CAM_DRUM_AXIS};
  cfg.camMount.hfovDeg = float(REHBER_CAM_HFOV_DEG);
  cfg.camMount.vfovDeg = float(REHBER_CAM_VFOV_DEG);
  cfg.glassDrumDeg = float(REHBER_POC_GLASS_DRUM_DEG);
  cfg.glassHeightCm = uint16_t(REHBER_POC_GLASS_HEIGHT_CM);
  rt.begin(millis(), cfg);
  partsOk = uint8_t(audioOk | busOk << 1 | adsOk << 2 | imuOk << 3 | tofOk << 4 | camOk << 5 | hapticOk << 6 | micOk << 7);
  poc_update::begin(millis());
  Serial.printf("REHBER PoC %s: audio %d, i2c %d, ads %d, imu %d (who 0x%02X), tof %d, max3010x %d, camera %d, ble %d, "
                "haptic %d, mic %d, pulse %d, clips %d, psram %u, reset %d\n",   // esp_reset_reason_t: README
                REHBER_FW_TAG, audioOk, busOk, adsOk, imuOk, imu.whoAmI(), tofOk, ppg, camOk, bleOk, hapticOk, micOk, pulseOk,
                poc_audio::clipsAvailable(), unsigned(ESP.getPsramSize()), int(esp_reset_reason()));
#if !REHBER_BOARD_V14
  if (imuOk && imu.accelConfig() != rehber::poc::kAccelConfig)
    Serial.printf("imu: stays at +/-%u g, a fall impact may clip\n", rehber::poc::accelRangeG(imu.accelConfig()));
#endif
  Serial.printf("settings: %u NVS groups, wifi %u, server %d, contacts %u, setup window at boot %d, haptic threshold %u%s\n",
                unsigned(nvsGroups), unsigned(st.wifiCount), serverOk, unsigned(st.contactCount),
                setupAtBoot || !serverOk, unsigned(hapticThresholdSaved), calibAtBoot ? ", calibration" : "");
#if REHBER_POC_REST
  restSetup();
#endif
  cpuNow = uint16_t(getCpuFrequencyMhz());
  lastStepMs = lastServoMs = lastLogMs = millis();
}

// Mode changes go through a restart (setup()): there is internal RAM for Bluetooth or for the camera, not both. The runtime
// says when it is safe: a fall that is being counted down lives in memory only and would end without a word.
void modeStep(uint32_t now) {
  static bool setupAsked = false;   // stays asked when an alarm outlasts the window
  if (!bleMode && rt.setupWindowOpen(now)) setupAsked = true;
  // the setup worked (a failed link check reopens the window) or its window ran out: daily mode, with the camera
  const bool setupOver = bleMode && serverOk && poc_settings::get().wifiCount > 0 && !rt.setupWindowOpen(now);
  if (!setupAsked && !setupOver) return;
  if (poc_audio::busy() || !rt.mayRestart(now)) return;
  if (setupAsked) poc_settings::setSetupBoot();   // "kurulum kipini aç" or the menu: the phone needs Bluetooth
  Serial.println(setupAsked ? "mode: setup asked, restarting with Bluetooth" : "mode: setup over, restarting into daily mode");
  rt.beforeRestart(now);
  delay(100);
  ESP.restart();
}

void loop() {
  const uint32_t now = millis();
  uint8_t cmd[4];
  while (poc_ble::popCommand(cmd)) rt.onBleCommand(cmd, 4, now);
  handleSetup(now);
  handleCameraResults(now);
  soundWatchStep(now);
  if (poc_audio::takeAnswerDone()) rt.onPlaybackDone(now);
#if REHBER_POC_GPS
  gpsStep(now);
#endif
  wifiStep(now);

  if (now - lastStepMs >= 10) {
    lastStepMs = now;
    readSensors(now);
    rt.step(now, sensors);
    if (sensors.imuFresh && rt.attitude().biasLearned()) {   // the raw rate carries up to +-20 deg/s of offset
      const rehber::sensors::Vec3f b = rt.attitude().gyroBiasDps();
      const float x = sensors.gxDps - b.x, y = sensors.gyDps - b.y, z = sensors.gzDps - b.z;
      poc_cam::noteMotion(sqrtf(x * x + y * y + z * z));
    }
    modeStep(now);
    powerStep();
    trialStep(now);
#if REHBER_POC_LOG
    traceStep();
#endif
#if REHBER_POC_REST
    restStep(now);
#endif
  }
  if (now - lastServoMs >= 20) {   // one servo frame (50 Hz)
    lastServoMs = now;
    servoWriteUs(drum.frame(micros()));
  }
#if REHBER_POC_LOG
  if (now - lastLogMs >= 1000 && !resting()) {
    lastLogMs = now;
    const auto& o = rt.obstacle();
    Serial.printf("cell %u mV%s | read %u sos %u | wifi %d (%d dBm) ble %d gps %d loc %d | pitch %.0f walk %d | tof %s %u mm%s "
                  "supp %u\n",
                  cellMv, rt.lowBattery() ? " LOW" : "", unsigned(rt.readState()), unsigned(rt.sosState()),
                  sensors.wifiReady, int(sensors.wifiRssi), sensors.phoneConnected, sensors.gpsFix, sensors.locValid,
                  double(rt.pitchDeg()), rt.walking(), rehber::sensors::obstacleZoneName(o.zone), o.filteredMm,
                  o.headHeight ? " head" : "", unsigned(o.suppressed));
    // the 11 Dec 2026 additions on their own line, so the line above stays as the bench scripts know it
    const rehber::health::WearState ws = rt.wearState();
    const rehber::sensors::Vec3f gb = rt.attitude().gyroBiasDps();
    Serial.printf("pwr: rest %u mV %d%%%s | cpu %u | wear %s ir %lu | skin %.1f C | imu %.1f C chip %.1f C%s bias %.2f %.2f %.2f | "
                  "gps sats %u acc %u m\n",
                  unsigned(rt.cellRestMv()), int(rt.cellPercent()), rt.survival() ? " SURVIVAL" : "", unsigned(cpuNow),
                  !sensors.wearSensor ? "-" : ws == rehber::health::WearState::OnWrist ? "on" : ws == rehber::health::WearState::OffWrist ? "off" : "?",
                  (unsigned long)sensors.wearIr, std::isfinite(sensors.skinTempC) ? double(sensors.skinTempC) : -1.0,
                  std::isfinite(sensors.imuTempC) ? double(sensors.imuTempC) : -1.0,
                  std::isfinite(sensors.chipTempC) ? double(sensors.chipTempC) : -1.0, rt.cameraResting() ? " REST" : "",
                  double(gb.x), double(gb.y), double(gb.z), unsigned(
#if REHBER_POC_GPS
                  gnss.satellites()
#else
                  0
#endif
                  ), unsigned(sensors.accM));
  }
#if REHBER_POC_VOICE
  if (poc_mic::watching() && now - lastSoundLogMs >= 10000) {   // sound recognition cost, for the bench
    lastSoundLogMs = now;
    const poc_mic::SoundStats st = poc_mic::soundStats();
    Serial.printf("snd: mask %03x windows %u classified %u skipped %u dropped %u | classify %u us (max %u) wake max %u us%s\n",
                  unsigned(rt.soundMask()), unsigned(st.windows), unsigned(st.classified), unsigned(st.skipped),
                  unsigned(st.dropped), unsigned(st.lastUs), unsigned(st.maxUs), unsigned(st.wakeMaxUs), st.model ? "" : " | rules only");
  }
#endif
#endif
  delay(1);
}
