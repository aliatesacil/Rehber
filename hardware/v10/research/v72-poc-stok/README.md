# v72 — Stoktaki parçalarla PoC prototipi

Tarih: 6 Kasım 2026. Hesap: [v72_poc_stock_budget.py](../../../../scripts/hardware/v72_poc_stock_budget.py) → [budget.json](budget.json). Kasa: [mechanical/v72-poc-stok](../../../../mechanical/v72-poc-stok/README.md). Önceki: [v71](../v71-poc-3000/README.md).

**İstek:** Yalnız şu an Türkiye'de stokta olan parçalar kullanılsın; fiyat 3.000 TL'yi çok aşmasın.

| | Toplam (KDV dahil) | Sınıra kalan |
|---|---|---|
| **GPS'li** | **2.914 TL** | 86 TL |
| GPS'siz (konum telefondan) | 2.667 TL | 333 TL |

- **13 Kasım (2):** [v75 kasasında](../../../../mechanical/v75-poc-gps/README.md) GPS geri eklendi: servo GPIO4'e, GPS GPIO13'e geçti. Cihaz 3.117 TL.
- **13 Kasım:** [v74 kasasında](../../../../mechanical/v74-poc-gelistirme/README.md) GPS çıkarıldı. Sebep: ESP32-CAM'in boş pinlerinin hepsi kullanılıyor, GPS'e pin kalmıyor. Cihaz 2.836 TL.
- **Baskıya hazır kasayla ([v73](../../../../mechanical/v73-poc-baski/README.md)) ısıl dişli gerekmiyor:** GPS'li 2.864 TL, GPS'siz 2.617 TL.
- 2.454 TL'lik kısım o gün stokta görülen fiyat. Kalan 460 TL tahmin: kargo, küçük parçalar, baskı.
- Stok bilgisi Direnc.net ve Robotistan'da ürün sayfasındaki `availability` alanından, Trendyol'da "Sepete Ekle" düğmesinden okundu.
- Sipariş verilmedi. **Stok her gün değişiyor; sipariş günü yeniden bakılmalı.**

## Stok taramasında ne çıktı

v71 listesindeki şu parçalar 6 Kasım'da **tükenmişti**:
- Direnc.net: ESP32-S3 N16R8 kameralı kart, SG90, PAM8403, MPU6050, MAX30102, NEO-6M GPS ve titreşim motoru.
- Robotistan, Direnc.net ve Motorobit'te uygun fiyatlı ESP32-S3 kameralı kart yok. Motorobit'teki modeller 3.000 TL'nin üstünde.
- Trendyol'da stokta bir ESP32-S3 kameralı kart var (1.109 TL), ama kamerası kısa kablolu. Tambura ulaşmak için 75 mm kablolu kamera gerekiyor ve bu kamera tek başına hiçbir yerde stokta yok.
- 75 mm OV2640 yalnız bir **ESP32-CAM setinin** içinde stokta.

## Ana kart neden ESP32-CAM

Sizdeki ESP32-S3-N16R8 DevKit'te kamera soketi yok. Ona kamera bağlamak için:
- 75 mm kamerayı yine aynı ESP32-CAM setinden almak,
- stokta olmayan bir 24 pinli kamera ara kartı,
- iki regülatör (2,8 V ve 1,2 V),
- 10–20 MHz'de çalışan 18 kablo

gerekir. Fiyat aynı kalır, risk artar. Bu yüzden ana kart **setteki ESP32-CAM** oldu. DevKit, parçalar gelene kadar sensör ve titreşim kodunu masada denemek için kullanılabilir.

Bedeli:

| | ESP32-S3 (v71) | ESP32-CAM (v72) |
|---|---|---|
| İşlemci | ESP32-S3, 8 MB PSRAM | ESP32, 4 MB PSRAM |
| USB | Kartta | Setteki ESP32-CAM-MB programlayıcı (USB-C) üzerinden; kasada takılı kalıyor |
| Boş pin | Bol | 6 tane (2, 4, 12, 13, 14, 15) |
| Tuş ve pil ölçümü | Kartın ADC'si | **ADS1115** (I²C). ESP32-CAM'in boş pinleri ADC2'de; ADC2, WiFi açıkken çalışmıyor |
| OCR | Telefonda / bulutta | Aynı. Cihaz yalnız JPEG çekip gönderiyor; OV2640 JPEG'i kendisi üretiyor |

## Parça listesi

