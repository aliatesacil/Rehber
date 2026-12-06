#include "PocBle.h"
#include "Config.h"
#if REHBER_POC_BLE
#include <BLE2902.h>
#include <BLEDevice.h>
#include <BLESecurity.h>
#include <BLEServer.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>

namespace poc_ble {
namespace {
const char* kService = "b87a0000-1e75-4bd0-a6f5-2d7b739a1000";
const char* kCmd = "b87a0001-1e75-4bd0-a6f5-2d7b739a1000";
const char* kEvent = "b87a0002-1e75-4bd0-a6f5-2d7b739a1000";
QueueHandle_t rx_ = nullptr;
BLECharacteristic* event_ = nullptr;
BLE2902* ccc_ = nullptr;
volatile bool link_ = false;

class ServerCb : public BLEServerCallbacks {
  void onConnect(BLEServer*) override { link_ = true; }
  void onDisconnect(BLEServer* s) override {
    link_ = false;
    s->startAdvertising();
  }
};

class CmdCb : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* c) override {
    String v = c->getValue();
    if (v.length() != 4 || !rx_) return;
    uint8_t p[4];
    memcpy(p, v.c_str(), 4);
    xQueueSend(rx_, p, 0);   // full queue: drop (the app retries and the protocol is idempotent by seq)
  }
};
ServerCb serverCb_;
CmdCb cmdCb_;
}  // namespace

bool begin(const char* name) {
  rx_ = xQueueCreate(8, 4);
  if (!rx_) return false;
  BLEDevice::init(name);
  BLESecurity::setAuthenticationMode(ESP_LE_AUTH_REQ_SC_BOND);   // bonded, no MITM claim (no display / keys)
  BLESecurity::setCapability(ESP_IO_CAP_NONE);
  BLESecurity::setInitEncryptionKey(ESP_BLE_ENC_KEY_MASK | ESP_BLE_ID_KEY_MASK);
  BLESecurity::setRespEncryptionKey(ESP_BLE_ENC_KEY_MASK | ESP_BLE_ID_KEY_MASK);
  BLEServer* server = BLEDevice::createServer();
  server->setCallbacks(&serverCb_);
  BLEService* svc = server->createService(kService);
  BLECharacteristic* cmd = svc->createCharacteristic(kCmd, BLECharacteristic::PROPERTY_WRITE);
  cmd->setAccessPermissions(ESP_GATT_PERM_WRITE_ENCRYPTED);
  cmd->setCallbacks(&cmdCb_);
  event_ = svc->createCharacteristic(kEvent, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
  event_->setAccessPermissions(ESP_GATT_PERM_READ_ENCRYPTED);
  ccc_ = new BLE2902();
  ccc_->setAccessPermissions(ESP_GATT_PERM_READ_ENCRYPTED | ESP_GATT_PERM_WRITE_ENCRYPTED);
  event_->addDescriptor(ccc_);
  svc->start();
  BLEAdvertising* adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(kService);   // the app scans with a service-UUID filter
  adv->setScanResponse(true);      // the name goes into the scan response
  BLEDevice::startAdvertising();
  return true;
}

bool connected() { return link_ && ccc_ && ccc_->getNotifications(); }

bool popCommand(uint8_t out[4]) { return rx_ && xQueueReceive(rx_, out, 0) == pdTRUE; }

void send(const uint8_t p[8]) {
  if (!event_) return;
  event_->setValue(const_cast<uint8_t*>(p), 8);
  if (connected()) event_->notify();
}

}  // namespace poc_ble
#else
namespace poc_ble {
bool begin(const char*) { return false; }
bool connected() { return false; }
bool popCommand(uint8_t*) { return false; }
void send(const uint8_t*) {}
}  // namespace poc_ble
#endif
