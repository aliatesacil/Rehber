# v68 — Ön eleme için ucuz kavram kanıtı (PoC) prototipi

> **Baskıya hazır kasa ([v73](../../../../mechanical/v73-poc-baski/README.md)):** STL'ler baskı yönünde, desteksiz, tek tablada ≈45 g PETG. Tambur ve servo artık birlikte takılabiliyor (U yuvası). Isıl dişli yerine M2 vida doğrudan direğe; toplam GPS'li 2.864 TL, GPS'siz 2.617 TL.
>
> **6 Kasım 2026 — yalnız stoktaki parçalar ([v72](../v72-poc-stok/README.md)):** v71 listesindeki ESP32-S3 kameralı kart ve birçok parça tükenmişti. Ana kart, 75 mm kamerasıyla birlikte stokta olan **ESP32-CAM + programlayıcı seti** oldu; tuşlar ve pil ölçümü için ADS1115 eklendi. KDV dahil **GPS'li 2.914 TL, GPS'siz 2.667 TL**. Kasa [mechanical/v72-poc-stok](../../../../mechanical/v72-poc-stok/README.md): 70 × 63 × 28 mm, 16/16 kontrol temiz.

> **6 Kasım 2026 — 3.000 TL sınırı ([v71](../v71-poc-3000/README.md)):** PoC'nin tamamı, KDV dahil, **GPS'li 2.524 TL, GPS'siz 2.113 TL**. Bunun 1.804 TL'si mağaza sayfalarından okunan fiyat. Parçaların neredeyse hepsi Direnc.net'ten alınıyor ve kargo ücretsiz. Değişen parçalar: SG90 + 5 V yükseltici (D1602 yerine), PAM8403 (MAX98357A yerine), MPU6050, NEO-6M mini, 400 mAh LiPo. Kasa [mechanical/v71-poc-3000](../../../../mechanical/v71-poc-3000/README.md): 70 × 48 × 28 mm, 16/16 kontrol temiz. **Aşağıdaki parça listesi ve fiyatlar eski.**

> **5 Kasım 2026 düzeltmesi ([v69](../../../../mechanical/v69-poc-gercekci/README.md)):** XIAO ESP32S3 Sense'in kamerası kartlar arası (B2B) bağlantılı ve kamera kablosunu uzatmak kullanılamaz bulunuyor; kamera dönen tambura taşınamıyor. Ana kart **ESP32-S3 N16R8 CAM** kartına (standart 24 pinli kamera soketi) değişti. Kamera **75 mm doğal kablolu** OV2640/OV3660 modülü. Pil şarjı için **TP4056 modülü** + 3,3 V regülatör eklendi. GPS **Beitian BN-180** oldu. Kasa 66 × 48 × 26 mm. Aşağıdaki XIAO pin tablosu artık geçersiz; yeni kartın pinleri kart gelince belirlenecek. Yazılım parçaları (servo tambur, tuşlar ve diğerleri) aynen geçerli.
>
> **Yazılım geliştirme kasası ([v70](../../../../mechanical/v70-poc-gelistirme/README.md)):** Kart üst katta, pencereli geliştirme kapağı + kapalı gösterim kapağı, 4 × M2 ısıl dişli, pil anahtarı; 15 mm hoparlör arka duvarda. Ek parçalar: SK12D07 anahtar, 4 ısıl dişli + 4 × M2 × 6 havşa vida (≈50 TL). Hoparlör 20 mm yerine 15 mm.
>
> **Güncel parça listesi farkı (KDV dahil, tahmin):**
> - XIAO Sense (≈1.000 TL) yerine ESP32-S3 CAM kartı ≈800 TL. Robotistan'da ESP32 tabanlı (S3 olmayan) ESP32-CAM 474–620 TL; S3 sürümü Direnc.net'te var, fiyatı bulunamadı.
> - FPC uzatma kablosu (≈100 TL) yerine 75 mm kablolu kamera ≈200 TL.
> - TP4056 ≈25 TL, regülatör ≈30 TL eklendi.
> - Toplam **≈2.500 TL** (aralık 2.000–3.500).

