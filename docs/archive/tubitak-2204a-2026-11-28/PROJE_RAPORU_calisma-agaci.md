# REHBER: Görme Engelli Bireyler İçin Çok Modlu Giyilebilir Metin Okuma ve Navigasyon Bilekliği

**Proje Alanı (Ana Alan):** Teknolojik Tasarım  
**Tematik Alan:** Erişilebilir Yaşam Teknolojileri  
**Proje Ekibi (Başvuru Anonimleştirme Alanı):** `[Öğrenci Adı 1]`, `[Okul Adı]`, Danışman: `[Danışman Adı]`

---

## ÖZET

Görme engelli bireylerin bağımsız hareketliliği ve basılı metinlere erişimi, gündelik yaşamda en kritik engeller arasında yer almaktadır. Mevcut yardımcı teknolojiler yüksek maliyetleri, elleri meşgul eden tasarımları veya akıllı telefona bağımlı mimarileri nedeniyle yaygın erişilebilirlik sağlayamamaktadır. Bu projenin amacı, görme engelli bireyler için sesli metin okuma, dokunsal yönlendirme ve temel hareket-nabız izleme işlevlerini tek bir bileklikte birleştiren çok modlu, düşük maliyetli ve modüler bir giyilebilir sistem olan REHBER mimarisini tasarlamak, çok katmanlı hata testleriyle iyileştirmek ve yazılım-mekanik doğrulamasını gerçekleştirmektir. Yöntem olarak, kısıt programlama tabanlı bileşen optimizasyonu, dinamik titreşim ve dokunsal motor simülasyonu, bilgisayar destekli mekanik tasarım, çok katmanlı gömülü yazılım geliştirme, iki turlu hata giderme ve otomatik bellek güvenliği testleri uygulanmıştır. Sayısal bulgularda, CP-SAT optimizasyonu ile KDV dahil 12.247 TL bütçede 522 puanlık hedef mimari elde edilmiş, kamera tambur titreşimi algı eşiğinin 16,6 dB altında ve 0,443 s tarama süresinde kalmıştır. Kanıt prototipi v82 için KDV dahil 3.976,05 TL cihaz maliyeti ve 9 ana parça ile 51 g PETG baskı planı oluşturulmuş; 208 C/C++ gömülü test/eş ikilisi, 47 Android birim testi, 23 servis-rota Python testi ve 11 kapalı manifold STL geometrisi doğrulanmıştır. Sonuç olarak REHBER, ikinci tur hata düzeltmeleriyle güçlendirilmiş yazılım, protokol ve mekanik bir temel sunmakta; sonraki aşamada PCB tamamlama ve izinli fiziksel testler hedeflenmektedir.

**Anahtar Kelimeler:** Görme engelli erişilebilirliği, giyilebilir yardımcı teknoloji, dokunsal navigasyon, optik karakter tanıma, gömülü sistem doğrulaması

---

## ABSTRACT

Independent mobility and access to printed text remain among the most critical daily barriers for individuals with visual impairments. Existing assistive technologies fail to achieve widespread accessibility due to high costs, hand-occupying designs, or smartphone-dependent architectures. This project aims to design, refine through multilayer defect audits, and perform software and mechanical verification of REHBER, a multimodal, low-cost, modular wearable wristband integrating audible text reading, haptic navigation guidance, and basic motion and pulse monitoring for visually impaired users. As methodology, constraint-programming-based component optimization, dynamic vibration and haptic actuator simulation, computer-aided mechanical design, multilayer embedded software engineering, two-round defect remediation, and automated memory-safety testing were applied. Quantitative findings show that CP-SAT optimization yielded a 522-point target architecture within a 12,247 TRY VAT-inclusive budget, while camera-drum vibration remained 16.6 dB below the human perception threshold with a 0.443 s sweep duration. For the v82 proof-of-concept prototype, a 3,976.05 TRY VAT-inclusive device budget and a 9-primary-part, 51 g PETG print plan were established; 208 C/C++ embedded test and peer binaries, 47 Android unit tests, 23 Python service and route tests, and 11 watertight manifold STL geometries passed verification. Consequently, REHBER provides a software, protocol, and mechanical foundation hardened through second-round fixes, with PCB completion and approved physical testing targeted next.

**Keywords:** Visual impairment accessibility, wearable assistive technology, haptic navigation, optical character recognition, embedded system verification

> **Rehber Uyum Notu:** Abstract bölümü Özet'in birebir İngilizce karşılığıdır; ayrı bir araştırma metni değildir.

---

## PROJE AMACI

Bu projenin temel amacı; görme engelli bireylerin basılı metinleri sesli olarak dinleyebilmesi, çevrimdışı veya destekli rota takibini yalnızca iki dokunsal tuş ve ses-titreşim geri bildirimi ile yapabilmesi ve temel hareket/düşme ile ön-nabız verilerini izleyebilmesi için çok modlu, elleri serbest bırakan, düşük maliyetli bir giyilebilir bileklik mimarisi (**REHBER**) geliştirmek ve mühendislik doğrulamalarını gerçekleştirmektir.

---

## GİRİŞ

### 1. Problem Tanımı

Dünya Sağlık Örgütü verilerine göre küresel ölçekte yüz milyonlarca birey orta-ileri düzey görme bozukluğu veya körlük ile yaşamını sürdürmekte ve bu durum bağımsız hareketlilik ile yazılı bilgiye erişimde ciddi eşitsizlikler doğurmaktadır (WHO, 2019). Günlük yaşamda ilaç prospektüsü, fatura, kapı numarası, toplu taşıma tabelası gibi basılı içerikleri okumak ve tanıdık olmayan sokaklarda yön bulmak görme engelli bireyler için sürekli dış destek gerektirebilmektedir.

Mevcut çözümler üç temel kısıtla karşılaşmaktadır: (i) akıllı telefon uygulamaları kalabalık veya yağışlı ortamlarda en az bir eli sürekli meşgul etmekte ve dokunmatik ekran kullanımını zorlaştırmaktadır; (ii) gözlük tabanlı ticari okuma sistemleri yüksek birim maliyetleri nedeniyle dar gelirli kullanıcılar için erişilemez kalmaktadır; (iii) ultrasonik ya da tek işlevli elektronik seyahat yardımcıları metin okuma ve rota rehberliğini tek bir ergonomik gövdede birleştirememektedir (Dakopoulos & Bourbakis, 2010; Tapu vd., 2020).

