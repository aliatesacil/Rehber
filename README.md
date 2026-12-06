# REHBER — Görme engelliler için yardımcı bileklik

REHBER; bilekten yazı okuyan, Türkçe seslendiren ve önceden yürünüp doğrulanmış rotada titreşimle yönlendiren giyilebilir bir prototip projesidir. Android uygulaması, bileklik firmware'i, KiCad donanımı, 3B baskı kasaları ve OCR/ses servisi aynı depoda geliştirilir.

> **Durum:** Fiziksel üretim, lehimleme, PCB/RF/ısıl ölçüm, sızdırmazlık, düşme ve insan katılımlı saha testi yapılmadı. Bu depodaki sonuçlar yazılım, CAD, simülasyon ve statik doğrulama kanıtlarıdır.

## Güncel hatlar

| Hat | Durum | Giriş |
|---|---|---|
| PoC / ESP32-CAM | Mekanik v82, Android 0.4/0.5, PoC kasası ve dilimlenmiş STL'ler | [mechanical/v82-poc-dilimlenmis](mechanical/v82-poc-dilimlenmis/README.md) |
| Normal hedef | Mekanik v84: bileğe oturan eğik gövde, 7 alt yüz bedeni (2 çocuk: 3XS, XXS; 5 yetişkin: XS–XL) + beden tarağı, 35 mm önkol boyu, sabit kamera, yaylı PPG adası; v83/v64/v66 önceki hedefler | [mechanical/v84-hissedilmez](mechanical/v84-hissedilmez/README.md) |
| Gelişmiş donanım | v0.11 fit PCB, v0.10 araştırma konuları, STM32U575/nRF9151 hedefleri | [hardware/README.md](hardware/README.md) |
| OCR/yapay zekâ servisi | JPEG → Türkçe OCR → MP3; rızayla açık uçlu görüntü sorusu (Claude, çift okuyuculu kritik sayı doğrulaması), kadraj koçu | [services/ocr/README.md](services/ocr/README.md) |
| PoC cihaz yazılımı | ESP32-CAM `RehberPoc`: tuşlar, okuma, bekleme, düşme, titreşim sözlüğü, ToF engel uyarısı, BLE | [firmware/poc/README.md](firmware/poc/README.md) |

## Rakiplere göre konum

OrCam, Envision, Be My AI, Seeing AI, Lookout, WeWALK ve Sunu Band ile karşılaştırma, pazardaki boşluklar ve "daha iyi" iddiasının ölçüleceği hedefler: [docs/competition/RAKIP_ANALIZI.md](docs/competition/RAKIP_ANALIZI.md).

## Hızlı başlangıç

```sh
# Android (ESP32 + U575 modülleri)
cd apps/android
./gradlew testDebugUnitTest lintDebug assembleDebug

# OCR/yapay zekâ servisi testleri (Pillow gerekir)
.tools/placement-python/bin/python -m unittest tests/service/service_test.py tests/service/scene_test.py tests/service/framing_test.py

# Python rota testleri
python3 -m unittest tests/app/route_upload_test.py

# Bütün testler: rota, bütünleşik, servis, yardımcı firmware (ASan/UBSan) + Android build
bash scripts/check.sh
```

Firmware hedefleri ve derleme komutları: [firmware/README.md](firmware/README.md).  
Test grupları ve çalıştırma: [tests/README.md](tests/README.md).  
Script kategorileri: [scripts/README.md](scripts/README.md).

## Depo haritası

| Klasör | İçerik |
|---|---|
| `apps/android/` | Aktif Android Gradle ağacı: `app` (ESP32) ve `u575-private` |
| `apps/android-u575-private-delivery/` | Ayrı U575 teslim/paket kopyası |
| `archive/` | Aktif olmayan kaynak kopyaları |
| `docs/` | Kurulum, mimari, doğrulama, sürüm kayıtları, TÜBİTAK 2204-A dosyaları |
| `firmware/` | ESP32, nRF52, nRF91, STM32U575 hedefleri ve ortak başlıklar |
| `hardware/` | v02–v11 KiCad projeleri ve 239 konuluk araştırma indeksi |
| `mechanical/` | 73 mekanik sürüm klasörü; güncel PoC v82, normal hedef v84 |
| `services/ocr/` | OCR + MP3 servisi, Docker/Caddy yapılandırması |
| `scripts/` | 1.381 script; hardware/mechanical/firmware/release/tests/common/android |
| `tests/` | Hedef ve konuya göre gruplanmış testler + stub'lar |
| `tools/` | Devlog ve yardımcı araçlar |
| `release/` | Üretilmiş paketler, firmware/APK ve raporlar (git dışı) |
| `.tools/` | Yerel SDK/araç zinciri (git dışı) |

## Sürümler

Donanım, mekanik, firmware, Android ve release sürümleri farklı eksenlerdir. Hangi `vXX`'in ne olduğunu tek yerde görmek için:

- [VERSIONS.md](VERSIONS.md)
- [CHANGELOG.md](CHANGELOG.md)
- [docs/versions/](docs/versions/) — V03–V11 sürüm belgeleri

## TÜBİTAK 2204-A

Rapor, başvuru alanları, yol haritası, deney protokolleri, etik formlar, jüri soru-cevap bankası ve poster/sunum planı:

- [docs/tubitak-2204a/README.md](docs/tubitak-2204a/README.md) — başlangıç noktası
- [docs/tubitak-2204a/YOL_HARITASI.md](docs/tubitak-2204a/YOL_HARITASI.md) — son başvuru 4 Ocak 2027
- [docs/tubitak-2204a/PROJE_RAPORU.md](docs/tubitak-2204a/PROJE_RAPORU.md)

## Katkı ve düzen

- Yeni dokümanlar `docs/` altında konuya göre açılır; tarihli raporlar `docs/incidents/YYYY-AA-GG-konu.md` biçimindedir.
- Yeni scriptler `scripts/<kategori>/` altına konur; script adı `scripts/script_paths.py` içine eklenir.
- Yeni testler `tests/<grup>/` altına, fixture'lar testin yanına konur.
- Yeni mekanik sürüm `mechanical/vXX-konu/` olarak açılır ve `mechanical/README.md` indeksine eklenir.
- `release/` ve `.tools/` üretilmiş/yerel çıktıdır; commit edilmez.

Ayrıntılı çalışma düzeni: [docs/CALISMA_DUZENI.md](docs/CALISMA_DUZENI.md).  
Klasörlerin eski/yeni yolları: [docs/migration/README.md](docs/migration/README.md).
