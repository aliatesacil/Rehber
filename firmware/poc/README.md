# PoC başlıkları ve cihaz yazılımı

v68–v82 PoC hattı: AI-Thinker ESP32-CAM, OV2640, SG90 servo tambur, tek ERM (BC337), PAM8403 + hoparlör, MPU6050, MAX30102, NEO-6M, ADS1115, READ/STOP tuşları, 400 mAh LiPo. Kasa: [v82](../../mechanical/v82-poc-dilimlenmis/README.md), malzeme: [v74](../../hardware/v10/research/v74-poc-malzeme/README.md).

## Dosyalar

| Dosya | Görev |
|---|---|
| `EspCamBoard.h` | Pin planı ve çakışma denetimi (`static_assert`), ADS1115 → tuş/pil, PWM ses örneği |
| `KeyLadder.h` | Tek pinli READ/STOP merdiveni, 20 ms sıçrama önleme |
| `KeyChord.h` | READ + STOP birlikte (SOS akoru). Merdiven "ikisi birden"i STOP okur. Akor iki göreli işaretten bulunur: READ basılıyken seviyenin "boş"tan geçmeden STOP'a düşmesi ya da tutulan STOP seviyesinin ≈%6–12 düşmesi. STOP-tek seviyesi her STOP basışında öğrenilir. |
| `ServoDrum.h` | Servo tambur (DrumMotion yörüngesi, boşta darbe yok) |
| `NmeaTime.h` | NEO-6M `$GxRMC` → UTC → Türkiye saati (UTC+3), WiFi yokken dokunsal saat için |
| `PocRuntime.h` | Cihazın bütün kararları; Arduino'suz, host'ta test edilir |

Cihaz yazılımı: [../esp32/RehberPoc/](../esp32/RehberPoc/). `RehberPoc.ino`, sensörleri okuyup her 10 ms'de `PocRuntime::step()` çağırır. Kamera, ağ ve ses sonuçlarını geri bildirir ve `PocIo` isteklerini yerine getirir. Yardımcı dosyalar:
- `PocBus` — ADS1115, MPU6050
- `Vl53l1x` — ST ULD'den en küçük sürücü
- `PocAudio` — 16 kHz PWM, MP3, tonlar
- `PocCamera` — OV2640, HTTPS yükleme
- `PocBle` — BLE GATT

## Ne bağlı, ne değil

