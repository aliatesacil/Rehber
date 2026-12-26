# ESP32 kamera istemcisi

Kamera görüntüsünü LTE modemle OCR/ses servisine gönderip cevabı çalan istemci. Kart: XIAO ESP32-S3 (Sense kamerası); ana denetleyici I²C'den komut verir.

20 Aralık 2026 eklemeleri (yalnız derlendi ve host'ta test edildi; kartta denenmedi):
- **Modemden önce denetim (`PreFlightGate.h`):** LTE'nin açılması 10–60 s sürer ve pili en çok yoran iştir. Kare ondan önce denetlenir: geçerli JPEG mi, ortalama parlaklık sunucunun zaten reddettiği aralıkta mı (< 18 ya da > 250). Bulanıklık için kare reddedilmez; netlik ölçüsü yalnız aynı sahnenin karelerini sıralar.
- **Pozlama oturması:** soğuk açılışta en az 300 ms, parlaklık durulana kadar en çok 1,5 s beklenir; loş odada süre sonuna kadar bekler.
- **OV3660 aynası:** OV3660 takılıysa görüntünün sağ-sol tersliği `REHBER_CAM_OV3660_HMIRROR` (varsayılan 1) ile düzeltilir. Ölçüm ESP32-CAM kartındaki OV3660'ta yapıldı; bu kartta denenmedi.

Derleme (21 Aralık 2026, çekirdek 3.3.11, `--warnings all`, uyarısız): `esp32:esp32:XIAO_ESP32S3:PSRAM=opi`; program 850.971 bayt (%25), global değişkenler 44.480 bayt (%13). **`:PSRAM=opi` şart:** bu kartta PSRAM varsayılan olarak kapalıdır; onsuz da derlenir ama kamera hiç açılmaz. Testler: `tests/poc/kamera_preflight_test.cpp`, `tests/poc/camera_orientation_test.py`.
