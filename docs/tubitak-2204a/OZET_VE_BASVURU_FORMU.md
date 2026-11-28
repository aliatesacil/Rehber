# YBS Başvuru Formu ve Özet Kopyalama Kılavuzu

Bu dosya, TÜBİTAK 2204-A Yönetim Bilgi Sistemi (YBS) çevrimiçi başvuru ekranlarındaki alanlara doğrudan yapıştırılmak üzere [PROJE_RAPORU.md](./PROJE_RAPORU.md) ile **birebir uyumlu** hazırlanmış metinleri içerir.

> **Uyarı:** YBS başvuru formundaki Proje Adı, Özet, Abstract ve Anahtar Kelimeler alanları; yüklenen PDF raporundaki başlık, Özet, Abstract ve Anahtar Kelimeler ile birebir aynı olmalıdır.

---

## 1. YBS Kimlik ve Alan Seçimi

| YBS Alanı | Girilecek Değer |
| :--- | :--- |
| **Proje Adı** *(13 kelime; sınır: ≤ 15 kelime)* | `REHBER: Görme Engelli Bireyler İçin Çok Modlu Giyilebilir Metin Okuma ve Navigasyon Bilekliği` |
| **Ana Alan** | `Teknolojik Tasarım` |
| **Tematik Alan** | `Erişilebilir Yaşam Teknolojileri` |
| **İkincil Uyumlu Tematik Alan (Opsiyonel Bilgi)** | `Giyilebilir Teknolojiler` (Yalnızca tek tematik alan seçimi istenen ekranda **Erişilebilir Yaşam Teknolojileri** seçilmelidir.) |

### Alan Seçimi Gerekçesi
- **Teknolojik Tasarım (Ana Alan):** Proje; donanım bileşen optimizasyonu (CP-SAT), 3B mekanik kasa/kamera tamburu tasarımı, çok katmanlı gömülü yazılım (`STM32U575`, `ESP32-S3`, `nRF9151`), mobil Android yazılımı ve bulut/yerel OCR sesli okuma servisini tek bir mühendislik ürününde birleştiren çok boyutlu teknolojik tasarım çalışmasıdır.
- **Erişilebilir Yaşam Teknolojileri (Tematik Alan):** Hedef kitle doğrudan görme engelli bireyler olup, bağımsız hareketlilik, basılı metinlere erişim ve tek/iki tuşla ergonomik kontrol sunmaktadır.

---

## 2. ÖZET *(205 kelime — Sınır: 150–250 kelime)*

Görme engelli bireylerin bağımsız hareketliliği ve basılı metinlere erişimi, gündelik yaşamda en kritik engeller arasında yer almaktadır. Mevcut yardımcı teknolojiler yüksek maliyetleri, elleri meşgul eden tasarımları veya akıllı telefona bağımlı mimarileri nedeniyle yaygın erişilebilirlik sağlayamamaktadır. Bu projenin amacı, görme engelli bireyler için sesli metin okuma, dokunsal yönlendirme ve temel hareket-nabız izleme işlevlerini tek bir bileklikte birleştiren çok modlu, düşük maliyetli ve modüler bir giyilebilir sistem olan REHBER mimarisini tasarlamak, çok katmanlı hata testleriyle iyileştirmek ve yazılım-mekanik doğrulamasını gerçekleştirmektir. Yöntem olarak, kısıt programlama tabanlı bileşen optimizasyonu, dinamik titreşim ve dokunsal motor simülasyonu, bilgisayar destekli mekanik tasarım, çok katmanlı gömülü yazılım geliştirme, iki turlu hata giderme ve otomatik bellek güvenliği testleri uygulanmıştır. Sayısal bulgularda, CP-SAT optimizasyonu ile KDV dahil 12.247 TL bütçede 522 puanlık hedef mimari elde edilmiş, kamera tambur titreşimi algı eşiğinin 16,6 dB altında ve 0,443 s tarama süresinde kalmıştır. Kanıt prototipi v82 için KDV dahil 3.976,05 TL cihaz maliyeti ve 9 ana parça ile 51 g PETG baskı planı oluşturulmuş; 208 C/C++ gömülü test/eş ikilisi, 47 Android birim testi, 23 servis-rota Python testi ve 11 kapalı manifold STL geometrisi doğrulanmıştır. Sonuç olarak REHBER, ikinci tur hata düzeltmeleriyle güçlendirilmiş yazılım, protokol ve mekanik bir temel sunmakta; sonraki aşamada PCB tamamlama ve izinli fiziksel testler hedeflenmektedir.

### Anahtar Kelimeler *(Tam 5 adet)*
`Görme engelli erişilebilirliği, giyilebilir yardımcı teknoloji, dokunsal navigasyon, optik karakter tanıma, gömülü sistem doğrulaması`