| İşlev | Durum |
|---|---|
| Tuşlar (ADS1115 AIN0) → `KeyChord` → `BlindButtonUx` | **Bağlı.** READ = oku, 2 × READ = tekrar, uzun READ = durum (pil, bağlantı, engel; saat biliniyorsa dokunsal saat), STOP = her şeyi durdur, uzun STOP = ses düzeyi, READ + STOP 3 sn = SOS, 3 × READ = dokunsal saat (bunu açan profillerde) |
| Okuma | **Bağlı.** Belgelerdeki yol: cihaz yalnız fotoğrafı çekip gönderir, yazıyı bulut okur (v68, v72). Akış: `AnswerWait` onayı → önizleme karesinin ortalama parlaklığı → `LowLightAssist::planCapture` → loşsa `StillnessGate` → çekim → WiFi + HTTPS ile OCR servisine `/v1/read` (RehberKamera ile aynı sözleşme; ek olarak `X-Profile` ve `X-Guidance-Audio: 1`) → bekleme ipuçları → MP3 cevap → hoparlör. Çekim sırasında `LoadArbiter` motoru ve tamburu durdurur. Karanlıkta "Ortam karanlık…" denir; PoC'de flaş LED'i yok (R13 sökülü, GPIO4 servo). |
| WiFi yok, telefon bağlı | READ telefona `EVT_READ` olarak gider; uygulama kendi kamerasıyla okur. 2 × READ `EVT_REPEAT` gönderir. |
| Düşme | **Bağlı.** MPU6050 \|a\| (±8 g, 50 Hz) → `FallDetector` → ön alarm (30 sn, STOP iptal eder) → `FALL_SUSPECTED/CANCELLED/CONFIRMED`. PoC yapılandırmasında açık (`REHBER_POC_FALL_MODE 1`). Profil kendi hâline bırakılırsa yalnız Yaşlı profilinde açıktır. Takılı/çıkarılmış algısı yok: `worn = true`. |
| Dokunsal saat | **Bağlı.** `HapticClock` (profil temposu). Saat kaynağı WiFi'de SNTP, yoksa GPS RMC. |
| Engel uyarısı | **Bağlı, sensör isteğe bağlı.** Açılışta 0x29 yoklanır. VL53L1X yoksa "Engel sensörü takılı değil" denir ve engel kipi kapalı kalır. Ayrıntı: [poc-tof-engel](../../hardware/v10/research/poc-tof-engel/README.md). |
| Titreşim | **Bağlı.** Tek ERM önceliği: güvenlik tactonları (düşme, SOS, duman, STOP) > acil engel > diğer tactonlar > dokunsal saat > yakın/uzak engel darbeleri. Kamera pozlarken yalnız güvenlik tactonları çalışır. `AdaptiveTactonOutput` profil ölçeğini ve sessiz kipi uygular. Görev oranı en çok %75'tir ve ortalama gerilim 3 V'u geçmez (`ermDutyPermille`). |
| BLE | **Bağlı.** nRF52 bilekliğiyle aynı servis ve karakteristikler, şifreli bağ. Komutlar: 0–7 ve 9–22. Olaylar: `STATUS`, `ACK`, `READ`, `REPEAT`, `STOPPED`, `LOW_BATTERY`, `CAMERA_RESULT`, `FALL_*`, `SOS_TRIGGERED`, `LIGHT_STATE`. Bayrak baytı nRF52 düzenindedir: bit0 USB, bit1 pil düşük, bit2 hazır, bit3 GPS, bit4 konum. |
| Pil | **Bağlı.** ADS1115 AIN1. Üç ardışık okuma 3,45 V altındaysa `LOW_BATTERY` gönderilir ve uyarı söylenir; 3,6 V'ta temizlenir. Pil_SW < 2,5 V ise USB modu sayılır. |
| Konuşma | **Kısmen.** Cevap MP3'ü sunucudan gelir. Cihazın kendi cümleleri (`promptText()`) için cihazda konuşma sentezi yok: LittleFS'te `/p/NN.mp3` varsa o çalınır (NN = `Prompt` numarası, 16 kHz mono). Yoksa cümlenin türüne göre ton çalınır (bilgi / tamam / uyarı / alarm). Ses dosyası seti henüz üretilmedi. |
| MAX30102 nabız | **Bağlı değil.** Açılışta yalnız 0x57'nin varlığına bakılır. `Max30101.h` / `PpgVitals.h` bağlanmadı (v74: önce tek başına 3,3 V denemesi). |
| GPS konumu | Yalnız saat ve "fix" bayrağı. Konum telefona gönderilmez; SOS'ta konumu uygulama telefondan paylaşır. |
| Tambur | Okumada `REHBER_POC_READ_ANGLE` açısına gider (varsayılan 0°), okuma bitince park eder. Açılışta 600 ms 0° darbesiyle konumlanır. |

## Pinler ve çakışmalar

Yeni pin kullanılmadı. Hepsi `EspCamBoard.h`'deki gibi:

| Pin | Görev |
|---|---|
| GPIO14 / 15 | I²C, 400 kHz |
| GPIO4 | Servo, LEDC kanal 0, 50 Hz |
| GPIO12 | ERM, LEDC kanal 1, 20 kHz |
| GPIO2 | Ses, LEDC kanal 2, 78 kHz; 16 kHz zamanlayıcı kesmesiyle örnek |
| GPIO13 | GPS RX, UART2, 9600 baud |