### 2. Literatür Araştırması

Görme engelli bireyler için giyilebilir ve taşınabilir yardımcı teknolojiler üzerine yapılan derleme çalışmaları, elektronik seyahat yardımcılarının (ETA) kullanıcı tarafından benimsenmesinde ağırlık, el serbestliği, bilişsel yük ve duyusal kanal aşırı yüklenmesinin belirleyici olduğunu göstermektedir (Dakopoulos & Bourbakis, 2010; Bhowmick & Hazarika, 2017). Çok modlu geri bildirim tasarımlarında, işitsel kanalın ortam farkındalığını kapatmaması için kısa yönlendirme işaretlerinin dokunsal (haptik) uyaranlarla desteklenmesi gerektiği belirtilmektedir (Jones & Sarter, 2008; Tapu vd., 2020).

Optik karakter tanıma (OCR) tabanlı giyilebilir okuma çözümlerinde ise kamera yönlendirme açısının kararlılığı ile sesli çıkışın anlaşılırlığı ön plana çıkmaktadır. Dijital erişilebilirlik standartları, fiziksel ve yazılımsal arayüzlerde çoklu duyu kanallarının net ayrımını ve tek/iki tuşla hata toleranslı etkileşimi vurgulamaktadır (W3C, 2018; W3C, 2023). Sağlık ve nabız izleme tarafında fotopletismografi (PPG) yöntemleri bilekte kalp atım hızı tahmini için yaygın biçimde araştırılmakla birlikte (Allen, 2007), SpO₂ veya klinik oksimetre performansının uluslararası standartlar uyarınca kontrollü doğrulama gerektirdiği açıktır (ISO, 2017).

Ticari ürünlerin karşılaştırmalı değerlendirmesinde, 25 görme engelli katılımcıyla yapılan çapraz desenli bir çalışma iki akıllı gözlüğü (OrCam MyEye 2 Pro, Envision Glasses) ve iki telefon uygulamasını (Seeing AI, Lookout) 14 günlük yaşam görevinde sınamış; araçların doğruluğunun görev başarısıyla her zaman örtüşmediğini bildirmiştir (Seiple vd., 2025). Çok modlu büyük dil modeli tabanlı görsel yorumlama uygulamalarını iki hafta kullanan 20 görme engelli katılımcıda cevapların %22,2'si yanlış bulunmuş, buna karşın kullanıcı güveni yüksek kalmıştır (Gonzalez Penuela vd., 2026). Bu bulgular, ticari cihazların yüksek maliyeti (çalışmadaki OrCam için 4.250 $) yanında, güvenlik açısından kritik sayıların (ilaç dozu, son kullanma tarihi) doğrulanmadan seslendirilmesinin de önemli bir risk olduğunu göstermektedir. Adı geçen ürünlerin fiyat, dil, pil ve özellik karşılaştırması `docs/competition/RAKIP_ANALIZI.md` dosyasında verilmiştir.

### 3. Araştırmanın Gerekliliği

Literatürdeki çok sayıda akademik çalışma ve ticari ürün, ya yalnızca engel/navigasyon algılamasına odaklanmakta ya da yalnızca yüksek maliyetli akıllı gözlük kamerası üzerinden metin okumaktadır (Bhowmick & Hazarika, 2017; Tapu vd., 2020). Bu durum, görme engelli bireyin farklı gündelik ihtiyaçlar için birden çok cihaz taşımasına yol açmaktadır. Dolayısıyla tek bir bileklik formunda:

1. **Çift kontrollü basit etkileşim** (`READ` ve `STOP` fiziksel tuşları, dokunmatik karmaşıklık olmadan net basma hissi),
2. **Gizlilik ve ergonomi dostu mekanik kamera tamburu** (kullanılmadığında kameranın kapalı konuma park edilmesi, tarama sırasında titreşimin insan algı eşiği altında tutulması),
3. **Kendi kendine doğrulanan ikili protokoller ve bellek güvenliği** (rota, hücresel ayar ve seri kamera aktarımında CRC-32 bütünlüğü ve kesintisiz durdurma garantisi)

sunan açık, test edilebilir ve maliyet optimizasyonlu bir mühendislik mimarisine ihtiyaç vardır.

### 4. Araştırmanın Amacı

Bu araştırma kapsamında:
- Hedef seri/gelişmiş ürün (**v61–v64**) ve erişilebilir kanıt prototipi (**v74–v82 PoC**) olmak üzere iki aşamalı donanım-yazılım mimarisi oluşturmak,
- Kısıt programlama (CP-SAT) ve mekanik-haptik sayısal modeller ile tasarım parametrelerini eniyilemek,
- Gömülü yazılım, mobil eşlikçi uygulama, OCR web servisi ve 3B yazıcı kasa geometrisini çok katmanlı otomatik doğrulama ve hata testlerinden geçirerek yakalanan yazılımsal hataları gidermek

amaçlanmaktadır.

### 5. Hipotezler

- **H₁:** Kısıt programlama tabanlı bileşen seçimi (CP-SAT) kullanılarak hücresel iletişim, GNSS, sesli okuma, kamera ve dokunsal yönlendirme işlevlerini koruyan bir giyilebilir mimari KDV dahil 12.250 TL hedef maliyet sınırının altında tanımlanabilir.
- **H₂:** Mikro adımlı veya servo kontrollü kamera tamburu ve doğrusal/ERM haptik geri bildirim mekaniği, insan derisinin titreşim algı eşiğinin altında (≥ 10 dB güvenli marj ile) çalışacak biçimde modellenebilir.
- **H₃:** Üç katmanlı protokol doğrulaması (Android Java ↔ C++ gömülü bellek güvenli testleri ↔ Python servis testleri) ile manuel hata denetimi, fiziksel üretim öncesinde kritik zamanlama, bellek, kilitlenme ve arayüz hatalarının yakalanıp kapatılmasını sağlar.

### 6. Özgün Değer ve Çok Boyutlu Katkı

