# Sürüm envanteri

## Kısaca: beş saat var

| Ad | Ne? | Durum | Klasör |
|---|---|---|---|
| **Deneme saati** | İlk yapılan saat | Toplandı (ekip beyanı, 26 Aralık 2026); ölçülmedi | [mechanical/v82](mechanical/v82-poc-dilimlenmis/README.md) |
| **Sesli deneme saati** | Deneme saatinin mikrofonlu hali | Yalnız çizim | [mechanical/v85](mechanical/v85-poc-ses/README.md) |
| **İnce saat** | Bileğe oturan ince gövde | Yalnız çizim | [mechanical/v84](mechanical/v84-hissedilmez/README.md), elektroniği [hardware/v12](hardware/v12-hissedilmez/README.md) |
| **Yarışma saati** | Yarışmada sunulacak saat | Yalnız çizim | [hardware/v13](hardware/v13-modullu/README.md) |
| **Gelecek saat** | Yarışma saatinden sonraki adım | Yalnız çizim | [hardware/v14](hardware/v14-anakart/README.md) |

Öbür bütün kart ve kasa sürümleri eski denemedir; geçmişe bakmak gerekmedikçe açılmaz.

Aynı numara iki klasörde farklı şey olabilir: `hardware/v13-modullu` yarışma saatidir, `mechanical/v13-servo-hinge` eski bir menteşe denemesidir. Bu yüzden numara yerine yukarıdaki adları kullanın.

---

Aşağısı teknik ayrıntıdır. `vXX` farklı eksenlerde (kart, kasa, yazılım) farklı anlamlara gelir.

## 1. Donanım sürümleri

Kaynak: `hardware/`

| Sürüm | Klasör | Kapsam | Durum |
|---|---|---|---|
| v0.2 | `hardware/v02/` | Ana kart + GNSS kartı, kök tasarım | Tarihsel |
| v0.3 | `hardware/v03/` | Kamera, LTE/eSIM, ses | Tarihsel |
| v0.4 | `hardware/v04/` | Kasa/kordon electronics | Tarihsel |
| v0.5 / v0.5.1 | `hardware/v05/` | Küçültülmüş elektronik | Tarihsel |
| v0.6 / v0.7 | — | Ayrı KiCad klasörü yok; doküman/karar kaydı | Tarihsel |
| v0.8 | `hardware/v08/` | 41 × 35 × 10,7 mm hedefi | Tarihsel |
| v0.9 | `hardware/v09/` | v0.9 yerleşim | Tarihsel |
| v0.10 | `hardware/v10/` | Kontrol/elektrik/güç + araştırma | Araştırma hattı |
| v0.11 | `hardware/v11/` | Fit PCB | Son fit adayı |

- `hardware/v12-hissedilmez/` bir kart sürümü değildir: v84 gövdesi için hesaplanmış elektronik yer ve güç bütçesi (`electronics-budget.json`) ve Rev A taslak şeması (`kicad/`, ERC 0 hata). `yerlesim-denemesi/` izlerin sığdığını gösteren denemedir, üretilecek kart değildir. Kart çizilmedi, üretilmedi.
- `hardware/v13-modullu/` da kart sürümü değildir: sunulacak hazır modüllü saatin fiyat hesabı, dizmesi, kasası, kamera kapağı ve şarj istasyonu çizimidir. Parça alınmadı, hiçbir şey basılmadı.
- `hardware/v14-anakart/` çizimi bitmiş, üretilmemiş saattir: iki kart (ana kart ve nabız kartı), kasa (`kasa/`) ve üretim dosyaları (`uretim/`). Yazılım hedefi `anakart14`, sürüm `poc-0.6a`. Sunulacak saat değildir.
- `hardware/current-requirements.json` canlı gereksinim dosyasıdır; sürüm klasörlerinden bağımsızdır.
- `hardware/v10/research/INDEX.md` 239 araştırma konusunu listeler.
- v0.2 kök dosyaları 28 Kasım 2026'da `hardware/v02/` altına taşındı.

## 2. Mekanik sürümleri

Kaynak: `mechanical/` — 74 sürüm klasörü.

| Dönem | Sürümler | Durum |
|---|---|---|
| Erken gövde | v04–v11 | Tarihsel |
| Servo / hareketli kamera / FPC | v12–v53 | Tarihsel; karar kayıtları |
| Kavram / normal hedef | v58, v59, v61, v64, v66, v83, v84 | `v84-hissedilmez` güncel normal hedef (bileğe oturan eğik gövde); `v83-normal-ergo` motorlu tamburlu önceki hedef; v64/v66 açık hatalı geçmiş |
| ESP32-CAM PoC | v68–v82, v85 | v82 güncel PoC (mikrofonsuz); `v85-poc-ses` mikrofonlu fark (`REHBER_POC_VOICE=1`): GPS yerine DRV2605L ve PDM mikrofon, kapakta ses deliği. CAD ve dilimleme denetimleri geçti; basılmadı, kartlar ölçülmedi |

- Mekanik sürüm numarası donanım sürümüyle eşit değildir.
- `v24` iki klasördür: `v24-flex-leads` ve `v24-moving-pcb`.
- `v54–v57`, `v60`, `v62–v63`, `v65`, `v67` için ayrı mekanik klasör yoktur.
- Tam liste ve durum tablosu: `mechanical/README.md`.

## 3. Firmware

Kaynak: `firmware/`