- Kameranın XCLK'ı LEDC kanal 7 / zamanlayıcı 3'te; yazılımın kanalları 0–2 ve zamanlayıcıları 0–2.
- Kameranın SCCB hattı I²C port 1'de (GPIO26/27); `Wire` port 0'da. İkisi de yeni I²C sürücüsünü kullanır, çakışma yok.
- **VL53L1X XSHUT ve GPIO1 bağlanmaz.** Boş pin yok; veri hazır bayrağı I²C'den yoklanır.
- **Açılış pinleri:** GPIO12 için 10 kΩ GND direnci şart; yazılım bu pini açılışta hemen düşük sürer. GPIO2 yüklemede düşük olmalı (ses bölücüsü). GPIO15 I²C çekme direnciyle yüksek kalır; bu varsayılan durumdur.
- **Flaş LED'i yok.** R13 sökülü ve GPIO4 servoya ayrıldığı için çekim LED'i kullanılamıyor; karanlıkta okuma yapılamaz.
- UART0 yalnız USB seri günlük için.

## Derleme ve kurulum

```sh
.tools/arduino-cli core install esp32:esp32@3.3.2 --config-file .tools/esp32.yaml
.tools/arduino-cli compile --config-file .tools/esp32.yaml --fqbn esp32:esp32:esp32cam firmware/esp32/RehberPoc
```

5 Aralık 2026 derlemesi, `--warnings all` (`-Wall -Wextra`) ile, uyarısız:
- **`Sketch uses 1862527 bytes (59%) … Maximum is 3145728 bytes`**
- **`Global variables use 88048 bytes (26%) … leaving 239632 bytes`**

BLE kapalıyken (`-DREHBER_POC_BLE=0`): 1.132.067 bayt (%35) ve 73.212 bayt. Bölüm şeması `huge_app`.

Gizli ayarlar `firmware/esp32/RehberPoc/ConfigPrivate.h` dosyasına yazılır (örnek: `ConfigPrivate.h.example`). Bu dosya klasördeki `.gitignore` ile dışarıda tutulur: WiFi, `https://…/v1/read`, en az 32 karakterlik belirteç, kök CA. Ayar yoksa cihaz yükleme yapmaz.

## Testler

```sh
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/poc_runtime_test.cpp -o /tmp/poc_runtime_test && /tmp/poc_runtime_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/obstacle_ranger_test.cpp -o /tmp/obstacle_ranger_test && /tmp/obstacle_ranger_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/poc_drum_keys_test.cpp -o /tmp/poc_drum_keys_test && /tmp/poc_drum_keys_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/poc_espcam_test.cpp -o /tmp/poc_espcam_test && /tmp/poc_espcam_test
```

5 Aralık 2026 sonuçları:
- `poc_runtime_test`: 100 senaryo, 4.283 kontrol. Bunların 81'i akor toleransı: dirençler ±%20, besleme 3,2–3,4 V.
- `obstacle_ranger_test`: 652 kontrol; `obstacle_ranger_floor_cone_test` 21; `obstacle_ranger_ttc_test` 13 senaryo.
- Mevcut testler: `poc_drum_keys_test` 32 / 323, `poc_espcam_test` 248 / 2.394.

## Sınırlar

- Cihaz yazılımı yalnız derlendi. ESP32-CAM'e yüklenmedi; kamera, WiFi/TLS, BLE eşleşmesi, PWM sesi, MP3 çözme, ADS1115, MPU6050 ve VL53L1X gerçek donanımda çalıştırılmadı.
- WiFi, BLE, TLS, kamera ve MP3'ün birlikte çalışırken kullandığı yığın belleği ölçülmedi. Tepe akımı da ölçülmedi (v72: TPS7333 500 mA).
- Düşme, yürüme ve engel eşikleri başlangıç değerleri; bilekte ayarlanmalı.
- Önizleme parlaklığı JPEG'in 1/8 ölçekte çözülmesiyle hesaplanır (≈200 × 150 piksel). Çekimden önce bir kare daha alınır; gecikme ölçülmedi.
- `ServoDrum` zamanını `micros()`'tan alır. Sayaç 71,6 dakikada bir başa döner; o anda süren bir hareketin yerleşme darbeleri erken kesilebilir.
