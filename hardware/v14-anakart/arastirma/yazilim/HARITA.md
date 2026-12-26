# Yazılımın karttan istediği (V14 anakartı için harita)

25 Aralık 2026. Depo yalnız okundu, hiçbir dosyası değişmedi. **Hiçbir şey kartta denenmedi.** "Derlendi" yalnız derleyicinin kabul ettiğini söyler.

- Yazılım: `firmware/esp32/RehberPoc/`. Aşağıda yalnız dosya adı yazan satırlar bu klasördedir; ötekilerin yolu yazılı.
- "Hesap", "öneri" ve "tahmin" benimdir; belgede yazmaz.
- Bacakların tamamı: [bacak-onerisi.json](bacak-onerisi.json).

## 0. Kartı çizen için kısa liste

1. Kamera (14 bacak) ve mikrofon (2 bacak) V13'teki yerinde kalabilir.
2. Geriye 15 GPIO kalıyor. Öneri 14'ünü kullanıyor, 15.'si (GPIO0) yalnız BOOT deneme pedi. **Yedek yok.**
3. **Pil bölücüsü 220 kΩ / 100 kΩ olsun** (330/150 de olur). V13'ün 100k/100k'sı ve 1M/1M, pil 2,8–4,0 V iken bacağı açılışta yasak olan 1,4–2,0 V aralığına sokar (ESP Hardware Design Guidelines v1.9, 1.3.11).
4. **İstasyon bölücüsü 10 kΩ / 18 kΩ olsun.** Bugünkü kod bu bacakta iç aşağı çekmeyi açıyor (RehberPoc.ino:959). 100k/150k ile 5 V'ta bacağa 1,29 V gelir, eşik 2,475 V: istasyon görülmeyebilir (hesap).
5. Yükselteç açma bacağı GPIO46 ya da 21 olsun, 43/44 olmasın: o ikisi açılışta yukarı çekili.
6. Kameranın beslemesini kesen bir GPIO gerekiyor (öneri 21). V13 yazılımı kamerayı kapatamıyor.
7. Mikrofonun L/R ucu **GND**. L/R = VDD olan ikinci mikrofonu bugünkü kod okumaz.
8. İvme sensörü: +Y ele, +Z saatin yüzünden dışarı (bölüm 4).
9. Motor sürücüsü (0x5A) ve ivme sensörü (0x6A) aynı I2C'de, 400 kHz, 2,2–4,7 kΩ.
10. Deneme pedleri: GPIO0, EN, 43, 44, 3V3, GND. 43 ve 44 iş görürken de ped olabilir; 44'e 4,7 kΩ seri direnç yeter.
11. Yazılımda **kapanma ya da derin uyku yok**. En derin durum 100 ms'lik hafif uyku dilimleri. "Kapalıyken ≈33 µA" hesabı bugünkü yazılımla tutmaz.

## 1. V13 derlemesi ne kullanıyor?

Derleme: `scripts/firmware/build_poc.sh:42` (`modullu`, `XIAO_ESP32S3:PSRAM=opi`, `-DREHBER_BOARD_V13=1`, `partitions_8mb.csv`). Kart seçimi: PocBoard.h:6. Bacaklar: `firmware/poc/XiaoS3Board.h`.

