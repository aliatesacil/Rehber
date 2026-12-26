# İşlemci modülü ve kart kuralları

Modül: ESP32-S3-WROOM-1-N16R8 (N8R8 de aynı). Tarih: 25 Aralık 2026. Hiçbir şey ölçülmedi, sipariş edilmedi; hepsi belge okuması ve hesap.

**Kaynak kısaltmaları**

- **W** = ESP32-S3-WROOM-1/1U veri sayfası v1.8 — https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf
- **S** = ESP32-S3 veri sayfası v2.2 — https://documentation.espressif.com/esp32-s3_datasheet_en.pdf
- **H** = ESP Hardware Design Guidelines, ESP32-S3, v1.9 (27 Kasım 2026) — https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/esp-hardware-design-guidelines-en-master-esp32s3.pdf (basılı sayfa; PDF sayfası = basılı + 3)
- **EYE** = Espressif ESP32-S3-EYE-MB v2.2 şeması ve kartı — https://dl.espressif.com/dl/schematics/SCH_ESP32-S3-EYE-MB_20211201_V2.2.pdf , https://dl.espressif.com/dl/schematics/PCB_ESP32-S3-EYE_MB_V2.2_20211201.pdf
- **OV5640** = algılayıcı veri sayfası v2.03 — https://cdn.sparkfun.com/datasheets/Sensors/LightImaging/OV5640_datasheet.pdf
- **OV5640-HW** = OV5640 Camera Module Hardware Application Notes R1.0 (19 Nisan 2010) — https://file.hstatic.net/1000180878/file/ov5640_camera_module_hardware_application_notes_r1.0____.pdf (üçüncü kişi kopyası)
- **OV3660** = algılayıcı veri sayfası v1.3, ön belge (13 Mayıs 2011) — dosya `v14/parca/txt/ov3660-sensor.txt`

"Hesap" ve "tahmin" yazan satırlar belgede yazmaz, benimdir.

## 0. Kartı çizmeden önce bilinmesi gerekenler

