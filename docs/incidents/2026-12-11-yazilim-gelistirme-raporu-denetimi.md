# 2026-12-11 — "Yazılım Geliştirme ve Yeni Özellik Raporu" denetimi ve Faz 1 uygulaması

Kaynak: `~/Desktop/REHBER_Yazilim_Gelistirme_Raporu.md` (23 madde, 3 faz). Yöntem: önce her iddia koda karşı tek tek doğrulandı (sunucu, Android, firmware ayrı ayrı), sonra Faz 1'in yalnız yazılımla ve bu bilgisayarda test edilebilen maddeleri uygulandı. Donanım, karta yazma, indirme ya da ürün kararı gerektirenler aşağıda gerekçesiyle "yapılmadı" listesindedir.

Durum sözlüğü: **Doğru** = iddia edilen eksik gerçekten var · **Kısmen** = iddianın bir bölümü yanlış ya da kod iddiadan fazlasını zaten yapıyor · **Yanlış** = kod iddiayı çürütüyor.

## 1. Denetim tablosu

| # | Madde (raporun §7.1 sırası) | Durum | Kanıt (dosya:satır) | Bu geçişte |
|---:|---|---|---|---|
| 1 | `voice_master` + `piper` + `zxing-cpp` sunucuda | **Kısmen** | `voice_master` bilerek yalnız köprüde; sunucu aynı EQ'yu ffmpeg ile yapar (`services/ocr/app.py:1847` `highpass=f=80,equalizer=f=3000…`), ama RMS seviyeleme / sınırlayıcı / kenar yumuşatma yok. Piper kodda seçilebilir (`app.py:1731`) ama imajda ikili ve model yok (`Dockerfile:2`). `zxing-cpp` bilerek kurulmuyor (`requirements.txt:12-15`). Raporun "WER %24,8 → %9,3 voice_master'dan" iddiası **yanlış**: o kazanç `tr_speech.py` + Piper ayarından, `tr_speech` zaten sunucuda. compose'ta `TTS_ENGINE`, `PIPER_MODEL`, `AUDIO_GAIN`, `SCENE_ENABLED` **vardı**; eksikler `GLASS_VLM`, `GLASS_DEADLINE_S`, `SCENE_DEADLINE_S` ve `.env.example`'ın çoğu | compose/`.env.example`/README eşitlendi + `deploy_config_test.py` (README'de belgesiz `REHBER_PUBLIC_URL` bulundu). Piper/zxing **yapılmadı** (indirme izni) |
| 2 | Tezgâh yapay zekâsı (`Gemma`, `scene_look`, `photo_enhance`) sunucuya | **Kısmen** | `scene.py:34` yalnız Claude; Ollama/Gemma yalnız `scripts/hardware/usb_read_bridge.py`. `photo_enhance` iddiası kısmen yanlış: sunucunun kendi düşük ışık iyileştirmesi var (`app.py:1232` `_enhance_low_light_gray`); CER ,674 → ,003 köprüde bu yolun **üstüne** ölçüldü. `scene_look` sunucuda yok | **Yapılmadı** (gerekçe §3) |
| 3 | İTS GS1 DataMatrix + EAN-13 + üçlü doğrulayıcı | **Doğru** | Sunucu yalnız QR (`qr.py`, eski `formats=BarcodeFormat.QRCode`); Android yalnız `FORMAT_QR_CODE` (`InstantReadActivity.java`, `WristbandSetupActivity.java:1116`); TR Karekod yalnız Android'de ve CRC'siz | **Yapıldı** (§2.1) |
| 4 | Deney A–E ölçüm/CSV araçları | **Kısmen** | Deney A yürütücüsü (`scripts/tubitak/deney_a_calistir.py`) ve a–e analizi (`deney_analiz.py`) zaten var. Deney E'nin "önceden üretilmiş deneme listesi" (protokol §E.4) yoktu. Cihaz içi TTFA/termal kayıtçı yok: PoC yalnız 1 Hz durum satırı basar (`RehberPoc.ino:781`) | Deney E listesi **yapıldı**; cihaz kayıtçısı **yapılmadı** (§3) |
| 5 | PoC'ta `MAX30102` + `WearFitMonitor` | **Doğru** | `RehberPoc.ino:667` yalnız `present(0x57)`; `PocRuntime.h:1594` `fall_.update(nowMs, magMg_, true)`, `:687` `ctx.worn = true` | **Yapılmadı** (firmware + kart) |
| 6 | Çevrimdışı çift kare + kadraj "Yaklaş" | **Doğru** | Bulutsuz yol kritik sayıyı tek Tesseract okumasıyla söylüyordu (eski `Engine.ask` OCR dalı; `JURI_SORU_CEVAP.md:627` jüri cevabı bu açığı ve %13,8'lik "yaklaş"ı zayıf yön sayıyor). "Yaklaş" yalnız kelime kutusundan (`analyze_framing`); ölçümde kayıpların 249/259'u "kelime yok" (`release/reports/framing-benchmark-seed12.json`) | **Yapıldı** (§2.2, §2.3); Android canlı kadraj koçu yapılmadı |
| 7 | `v85` IRAM + CI bellek kapısı | **Doğru** | Kapı yok; `check.sh` PoC'u derlemiyor; IRAM sayısı elle yazılıyor (`firmware/esp32/RehberPoc/README.md:41-45`) | Kapı betiği **yapıldı** (§2.5); IRAM temizliği **yapılmadı** |
| 8 | Android `ForegroundService`, `BleLink` paylaşımı, `EVT_*` | **Doğru** | `MainActivity.java:3432` `onPause` gezinmeyi/kaydı/ses izlemeyi durdurur; manifestte `<service>` yok; `WristbandSetupActivity.java:186` kendi `BleLink`'i; `EVT_LOW_BATTERY`/`EVT_CAMERA_RESULT` (`Protocol.java:57-58`) işlenmez — düşük pil yine de olay bayrağından okunur (`MainActivity.java:1219`) | **Yapılmadı** (Faz 2; ürün kararıyla çelişebilir, §3) |
| 9 | 5 örnekle kişisel ses + INT8 + FSD50K | **Doğru** | `SoundModelWeights.h:6-7` float32 98.572 B; `SoundClassifier.h:96` yalnız olasılık/logit; INT8 **bilerek reddedilmiş** (`firmware/sensors/README.md:129`) | **Yapılmadı** (Faz 2, FSD50K indirmesi) |
| 10 | Kişisel QR eşya etiketi + tekrarlayan ilaç takvimi | **Doğru** | Hatırlatıcılar tek seferlik, RAM'de (`reminders.py:304`) | **Yapılmadı** (Faz 2) |
| 11 | Uyku kipleri + %10 SOS hayatta kalma | **Doğru** | `esp_light_sleep`, `esp_pm_configure`, `CPSMS`, `STOP2` hiçbir yerde yok; V11'de yalnız CPU frekansı (`RehberV11Idle/IdlePower.h:14`), PoC'ta Wi-Fi modem uykusu (`RehberPoc.ino:227`); düşük pil yalnız uyarır (`PocRuntime.h:2280-2295`) | **Yapılmadı** (donanım) |
| 12 | `selectSharpestBurst` + `StreamingMp3Pipeline` + `PerceptionStaircase` PoC'ta | **Doğru** | `PocCamera.cpp:9` yalnız `hasValidJpegMarkers`; PoC `/v1/read`'i tek parça alır (`PocNet.cpp:267`); `PerceptionStaircase` (`haptics/AdaptiveHaptics.h:34`) ve `GimbalAim` PoC'ta yok | **Yapılmadı** (firmware + kart) |
| 13 | Kalıcı rota kütüphanesi, refakatçi notu, 500→100 sadeleştirici | **Kısmen** | Rotalar yalnız RAM'de (`MainActivity.java:118,122`); JSON dışa aktarma `ACTION_SEND` ile **var**, `ACTION_CREATE_DOCUMENT` yok; nokta notu modelde var, arayüz `null` geçer (`MainActivity.java:3271`); sadeleştirici yok, RBR2 ayrıca 25–200 m aralık ister (`RouteBinary.java:28-29`) | **Yapılmadı** (Faz 2) |
| 14 | 7 parçalı ekran, kümülatif para sayma, fiş | **Doğru** | Banknot boyut ipucu kodda var ama çağıranlar `Float.NaN` geçer (`BanknoteRecognizer.java:540-541`; `InstantReadActivity.java:1262`); "sıfırla"lı sepet yok | **Yapılmadı** (Faz 2) |
| 15 | Çok cihazlı kimlik, kalıcılık, `/health`, TR Karekod | **Kısmen** | `/health` yok, ikinci istek anında `503` (eski `acquire(blocking=False)`); tek belirteç (`app.py:3330`); depolar RAM'de (`agent.py:314,358`, `reminders.py:304`, `sos.py:307`); akış uçları okuma belleğine yazmıyordu | `/health`, kısa kuyruk, sunucuda TR Karekod, akışlı okumaların belleğe yazılması **yapıldı** (§2.4); çok cihazlı kimlik ve kalıcılık **yapılmadı** |
| 16 | BLE MITM/OOB, tek sahip, "Bilekliğimi bul" | **Kısmen / Yanlış** | Bağlama + şifreleme **var** (`PocBle.cpp:86-87` `ESP_LE_AUTH_REQ_SC_BOND`, Just Works; `:94-102` şifreli karakteristikler), BLE yalnız kurulum kipinde ve fiziksel kurulum penceresiyle (`RehberPoc.ino:534`). "Bilekliğimi bul" **var** (`protocol/BleAssistProtocol.h:25` `Find`, titreşim). Eksik olan passkey/OOB ve sesli bulma | **Yapılmadı** (Faz 2) |
| 17 | `tr_speech` Java portu, 13 ses eşitliği, SOS tatbikatı | **Doğru** | Telefon 4 ses (`SoundAlertDetector.java:17-22`) / bileklik 13; Java normalleştirici yok; tatbikat kipi yok | **Yapılmadı** (Faz 2) |
| 18 | IMU jestleri, PDR, hareketsizlik, sıcaklık kayması | **Kısmen** | Bilek kaldırma jesti host kodunda var ama cihaza bağlı değil (`FastReadPipeline.h:819-826`, varsayılan kapalı); MPU6050 sıcaklığı **okunuyor ama atılıyor** (`PocBus.cpp:81` 0x3B'den 14 baytlık okuma, sıcaklık baytları çözülmüyor) — raporun "hiç okunmuyor" sözü yanlış | **Yapılmadı** (Faz 3) |
| 19 | A/B OTA + rollback + DFU | **Doğru** | `esp_ota`, `Update.begin`, `mcuboot` yok; V10/V11 bölüm tablosunda `ota_0/ota_1` var ama kullanılmıyor (`RehberV10/partitions.csv:5-6`); PoC'ta tek uygulama bölümü (`RehberPoc/partitions.csv:9`) | **Yapılmadı** (Faz 3) |
| 20 | `RehberV84` + `MAX86141`/`MAX32664C` | **Doğru** | `firmware/esp32/` altında V84 yok; `WristbandAssistRuntime.h` yalnız bir host testinde; MAX86141 için yalnız yorum (`health/PpgVitals.h:5`) | **Yapılmadı** (Faz 3) |
| 21 | Sağır-görme engelli dokunsal kip, uyarlı ses, takton eğitmeni | **Kısmen** | Dokunsal ses kodu sağır-görme engelli için zaten var (`haptics/SoundCode.h:5-6`), sessiz kip numara kodu çalar (`PocRuntime.h:1962`); okuma/ajan cevabı yalnız ses; gürültü tabanı ölçülüyor ama sesi ayarlamıyor | **Yapılmadı** (Faz 3) |
| 22 | `nRF9151` PSM/eDRX + `STM32U575` STOP2 | **Doğru** | nRF91'de yalnız GNSS görev döngüsü (`RehberNrf91Cell/src/main.c:189`); U575 `__WFI()` | **Yapılmadı** (Faz 3) |
| 23 | "Güvendeyim", topluluk rotası, toplu taşıma API | — | Yeni özellik önerisi; derin denetlenmedi | **Yapılmadı** (Faz 3) |

Raporun §2.2'sindeki öteki iddialar: `ADS1115` AIN2/AIN3 boş (**doğru**, `poc/EspCamBoard.h:67`); `NmeaTime.h` yalnız RMC, doğruluk sabit 25 m (**doğru**, `NmeaTime.h:58`, `RehberPoc.ino:53`); `RouteGuidance` PoC'ta yok (**doğru**).

## 2. Yapılanlar

### 2.1 İTS GS1 DataMatrix, EAN/UPC, TR Karekod (madde 3, 15)

- **Sunucu:** yeni `services/ocr/gs1.py`: GS1 öğe dizileri (AI 01 GTIN-14 denetim haneli, 17 SKT, 10 parti, 21 seri, 15 tavsiye edilen tüketim), GS1 yüzyıl kuralı ve `GG=00`, ayırıcılı ham / `]d2` / `(01)…` biçimleri. **Tahmin yok:** FNC1 düşmüş bir kodda değişken alanın nerede bittiği bilinemez; o zaman SKT söylenmez. EAN-13/8, UPC-A, ISBN yalnız barkod öneki (`]E0`/`]E4`) varsa. TR Karekod (EMVCo): CRC-16/CCITT-FALSE; tutmazsa "değiştirilmiş olabilir, ödeme yapma" ve hiçbir alan söylenmez. `qr.py` `zxing-cpp` kuruluysa QR + DataMatrix + EAN-13/8 + UPC-A + Code 128 ister; ilaç/ödeme kodu bağlantıdan önce söylenir.
- **"Karekod esas" (üçlü doğrulayıcının güvenli çekirdeği):** `/v1/ask` ve ajanın `ask` bakışında SKT sorusu, karede belirsizliksiz GS1 SKT'si varsa koddan cevaplanır (`source: gs1`). OCR ile çapraz uyarı yazılmadı; kod kesin kaynak sayıldı.
- **Masa köprüsü:** `bridge_tools.read_qr_jpeg` QR yoksa OpenCV ile EAN-13/8, UPC-A okur. Çizilmiş (bulanık, JPEG) barkodla uçtan uca test edildi. DataMatrix OpenCV'de yok.
- **Android:** yeni `Gs1Code.java` (sunucuyla aynı kurallar ve aynı test yükleri), `QrContent` → `PRODUCT` türü ve CRC'li ödeme kodu, `InstantReadActivity` ML Kit biçimleri genişletildi ve ilaç/ödeme kodu öncelikli.
- **Testler:** `tests/service/gs1_test.py` (21), `tests/poc/bridge_tools_test.py` (+2), `Gs1CodeTest` (8), `QrContentTest` (güncellendi).
- **Sınır:** varsayılan sunucu imajında `zxing-cpp` yok, yani sunucuda DataMatrix/EAN ancak kurulunca okunur. Gerçek ilaç kutusuyla denenmedi; test yükleri yapay.

### 2.2 Bulut kapalıyken çift okuma (madde 6)

SKT/doz/fiyat sorusunda aynı kare ikinci bir kanaldan (1,5× Lanczos, kırpmasız otokontrast) paralel okunur; değer yalnız iki kanal uyuşursa söylenir, değilse "doğrulayamadım" + "sabit tutup tekrar dene" (bulut çift okuyucusunun kuralıyla aynı). Aday kanal geliştirme tohumları 1, 3, 4, 5'te seçildi. **Görülmemiş tohum 43, 2.400 görüntü:** yalnız OCR'ın yanlış kritik değerleri 9 → denetimden sonra 1 sese ulaşıyor; doğruların 48/3.556'sı (%1,35) geri tutuluyor. Kalan tek kaçak OCR hatası değil, ayıklayıcı hatası ("10 kapsül" doz sanılıyor). Ardışık iki kare **istenmedi** (tek basış korunur). Gecikme bedeli: 1600×1200 etikette ikinci okuma ≈0,36 s, birinci ≈0,28 s; paralel koştuğu için cevaba ≈0,08 s eklenir (kaba ölçüm). Testler: `offline_check_test.py` (7).

### 2.3 Kadraj koçu "yaklaş" (madde 6)

Kelime kutusu yokken `detect_small_text` satır izinden küçük yazıyı tanır (yoğun harf geçişi, ≥4 px satır, arada boş satır, düzenli aralık, en az 2 şeritte 3 satır; kareyi baştan başa kaplayan dokular elenir). Büyük beyaz kâğıtta küçük yazı ön denetimde `blurry`/`overexposed` sayılabildiği için ("uzaklaştır" ipucu!) satır bulunursa "yaklaştır" söylenir; küçük yazıda döndürülmüş yeniden denemeler atlanır. Ölçüm betiğine yazısız kareler senaryosu (`notext`) ve `--without-small-text` önce/sonra anahtarı eklendi. **Sonuç:** §2.3.1.

#### 2.3.1 Ölçüm

Görülmemiş tohum 44, senaryo başına 300 kare, aynı kareler sezicili ve sezicisiz (`--without-small-text`); ayar geliştirme tohumu 12 ve ayrı doku tohumlarında yapıldı, 44'e bakılarak değiştirilmedi.

| Ölçüt | Sezicisiz (önceki) | Sezicili | Rapor |
|---|---|---|---|
| Çok küçük yazıda "yaklaş" | 35/300 = %11,7 [8,5–15,8] | **256/300 = %85,3 [80,9–88,9]** | `release/reports/framing-benchmark-seed44{-before,}.json` |
| Yazısız karede yanlış "yaklaş" | 1/300 | 7/300 (%2,3) | yeni `notext` senaryosu |
| Kesik yazıda doğru yön | 1447/1500 = %96,5 | 1447/1500 (aynı) | |
| Tam kadrajda gereksiz öneri | 0/300 | 0/300 (aynı) | |

Raporun "%13,8 → >%80" hedefi bu yapay ölçümde karşılandı. Bedel: yazısız karelerin ≈%2'sine yanlış "yaklaştır" denir (önceden "yazı görünmedi"). Kalan 44 kaçağın 30'u hâlâ "öneri yok", 9'u "uzaklaştır". Gerçek kamerayla ölçülmedi; `SAYILAR.md`'ye işlenmedi (rapordaki %13,8 eski kuralın sonucudur, güncellemek ekip kararıdır).

### 2.4 Sunucu sertleştirmesi (madde 15, 1)

- `GET /health`: belirteçsiz, yalnız `{"ok":true}`; Dockerfile `HEALTHCHECK` ve compose `healthcheck`.
- Kısa kuyruk: OCR yuvası doluyken bir istek `REHBER_BUSY_WAIT_S` (3 s) bekler, ötekiler hemen `503`. `/v1/sos` bekleyen iş parçacığı yüzünden gecikmesin diye gunicorn 4 → 8 iş parçacığı.
- `/v1/read/stream` ve `/v1/ask/stream` okumaları artık ajanın okuma belleğine yazılıyor (akış bitince, yuva bırakılmadan).
- Dağıtım eşitliği testi: koddaki her `REHBER_*` compose/`.env.example`/README'de, `app.py`'nin içe aktardığı her modül Dockerfile'da (yeni `gs1.py` unutulsaydı sunucu açılmazdı).

### 2.5 Deney ve firmware araçları (madde 4, 7)

- `scripts/tubitak/deney_e_liste.py`: protokol §E'ye uygun dengeli deneme listesi + deneyci formu (her desen 10 kez, en çok 2 ardışık, duruş sırası grup içinde yarı yarıya). Kişisel veri yok, `veri/` şablonuna yazmaz. Test 7.
- `scripts/firmware/iram_budget.py`: derlenmiş ELF'ten boş IRAM, eşiğin altında çıkış 1. Test 4 (örnek `size -A` çıktısı). **Gerçek ELF'te koşturulmadı:** 3.3.2 çekirdeği bu makinede yok.

## 3. Yapılmayanlar ve nedenleri

> Bu tablo ilk geçişin durumudur. Kullanıcı onayından sonra yapılanlar ve hâlâ kalanlar **§5**'tedir.

| Neden | Maddeler |
|---|---|
| **İndirme izni gerekir** (kural: yalnız açık izinle) | `zxing-cpp` (sunucuda DataMatrix/EAN), Piper ikilisi + Türkçe model imaja, FSD50K, OpenWakeWord, OpenFoodFacts/TİTCK ürün veritabanı, ESP32 çekirdeği 3.3.2 (≈1 GB; IRAM ölçümü için) |
| **Firmware + karta yazma** (kural: önce sorulur; RehberPoc şu an kartta değil, kartta `RehberUsbRead` çalışıyor) | 5 (MAX30102/WearFit), 7 (IRAM temizliği), 11 (uyku, SOS hayatta kalma, yüke göre pil yüzdesi), 12 (burst, akışlı MP3, eşik merdiveni, gimbal), GGA/HDOP, 16 (passkey/OOB), 18, 19 (OTA), 21, Deney B cihaz içi TTFA/termal kayıtçısı |
| **Donanım hattı yok / Faz 3** | 20 (`RehberV84`, MAX86141/MAX32664C), 22 (PSM/eDRX, STOP2) |
| **Ürün kararıyla çelişebilir — kullanıcıya sorulmalı** | 8, 13, 14, 17 (telefon tarafı büyütmeleri). 7 Aralık kararı: telefon yalnız ilk kurulum için, günlük kullanım bileklik + sunucu ajanında ([TELEFONSUZ_AJAN.md](../architecture/TELEFONSUZ_AJAN.md)). Bu geçişteki Android değişikliği (GS1/barkod) mevcut çevrimdışı okuma ekranının küçük bir genişletmesidir. |
| **Tasarım kararı gerektiren sunucu işleri (Faz 2)** | 2 (VLM sağlayıcısı `anthropic|ollama|hybrid`: GPU'lu sunucu, kritik sayı koruması, döngü sınırı; köprüdeki `OllamaReader` taşınabilir), çok cihazlı kimlik + kalıcı depo, `/v1/ask/stream`'e VLM ve çevrimdışı denetim, bulut kotası/metrikleri |
| **Faz 2/3 yeni özellik** | 9, 10, 23; Android canlı kadraj koçu |

## 4. Denetimde ayrıca bulunanlar (düzeltilmedi, izlenecek)

- `extract_smart_highlights` mg'siz etikette tablet/kapsül **adedini** doz diye çıkarıyor ("10 kapsül"); çevrimdışı denetimin kaçırdığı tek değer buydu.
- `tests/media` altında `check.sh`'ın hiç çalıştırmadığı 33 test dosyası var (ör. `ppg_vitals_test.cpp`, `load_arbiter_test.cpp`).
- `blurry` ipucu "biraz uzaklaştır" diyor; boş kâğıtta küçük yazı bu sınıfa düşüyordu (satır bulunursa artık "yaklaştır").
- `scripts/INDEX.md` başlığındaki sayı (1.405) `script_paths.py` eşlemesindeki ad sayısıyla (1.433) tutmuyor; önceki taşımadan kalma.

## 5. İkinci geçiş: "yapılmadı" listesi (kullanıcı onayı: "onlarda yapılsın")

Kullanıcı §3'teki listeyi onayladı. Sınırlar: indirmeler onaylı ama disk ≈3,9 GB boş, en az ≈1 GB boş kalmalı; RehberUsbRead'in yerine karta bir şey yazmadan önce yedek + ayrı onay; takılı olmayan donanım "donanımda denenmedi" diye işaretlenir; commit yok.

### 5.1 İndirmeler

| Ne | Kaynak | Boyut | Sonuç |
|---|---|---|---|
| `zxing-cpp` 3.2.2 | PyPI (abi3 tekerlek, CPython ≥ 3.12) | 1,1 MB | `.tools/placement-python`'a kuruldu, `requirements.txt`'e sabitlendi. Gerçek, eğilmiş/bulanık/JPEG İTS DataMatrix okunuyor (`gs1_test.RealCodes`). 3.x'te biçimleri `a | b` ile birleştirmek kullanımdan kalkmış (`-W error` altında okuyucu sessizce "kod yok" diyordu); artık sıra veriliyor ve biçim hesabı `try` dışında |
| ESP32 çekirdeği 3.3.2 | Espressif dizini (`arduino-cli core install`) | ≈1 GB, `/tmp` tmpfs (disk değil) | Kuruldu; PoC derlemesi ve IRAM ölçümü firmware bölümünde |
| Piper ses modeli `tr_TR-dfki-medium` | HuggingFace `rhasspy/piper-voices` v1.0.0 | 63 MB (yalnız doğrulama için indirildi, silindi) | Yereldeki ölçüm kopyasıyla SHA-256 aynı; Dockerfile imaj derlemesinde indirip bu özetle denetliyor. **Docker imajı bu makinede derlenmedi** (Docker yok) |
| TİTCK SKRS e-reçete ilaç listesi (8 Ara 2026) | titck.gov.tr | 1,76 MB xlsx | 7.939 aktif ilaç → `.tools/datasets/titck/drugs-tr.tsv` |
| OpenFoodFacts CSV dökümü | static.openfoodfacts.org | 1,56 GB gz, akış halinde süzüldü (diske yalnız Türkiye satırları) | 4.959.886 satırdan 27.730 Türkiye ürünü → `.tools/datasets/off-tr/products-tr.tsv` (1,25 MB). Alerjen etiketleri kitle katkılı ve bazen standart dışı; yalnız bilinen 14 etiket Türkçe söylenir |
| OpenWakeWord 0.6.0 + 2 öznitelik modeli | PyPI (60 KB, `--no-deps`; içe aktarılamıyor, kullanılmıyor) / GitHub v0.5.1 (1,09 + 1,33 MB) | 2,4 MB + ≈150 MB yeniden üretilebilir öznitelik önbelleği (`.tools/datasets/wake-word/cache`) | Öznitelik ön ucu onnxruntime ile yeniden yazıldı (OpenWakeWord çıktısıyla fark 0,0). Sonuç §5.5 |
| FSD50K | Zenodo 4060432 | **24,7 GB** (11 dosya) | **İndirilmedi:** 3,9 GB boş diske sığmaz |

### 5.2 Sunucu

- **Çok cihaz (madde 15):** `REHBER_DEVICE_TOKENS_FILE` (`<cihaz> <sha256(belirteç)>` satırları; sunucuda düz belirteç yok). Her cihazın kamera turları, okuma ve konuşma belleği, hatırlatıcıları, SOS sınırı ve bulut kotası ayrı; anahtar cihaz adından türer. `device_tokens_test.py` 5.
- **Kalıcılık (madde 15):** `REHBER_STATE_DB` (SQLite, isteğe bağlı): yalnız hatırlatıcı sözleri/zamanları ve SOS gönderim zamanları; okunan metin, ses, görüntü, konum yazılmaz; 24 saatten eskiler silinir. Yeniden başlatmayı farklı monoton saatle taklit eden testler: `state_store_test.py` 5.
- **Yerel VLM (madde 2):** `REHBER_VLM_PROVIDER=ollama` (`OllamaDescriber`): aynı istem, aynı JSON şeması, aynı doğrulama ve OCR çift okuyucusu. Sahte sunucuyla 4 test; gerçek yerel `gemma4:e4b-it-q4_K_M` ile tek duman denemesi: 3,2 s, şemaya uygun, SKT doğru. `scene_look`'un levha/giysi yapısı sunucuya **taşınmadı** (Claude istemi değişikliği bu makinede API anahtarı olmadan sınanamaz; yerel yol köprüde zaten var).
- **Akış ucu (madde 15):** `/v1/ask/stream` de çevrimdışı çift okumayı kullanıyor (`first_answer.offline_check`). VLM'i akışa bağlamak **yapılmadı** (akışın aşama sözleşmesini değiştirir).
- **Kota ve metrikler (madde 15):** `REHBER_CLOUD_DAILY_LIMIT` (cihaz başına günlük sahne modeli çağrısı; aşılınca OCR + "Bugünkü bulut hakkı doldu"), `REHBER_METRICS_FILE` (istek başına JSON satırı; metin/görüntü/belirteç/cihaz/IP yok) + `metrics.py` özetleyici. `quota_metrics_test.py` 4.
- **Piper imajda (madde 1):** `piper-tts==1.9.0` + ölçülen ses; compose varsayılanı `piper`. Piper çalışmazsa sunucu 503 yerine espeak-ng ile konuşur. `voice_master`'ın RMS/sınırlayıcı zinciri sunucuya **taşınmadı** (ffmpeg zinciri eşdeğer EQ'yu yapıyor; WER kazancı `tr_speech`'ten).
- **Barkoddan ad (madde 3'ün devamı):** `REHBER_PRODUCT_DB` + `product_db.py`: İTS karekodu → TİTCK ilaç adı, etken madde, kısıtlı reçete türü; EAN → OpenFoodFacts adı ve Türkçe alerjenleri. `product_db_test.py` 5 (gerçek TİTCK listesiyle 1 test).
- **Ayıklayıcı düzeltmesi:** kutudaki adet ("10 kapsül", "20 film tablet") artık doz sayılmıyor (tablet/kapsül sayısı yalnız 1–4). Görülmemiş tohum 45 (2.400 görüntü, düzeltmeden sonra): yalnız OCR'ın 13 yanlış kritik değerinden (doz 2, SKT 3, fiyat 8) **hiçbiri** sese ulaşmadı (hepsi "çelişki"); bedeli doğruların 68/3.541'i (%1,9) geri tutuldu. Tohum 43'te 9 → 1 idi; iki tohum birlikte 22 yanlıştan 1. Rapor: `release/reports/dual-reader-offline-seed45.json`.

### 5.3 PoC firmware (derlendi + host testli; **hiçbiri donanımda denenmedi**, karta yazılmadı)

PoC kartta değil, kablolu MAX30102/MPU6050/ADS1115/DRV2605L/GPS bu bilgisayara bağlı değil. Derleme bu oturumda ayrıca doğrulandı (çekirdek 3.3.2, `--warnings all`, 0 uyarı; IRAM kapısı ilk kez gerçek ELF'te):

| Varyant | Program (önce → sonra) | Global | IRAM boş |
|---|---|---|---|
| v82 | 2.023.075 → 2.034.891 B | 110.896 → 111.408 B | 2.101 → 2.101 B |
| Mikrofonlu | 2.154.739 → 2.165.107 B | 112.472 → 112.976 B | 701 → 701 B |

| Madde | Durum | Ayrıntı |
|---|---|---|
| 5 MAX30102 + takılı mı | Yapıldı | `firmware/health/Max30102Wear.h` (250 ms'de bir kısa IR ölçümü, 10 s'de bir yonga sıcaklığı). Gerçek `worn` düşme algılayıcıya, titreşime ve engel sonarına gider; çıkarılmışken yeni düşme alarmı ve önemsiz titreşim yok, güvenlik alarmları sürer. Sensör yok/yanıtsızsa bugünkü gibi "takılı" sayılır. ≥ 40 °C'de kamera işi reddedilir. Eşikler (0,12 / 0,06) **ölçülmedi**: bilekte, havada ve masada denenene kadar `REHBER_POC_WEAR_GATE 0` önerilir |
| MPU6050 sıcaklığı | Yapıldı | `firmware/poc/ImuTemp.h`; ayrı sıcaklık–sapma tablosu yok (`AttitudeFilter` durgunken sapmayı zaten öğreniyor) |
| GPS GGA/HDOP | Yapıldı | Doğruluk HDOP × 5 m (5–250 m), yoksa 25 m |
| 11 Pil + hayatta kalma kipi | Yapıldı | `firmware/poc/CellGauge.h`: yük altındaki okumalar atılır, 5 dinlenik okumanın ortancası. ≤ %10'da kamera, ajan, ses dinleme kapanır; düşme, READ+STOP SOS, saat açık kalır. LiPo eğrisi bu hücre için ölçülmedi |
| 11 İşlemci saati / uyku | Kısmen | Boşta/çıkarılmışken 80 MHz, işte 240 MHz. **Otomatik hafif uyku yapılamadı:** çekirdeğin hazır ESP-IDF'inde `CONFIG_PM_ENABLE` kapalı; özel IDF derlemesi gerekir |
| 4 Deney B cihaz kaydı | Yapıldı | Okuma başına `ttfa:` satırı (`press/ack/cap/sent/head/reply/audio/voice/total`, pil, sıcaklık) + saniyede bir `pwr:`. Bilgisayar tarafı `scripts/tubitak/deney_b_gunluk.py` (CSV, analiz betiği okuyor; test 3) |
| 12 Titreşim eşiği merdiveni | Yapıldı | `PerceptionStaircase` (1 yukarı/2 aşağı), açılışta READ basılı ya da menüden; sonuç NVS'te |
| 12 En keskin kare | Kısmen | İki karelik seçim yazıldı ama **kapalı** (`REHBER_POC_READ_BURST 0`): bir kare gecikme ekliyor, önce `ttfa:` ile tezgâhta karşılaştırılmalı |
| 12 Akışlı MP3, tamburda GimbalAim | Yapılmadı | Akış için parça parça okuma + halka tampon gerekir; gimbal için servo yönü ve kamera yerleşimi ölçülmedi (yanlış işaret kamerayı sayfadan çevirir) |
| 16 BLE parolası sesle | Yapılmadı | Ses paketinde rakam sesi yok; ton olarak 6 haneli parola iletilemez ve tek kurulum yolu bozulur |
| 21 Takton eğitici, sağır-kör kipi | Yapılmadı | Takton adlarının sesi yok; sayıları titreşimle vermek için yeni, algı modelinde sınanmış bir kod gerekir |
| 19 OTA (PoC) | Yapılamaz | 4 MB flaş: tek 2,625 MB uygulama yuvası; iki yuva + 1.280 KiB ses bölümü sığmaz |
| 20, 22 V84 / STM32U575 / nRF9151 | Yapılmadı | V84 taslağı ve kartı yok; STM32 derleyicisi kurulu değil (yalnız açılmamış ARM GCC arşivi); nRF Connect SDK yok |

Başkalarını etkileyen: 10 yeni cümle (110–119; ses paketi yeniden üretilene kadar ton), kamera sonucu olayında yeni 14 (sıcak) ve 15 (pil) kodları — Android metinleri bu oturumda eklendi. Yeni host testleri `check.sh`'ta: `poc_power_test` (119 kontrol), `max30102_wear_test` (70), `nmea_gga_test` (153), `cell_gauge_test` (2.055).

### 5.4 Android (birim testli; **gerçek telefonda denenmedi**)

Gradle `testDebugUnitTest lintDebug assembleDebug` başarılı; 246 birim testi (78 yeni).

| Madde | Durum | Ayrıntı |
|---|---|---|
| 17 `tr_speech` Java portu | Yapıldı | `TrSpeechNormalizer` (Python testlerinin hepsi + Python'un ürettiği 124 altın satır). Telefonun bütün TTS çıkışına uygulanır |
| 13 Rota kütüphanesi | Yapıldı | Adlı rotalar uygulama deposunda (kaydet/listele/yeniden adlandır/sil), `ACTION_CREATE_DOCUMENT` ile dışa aktarma, nokta başına refakatçi notu (telefonda söylenir; RBR2 metin taşımaz), `RouteSimplifier` (≤ 500 → ≤ 100 nokta, RBR2 kurallarına uygun). Dönüş işaretleri GPS gürültüsü σ ≤ 2 m'de doğru, σ = 4 m'de %63'e düşüyor |
| 8 Arka plan + ortak bağlantı + olaylar | Kısmen | `LinkHub` (kurulum ekranı aynı BLE bağlantısını kullanır), "Arka planda çalış" ayarıyla ön plan servisi (Android 14 türleri), `EVT_LOW_BATTERY` ve `EVT_CAMERA_RESULT` işleniyor. **Sınır:** iş hâlâ `MainActivity`'de; servis yalnız süreci canlı tutar; Android uygulamayı öldürürse ya da yeniden başlatmada durur |
| 14 Para sayma | Kısmen | `BanknoteTally` ("50 lira eklendi, toplam 170 lira", "sıfırla"). Banknot en-boy oranı **bağlanmadı**: komşu küpürler %1,7–4 farklı, elde tutulan kâğıtta bu kesinlik ölçülemez |
| Canlı kadraj koçu | Yapıldı | `FramingCoach` (sunucunun kelime kutusu kuralları); sunucudaki "kelime yokken satır izi" sezicisi taşınmadı |
| 17 SOS tatbikatı + tanılama | Yapıldı | SMS/arama göndermeden zinciri anlatır; BLE RSSI, pil, son olaylar (bileklik sürüm bildirmiyor) |
| 17 13 ses eşitliği | Kısmen | Bilekliğin CNN'i Java'ya taşındı (C++ ile 18 pencerede 1e-4 içinde aynı). Kural algılayıcıları (çaydanlık düdüğü vb.) taşınmadı; telefon mikrofonu için eşikler ayarlanmadı |
| Teknik borç (u575 ortak modül) | Yapılmadı | Önceliksiz bırakıldı |

### 5.5 "Rehber" uyandırma kelimesi (rapor §4.3)

`scripts/hardware/wake_word.py` (80 ms adım, eşik + 1,5 s bekleme), `scripts/tests/eval_wake_word.py` (`synth`/`eval`/`train`/`bench`), doğrulayıcı `.tools/wake-models/rehber_verifier.npz` (192 KiB, sabit tohumla yeniden üretilebilir). Yalnız sentetik sesler; her ses, öbür üçüyle (+ Piper/espeak çoğaltmasıyla) eğitilen modelle sınandı, eşik yalnız eğitim seslerinden seçildi:

| Dışarıda bırakılan ses | Whisper kuralı uyandı | Dedektör "Rehber" | Yanlış uyanma: başkasının konuşması | "Rehber"siz bas-konuş |
|---|---|---|---|---|
| chatterbox | 31/36 | 34/36 | 0/44 | 0/80 |
| mms | 23/36 | **18/36** | 1/44 | 0/80 |
| piper-dfki | 22/36 | 36/36 | 0/44 | 2/80 |
| piper-dfki-fast | 26/36 | 33/36 | 0/44 | 0/80 |
| Toplam | 102/144 (%70,8) | 121/144 (%84,0) | 1/176 | 2/320 |

**Karar: bağlanmadı.** Toplamdaki kazancın çoğu eğitim çoğaltmasında da kullanılan Piper dfki tabanlı seslerden geliyor; tek gerçekten görülmemiş konuşmacıda (MMS) dedektör Whisper'dan kötü. Olumsuz seste yanlış uyanma ≈3,2/saat (görülmemiş seslerin konuşmasında 7,8/saat); sürekli dinleyen uyandırmada hedef < 0,5/saat. "Whisper kuralı VEYA dedektör" 134/144 uyandırıyor ama yanlış uyanmayı da getiriyor. Öneri: STT sunucusunda yalnız puan döndüren "gölge" kip ve rızalı insan sesiyle ölçüm (ajanın taslağı bu belgenin dışında, kod değiştirilmedi). CPU: 80 ms adımda 1,85 ms (bir çekirdeğin ≈%2,3'ü).

## 6. Kullanıcı kararı: bileklik için yalnız Gemma (11 Aralık 2026, gece)

"Senin dışında Opus kullanılmasın; saatin yaptığı her şey için Gemma kullanılmalı." Claude/Opus yalnız sunucunun üç model katmanındaydı (sahne, ajanın serbest istekleri, cam taraması); üçü de yerel Gemma'ya (`local_vlm.py`, Ollama) geçti, `REHBER_VLM_PROVIDER` varsayılanı `ollama`, Anthropic SDK'sı ve anahtarı dağıtımdan çıktı. Bu belgedeki "bulut modeli / Claude" ifadeleri o tarihten önceki durumu anlatır; §5.2'deki Ollama sağlayıcısı artık varsayılandır. Yerel katmanlar izin başlığı istemez. Gerçek Gemma ile duman denemesinde görülen iki doğrulayıcı açığı (istenmeyen `stop`, yanlış "güvenlik sesini kapattım") kapatıldı. Cam taramasının Gemma ile doğruluğu ölçülmedi. Ayrıntı: CHANGELOG en üst girdi, `services/ocr/README.md` "Yerel görsel model".

**Claude kod yolu silindi (aynı gece).** Kullanıcı "Delete it" dedi: `scene.py`, `agent.py` ve `glass.py`'deki Anthropic istemcisi, Claude istek kurucuları, cevap ayrıştırıcıları ve SDK hata eşlemesi; `local_vlm.provider()` ve `REHBER_VLM_PROVIDER` tamamen kaldırıldı. `SceneDescriber`, `AgentLlm` ve `GlassFinder` artık doğrudan Gemma uygulamasıdır (`Ollama…` adları takma ad olarak kaldı). Artık oluşamayan durumlar (`sdk_missing`, `rate_limited`, `auth_error`, `refusal`) durum listelerinden çıktı; sözlü notlar "Görsel asistan …" oldu. Testler sahte Ollama'ya taşındı. Protokoldeki 0x22 "bulut izni" alanı eski cihazlarla uyum için kaldı; sunucu onu yok sayar.