| İş | GPIO | Tanım (XiaoS3Board.h) | Kullanan kod | Not |
|---|---|---|---|---|
| OKU, DUR tuşu | 1, 2 | :9 | RehberPoc.ino:520–522, :957–958 | DÜŞÜK = basılı, iç yukarı çekme |
| Pil ölçümü | 4 | :10, :36 | RehberPoc.ino:533–538 | Saniyede bir; çarpan 2; varsayılan 11 dB aralık |
| I2C SDA, SCL | 5, 6 | :11 | RehberPoc.ino:988 | 400 kHz; tek aygıt MPU6050 (0x68) |
| Motor | 7 | :12 | RehberPoc.ino:962–963 | LEDC kanal 1, 20 kHz → transistör |
| İstasyon | 8 | :13 | RehberPoc.ino:532, :959 | YÜKSEK = istasyonda |
| Okuma ışığı | 9 | :14 | PocCamera.cpp:328–330 | Yalnız aç/kapa; PWM karede şerit yapar |
| Ses | 43 | :15 | PocAudio.cpp:61–75, :300 | LEDC kanal 2, PWM → RC süzgeç → PAM8403; 16 kHz |
| Yükselteç gücü | 44 | :17, :41 | PocAudio.cpp:233–244 | Sesten 80 ms önce açılır, 600 ms sonra kapanır |
| Mikrofon CLK, DATA | 42, 41 | :20 | PocMic.cpp:146, :155–156 | I2S0, PDM, 16 kHz tek kanal, saat 2,048 MHz |
| Kamera | 14 bacak | :22–23 | PocCamera.cpp:95–113 | XCLK 10, SDA 40, SCL 39, D0–D7 = 15 17 18 16 14 12 11 48, VSYNC 38, HREF 47, PCLK 13; PWDN ve RESET yok |

- Kamera ayrı I2C kapısında (kapı 1, 100 kHz). XCLK 20 MHz (PocCamera.cpp:136), LEDC kanal 7.
- **Bu derlemede olmayanlar:** servo, GPS, ADS1115, VL53L1X, MAX30102, DRV2605L. Deri algılayıcısı olmadığı için saat hep "takılı" sayılır, ≥40 °C deri koruması çalışmaz (RehberPoc.ino:1013).
- `hardware/v13-modullu/dizme.json:259–294` aynı bacakları yazıyor.

**Tuş süreleri** (`firmware/system/BlindButtonUx.h`): çift basış ≤450 ms (:31), DUR uzun 1,5 s (:32, :157), iki tuş birlikte 3 s = SOS (:33, :137). OKU ≥600 ms = soru dinleme (`firmware/poc/PocRuntime.h:598`). Hiçbir iş DUR'u 1,5 s'den uzun tutmayı istemiyor.

## 2. Depodaki hazır sürücüler

| Sürücü | Yer | RehberPoc'ta mı? | Ne kadar denendi? |
|---|---|---|---|
| I2S yükselteç (MAX98357) | `firmware/esp32/RehberV10/Esp32AudioI2s.h:21` (I2S1), `firmware/esp32/RehberV10/AudioSpeech.h:73–80` (kapama sırası) | **Hayır** | Yalnız sahte nesneli bilgisayar testi. Bacakları 38/39/40: kamerayla çakışır |
| I2S ses, basit | `firmware/esp32/RehberKamera/RehberKamera.ino:14–16`, `:146–148` | Hayır, ayrı sketch | Derlendi, kartta denenmedi |
| DRV2605L (ERM ve LRA) | PocHaptic.cpp:79–105, PocHaptic.h:37–39 | Evet, yalnız `ses` derlemesinde (Config.h:69) | Bilgisayar testli; donanımda denenmedi (`firmware/haptics/README.md:188`) |
| MPU6050 | PocBus.h:31–49, PocBus.cpp:66–95 | Evet, üç derlemede | V13 kartında denenmedi |
| LIS2DW12 (yalnız ivme) | `firmware/health/Lis2dw12Fifo.h:39` | Hayır (STM32 hedefleri) | ±2 g: düşme eşiği 2,8 g'yi göremez |
| LSM6DS3TR-C, BMI270, QMI8658 | — | **Yok** | Yazılacak |
| Pil yüzdesi (gerilim eğrisi) | `firmware/poc/CellGauge.h` | Evet | Bilgisayar testli |
| MAX17048 pil göstergesi | `firmware/nrf52/RehberBileklikV03/RehberBileklikV03.ino:56–59` | Hayır (nRF52) | — |
| Şarj yongası | `firmware/nrf52/RehberBileklikV03/RehberBileklikV03.ino:78` (yalnız adı geçiyor) | **Yok**; BQ24074/75'in I2C'si de yok | — |
| Şarj sözleri | `firmware/system/ChargeFeedback.h:97–104` | Evet, ama "doldu" girişi hep `false` (`firmware/poc/PocRuntime.h:3202`) | Bilgisayar testli |
| Kablosuz güncelleme | `firmware/poc/FirmwareUpdate.h:14`, PocUpdate.cpp:76–77 | Yalnız V13 ve imza anahtarı varsa (Config.h:55) | Bilgisayar testli; kartta denenmedi |
| Uyku | `firmware/poc/RestSleep.h:14–15`, RehberPoc.ino:800–808, :839–840 | Yalnız V13 | Bilgisayar testli; akım ölçülmedi |
| Rev A güç kuralları | `firmware/system/RevAPower.h:15–17` | Hayır | Bilgisayar testli |

