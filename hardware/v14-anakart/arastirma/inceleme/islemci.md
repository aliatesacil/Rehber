# İşlemci: şema incelemesi (v14)

25 Aralık 2026. Bakılan sürüm: `design.json` 02:37, `pinmap.json` 02:18, `yerlesim-aday.json` 02:43. 09:38'de yeniden bakıldı, değişmemişti.
Kart yok; hiçbir şey ölçülmedi ve karta yazılmadı. Sayılar belgeden ya da kendi hesabımdandır.
Hesaplar: `islemci_calisma/kod/` (`esleme.py` bacak eşlemesi, `say.py` atama sayısı, `hesap.py` bu dosyadaki sayılar, `yer.py` ve `yol.py` aday kart).

Kaynak kısaltmaları:
- **W**: ESP32-S3-WROOM-1/1U veri sayfası v1.8
- **S**: ESP32-S3 veri sayfası v2.2
- **H**: ESP32-S3 donanım tasarım kılavuzu (basılı sayfa numarası; PDF sayfası 3 fazla)
- **T**: TPS63802 SLVSEU9D. **R**: TPS3422 SBVS211B
- **IDF**: kurulu Arduino çekirdeği 3.3.11'in kütüphaneleri (ESP-IDF 5.5.5)

## Sonuç

- Kartı çalışmaz yapan hata bulmadım.
- Üç küçük bulgu var. Biri bacak kuralında, biri J7 notunda, biri GPS isteğiyle ilgili.
- Kamera, PDM mikrofon ve I2S1 yükselteç birlikte kurulabilir. Bu, derleme ve sürücü incelemesiyle görüldü; çalıştırılmadı.
- **İşlemcide boş bacak yok:** kullanılabilen 33 bacağın 33'ü dolu.

## Bulgular

### ISL-1 (küçük): hareket algılayıcısının kuralı, derin uykudan uyandıramayan bacağa izin veriyor

- `pinmap.json` IMU_INT için "uyandırma ucu" diyor, ama kuralı `giris`. Bu kural GPIO41 ve 42'ye izin veriyor.
- GPIO41 ve 42 RTC bacağı değil (W s.12, çizelge 3-1: yalnız MTDI/MTMS ve GPIO işlevi var).
- Derin uykuda yalnız RTC bacakları denetlenir (H s.15). `esp_sleep.h` satır 316: ext1 için ESP32-S3'te yalnız 0–21. Satır 377: `esp_sleep_enable_ext1_wakeup_io` RTC olmayan bacakta hata döndürür.
- Öbür yol olan `esp_sleep_enable_gpio_wakeup` her bacakta çalışır ama yalnız hafif uykudan uyandırır (`esp_sleep.h` satır 482–485).
- Bugünkü en iyi aday tam bunu yapmış: IMU_INT = GPIO41. İzin verilen atamaların %33,3'ü böyle (228.614.400'ün 76.204.800'ü).
- Kart basılınca yazılımla düzelmez.
- **Etkisi neden küçük:** bugünkü yazılım derin uyku ve bu kesmeyi kullanmıyor. Hafif uyku GPIO41'den de uyanır. Fark belge değerleriyle 380 µA yerine 8 µA (W s.30, çizelge 6-7): günde 8,9 mAh, 450 mAh pilin %2'si.
- **Öneri:** IMU_INT'in kuralını `tus` yapın ([1, 2, 4, 5, 6, 7, 15, 16]). Geriye 152.409.600 geçerli atama kalıyor; yerleşim araması tıkanmaz. `pinmap.json`'daki bugünkü değer (GPIO1) zaten uygun.
- Uyanma düzeni bu durumda kurulabilir: tuşlar ve algılayıcı düşükte ext1, istasyon yüksekte ext0. Algılayıcının INT1 ucu düşük etkin yapılabilir (LSM6DS3TR-C, H_LACTIVE, s.63).

### ISL-2 (küçük): J7'nin 1. ucu besleme girişi gibi duruyor, değil

