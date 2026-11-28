# v63 — 12 bin TL seviyesinde en iyi parçalar ve en uygun birleşim

Tarih: 3 Kasım 2026. Hesap: [v63_optimal_build.py](../../../../scripts/hardware/v63_optimal_build.py) → [optimal-build.json](optimal-build.json). Yazılım kuralı: [LoadArbiter.h](../../../../firmware/system/LoadArbiter.h), test: [load_arbiter_test.cpp](../../../../tests/media/load_arbiter_test.cpp).

**Bu bir tahmin ve tasarım modelidir.** Satın alma, teklif ve fiziksel test yapılmadı. KiCad ana kartı henüz çizilmedi.

## 1. Seçim nasıl yapıldı

**Seçenekler:** Her işlev için aday parçalar fiyatlarıyla (tek adet; teklif ya da tahmin) ve sekiz ölçütteki kalite puanlarıyla (0–10) listelendi. Ağırlıklar, görme engelli bir kullanıcının önceliklerine göre konuldu:

| Ölçüt | Ağırlık |
|---|---|
| Kamera / okuma | 5 |
| Titreşim, navigasyon, sessiz sürüş | 4'er |
| Konuşma, dayanıklılık, pil | 3'er |
| Sağlık | 2 |

**Çözüm:** Bir optimizasyon çözücüsü (CP-SAT) toplam puanı en yükseğe çıkaran birleşimi buldu.

**Kısıtlar:**
- Bütçe: tek bileklik, KDV dahil en çok **12.250 TL**. Bu, kabul ettiğin seviye.
- ESP32-S3'ün pin sayısı.
- Zorunlu şartlar puanla takas edilmedi:
  - Kameranın hareketi bilekte hissedilmemeli (TMC2300 şart).
  - Pilde belgelenmiş koruma devresi ve sıcaklık sensörü olmalı (giyilebilir cihaz güvenliği).

**Sonuç:** Bu fiyat seviyesinde verilen puanlarla en iyi birleşim, v62'deki tam sürümle aynı çıktı: **KDV dahil 12.247 TL** (KDV hariç 10.206 TL), puan 522. Bütçe yalnız bu fiyat seviyesinde tutulursa daha iyi bir birleşim yok.

## 2. Seçilen parçalar

| İşlev | Parça | $ (tek adet) |
|---|---|---|
| Ana işlemci | ESP32-S3FH4R2 (4 MB flash, 2 MB PSRAM in package) + crystal + chip antenna | 4,6 |
| LTE + GNSS | nRF9151 LTE-M/NB-IoT + GNSS SiP + ST4SIM-200M eSIM | 23,65 |
| GNSS güçlendirici | none (nRF9151 internal LNA) | 0,0 |
| Modem beslemesi | nRF9151 straight from the battery | 0,0 |
| Antenler | generic LTE flex + GNSS chip antenna + u.FL | 4,3 |
| Nabız/SpO₂ | MAX30101 (red, IR, green) | 11,7 |
| İvmeölçer | LIS2DW12 | 1,6 |
| Kullanıcı titreşim motoru | generic 3 V coin ERM (>= 11,000 rpm, tau <= 50 ms) | 0,6 |
| Tambur motor sürücüsü | TMC2300 StealthChop | 3,42 |
| Tambur açı sensörü | TMAG5273 3D Hall (I2C) | 1,5 |
| Ses yükselteci | MAX98357A I2S class-D (WLCSP/TQFN) | 2,6 |
| Hoparlör | LS401 waterproof micro speaker | 3,0 |
| Pil | 270 mAh LiPo with PCM + NTC (named cell maker) | 6,0 |
| Vent | generic ePTFE adhesive vent | 0,5 |
| Kasa ve mekanik | in-house resin print + PC window + Al frame + cast silicone | 8,0 |
| Kamera | OV3660 + M5 FL2.9 lens, custom 6x6 mm module (sample) | 30,0 |
| Ortak parçalar | BQ25628, TPS63802, TPS62840, LDOs, load switches, logic/level shift, ERM FET, stepper, gel/V-rings, keys | 17,9 |

