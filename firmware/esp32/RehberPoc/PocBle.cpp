#include "PocBle.h"
#include <esp_bt.h>
#include <esp_heap_caps.h>
#include "Config.h"
#if REHBER_POC_BLE
#include <BLE2902.h>
#include <BLEDevice.h>
#include <BLESecurity.h>
#include <BLEServer.h>
#if defined(CONFIG_NIMBLE_ENABLED)
#include <Preferences.h>
#include <esp_task_wdt.h>
#endif
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/semphr.h>

namespace poc_ble {
namespace {
namespace agent = rehber::poc::agent;
const char* kService = "b87a0000-1e75-4bd0-a6f5-2d7b739a1000";
const char* kCmd = "b87a0001-1e75-4bd0-a6f5-2d7b739a1000";
const char* kEvent = "b87a0002-1e75-4bd0-a6f5-2d7b739a1000";
const char* kSetup = "b87a0003-1e75-4bd0-a6f5-2d7b739a1000";
#if REHBER_POC_PHONE_POS
const char* kLoc = "b87a0004-1e75-4bd0-a6f5-2d7b739a1000";
#endif
constexpr uint8_t kEvReady = 0x40, kEvError = 0x80;
QueueHandle_t rx_ = nullptr;
QueueHandle_t setupQ_ = nullptr;      // kEvReady, or kEvError | SetupCode
QueueHandle_t locQ_ = nullptr;        // one place: a newer position replaces the one that was not read
volatile bool ending_ = false;        // end(): a link that closes now is not to start the advertising again
SemaphoreHandle_t setupMtx_ = nullptr;
agent::SetupAssembler setup_;         // 3 kB blob buffer; guarded by setupMtx_
BLECharacteristic* event_ = nullptr;
volatile bool accepted_ = false;      // the last notification left

// Who asked for events. A link alone is nobody: any phone in range may open one.
#if defined(CONFIG_NIMBLE_ENABLED)
// The stack keeps the 0x2902 descriptor itself, and BLE2902 is no help: its value there is always "on". What counts is the
// SUBSCRIBE event (also given again when a bonded phone comes back) and that link's encryption at the moment of asking.
volatile uint16_t sub_ = BLE_HS_CONN_HANDLE_NONE;
bool up_ = false;                     // the stack runs
BLECharacteristic* made_[4] = {};     // what end() has to free: the library forgets them with its server
void forgetPhone() { sub_ = BLE_HS_CONN_HANDLE_NONE; }

// On the street (begin(..., true)) only a phone that was paired before may write, listen or stay: pairing here asks nobody,
// and a passer-by's "position" would turn the wearer the wrong way. A watch that never had a phone takes the first one.
// Known by its identity address, which a determined attacker can copy: "Just Works" promises no more. NOT TRIED ON A BOARD.
bool knownOnly_ = false;
ble_addr_t known_[CONFIG_BT_NIMBLE_MAX_BONDS];
int knownN_ = 0;
bool stranger(const ble_gap_conn_desc* d) {
  if (!knownOnly_ || knownN_ == 0) return false;
  for (int i = 0; i < knownN_; ++i)
    if (ble_addr_cmp(&known_[i], &d->peer_id_addr) == 0) return false;
  return true;
}
class AuthCb : public BLESecurityCallbacks {
  void onAuthenticationComplete(ble_gap_conn_desc* d) override {   // the link's encryption changed
    if (!d->sec_state.encrypted) return;
    if (stranger(d)) {
      ble_store_util_delete_peer(&d->peer_id_addr);   // else it would be "paired before" the next time
      ble_gap_terminate(d->conn_handle, BLE_ERR_REM_USER_CONN_TERM);
      Serial.println("ble: unknown phone refused");
    } else if (knownOnly_ && knownN_ == 0) {
      known_[knownN_++] = d->peer_id_addr;
    }
  }
};
AuthCb authCb_;
struct WriteCb : BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* c, ble_gap_conn_desc* d) override {
    if (!stranger(d)) onWrite(c);
  }
  void onWrite(BLECharacteristic*) override = 0;
};
#else
using WriteCb = BLECharacteristicCallbacks;
BLE2902* ccc_ = nullptr;              // its write asks for encryption, but its value outlives the link
volatile bool link_ = false;
void forgetPhone() {
  link_ = false;
  if (ccc_) ccc_->setNotifications(false);   // the library puts it back for a bonded phone after the encryption
}
#endif