- J7'nin uçları: 3V3, GND, D−, D+, EN, BOOT, TX, RX. 5 V ya da pil ucu yok. Not yalnız "ilk yazılım buradan yüklenir" diyor; kartın nereden besleneceğini yazmıyor.
- 1. uca dışarıdan 3,3 V verilir ve pil takılı olmazsa VSYS = 0 olur. U3'ün EN ucu VSYS'e bağlı, PG ucu RST_N'e bağlı.
- PG'nin bu durumdaki hâli belgede yok: T s.13, çizelge 9-1'in her satırı ya girişte gerilim ister (VI > 1,3 V ya da > UVLO) ya da çıkışın 1,8 V'un altında olmasını.
- PG düşük kalırsa RST_N ve EN düşük kalır. İşlemci hiç açılmaz, yükleme olmaz.
- **Öneri:** J7 notuna ve montaj yönergesine şunu ekleyin: "Yüklerken kart pilden ya da J1'den beslenir. 1. uç yalnız ölçüm içindir, buradan 3,3 V verilmez."

### ISL-3 (küçük): GPS için boş bacak yok; nabız ölçer yeni bacak istemez

Kullanıcının isteği: "GPS ve Nabız ölçerde ekle". Bugünkü şema için sonuç:

| Parça | Bağlantı | Yeni bacak | Kartta eksik olan |
|---|---|---|---|
| UART'lı GPS (örnek: Quectel L76K; I2C'si yok, HD v1.0 PDF s.11) | alıcının TX'i | en az 1 | bacak |
| I2C'li GPS (örnek: u-blox MAX-M10S, adres 0x42; veri sayfası R08 s.14, 16) | var olan I2C | 0 | yazılım sürücüsü |
| MAX30102 türü nabız ölçer (adres 0x57; Rev 1 s.29) | var olan I2C | 0 (sorgulanırsa) | 1,8 V besleme (1,7–2,0 V, s.2) ve deriye bakan bir konnektör |

- Bugünkü yazılım GPS'i yalnız dinliyor: `RehberPoc.ino:1036`, `Serial2.begin(9600, SERIAL_8N1, board::GPS_RX, -1)`. Bir bacak yeter.
- **En ucuz yer GPIO44:** CHG_MCU bırakılır, GPS'in TX'i 4,7 kΩ üzerinden bu bacağa gelir. Seri direnç sayesinde J7'nin RX ucu yüklemede yine kullanılabilir. `HARITA.md` de "önce CHG_N bırakılır" diyor. Bedeli: "şarj sürüyor" bilgisi yalnız pil gerilimi ve istasyon ucundan çıkarılır.
- GPS'in TX'i boşta yüksek durur; açılış ayar bacaklarına (0, 3, 45, 46) verilmemeli. GPIO44 bunlardan değil.
- **I2C çekmeleri:** 4,7 kΩ ile 300 ns sınırı hatta en çok 75 pF'a izin verir. İki parça ve deriye giden kablo eklenince 2,2 kΩ (161 pF'a kadar) seçilmeli. MAX-M10S 400 kHz kipini ister, standart kipi desteklemez (s.14); hattı yavaşlatmak bu parçada çare değil. Quectel LC76G'nin örnek devresi de 2,2 kΩ (HD v1.2 PDF s.34).
- Adresler çakışmıyor: 0x42, 0x57, 0x5A, 0x6A.
- Alıcı, anten ve yerleşim seçimi bu incelemenin konusu değil.

## 1. Modül ucu → GPIO

- W s.11–12 çizelge 3-1 metinden yeniden çıkarıldı: 41 uçtan 41'i okundu.
- `v14_schematic.py` içindeki eşleme ile fark yok. `design.json` içindeki U1 ile fark yok.
- Kılıfın ped sırası W şekil 3-1 ile aynı.
- GPIO35, 36, 37 (28–30. uçlar) boş. Doğru: sekizli bellek bunları kullanıyor (W s.12, b notu).
- GPIO47 ve 48 bu modülde 3,3 V. Yalnız R16V'lilerde 1,8 V olur (W s.12, c notu); U1 notu bunu zaten yasaklıyor.
- 30 sinyal + 3 sabit = 33 bacak. Tekrar yok.

## 2. Açılış ayar bacakları (W s.13–16, s.39; H s.14–15)

