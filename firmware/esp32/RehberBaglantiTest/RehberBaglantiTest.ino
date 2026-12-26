// REHBER bağlantı testi: Wi-Fi'nin "ağ yok" ile "şifre yanlış" durumunda ESP-IDF'in verdiği kopma nedenini
// kartın kendisinde ölçer. firmware/poc/LinkCheck.h bu nedenleri kullanıcıya söylenen cümlelere çevirir; bu test o
// eşlemenin varsayımını sınar. Ayrı bir sketch: RehberPoc'a dokunmaz, NVS'e yazmaz, hiçbir ağa bağlanmaz.
//   1. Açılışta: var olmayan bir ağ adı ("rehber-olmayan-ag-7f3c") -> beklenen NoNetwork.
//   2. Seri porttan "w <ağ adı>" gelince: o ağa bilerek yanlış bir şifreyle -> beklenen BadPassword.
//      Ağ adı yazdırılmaz; çıktıda yalnız neden kodları ve sınıf durur.
// Satırlar: "EVT reason=<n>" (her kopma olayı), "RESULT test=<ad> reasons=<liste> fail=<sınıf> status=<WiFi.status>".
//   3. Sunucu adımları (gerçek ağ): RehberPoc'un PocNet.cpp'si değiştirilmeden derlenir (PocNetLink.cpp). Ayarlar seri
//      porttan yalnız RAM'e yazılır (NVS'e değil): "ssid …", "pass …", "url …", "token …", "ca" + PEM satırları +
//      "end", "join" (ağa bağlan), "ping" -> "PING result=<link::Ping> ms=<süre>". Şifre ve belirteç yazdırılmaz.
#include <Arduino.h>
#include <WiFi.h>
#include "../../poc/LinkCheck.h"
#include "../RehberPoc/PocNet.h"
#include "../RehberPoc/PocSettings.h"

namespace lc = rehber::poc::link;   // not "link": POSIX link() is global

constexpr uint32_t kTryMs = 15000;   // RehberPoc tries one stored network for 12 s
volatile uint16_t lastReason = 0;
volatile uint8_t reasonCount = 0;
volatile uint16_t reasons[16];

void onWifiEvent(arduino_event_id_t e, arduino_event_info_t info) {
  if (e != ARDUINO_EVENT_WIFI_STA_DISCONNECTED) return;
  const uint16_t r = info.wifi_sta_disconnected.reason;
  if (reasonCount < 16) { reasons[reasonCount] = r; reasonCount = uint8_t(reasonCount + 1); }
  lastReason = lc::keepReason(lastReason, r);   // the same rule as RehberPoc.ino
}

const char* pingName(lc::Ping p) {
  switch (p) {
    case lc::Ping::Ok: return "Ok";
    case lc::Ping::NotConfigured: return "NotConfigured";
    case lc::Ping::NoWifi: return "NoWifi";
    case lc::Ping::NoAddress: return "NoAddress";
    case lc::Ping::Unreachable: return "Unreachable";
    case lc::Ping::Certificate: return "Certificate";
    case lc::Ping::Token: return "Token";
    default: return "ServerError";
  }
}

