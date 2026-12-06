# ESP32 hedefleri

ESP32-S3 tabanlı uygulamalar ve köprüler; `RehberPoc/` klasik ESP32 (AI-Thinker ESP32-CAM) üzerindedir.

- `RehberV10/`: ana ESP32-S3 bring-up, kamera, GNSS ve modem.
- `RehberV11*/`: ESP32 + nRF91 host varyantları.
- `RehberKamera/`: kamera/OCR istemcisi.
- `RehberPoc/`: v82 PoC cihaz yazılımı (ESP32-CAM): okuma, düşme, dokunsal saat, ToF engel uyarısı, BLE; ayrıntı [../poc/README.md](../poc/README.md).
- `RehberSerialBridge/`, `RehberCameraBridge/`: ESP32 köprüleri.
