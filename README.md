# REHBER — Görme engelliler için yardımcı bileklik

REHBER; bilekten yazı okuyan, Türkçe seslendiren ve önceden yürünüp doğrulanmış rotada titreşimle yönlendiren giyilebilir bir prototip projesidir. Android uygulaması, bileklik firmware'i, KiCad donanımı, 3B baskı kasaları ve OCR/ses servisi aynı depoda geliştirilir.

**Telefon yalnız ilk kurulumda gerekir.** Kurulumda eşleştirme, Wi-Fi, sunucu, profil ve acil kişiler aktarılır. Günlük kullanım bileklikten yapılır: iki tuş ve bas-konuş yapay zekâ ajanı (bas-konuş için mikrofonlu PoC farkı gerekir). Okuma, soru sorma, renk, para, ışık, ayarlar ve acil yardım telefon olmadan çalışır. [Kullanım](docs/guides/TELEFONSUZ_KULLANIM.md), [sözleşme](docs/architecture/TELEFONSUZ_AJAN.md).

**Cam kırılması ve sessiz yön (geliştiriliyor).** Bileklik cam kırılma sesini tanıyıp uyarır. Kol taramasıyla kırık parçaların saat yönünü ve uzaklığını bulur. Yönü toplu taşıma gibi yerlerde konuşmadan, Taptic tarzı keskin titreşimlerle verir. Donanımda ve kullanıcıyla denenmedi. [Tasarım ve durum](docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md).

**Ses tanıma (geliştiriliyor).** Apple'ın Ses Tanıma özelliği gibi bileklik kapı tıklatma, öksürük, bebek ağlaması, köpek, kedi, akan su, cihaz uyarısı, çaydanlık, kapı zili ve alarmları kendi içinde tanır; ses kaydetmez. Hangi seslerin bildirileceği ajana söylenir. Sessiz kipte ses, numaralı bir titreşim koduyla verilir. Donanımda ve bilek mikrofonunda denenmedi. [Tasarım ve ölçülenler](docs/architecture/SES_TANIMA.md).

> **Yapay zekâ yalnız yerelde (11 Aralık 2026).** Üründeki bütün model işleri ekibin kendi bilgisayarında çalışır: görsel dil modeli ve ajan Gemma 4 E4B (Ollama), konuşma tanıma Whisper, seslendirme Piper, yazı okuma Tesseract. Bulut modeli ve API anahtarı yoktur. Gemma yaklaşık 6,6 GB bellek kaplar; ölçümler 8 GB'lık bir ekran kartıyla yapıldı.

> **Durum (27 Aralık 2026):** İlk deneme saati (v82) toplandı; kart kasanın içinde okuma yapıyor (ekip beyanı, 26 Aralık). Fotoğrafı ve ölçümü depoda henüz yok. Öbür saatler yalnız çizimdir. Isıl ölçüm, su, düşme ve insan katılımlı deney yapılmadı. Depodaki sonuçlar yazılım, CAD, benzetim ve hesap kanıtlarıdır.

## Güncel hatlar

| Hat | Durum | Giriş |
|---|---|---|
| **Deneme saati (v82, ESP32-CAM)** | İlk yapılan saat. Toplandı (ekip beyanı), ölçülmedi. Kasa, dilimlenmiş STL'ler ve montaj rehberi | [mechanical/v82-poc-dilimlenmis](mechanical/v82-poc-dilimlenmis/README.md) |
| İnce saat (v84) | Yalnız çizim: bileğe oturan eğik gövde, 7 alt yüz bedeni (2 çocuk: 3XS, XXS; 5 yetişkin: XS–XL) + beden tarağı, 35 mm önkol boyu, sabit kamera, yaylı PPG adası; v83/v64/v66 önceki hedefler | [mechanical/v84-hissedilmez](mechanical/v84-hissedilmez/README.md) |
| **Yarışma saati (v13)** | Sunulacak saatin tasarımı. Hazır modüllü, şarj istasyonlu saat: kasa, kamera kapağı, su ve bedel hesabı çizildi. Parça alınmadı, basılmadı, denenmedi | [hardware/v13-modullu](hardware/v13-modullu/README.md) |
| Gelecek saat (v14, tek kartlı) | v13'ten sonraki adım: kart, kasa ve üretim dosyaları çizildi. Hiçbiri üretilmedi | [hardware/v14-anakart](hardware/v14-anakart/README.md) |
| Gelişmiş donanım | v0.11 fit PCB, v0.10 araştırma konuları, STM32U575/nRF9151 hedefleri | [hardware/README.md](hardware/README.md) |
| OCR/yapay zekâ servisi | JPEG → Türkçe OCR → MP3; açık uçlu görüntü sorusu (yerel Gemma 4 E4B, çift okuyuculu kritik sayı doğrulaması), kadraj koçu; bileklik ajanı (`/v1/agent`: ses → yazı → hızlı Türkçe kalıp / yerel Gemma → sesli cevap + cihaz eylemleri), telefonsuz SOS (`/v1/sos`) | [services/ocr/README.md](services/ocr/README.md) |
| PoC cihaz yazılımı | ESP32-CAM `RehberPoc`: tuşlar, okuma, bekleme, düşme, titreşim sözlüğü, ToF engel uyarısı, BLE; bas-konuş ajanı (mikrofonlu fark `REHBER_POC_VOICE`), BLE ile tek seferlik kurulum, telefonsuz SOS | [firmware/poc/README.md](firmware/poc/README.md) |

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

Yavaş testler `scripts/tests/run_parallel.py` ile aynı anda koşar.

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
| `hardware/` | v02–v11 KiCad projeleri, v12–v14 saat tasarımları ve 239 konuluk araştırma indeksi |
| `mechanical/` | 74 mekanik sürüm klasörü; deneme saati v82, ince saat v84 |
| `services/ocr/` | OCR + MP3 servisi, Docker/Caddy yapılandırması |
| `scripts/` | 1.400'den fazla script; hardware/mechanical/firmware/release/tests/tubitak/common/android |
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
- [docs/tubitak-2204a/KALAN_ISLER.md](docs/tubitak-2204a/KALAN_ISLER.md) — doldurulacak yerler ve ekip onayları
- [docs/guides/SERGI_GUNU.md](docs/guides/SERGI_GUNU.md) — sergi günü: tek komutla açılış (`bash scripts/hardware/sergi.sh`), jüri ekranı ve tuşları, bozulursa ne yapılır
- [docs/verification/KARAR_DENETIMI.md](docs/verification/KARAR_DENETIMI.md) — büyük tasarım kararlarının bağımsız denetimi

## Katkı ve düzen

- Yeni dokümanlar `docs/` altında konuya göre açılır; tarihli raporlar `docs/incidents/YYYY-AA-GG-konu.md` biçimindedir.
- Yeni scriptler `scripts/<kategori>/` altına konur; script adı `scripts/script_paths.py` içine eklenir.
- Yeni testler `tests/<grup>/` altına, fixture'lar testin yanına konur.
- Yeni mekanik sürüm `mechanical/vXX-konu/` olarak açılır ve `mechanical/README.md` indeksine eklenir.
- `release/` ve `.tools/` üretilmiş/yerel çıktıdır; commit edilmez.

Ayrıntılı çalışma düzeni: [docs/CALISMA_DUZENI.md](docs/CALISMA_DUZENI.md).  
Klasörlerin eski/yeni yolları: [docs/migration/README.md](docs/migration/README.md).