REHBER projesi Teknolojik Tasarım ana alanında şu özgün yönleri bir araya getirmektedir:
- **Geri Çekilebilir/Döner Kamera Tamburu:** Bilekte kamerayı yalnızca `READ` komutuyla aktif konuma getiren mekanik kapak/tambur yapısı sayesinde hem lens koruması hem de gizlilik sağlanmaktadır.
- **Mekatronik + Gömülü + Erişilebilirlik Bütünleşmesi:** OpenSCAD/PrusaSlicer 3B mekanik doğrulama, KiCad PCB kural denetimi, STM32U575/ESP32-S3/nRF9151 gömülü C/C++ kod tabanı, Android ikili aktarım katmanı ve WSGI/Tesseract/eSpeak/FFmpeg arka ucu tek bir test edilebilir mimaride birleştirilmiştir.
- **Maliyet ve Erişilebilirlik Ölçeği:** Tekil ileri prototip maliyeti (`v61`: 55.337 TL KDV dahil) ile öğrenci/okul atölyesinde üretilebilecek PoC `v82` mimarisi (3.976,05 TL cihaz maliyeti) aynı yazılım-protokol ekosisteminde ölçeklenmiştir.

---

## KULLANILAN YÖNTEM VE İŞLEMLER

### 1. Araştırma ve Mühendislik Tasarım Süreci

Araştırmada uygulamalı **Mühendislik Tasarım, Çok Katmanlı Doğrulama ve Yinelemeli Hata Giderme** yöntemi izlenmiştir. Tasarım aşamaları ve kullanılan araçlar Tablo 1'de özetlenmiştir.

**Tablo 1.** REHBER Mühendislik Tasarım Süreci ve Doğrulama Yöntemleri

| Aşama | Uygulanan İşlem | Kullanılan Araç / Yöntem | Çıktı / Ölçüt |
| :--- | :--- | :--- | :--- |
| **1. İhtiyaç Analizi ve Gereksinim** | Görme engelli kullanıcı gereksinimlerinin ikili ve ölçülebilir teknik kurallara dönüştürülmesi | Gereksinim matrisi (`hardware/current-requirements.json`), literatür taraması | El serbestliği, ≤2 fiziksel tuş, sessiz tambur, CRC-32 protokol |
| **2. Çok Amaçlı Bileşen Seçimi** | Maliyet-puan ödünleşimi ve GPIO pin bütçesi optimizasyonu | OR-Tools CP-SAT kısıt programlama çözücüsü (`v63`), `LoadArbiter` güç sekans analizi | 12.247 TL KDV dahil optimal yapı, 522 puan, 2.985.984 güç sekansı |
| **3. Mekanik ve Dinamik Modelleme** | Kasa STL geometrisi, dilimleme, tambur titreşim ve ERM ton tepkisi analizi | OpenSCAD, PrusaSlicer 2.9.2 (`v82`), analitik mekanik titreşim modeli (`v61`) | 12 kapalı manifold STL, 154/154 kasa/özet kontrolü, −16,6 dB marj |
| **4. Çok Katmanlı Yazılım Geliştirme** | STM32U575, ESP32-S3, nRF9151 gömülü yazılımları, Android uygulaması ve OCR web servisi | C11/C++17, Java (Android Gradle), Python (WSGI/Caddy/Tesseract/eSpeak/FFmpeg/Helix) | Modüler protokoller (`RBR2`, `RCF1`, kamera/seri çerçeveler) |
| **5. Otomatik Test ve Hata Giderme** | Sanitizer testleri, diller arası uyumluluk, Android Lint, iki turlu kod denetimi ve yama doğrulama | ASan/UBSan (`g++`/`gcc`), Gradle test/lint, `unittest`, STL/XLSX XML tarayıcı, statik kod okuma | Sayısal test sonuçları, kapatılan hata yamaları ve açık kalan donanım kalemleri |

### 2. Değişkenler

- **Bağımsız Değişkenler:** Seçilen donanım mimarisi profili (`v61` ileri seri hedefi, `v63` CP-SAT optimal mimarisi, `v82` PoC kanıt prototipi), kamera tambur tarama süresi ve tahrik türü (`TMC2300` mikro adım vs. `SG90` servo), protokol yük/kesme/hata enjeksiyon senaryoları.
- **Bağımlı Değişkenler:** Toplam BOM maliyeti (TL/USD), ağırlık ve baskı süresi (g, dk), titreşim algı marjı (dB), ERM ton hatası (%), otomatik birim/entegrasyon test geçerlik oranları, Lint uyarı sayısı ve statik/dinamik hata bulgularının çözüm oranı.
- **Kontrol Değişkenleri:** Hedef kamera çözünürlüğü sınıfları (UXGA/QXGA sınırları), CRC-32 polinomu ve ikili çerçeve formatları (`RBR2`, `RCF1`), ASan/UBSan derleyici bayrakları (`-Wall -Wextra -Werror`) ve Android hedeflenen SDK sürüm ayarları.

### 3. Sistem Mimarisi

REHBER genel sistem akışı, kullanıcıdan başlayarak sensör-denetleyici katmanlarını ve harici OCR servisini birbirine bağlar. Sistem mimarisinin blok şeması Şekil 1'de sunulmuştur.

```text
+-----------------------------------------------------------------------+
|                    KULLANICI ETKİLEŞİM KATMANI                        |
|   [READ Tuşu]   [STOP Tuşu]   [Titreşim / ERM]   [Hoparlör 1W/8Ω]      |
+--------+--------------+--------------+------------------+-------------+
         |              |              ^                  ^
         v              v              |                  | (PWM/I2S+Amfi)
+-----------------------------------------------------------------------+
|                    GÖMÜLÜ DENETLEYİCİ KATMANI                          |
|  PoC (v82): ESP32-CAM + ADS1115 (16-bit ADC) + TPS7333 (3,3V LDO)      |
|  Hedef (v63): ESP32-S3FH4R2 + (Opsiyonel STM32U575 Alt Sistem)         |
|  Eyleyici: SG90 Servo / TMC2300 Tambur  |  Sensörler: MPU6050/MAX30102 |
|  Konum: GY-NEO6MV2 GNSS / nRF9151 LTE-M+GNSS SiP                      |
+--------+-----------------------------------+--------------------------+
         | (HTTPS JPEG / Wi-Fi veya LTE-M)   ^ (USB CDC / BLE RBR2-RCF1)
         v                                   |
+--------------------------+     +--------------------------------------+
|  OCR & TTS WEB SERVİSİ   |     |       ANDROID EŞLİKÇİ UYGULAMA       |
|  Caddy (2MiB/60s)-> WSGI |     |  Rota (RBR2) ve Hücresel Ayar (RCF1) |
|  Tesseract OCR + eSpeak  |     |  USB CDC & BLE Aktarım Arayüzü       |
|  FFmpeg (1T)-> MP3/Helix |     |  (apps/android/app & u575-priv)  |
+--------------------------+     +--------------------------------------+
```

