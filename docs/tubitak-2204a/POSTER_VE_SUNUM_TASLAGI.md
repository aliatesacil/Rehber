# REHBER — Bölge ve Final Sergisi Poster, Stant ve Sunum Taslağı

Bu belge, **2204-A Lise Öğrencileri Araştırma Projeleri Yarışması 2027 Başvuru Rehberi** Bölüm 3.5 ve **Şekil 2 / Şekil 3** ölçütlerine birebir uyumlu sergi posteri, stant yerleşimi ve jüri sunum taslağını sunar.

---

## 1. Poster Ölçü ve Biçim Standartları (Rehber Şekil 2 Uyumu)

- **Toplam Poster Boyutu:** **385 cm genişlik × 120 cm yükseklik** (üç parçalı pano düzeni).
  - **Sol Kanat (YAN):** **95 cm × 120 cm**
  - **Orta Panel (ORTA):** **195 cm × 120 cm**
  - **Sağ Kanat (YAN):** **95 cm × 120 cm**
- **Tipografi Kuralları:**
  - **Proje Başlığı:** **80 pt** (okunaklı sans-serif, örn. Calibri Bold)
  - **Öğrenci Adları (Sergi Aşaması):** **48 pt**
  - **Gövde Metni / Alt Başlıklar:** Uzaktan (~1,5–2 m) rahat okunacak yüksek kontrastlı koyu metin / açık zemin veya yüksek kontrast erişilebilir palet (en fazla 2 yazı tipi: örn. **Calibri** + teknik veriler için **Consolas**).
- **Resmî Logo Yerleşimi:** Üst şeritte sol/sağ köşelerde **T.C. Millî Eğitim Bakanlığı (MEB)** ve **TÜBİTAK** logoları rehber yerleşimine uygun konumlandırılır.
- **Sergi Stant Ölçüsü (Rehber Şekil 3):** **2,00 m (genişlik) × 1,00 m (derinlik) × 2,50 m (yükseklik)**.
- **Sergi Alanı Yasakları:** Standa **okul flaması, bayrağı, okul afişi veya kurum tanıtım broşürü asılması yasaktır**. Sergilenen her donanım/maket güvenli voltaj ve kapalı pil muhafazası ile sunulmalıdır (üretilmemiş PoC için 3B baskı maket veya CAD görselleri açık etiketle **"Simülasyon / CAD Çıktısı"** olarak sunulur).

---

## 2. 385 × 120 cm Üç Panelli Poster Yerleşim Planı

```text
+---------------------------+---------------------------------------------------+---------------------------+
|     SOL KANAT (95 cm)     |               ORTA PANEL (195 cm)                 |     SAĞ KANAT (95 cm)     |
|                           | [MEB]     PROJE BAŞLIĞI (80 pt)         [TÜBİTAK] |                           |
|  1. PROBLEM VE AMAÇ       |           Öğrenci Adları (48 pt)                  |  4. 2. TUR TEST & YAMA    |
|  - WHO (2019) görsel      |                                                   |  - 208 C/C++ ASan/UBSan   |
|    erişim engelleri       |  3. SİSTEM MİMARİSİ VE BULGULAR                   |  - 47 Android, 23 Python  |
|  - El serbestliği & gizli |  +---------------------------------------------+  |  - Kapatılan Yamalar:     |
|    kamera tamburu ihtiyacı|  | Şekil: REHBER Blok Mimari & v82 CAD Görseli |  |    STM32 UART/ECC/USB,    |
|  - 3 Ana Hipotez (H1–H3)  |  +---------------------------------------------+  |    Servis 503/2MiB,       |
|                           |  | Grafik: Bütçe & Tasarım Karşılaştırması    |  |    Android MAX_PEM/Lint   |
|  2. YÖNTEM                |  |  - Ticari Ürün vs v61 (55.337 TL KDV d.)    |  |                           |
|  - CP-SAT Optimizasyon    |  |  - v63 Optimal (12.247 TL / 522 puan)       |  5. SONUÇ, ETİK VE ÖNERİ  |
|  - Dinamik Titreşim Mod.  |  |  - v82 PoC (3.976,05 TL cihaz maliyeti)     |  |  - H1–H3 değerlendirmesi  |
|  - PrusaSlicer / STL CAD  |  +---------------------------------------------+  |  - Sınır: Fiziksel baskı, |
|  - ASan/UBSan + Gradle +  |  | Sayısal Model Metrikleri:                   |  |    136 JSON ve insan yok  |
|    2. Tur Kod Yamaları    |  |  - Tambur titreşimi: -16,6 dB / 0,443 s     |  |  - Gelecek: v64 PCB, test |
|                           |  |  - ERM hatası: %0,6 | 12/12 STL (154/154)    |  |    baskısı & MEB izni     |
|  [İki Tuşlu Kontrol Akışı]|  |  - Baskı: ~51,8 g PETG / 200mm (5V & 59/59) |  |  - APA 7 Seçme Kaynakça   |
+---------------------------+---------------------------------------------------+---------------------------+
         <-- 95 cm -->                      <-- 195 cm -->                               <-- 95 cm -->
```

