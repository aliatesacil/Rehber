# v62 — Bileklik başına 10.000 TL'nin altı, özellik kaybı olmadan

Tarih: 2 Kasım 2026. Hesap: [v62_cost_down.py](../../../../scripts/hardware/v62_cost_down.py) → [cost-down.json](cost-down.json). Kur: 49,94 TL/$.

**Bu bir tahmin modelidir.** Satın alma veya fiziksel test yapılmadı. Kalemlerin küçük bir kısmı distribütör fiyatı (nRF9151, MAX30101, TMC2300, STM32U575 benzeri), geri kalanı tahmin.

## Korunan özellikler

Hiçbiri çıkarılmadı:
- ±45° dönen kamera tamburu (0,44 s) ve izole sürüş
- LTE-M/GNSS (nRF9151) ve eSIM
- içerideki çok tonlu kullanıcı motoru
- nabız/SpO₂ (MAX30101)
- konuşma çıkışı
- sızdırmaz tambur kutusu, tuşlar ve vent

## Neler değişti

**1. Parça listesi**
- **Servo döneminden kalanlar çıkarıldı:** INA301 (servo akımı; beklemede de sürekli 700 µA çekiyordu), iki TMAG3001 (servo konumu) ve kapak kilidi parçaları. Akım sınırını artık TMC2300 kendisi yapıyor; tambur açısını TMAG5273 ölçüyor.
- **Titreşim motorunun LDO'su ve ikinci kanalı çıkarıldı:** `ErmTone`, PWM oranını zaten pil gerilimine göre ayarlıyor. Testler 3,4–4,35 V pille geçiyor.
- **Prototipte jenerik coin ERM:** Şart: 3 V'ta ≥11.000 devir/dk, zaman sabiti ≤50 ms. Kalibrasyondan sonra üç ton da en çok %0,4 hatayla ve ≤93 ms'de oturuyor ([erm_tone_test.cpp](../../../../tests/media/erm_tone_test.cpp), 526 senaryo). Seri üretimde 307-105 kalıyor.
- **Prototipte jenerik ePTFE vent.**

**2. Yapım yöntemi**
- **Ana kart:** HDI yerine JLC 6 katman. 43 × 37 mm kart 50 × 50 mm fiyat sınıfında ve via-in-pad ücretsiz.
- **Esnek kartlar:** üç yerine iki. Kamera kablosu modülle birlikte geliyor.
- **Mekanik:** Kasa ve tambur reçine baskı. Çerçeve lazerle kesilmiş alüminyum. Silikon parçalar baskı kalıba dökülüyor.
- **Dizgi:** Tek adette okul/atölyede pasta ve sıcak plakayla. 10 adet ve üstünde ana kartı JLC diziyor (iki yüz, X-ray).
- **Sipariş:** Her tedarikçiye tek sipariş.

**3. Adet**
PCB siparişleri, şablonlar, dizgi kurulumu, kargo ve sarf paketleri sabit giderdir. Kaç bileklik yapılırsa yapılsın bu tutarlar pek değişmiyor, bu yüzden adet arttıkça bileklik başına düşüyor.

## Sonuç: bileklik başına fiyat

Teknisyen işçiliği saati 9,5 $ ile dahildir.

| Adet | Bileklik başına (KDV hariç) | KDV dahil | İşçilik ekip tarafından yapılırsa | Toplam harcama |
|---|---|---|---|---|
| 1 | 18.316 TL | 21.979 TL | 15.469 TL | 18.316 TL |
| 5 | 10.039 TL | 12.046 TL | 8.141 TL | 50.193 TL |
| **10** | **9.358 TL** | 11.230 TL | **7.935 TL** | 93.580 TL |
| **20** | **8.248 TL** | **9.898 TL** | 6.825 TL | 164.963 TL |

- **v61 ile karşılaştırma:** Aynı esasta (KDV hariç, tek adet) v61 46.114 TL idi. v62'de tek adet 18.316 TL; 10'lu pilot üretimde bileklik başına 9.358 TL.
- **STM32'li tasarımda tek adet neden pahalı:** Bir tane yapılırken bile ≈160 $ (≈8.000 TL) sabit gider ödeniyor: 6 katmanlı kart, iki esnek kart, şablonlar, kargo, sarf paketleri. Bu tabloda (STM32U575) tek adet 18.316 TL. Tek bileklik için aşağıdaki ESP32-S3'lü yapılandırma bu sabit giderleri küçültüyor.
- **Seri üretim:** Parça maliyeti v61'deki 83,25 $'dan 81,05 $'a iniyor.
- **Hesaba katılmayan araçlar:** reçine yazıcı, sıcak plaka/sıcak hava istasyonu, mikroskop, güç kaynağı. Okul, fablab veya Deneyap atölyesinde olduğu varsayıldı.