## 3. V14 için en az değişiklik

### 3.1 Bacaklar

Kamera, mikrofon, tuşlar, pil, I2C, istasyon ve ışık V13'le aynı. Değişenler:

| GPIO | V13 | V14 önerisi | Neden |
|---|---|---|---|
| 7 | motor | I2S BCLK | Motor DRV2605L'ye geçiyor |
| 43 | ses PWM | I2S DIN | Açılışta ROM yazısı çıkar; yükselteç o sırada kapalı |
| 44 | yükselteç gücü | /CHG (şarj sürüyor) | Açılışta yukarı çekili; /CHG'nin istediği de bu |
| 45 | — | I2S LRCLK | PSRAM'li modülde açılış ayarı değil |
| 46 | — | yükselteç aç (SD_MODE) | Açılışta aşağı çekili: kapalı başlar |
| 21 | — | kamera beslemesi | Açılış darbesi yok; dış 100 kΩ aşağı çekme gerekir |
| 3 | — | ivme sensörü INT1 | Bugün okuyan kod yok |

- **Yer değiştirme serbest**, şu kurallarla: pil yalnız 1–10'da; tuşlar ve istasyon ≤21; yükselteç, ışık ve kamera beslemesi 43/44'te ve 18/19/20'de olmaz; 46'ya yukarı çekmeli hat gelmez. Her takas yalnız kart başlığındaki sabiti değiştirir.
- Kamera hatları da kendi 14 GPIO'su içinde yeniden sıralanabilir. İşlemci ajanı çapraz hat bırakmayan bir sıra bulmuş (`v14/islemci/bacaklar.json`). Yazılım bedeli: başlıkta 14 sayı.
- Bacak gerekirse önce CHG_N, sonra IMU_INT bırakılır.

### 3.2 Değişecek yerler

Kısa yol: `REHBER_BOARD_V14=1` olunca `REHBER_BOARD_V13` de 1 olsun. Böylece tuş, istasyon, ışık, uyku ve mikrofon kodu aynen kalır.

| Dosya | Satır | Değişiklik | Taslakta var mı? |
|---|---|---|---|
| Config.h | :30–33 | V14 anahtarı; 1 ise V13 de 1 | evet |
| Config.h | :69 | DRV2605L V14'te açık | evet |
| PocBoard.h | :6 | Üçüncü kart dalı | evet |
| `firmware/poc/AnaKart14.h` | yeni | Bacaklar ve derlemede denetimler | evet |
| PocAudio.cpp | :29, :79, :233–244, :293–312 | PWM yerine I2S1 | evet |
| PocBus.h | :49'dan sonra | LSM6DS3TR-C sınıfı (tanım) | evet |
| PocBus.cpp | :95'ten sonra | LSM6DS3TR-C sınıfı (gövde) | evet |
| RehberPoc.ino | :71, :959, :962–963, :987 | Sensör türü, istasyon bacağı, motor PWM'i yok, ses başlatma | evet |
| PocCamera.cpp | :95–113, :722–737 | Besleme aç (80 ms bekle; inceleme KAM-1), uykuda kes | evet |
| PocCamera.cpp | :146 | OV5640 için de ayna (önce modülde bakılmalı) | hayır |
| PocCamera.cpp | :350–351, :511–512 | EXIF yön etiketi (bölüm 5) | hayır |
| PocHaptic.cpp | :107–144 | Motor boştayken STANDBY; bugün hiç uyumuyor: 0,5 mA yerine 4,1 µA | hayır |
| `firmware/poc/PocRuntime.h` | :3202, :3204–3209 | "Şarj doldu" girişi ve sözü; hazır söz :254 | hayır |
| Config.h | :169–174 | Görüş açıları seçilen kameraya göre | hayır |
| Config.h | :48–52 | Kendi sürüm adı (`…m` ile bitmesin) | hayır |
| `firmware/poc/FirmwareUpdate.h` | :14 | Kart numarası 2 eklenir; yoksa **V13 paketi V14'e kurulabilir** | hayır |
| PocUpdate.cpp | :76–77 | V14'te yeni numara kullanılır | hayır |
| `scripts/firmware/firmware_release.py` | :21–23, :59, :68 | Ayrı paket dosyası | hayır |
| `services/ocr/firmware_update.py` | :12, :14, :17, :38, :84 | Ayrı paket dosyası | hayır |
| `scripts/firmware/build_poc.sh` | :42–48 | Yeni hedef: `esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,USBMode=hwcdc,CDCOnBoot=cdc,PartitionScheme=custom` | hayır |