**Şekil 1.** REHBER donanım, gömülü yazılım, Android eşlikçi uygulama ve OCR/TTS servis mimarisi blok diyagramı.

### 4. Donanım Profilleri ve Maliyet Modelleri

Projede geliştirilen iki ana maliyet/donanım hattı karşılaştırmalı olarak ele alınmıştır:
1. **Kanıt Prototipi (PoC v74–v82):** Öğrenci ve okul atölyesi koşullarında temin edilebilir modüllerle kurulan mimari; `ESP32-CAM (Micro-USB MB)` + `OV2640` (`Adafruit 4524` + `poc82-adasup.stl` taşıyıcılı `10 cm A-Tipi FFC` uzatmalı), `SG90` mikro servo (+ `5 V` mini step-up yükseltici, kumpas kapılı; `1200 mA` yedek masa/büyük kasa için), `PAM8403` amfi + 14×20 mm hoparlör, şaftsız titreşim motoru + `BC337-40`, `MAX30102`, `MPU6050`, `GY-NEO6MV2` GPS, `ADS1115` 16-bit ADC, `TPS7333` 500 mA LDO (`IRLML6401` USB ayırma MOSFET'li) ve `400 mAh Li-Po` pilden oluşur. `poc82` kasası `OpenSCAD` ve `PrusaSlicer 2.9.2` ile 10 ana parça + test plakası halinde dilimlenmiştir.
2. **Hedef Ürün Mimarisi (v61–v64):** Küçültülmüş giyilebilir saat/bileklik gövdesi için `v63` CP-SAT modeli (`ESP32-S3FH4R2` 4 MB Flash / 2 MB PSRAM, `nRF9151` LTE-M/NB-IoT + GNSS + `ST4SIM-200M` eSIM, `TMC2300` StealthChop sürücü, `MAX30101`, `LIS2DW12`, `TMAG5273`, `MAX98357A`, `BQ25628`, `270 mAh` Li-Po) ile telefon bağımsız hedef yapı tanımlanmış, ayrıca `STM32U575` yardımcı/güç güvenlik alt sistemiyle seri kamera/USB/flash günlükleme doğrulaması geliştirilmiştir.

### 5. İş Paketleri ve Zamanlama

Projenin `v38` sürümünden `v82` sürümüne ve iki turlu hata giderme aşamasına kadar yürütülen 6 iş paketi Tablo 2'de gösterilmektedir.

**Tablo 2.** REHBER Projesi İş Paketleri ve İş-Zaman Çizelgesi

| İş Paketi (İP) | Faaliyet Kapsamı | Dönem 1 (Ön Araştırma) | Dönem 2 (Optimizasyon ve CAD) | Dönem 3 (Gömülü ve Mobil) | Dönem 4 (Doğrulama, Yama ve Rapor) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **İP 1** | Problem tanımı, literatür taraması ve erişilebilirlik gereksinimleri | **X** | | | |
| **İP 2** | CP-SAT bileşen optimizasyonu (`v63`), güç/titreşim simülasyonu (`v61`) | | **X** | | |
| **İP 3** | Mekanik CAD (`poc74`–`poc82`), STL kontrolü ve PrusaSlicer dilimleme | | **X** | **X** | |
| **İP 4** | STM32U575, ESP32-S3, nRF9151 gömülü yazılım, Android & OCR servisi | | | **X** | |
| **İP 5** | ASan/UBSan C/C++, Python, Gradle Lint, 2. tur hata denetimi ve hata yamaları | | | **X** | **X** |
| **İP 6** | Son regresyon testleri ve 2204-A bilimsel raporlama | | | | **X** |

### 6. Etik, Güvenlik ve Yasal İzin Çerçevesi

- **İnsan Katılımı Olmaması:** Projenin mevcut aşamasında hiçbir görme engelli birey veya diğer insan denekler üzerinde fiziksel prototip ya da klinik test uygulanmamıştır.
- **Gelecek Saha Çalışması İzinleri:** İleride kullanıcı değerlendirmesi yapılması hâlinde Millî Eğitim Bakanlığı (`arastirmaizinleri.meb.gov.tr`) üzerinden resmi araştırma izni, 18 yaş altı katılımcılar için veli onamı, katılımcılar için yazılı bilgilendirilmiş gönüllü onam formu (erişilebilir sesli/büyük puntolu biçimde) ve ilgili etik kurul onayı alınmadan hiçbir veri toplanmayacaktır.
- **Tıbbi Cihaz Sorumluluk Sınırı:** Sistemdeki `MAX30101`/`MAX30102` PPG sensörü yalnızca teknik mühendislik ve hareket/nabız izleme deneyi kapsamındadır; tıbbi tanı veya klinik nabız oksimetresi (`ISO 80601-2-61:2017`) yerine geçmez ve klinik SpO₂ kalibrasyonu yapılmamıştır (ISO, 2017).
- **Li-Po Pil ve Lehim Güvenliği:** PoC montaj planında 400 mAh Li-Po pil için `TP4056` şarj akımı direnci ilk pilli USB testinden **önce** `10 kΩ` (`≈125 mA ≈ 0,3 C` güvenli varsayılan; pil veri sayfası `≥ 0,7 C` izin veriyorsa `4,7 kΩ`) ile düşürülüp akımı ölçülmek üzere sıralanmış, kısa devre ve kutup testi zorunlu adım olarak tanımlanmıştır.

---

## BULGULAR VE DEĞERLENDİRME

### 1. Optimizasyon, Maliyet ve Fiziksel Model Bulguları

Ön araştırma ve simülasyon katmanlarında elde edilen tasarım, bütçe ve mekanik performans sonuçları Tablo 3'te sunulmuştur.

**Tablo 3.** REHBER Tasarım Profillerinin Sayısal Maliyet ve Simülasyon Özeti

| Tasarım Hattı / Model | Temel Ölçüt / Bileşen | Sayısal Bulgu | Kanıt Türü / Kapsam |
| :--- | :--- | :--- | :--- |
| **v61 Tekil Ürün Bütçesi** | Tam özellikli özel PCB + gövde (tek adet) | 923,39 $ KDV hariç (46.114 TL) / 55.337 TL KDV dahil (seri üretim hedefi: 83,25 $) | Kalem bazlı maliyet modeli (fiziksel sipariş yok) |
| **v63 CP-SAT Optimal** | Bütçe kısıtlı hedef donanım (`ESP32-S3FH4R2` + `nRF9151`) | 12.247 TL KDV dahil (3 TL bütçe payı), 522 puan; `GPIO43` boşta (37 pin atanmış) | OR-Tools CP-SAT matematiksel optimizasyon |
| **v61 Tambur Titreşimi** | 0,08 mN·m sürtünmeli tarama | Algı eşiğinin **−16,6 dB** altında, tarama süresi **0,443 s** | Analitik dinamik model (fiziksel ölçüm yok) |
| **v61 ERM ve PPG Modeli** | 307-105 ERM kalibrasyonu & MAX30101 sentetik testi | ERM **%0,6** ton hatası (100/150/210 Hz); sentetik PPG **1,97 bpm** / **%1,44 SpO₂** | Sayısal simülasyon / sentetik sinyal (klinik değil) |
| **v63 Güç Sekans Analizi** | `LoadArbiter` güç geçiş analizi | **2.985.984** olası geçiş sekansı doğrulandı | Durum uzayı doğrulama |
| **v82 PoC BOM Maliyeti** | `REHBER-PoC-malzeme-listesi.xlsx` / `.pdf` (126 formül hücresi, 59/59 canlı stok) | Elektronik 3.299,42 TL + Küçük Parça 326,63 TL + Kargo 350,00 TL = **3.976,05 TL cihaz** (Alet + Sarf dahil **7.439,53 TL**, fark **−976,05 TL**) | 23 Kasım 2026 canlı stok/fiyat taraması (59/59 stokta), `5 V` mini step-up (kumpas kapılı) + `Adafruit 4524` uzatma + `v82 rev3+rev5` elektriksel güvenlik yalıtımı ve XLSX/PDF doğrulaması |
| **v82 PoC Mekanik Baskı** | 10 ana parça + `poc82-fit-test` + `poc82-build-plate` | **51,8 g** PETG tek tabla (`53,9 g` STL hacmi; `200 × 200` tek tablada `158,1 × 153,0 mm`, etek dahil `6 sa 22 dk`), **154/154** kasa/özet kontrolü, **12/12** kapalı manifold STL | OpenSCAD + PrusaSlicer 2.9.2 (`REHBER-PETG-0.4mm.ini`, 0 uyarı) + kiralite kontrolü |

### 2. Çok Katmanlı Otomatik Doğrulama ve Hata Giderme Bulguları

İlk denetimin ardından gerçekleştirilen kod düzeltmeleri sonrası çalıştırılan otomatik doğrulama matrisi Tablo 4'te verilmiştir.

**Tablo 4.** Güncel Otomatik Doğrulama ve Regresyon Matrisi Sonuçları

| Test / Denetim Katmanı | Kapsam | Geçen | Hata / Kırık | Engellenen / Ortam Dışı | Notlar |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **C/C++ Host Testleri (ASan/UBSan)** | `tests/` altındaki 223 dosya (217 `.cpp`, 6 `.c`); yamalanan 19 kritik birim/regresyon testi son değişiklikten sonra yeniden koşuldu | **208** (206 birim + 2 eş ikili) | **0** | **6** helper/probe + **6** eksik `/tmp/rehber-ncs-sdk` + **3** önceki tam süit koşumunda tarif yarım kalan test | `-Wall -Wextra -Werror` altında sıfır uyarı; `nrf_board_controller_test.cpp` range-loop uyarısı giderildi |
| **Python Sözdizimi (`py_compile`)** | Tüm `.py` dosyaları | **1.407** | **0** | 0 | Tam sözdizimi sağlamlığı |
| **Python Servis ve Rota Testleri** | `route_upload_test` (8), `prepare_ocr_ca_test` (4), `service_test` (11) | **23** | **0** | 0 | `UnicodeDecodeError` → `503 engine` testi eklendi |
| **Python Yerleşim Kural Testleri** | `tests/placement/*.py` | **12** | **0** | **1** (`fine_pitch_rules.py`) | `pcbnew` modülü `/tmp` temizliği sonrası eksik |
| **Android Gradle Build, Test ve Lint** | `apps/android/{app,u575-private}` (dondurulmuş `android*/` hariç) | **47** birim test (23 + 24) | **0** | 0 | Lint: her iki modülde **11 uyarı** (`9 × SetTextI18n` + `2 × GradleDependency`, `0` hata) |
| **3B Mekanik STL & Dilimleme** | `mechanical/v82-poc-dilimlenmis/stl/*.stl` | **12** STL + **11+1** G-code | **0** | 0 | `poc82-deck.stl` kiralitesi (`0,0 mm` hata), `poc82-adasup.stl` taşıyıcısı ve `200×200` etek sığması (`X:14,77–185,23`) doğrulandı |
| **BOM XLSX Formül ve PDF Bütünlüğü** | `REHBER-PoC-malzeme-listesi.xlsx` / `.pdf` | **126** formül / **59/59** URI | **0** | 0 | 23 Kasım 2026 canlı stok doğrulaması (0 formül hatası, 16 sayfa PDF) |
| **Kanıt JSON SHA-256 Takibi** | Değişen 117 kaynak dosyanın etkilediği `hardware/` ve `release/` raporları | — | **136** güncelliğini yitirmiş JSON | ARM/ESP32/NCS SDK araçları eksik | **89 STM32** + **47 STM32-dışı** kanıt dosyası yeniden üretilmeyi bekliyor |

### 3. İkinci Tur Hata Giderme Sonuçları ve Açık Kalan Donanım Maddeleri

İkinci tur hata denetiminde tespit edilen yazılım hatalarının büyük bölümü düzeltilerek regresyon testleriyle doğrulanmış, donanım/CAD gerektiren kalemler ise açık kalmıştır. Tüm bulguların kapanma durumu Tablo 5'te ve kategori dağılımı Şekil 2'de gösterilmektedir.

**Tablo 5.** Tespit Edilen Hataların Düzeltme ve Açık Kalma Durumu

| Konum / Alt Sistem | Tespit Edilen Sorun | Uygulanan Çözüm / Güncel Durum |
| :--- | :--- | :--- |
| **STM32 `serial_uart_hardware.cpp` (5 klasör)** | `USART1` vs `OTG_FS` aynı NVIC önceliği `(6,0)`, `ICR` eksikliği, RMW `CR1 \|= TXEIE` yarışı ve Cortex-M33 bariyer eksikliği | **Giderildi ve Doğrulandı:** Öncelik **5**'e çekildi, hata bayrakları temizlendi, kritik bölgede `DisableIRQ` + `__DSB(); __ISB();` eklendi; 4 UART testi PASS |
| **STM32 `flash_hardware.cpp` (25 klasör)** | Depolama dışı tek-bit `ECCC` hatasının kalıcı `IoError` kilitlemesi ve `clearEcc()`'in iki bayrağı birden silmesi | **Giderildi ve Doğrulandı:** `Rehber_FlashEccCorrectedElsewhere()` sayacı ile yalnız `FLASH_FLAG_ECCC` seçici temizleniyor; 2 Flash testi (37+47 senaryo) PASS |
| **STM32 `usb_hardware.cpp` (24 klasör)** | Kablo sökülünce USB hatasının hiç temizlenmemesi; ardından düzeltme sırasında `detach()` donanım arızasının silinmesi | **Giderildi ve Doğrulandı:** `teardownFault` bayrağı eklendi; `attach`/suspend hataları kablo sökülünce temizlenirken `detach()`/`clockOff()` donanım hatası korunuyor; `u575_usb_hardware_test` PASS |
| **ESP32 V10/V11 `.ino` (8 taslak)** | `availableForWrite()` yetersizse durum satırlarının düşmesi, `message()` içi kuyruk boşaltma sırası ve `RehberV11.ino` eksikleri | **Giderildi (Host Taklidi):** Tüm 8 taslakta 512 B ring kuyruk, `drainSerial()`-önce sırası ve tam satır atma uygulandı; `CompactIO/CompactTarget == Idle` korunuyor; gerçek ESP32 çekirdek derlemesi yapılmadı |
| **OCR Web Servisi (`service/`)** | `ffmpeg` iş parçacığı patlaması, parametreli `Content-Type` reddi, erken `slot` kilidi, Caddy `2MB`/`30s`, `UnicodeDecodeError` | **Giderildi ve Doğrulandı:** Tek thread `ffmpeg`, RFC 9110 medya tipi ayrıştırma, gövde okuması sonrası kilit, Caddy `2MiB` + `60s`, `UnicodeDecodeError → 503 engine`; `service_test.py` 11/11 PASS |
| **Android `apps/android/`** | `MAX_PEM` 4096/3584 farkı, `ActivityNotFoundException`, EXIF `null` akış NPE, UI thread dosya çözme, yedekleme/Lint (`24→11`), BLE `staleBondHint` | **Giderildi ve Doğrulandı:** `MAX_PEM = 3584`, `try/catch`, `if (in != null)`, `onDestroy()` bitmap/dosya temizliği, arka plan `ExecutorService`, `data_extraction_rules.xml`, her iki modülde 11 Lint uyarısı (`0` hata), 23 + 24 birim testi PASS *(BLE kasıtlı senkron `disconnect()+close()` bırakıldı)* |
| **Hardware `v64` PCB (`build_v64_host.py`)** | `U2` pin 29 `VIO` boşta, `U6` (`TMC2300`) `0` pad bağlı, push-pull `CAM_XCLK`/`CAM_PWDN` 3.0 V vs 2.8 V marjı, 247 bağlı olmayan net | **Açık (Donanım / `pcbnew` Yok):** *Not:* `R109`/`R110` I²C açık-drenaj pull-up'larının `CAM_2V8`'e gitmesi hata değildir (bilinçli korundu); ancak diğer şematik/net eksikleri PCB üretimi öncesi tamamlanmalıdır |
| **PoC v82 Mekanik / Elektrik / Tabla (rev2–rev5)** | GPS rafı, anahtar kolu, drum FPC, `5 V` step-up & 2. `470 µF`, USB ters akım/`R13`/`Pil_SW`/`GPIO12`; sol arka vida deliği (`8,5 mm`), `Adafruit 4524` taşıyıcı eksiği, 2 katlı FFC, `2 × 5` demet boyu/pin dizilimi, `TP4056`/`ADS1115` kablo kanalları, `TP4056 R_PROG` sırası ve denetleyici çıkış kodu | **CAD/Kılavuz Düzeyinde Giderildi (Fiziksel Baskı Bekler):** `poc82-deck` (`0,0 mm`), L-süpürmesi, `±0,40 mm` yarık, `poc82-adasup.stl` taşıyıcı ayak + 2 katlı (`≤3,0 mm`) FFC, `GPSM` önünde 2. `470 µF` (`BST_CAP`), kilitli `2 × 5` demet (`15,4 mm` zarf, Pin 1–10 sırası), `WCHG`/`WADS`/`WCAP`, `8,5 mm` kılavuz delik ve kumpas kapısı (`≤10,5×11,8×6,2 mm`), `TP4056 R_PROG` (`10 kΩ` / `4,7 kΩ`) ilk pilli test önüne çekildi, `sys.exit` sıfırdan farklı hata kodu eklendi (**154/154**, **12/12** STL, `51,8 g / 6 sa 22 dk`, `59/59` stok) |
| **Hedef Derleyici Kanıt SHA (`136` JSON)** | Değişen 117 dosya sonrası `89` STM32 + `47` STM32-dışı kanıt JSON SHA-256 uyuşmazlığı | **Açık (Araç Zinciri Yok):** `arm-none-eabi`, ESP32, NCS SDK ve `pcbnew` kurularak ikili kanıt JSON'larının yeniden üretilmesi gerekir |

```text
2. Tur Hata Denetimi ve Düzeltme Durumu (Toplam 8 Ana Kategori)
------------------------------------------------------------------
Tamamlandı / Doğrulandı (Host/Sim)  [################]  6 kategori (STM32 UART/Flash/USB, Servis, Android, C++ Uyarı)
Kısmen Doğrulandı (Taklit Ortam)    [####            ]  1 kategori (ESP32 512B Kuyruk - ESP32 Çekirdek Derleyicisi Yok)
Açık (Fiziksel / PCB / Araç Bekler) [####            ]  2 alt kalem (v64 PCB 247 net, 136 Kanıt JSON SHA)
```

**Şekil 2.** İkinci tur hata denetimi bulgularının düzeltme sonrası doğrulama ve açık kalma durumu.

### 4. Doğrulananlar ve Henüz Yapılmamış Fiziksel Testlerin Ayrımı

Bilimsel dürüstlük ve tekrarlanabilirlik ilkesi gereği, projenin hâlihazırda kanıtlanmış sınırları ile fiziksel prototip sonrası gerçekleştirilecek doğrulamalar Tablo 6'da açık biçimde ayrılmıştır.

**Tablo 6.** Doğrulanan Yazılım/Model Katmanları ile Yapılmamış Fiziksel Doğrulamaların Karşılaştırması

| Doğrulama Alanı | Mevcut Durum (Doğrulandı) | Eksik Aşama (Fiziksel Donanım / Araç Gerektirir) |
| :--- | :--- | :--- |
| **Mekanik Gövde (v82)** | 12/12 STL kapalı manifold (`poc82-deck` kiralitesi, `poc82-adasup.stl`, `4/4` `8,5 mm` vida deliği ve `±0,75 mm` dikey mil yuvası), **154/154** CAD/özet kuralı, PrusaSlicer 2.9.2 (`51,8 g` tek tabla, `200×200` etek sığması dahil) | Gerçek PETG baskısı, `5 V` step-up kumpas ölçümü, kapalı kapakta `±45°` FFC ve yük altında besleme/şarj testi |
| **Gömülü Yazılım ve Protokol** | Yamalanmış STM32 UART/Flash/USB ve ESP32 kuyruk kodları host ASan/UBSan testlerinde PASS; Java/C++ `RBR2`/`RCF1` ve Helix MP3 PASS | ARM `arm-none-eabi`, ESP32 Arduino çekirdeği ve NCS SDK araçlarıyla yeniden derleme; 136 kanıt JSON'unun güncellenmesi; donanım üzerinde kesme/güç/pil ömrü testi |
| **Kamera, Ses ve Haptik** | `CameraSccb`, `Ov3660Config`, DMA ayrıştırıcı, v61 tambur (−16,6 dB) ve ERM (%0,6 hata) modelleri | Gerçek ışık altında OCR doğruluğu, ortam gürültüsünde dBA ses şiddeti, fiziksel ivmeölçer titreşim ölçümü |
| **Nabız / PPG Sensörü** | I²C sürücü soyutlamaları ve sentetik 1,97 bpm / %1,44 SpO₂ algoritma doğrulaması | Bilekte hareket altında gerçek nabız kararlılığı (klinik SpO₂ tıbbi doğrulaması kapsam dışıdır) |
| **Kullanıcı Deneyimi** | İki tuş mantığı, Türkçe arayüz (`9` bilinçli metin uyarılı) ve sesli geri bildirim akışları | MEB izni, etik kurul onayı ve gönüllü onamı sonrası görme engelli bireylerle gerçek saha kullanılabilirlik testi |

---

## SONUÇ VE TARTIŞMA

Araştırma sürecinde kurulan üç hipotez elde edilen bulgular doğrultusunda değerlendirilmiştir:
1. **H₁ (Maliyet ve Pin Bütçesi Optimizasyonu) Doğrulandı (Model Düzeyinde):** CP-SAT modeli KDV dahil 12.247 TL ile 12.250 TL sınırının altında kalarak 522 puanlık hedef mimariyi (`v63`) ve 37/38 GPIO yerleşimini çözmüş; eşzamanlı olarak PoC `v82` hattı `5 V` servo regülatörü (`1200 mA` yedekli) ve `IRLML6401` güç ayırma koruması dahil KDV dahil 3.976,05 TL cihaz maliyetine oturtulmuştur. Ticari gözlük çözümlerinin yüksek maliyet engeline kıyasla (Tapu vd., 2020) bileklik mimarisi çok daha erişilebilir bir maliyet bandı sunmaktadır.
2. **H₂ (Sessiz Tambur ve Haptik Arayüz) Doğrulandı (Sayısal Simülasyon Düzeyinde):** Analitik titreşim modeli 0,443 s süpürme hızında −16,6 dB marj ile algı eşiğinin altında kalarak kullanıcıyı rahatsız etmeyen gizli/sessiz kamera konumlandırmasının fiziksel olabilirliğini desteklemiş, çok modlu haptik-işitsel yönlendirme literatür ilkeleriyle uyumlu bulunmuştur (Jones & Sarter, 2008).
3. **H₃ (Çok Katmanlı Protokol Doğrulaması ve Yinelemeli Hata Giderme) Güçlü Biçimde Doğrulandı:** İkinci tur denetimde yakalanan STM32 UART bariyer/RMW yarışı, Flash seçici `ECCC` temizliği, USB teardown hata koruması, ESP32 kuyruk sırası, OCR servis `UnicodeDecodeError` / `Caddyfile` limitleri ve Android `MAX_PEM`/arka plan EXIF kenar durumları yamalanıp test senaryolarına bağlanmıştır.

**Sınırlılıklar:** Çalışmanın temel sınırlılıkları şunlardır: (i) yerel araç zincirleri (`arm-none-eabi`, ESP32 derleyicisi, `/tmp/rehber-ncs-sdk`, `pcbnew`) bulunmadığı için son kod düzenlemelerinden sonra gerçek mikrodenetleyici ikilileri ve **136** etkilenmiş kanıt JSON dosyası henüz yeniden üretilememiştir; (ii) `v64` PCB şematik/net tamamlama beklemektedir (`poc82` CAD/STL/tabla düzeltmeleri tamamlanmış olsa da gerçek baskı/ölçüm yapılmamıştır); (iii) fiziksel prototip basımı ve insan katılımlı testler yapılmamıştır.

---

## ÖNERİLER

Gelecek geliştirme fazları için somut öncelikler Tablo 7'de sırasıyla planlanmıştır.

**Tablo 7.** Fiziksel Üretim ve Saha Doğrulaması İçin Öncelikli Eylem Planı

| Öncelik | Aksiyon | Hedef Bileşen / Doküman | Beklenen Kazanım |
| :--- | :--- | :--- | :--- |
| **1** | `arm-none-eabi`, ESP32, NCS SDK ve `pcbnew` ortamını kurup tüm `check_v11_*` / `check_u575_*` doğrulamalarıyla **136** kanıt JSON'unu yenilemek | `scripts/`, `release/firmware/` | Yamalı kaynak kod ile ELF/BIN/HEX kanıt izlenebilirliğinin yeniden sağlanması |
| **2** | Düzeltilmiş STL'lerle deneme tablası (`poc82-fit-test.stl`) ve tek tabla baskısını almak, SG90'ı `5 V` mini step-up üzerinden yükte ölçmek | `mechanical/v82-poc-dilimlenmis/` | Kumpasla mekanik oturma, anahtar L-geçişi, FPC hareket payı ve 5 V tork teyidi |
| **3** | `build_v64_host.py` içindeki `U2` pin 29 `VIO`, `U6` TMC2300, push-pull seviye marjı ve 247 neti tamamlamak | `scripts/hardware/build_v64_host.py` | Fab-hazır KiCad v64 PCB çıktısı (`pcbnew` DRC = 0) |
| **4** | `RehberV11*` taslaklarındaki `K` yanıtını `RC_CA_MAX=3584` ile hizalamak (`MAX=4366` paket toplamı sınırını netleştirmek) | `firmware/esp32/RehberV11*/` | Cihaz ve Android dokümantasyonu arasında tam tutarlılık |
| **5** | MEB (`arastirmaizinleri.meb.gov.tr`), veli/katılımcı onamı ve etik kurul izni ile pilot değerlendirme yapmak | İzin ve Etik Dosyası | Görme engelli kullanıcılarla ergonomik, sesli ve haptik kullanılabilirlik ölçümü |

---

## KAYNAKLAR

Allen, J. (2007). Photoplethysmography and its application in clinical physiological measurement. *Physiological Measurement*, 28(3), R1–R39. https://doi.org/10.1088/0967-3334/28/3/R01

Bhowmick, A., & Hazarika, S. M. (2017). An insight into assistive technology for the visually impaired and blind people: State-of-the-art and future trends. *Journal on Multimodal User Interfaces*, 11(2), 149–172. https://doi.org/10.1007/s12193-016-0235-6

Dakopoulos, D., & Bourbakis, N. G. (2010). Wearable obstacle avoidance electronic travel aids for blind: A survey. *IEEE Transactions on Systems, Man, and Cybernetics, Part C (Applications and Reviews)*, 40(1), 25–35. https://doi.org/10.1109/TSMCC.2009.2021255

Gonzalez Penuela, R. E., vd. (2026). How multimodal large language models support access to visual information: A diary study with blind and low vision people. *Proceedings of the 2026 CHI Conference on Human Factors in Computing Systems*. https://arxiv.org/abs/2602.13469

International Organization for Standardization. (2017). *Medical electrical equipment — Part 2-61: Particular requirements for basic safety and essential performance of pulse oximeter equipment* (ISO Standard No. 80601-2-61:2017).

Jones, L. A., & Sarter, N. B. (2008). Tactile displays: Guidance for their design and application. *Human Factors*, 50(1), 90–111. https://doi.org/10.1518/001872008X250638

Seiple, W., vd. (2025). Performance on activities of daily living and user experience when using artificial intelligence by individuals with vision impairment. *Translational Vision Science & Technology*, 14(1), 3. https://doi.org/10.1167/tvst.14.1.3

Tapu, R., Mocanu, B., & Zaharia, T. (2020). Wearable assistive devices for visually impaired: A state of the art survey. *Pattern Recognition Letters*, 137, 37–52. https://doi.org/10.1016/j.patrec.2018.10.031

World Health Organization. (2019). *World report on vision*. ISBN 978-92-4-151657-0.

World Wide Web Consortium. (2018). *Web Content Accessibility Guidelines (WCAG) 2.1*. https://www.w3.org/TR/WCAG21/

World Wide Web Consortium. (2023). *Web Content Accessibility Guidelines (WCAG) 2.2*. https://www.w3.org/TR/WCAG22/

---

## EKLER

> **YBS Sayfa Sınırı ve Ek Belgeler Notu:** TÜBİTAK 2204-A raporu PDF olarak **en fazla 20 sayfa** ile sınırlandırılmıştır. Raporun 20 sayfayı aşmasını önlemek için uzun kaynak kodlar, tam pin listeleri ve detaylı BOM çizelgeleri YBS sistemindeki `EK BELGELER` bölümüne ayrı dosyalar olarak yüklenmelidir.

- **Ek 1.** [PoC v74–v82 Malzeme Listesi ve Devre Bağlantı Özeti](../../hardware/v10/research/v74-poc-malzeme/README.md) (`REHBER-PoC-malzeme-listesi.xlsx` / `.pdf`, 126 formül hücresi, 59/59 stoklu bağlantı, 16 sayfa PDF, 3.976,05 TL cihaz / 7.439,53 TL her şey dahil).
- **Ek 2.** [3B Baskı ve PrusaSlicer 2.9.2 Dilimleme Raporu](../../mechanical/v82-poc-dilimlenmis/README.md) (12 adet kapalı manifold STL geometri ve baskı parametreleri).
- **Ek 3.** [CP-SAT Sistem Optimizasyonu ve ESP32-S3 Pin Haritası](../../hardware/v10/research/v63-optimal-build/README.md) (522 puanlık optimal konfigürasyon ve GPIO kısıt çözümlemesi).
- **Ek 4.** [Doğrulama Kaydı](../verification/DOGRULAMA.md) ve [Proje Günlüğü / İş-Zaman Çizelgesi](./PROJE_GUNLUGU_VE_IS_ZAMAN_CIZELGESI.md).
- **Ek 5.** Gelecek Saha Çalışması İçin Planlanan Erişilebilir Bilgilendirilmiş Gönüllü Onam ve Veli İzin Şablonları (MEB `arastirmaizinleri.meb.gov.tr` başvurusu öncesinde hazırlanacak ekler).