---

## 3. ABSTRACT *(206 kelime — Sınır: 150–250 kelime)*

Independent mobility and access to printed text remain among the most critical daily barriers for individuals with visual impairments. Existing assistive technologies fail to achieve widespread accessibility due to high costs, hand-occupying designs, or smartphone-dependent architectures. This project aims to design, refine through multilayer defect audits, and perform software and mechanical verification of REHBER, a multimodal, low-cost, modular wearable wristband integrating audible text reading, haptic navigation guidance, and basic motion and pulse monitoring for visually impaired users. As methodology, constraint-programming-based component optimization, dynamic vibration and haptic actuator simulation, computer-aided mechanical design, multilayer embedded software engineering, two-round defect remediation, and automated memory-safety testing were applied. Quantitative findings show that CP-SAT optimization yielded a 522-point target architecture within a 12,247 TRY VAT-inclusive budget, while camera-drum vibration remained 16.6 dB below the human perception threshold with a 0.443 s sweep duration. For the v82 proof-of-concept prototype, a 3,976.05 TRY VAT-inclusive device budget and a 9-primary-part, 51 g PETG print plan were established; 208 C/C++ embedded test and peer binaries, 47 Android unit tests, 23 Python service and route tests, and 11 watertight manifold STL geometries passed verification. Consequently, REHBER provides a software, protocol, and mechanical foundation hardened through second-round fixes, with PCB completion and approved physical testing targeted next.

### Keywords *(Tam 5 adet)*
`Visual impairment accessibility, wearable assistive technology, haptic navigation, optical character recognition, embedded system verification`

---

## 4. YBS "Proje Amacı" ve "Giriş" Kutuları İçin Kısa Metinler

### Proje Amacı *(YBS kutusu için özlü sürüm)*
REHBER projesiyle görme engelli bireylerin basılı metinleri sesli olarak dinleyebilmesi, yalnızca iki fiziksel tuş (`READ`/`STOP`) ve dokunsal-işitsel işaretler aracılığıyla çevrimdışı/destekli rota takibi yapabilmesi ve temel hareket ile ön-nabız takibi gerçekleştirebilmesi için modüler, elleri serbest bırakan, düşük maliyetli bir giyilebilir bileklik mimarisi tasarlamak; gömülü yazılım, Android eşlikçi uygulaması, OCR web servisi ve 3B yazıcı kasa geometrisi düzeylerinde otomatik bellek güvenliği ve iki turlu hata giderme doğrulamasını tamamlamak amaçlanmıştır.

### Giriş Özeti *(YBS kutusu için)*
Mevcut yardımcı teknolojiler yüksek maliyetli ticari gözlükler veya el meşgul eden telefon uygulamaları arasında sıkışmıştır. REHBER, geri çekilebilir kamera tamburu, sessiz tarama/titreşim mekaniği ve CRC-32 bütünlüklü ikili protokolleriyle bu boşluğu doldurmaktadır. Araştırma bütçe-pin optimizasyonu, mekanik CAD/STL, dinamik titreşim simülasyonu ve iki turlu hata düzeltmeleri ardından 208 C/C++, 47 Android ve 23 Python testiyle doğrulanmış; fiziksel baskı, araç zinciri tabanlı ikili kanıt yenileme ve insan deneyleri ise gerekli izinler sonrası faza bırakılmıştır.

---

## 5. YBS Dosya Yükleme Kontrol Listesi

1. **Proje Raporu (PDF, ≤ 20 sayfa):** [PROJE_RAPORU.md](./PROJE_RAPORU.md) dışa aktarımı; kapak/metin içinde öğrenci, danışman ve okul isimlerinin bulunmadığından (anonimlik) emin olunmalıdır.
2. **Proje Özeti (PDF veya YBS formu):** Bu dosyadaki Özet + Abstract alanları birebir kopyalanır.
3. **EK BELGELER (YBS Ek Dosya Yüklemesi):**
   - [PROJE_GUNLUGU_VE_IS_ZAMAN_CIZELGESI.md](./PROJE_GUNLUGU_VE_IS_ZAMAN_CIZELGESI.md)
   - PoC Malzeme Tablosu (`REHBER-PoC-malzeme-listesi.xlsx` / `.pdf`) ve devre şeması özetleri ([v74-poc-malzeme](../../hardware/v10/research/v74-poc-malzeme/README.md))
   - Doğrulama kayıtları ([DOGRULAMA.md](../verification/DOGRULAMA.md))
4. **Varsa Proje Videosu (Opsiyonel):** Yalnızca yazılım simülasyonu veya 3B CAD dönme animasyonu gösterilecekse öğrencinin/okulun kimliğini açığa çıkaran forma, okul tabelası veya isim yer almamalıdır.
