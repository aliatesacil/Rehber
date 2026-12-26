#include "Config.h"
#include "PocUpdate.h"
#if REHBER_POC_OTA
#include <Preferences.h>
#include <esp_ota_ops.h>
#include <mbedtls/pk.h>
#include <mbedtls/sha256.h>
#include "../../poc/FirmwareUpdate.h"

// The core would keep a new program at once; step() decides instead (weak symbol of esp32-hal-misc.c).
bool verifyRollbackLater() { return true; }

namespace poc_update {
namespace {
namespace up = rehber::poc::update;
#define REHBER_STR_(x) #x
#define REHBER_STR(x) REHBER_STR_(x)
constexpr char kKeyHex[] = REHBER_STR(REHBER_OTA_KEY);   // firmware_release.py: 04 + X + Y
static_assert(sizeof kKeyHex == 131, "REHBER_OTA_KEY: 130 hex digits (scripts/firmware/firmware_release.py)");

uint8_t nibble(char c) { return uint8_t(c <= '9' ? c - '0' : (c | 0x20) - 'a' + 10); }

class Slot final : public up::UpdatePort {
 public:
  Slot() { mbedtls_sha256_init(&sha_); }
  ~Slot() override { mbedtls_sha256_free(&sha_); }

  bool verify(const uint8_t* msg, size_t n, const uint8_t* sig, size_t sigLen) override {
    // SubjectPublicKeyInfo of a P-256 key: this fixed head, then the point.
    uint8_t der[91] = {0x30, 0x59, 0x30, 0x13, 0x06, 0x07, 0x2A, 0x86, 0x48, 0xCE, 0x3D, 0x02, 0x01,
                       0x06, 0x08, 0x2A, 0x86, 0x48, 0xCE, 0x3D, 0x03, 0x01, 0x07, 0x03, 0x42, 0x00};
    for (size_t i = 0; i < 65; ++i) der[26 + i] = uint8_t(nibble(kKeyHex[2 * i]) << 4 | nibble(kKeyHex[2 * i + 1]));
    uint8_t hash[32];
    mbedtls_pk_context pk;
    mbedtls_pk_init(&pk);
    const bool ok = mbedtls_sha256(msg, n, hash, 0) == 0 && mbedtls_pk_parse_public_key(&pk, der, sizeof der) == 0 &&
                    mbedtls_pk_verify(&pk, MBEDTLS_MD_SHA256, hash, sizeof hash, sig, sigLen) == 0;
    mbedtls_pk_free(&pk);
    return ok;
  }
  bool begin(uint32_t) override {
    slot_ = esp_ota_get_next_update_partition(nullptr);
    // Sequential: a sector is erased when the writing reaches it, so the loop task is never held up for seconds.
    return slot_ && mbedtls_sha256_starts(&sha_, 0) == 0 &&
           esp_ota_begin(slot_, OTA_WITH_SEQUENTIAL_WRITES, &handle_) == ESP_OK;
  }
  bool write(const uint8_t* p, size_t n) override {
    return mbedtls_sha256_update(&sha_, p, n) == 0 && esp_ota_write(handle_, p, n) == ESP_OK;
  }
  void digest(uint8_t out[32]) override {
    if (mbedtls_sha256_finish(&sha_, out) != 0) memset(out, 0, 32);
  }
  bool activate() override { return esp_ota_end(handle_) == ESP_OK && esp_ota_set_boot_partition(slot_) == ESP_OK; }
  void abort() override { esp_ota_abort(handle_); }

 private:
  mbedtls_sha256_context sha_;
  const esp_partition_t* slot_ = nullptr;
  esp_ota_handle_t handle_ = 0;
};

up::UpdateTrial trial_;
bool answered_ = false;

bool feed(void* to, const uint8_t* p, size_t n) {
  return static_cast<up::UpdateReceiver*>(to)->feed(p, n) == up::UpdateResult::Ok;
}
}  // namespace

bool available() { return esp_ota_get_next_update_partition(nullptr) != nullptr; }

bool load(const poc_net::Meta& m, poc_net::CancelFn cancelled) {
  const esp_partition_t* slot = esp_ota_get_next_update_partition(nullptr);
  if (!slot) return false;
  Slot port;
  up::UpdateReceiver in(port, up::kBoardModule, REHBER_FW_BUILD, slot->size);
  const rehber::poc::ReadResult net = poc_net::postFirmware(up::kBoardModule, REHBER_FW_BUILD, m, cancelled, feed, &in);
  if (net != rehber::poc::ReadResult::Ok) {
#if REHBER_POC_LOG
    Serial.printf("update: transfer %u, package %u\n", unsigned(net), unsigned(in.finish()));
#endif
    return false;
  }
  const up::UpdateResult r = cancelled() ? up::UpdateResult::Short : in.finish();
#if REHBER_POC_LOG
  Serial.printf("update: result %u\n", unsigned(r));
#endif
  return r == up::UpdateResult::Ok;
}

void begin(uint32_t nowMs) {
  esp_ota_img_states_t state = ESP_OTA_IMG_UNDEFINED;
  const bool pending = esp_ota_get_state_partition(esp_ota_get_running_partition(), &state) == ESP_OK &&
                       state == ESP_OTA_IMG_PENDING_VERIFY;
  uint8_t before = 0;
  Preferences p;
  if (pending && p.begin("poc-ota", true)) {
    before = p.getUChar("parts", 0);
    p.end();
  }
  trial_.begin(pending, before, nowMs);
}

void restart(uint8_t parts) {
  Preferences p;
  if (p.begin("poc-ota", false)) {
    p.putUChar("parts", parts);
    p.end();
  }
  ESP.restart();
}

bool onTrial() { return trial_.running(); }
void serverAnswered() { answered_ = true; }

bool step(uint32_t nowMs, uint8_t parts, bool quiet) {
  const up::Verdict v = trial_.step(nowMs, parts, answered_, quiet);
  if (v == up::Verdict::Keep) esp_ota_mark_app_valid_cancel_rollback();
  return v == up::Verdict::GoBack;
}
void goBack() { esp_ota_mark_app_invalid_rollback_and_reboot(); }

}  // namespace poc_update
#else
namespace poc_update {
bool available() { return false; }
bool load(const poc_net::Meta&, poc_net::CancelFn) { return false; }
void begin(uint32_t) {}
void restart(uint8_t) {}
bool onTrial() { return false; }
void serverAnswered() {}
bool step(uint32_t, uint8_t, bool) { return false; }
void goBack() {}
}  // namespace poc_update
#endif
