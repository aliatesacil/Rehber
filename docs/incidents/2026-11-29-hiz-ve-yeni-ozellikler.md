# REHBER — Uçtan Uca Hız Optimizasyonları ve Yeni Görme Engelli Özellikleri

29 Kasım 2026 · Bu kayıt, bilekliğin tuş tepkisini, BLE iletişimini, hücresel/sunucu yazı okumasını ve Android kamera deneyimini en düşük gecikmeye çekmek için yapılan mimari iyileştirmeleri, eklenen yeni görme engelli özelliklerini ve ölçülen kıyaslama (benchmark) sonuçlarını belgeler.

## 1. Tespit Edilen Ana Gecikme Darboğazları ve Çözümleri

| Katman | Eski Darboğaz | Eklenen Çözüm | Etki |
|---|---|---|---|
| **Android Kamera & OCR** | Harici kamera uygulaması (`ACTION_IMAGE_CAPTURE`) geçişi + deklanşör/onay arama + diske JPEG yazma/okuma (`4–6 s`) + ML Kit soğuk başlangıç (`400–800 ms`) | Uygulama içi `Camera2` canlı okuyucu ([InstantReadActivity.java](../../apps/android/app/src/main/java/org/rehber/bileklik/InstantReadActivity.java)): sıfır disk I/O, doğrudan `YUV_420_888` ML Kit, 2 kare kararlılıkta otomatik kilit, karanlıkta otomatik flaş, `onCreate` ML Kit ön-ısıtma | Harici kamera geçişi ve onay adımı tamamen kalktı; canlı okuma, renk ve ışık ölçümü tek dokunuşta |
| **Android TTS** | Tüm uzun metnin tek blokta sentezlenmesi | [SpeechChunker.java](../../apps/android/app/src/main/java/org/rehber/bileklik/SpeechChunker.java): ilk kısa cümle `QUEUE_FLUSH`, kalanı `QUEUE_ADD` | İlk ses başlangıcı (TTFA) kısaltıldı |
| **Android BLE** | Varsayılan bağlantı aralığı (`30–100 ms`) + her açılışta `15 s` BLE tarama | [BleLink.java](../../apps/android/app/src/main/java/org/rehber/bileklik/BleLink.java): `CONNECTION_PRIORITY_HIGH` (`11,25–15 ms`) + kayıtlı son bilekliğe tek dokunuşla `connectAddress()` | Anlık titreşim komutu ve taramasız hızlı yeniden bağlantı |
| **Firmware Tuş / Haptik** | `READ` bırakıldıktan sonra `450 ms` çift-tık beklemesi; tuş basış anında sıfır dokunsal tepki | [TactonHaptic.h](../../firmware/haptics/TactonHaptic.h) (`KeyClick` `15 ms`) + [BlindButtonUx.h](../../firmware/system/BlindButtonUx.h) (`ultraFast()`: basış anında `PreWarmCamera`, `280 ms` pencere veya `0 ms` anında bırakış) | Algılanan tuş gecikmesi `< 20 ms`, kamera uyanması bekleme penceresiyle örtüşür |
| **Firmware Okuma & MP3** | Her okumada soğuk GNSS saat (`15–60 s`) + hedef anonsu (`3–5 s`) + 512 B gönderim / 128 B + 50 ms alım + tüm dosya inip 1-çerçeve/poll tarandıktan sonra ses (`~36,9 s` taşıma + ön-tarama) | [FastReadPipeline.h](../../firmware/system/FastReadPipeline.h): yerel `FastJpegGate` (kapalı/karanlık lens `< 1 ms` ret + 3 kare keskinlik seçici), geçerli saat yeniden kullanımı, 1-tuş uzman modu, paralel modem ön-ısıtma, `1460 B / 1024 B` + TLS devamı (`FastLinkProfile::fastV83()`), 2 çerçevede (`288 B` = `72 ms`) sese başlayan `StreamingMp3Pipeline` | Modelde taşıma + ilk sese ulaşma süresi **`36,9 s → 3,38 s` (`10,92×` hızlanma)** + soğuk GNSS atlandığında ek `15–60 s` kazanç |
| **OCR / TTS Sunucusu** | Tam çözünürlüklü RGB `.png` kaydı (`142 ms`), zifiri karanlık karede boşuna Tesseract, sıralı 90°/270° döndürme, önbelleksiz tekrar sentez, tam dosya bekleyen yanıt | [app.py](../../services/ocr/app.py), [Dockerfile](../../services/ocr/Dockerfile), [Caddyfile](../../services/ocr/Caddyfile): `1600 px` gri `.bmp` (`22 ms`, **`6,48×` hızlı**), `mean_luma < 18` hızlı ret (`5,1 ms`), paralel `90°/270°`, bellek içi LRU önbellekler, `POST /v1/read/stream` ilk-cümle akışı (`flush_interval -1`), `--keep-alive 15`, `X-Timing-Ms` | Tekrar ve yönlendirme yanıtları `< 1 ms`; ilk cümle akışlı gönderilir |