class ServerCb : public BLEServerCallbacks {
  void onConnect(BLEServer*) override {
    forgetPhone();
#if !defined(CONFIG_NIMBLE_ENABLED)
    link_ = true;
#endif
  }
  void onDisconnect(BLEServer* s) override {
    forgetPhone();
    if (!ending_) s->startAdvertising();
  }
};

class EventCb : public BLECharacteristicCallbacks {
  void onStatus(BLECharacteristic*, Status s, uint32_t) override { accepted_ = s == Status::SUCCESS_NOTIFY; }   // inside notify()
#if defined(CONFIG_NIMBLE_ENABLED)
  void onSubscribe(BLECharacteristic*, ble_gap_conn_desc* desc, uint16_t value) override {
    if ((value & 1) && !stranger(desc)) sub_ = desc->conn_handle;
    else if (sub_ == desc->conn_handle) forgetPhone();
  }
#endif
};

class CmdCb : public WriteCb {
  void onWrite(BLECharacteristic* c) override {
    String v = c->getValue();
    if (v.length() != 4 || !rx_) return;
    uint8_t p[4];
    memcpy(p, v.c_str(), 4);
    xQueueSend(rx_, p, 0);   // full queue: drop (the app retries and the protocol is idempotent by seq)
  }
};
// Every write is one frame. The frames never reach the log: they carry passwords and the token.
class SetupCb : public WriteCb {
  void onWrite(BLECharacteristic* c) override {
    if (!setupQ_ || !setupMtx_) return;
    xSemaphoreTake(setupMtx_, portMAX_DELAY);   // the loop holds it only while it parses a finished blob
    const agent::SetupStep step = setup_.feed(c->getData(), c->getLength());
    const agent::SetupCode code = setup_.error();
    xSemaphoreGive(setupMtx_);
    uint8_t ev = 0;
    if (step == agent::SetupStep::Ready) ev = kEvReady;
    else if (step == agent::SetupStep::Error) ev = uint8_t(kEvError | uint8_t(code));
    else return;   // Continue, Aborted: nothing to report
    xQueueSend(setupQ_, &ev, 0);
  }
};
class LocCb : public WriteCb {
  void onWrite(BLECharacteristic* c) override {
    rehber::protocol::PhonePosition q;
    if (locQ_ && rehber::protocol::parsePhonePosition(c->getData(), c->getLength(), q)) xQueueOverwrite(locQ_, &q);
  }
};
ServerCb serverCb_;
LocCb locCb_;
EventCb eventCb_;
CmdCb cmdCb_;
SetupCb setupCb_;