| Bacak | Hat | Açılıştaki durum | Sonuç |
|---|---|---|---|
| GPIO0 | BOOT_N | R13 10k yukarı, kondansatör yok | normal açılış |
| GPIO3 | CAM_D3 | boşta, kamera kapalı | fabrika ayarında okunmaz |
| GPIO45 | kurala göre değişir | izin verilen her hat aşağı çekili ya da yüksek dirençli | bellek gerilimi eFuse ile sabit (W s.39) |
| GPIO46 | CAM_D0 | içten aşağı çekili, kamera kapalı | yükleme kipi açık; normal açılışta değeri önemsiz |

## 3. Açılıştaki kısa darbeler (H s.17 çizelge 10; S s.18–19 çizelge 2-2)

- GPIO1–17: 60 µs düşük. GPIO18: düşük ve yüksek. GPIO19: toplam 3,2 ms. GPIO20: 2 ms. GPIO21 ve 38–48 listede yok.
- `kapali_baslar` kuralı 18, 38–40, 43 ve 44'ü dışarıda bırakıyor: doğru. Işık, ses ve kamera kendiliğinden açılmaz.
- 39 açılışta yukarı çekilebilir (S s.17–18, çizelge 2-1, 7. not); kuralın dışında, doğru.

## 4. USB-OTG yükleme kipi (H s.19 çizelge 12)

- 21, 41, 42 giriş. 40 yüksek, 38 ve 39 düşük sürülür.
- `giris` kuralı 38–40'ı dışarıda bırakıyor: doğru.
- CAM_SDA (38) düşük sürülür ama kamera kapalıdır: zararsız. 39 ve 40'taki I2C ya da I2S hatları yalnız sabit düzey görür.

## 5. EN / RST_N zinciri

Üç nesne aynı hatta: U3 PG, U4 /RST ve R11. İki çıkış da açık savaklı (T s.12, R s.3): biri düşürünce hat düşer, çakışma olmaz. J7-5'ten EN düşürülürse 0,25 mA akar.

| Olay | Hesap | İstenen |
|---|---|---|
| Yükselme | (10k + 3k) × 1 µF = 13 ms; 0,75 × VDD'ye 18 ms | 3,3 V oturduktan ≥ 50 µs sonra (H s.8) |
| Düşme | 3k × 1 µF = 3 ms; 0,25 × VDD'ye 4,2 ms (PG'nin iç direnciyle ≈5 ms) | sıfırlama ≥ 50 µs |
| U4 darbesi | 320–480 ms | 4,2 ms'den çok uzun: yeter |

- PG ancak çıkış %95'i geçince bırakır (T s.12): EN 3,3 V'tan önce kalkmaz.
- PG %90'da, yani ≈2,92 V'ta düşürür. H s.8–9'un istediği ≈3,0 V'luk gözcünün işini görür.
- PG'den açılışta kısa süre 1,1–1,4 mA geçer; belge "1 mA'e kadar" der (T s.12). Bu bir dayanma sınırı değil, EN yine de sıfıra iner. Sorun saymadım.
- U4: TS = GND, 7,5 s (6–9 s; R s.5). Yalnız DUR basılıyken PB1 = 0,43 V, sınır 0,97 V. OKU da basılıysa Q2 sayacı durdurur.
- DUR takılı kalırsa basış başına tek sıfırlama olur, döngü olmaz (R s.11).
- Direnç ve kondansatör önerilen 10 kΩ ve 1 µF ile uyumlu (H s.8, W s.41). Modülün içinde EN çekmesi yok (W s.39, şekil 8-1); R11 gerekli.
- **Yerleşim notu (bulgu değil):** adayda C12, EN ucundan 17,8 mm uzakta ve EN yolu 24,4 mm. H s.8 bu yolun olabildiğince kısa olmasını ister. Hat 1 µF ile düşük dirençli kaldığı için sorun beklemiyorum. Yer bulunursa C12 alt yüze, 3. ucun dibine konabilir; C13'ün yeri 2. ucun dibinde.

## 6. J7 ile ilk yazılım

- **USB:** D− = GPIO19 (13. uç), D+ = GPIO20 (14. uç). Doğru (W s.41, şekil 9-1). Boş bellekte BOOT ucunu GND'ye değdirip EN'e kısa basmak gerekir (H s.35); iki uç da var. **Yapılabilir.**
- **UART:** TX = GPIO43, modülün içinde 499 Ω var (W s.39). Karşısındaki U7 girişi yüksek dirençli. RX = GPIO44; R18 4,7k şarj yongasını ayırıyor. **Yapılabilir.**
- İki yolda da kart pilden ya da J1'den beslenmeli (ISL-2).
- Açılış yazısı I2S_DIN'e de gider; yükselteç o sırada kapalı, ses çıkmaz.