Sabit giderler 68,0 $ (kart siparişleri, şablon, kargo, sarf). Gümrük 17,0 $. Kur 49,94 TL/$.

**Elenen seçenekler:**
- **ESP32-S3R8 (8 MB octal PSRAM) + 8 MB flash:** pin bütçesini aşıyor: octal PSRAM 5 pin (GPIO33–37) alıyor.
- **MAX30102 (red, IR):** daha pahalı (+84 TL) ve kalite puanı daha düşük (-2).
- **DRV8833 voltage-mode H-bridge:** bir şartı bozuyor: kameranın hareketi bilekte hissedilir.

## 3. Bütçe artarsa yükseltme sırası

Sıra, 100 TL başına kalite artışına göre. Son sütun, o satıra kadar bütün yükseltmeler yapılırsa toplam fiyat (KDV dahil).

| Yükseltme | Ek fiyat | Puan | Birikimli toplam |
|---|---|---|---|
| SKY65943-11 GNSS LNA + SAW | +120 TL | +8 | 12.367 TL |
| Gore VE80510 | +150 TL | +9 | 12.517 TL |
| Precision Microdrives 307-105 | +204 TL | +10 | 12.721 TL |
| TPS63811 buck-boost modem rail | +132 TL | +6 | 12.853 TL |
| branded LTE flex (Molex/Taoglas class) + GNSS chip + u.FL | +210 TL | +8 | 13.063 TL |
| MJF PA12 body from a service bureau (+ same window, frame, silicone) | +1.199 TL | +9 | 14.262 TL |

## 4. Nasıl birleştiriliyor

```mermaid
flowchart LR
  BAT["LiPo 270 mAh (PCM+NTC)"] --> CHG["BQ25628 şarj + yol"]
  CHG -->|VSYS| NRF["nRF9151 LTE-M/GNSS (doğrudan pil)"]
  CHG -->|VSYS| BB["TPS63802 3,3 V"] --> ESP["ESP32-S3FH4R2"]
  CHG -->|VSYS| BK["TPS62840 düşük Iq"] --> SNS["MAX30101 · LIS2DW12 · TMAG5273"]
  BB --> LDO["kamera LDO'ları (yük anahtarlı)"] --> CAM["OV3660 tambur kamera"]
  CHG -->|VSYS| TMC["TMC2300"] --> STP["Ø6 adım motoru → helisel kam → tambur"]
  CHG -->|VSYS| ERM["ERM (FET, PWM)"]
  CHG -->|VSYS| AMP["MAX98357A"] --> SPK["LS401"]
  ESP <-->|UART + RTS/CTS| NRF
  ESP <-->|DVP 8 bit + SCCB| CAM
  ESP <-->|I2C 400 kHz + ortak IRQ| SNS
  ESP -->|STEP/DIR/EN + 1 telli UART| TMC
  ESP -->|I2S| AMP
```

**İki I2C hattı** (adres çakışması yok):
- Ana hat: MAX30101 0x57, LIS2DW12 0x19, TMAG5273 0x35, BQ25628 0x6A.
- Kamera hattı (SCCB): OV3660 0x3C. Ayrı tutuldu, çünkü kamera kapalıyken pinleri ana hattı aşağı çekebilir.

**Pin ataması.** Çözücü 37 pini atadı; yalnız GPIO43 boş kaldı. Kurallar:
- GPIO26–32 paket içi flash/PSRAM'e ayrılı.
- GPIO19/20 USB (şarj yuvası, yazılım yükleme, hata ayıklama).
- Uykudan uyandıranlar (READ, STOP, ortak IRQ) RTC pinlerinde (GPIO0–21).
- Açılışta durumu önemli pinler:
  - GPIO0'a READ tuşu bağlandı: açarken READ basılı tutulursa yazılım yükleme moduna geçer.
  - GPIO45 ve 46'ya açılışta düşük kalması gereken çıkışlar bağlandı (TMC_EN, ERM_PWM; aşağı çekme dirençli). Böylece cihaz açılırken motorlar dönmez.
