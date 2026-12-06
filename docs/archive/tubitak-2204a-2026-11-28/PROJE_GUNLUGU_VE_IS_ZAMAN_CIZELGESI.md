# REHBER — Proje Günlüğü, Gelişim Tarihçesi ve İş-Zaman Çizelgesi

Bu belge, REHBER projesinin [ana sürüm tarihçesine](../../README.md) ve yapılan iki turlu doğrulama-giderme süreçlerine dayanan kronolojik proje günlüğü ile TÜBİTAK 2204-A Tablo 5 uyumlu İş-Zaman Çizelgesi'ni içerir.

---

## 1. Kronolojik Mühendislik Günlüğü (Sürüm Evrimi)

| Evre / Sürüm | Odak Konu | Alınan Mühendislik Kararı ve Elde Edilen Çıktı | Doğrulama Durumu |
| :--- | :--- | :--- | :--- |
| **v38 – v45** | Ön konsept ve bileşen araştırması | Bilekte kamera, titreşim ve sesli okuma gereksinimleri; `RBR2` ve GNSS UBX ayrıştırıcı taslakları | Yazılım birim testleri temeli (`gnss_test.cpp`) |
| **v46 – v59** | Kart yerleşimi, enerji ve akım yolları | RF/GNSS anten ayrımı, pil yerleşimi, flex kablo yönlendirme ve `TMAG3001`/`TMAG5273` açı etütleri | Yerleşim ve geometri kısıt testleri (`tests/placement/`) |
| **v60 – v61** | Mekatronik sürüş, haptik ve nabız analizi | Doğrusal adım motor (`TMC2300`) ve ERM (`307-105`) titreşim analizi; tambur **−16,6 dB / 0,443 s**; tekil maliyet **923,39 $** (55.337 TL KDV dahil) | [v61 Simülasyon Kaydı](../../hardware/v10/research/v61-drive-haptics-vitals/README.md) (fiziksel ölçüm yok) |
| **v63** | Kısıt programlama (CP-SAT) ile optimal mimari | 12.250 TL tavan altında **12.247 TL KDV dahil**, **522 puan** hedef mimari (`ESP32-S3FH4R2` + `nRF9151`); `LoadArbiter` **2.985.984** sekans | [v63 Optimal Yapı](../../hardware/v10/research/v63-optimal-build/README.md) |
| **v64** | ESP32-S3 + STM32 + nRF9151 KiCad PCB etüdü | Yönlendirme öncesi taslak yerleşim üretimi | **Açık Denetim Bulgusu:** 247 yönlendirilmemiş net, `U2` pin `29` (`VIO`), `U6` (`TMC2300`), push-pull 3.0 V/2.8 V marjı (`R109`/`R110` I²C pull-up'ları geçerli) |
| **v74 – v82 (PoC)** | Atölyede üretilebilir düşük maliyetli PoC | `ESP32-CAM` + `Adafruit 4524` (`poc82-adasup.stl` taşıyıcılı, 2 katlı `10 cm DÜZ FFC`) + `SG90` (`23,1 mm`, `±0,75 mm` dikey pay) + `5 V` mini step-up (kumpas kapısı `≤10,5×11,8×6,2 mm`, `GPSM` önünde 2. `470 µF` `BST_CAP`) + `PAM8403` + `ADS1115` + `TPS7333` (`IRLML6401`, `R13` sökümü, `Pil_SW` GPS/AIN1, `GPIO12 10 kΩ`, ilk pilli test öncesi `TP4056 10 kΩ/4,7 kΩ`) + `2 × 5` kilitli demet (`15,4 mm` zarf); cihaz **3.976,05 TL**; 10+2 PETG parça (`51,9 g` / `≈6 sa 26 dk` PrusaSlicer 2.9.2; `200 × 200` tek tablada `51,8 g` / `6 sa 22 dk`) | **154/154** CAD/özet kontrolü, **12/12** kapalı manifold STL (`poc82-deck` & `poc82-adasup`), **126/126** XLSX formülü, **59/59** stoklu bağlantı, `v82 rev3–rev5` *(fiziksel baskı/ölçüm bekleniyor)* |
| **2. Tur Hata Testi** | Uçtan uca otomatik + derin statik denetim | 223 C/C++ dosyası (208 PASS), 1.407 `.py` compile, Android + OCR servisi + STM32/V11 derin kod incelemesi | Kritik/Yüksek/Orta öncelikli yazılım ve donanım hataları çıkarıldı |
| **2. Tur Düzeltme & Doğrulama** | Yakalanan yazılım hatalarının giderilmesi ve doğrulama | STM32 UART (öncelik 5, `ICR`, `__DSB/__ISB`), Flash seçici `FLASH_FLAG_ECCC`, USB `teardownFault`, ESP32 8 taslakta 512 B ring kuyruk (`drainSerial` sırası), Servis (`ffmpeg` 1T, Caddy `2MiB`/`60s`, `UnicodeDecodeError`), Android (`MAX_PEM=3584`, `staleBondHint`, `ActivityNotFoundException`, arka plan I/O, EXIF `null` koruması, Lint `11` uyarı) | İlgili 19 C/C++ testi (`-Werror` + ASan/UBSan), Python **23/23**, Android **23 + 24 PASS** (`0` hata); değişen 117 dosya nedeniyle **136** kanıt JSON SHA'sı eskiye düştü |

---

## 2. İş-Zaman Çizelgesi (2204-A Tablo 5 Biçimi)

| İş Paketi No | Yapılacak İşlerin Tanımı | Sorumlu Ekip Üyesi | Öngörülen Zaman Aralığı | Gerçekleşen Durum |
| :---: | :--- | :--- | :--- | :--- |
| **1** | Literatür taraması, WCAG/WHO erişilebilirlik ve sistem gereksinimi analizi | `[Öğrenci Adı 1]` (Danışman rehberliğinde `[Danışman Adı]`) | 1. – 3. Haftalar | **Tamamlandı** |
| **2** | CP-SAT bileşen optimizasyonu (`v63`), titreşim/ERM/PPG sayısal modelleme (`v61`) | `[Öğrenci Adı 1]` | 4. – 6. Haftalar | **Tamamlandı** |
| **3** | PoC v74–v82 mekanik CAD tasarımı, OpenSCAD geometrileri, PrusaSlicer dilimleme ve BOM XLSX hazırlığı | `[Öğrenci Adı 1]` | 7. – 10. Haftalar | **Tamamlandı** *(v82 rev2–rev5 CAD/elektrik/montaj bulguları giderildi; fiziksel baskı ve kumpas/yük ölçümü bekleniyor)* |
| **4** | STM32/ESP32/nRF9151 gömülü yazılım, Android eşlikçi (`RBR2`/`RCF1`) ve Python OCR/TTS servisinin geliştirilmesi | `[Öğrenci Adı 1]` | 11. – 16. Haftalar | **Tamamlandı** |
| **5** | 1. ve 2. Tur otomatik test süitleri (ASan/UBSan, Gradle, Python unittest, STL/BOM), derin kod denetimi ve yazılım yamaları | `[Öğrenci Adı 1]` | 17. – 20. Haftalar | **Tamamlandı** *(6 NCS SDK testi, `pcbnew` & 136 kanıt JSON araç zinciri bekliyor)* |
| **6** | TÜBİTAK 2204-A raporu, özet, poster/sunum ve etik uyum belgelerinin güncellenmesi | `[Öğrenci Adı 1]` (Danışman kontrolünde `[Danışman Adı]`) | 21. – 22. Haftalar | **Tamamlandı** |
| **7** | Hedef derleyicilerle kanıt JSON'larının yenilenmesi, `v64` PCB tamamlama, fiziksel 3B baskı ve **MEB/Etik izinli saha testleri** | `[Öğrenci Adı 1]` | Sonraki Faz (23.+ Haftalar) | **Planlanan / Beklemede** |

---

## 3. Açık Doğrulama ve Donanım Takip Kaydı (Sonraki Faz Girdisi)

Yazılım ve servis tarafındaki kritik hatalar yamalanıp host testlerinden geçirildikten sonra, fiziksel üretim veya kanıt yenilemesi öncesi kalan somut açık kalemler:
1. **Hedef Derleyici Kanıtları (`136` JSON):** Değiştirilen `117` dosya (`STM32`, `ESP32`, `tests/`) nedeniyle `89` STM32 ve `47` STM32-dışı kanıt JSON dosyasındaki SHA-256 hash'leri güncelliğini yitirmiştir. `arm-none-eabi`, ESP32 Arduino çekirdeği ve `/tmp/rehber-ncs-sdk` kurularak `check_v11_*` ve `check_u575_*` betikleri yeniden çalıştırılmalıdır.
2. **Mekanik Fiziksel Baskı & Kumpas/Yük Doğrulaması:** `poc82-deck.stl`, pil anahtarı, FPC yarığı, `poc82-adasup.stl` taşıyıcısı, `2. 470 µF` (`BST_CAP`), kilitli `2 × 5` demet (`15,4 mm`), `WCHG`/`WADS`/`WCAP` kanalları, `8,5 mm` vida deliği, `TP4056 R_PROG` montaj sırası ve `200 × 200 mm` tabla CAD/PrusaSlicer (`154/154`, `12/12` STL) düzeyinde giderilmiştir; üretim onayı için `5 V` boost kumpas kapısı (`≤ 10,5 × 11,8 × 6,2 mm`), `poc82-fit-test.stl` baskısı ve yük altında besleme/FFC hareket testi gereklidir.
3. **PCB v64 (`scripts/hardware/build_v64_host.py`):** `U2` pin 29 `VIO`, `U6` (`TMC2300`), push-pull `CAM_XCLK`/`CAM_PWDN` seviye marjı ve 247 bağlı olmayan netin tamamlanması; `pcbnew` ile `fine_pitch_rules.py` ve `verify_netlist.py` çalıştırılarak DRC = 0 alınması (`R109`/`R110` I²C pull-up'larının `CAM_2V8`'e gitmesi hata değildir).
4. **Protokol Hizalaması:** V11 taslaklarında `K` komutundaki `MAX=4366` paket sınırı ile `RC_CA_MAX=3584` CA sınırı arasındaki ayrımın dokümantasyon/yanıt metinlerinde netleştirilmesi (Android tarafı `MAX_PEM = 3584` ile sınırlandırılmıştır).
5. **Dondurulmuş Android APK Ağacı:** `archive/android-esp32-0.4/` ve `apps/android-u575-private-delivery/` klasörleri sürüm APK izlenebilirliği için bilinçli olarak dondurulmuş bırakılmıştır; `apps/android/` üzerindeki yamalar bunlara ileride sürüm kesiminde aktarılabilir.
