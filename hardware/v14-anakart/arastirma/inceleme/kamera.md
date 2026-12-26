# Kamera bölümü: bağımsız şema incelemesi (v14)

25 Aralık 2026. Bakılan sürüm: `design.json` 02:37 ve aday kart `rehber-v14-aday.kicad_pcb` 02:43.
Kart, kamera modülü ve konnektör elde yok; hiçbir değer ölçülmedi. Sayılar belgeden ya da benim hesabımdandır.
Hesaplar `kamera_betik/hesap.py`, karttaki uzaklıklar `kamera_betik/uzaklik.py` ile yeniden üretilir.

## Sonuç

- Kartı çalışmaz yapan hata bulmadım.
- J4'ün 24 ucunun sırası doğru. Ped yönü de doğru: iki bağımsız yol aynı sonucu verdi.
- Şemayla yazılım taslağı arasında bir uyuşmazlık var: taslak kamerayı erken arıyor.
- Dört küçük sorun daha var; ikisi kartı ilgilendiriyor, biri modül seçimini, biri yalnız notları.

## Bulgular

### KAM-1 (güvenilmez; kart değil, yazılım taslağı): 30 ms bekleniyor, 80 ms gerekiyor

- Şema (R24 notu): sıfırlama ucu beslemeden sonra 7–57 ms düşük kalır, yazılım 80 ms bekler.
- Taslak: `arastirma/yazilim/v14-taslak.patch`, PocCamera.cpp parçası: `CAM_PWR` yükselir, `vTaskDelay(pdMS_TO_TICKS(30))`. `HARITA.md:98` ve `:191` de 30 ms yazıyor.
- Sürücü kendisi yalnız 10 ms ekler (`esp_camera.c`, "Searching for camera address"). Kamera 40. ms'de aranır.
- OV5640 v2.1 §2.7.2 (s. 2-10, 2-11): sıfırlama ucu yükseldikten sonra ≥20 ms beklenir.

| 18k + 2,2 µF | Uç 1,96 V'a (0,7 × 2,8) varır | +20 ms | 40. ms'deki gerilim |
|---|---|---|---|
| Anma, kondansatörün gerilim kaybıyla | 37,8 ms | 57,8 ms | 2,03 V |
| Anma, kayıpsız | 47,7 ms | 67,7 ms | 1,78 V: hâlâ sıfırlamada olabilir |
| En uzun (kondansatör +%20, direnç +%1) | 57,8 ms | 77,8 ms | 1,58 V: hâlâ sıfırlamada olabilir |

- HARITA'daki "≥26 ms" (5 + 1 + 20), sıfırlama ucunun beklemeden yükseldiği duruma aittir; R24 + C28 gecikmesi hesapta yok.
- Hesaba göre bu taslakla kamera bazen bulunamaz. Şemadaki 80 ms doğru ve yeterli.
- `islemci/CURUTME.md` madde 7 "30 ms yetmez" demişti; taslak ve HARITA düzelmemiş.
- Yeniden açılış: ME6211'in blok çiziminde (s. 3) çıkışı boşaltan bir yol yok. C28, hattın ≈0,6 V üstüne kadar algılayıcının iç diyodundan hızlı, gerisi R24 üzerinden yavaş boşalır (≈40 ms zaman sabiti). Uçta 1 V kalmışken yeniden açılırsa düşük darbe garanti değildir (kesin düşük sınırı 0,84 V). OV5640 §2.8 her açılışta elle sıfırlama istiyor.
- Öneri: 30 → 80 ms. Kapattıktan sonra en az 250 ms açmamak; o sırada SDA ve SCL'yi düşük sürmek 2,8 V hattını 2 × 4,7k üzerinden ≈0,1 s'de boşaltır (hesap).

### KAM-2 (küçük): U6'nın girişinde yakın kondansatör yok