---

## 3. Jüri Sunumu Taslağı (Maksimum 10 Dakika)

Rehber §3.5 kuralları:
- **Toplam Süre:** En fazla **10 dakika** (öneri: **7–8 dk sunum + 2–3 dk jüri soru-cevap payı**).
- **Slayt Kuralı:** Slayt başına **en fazla 8 satır** metin; **en fazla 2 yazı tipi** (`Calibri` başlık/gövde, `Consolas` kod/metrik); **ana mesaj her slaydın sol üst köşesinde**; yüksek kontrastlı arka plan/metin.
- **Danışman Kuralı:** Jüri soru-cevap ve değerlendirme sırasında **danışman kesinlikle müdahale etmemelidir**; yalnızca öğrenci ekip üyeleri yanıt verir.

### 10 Slaytlık Sunum Planı (Her Slayt ≤ 8 Satır)

1. **Slayt 1 — Başlık ve Problem** *(0:45)*
   - Ana Mesaj (Sol Üst): *Tek bileklikte elleri serbest bırakan okuma ve yönlendirme.*
   - Görme engelliler için basılı metin ve bağımsız hareket engelleri (WHO, 2019).
   - Ticari cihazların yüksek maliyeti vs. akıllı telefonun el meşguliyeti.
2. **Slayt 2 — REHBER Çözüm Yaklaşımı** *(0:45)*
   - Ana Mesaj: *İki tuş, döner kamera tamburu ve çok modlu geri bildirim.*
   - `READ` ve `STOP` fiziksel tuşları; kullanılmadığında gizlenen kamera.
   - Dokunsal navigasyon + sesli Türkçe metin okuma + ön hareket/nabız izleme.
3. **Slayt 3 — Çift Hatlı Sistem Mimarisi** *(1:00)*
   - Ana Mesaj: *Hem erişilebilir PoC (v82) hem ölçeklenebilir hedef (v63).*
   - Şekil: ESP32-CAM PoC ↔ STM32/ESP32-S3/nRF9151 hedef ürün blok şeması.
   - `RBR2` rota ve `RCF1` hücresel ayar ikili protokolleri (CRC-32 korumalı).
4. **Slayt 4 — CP-SAT Optimizasyon ve Bütçe Bulguları** *(1:00)*
   - Ana Mesaj: *12.247 TL KDV dahil hedef sistem (522 puan); 3.976,05 TL PoC.*
   - Grafik/Tablo: `v61` (55.337 TL) vs. `v63` (12.247 TL) vs. `v82` PoC (3.976,05 TL).
   - 2.985.984 güç geçiş sekansı ile kararlı besleme mimarisi.
5. **Slayt 5 — Mekanik Tasarım ve Dinamik Simülasyon** *(1:00)*
   - Ana Mesaj: *Algı eşiğinin 16,6 dB altında sessiz ve kompakt 3B kasa.*
   - 0,443 s tarama süresi; ERM %0,6 ton hatası (100/150/210 Hz).
   - PrusaSlicer 2.9.2: 10 ana parça, ~51,9 g PETG (~6 sa 26 dk; 200×200 tabla 51,8 g / 6 sa 22 dk); 12/12 STL, 154/154 CAD/özet.
6. **Slayt 6 — Yazılım Ekosistemi ve Test Matrisi** *(1:00)*
   - Ana Mesaj: *Üretim öncesi 208 C/C++, 47 Android ve 23 Python testi PASS.*
   - ASan/UBSan bellek güvenliği; 1.407 `.py` hatasız derleme; 126 BOM formülü (59/59 stok).
   - Android Gradle 23 + 24 birim testi PASS; her modülde 11 Lint uyarısı (`0` hata).