### 3.3 Yazılacak sürücüler

- **LSM6DS3TR-C** (DocID030071 Rev 3): WHO_AM_I 0x0F = 0x6A. 0x12 ← 0x44, 0x10 ← 0x4C (104 Hz, ±8 g), 0x11 ← 0x44 (104 Hz, ±500 °/s). 0x22'den 12 bayt okunur; 0,244 mg ve 17,5 m°/s adım. Sıcaklığı işe yaramaz (kayma ±15 °C).
- **I2S ses:** I2S1, Philips, 16 kHz, iki kanala aynı ses, BCLK 512 kHz. Önce saat, sonra yükselteç; kapatırken tersi. PDM yalnız I2S0'da olduğu için yükselteç I2S1'de.
- **Şarj durumu** (BQ24075 tablo 9-2, s.28–29): /CHG düşük = şarj oluyor; yüksek = doldu, giriş yok ya da pil yok; ≈2 Hz yanıp sönme = süre hatası; sıcaklık hatasında düşük kalır. Yazılım "doldu" demeden önce aynı oturuşta bir kez düşük, sonra ≥3 s kesintisiz yüksek görmeli (süre önerim). Tek anlık okuma olmaz: `firmware/system/ChargeFeedback.h:79` saat istasyona konurken "dolu" görürse sözü hiç söylemez.
- **DRV2605L:** sürücü hazır. LRA seçilirse `REHBER_POC_HAPTIC_LRA=1`; ilk açılışta ≈1,2 s titreyip kendini ayarlar ve sonucu saklar.

### 3.4 Kırılacak testler

| Test | Ne zaman kırılır? |
|---|---|
| `tests/poc/camera_orientation_test.py:49–60`, `:68–76` | Ayna satırı değişince. Denendi: `if (s && (… \|\| …))` biçimi **kalıyor**; PocCamera.cpp:149'daki `if (s) {` bloğunun içine `if (s->id.PID == OV5640_PID \|\| s->id.PID == OV3660_PID) s->set_hmirror(…)` yazmak **geçiyor**. `set_vflip` geçen her kaynak kalır |
| `tests/poc/firmware_update_test.cpp:35`, `tests/service/firmware_update_test.py:53` | Yalnız var olan kart numarası değişirse; yeni numara **eklenirse** kırılmaz |
| `tests/service/firmware_update_test.py:83–93` | `partitions_8mb.csv` değişirse. Aynı çizelge 16 MB flaşa da sığar: değiştirmeyin |
| `tests/poc/xiao_s3_board_test.cpp:10–15`, `tests/placement/v13_module_fit_test.py:47–53` | Yalnız XiaoS3Board.h değişirse: değiştirmeyin |

Düşme, kol hareketi ve uyku testleri; 50 Hz, ±8 g, ±500 °/s ve eksenler korunursa etkilenmez. Yeni başlık için `scripts/check.sh:78–82` yanına bir test eklenmeli.

### 3.5 Derleme denemesi (yalnız bu klasörde)