## Tek bileklik (yalnız 1 adet) 10.000 TL'nin altında

Hesap: [v62_single_unit.py](../../../../scripts/hardware/v62_single_unit.py) → [single-unit.json](single-unit.json).

**Yukarıdaki parti tablosuna ek değişiklikler:**
- **Ana işlemci STM32U575 yerine ESP32-S3FH4R2.** Bu çipte kamera arayüzü, JPEG için 2 MB PSRAM, I2S, BLE ve WiFi var. Projenin ESP32-S3 yazılımı hazır, host testleri geçiyor:
  - kamera yakalama (22 senaryo)
  - I2S ses (20)
  - titreşim (30)
  - GNSS UART'ı (16)
  - modem UART'ı (29)
  - modem güç kontrolü (32)
  - nRF9151 kart kontrolü (29 + 602)

  v61'in tambur, ton ve nabız kodları ESP32-S3 için derlendi: 4,8 kB, çift hassasiyetli işlem yok. IO genişletici gerekmiyor, seviye çeviriciler azalıyor.
- **nRF9151 doğrudan pilden besleniyor** (besleme aralığı 3,0–5,5 V). TPS63811 ve harici GNSS LNA'sı çıktı.
- **Ana kart:** standart 4 katman; WLCSP kalmadığı için via-in-pad gerekmiyor.
- **Küçük kartlar:** tek panelde sipariş ediliyor.
- **Sabit esnek kart:** yerine hazır FFC.
- **Sipariş:** JLC/LCSC'den tek koli (nRF9151 onların tedarik hizmetiyle) ve bir pazar yeri kolisi.

**Sonuç:** Hesapta gerçek tek adet fiyatları kullanıldı: nRF9151 20,65 $ (DigiKey AB 17,43 €), ESP32-S3FH4R2 3,99 $ (LCSC). DHL gümrük müşavirliği için en az ≈17 $ sayıldı (forum raporları).

| Sürüm | 1 adet, KDV hariç | 1 adet, KDV dahil | 2 adet birlikte, tanesi KDV dahil |
|---|---|---|---|
| **Tam: LTE-M + GNSS bilekte** (ekip montajı) | 10.206 TL | 12.247 TL | **9.701 TL** |
| Tam, teknisyen 3 saat | 11.630 TL | 13.955 TL | 11.408 TL |
| Telefonla, LTE yuvası boş (ekip montajı) | 8.810 TL | 10.572 TL | 8.026 TL |

- **Tek bileklik, bütün özellikleriyle:** 10.206 TL KDV hariç, 12.247 TL KDV dahil. **10.000 TL'nin altında değil.**
- **10.000 TL'nin altı (KDV dahil) yalnız şöyle mümkün:** iki bileklik aynı siparişlerle yapılırsa, tanesi 9.701 TL.
- **Neden:** Sabit gider (kart siparişi, şablon, kargo, gümrük, sarf) tek adette tamamen o bilekliğe yazılıyor.

**İki sürümde de korunanlar:**
- ±45° dönen, titreşimi bileğe geçmeyen kamera tamburu
- iç titreşim motoru ve 100/150/210 Hz tonlar
- nabız/SpO₂
- konuşma
- tuşlar ve sızdırmaz tambur kutusu

**Telefon sürümünün bıraktığı:** Telefondan uzaktayken kendi LTE bağlantısı ve bilekteki GNSS. Bağlantı telefona BLE/WiFi ile kuruluyor. nRF9151 sonradan takılınca (≈1.600 TL) tam sürüm oluyor.

**Bedeller:**
- STM32'ye özel yazılım ve ana kartın STM32 bölümü ESP32-S3 yoluna geçiyor.
- ESP32-S3 derin uykuda ~8 µA çekiyor (STM32 ~2 µA).
- Harici LNA olmadan GNSS kötü gökyüzü görüşünde biraz zayıflıyor.

**Marj ve varsayımlar:**
- Kalemlerin çoğu hâlâ tahmin; en belirsiz kalem kamera modülü numunesi (30 $).
- Araçlar hesaba katılmadı: reçine yazıcı, sıcak plaka, mikroskop.

## Açık işler

- JLC 6 katmanlı kartta 0,6 mm kalınlık var mı? Yoksa 0,8 mm kart için 0,2 mm yer gerekir.
- Kamera modülü için numune ve küçük parti teklifi. En belirsiz kalem bu: 15–30 $.
- KiCad: ana kartın işlemci bölümü ESP32-S3'e geçirilmeli; servo parçalarının ve motor LDO'sunun silinmesi, TMC2300'ün ve tek ERM sürücüsünün eklenmesi.
- Gerçek siparişlerle fiyat doğrulaması.
