# KAM-1 çürütme denemesi (v14 kamera açılışı)

25 Aralık 2026. Kart yok, hiçbir şey ölçülmedi. Öbür ajanın notuna kendi okumam ve hesabım bittikten sonra baktım.

**Karar: doğru.** Çürütemedim. Kart (R24 + C28) doğru, yazılım taslağındaki 30 ms yanlış. Öneri de doğru, ama üç eki gerekiyor (aşağıda).

## Kendim açtıklarım

| İddia | Baktığım yer | Sonuç |
|---|---|---|
| Şema | `design.json`: J4-6 = CAM_RESET_N; R24 18k → CAM_2V8; C28 2,2 µF → GND; not "7-57 ms, yazılım 80 ms bekler" | tutuyor |
| Taslak 30 ms bekliyor | `v14-taslak.patch:259`; `HARITA.md:98`, `:191` | tutuyor |
| Aynı sayı üçüncü yerde | `arastirma/yazilim/bacak-onerisi.json:244` "açtıktan 30 ms sonra kamera başlatılır" | bulguda eksik |
| Sürücü yalnız 10 ms ekler | `esp_camera.c` `camera_probe` ve derlenmiş kitaplık (çekirdek 3.3.11, esp32s3, `esp_camera.c.obj`): PWDN ve RESET −1 iken taramadan önce tek `vTaskDelay(10)`; tik 1000 Hz | tutuyor |
| Sıfırlamadan sonra ≥20 ms | OV5640 v2.1 s. 2-10 madde 8, s. 2-11 şekil 2-5 t4 (PDF s. 28–29). OV3660 v1.3 s. 2-7: aynı | tutuyor |
| Eşik 1,96 V | OV5640 çizelge 8-3 (s. 8-3) yalnız DOVDD = 1,8 V için verir: 0,54 / 1,26 V. 2,8 V'a oranla 0,84 / 1,96 V (çıkarım) | tutuyor |

0x3C adresi 41–43. ms arasında üç kez denenir (OV3660, OV5640, GC2145 satırları), sonra vazgeçilir.

## Hesap (kendi betiğim, C28'in Samsung sayfasındaki gerilim eğrisiyle)

| Durum | 1,96 V'a varış | +20 ms | 41. ms'de uç | 90. ms'de uç |
|---|---|---|---|---|
| Anma | 39 ms | 59 ms | 2,01 V | 2,72 V |
| Yavaş (C +%20, R +%1) | 48 ms | 68 ms | 1,76 V | 2,62 V |
| Yavaş, gerilim kaybı yok sayılırsa | 58 ms | 78 ms | 1,61 V | 2,37 V |
| Üstüne X5R'nin +%15'i de | 67 ms | 87 ms | 1,47 V | 2,25 V |

- 20 ms şartı anma değerde de tutmuyor: en erken 59. ms gerekirken 41. ms'de soruluyor.
- Kameranın gerçekten susması için uç eşiğinin yavaş köşede ≈1,8 V'tan yüksek olması gerekir. Belge gerçek eşiği vermiyor. "Bazen bulunamaz" mümkün; ne sıklıkta, hesapla bulunamaz.
- 80 ms + sürücünün 10 ms'si = 90 ms: bütün köşelerde yeter.
- Alt sınır da tutuyor: uç 0,84 V'a en erken ≈7–10 ms'de varır, gereken ≈6,5 ms.

## Bulgunun söylemediği sonuç

- Açılışta kamera bulunamazsa **saat yeniden başlayana kadar bir daha denenmez**: `PocCamera.cpp:680` (`begin()`) `needInit_`'i kurmuyor, `resumeCamera()` (:192) de onsuz hiçbir şey yapmıyor. Her okuma 2,5 s sonra "okunamadı" ile biter (`PocRuntime.h:619`, `:1941`).
- Uykudan uyanışta kendiliğinden düzelir: sıradaki iş yeniden dener, besleme o sırada zaten açıktır.
- Kablosuz güncelleme açıksa: ilk açılışta kamera bulunmazsa yeni yazılım 10 dakika sonra geri alınır (`FirmwareUpdate.h:115–124`).

## Öneri sınandı

- **80 ms:** doğru. Yan etki küçük: sürücünün OV5640 için sabit beklemeleri zaten 320 ms, önizleme sınırı 2,5 s.
- **250 ms kapalı kalma:** yalnız SDA **ve** SCL düşük tutulursa yeter. Taslak bu uçları girişe (boşta) alıyor.

| Kapandıktan sonra | Sıfırlama ucu 0,33 V altına iner | 250. ms'de uç |
|---|---|---|
| SDA + SCL düşük, anma | 108 ms | 0,02 V |
| SDA + SCL düşük, en kötü | 153 ms | 0,07 V |
| Uçlar boşta, 50 µA sızıntı (varsayım) | 419 ms | 1,01 V: sıfırlama garanti değil |

0,33 V: yeniden açılışta ucun ≥6,5 ms 0,84 V altında kalması için en hızlı köşede gereken başlangıç (hesap). ME6211'in blok çiziminde (Ver07 s. 3) çıkışı boşaltan yol yok.

- Kuşkulandım, çürüdü: hafif uyku SDA/SCL'yi boşa düşürmez. Bu çekirdekte açılışta uç yalıtımı yok (`CONFIG_ESP_SLEEP_GPIO_RESET_WORKAROUND` kapalı, `sleep_gpio.c.obj` içinde açılış işlevi yok).

## Önerilen son hâl (derlenmedi, denenmedi)

1. 30 → 80 ms: taslak, `HARITA.md:98` ve `:191`, `bacak-onerisi.json:244`. `islemci/CURUTME.md:20`'deki "10k, ≥50 ms" eski direnç içindir, kullanılmaz.
2. Kuralı `pinmap.json` CAM_EN notuna yaz: "açınca 80 ms bekle; kapatınca SDA ve SCL'yi düşük tut, 250 ms açma". Yazılımı yazan kişi `AnaKart14Pins.h`'yi okur; taslağın bacakları zaten eski (CAM_PWR 21, bugün 16). Sonra `v14_pins.py` çalıştırılmalı, yoksa `v14_pins_test.py` kalır. Şema bu notu okumuyor, değişmez.
3. `park()`: 14 ucu INPUT yap, CAM_EN düşük, sonra SDA ve SCL çıkış + düşük, zamanı kaydet. Açarken: 250 ms dolmadıysa kalanı bekle, iki ucu yeniden INPUT yap, CAM_EN yüksek, 80 ms.
4. `setup()` başında da aynı boşaltma: yeniden başlatmada (güncelleme, DUR ile sıfırlama) besleme kesilir ama hat kendiliğinden hızlı boşalmaz.
5. `begin()`: `needInit_ = camera && !camOk_;` İlk açılış başarısız olursa sonraki okuma yeniden dener.

## Okuyamadıklarım

- Sıfırlama ucunun gerçek eşiği ve iç yukarı çekme direncinin değeri: belgelerde yok.
- Modülün içinde sıfırlama ucunda ayrı parça olup olmadığı: modül çizimlerinde yazmıyor.
- Kapanan kameranın kendi akımı: belgede yok; 50 µA varsayımdır.

Betikler: `kamera_curutme_is/betik/` (`egri.py`, `reset_rc.py`, `bosalma.py`, `yeniden.py`, `acilis.py`).