// One line of the serial protocol for the server steps (RAM only).
bool caMode = false;
size_t caLen = 0;
void serverCommand(const String& line) {
  auto& st = poc_settings::get();
  if (caMode) {
    if (line == "end") {
      caMode = false;
      st.ca[caLen] = 0;
      Serial.printf("CA bytes=%u\n", unsigned(caLen));
    } else if (caLen + line.length() + 1 < sizeof st.ca) {
      memcpy(st.ca + caLen, line.c_str(), line.length());
      caLen += line.length();
      st.ca[caLen++] = '\n';
    }
    return;
  }
  if (line.startsWith("ssid ")) {
    snprintf(st.wifi[0].ssid, sizeof st.wifi[0].ssid, "%s", line.c_str() + 5);
    st.wifiCount = 1;
    Serial.println("OK ssid");
  } else if (line.startsWith("pass ")) {
    snprintf(st.wifi[0].pass, sizeof st.wifi[0].pass, "%s", line.c_str() + 5);
    Serial.println("OK pass");
  } else if (line.startsWith("url ")) {
    snprintf(st.url, sizeof st.url, "%s", line.c_str() + 4);
    Serial.printf("OK url %s\n", st.url);
  } else if (line.startsWith("token ")) {
    snprintf(st.token, sizeof st.token, "%s", line.c_str() + 6);
    Serial.printf("OK token len=%u\n", unsigned(strlen(st.token)));
  } else if (line == "ca") {
    caMode = true;
    caLen = 0;
  } else if (line == "join") {
    lastReason = 0;
    reasonCount = 0;
    WiFi.mode(WIFI_STA);
    WiFi.begin(st.wifi[0].ssid, st.wifi[0].pass[0] ? st.wifi[0].pass : nullptr);
    const uint32_t t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < 20000) delay(50);
    Serial.printf("JOIN connected=%d ms=%u last=%u fail=%s rssi=%d\n", WiFi.status() == WL_CONNECTED ? 1 : 0,
                  unsigned(millis() - t0), unsigned(lastReason), failName(lc::wifiFailFromReason(lastReason)),
                  int(WiFi.RSSI()));
  } else if (line == "ping") {
    poc_net::Meta m{};
    snprintf(m.profile, sizeof m.profile, "yetiskin");
    m.rateWpm = 165;
    const uint32_t t0 = millis();
    const lc::Ping p = poc_net::ping(m);
    Serial.printf("PING result=%s ms=%u\n", pingName(p), unsigned(millis() - t0));
  }
}

const char* failName(lc::WifiFail f) {
  switch (f) {
    case lc::WifiFail::None: return "None";
    case lc::WifiFail::NoNetwork: return "NoNetwork";
    case lc::WifiFail::BadPassword: return "BadPassword";
    default: return "Other";
  }
}

void runTest(const char* name, const char* ssid, const char* pass) {
  lastReason = 0;
  reasonCount = 0;
  WiFi.disconnect(true);
  delay(300);
  reasonCount = 0;
  lastReason = 0;
  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, pass);
  const uint32_t t0 = millis();
  uint8_t printed = 0;
  while (millis() - t0 < kTryMs) {
    while (printed < reasonCount) Serial.printf("EVT reason=%u t_ms=%u\n", unsigned(reasons[printed++]), unsigned(millis() - t0));
    if (WiFi.status() == WL_CONNECTED) break;
    delay(50);
  }
  while (printed < reasonCount) Serial.printf("EVT reason=%u\n", unsigned(reasons[printed++]));
  const int status = WiFi.status();
  Serial.printf("RESULT test=%s reasons=", name);
  for (uint8_t i = 0; i < reasonCount; ++i) Serial.printf("%s%u", i ? "," : "", unsigned(reasons[i]));
  Serial.printf(" last=%u fail=%s status=%d connected=%d\n", unsigned(lastReason),
                failName(lc::wifiFailFromReason(lastReason)), status, status == WL_CONNECTED ? 1 : 0);
  WiFi.disconnect(true);
  delay(300);
}

void setup() {
  Serial.begin(115200);
  delay(300);
  WiFi.onEvent(onWifiEvent);
  Serial.println("BOOT sketch=RehberBaglantiTest");
  runTest("nonet", "rehber-olmayan-ag-7f3c", "yanlis-sifre-123");
  Serial.println("READY send: w <ssid>");
}

void loop() {
  static String line;
  while (Serial.available()) {
    const char ch = char(Serial.read());
    if (ch != '\n' && ch != '\r') {
      if (line.length() < 200) line += ch;
      continue;
    }
    if (caMode || line.startsWith("ssid ") || line.startsWith("pass ") || line.startsWith("url ") ||
        line.startsWith("token ") || line == "ca" || line == "join" || line == "ping") {
      serverCommand(line);
    } else if (line.startsWith("w ") && line.length() > 2) {
      const String ssid = line.substring(2);
      runTest("badpass", ssid.c_str(), "rehber-yanlis-sifre-0");   // 8+ characters: a WPA2 password, never the real one
      Serial.println("END");
    }
    line = "";
  }
  delay(5);
}