7. **Slayt 7 — İkinci Tur Hata Testi ve Kapatılan Yamalar** *(1:00)*
   - Ana Mesaj: *Yakalanan UART, ECC, USB, servis ve Android hatalarını yamayıp doğruladık.*
   - Kapatılan: STM32 UART öncelik 5 + `__DSB/__ISB`, Flash seçici `ECCC`, USB `teardownFault`.
   - Kapatılan: ESP32 512 B kuyruk sırası, Servis `UnicodeDecodeError`/Caddy `2MiB`, Android arka plan + `MAX_PEM`.
8. **Slayt 8 — Bilimsel Sınırlar ve Şeffaflık** *(0:45)*
   - Ana Mesaj: *Yazılım/CAD doğrulandı; fiziksel baskı, PCB ve insan deneyi yapılmadı.*
   - Açık kalan: `v64` PCB (`U2 VIO`, `U6 TMC2300`, 247 net) ve **136** eski kanıt JSON'u (`poc82` CAD bulguları giderildi).
   - `MAX30101`/`MAX30102` tıbbi oksimetre değildir (sentetik doğrulama: 1,97 bpm / %1,44).
9. **Slayt 9 — Etik, Güvenlik ve Gelecek Yol Haritası** *(0:45)*
   - Ana Mesaj: *Önce hedef derleme/PCB ve 3B baskı, sonra izinli saha testi.*
   - ARM/ESP32/NCS/KiCad araçlarıyla kanıt JSON yenilemesi + `poc82-fit-test.stl` baskısı.
   - Saha testi öncesi zorunlu adımlar: MEB izni, veli/katılımcı onamı, etik kurul.
10. **Slayt 10 — Sonuç** *(0:30)*
    - Ana Mesaj: *Yamalarla sağlamlaştırılmış, şeffaf ve ölçeklenebilir temel hazır.*
    - Maliyet, mekanik modelleme ve çok katmanlı doğrulama hipotezleri desteklendi.
    - Jüri sorularına geçmeden tek cümlelik özet kapanış.

---

## 4. Muhtemel Jüri Soruları ve Hazırlık Notları

1. *"Prototipi gerçek görme engelli kullanıcılarla denediniz mi?"*
   - **Dürüst Yanıt:** Hayır. Bu aşamada henüz fiziksel prototip basılmamış ve MEB araştırma izni / etik kurul onayı olmadan hiçbir insan katılımlı test yapılmamıştır. Tüm performans verileri ASan/UBSan, Python unittest, Gradle, OR-Tools CP-SAT, PrusaSlicer ve analitik titreşim/PPG modellerine aittir.
2. *"Neden tek bir kart yerine `v63`/`v64` hedefi ve `v82` PoC olarak iki hat geliştirdiniz?"*
   - **Yanıt:** Özel 4 katmanlı BGA/SiP (`nRF9151`, `TMC2300`) tekil prototip maliyeti 55.337 TL düzeyindedir; buna karşın bir lise/atölye bütçesiyle donanım ve yazılım kavramını doğrulamak için `v82` PoC hattı `5 V` mini step-up (`1200 mA` yedekli), `IRLML6401` USB/pil ayırma koruması ve `Adafruit 4524` + `10 cm DÜZ FFC` uzatma dahil 3.976,05 TL cihaz maliyetiyle hazırlanmıştır. İki hat ortak ikili protokolleri (`RBR2`, `RCF1`) paylaşır.
3. *"İkinci tur hata testinizde tespit edilen hatalara ne oldu?"*
   - **Yanıt:** Tespit edilen STM32 UART öncelik/bariyer yarışı, Flash seçici `ECCC` temizliği, USB teardown/recovery kilidi, ESP32 512 B seri kuyruk, OCR servis `503`/`2MiB`/`UnicodeDecodeError` sınırları ve Android `MAX_PEM`/EXIF/arka plan/Lint sorunları kod yamalarıyla giderildi ve host testleriyle yeniden doğrulandı. PoC `v82` tarafındaki mekanik/elektrik/montaj bulguları (`poc82-deck`, anahtar kolu L-yolu, FPC yarığı, `poc82-adasup.stl` taşıyıcı + 2 katlı FFC, `2. 470 µF` `BST_CAP`, kilitli `2 × 5` demet `15,4 mm`, `WCHG`/`WADS`/`WCAP`, `8,5 mm` vida deliği, `TP4056 R_PROG` ön-şarj sırası, `5 V` boost kumpas kapısı ve `200×200` etek sığması; `154/154` kontrol ve `59/59` canlı stok) CAD ve kılavuz düzeyinde giderilmiş; fiziksel baskı/ölçüm, donanım `v64` PCB eksikleri ve 136 eski kanıt JSON'u ise üretim öncesi açık kalem olarak belgelenmiştir.