| Ne derlendi? | Sonuç |
|---|---|
| V13 kaynağı, hiç değişmeden, çıplak modül ayarıyla | Derlendi, 1.644.896 bayt |
| V14: yalnız anahtar + başlık | Beklenen 5 yerde durdu: PocAudio.cpp:29, :79, :300; RehberPoc.ino:962, :987 |
| V14 taslağı (+197 −3 satır) | Derlendi, 1.638.672 bayt, RAM 102.648 bayt; tek uyarı kullanılmayan bir değişken |
| V13, taslaklı ve taslaksız | İkisi de 1.626.304 bayt |
| `ses` (ESP32-CAM), taslaklı ve taslaksız | İkisi de 2.187.232 bayt |

Uygulama bölmesi 3.342.336 bayt; taslak %49'unu kullanıyor. `v82` derlemesi denenmedi.

### 3.6 Komşu ajanların önerileriyle çelişen yerler

`v14/parca/parca-secimi.json` ile:

1. **2 × 1 MΩ pil bölücü.** Açılış kuralına takılır (madde 0.3). Ayrıca çipin 50 nA'lik en büyük bacak kaçağı pilde 50 mV hata yapar; 220k/100k'da 11 mV (hesap).
2. **SD_MODE = GPIO44.** Açılışta 45 kΩ yukarı çekme var. 10 kΩ aşağı çekmeyle bile ≈0,55 V kalır; kesin kapalı için 0,08 V altı gerekir (MAX98357A s.7).
3. **DUR'a 6–9 s basınca donanımdan sıfırlama (TPS3422).** Süre yazılımla çakışmıyor. Ama DUR hâlâ basılıyken açılan saat kurulum kipine girer (RehberPoc.ino:920–943, :995–998, :1005); o kipte kamera yok. Yazılım, EN'den gelen sıfırlamayı ilk açılıştan büyük olasılıkla ayıramaz (çekirdeğin `esp_system.h` başlığı dış sıfırlama için "ESP32'de geçerli değil" diyor; S3'te denenmedi). Öneri: kurulum için DUR açılıştan sonra 3 s daha basılı kalsın.
4. **İki mikrofon.** Bugünkü kod yalnız L/R = GND olanı okur; ikincisi için kod yazılmalı.

`v14/islemci` ile çelişki yok. O ajan yükselteç için GPIO21'i öneriyor; 21 ile 46'yı takas etmek yazılımda iki sabittir.

## 4. Akışlar sensörden ne istiyor?

| Akış | Hız | Menzil | Eksen | Kaynak |
|---|---|---|---|---|
| Okuma döngüsü | 50 Hz (20 ms) | — | — | RehberPoc.ino:568 |
| Düşme | ≥25 Hz | ≥±4 g (darbe eşiği 2,8 g; hassas 2,3 g); ±8 g kullanılıyor | Yalnız büyüklük | `firmware/health/FallDetector.h:22`, `:36–44`, `:51` |
| Kol hareketi (varsayılan kapalı) | 50 Hz; 200 ms boşlukta baştan başlar | ±500 °/s (tepe eşiği 150 °/s) | **+Y önkol boyunca ele, +Z yüzden dışarı** | `firmware/sensors/ArmGesture.h:20–21`, `:29–33`, `:43–44`, `:58` |
| Yön kestirimi | ≥50 Hz | — | Sağ el kuralı | `firmware/sensors/AttitudeFilter.h:169` |
| Netlik (deklanşör) | 50 Hz; 60 ms boyunca <5 °/s | — | Yalnız büyüklük | `firmware/poc/ShutterGate.h:21–23` |
| Hareket var mı? | 50 Hz | 20 °/s | — | `firmware/poc/PocRuntime.h:640–645`, `:758–774` |
| Dinlenme | 100 ms dilim, yani ≈10 Hz | — | — | `firmware/poc/RestSleep.h:14–15` |
| Alarm | Sensör istemez, yalnız saat | — | — | `firmware/poc/PocRuntime.h:2688–2741` |

- **Kesme:** hiçbir akış kullanmıyor; sensör hep sorgulanıyor. Uykuyu bitirenler: süre, tuş (DÜŞÜK), istasyon (YÜKSEK) (RehberPoc.ino:803–806).
- **Dinlenmede düşme:** örnek ≈10 Hz'e iner, ilk harekette 50 Hz'e döner. Benzetim testi düşmeyi dilimin her anında yakalıyor (`tests/poc/rest_sleep_test.cpp:129–131`). Gerçek bilekte denenmedi.
- Dinlenme 120 s hareketsizlikten sonra başlar; istasyonda, telefon bağlıyken ve kurulumda başlamaz (`firmware/poc/PocRuntime.h:1550`).
- Yüz ekseni (+Z) yapılandırılamıyor: çalışma zamanı yalnız önkol eksenini geçiriyor (`firmware/poc/PocRuntime.h:790–793`).

**Sensörün konuşu** (LSM6DS3TR-C şekil 1 s.18 ve KiCad ayak izi `LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y`): ayak izi döndürülmemişken +X sağ, +Y yukarı, +Z parçanın üstü.

- Parçalar saatin yüzüne bakıyorsa: ayak izinin yukarısı ele baksın. Yazılımda düzeltme gerekmez.
- Parçalar bileğe bakıyorsa: ayak izinin yukarısı yine ele baksın; sürücü x ve z'nin işaretini çevirsin (ivme ve dönü birlikte).

## 5. Kamera

**Tür denetimi.** Çekirdek sürücü algılayıcıyı kendisi tanıyor. Depo türü iki yerde kullanıyor:
- Ayna yalnız OV3660'ta: PocCamera.cpp:146. ESP32-CAM'de 8 Aralık'ta ölçülmüştü: OV3660 aynalı geliyor.
- Karanlıkta kazanç tavanı: OV3660 ve OV5640 ham değer alır (`firmware/poc/SensorGain.h:27`).

**Kare.** Okuma UXGA (1600 × 1200), tarama ve canlı bakış SVGA (PocCamera.cpp:46). JPEG kalite 12, iki tampon (:137–142), en çok 512 KiB (:43). OV5640'ın 5 megapikseli kullanılmıyor.

**OV5640'ın yönü.** Üreticinin uygulama notu (OV5640 AF modülü, Rev 2.13, §4.6, PDF s.29) aynasız ayarda görüntünün ayna gibi göründüğünü yazıyor; sürücü aynayı kendisi açmıyor. Büyük olasılıkla OV5640 de `set_hmirror(1)` ister. **Modülde bir fotoğrafla bakılmadan kesin değil.** 25 Aralık, kasa çizilince: kablo başın üstünden çıkıyor, görüntü yarım tur dönük geliyor. Bu yüzden kartta ayna 0, dikey çevirme 1 (`AnaKart14.h`); `Config.h`'deki görüntü ekseni de birlikte döndü.

**Odak.** Depoda otomatik odak kodu yok. Çekirdekte dosyası var ama kapalı derlenmiş (`CONFIG_CAMERA_AF_SUPPORT is not set`), işlevleri boş.
- OV5640 AF'ye her açılışta ≈4 KB'lik bir program yüklenmesi gerekiyor. Beslemesi kesilince silinir.
- Yükleme süresi (hesap, 100 kHz): sürücünün bayt bayt yolu 3,5 s; tek parça yazma 0,37 s. 400 kHz'te 0,09 s.
- Çekirdeği yeniden derlemeden sketch içinden yüklenebilir. Programın lisansı yayımlanan dosyada yazmıyor.
- Uykudan sonraki ilk okumada kamera açılışına bu süre eklenir. Öneri: OKU'ya basılır basılmaz başlatmak.

**Kapatma.** `park()` ESP32-CAM'de PWDN bacağını kullanıyor, V13'te hiçbir şey yapamıyor (PocCamera.cpp:730). V14'te besleme kesilir. OV5640 besleme gelince ≥26 ms ister (veri sayfası s.28–29); taslak 30 ms bekliyordu, yazılım 80 ms bekler.

**Yan yatan görüntü.** Döndürme bugün **yalnız sunucuda**:

| Yer | Ne yapıyor? |
|---|---|
| `services/ocr/app.py:2646` | EXIF yönünü uyguluyor (okuma ve tarif) |
| `services/ocr/app.py:2415–2416`, `:2810–2822`, `:2838–2852` | Güven 70'in altındaysa 180, sonra 90/270 derece deniyor |
| `services/ocr/app.py:4132–4144` | Canlı kare: yalnız EXIF |
| `services/ocr/menu.py:96–125` | Menü: en çok ≈10 derece düzeltme |
| `services/ocr/qr.py:46` | Kod okuma: EXIF |
| `services/ocr/glass.py:392–400` | Cam taraması: EXIF'i bilerek yok sayıyor |

Saatte, okuma ve canlı kare için yön kodu yok; sensörün duruşu yalnız cam taramasında gönderiliyor (`firmware/sensors/CameraMount.h:17–22`). Kol sarkıkken yan yatma sorunu `hardware/v13-modullu/BAKIS.md:101`'de de yazılı. Canlı bakışta yan yatmış kareyi bugün kimse düzeltmiyor.

**Öneri (donuk sunucu dosyalarına dokunmaz).** Saat, ivme sensöründen "yukarı"yı bilir. Fotoğrafın başına 36 baytlık EXIF yön etiketi koyar, sunucu düzeltir. Sunucunun gerçek kodu dört yönde de denendi: okuma ve canlı kare dik çıktı (`exif_dene.py`).

- `u` = ivme vektörü (duruyorken yukarıyı gösterir). `sağ` = `imageRight`, `aşağı` = optik eksen × sağ (`firmware/sensors/CameraMount.h:17–22`).
- |u·aşağı| ≥ |u·sağ| ise: u·aşağı < 0 → 1, > 0 → 3. Değilse: u·sağ > 0 → 8, < 0 → 6.
- İkisi de 0,5'in altındaysa (kamera yere ya da tavana bakıyor) etiket konmaz; sunucu eskisi gibi dener.
- Canlı karede sınır etiketle birlikte 204.800 bayt (PocCamera.cpp:505). Cam taramasına etiket konmaz.
- Kameranın kartta hangi yana baktığı belli olmadan `imageRight` yazılamaz; bugünkü değer "en az emin olunan" diye not edilmiş (Config.h:137–165).

**Mercek.** Config.h:169–174'teki 54° × 41° eski OV2640'ın tahmini. OV5640 AF modülü (69° köşegen) ≈58° × 45°; OV3660 modülü (85° yatay) ≈85° × 69° (hesap). 30 cm'den UXGA'da ≈4,9 ve ≈2,9 piksel/mm (hesap). Bu sabitler yalnız cam taramasında kullanılıyor.

## 6. Bilinmeyenler

- Hiçbir ESP32-S3 kartında hiçbir şey çalıştırılmadı. Taslağın sesi, sensörü, uykusu ve kamera kapatması denenmedi.
- OV5640'ın yönü, en yakın odağı, odak programının gerçek yükleme süresi.
- Dinlenme akımı: modülün belgedeki payı 240 + 140 µA (WROOM-1 v1.8 s.30); toplam ölçülmedi.
- Bilek çevirmede tepe hız: benzetimde ±500 °/s'de kesiliyor. ±1000 °/s daha güvenli olabilir; eşikler yeniden ölçülmeli.
- Motor: para motor mu (ERM), LRA mı? Sürücü ikisini de biliyor, karar ekibin.

## 7. Dosyalar

- `bacak-onerisi.json`, `bacak_yaz.py`: bacaklar ve 79 denetim (depo başlığı ve işlemci ajanının ped çizelgesiyle)
- `satir_denetle.py`: bu belgedeki satırların denetimi
- `exif_dene.py`: yön etiketi denemesi
- `belge_denetle.py`: her satır atfının geçerli ve içeriği sınanmış olduğunu denetler
- `derleme/v14-taslak.patch`: taslağın tamamı; `derleme/v14-deneme/`: taslak uygulanmış kopya; `derleme/*.log`, `derleme/derle.sh`: derleme kayıtları