bool start(const char* name) {
  if (!rx_) rx_ = xQueueCreate(8, 4);
  if (!setupQ_) setupQ_ = xQueueCreate(4, 1);
  if (!setupMtx_) setupMtx_ = xSemaphoreCreateMutex();
  if (!locQ_) locQ_ = xQueueCreate(1, sizeof(rehber::protocol::PhonePosition));
  if (!rx_ || !setupQ_ || !setupMtx_ || !locQ_) return false;
  ending_ = false;
#if defined(CONFIG_BLUEDROID_ENABLED)
  // BLE only. The core starts the controller in dual mode (BR/EDR + BLE) and keeps Classic Bluetooth's reserved
  // DRAM; with the camera's DMA buffers taken first, Bluedroid then failed to allocate and the board crashed in a boot
  // loop (first run on hardware, 10 Dec 2026: 71 KB internal RAM left after the camera). Classic is never used here:
  // its memory goes back to the heap and the controller runs in BLE mode (BLEDevice::init sees it enabled).
  esp_bt_controller_mem_release(ESP_BT_MODE_CLASSIC_BT);
  // Bluedroid's host makes many small allocations (malloc puts anything <= 4 KiB in internal RAM): while it starts,
  // malloc sends them to PSRAM instead, like IDF's CONFIG_BT_ALLOCATION_FROM_SPIRAM_FIRST (off in the core's
  // build). Internal RAM stays for Wi-Fi and the drivers that need it; explicit-caps allocations are unaffected.
  heap_caps_malloc_extmem_enable(64);
  const bool started = btStartMode(BT_MODE_BLE) && BLEDevice::init(name);
  heap_caps_malloc_extmem_enable(CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL);
#else
  // ESP32-S3: the chip has no Classic Bluetooth, and NimBLE's nimble_port_init() starts the controller itself. Started here
  // first, that call fails with ESP_ERR_INVALID_STATE and there is no Bluetooth at all. NOT TRIED ON A BOARD.
  const bool started = BLEDevice::init(name);
#endif
  if (!started) return false;
#if defined(CONFIG_NIMBLE_ENABLED)
  knownN_ = 0;
  if (knownOnly_ && ble_store_util_bonded_peers(known_, &knownN_, CONFIG_BT_NIMBLE_MAX_BONDS) != 0) knownN_ = 0;
  BLEDevice::setSecurityCallbacks(&authCb_);
#endif
  BLEDevice::setMTU(247);   // DATA frame: 3 + 240 bytes; ATT write payload = MTU - 3
  BLESecurity::setAuthenticationMode(ESP_LE_AUTH_REQ_SC_BOND);   // bonded, no MITM claim (no display / keys)
  BLESecurity::setCapability(ESP_IO_CAP_NONE);
  BLESecurity::setInitEncryptionKey(ESP_BLE_ENC_KEY_MASK | ESP_BLE_ID_KEY_MASK);
  BLESecurity::setRespEncryptionKey(ESP_BLE_ENC_KEY_MASK | ESP_BLE_ID_KEY_MASK);
  BLEServer* server = BLEDevice::createServer();
  if (!server) return false;
  server->setCallbacks(&serverCb_);
  BLEService* svc = server->createService(kService);
  if (!svc) return false;
  // Encryption is asked for twice: the ESP32's stack (Bluedroid) reads setAccessPermissions(), the ESP32-S3's (NimBLE) only
  // the _ENC properties; there setAccessPermissions() of a characteristic is an empty function (core 3.3.11).
  BLECharacteristic* cmd =
      svc->createCharacteristic(kCmd, BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_ENC);
  event_ = svc->createCharacteristic(kEvent, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_READ_ENC |
                                                 BLECharacteristic::PROPERTY_NOTIFY);
  BLECharacteristic* setup =
      svc->createCharacteristic(kSetup, BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_ENC);
  if (!cmd || !event_ || !setup) return false;
#if REHBER_POC_PHONE_POS   // only a watch that asks for it: the phone keeps its position permission ready for whoever has LOC
  BLECharacteristic* loc =
      svc->createCharacteristic(kLoc, BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_ENC);
  if (!loc) return false;
  loc->setAccessPermissions(ESP_GATT_PERM_WRITE_ENCRYPTED);
  loc->setCallbacks(&locCb_);
#endif
  cmd->setAccessPermissions(ESP_GATT_PERM_WRITE_ENCRYPTED);
  cmd->setCallbacks(&cmdCb_);
  event_->setAccessPermissions(ESP_GATT_PERM_READ_ENCRYPTED);
  event_->setCallbacks(&eventCb_);
#if !defined(CONFIG_NIMBLE_ENABLED)
  ccc_ = new BLE2902();
  ccc_->setAccessPermissions(ESP_GATT_PERM_READ_ENCRYPTED | ESP_GATT_PERM_WRITE_ENCRYPTED);
  event_->addDescriptor(ccc_);
#endif
  setup->setAccessPermissions(ESP_GATT_PERM_WRITE_ENCRYPTED);
  setup->setCallbacks(&setupCb_);
#if defined(CONFIG_NIMBLE_ENABLED)
  made_[0] = cmd, made_[1] = event_, made_[2] = setup;
#if REHBER_POC_PHONE_POS
  made_[3] = loc;
#endif
#endif
  svc->start();
  BLEAdvertising* adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(kService);   // the app scans with a service-UUID filter
  adv->setScanResponse(true);      // the name goes into the scan response
  BLEDevice::startAdvertising();
  return true;
}
}  // namespace

#if defined(CONFIG_NIMBLE_ENABLED)
// Starts that never came back, one after another (firmware/poc/BluetoothStart.h), in their own NVS namespace: nothing of the
// wearer's.
uint8_t hangs() {
  Preferences p;
  if (!p.begin("poc-ble", true)) return 0;   // never written
  const uint8_t n = p.getUChar("hang", 0);
  p.end();
  return n;
}

bool keepHangs(uint8_t n) {
  Preferences p;
  if (!p.begin("poc-ble", false)) return false;
  const bool ok = p.putUChar("hang", n) == 1;
  p.end();
  return ok;
}