Tarih: 5 Kasım 2026. Amaç: TÜBİTAK ön eleme turlarında REHBER'in ana işlevlerini **çalışır hâlde göstermek**. Özel devre kartı yok; hazır modüller ve 3B baskı kasa kullanılıyor. Son tasarım (v61–v64) yol haritası olarak yanında sunuluyor.

**Fiyatların çoğu tahmin.** Türkiye fiyatı bulunabilenler kaynağıyla yazıldı. Satın alma ve fiziksel test yapılmadı.

## Neyi gösteriyor, son tasarımdan farkı ne

| İşlev | PoC'de | Son tasarımda (v61–v64) |
|---|---|---|
| Kamera ile metin okuma, sesli okuma | **Var.** ESP32-S3 + OV kamera; OCR telefon/bulut üzerinden; konuşma hoparlörden | Aynı; bağlantı LTE ile |
| İki yöne dönen kamera (±45°) | **Var.** Kamera, 3B baskı tamburda **mikro servoyla** dönüyor; v61'in minimum-sarsıntı profili, 0,46 s | Vidalı mikro adım motoru + TMC2300, jel takozlarla izole, sızdırmaz tambur |
| Frekanslı titreşim (sol/sağ, uyarılar) | **Var.** Coin ERM, 100/150/210 Hz tonlar, ivmeölçerle kalibrasyon | Aynı yazılım; Ø7 mm motor |
| Nabız / SpO₂ | **Var.** MAX30102 modülü (aynı yazmaç haritası; v61 sürücüsü ve algoritması değişmeden çalışır) | MAX30101 (yeşil LED'li) |
| Konum | **Var.** GPS modülü | nRF9151 içindeki GNSS |
| Telefonsuz mobil bağlantı (LTE) | **Yok.** Telefona WiFi/BLE ile bağlanıyor | nRF9151 LTE-M + eSIM |
| Boyut | 62 × 46 × 26 mm ([kasa](../../../../mechanical/v68-poc/README.md)) | 47 × 41 × 9,85 mm |
| Su geçirmezlik | Yok (sıçramaya karşı kapak) | IP67 hedefi |

**Kasa:** [mechanical/v68-poc](../../../../mechanical/v68-poc/README.md): 62 × 46 × 26 mm, 3B baskı PETG, 10/10 kontrol temiz; basılacak STL'ler hazır. Bu kasa XIAO ESP32S3 Sense, 400 mAh LiPo ve mikro servo için tasarlandı.

Kısacası kullanıcının yaşadığı her işlev PoC'de var. Telefondan bağımsız LTE ve küçük/sızdırmaz gövde son tasarıma kalıyor.

## Parça listesi (tek prototip)

| # | Parça | Ne için | Nereden | KDV dahil TL | Fiyatın kaynağı |
|---|---|---|---|---|---|
| 1 | **Seeed XIAO ESP32S3 Sense** (ESP32-S3, 8 MB PSRAM, kamera, mikrofon, LiPo şarj) | ana işlemci + kamera | Robotistan (Sense yoksa Mouser TR) | ≈1.000 | tahmin; Sense olmayan kart Robotistan'da 647 TL, Sense Mouser'da 12,81 € |
| 2 | 24 pin 0,5 mm kamera FPC uzatma kablosu (5–10 cm) | kamerayı tambura taşımak | pazar yeri | ≈100 | tahmin |
| 3 | Mikro servo (1S/3,7 V, 2–4 g); yedek: SG90 | tambur ±45° | AliExpress; SG90 yerli | 80–200 | tahmin |
| 4 | MAX30102 nabız modülü | nabız / SpO₂ | Direnc.net, Görsu Elektronik | ≈55 | Direnc.net 52,93 TL (şu an stokta yok) |
| 5 | ADXL345 ivmeölçer modülü | ERM kalibrasyonu, hareket algılama | yerli | ≈80 | tahmin |
| 6 | MAX98357A I2S yükselteç modülü | konuşma | yerli; Farnell TR (DFRobot DFR0954) | ≈250 | tahmin; Farnell'de 4,4–5,3 € |
| 7 | 8 Ω 1 W mini hoparlör (~20 mm) | konuşma | yerli | ≈40 | tahmin |
| 8 | GPS modülü (ATGM336H + anten ya da NEO-6M) | konum | yerli / pazar yeri | ≈450 | tahmin; yurt dışında 10–15 $ |
| 9 | Coin titreşim motoru 3 V | kullanıcı titreşimi | Robotistan (10×3 mm) | ≈30 | tahmin |
| 10 | N-MOSFET (AO3400 / 2N7002), Schottky diyot, dirençler | ERM sürücü, tuş merdiveni | yerli | ≈30 | tahmin |
| 11 | 2 büyük tuş (12 mm) + başlık | READ / STOP | yerli | ≈30 | tahmin |
| 12 | LiPo 3,7 V 400 mAh (602030), koruma devreli | pil | yerli | ≈200 | tahmin |
| 13 | İnce kablo, delikli pertinaks, konnektör | bağlantı | yerli | ≈100 | tahmin |
| 14 | 3B baskı kasa (PETG) + cırt cırtlı kordon | gövde | atölye + yerli | ≈100 | tahmin |
| | **Toplam** | | | **≈2.550 TL** (aralık ≈2.000–3.500) | |

Karşılaştırma: son tasarımın tek prototipi KDV dahil ≈12.250 TL (v63). PoC yaklaşık **beşte bir** fiyatına.

## Bağlantı planı (XIAO'nun 11 pini)

Kamera, mikrofon ve pil şarjı kartın içinde, dış pinleri kullanmıyor. microSD kullanılmıyor, çünkü D8–D10'u paylaşıyor.

| XIAO pini | GPIO | Bağlantı |
|---|---|---|
| D0 | 1 | servo sinyali (PWM) |
| D1 | 2 | ERM MOSFET kapısı (PWM, 100 k aşağı çekme) |
| D2 | 3 | READ/STOP tuş merdiveni (ADC1) |
| D3 | 4 | sensör kesmesi (MAX30102 + ADXL345, ortak) |
| D4 / D5 | 5 / 6 | I2C: MAX30102 (0x57), ADXL345 (0x53) |
| D6 | 43 | boş (açılışta ROM mesajı yazan pin) |
| D7 | 44 | GPS TX → ESP RX |
| D8 / D9 / D10 | 7 / 8 / 9 | I2S: BCLK / LRCK / DIN → MAX98357A |

**Tuş merdiveni:** 10 k üst direnç. READ 10 k ile toprağa (≈1,65 V), STOP 1 k ile (≈0,3 V). İkisi birden basılırsa STOP sayılır.

**Besleme:** MAX98357A, servo (1S tipi) ve ERM doğrudan pilden; XIAO kendi düzenleyicisiyle.

Pin numaraları Seeed'in XIAO ESP32S3 sayfasıyla montajdan önce bir kez kontrol edilmeli.

## Yazılım: büyük kısmı hazır

| Parça | Dosya | Durum |
|---|---|---|
| Kamera yakalama (SCCB, JPEG) | `firmware/esp32/RehberV10/CameraSccb.cpp` | host testi 22 senaryo |
| I2S konuşma | ESP32 ses adaptörü | host testi 20 senaryo |
| GPS UART | ESP32 GNSS adaptörü | host testi 16 senaryo |
| Frekanslı titreşim + kalibrasyon | `firmware/haptics/ErmTone.h`, `SingleErmHaptic.h` | 526 + 22 senaryo |
| Nabız / SpO₂ | `firmware/health/Max30101.h`, `PpgVitals.h` | 34 senaryo; MAX30102 aynı kimlik (0x15) ve yazmaçlar |
| Yük hakemi (çekimde motorlar durur, akım sınırı) | `firmware/system/LoadArbiter.h` | ≈3 milyon sıralama |
| **Yeni:** servoyla tambur | [ServoDrum.h](../../../../firmware/poc/ServoDrum.h) | test aşağıda |
| **Yeni:** tek pinli READ/STOP | [KeyLadder.h](../../../../firmware/poc/KeyLadder.h) | test aşağıda |

[poc_drum_keys_test.cpp](../../../../tests/poc/poc_drum_keys_test.cpp): **32 senaryo, 323 kontrol geçti.**
- **Servo tambur:**
  - −45 → +45° tarama 0,46 s (v61 profili + 20 ms servo karesi).
  - ±45° = 1000/2000 µs. Ters montaj ve sıfır ayarı destekleniyor; servo durdurucularının ötesine komut gitmiyor. STOP hedefe varmadan durduruyor.
  - Hareket bitip servo yerine oturunca (250 ms) darbe kesiliyor: boştaki servo vızıldamıyor, bilekte hissedilmiyor.
- **Tuşlar:** %20 direnç toleransı ve ±60 ADC gürültüsünde READ, STOP ve ikisi birden doğru ayrılıyor. 20 ms sıçrama önleme; READ basılıyken STOP'a basılırsa STOP olayı geliyor.

Yeni kodun tamamı mevcut kodlarla birlikte ESP32-S3 için derlendi (`-Werror -Wdouble-promotion`): 4,0 kB.

**Yazılacak:**
- ADXL345 sürücüsü (küçük): ERM kalibrasyonu için 1600 Hz örnek toplar.
- Telefon/bulut OCR bağlantısı: WiFi üzerinden görüntüyü gönderip metni alır.
- Bunları birleştiren ana program.

## Jüriye gösterim senaryosu (≈3 dakika)

1. **Okuma:** READ'e basılır. Tambur okuma açısına döner, fotoğraf çekilir, metin telefon/bulut OCR'dan gelir ve hoparlörden okunur.
2. **STOP:** Okuma sırasında STOP'a basılır. Konuşma ve tambur hemen durur.
3. **Yön:** Telefondaki rota adımları bilekliğe gelir. Sol için düşük (100 Hz), sağ için yüksek (210 Hz) titreşim verilir.
4. **Nabız:** Bileklik nabzı ölçüp söyler.
5. **Yol haritası:** Son tasarımın CAD ve KiCad çizimleri (v61–v64) gösterilir: aynı yazılım, küçük ve sızdırmaz gövde, LTE.

## Takvim (2204-A son başvuru: 4 Ocak 2027)

| Hafta | İş |
|---|---|
| 1 | Yerli parçaların siparişi (1–3 gün). Mikro servo AliExpress'ten (2–4 hafta); beklerken SG90 ile başlanır |
| 1–2 | Kasa ve tamburun 3B tasarımı ve baskısı; modüllerin kablolanması |
| 2–4 | Ana program: kamera + OCR + konuşma, titreşim, nabız, GPS |
| 5 | Pil süresi, gösterim provası, video kaydı |

Aralık ortasında hazır olması mümkün görünüyor. Ama bu bir plan; kimse bu süreleri denemedi.

## Riskler

- **XIAO ESP32S3 Sense stoğu:** Robotistan'da yalnız Sense olmayan kart göründü. Sense yoksa Mouser TR'den gelir (≈1 hafta).
- **Kamera FPC uzatması:** Uzun kablo görüntü verisini bozabilir. 5 cm'den kısa tutulmalı; gerekirse kamera saati düşürülür.
- **SG90 ile:** Kasa büyür ve servo daha gürültülüdür. Asıl seçim 1S mikro servo.
- **Pil süresi:** WiFi açıkken tahminen birkaç saat; gösterim için yeterli, günlük kullanım için değil.