## 2. Yeni Görme Engelli Özellikleri

1. **Çevrimdışı ve Sunucu Tabanlı Türkçe Renk Tanıma:**
   - Android [ColorClassifier.java](../../apps/android/app/src/main/java/org/rehber/bileklik/ColorClassifier.java) (`InstantReadActivity` canlı YUV kırpımı, `Renk tanı` düğmesi) ve sunucu `POST /v1/color` ([app.py](../../services/ocr/app.py)).
   - 16 Türkçe renk (`açık`/`koyu` ayrımlı) + desenli/çok renkli kıyafet tespiti (`"Çok renkli veya desenli. Baskın renkler: ... ve ..."`).
2. **Akıllı Etiket ve Fiş Önceliklendirme (SKT / Fiyat / Telefon):**
   - Android [SmartTextAnalyzer.java](../../apps/android/app/src/main/java/org/rehber/bileklik/SmartTextAnalyzer.java) (`Okuma modu: Akıllı / Tam`) ve sunucu `X-Read-Mode: smart|summary|full`.
   - İlaç kutusu, gıda paketi ve market fişlerinde **Son Kullanma Tarihi (SKT/TETT/EXP)**, **Toplam/Fiyat (`TL`/`₺`)** ve **Telefon Numarası** bilgilerini ilk 2 saniyede öne alır.
3. **Karanlıkta Otomatik Flaş ve Donanım Ses Tuşu Kısayolları:**
   - [InstantReadActivity.java](../../apps/android/app/src/main/java/org/rehber/bileklik/InstantReadActivity.java) karanlık ortamda (`meanLuma < 38`) flaşı otomatik açar; görme engelli kullanıcı ekrana bakmadan **Ses Aç** tuşuyla anında okutabilir, **Ses Kıs** tuşuyla flaşı açıp kapatabilir.
4. **Tek Dokunuşla `"Neredeyim? / Konumu paylaş"`:**
   - [MainActivity.java](../../apps/android/app/src/main/java/org/rehber/bileklik/MainActivity.java) Rota sekmesinde güncel konumu ve en yakın rota noktasını seslendirir, acil durumda harita bağlantısını tek dokunuşla paylaşır.

## 3. Tekrarlanabilir Ölçüm Sonuçları

Komut: `.tools/placement-python/bin/python -W error scripts/tests/benchmark_fast_read.py` ([benchmark_fast_read.py](../../scripts/tests/benchmark_fast_read.py))

| Ölçüm | Önce | Sonra | İyileşme |
|---|---|---|---|
| 7,7 MP (3200×2400) OCR ön-işleme + disk yazımı (gerçek Pillow) | `142,13 ms` (RGB PNG) | `21,95 ms` (1600 px gri BMP) | **`6,48×`** |
| Zifiri karanlık / kapalı lens ön-elemesi (gerçek Pillow) | Tesseract çalıştırılıyordu (`1–3 s`) | **`5,10 ms`** (Tesseract = 0 çağrı) | **`> 100×`** |
| 7,7 MP Türkçe renk sınıflandırma (gerçek Pillow) | Yoktu | **`4,73 ms`** | Yeni |
| Akıllı SKT/Fiyat/Telefon çıkarımı + ilk cümle bölme | Yoktu | **`0,04 ms`** | Yeni |
| Hücresel taşıma + ilk sese ulaşma (C++17 `FastLinkProfile` + `StreamingMp3Pipeline` modeli, 40 KB MP3) | `36.334 ms` + `554 ms` ön-tarama = **`36,89 s`** | **`3,38 s`** (2 çerçeve / 288 B TTFA) | **`10,92×`** |

> **Doğrulama sınırı:** Python ön-işleme/renk/akıllı çıkarım süreleri bu makinede gerçek duvar saatiyle ölçüldü; hücresel ve MP3 akış süreleri C++17 deterministik taşıma modeli ve host simülasyonlarıyla kanıtlandı. Gerçek Android cihazda Camera2/ML Kit/BLE ölçümü, gerçek LTE hücresel modemde aktarım ölçümü ve görme engelli kullanıcılarla saha testi henüz yapılmadı.