| Parça | TL | Nereden (stokta) |
|---|---|---|
| ESP32-CAM + ESP32-CAM-MB USB-C + 75 mm OV2640 (set) | 1.119,00 | Trendyol, kargo bedava. **Sayfada "Son 1 Ürün"**; aynı set Hepsiburada'da 1.149 TL |
| MAX30102 nabız / SpO₂ | 276,50 | Trendyol (Alkatronik); başka satıcıda 179 TL |
| Hoparlör 14 × 20 mm, 1 W 8 Ω | 89,90 | Trendyol (Alkatronik) |
| SG90 servo | 82,94 | Robotistan |
| PAM8403 yükselteç | 21,96 | Robotistan |
| MPU6050 | 121,98 | Robotistan |
| Coin titreşim motoru 10 × 3 mm (3 V'ta 13.500 dev/dk) | 71,36 | Robotistan |
| Sürgülü anahtar, delikli pertinaks, 4 × M2 vida | 52,34 | Robotistan |
| GY-NEO6MV2 GPS + seramik anten (isteğe bağlı) | 246,39 | Robotistan |
| 400 mAh LiPo, koruma devreli, 35 × 25 × 5 | 202,65 | Direnc.net |
| ADS1115 modülü | 145,18 | Direnc.net |
| TP4056 USB-C, LR9102, 1N5819 | 23,58 | Direnc.net |
| Küçük parçalar (2 tuş, MOSFET, direnç, kondansatör, kablo, JST) | ≈60 | tahmin |
| 4 ısıl dişli | ≈50 | tahmin; bu mağazalarda stokta bulunamadı. Yerine M2 vida doğrudan direğe de vidalanabilir |
| PETG kasa (≈45 g) + kordon | ≈100 | tahmin |
| Kargo: Robotistan, Direnc.net, Alkatronik | ≈250 | tahmin; üç sipariş de 1.500 TL'lik ücretsiz kargo sınırının altında |

## Pin ve besleme planı

Pin planı [EspCamBoard.h](../../../../firmware/poc/EspCamBoard.h) dosyasında. Bir pin kartın kendi kullandığı bir pine çakışırsa derleme hata veriyor.

| GPIO | Bağlantı | Not |
|---|---|---|
| 14 / 15 | I²C: MPU6050, MAX30102, ADS1115 | Modüllerin kendi direnci yeterli |
| 13 | SG90 sinyali | |
| 12 | Titreşim motoru MOSFET'i | Açılış pini: 100 k aşağı çekme şart. Açılışta yüksek olursa kart açılmaz |
| 2 | PWM ses → 2 kademe RC → PAM8403 | Açılış pini; RC süzgeç onu düşük tutuyor |
| 4 | Kartın beyaz LED'i | Karanlıkta okuma ışığı |
| ADS1115 AIN0 / AIN1 | READ/STOP merdiveni / pil (100 k + 100 k bölücü) | |

**Besleme:**
- Pil → anahtar → LR9102 → 3,3 V (ESP32-CAM'in 3V3 pini ve sensörler).
- SG90 ve PAM8403 doğrudan pilden. MT3608 çıkarıldı.
- USB takılıyken programlayıcının 5 V'u hem kartı hem TP4056 üzerinden pili besliyor.
- LR9102 400 mA'lık. WiFi gönderirken ESP32 400 mA'ya yaklaşabiliyor. Gerilim düşüp kart kendini sıfırlarsa yapılacaklar: 3,3 V'a 470 µF eklemek ya da WiFi gönderme gücünü düşürmek.

## Yazılım

- **Yeni:** [EspCamBoard.h](../../../../firmware/poc/EspCamBoard.h) — pin planı, ADS1115'ten tuş ve pil okuma, PWM ses. Testi [poc_espcam_test.cpp](../../../../tests/poc/poc_espcam_test.cpp): **248 senaryo, 2.394 kontrol geçti.**
  - Dirençler ±%20, ADS kazancı ±%1, kayma ±40 sayım ve 3,2–3,4 V besleme altında READ, STOP ve ikisi birden her durumda doğru ayrılıyor.
  - Test, hesaplardan birinde 32 bit taşmasını yakaladı (`26400 × 125 × 4095`); 64 bite çevrildi.
- **Derleme:** Servo tambur, titreşim, nabız ve yük hakemiyle birlikte ESP32 için `-Werror -Wdouble-promotion` ile derleniyor; ESP32-S3 için de derleniyor. Mevcut 32 senaryoluk servo/tuş testi yine geçiyor.
- **Yazılacak:**
  - ADS1115 ve MPU6050 sürücüleri.
  - LEDC ile ses örnekleyici (zamanlayıcı kesmesi).
  - ESP32-CAM kamera pin tablosu (esp32-camera'daki AI-Thinker tanımı).
  - Ana program.