1. İstenen 18 bağlantının hepsi modülden çıkıyor ve modülün içinde başka işe ayrılmamış. Geriye **15 GPIO** kalıyor; 9'u kısıtsız (1, 2, 4–9, 21), 6'sı dikkat ister (0, 3, 43, 44, 45, 46).
2. **v13'ün 100k/100k pil bölücüsü bu karta aynen taşınamaz.** 27 Kasım 2026 tarihli yeni kural: ölçüm yapılan ADC bacağında açılışın ilk 5 ms'inde gerilim ≤1,4 V ya da >2,0 V olmalı (H s.18). 100k/100k, pil 2,8–4,0 V iken yasak aralığa düşer (hesap). Çözüm: 220k/100k (4,2 V'ta 1,31 V; 13 µA) ya da açılıştan sonra bağlanan bölücü. Kural çipin kuralı; v13'teki XIAO kartında da aynı bölücü var.
3. **Yükselteç ve motor izni GPIO43/44'e konmaz.** Bu ikisi açılışta 45 kΩ ile yukarı çekilidir. MAX98357A seçilirse SD_MODE bacağında 10 kΩ'luk aşağı çekmeyle bile 0,56 V kalır (hesap). 0,355 V'un üstü kapalı sayılmaz, kesin kapalı için 0,08 V'un altı gerekir. GPIO21 en uygunu.
4. **Anten kart dışına 6 mm taşmalı.** Üreticinin önerdiği "her yöne 15 mm boşluk" yaklaşık 48 x 36 x 31 mm boş hacim demektir (hesap); saatte sağlanamaz. Menzil ancak gerçek kutuda, bilekte denenerek bilinir.
5. **Modülün onayı bileğe takılan cihazı kapsamıyor.** FCC belgesi taşınabilir kullanım için ayrı onay istiyor. "Sertifikalı saat" denemez.
6. Kamera 2,8 V G/Ç ile çalışacak: dışarıdan 1,5 V DVDD şart ve kullanılmadığında beslemesi **tamamen kesilmeli** (OV5640-HW s.7, s.12).
7. 3,3 V rayı en az 1 A olmalı (hesap: Wi-Fi 355 + kamera 177 + odak sürücüsü 100 = 632 mA tepe).
8. Kutu kapanmadan GPIO0, EN, TX0, RX0, 3V3, GND deneme pedlerine erişim gerekir. Kutu ultrasonik kaynakla kapatılamaz.

## 1. Bacaklar

Kaynak: W tablo 3-1 s.11–12; S tablo 2-1 s.16–18 ve tablo 2-2 s.18–19; H tablo 9–10 s.16–17. İki Espressif belgesi makineyle karşılaştırıldı, fark yok. İşlevlerin tamamı ve ped konumları `bacaklar.json`'da. WPU/WPD = 45 kΩ iç direnç, IE = giriş açık.

| No | Ad | GPIO | RTC | ADC | Açılış anında | Sonra | Açılış darbesi | Durum |
|---|---|---|---|---|---|---|---|---|
| 1 | GND | – | – | – | – | – | – | toprak |
| 2 | 3V3 | – | – | – | – | – | – | besleme |
| 3 | EN | – | – | – | – | – | – | açma-kapama |
| 4 | IO4 | 4 | evet | ADC1 CH3 | boşta | boşta | düşük 60 µs | boş |
| 5 | IO5 | 5 | evet | ADC1 CH4 | boşta | boşta | düşük 60 µs | boş |
| 6 | IO6 | 6 | evet | ADC1 CH5 | boşta | boşta | düşük 60 µs | boş |
| 7 | IO7 | 7 | evet | ADC1 CH6 | boşta | boşta | düşük 60 µs | boş |
| 8 | IO15 | 15 | evet | ADC2 CH4 | boşta | boşta | düşük 60 µs | KAM_D0 |
| 9 | IO16 | 16 | evet | ADC2 CH5 | boşta | boşta | düşük 60 µs | KAM_D3 |
| 10 | IO17 | 17 | evet | ADC2 CH6 | boşta | IE | düşük 60 µs | KAM_D1 |
| 11 | IO18 | 18 | evet | ADC2 CH7 | boşta | IE | düşük 60 µs + YÜKSEK 60 µs | KAM_D2 |
| 12 | IO8 | 8 | evet | ADC1 CH7 | boşta | boşta | düşük 60 µs | boş |
| 13 | IO19 | 19 | evet | ADC2 CH8 | boşta | boşta | düşük 60 µs + iki kez YÜKSEK 60 µs (toplam 3,2 ms) | USB_D- |
| 14 | IO20 | 20 | evet | ADC2 CH9 | USB_PU | USB_PU | aşağı çekme 60 µs + iki kez YÜKSEK 60 µs (toplam 2 ms) | USB_D+ |
| 15 | IO3 | 3 **strap** | evet | ADC1 CH2 | IE | IE | düşük 60 µs | boş-dikkat |
| 16 | IO46 | 46 **strap** | – | – | WPD, IE | WPD, IE | – | boş-dikkat |
| 17 | IO9 | 9 | evet | ADC1 CH8 | boşta | IE | düşük 60 µs | boş |
| 18 | IO10 | 10 | evet | ADC1 CH9 | boşta | IE | düşük 60 µs | KAM_XCLK |
| 19 | IO11 | 11 | evet | ADC2 CH0 | boşta | IE | düşük 60 µs | KAM_D6 |
| 20 | IO12 | 12 | evet | ADC2 CH1 | boşta | IE | düşük 60 µs | KAM_D5 |
| 21 | IO13 | 13 | evet | ADC2 CH2 | boşta | IE | düşük 60 µs | KAM_PCLK |
| 22 | IO14 | 14 | evet | ADC2 CH3 | boşta | IE | düşük 60 µs | KAM_D4 |
| 23 | IO21 | 21 | evet | – | boşta | boşta | – | boş |
| 24 | IO47 | 47 | – | – | IE | IE | – | KAM_HREF |
| 25 | IO48 | 48 | – | – | IE | IE | – | KAM_D7 |
| 26 | IO45 | 45 **strap** | – | – | WPD, IE | WPD, IE | – | boş-dikkat |
| 27 | IO0 | 0 **strap** | evet | – | WPU, IE | WPU, IE | – | boş-dikkat |
| 28 | IO35 | 35 | – | – | boşta | IE | – | YASAK |
| 29 | IO36 | 36 | – | – | boşta | IE | – | YASAK |
| 30 | IO37 | 37 | – | – | boşta | IE | – | YASAK |
| 31 | IO38 | 38 | – | – | boşta | IE | – | KAM_VSYNC |
| 32 | IO39 | 39 | – | – | boşta | IE (+WPU¹) | – | KAM_SCL |
| 33 | IO40 | 40 | – | – | boşta | IE | – | KAM_SDA |
| 34 | IO41 | 41 | – | – | boşta | IE | – | MIK_PDM_DATA |
| 35 | IO42 | 42 | – | – | boşta | IE | – | MIK_PDM_CLK |
| 36 | RXD0 | 44 | – | – | WPU, IE | WPU, IE | – | boş-dikkat |
| 37 | TXD0 | 43 | – | – | WPU, IE | WPU, IE | – | boş-dikkat |
| 38 | IO2 | 2 | evet | ADC1 CH1 | IE | IE | düşük 60 µs | boş |
| 39 | IO1 | 1 | evet | ADC1 CH0 | IE | IE | düşük 60 µs | boş |
| 40 | GND | – | – | – | – | – | – | toprak |
| 41 | EPAD | – | – | – | – | – | – | toprak |

¹ GPIO39: EFUSE_DIS_PAD_JTAG = 0 (fabrika) ise 45 kΩ yukarı çekme de açık (S s.18).

**Kullanılamayanlar.** GPIO35, 36, 37 (modül 28–30): sekizli PSRAM'e bağlı (W s.12). GPIO26–34 modülden çıkmıyor.

**Strapping** (H s.14–15; W s.13–16). EN yükseldikten sonra en az 3 ms aynı düzeyde kalmalılar.

- **GPIO0**: 1 = flaştan aç. 0 ve GPIO46 = 0 ise indirme kipi. Dış yukarı çekme önerilir, büyük kondansatör konmaz. Kullanıcı tuşu bağlanmaz: basılıyken açılırsa saat ölü gibi görünür.
- **GPIO46**: iç aşağı çekmeli. Dış yukarı çekme konmaz.
- **GPIO45**: VDD_SPI gerilimi. PSRAM'li modülde eFuse ile sabit, bacağın etkisi yok (W s.39). Çıkış olarak serbest.
- **GPIO3**: JTAG kaynağı. Yalnız özel eFuse yazılmışsa okunur; fabrika halinde serbest.

**Açılışta kısa darbe** (S s.18–19). GPIO1–17: 60 µs düşük. GPIO18: düşük ve **yüksek**. GPIO19, 20: iki kez **yüksek**. GPIO0, 21 ve 38–48 listede yok. Motor, yükselteç, anahtar izni 18, 19, 20'ye konmaz.

**UART0 (43, 44).** ROM açılış yazıları varsayılan olarak hem UART0'a hem USB'ye gider (W s.15). TX hattında modül içinde 499 Ω zaten var (W s.39).

**JTAG (39–42).** Varsayılan JTAG USB'den olduğu için bu dört bacak serbest (W s.16). USB-OTG indirme kipinde çip 40'ı yüksek, 39 ve 38'i düşük sürer (H s.19); bunlar kameranın SDA, SCL, VSYNC hatları. Kamera beslemesi o sırada kapalı kalmalı ya da `EFUSE_DIS_USB_OTG_DOWNLOAD_MODE` yazılır. eFuse geri alınamaz; karar ekibin.

**GPIO38, 47, 48.** N16R8 ve N8R8'de üçü de 3,3 V. Yalnız N16R16VA'da 47 ve 48 1,8 V olur; 38 her sürümde 3,3 V (W s.12 dipnot c; S tablo 2-1). **N16R16VA alınmaz**: kameranın 2,8 V'luk HREF ve D7 hatları 1,8 V'luk bacaklara verilemez.

**Uyku ve hold.** Derin uykuda yalnız GPIO0–21 denetlenir (H s.15). Bu bacaklar uyandırabilir. RTC çevre birimleri kapanınca iç çekmeler çalışmaz, tuşlara dış yukarı çekme gerekir. GPIO38–48'i derin uykuda tutmak için ayrıca `gpio_deep_sleep_hold_en()` ister (ESP-IDF Sleep Modes ve GPIO sayfaları).

**Sıcaklık.** R8 modüller −40…65 °C ortam. PSRAM ECC açılırsa 85 °C, bellek 1/16 azalır (W s.3).

## 2. Bağlantı doğrulaması ve boş bacaklar

18 bağlantı tek tek denetlendi (`kod/sina.py`): hepsi modülde var, başka işe ayrılmamış, `firmware/poc/XiaoS3Board.h` ile aynı.

| Boş GPIO | Not |
|---|---|
| 1, 2 | Tuş için uygun. RTC, ADC1. |
| 4 | Pil ölçümü (ADC1_CH3). |
| 5, 6, 7, 8, 9 | Kısıt yok. RTC, ADC1. |
| 21 | RTC, darbe listesinde yok. ADC değil. Yükselteç izni için uygun. |
| 3 | Fabrika eFuse'unda serbest. RTC, ADC1. |
| 0 | Çıkış olabilir ama açılışta yüksek kalmalı. RTC. |
| 45, 46 | Çıkış olabilir (I2S gibi yüksek dirençli girişlere). RTC değil. |
| 43, 44 | Deneme pedi olarak bırakmak en iyisi. RTC değil. |

- Derin uykudan uyandırabilen 11 boş bacak: 0–9 ve 21.
- ADC1'de 9 boş bacak: 1–9. ADC2'den ölçüm yapılmaz; H s.18 ADC1'i öneriyor.
- Kapalı kutu için çipin dokunmatik girişlerine güvenilmez: üretici iletilen girişim (CS) denemesinden geçmediğini yazıyor (W s.26, H s.19).
- Kamera 15 ve 16'yı aldığı için 32,768 kHz kristal takılamaz.
- **Bacak bütçesi dar.** 2 tuş, pil, I2C (2), I2S (3), yükselteç izni, motor izni, kamera anahtarı, istasyon, ivme/ışık = 13. UART pedleri (2) ile 15; yedek kalmıyor. Bir olası dağılım `bacaklar.json` içinde "olasi_dagilim_onerisi" (öneri, denenmedi).

**Kamera hatlarının sırası (hesap).** Soket modülün alt kenarının altında ve 24 numaralı uç soldaysa verilen harita 17 çapraz hat çifti üretir. Aynı 14 GPIO yeniden sıralanırsa çapraz 0 olur. Çipte kamera girişleri her GPIO'dan alınabilir (S s.40), yalnız yazılımdaki sabitler değişir. Yeni sıra: D2=15, D1=16, D3=17, D0=18, D4=10, PCLK=11, D5=12, D6=13, XCLK=14, D7=47, HREF=48, VSYNC=38, SCL=39, SDA=40. Çizilmedi; soket ters dönerse sıra da ters çevrilir.

## 3. Anten, ölçüler, pedler

**Yerleşim** (H s.28–31, şekil 24–26).

- Anten ana kartın dışına taşar, besleme noktası kart köşesine yakın durur.
- WROOM-1'de besleme noktası üstten bakışta **sağda**, 40 numaralı bacak tarafında (W şekil 10-1 s.42; H şekil 24). Önerilen iki yer: anten üst kenardan taşar ve modül sağ köşededir, ya da bunun saat yönünde 90° dönmüşü.
- Taşamıyorsa kart, antenin altından ve iki yanından kesilir. Modül kartın ortasına konup delik açılmaz.
- Şekil 26: beslemenin karşı yanında (1 numaralı bacak tarafı) en az 15 mm, besleme yanında kart kenarına en çok 2 mm, anten ucunun ötesinde en çok 1 mm. Toplam 33–35 mm genişlik ister (hesap).
- Antene yakın yerde bol toprak bakırı ve sık geçiş olur. Saat, USB ve UART hatları antenden uzak durur (H s.26, s.28).
- Kutu içinde her yöne en az 15 mm önerilir. Son ürün hız ve menzil için denenmelidir (H s.30). ESP-FAQ: 15 mm çevrede bakır, iz, parça olmasın; metal kapak olmasın — https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/hardware-design.html
- Örnek: Espressif'in EYE kartının çiziminde antenin altı 18 x 6,4 mm boş. İki yandaki 6 mm'lik parçaların kökünde 8'er delik var; üretimden sonra koparılan parça olabilir (tahmin). Koparılınca anten bütünüyle dışarıda kalır.
- KiCad ayak izindeki yasak bölge 48 x 21 mm, bütün katmanlar.

**İnsan bileği.** Üç Espressif belgesinde (W, S, H) beden yakınlığı hakkında tek söz yok (metin arandı). En yakın resmi söz onay belgesinde: FCC belgesi (2AC7Z-ESPS3WROOM1, 21 Ocak 2022) taşınabilir kullanım (2.1093) ve farklı anten için ayrı onay istiyor — https://documentation.espressif.com/ESP32-S3-WROOM-1%20FCC%20Certification.pdf . CE belgesi (26 Ocak 2022) sağlık için EN 50665 ve EN IEC 62311 gösteriyor, mesafe yazmıyor — https://documentation.espressif.com/ESP32-S3-WROOM-1%20CE%20Certification.pdf . Başka üretici (Silicon Labs MGM240P) bedene çok yakın modülün menzilinin düşeceğini yazıyor; belge 403 verdi, yalnız arama özetinde görüldü. dB olarak kayıp: **bulunamadı**.

**WROOM-1 mi, 1U mu?**

| | WROOM-1 | WROOM-1U |
|---|---|---|
| Ölçü | 18 x 25,5 x 3,1 mm (±0,2; ±0,15) | 18 x 19,2 x 3,2 mm |
| Anten | Kart üstü, 18 x 6 mm | U.FL / MHF I, 1,25 mm yüksek; merkezi sağdan 3,0, üstten 2,46 mm |
| Kartta kapladığı | Anten taşarsa 19,5 mm boy | 19,2 mm boy, anten yasağı yok |
| Ek parça | yok | Dış anten; önerilen kazanç en çok 2,33 dBi, farklı anten ek deneme isteyebilir (W s.44) |

Dış anten sihirli çözüm değil. Örnek Taoglas FXP74: 47 x 7 x 0,1 mm, 100 mm kablo, 4 dBi (2,33 dBi sınırını aşıyor) — https://www.taoglas.com/datasheets/FXP74.07.0100A.pdf . Kendi grafiğinde (s.13) 2,44 GHz'de geri dönüş kaybı metale 5 mm'de −6, 10 mm'de −10, 15 mm'de −14, 20 mm'de −18 dB (grafikten okundu). Pil de metaldir. v13'teki kit anteni 37,4 x 17,5 mm (v13 README).

**Ped ve lehim** (W s.41–48).

- 40 ped 1,5 x 0,9 mm, aralık 1,27 mm; yan sütunların arası 17,5 mm; pedler modülden 0,5 mm taşar. Kart kenarı ile 1 ve 40 numaralı pedin arasında 1,04 mm kalır.
- Isı pedi: 0,9 mm'lik 9 kare, ara 0,5 mm, toplam 3,7 x 3,7 mm; merkezi 1 numaralı kenardan 7,5 mm, alttan 10,29 mm; aralarda 12 geçiş. Lehimlemek zorunlu değil.
- KiCad ayak izi `RF_Module.pretty/ESP32-S3-WROOM-1.kicad_mod` veri sayfasıyla karşılaştırıldı: 40 pedde fark 0,0 mm.
- MSL 3 (açıldıktan sonra 168 saat), tek reflow, tepe 235–250 °C. **Ultrasonik kaynak ve yıkama yasak** (W s.48).

**Katmanlar** (H s.20): 1 = parça ve işaret; 2 = kesintisiz toprak, iz yok; 3 = besleme ve toprak; 4 = az iz, parça yok. "Parçalar tek yüzde" hedefiyle uyumlu.

## 4. Besleme

- 3V3: 3,0 / 3,3 / 3,6 V. Mutlak sınır da 3,6 V. Kaynak en az 0,5 A (W s.27).
- Kondansatör: modülün 3V3 bacağında 22 µF + 0,1 µF (W şekil 9-1 s.41). Kart girişinde en az 10 µF ve ESD diyodu (H s.5).
- İz genişliği: ana 3,3 V en az 0,635 mm (25 mil), diğerleri 0,254 mm (10 mil); katman değişiminde en az 2 geçiş (H s.22).
- EN: 10 kΩ + 1 µF, kısa iz, boşta bırakılmaz. Hesap: 0,75 x VDD'ye 13,9 ms'de çıkar; gereken 50 µs. **Pilli cihazda yalnız RC yetmeyebilir**; H s.9 yaklaşık 3,0 V eşikli gözetim entegresi istiyor.
- Brownout: fabrika ayarı 2,44 V (seviye 7), yani 3,0 V alt sınırının altında. 2,56–3,30 V arasına yükseltilebilir; 2,98 V = seviye 3. Üretici bu değerlere "tahmini" diyor (ESP-IDF v5.5 `components/esp_hw_support/power_supply/port/esp32s3/Kconfig.power`).

| Durum (3,3 V, 25 °C) | Akım | Kaynak |
|---|---|---|
| Wi-Fi gönderme, 802.11b 1 Mbps 20,5 dBm | 355 mA tepe | W tablo 6-4 s.28, %100 gönderme |
| Wi-Fi 11g / 11n HT20 | 297 / 286 mA tepe | aynı |
| Wi-Fi alma | 95–97 mA | aynı |
| Bluetooth LE 20 / 9 / 0 dBm | 344 / 202 / 187 mA tepe | W tablo 6-5 s.28 |
| Modem uykusu, 240 MHz boşta | 32,9–47,6 mA | W tablo 6-6 s.29 |
| Modem uykusu, 80 MHz boşta | 22,0–36,1 mA | aynı |
| Modem uykusu, 40 MHz boşta | 13,2–18,8 mA | aynı |
| Hafif uyku | 240 µA + 140 µA (8 MB sekizli PSRAM) | W tablo 6-7 s.30 |
| Derin uyku | 7 µA (RTC bellek), 8 µA (+ RTC çevre) | aynı |
| EN düşük | 1 µA | aynı |
| Wi-Fi bağlı, otomatik hafif uyku, DTIM 1 / 3 / 10 | 2,45 / 1,33 / 0,93 mA ortalama | ESP-IDF düşük güç Wi-Fi sayfası; tek okuma |

Çizelge yalnız çipindir. Kamera, IMU, regülatör ve bölücü akımları ayrıca eklenir.

## 5. USB ve yazılım yükleme

- GPIO19 = D−, GPIO20 = D+. Çipe yakın seri direnç yeri (22 ya da 33 Ω) ve toprağa kondansatör yeri ayrılır, kondansatör takılmaz (H s.19). W şekil 9-1 0 Ω gösteriyor.
- 90 Ω ±%10 fark çifti, paralel ve eşit boy, az geçiş, altında kesintisiz toprak (H s.30).
- ESD: EYE kartında veri hatlarında LESD8D3.3CAT5G, VBUS'ta LESD5D5.0CT1G.
- USB'den yükleme genelde kendiliğinden olur. Üç durumda GPIO0 gerekir: flaş boşken ilk yükleme (H s.35), yazılım USB'yi kapatırsa ya da bacakları başka işe verirse (H s.36), çip derin uykudayken, çünkü USB aygıtı kaybolur (ESP-IDF USB Serial/JTAG sayfası).
- Düğme şart değil. **Kutu kapanmadan önce erişilecek pedler yeter:** GPIO0, EN, TX0, RX0, 3V3, GND. H s.36 UART pedlerini de istiyor, çünkü RF deneme yazılımı yalnız UART'tan çalışıyor.
- Kutu kapandıktan sonra yol yalnız USB ya da kablosuz güncellemedir. Bozuk yazılım USB'yi kapatırsa kutu açılmadan kurtarılamaz.

## 6. Kamera, mikrofon, I2S

Espressif'in kılavuzunda DVP, PDM ve I2S için ayrı kural **yok** (metin arandı). Aşağıdakiler algılayıcı ve parça üreticilerinden.

**DVP hatları**

- OmniVision (OV5640-HW s.16): XCLK olabildiğince kısa; PCLK, veri hatlarıyla aynı boyda; modülün esnek kablosu olabildiğince kısa; XCLK ve PCLK, ESD/EMI parçasını başka hatla paylaşmaz. mm olarak sınır **verilmiyor**.
- S3 en çok 40 MHz PCLK alır (S s.52). OV5640'ın tipik PCLK'i 48, OV3660'ınki 54 MHz. Espressif sürücüsü JPEG'de ikisini de yaklaşık 10 MHz'e indiriyor (esp32-camera ov5640.c, ov3660.c yorum satırları). PLL ayarını elle değiştiren bu sınırı denetlemeli.
- 10 MHz'de 50 mm'lik iz 0,35 ns gecikme yapar, periyot 100 ns (hesap). Boy eşitleme kritik değil; amaç gürültü.
- Seri direnç: EYE bütün DVP ve SCCB hatlarında, modülün hemen yanında 0 Ω yeri bırakmış. Waveshare hiç koymamış. Öneri (tahmin): XCLK'te modül yanında, PCLK'te soket yanında 22–33 Ω yeri; diğerlerinde yer varsa 0 Ω.
- XCLK 20 MHz'in katları 2400, 2420, 2440, 2460, 2480 MHz'e düşer (hesap). XCLK ve PCLK antenden uzak, toprakla çevrili, tek katmanda gitsin.
- SDIO kuralı yalnız benzetme olarak kullanılabilir: 50 Ω, ±1,27 mm eşitleme, en çok 50,8 mm (H s.32).
- AGND ve DGND modül dışında tek noktada birleşir (OV5640-HW s.3); EYE ve Waveshare 0 Ω ile birleştirmiş.

**Kamera beslemesi ve düzeyler**

- S3'ün yüksek eşiği 2,475 V. DOVDD 1,8 V'ta çıkış 1,62 V, yetmez. **DOVDD 2,8–3,0 V olmalı.** O zaman çıkışın garanti değeri yaklaşık 2,52 V, pay yalnız 45 mV (hesap: 0,9 x DOVDD, 25 pF yükte). LDO düşük toleranslı seçilmeli; DOVDD üst sınırı 3,0 V.
- DOVDD 2,8 V ise DVDD 1,5 V dışarıdan gelir, iç regülatör ısınır (OV5640-HW s.7, s.12). Üç besleme gerekir.
- Açma sırası DOVDD, AVDD, DVDD; kapama tersi. Beslemeden RESET'in yükselmesine kadar en az 6 ms, SCCB'ye kadar 20 ms daha (OV5640-HW s.13).
- Bu gerilimde bekleme kipi önerilmiyor; besleme anahtarla kesilir (OV5640-HW s.7 ve OV3660 bölüm 2.4 aynı şeyi söylüyor). Kapalıyken kamera bacağına en çok 1,0 V gelebilir (OV5640 tablo 8-1). Bu yüzden XCLK düşük tutulur, **SCCB yukarı çekmeleri kameranın 2,8 V'una** bağlanır. (OV5640-HW s.14 kamera kapalıyken SCCB'nin hattı serbest bıraktığını yazıyor; veri sayfasının sınırı daha sıkı, ona uyuldu. EYE ve Waveshare 3,3 V'a çekmiş.)
- RESET'e 3,3 V itme-çekme çıkış bağlanmaz, DOVDD'ye kaçak yapar (OV5640-HW s.6). 10 kΩ ile DOVDD'ye çekmek ve kondansatör yeter.
- Akım, tam çözünürlük JPEG: OV5640 137 mA tipik, 177 mA en çok (OV5640 s.8-2); OV3660 98 mA tipik. Odak sürücüsü ayrıca 100 mA'ya kadar.
- **Odak uçları üreticiden üreticiye ters.** Seeed odaklı modül: 23 = AF-GND, 24 = AFVDD 2,8 V. Waveshare şeması: 23 = AF_VDD, 24 = AF_GND. Modül seçilmeden bu iki uç sabit çizilmez; 0 Ω ile çevrilebilir bırakılır.

**PDM mikrofon**

- Donanımdaki PDM→PCM çevirici yalnız I2S0 girişinde. Mikrofon I2S0, yükselteç I2S1 (ESP-IDF I2S sayfası). Kamera LCD_CAM kullanır, çakışmaz.
- Besleme bacağına 1 µF (Infineon IM66D132H v1.2 s.9, s.13) ya da 100 nF + 10 µF (MSM261D3526H1CPM v1.2 s.13), hemen yanına.
- Seri direnç: Infineon veri ucunda yaklaşık 100 Ω; Goertek SD18OB261 (v1.0 s.16) veri hattında mikrofona yakın sönüm direnci öneriyor; EYE'nin I2S mikrofonunda 33 Ω. Öneri: veri hattında mikrofon yanında 33–100 Ω, saat hattında modül yanında 22–33 Ω yeri.
- Saatin yükselme süresi en çok 6 ns (Goertek), 13 ns (Infineon), 20 ns (MEMSensing).
- Saat 2,048 MHz: MSM261D ve SD18OB261 için uygun aralıkta. IM66D132H'de 1,91–2,09 MHz aralığına düşer, uygundur; ara frekanslar yasak.

**I2S yükselteç (MAX98357A seçilirse)**

- VDD'de 0,1 µF + 10 µF; geniş ve kısa hoparlör izleri; işaret hatlarının çevresinde toprak dolgu (MAX98357A/B veri sayfası s.33). Seri dirençten söz etmiyor.
- Giriş eşiği 1,3 V, 3,3 V ile uyumlu. BCLK = 32, 48 ya da 64 x LRCLK.
- SD_MODE'da içeride 100 kΩ aşağı çekme var. Çekmesi olmayan bir GPIO'ya (21) bağlanırsa açılışta kapalı kalır.
- Hoparlör çıkışları kare dalgadır; anten ve mikrofondan uzak durur (tahmin).

## 7. Okunamayan ve belirsiz kalanlar

- Technical Reference Manual açılamadı (10 MB sınırı). Yerine ESP-IDF belgeleri ve başlık dosyaları okundu.
- Bilekte dB kaybı, plastik kalınlığının etkisi, DVP için mm sınırı: üretici sayısı bulunamadı.
- ESP-IDF, ESP-FAQ, Kconfig ve sürücü dosyaları web aracının özetinden okundu, ham metinden değil.
- Yeni ADC kuralı için yalnız "açılışı etkileyebilir" deniyor (H s.9); nedeni ve hangi çip sürümlerini kapsadığı yazmıyor. Yalnız ADC olarak okunan bacaklar için mi, bütün GPIO1–20 için mi olduğu da açık değil; ben birincisi diye okudum.
- OV5640-HW 2010 tarihli ve üçüncü kişi sitesinden; veri sayfasıyla çelişirse veri sayfası geçerli (belgenin kendi sözü).
- Alınacak kamera modülünün uç sırası, özellikle 23–24, kendi çiziminden doğrulanmalı.

## 8. Dosyalar

- `bacaklar.json`: 41 bacak (işlev, açılış durumu, darbe, ped konumu), 18 bağlantı, 15 boş GPIO, kamera soketi, sayılar, 14 yasak
- `kod/bacak_oku.py`, `kod/uret_json.py`, `kod/sina.py`, `kod/ped_karsilastir.py`, `kod/ozet_yaz.py`
- `kaynak/`: okunan belgelerin metni ve şekil görüntüleri