- GPIO43 açılışta ROM mesajı yazdığı için boş bırakıldı (kapalı bir parçayı beslemesin diye).
- Dört kesme hattı (nabız, ivme, Hall, şarj) tek açık-drenaj hatta birleştirildi; kaynak, durum yazmaçlarından okunuyor.

| Pin | Sinyal |
|---|---|
| GPIO0 | KEY_READ |
| GPIO1 | NRF_TXD |
| GPIO2 | KEY_STOP |
| GPIO3 | NRF_CTS |
| GPIO4 | CAM_D6 |
| GPIO5 | NRF_RXD |
| GPIO6 | NRF_RESET |
| GPIO7 | CAM_HREF |
| GPIO8 | NRF_RTS |
| GPIO9 | NRF_EN |
| GPIO10 | CAM_PWR_EN |
| GPIO11 | I2S_DOUT |
| GPIO12 | I2S_LRCK |
| GPIO13 | I2S_BCLK |
| GPIO14 | TMC_UART |
| GPIO15 | I2C_SCL |
| GPIO16 | I2C_SDA |
| GPIO17 | IRQ_SHARED |
| GPIO18 | TMC_STEP |
| GPIO19 | USB_DM |
| GPIO20 | USB_DP |
| GPIO21 | TMC_DIR |
| GPIO33 | CAM_VSYNC |
| GPIO34 | CAM_XCLK |
| GPIO35 | CAM_SDA |
| GPIO36 | CAM_PWDN |
| GPIO37 | CAM_PCLK |
| GPIO38 | CAM_D7 |
| GPIO39 | CAM_D5 |
| GPIO40 | CAM_D1 |
| GPIO41 | CAM_D3 |
| GPIO42 | CAM_D2 |
| GPIO44 | CAM_SCL |
| GPIO45 | ERM_PWM |
| GPIO46 | TMC_EN |
| GPIO47 | CAM_D4 |
| GPIO48 | CAM_D0 |

**Yük hakemi ([LoadArbiter.h](../../../../firmware/system/LoadArbiter.h)):**
- **Görüntü kuralı:** Kamera çekimdeyken tambur dönmez ve titreşim motoru çalışmaz. Çekim, ikisinin de durmasını bekler.
- **Akım kuralı:** Pilden çekilen tahmini tepe akım 600 mA'yı geçmez (270 mAh pilde ~2C).
  - Modem gönderimi ertelenemez. Gönderim başlayınca, akım sınıra sığana kadar sırayla: konuşma yarı güce iner, tambur durur, konuşma kısa süre durur.
  - Kamera çekimi modem gönderimi sırasında da sürer.
- **Test:** 6 adımlık bütün eylem sıralamaları (2.985.984 sıralama, 35,8 milyon kontrol) iki kuralı da koruyor. ESP32-S3 için 454 bayt.
- **Not:** Tepe akımlar tahmin; ölçümle güncellenmeli.

## Açık işler

- KiCad: ESP32-S3 ana kartı bu pin haritasıyla çizilmeli. ESP32-S3 (7 × 7 mm), STM32'den (4,2 × 4 mm) büyük; kartta yer olup olmadığı henüz bilinmiyor.
- OV3660'ın IO gerilimi (DOVDD) ile ESP32-S3'ün 3,3 V IO'su: seviye çevirici gerekip gerekmediği veri sayfasından doğrulanmalı. Maliyette küçük bir çevirici payı var.
- Tepe akımların ölçülmesi; kamera modülü ve diğer kalemler için gerçek teklif ([teklif listesi](../v62-cost-down/rfq-list.md)).