- C21'in notu "U5 çıkışı, U6 girişi". Aday kartta C21, U5'in dibinde (1,5 mm) ama U6'nın 1. bacağından **20,3 mm** uzakta. En yakın 2,8 V kondansatörü C27 (100 nF) 16,9 mm uzakta. C24 yakın ama ferritin öbür yanında.
- ME6211 Ver07 s. 1'deki devre girişe de 1 µF koyar; bütün çizelgeler CIN = CL = 1 µF ile ölçülmüş (s. 3–6).
- `v14_board.py`'deki NEAR listesinde C21 yalnız U5.5'e, C22 yalnız U6.5'e bağlı. U6.1 için kural yok; yerleşim aracı bunu bilemez.
- 20 mm iz ≈40 mΩ ve ≈14 nH eder (hesap). Büyük olasılıkla yine çalışır, ama üreticinin devresi değildir.
- Öneri: U6'nın 1. bacağına ≤2 mm'de 1 µF (0402) eklemek ve NEAR listesine yazmak. Ya da U6'yı C21'in yanına almak.

### KAM-3 (küçük): karttaki 1 noktası, konnektörün kendi 1. ucunun karşı ucunda

- AFC05 Rev A üstten görünüş: kapak/ağız aşağıdayken "Pin 1" **solda**.
- Bizim kılıf: ağız aşağıda, ped 1 ve nokta **sağda** (x = +5,75 ve +6,5). Yani nokta parçanın 24. ucunu gösterir.
- Numaralama kamera için doğru, değişmemeli. Tehlike dizgide: noktayı parçanın 1. ucuna eşleyen biri konnektörü 180° çevirmek ister. Kartta ağız yönünü gösteren başka işaret yok.
- 180° dönük parça pedlere oturmaz: 24 lehim ucu, iki tutucu pedin arasındaki boş karta düşer (geometri). Büyük olasılıkla fark edilir, ama iş durur.
- Eski notlara göre yedek F0502-B'nin kitaplık numarası AFC05'in tersi. Bunu kendim okuyamadım: EasyEDA isteği 403 ile reddetti, yeniden denemedim.
- Öneri: karta ağız yönü oku ve "KAMERA 1" yazısı. Sipariş önizlemesinde kapağın kamera köşesine baktığı gözle denetlenmeli; yedek parçaya geçilirse yeniden.

### KAM-4 (küçük): önerilen modülün kablo teması konnektörün istediğinden kısa

- AFC05 Rev A ve F0502-B Rev A1 kabloda en az 3,00 mm açık temas ister.
- MJY5OAF-F3M-V1 (Seeed 114993115) çizimi: 2,5 ± 0,1 mm. Sertleştirici 4 ± 0,1 mm (istenen ≥4,00).
- Temas noktası kablonun ucundan 1,24 mm içeride (AFC05 kesiti). Yani dokunur; ama üretici şartının altında.
- OV5640-8225N ve OV3660 modüllerinde 3,00 mm var, sorun yok.
- `bom/entegre.json` bunu biliyor, hâlâ açık. Öneri: kart sipariş edilmeden modül ile konnektör örneği takılıp 24 uç ölçülsün.

### KAM-5 (küçük): iki notta sayı yanlış ya da eksik

- R21: "1,5 V, 2,8 V'tan ≈1 ms sonra açılır". 10k + 100 nF ile U6'nın izin ucu 0,7 V'a 0,29 ms'de, 1,0 V'a 0,44 ms'de varır (toleransla 0,26–0,49 ms). Sıra yine doğru: U5'in çıkışı ≈0,05 ms'de yükselir ve U6 zaten 2,8 V'tan beslenir. Belge ≥0 ms ister (§2.7.2, t1).
- U6: "en çok ≈0,16 W + 0,10 W". 0,10 W odak motoru olmadan. R31/R32 takılınca U5 0,16 W'a çıkar (277 mA). İkisi de 0,25 W sınırının altında.
- Öneri: yalnız notlar düzelsin, parça değişmesin.

## 1. Uç sırası (J4)