| Grup | Klasör | Hedefler | Durum |
|---|---|---|---|
| ESP32-S3 | `firmware/esp32/` | `RehberV10`, `RehberV11*`, `RehberKamera`, `RehberSerialBridge`, `RehberCameraBridge` | Gelişmiş hat |
| ESP32-CAM masa ve test | `firmware/esp32/` | `RehberUsbRead` (USB ile masa köprüsü), `RehberPocKasaTest`, `RehberGimbalTest`, `RehberBaglantiTest`, `RehberSesPaketiTest` | Tek işlik test hedefleri. `RehberUsbRead` gerçek kartta çalıştı; kasa ve montaj ölçümü yok |
| ESP32-CAM (PoC) | `firmware/esp32/RehberPoc/` | `RehberPoc` (`esp32:esp32:esp32cam`, çekirdek 3.3.2) | `poc-0.6` (7 Aralık 2026): telefonsuz kullanım (BLE ile tek seferlik kurulum, NVS ayarları, SOS'u sunucuya gönderme); mikrofonlu fark `REHBER_POC_VOICE=1` (`poc-0.6v`: bas-konuş ajanı, çevre sesi dinleme, DRV2605L). İki derleme de uyarısız; donanımda denenmedi |
| nRF52840 | `firmware/nrf52/` | `RehberBileklik`, `RehberBileklikV03` | v0.1–v0.3 tarihsel |
| nRF9151 | `firmware/nrf91/` | `RehberNrf91`, `RehberNrf91Cell`, `RehberNrf91Nav` | Modem/GNSS hedefleri |
| STM32U575 | `firmware/stm32u575/` | 28 adet `RehberU575*` hedefi | Kart/bring-up deneyleri |
| Ortak | `firmware/{health,haptics,mechanics,protocol,sensors,system,poc}/` | Kütüphaneler | Ortak kaynak |

Hedef matrisi ve derleme komutları: `firmware/README.md`.

## 4. Android

Kaynak: `apps/`

| Sürüm | Uygulama | Paket | Durum |
|---|---|---|---|
| 0.4 | `apps/android/app/` | `org.rehber.bileklik` | ESP32 BLE/rota/OCR uygulaması; 7 Aralık 2026'dan beri "Bileklik kurulumu" ekranı (telefon yalnız ilk kurulum için gerekir) |
| 0.5 | `apps/android/u575-private/` | `org.rehber.bileklik.u575private` | U575 USB CDC özel prototipi |
| 0.5 teslim | `apps/android-u575-private-delivery/` | `org.rehber.bileklik.u575private` | Ayrı teslim/paket kopyası |
| 0.4 arşiv | `archive/android-esp32-0.4/` | `org.rehber.bileklik` | Eski kopya |

## 5. Servis ve release

| Bileşen | Sürüm | Kaynak | Not |
|---|---|---|---|
| OCR + MP3 servisi | v1 | `services/ocr/` | Sürüm etiketi yok; HTTP sözleşmesi testli. 7 Aralık 2026: bileklik ajanı `/v1/agent` (Whisper + Türkçe hızlı yol), `/v1/agent/look`, `/v1/sos` ([sözleşme](docs/architecture/TELEFONSUZ_AJAN.md)). 11 Aralık 2026: bütün model katmanları yerel Gemma 4 E4B (Ollama); bulut yolu ve API anahtarı silindi |
| Release paketleri | v0.1–v0.11 + araştırma | `release/` | Git dışı; `release/INDEX.md` |

## 6. Adlandırma kuralı

Yeni dosya ve klasörlerde çıplak `vXX` kullanılmaz; eksen belirtilir:

- `hw-v11`, `mech-v82`, `fw-V11Read`, `app-0.5`, `rel-2026-11-28`

Mevcut sürüm klasörlerinin adları tarihsel kimlik olarak korunur.

## 7. Güncel özet

- **PoC:** mekanik v82, ESP32-CAM, Android 0.4/0.5. Telefon yalnız ilk kurulumda gerekir; günlük kullanım tuşlar ve bas-konuş ajanıyla (mikrofonlu fark gerekir, kasa yerleşimi doğrulanmadı).
- **Normal hedef:** mekanik `v84-hissedilmez`: bileğe oturan eğik gövde, 35 mm önkol boyu, ortada 9,5 mm, 16,2–17,2 g (CAD hesabı, kayış hariç). Alt yüz 5 yetişkin bedeninde (XS–XL, R 33–54 mm) ve 2 çocuk bedeninde (3XS R 27, XXS R 29,5 mm; 5 Aralık 2026) ve beden tarağıyla seçiliyor. Sabit kamera + dokunsal mahremiyet kapağı, yaylı PPG adası, "bilek kolu" şarj beşiği. Her beden (7/7) 8/8 parça ve 21/21 sıfır çakışma probu geçti. `v83-normal-ergo` motorlu tamburlu önceki hedef (step motor kabuğu aşıyor); v64/v66 tarihsel referans.
- **Gelişmiş hat:** donanım v0.11 fit, v0.10 araştırma; firmware STM32U575/nRF9151.
- **Yapay zekâ:** yalnız yerel. Açık uçlu görüntü sorusu (`/v1/describe`), ajan ve cam taraması Gemma 4 E4B (`gemma4:e4b-it-q4_K_M`, Ollama); konuşma tanıma Whisper small; seslendirme Piper; yazı okuma Tesseract 5.5. Bulut modeli ve API anahtarı yok. Gerçek ürün fotoğraflarıyla sistemli ölçüm (Deney A) henüz yapılmadı.
- **Fiziksel doğrulama:** 1. prototip (v82) toplandı ve kart kasanın içinde okuma yapıyor (ekip beyanı, 26 Aralık 2026). Ölçüm ve fotoğraf kaydı yok. Öbür saatler üretilmedi.