## 7. Bacak kuralları

| Kural | Denetim | Sonuç |
|---|---|---|
| tus | hepsi RTC bacağı; 0, 3, 18 dışarıda; tuşlarda dış 100k var | doğru |
| olcum | hepsi ADC1 | doğru |
| kapali_baslar | hiçbirinde açılışta yüksek darbe ya da yukarı çekme yok | doğru |
| yukari_cekmeli | 45 ve 46 dışarıda | doğru |
| cikis | karşısı hep yüksek dirençli giriş | doğru |
| giris | MIC_DATA için doğru; IMU_INT için değil | **ISL-1** |
| kamera | LCD_CAM her bacağa bağlanır; 18 kullanılmıyor | doğru |
| deneme_tx, deneme_rx | 43 = U0TXD, 44 = U0RXD | doğru |

- Hiçbir listede 35–37 ya da modülde olmayan bacak yok.
- Adaydaki 16 atamanın hepsi yazılı kurallara uyuyor.
- Pil ölçümü: 4,2 V'ta 1,31 V, dirençler %1 saparsa 1,33 V. Açılıştaki 1,4 V sınırının altında (H s.18).
- İstasyon ucu: 5 V'ta 3,21 V; besleme 3,24 V. Şarj ucu düşükken 0,31 V (içten yukarı çekme açılmalı; dışarıda direnç yok).
- GPIO15 ve 16 saat kristali için ayrılmamış: kurulu çekirdek iç saati kullanıyor (`CONFIG_RTC_CLK_SRC_INT_RC=y`).

## 8. Yazılım: kamera + PDM mikrofon + I2S1 birlikte

- `pinmap.json`'daki 30 bacakla yazılmış deneme taslağı 3.3.11 ile derlenmiş: 974.967 bayt. Derlemeyi bu incelemenin yarıda kalmış önceki denemesi yaptı (`islemci-is/uclu/`). Ben yeniden derlemedim; bacakların aynı olduğunu ve çıkan ELF'i denetledim.
- PDM alıcı yalnız I2S0'da çalışır; sürücü I2S1'de hata verir (`i2s_pdm.c` içindeki yazı: "PDM is only supported on I2S0"). Bugünkü `PocMic.cpp:146` I2S_NUM_0 kullanıyor: doğru.
- DMA: beş çift var (`soc_caps.h` satır 170). Kamera, mikrofon ve ses birer kanal alır; üçü de aynı ayırıcıyı kullanır.
- Kamera saati LEDC kullanmıyor (ELF'te `ledc_timer_config` yok).
- Kameranın denetim hattı I2C 1'de, `Wire` I2C 0'da. Eski ve yeni I2C/I2S sürücüleri birlikte bağlanmamış; açılışta "CONFLICT" durması beklenmez.

Yazılımın uyması gerekenler:
1. Derleme ayarı `esp32s3:PSRAM=opi,FlashSize=16M,USBMode=hwcdc,CDCOnBoot=cdc` olmalı. Genel `esp32s3` kartında CDCOnBoot kapalı gelir (`boards.txt` satır 1191); o zaman `Serial` GPIO43 ve 44'ü, yani I2S_DIN ve CHG_MCU'yu tutar.
2. Yükselteç açıkça I2S_NUM_1 ile kurulmalı. Kendiliğinden seçilirse I2S0'ı kapabilir ve mikrofon açılmaz.
3. I2S ses çıkışı `RehberPoc` içinde henüz yok; bugünkü ses PWM (`PocAudio.cpp`).

## Okunmayan ve doğrulanmayanlar

- ESP32-S3 teknik başvuru kılavuzu (TRM) okunmadı.
- H s.19'daki çizelgenin 38–40'ı her açılışta mı, yalnız USB-OTG yüklemede mi anlattığı tam açık değil; ikinciyi esas aldım. İki okumada da kurallar aynı kalır.
- PG'nin VIN = 0 ve çıkış dışarıdan beslenirken ne yaptığı belgede yok (ISL-2).
- I2C hattının gerçek sığası bilinmiyor.
- Hiçbir şey kartta denenmedi.