| Uç | Modül çizimlerinde | J4 | Uç | Modül çizimlerinde | J4 |
|---|---|---|---|---|---|
| 1 | STROBE / boş | boş | 13 | XCLK | CAM_XCLK |
| 2 | AGND | GND | 14 | Y8 | CAM_D6 |
| 3 | SDA | CAM_SDA | 15 | DGND | GND |
| 4 | AVDD 2,8 | CAM_AVDD | 16 | Y7 | CAM_D5 |
| 5 | SCL | CAM_SCL | 17 | PCLK | CAM_PCLK |
| 6 | RESET | CAM_RESET_N | 18 | Y6 | CAM_D4 |
| 7 | VSYNC | CAM_VSYNC | 19 | Y2 | CAM_D0 |
| 8 | PWDN | GND | 20 | Y5 | CAM_D3 |
| 9 | HREF | CAM_HREF | 21 | Y3 | CAM_D1 |
| 10 | DVDD 1,5 | CAM_1V5 | 22 | Y4 | CAM_D2 |
| 11 | DOVDD | CAM_2V8 | 23 | AF ya da boş | CAM_AF23 |
| 12 | Y9 | CAM_D7 | 24 | AF ya da boş | CAM_AF24 |

- Gözle okunan çizimler: MJY5OAF-F3M-V1, DCX FD5640 500W-V11, OV5640-8225N, OV3660 (Seeed). Ayrıca iki kart şeması: ESP32-S3-EYE v2.2 J4 ve Seeed genişletme kartı JA1. Uç 1–22 hepsinde aynı.
- MJY çizimi DOVDD'yi 1,8 V yazıyor; algılayıcının sınırı 1,71–3,0 V (OV5640 Tablo 8-3). 2,8 V içeride.

## 2. Ped yönü

**Yol 1, çizimlerden**
1. Modül çizimlerinde merceğe bakarken, baş yukarıda: 1. uç solda, 24. uç sağda. MJY'nin alttan görünüşünde 24 solda, 1 sağda; aynı şey. Temaslar merceğin arka yüzünde.
2. AFC05 kesitinde temas yayı alt kolda: alttan temas. F0502-B başlığı "下接" (alttan temas). Mercek yukarı, temaslar karta: uyuyor.
3. Baş kuzeydeyken 1. uç batıda. Bizim ağız +y'de, sayfada güneyde. 180° çevrilince 1. uç doğuda: x = +5,75. Kılıfta ped 1 orada.

**Yol 2, üretilmiş karttan**
- ESP32-S3-EYE-MB v2.2 kart çizimi (s. 1): baş ve tutucu pedler kuzeyde, pedler batıdan doğuya 1→24. Bakır da bunu söylüyor: ped 2 ve 15 toprağa, 4 kendi kondansatörü olan beslemeye, 10 ve 11 kondansatörlerine gidiyor; 1, 23, 24 boş.
- 180° çevrilince bizim kılıf çıkar.

**Aday kart**
- J4 üst yüzde, 45° dönük. Ped 1 (40,8; 22,7), ped 24 (32,7; 14,6), ağız kamera köşesine (55,4; 0) bakıyor.
- Köşeye doğru bakarken ped 1 solda. Çizimdeki yön bu. Kablo köşeye düz gider.
- Uzun kabloda (MJY 70,5 mm) fazlalık katlanırsa kablo ağza yine köşe yönünden girmek zorunda; 180° katların sayısı çift olur, sıra bozulmaz (geometri).

**Ped ölçüleri** AFC05 Rev A'nın önerdiği çizimle aynı: 0,30 × 0,65; boşluk 1,91; tutucu 0,30 × 1,15; tutucular arası 13,27; y = 0,325 + 1,91 + 0,575 = 2,81.

## 3. Besleme

