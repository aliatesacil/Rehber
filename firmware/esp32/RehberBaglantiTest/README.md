# RehberBaglantiTest — Wi-Fi kopma nedeni kart testi

Kurulumdan sonra bileklik telefonun gönderdiği Wi-Fi'yi dener. Bağlanamazsa nedenini söyler: "Kablosuz ağ bulunamadı." ya da "Şifre yanlış, kablosuz ağa girilemedi." ([TELEFONSUZ_AJAN.md §3.4](../../../docs/architecture/TELEFONSUZ_AJAN.md)). Bu ayrım, ESP-IDF'in kopma olayındaki neden koduna dayanır. Kodlar `firmware/poc/LinkCheck.h` içinde cümlelere eşlenir. Bu sketch eşlemenin varsayımını gerçek kartta sınar. `RehberPoc`'a dokunmaz, NVS'e yazmaz ve hiçbir ağa bağlanmaz.

1. Açılışta var olmayan bir ağ adı denenir (`rehber-olmayan-ag-7f3c`).
2. Seri porttan `w <ağ adı>` gelince o ağa bilerek yanlış bir şifreyle (`rehber-yanlis-sifre-0`) bağlanılmaya çalışılır. Ağ adı çıktıya yazılmaz.

Her deneme 15 s sürer, çünkü RehberPoc cevap veren bir ağı 12 s dener (ortada olmayanı 23 Aralık 2026'dan beri hemen geçer; bu değişiklik kartta denenmedi). Çıktı her kopma olayı için `EVT reason=<n>` satırı ve bir `RESULT … fail=<sınıf>` satırıdır.

## Sonuç (9 Aralık 2026 gecesi)

Kart: AI-Thinker ESP32-CAM, çekirdek 3.3.2. Ham çıktı: [`kart-olcumu-2026-12-09.txt`](kart-olcumu-2026-12-09.txt).

| Deneme | Kopma nedenleri (15 s) | `LinkCheck` sınıfı |
|---|---|---|
| Var olmayan ağ | 201 × 6 (`NO_AP_FOUND`, ≈2,4 s arayla) | NoNetwork |
| Gerçek WPA2 ağ, yanlış şifre | 15, 2, 15, 2, 2, 15, 2, 15, 2, 15 (`4WAY_HANDSHAKE_TIMEOUT`, `AUTH_EXPIRE`) | BadPassword |

İki durum da doğru sınıfa düştü. RehberPoc, ağlar arasında geçerken kendi koparmasından gelen 8 (`ASSOC_LEAVE`) kodunu yok sayar. Bu testte 8 hiç görülmedi.

10 Aralık 2026'daki yeniden ölçümde ([`kart-olcumu-2026-12-10-wifi.txt`](kart-olcumu-2026-12-10-wifi.txt)) yanlış şifre bu kez 2 ile başladı: 2, 15, 15, 2 … Doğru şifreyle bağlanırken de bir kez 2 görüldü. Bu yüzden 2 artık tek başına "şifre" sayılmıyor; genel "bağlanamadım" sınıfına giriyor. Ama önceki bir 15'i de ezmiyor (`link::keepReason`). Sonuçta yanlış şifre yine "şifre yanlış" oldu.

## Sunucu adımları, gerçek ağda (10 Aralık 2026)

Sketch, RehberPoc'un `PocNet.cpp`'sini ve `PocSettings.cpp`'sini değiştirmeden derler (`PocNetLink.cpp`, `PocSettingsLink.cpp`). Ayarlar seri porttan yalnız RAM'e yazılır; NVS'e dokunulmaz. [`scripts/hardware/link_check_board_test.py`](../../../scripts/hardware/link_check_board_test.py) bu dizüstünde gerçek REHBER servisini TLS ile açar. Sertifika, geçici bir kök CA'nın dizüstünün yerel IP'si için imzaladığı sertifikadır. Kart ev ağına bağlanır (RSSI −70 dBm) ve `poc_net::ping()` sırayla denenir. Ham çıktı: [`kart-olcumu-2026-12-10-sunucu.txt`](kart-olcumu-2026-12-10-sunucu.txt).

| Durum | Kart | Süre |
|---|---|---|
| Doğru adres, belirteç ve kök CA | Ok | 1,2 s |
| Yanlış belirteç | Token | 1,1 s |
| Başka kök CA (ISRG Root X1) | Certificate | 0,06 s |
| Çözülmeyen ad | NoAddress | 0,01 s |
| Kapalı port | Unreachable | 0,02 s |
| Yeniden doğru | Ok | 1,0 s |

İlk koşu iki gerçek hata buldu, ikisi de düzeltildi:
- **Olmayan ad 15 s sonra "ulaşılamıyor" oldu.** Çekirdek 3.3.2'de `hostByName()` başarıda 1, başarısızlıkta lwIP hata kodunu döndürür; bu kod sıfırdan farklıdır, `!hostByName()` denetimi de onu başarı sayıyordu.
- **Yanlış belirteç "sunucu hatası" oldu.** Sunucu 401'i `X-Request-Id`'yi okumadan döndürür, bu yüzden geri göndermez. Ping ise kimliği durum kodundan önce denetliyordu.

Bu deneme aynı zamanda PoC'nin HTTPS istemcisinin (`PocNet`) donanımdaki ilk sınamasıdır: TLS el sıkışma, kök CA denetimi, başlıklar ve cevap okuma gerçek ağda çalıştı. Wi-Fi şifresi yalnız bir dosyadan okundu ve karta RAM'de gitti; kayıtta ağ adı, şifre, belirteç ve IP yoktur.

**Ölçülmeyen:** WPA3 ağ, açık ağ, çok zayıf sinyal, internet üzerinden (Let's Encrypt sertifikalı) gerçek bir sunucu ve RehberPoc'un tamamının BLE kurulumundan sonra bu denetimi kendiliğinden çalıştırması. Bu son durum host testlerinde ve uçtan uca simülasyonda sınandı.

## Çalıştırma

```bash
B=/tmp/rehber-baglanti
.tools/arduino-cli compile --config-file .tools/esp32.yaml --fqbn esp32:esp32:esp32cam --warnings all \
  --output-dir $B firmware/esp32/RehberBaglantiTest
# önce yedek al (RehberSesPaketiTest/README.md), sonra bootloader + partitions + boot_app0 + uygulama yaz
.tools/arduino-cli monitor -p /dev/ttyUSB0 -c baudrate=115200    # ardından: w <kendi ağının adı>
```