// The library waits for its Bluetooth host without a limit, and the core watches the loop task only when asked. The task
// watchdog (5 s and a restart in this core's build) ends the wait, the count ends the restarts.
bool begin(const char* name, bool knownOnly) {
  knownOnly_ = knownOnly;
  if (esp_task_wdt_add(nullptr) != ESP_OK) return false;
  const uint32_t t0 = millis();
  const bool ok = keepHangs(uint8_t(hangs() + 1)) && start(name);
  up_ = ok;
  if (!ok) BLEDevice::deinit(false);   // half a start keeps no memory
  keepHangs(0);
  esp_task_wdt_delete(nullptr);
  Serial.printf("ble: start %d in %lu ms (watchdog 5000)\n", ok, (unsigned long)(millis() - t0));
  return ok;
}

void end() {
  if (!up_) return;
  up_ = false;
  ending_ = true;
  forgetPhone();
  event_ = nullptr;          // the library deletes its server and what hangs on it ...
  BLEDevice::stopAdvertising();
  BLEServer* server = BLEDevice::getServer();
  if (server && server->getConnectedCount()) {   // ... so nobody may still write to it: the phone goes first
    server->disconnect(server->getConnId());
    for (int i = 0; i < 50 && server->getConnectedCount(); ++i) delay(10);
  }
  BLEDevice::deinit(false);  // false: the memory stays, so that it can start again
  for (BLECharacteristic*& c : made_) delete c, c = nullptr;   // (the service itself cannot be freed: some 300 bytes a route)
  if (locQ_) xQueueReset(locQ_);
  Serial.println("ble: off");
}

bool connected() {
  if (!up_) return false;
  const uint16_t h = sub_;
  ble_gap_conn_desc desc;
  return h != BLE_HS_CONN_HANDLE_NONE && ble_gap_conn_find(h, &desc) == 0 && desc.sec_state.encrypted;
}
#else
uint8_t hangs() { return 0; }
bool keepHangs(uint8_t) { return true; }
bool begin(const char* name, bool) { return start(name); }
void end() {}   // the ESP32 changes its mode with a restart
bool connected() { return link_ && ccc_ && ccc_->getNotifications(); }
#endif
bool accepted() { return accepted_; }

bool popCommand(uint8_t out[4]) { return rx_ && xQueueReceive(rx_, out, 0) == pdTRUE; }

void send(const uint8_t p[8]) {
  accepted_ = false;
  if (!event_) return;
  event_->setValue(const_cast<uint8_t*>(p), 8);
  if (connected()) event_->notify();
}

bool popPosition(rehber::protocol::PhonePosition& out) { return locQ_ && xQueueReceive(locQ_, &out, 0) == pdTRUE; }

SetupEvent popSetup(agent::SetupCode& code) {
  uint8_t ev = 0;
  if (!setupQ_ || xQueueReceive(setupQ_, &ev, 0) != pdTRUE) return SetupEvent::None;
  if (ev == kEvReady) return SetupEvent::Ready;
  code = agent::SetupCode(ev & 0x0F);
  return SetupEvent::Error;
}

bool lockSetupBlob(const uint8_t*& blob, size_t& len) {
  if (!setupMtx_) return false;
  xSemaphoreTake(setupMtx_, portMAX_DELAY);
  blob = setup_.blob();
  len = setup_.size();
  if (blob && len) return true;
  xSemaphoreGive(setupMtx_);
  return false;
}

void unlockSetupBlob() {
  setup_.reset();   // the blob held secrets; a later Ready needs a new transfer anyway
  xSemaphoreGive(setupMtx_);
}

}  // namespace poc_ble
#else
namespace poc_ble {
uint8_t hangs() { return 0; }
bool keepHangs(uint8_t) { return true; }
bool begin(const char*, bool) { return false; }
bool connected() { return false; }
bool accepted() { return false; }
bool popCommand(uint8_t*) { return false; }
void send(const uint8_t*) {}
bool popPosition(rehber::protocol::PhonePosition&) { return false; }
void end() {}
SetupEvent popSetup(rehber::poc::agent::SetupCode&) { return SetupEvent::None; }
bool lockSetupBlob(const uint8_t*&, size_t&) { return false; }
void unlockSetupBlob() {}
}  // namespace poc_ble
#endif