- ME6211 bacakları (Ver07 s. 2): 1 VIN, 2 VSS, 3 CE, 4 boş, 5 VOUT. U5 ve U6 doğru.
- OV5640 §2.7 (s. 2-9): giriş/çıkış 2,8 V ise dış 1,5 V önerir ve boştayken bütün gücü kesmeyi ister. Şema ikisini de yapıyor.
- Sıra (§2.7.2): DOVDD → AVDD → DVDD, her biri ≥0 ms, yükselme <5 ms. DOVDD ile AVDD aynı hattan birlikte gelir, DVDD ≈0,3–0,45 ms sonra. Uygun.
- PWDN'in toprakta durması OV5640'ta serbest (§2.7.2 madde 3).
- OV3660 v1.3 ön belgesinde bu cümle yok: PWDN'in, DVDD oturduktan ≥5 ms sonra inmesini yazar (§2.4.2 madde 4); bizde hep düşük. Sorun saymadım (çıkarım): yonga kendi açılış sıfırlamasını üretir (§2.5.1), RESETB de ≥8,8 ms düşük kalır. S3-EYE ve Seeed kartı da PWDN'i 10k ile toprağa çeker.
- Akım (Tablo 8-3, dış DVDD): AVDD 40 + DVDD 125 + DOVDD 12 = 177 mA en çok; odakla 277 mA. U5 450 mA verir (ME6211C28, s. 4).
- Düşüm: gereken ≈195 mV (odakla ≈305 mV), eldeki 0,44 V; hat 3,15 V'a inerse 0,35 V. Yeterli. Belge değerleri tipiktir; sıcakta ve odakla 2,8 V ≈2,7 V'a inebilir (tahmin), algılayıcının alt sınırı 2,6 V.
- Isı: yukarıda KAM-5. Kısa çekimde sorun yok. Sürekli yayında U6 sınıra yaklaşır (0,17 / 0,25 W); belge bu sınırın hangi sıcaklıkta geçerli olduğunu yazmıyor.

## 4. Sıfırlama (R24 18k + C28 2,2 µF)

- 0,84 V'a (kesin düşük sınırı) varış: anma 13,0 ms; en kısa 8,8 ms. Gereken ≈6,5 ms (DVDD'den sonra 5 + 1 ms). Uygun.
- Algılayıcının içinde de yukarı çekme var, değeri yazmıyor. 50k olsaydı en kısa süre 6,5 ms olurdu; o zaman da ≥1 ms darbe şartı sağlanır.
- Güç kesilince C28, RESETB'nin iç diyodundan ≈40 mA ile ≈0,1 ms boşalır (hesap). Sınır ±200 mA (Tablo 8-1).

## 5. Mantık düzeyi ve hat dirençleri

- ESP32-S3 yüksek eşiği 0,75 × VDD (v2.2 Tablo 5-4), OV5640 en az 0,9 × DOVDD verir (Tablo 8-3).
- Anma: 2,52 − 2,43 = +93 mV. En kötü kâğıt köşesi (2,744 V ve 3,32 V): −20 mV. S3-EYE 2,8 / 3,3 V ile çalışıyor; 3V3'ü 3,24 V'a indirmek payı büyütüyor. Uygun.
- XCLK 3,24 V, 2,8 V'luk uca girer: sınır DOVDD + 1 V (Tablo 8-1). Uygun.
- SDA/SCL 4,7k ile 2,8 V'a: ESP32'nin iç çekmesi de açıkken ≈2,84 V. OV5640 sınırı 3,0 V. Eşiğe pay ≈254 mV. Uygun.
- XCLK ve PCLK'de 22 Ω uygun; XCLK 6–27 MHz aralığında (20 MHz).

## 6. Odak bağlantıları (R31–R34)

- A ailesi R31 + R32: 24 = 2,8 V, 23 = toprak. MJY çizimi ve Seeed şeması böyle.
- B ailesi R33 + R34: 23 = 2,8 V, 24 = toprak. DCX çizimi böyle.
- Yanlış aile: 2,8 V modülün odak toprağına gider. U5 akım sınırına girer, kamera açılmaz, U5 ısınır; belgede aşırı ısı koruması yazmıyor. R31 + R34 ya da R32'yle R33 birlikte: 2,8 V doğrudan toprağa kısa.
- OV2640 tipi modülde 23 ve 24 veri çıkışıdır (Y1, Y0; eski not, çizimini ben okumadım); bağlantılar takılıysa çıkış kısa olur.
- Dördü de fabrikadan boş ve sayfadaki uyarı doğru. AF-GND modülün içinde öbür toprağa bağlı olmayabilir: "15–23 ≈ 0 Ω" çıkmazsa takmadan önce modül çizimine bakılmalı.

