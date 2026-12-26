# ESP32 hedefleri

ESP32-S3 tabanlı uygulamalar ve köprüler; `RehberPoc/` klasik ESP32 (AI-Thinker ESP32-CAM) üzerindedir.

- `RehberV10/`: ana ESP32-S3 bring-up, kamera, GNSS ve modem.
- `RehberV11*/`: ESP32 + nRF91 host varyantları.
- `RehberKamera/`: kamera/OCR istemcisi.
- `RehberPoc/`: v82 PoC cihaz yazılımı (ESP32-CAM): okuma, düşme, dokunsal saat, ToF engel uyarısı, BLE; ayrıntı [../poc/README.md](../poc/README.md).
- `RehberPocKasaTest/`: v82 kasası birleştirildikten sonra yüklenen test yazılımı: her parçayı dener, sonucu seri porta ve kendi Wi-Fi sayfasına yazar; ayrıntı [RehberPocKasaTest/README.md](RehberPocKasaTest/README.md).
- `RehberSesPaketiTest/`: ses paketi kart testi. `/prompts.rpk`'deki 93 sesi kartta okur, çözer ve `PocAudio` ile çalar; sonucu `scripts/hardware/prompt_pack_board_check.py` paketle karşılaştırır. 9 Aralık 2026'da kartta 93/93; ayrıntı [RehberSesPaketiTest/README.md](RehberSesPaketiTest/README.md).
- `RehberBaglantiTest/`: Wi-Fi "ağ yok" ve "şifre yanlış" durumunda ESP-IDF'in verdiği kopma nedenini kartta ölçer; kurulum sonrası bağlantı denemesinin (`firmware/poc/LinkCheck.h`) dayanağı. 9 Aralık 2026: ağ yok → 201, yanlış şifre → 15 ve 2; ayrıntı [RehberBaglantiTest/README.md](RehberBaglantiTest/README.md).
- `RehberUsbRead/`: Wi-Fi'siz masa okuma döngüsü: kare USB kablosundan dizüstüne gider, cevap aynı kablodan döner (dizüstü tarafı `scripts/hardware/usb_read_bridge.py`); ayrıntı [RehberUsbRead/README.md](RehberUsbRead/README.md).
- `RehberSerialBridge/`, `RehberCameraBridge/`: ESP32 köprüleri.