## 7. Kamera kapalıyken kaçak

- R20 (100k) U5'i açılışta kapalı tutar. GPIO16'da açılışta yalnız düşük darbe var (ESP32-S3 v2.2 Tablo 2-2). Aday yerleşim CAM_EN'i GPIO15'e taşıyor; orada da öyle.
- 14 kamera bacağının hiçbirinde açılışta yukarı çekme ya da yüksek darbe yok (ESP32-S3 v2.2 Tablo 2-1, 2-2); GPIO46'da aşağı çekme var, zararsız. USB ile yüklemede GPIO38 düşük sürülür (donanım kılavuzu), zararsız.
- `esp_camera_deinit()` SDA/SCL'nin iç yukarı çekmesini kapatmıyor (`sccb-ng.c` satır 133 açıyor, `i2c_common_deinit_pins` kapatmıyor): 2 × 3,24 V / 49,7k ≈ 130 µA kapalı kameraya akar.
- Taslak yazılım bunu doğru çözüyor: `park()` 14 bacağın hepsini INPUT yapıyor; Arduino 3.3.11'de bu, çekmeyi de kapatıyor (`esp32-hal-gpio.c` satır 133–158). Asıl yazılımda korunmalı.

## 8. Kondansatörler (gerilim altında kalan değer, `bom/pasif.json`)

| Parça | Yer | Kalan | İstenen |
|---|---|---|---|
| C20 4,7 µF | U5 girişi, 1,4 mm | ≈1,7 µF (3,3 V) | 1 µF |
| C21 4,7 µF | U5 çıkışı, 1,5 mm | ≈2,1 µF (2,8 V) | 1 µF |
| C22 4,7 µF | U6 çıkışı, 1,3 mm | ≈3,4 µF (1,5 V) | 1 µF |
| – | U6 girişi | yakında yok | 1 µF (KAM-2) |
| C25, C26, C27 100 nF | J4'ün 4, 10, 11. uçları, 1,3–1,5 mm | – | uçta küçük kondansatör |

## Okuyamadıklarım

- RESETB'nin iç çekme direncinin değeri: OV5640 ve OV3660 belgelerinde yok.
- ME6211C15'in kendi çizelgesi, kısa devre akımı, aşırı ısı koruması: belgede yok.
- C561390 ile C512913'ün EasyEDA/JLCPCB kitaplık yönü: site 403 verdi. Eski notlara dayanıyor.
- MJY kablosundaki 1,5 V ve toprak yolunun direnci: çizimde yok. 70,5 mm kabloda 0,5 Ω olsaydı 125 mA'de 63 mV düşerdi (1,47 → 1,41 V; alt sınır 1,425 V). Algılayıcının iç regülatörü varsayılan olarak açık (0x3031[3] = 0), büyük olasılıkla açığı kapatır. Bu yazmaç uzun kabloyla ölçmeden değiştirilmemeli.
- Gerçek modülün 23/24 kutbu, odak akımı, konnektöre oturması: elde parça yok.

## Kaynaklar

- OV5640 ürün belgesi v2.1: §2.7 (s. 2-9…2-11), §2.8 (s. 2-12), Tablo 8-1, 8-2, 8-3. OV3660 v1.3 §2.4.
- OV5640 modül uygulama notu, Rev 2.13. ME6211 Ver07 s. 1–5. ESP32-S3 v2.2 Tablo 2-2, 5-4.
- AFC05 Rev A, F0502-B Rev A1. Modül çizimleri: `kamera_curutme/pdf/` (mjy, dcx, ov8225, ov3660mod).
- ESP32-S3-EYE-MB v2.2 şema ve kart çizimi. esp32-camera ve ESP-IDF kaynağı: `inceleme/kamera_kaynak/`.
