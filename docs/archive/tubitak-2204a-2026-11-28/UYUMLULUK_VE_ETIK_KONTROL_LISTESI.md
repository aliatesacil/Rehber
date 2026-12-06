# REHBER — TÜBİTAK 2204-A Biçimsel Uyumluluk, Bilimsel Dürüstlük ve Etik Kontrol Listesi

Bu kontrol listesi, [2204A Proje Rehberi (2027)](kaynaklar/2204A_proje_rehberi_2027.pdf) ve [Bilimsel Proje Raporu Hazırlama Rehberi](kaynaklar/bilimsel-proje-raporu-hazirlama-rehberi.pdf) esaslarına göre oluşturulmuştur. Başvuru PDF'si yüklenmeden önce tüm maddeler işaretlenmelidir.

---

## 1. YBS Başvuru ve Biçimsel Uygunluk Kontrolleri

- [x] **Proje Adı Uzunluğu:** 13 kelime (`REHBER: Görme Engelli Bireyler İçin Çok Modlu Giyilebilir Metin Okuma ve Navigasyon Bilekliği`) → **≤ 15 kelime sınırına tam uyumlu**.
- [x] **Alan Seçimi:** Ana Alan **Teknolojik Tasarım**; Tematik Alan **Erişilebilir Yaşam Teknolojileri**.
- [x] **Türkçe Özet:** 205 kelime → **150–250 kelime aralığında**; amaç, yöntem, sayısal temel bulgular ve sonuç unsurlarının tümünü içerir; atıf, tablo ve şekil içermez; [PROJE_RAPORU.md](./PROJE_RAPORU.md) ve [OZET_VE_BASVURU_FORMU.md](./OZET_VE_BASVURU_FORMU.md) içinde **birebir aynıdır**.
- [x] **İngilizce Abstract:** 206 kelime → **150–250 kelime aralığında**; Türkçe Özet'in birebir karşılığıdır; atıf, tablo ve şekil içermez; ayrı araştırma bölümü olmadığı notu eklidir.
- [x] **Anahtar Kelimeler / Keywords:** Tam **5** Türkçe anahtar kelime ve **5** İngilizce keyword mevcuttur.
- [x] **Rapor Bölüm Sırası:** Başlık, Özet, Anahtar Kelimeler, Abstract, Keywords, Proje Amacı, Giriş (1–6 alt başlıkları), Kullanılan Yöntem ve İşlemler, Bulgular ve Değerlendirme, Sonuç ve Tartışma, Öneriler, Kaynaklar, Ekler sırası korunmuştur.
- [x] **Görsel ve Tablo Atıf Kuralı (`2204A` s. 72):** Raporda *"aşağıdaki tablo"*, *"yukarıdaki şekil"*, *"yandaki grafik"* gibi konum bildiren ifadeler **kullanılmamıştır**; tüm unsurlar ardışık `Tablo 1..7` ve `Şekil 1..2` numaralarıyla atıf almaktadır.
- [x] **APA 7 Kaynakça Bütünlüğü:** Metin içi tüm atıflar (`Allen, 2007`; `Bhowmick & Hazarika, 2017`; `Dakopoulos & Bourbakis, 2010`; `ISO, 2017`; `Jones & Sarter, 2008`; `Tapu vd., 2020`; `W3C, 2018`; `W3C, 2023`; `WHO, 2019`) `Kaynaklar` listesiyle **1:1 birebir eşleşir** (9 doğrulanmış kaynak).
- [ ] **PDF Sayfa Sınırı (Dışa Aktarım Sonrası Kontrol):** [PROJE_RAPORU.md](./PROJE_RAPORU.md) Word/LibreOffice/LaTeX ile PDF'ye aktarıldığında **en fazla 20 sayfa** olduğu teyit edilmelidir (Taşan ekler YBS `EK BELGELER`'e konur).
- [ ] **Anonimlik Kontrolü (Dışa Aktarım Sonrası Kontrol):** `[Öğrenci Adı 1]`, `[Okul Adı]`, `[Danışman Adı]` yer tutucuları başvuru öncesi kaldırılmalı/gizlenmeli; rapor PDF'sinde değerlendiricilere okul/kimlik bilgisi sızdırılmamalıdır.

---

## 2. Sergi, Poster ve Sunum Kuralları Kontrolü

- [x] **Poster Boyutu ve Yerleşim:** [POSTER_VE_SUNUM_TASLAGI.md](./POSTER_VE_SUNUM_TASLAGI.md) **385 × 120 cm** (YAN **95 cm** + ORTA **195 cm** + YAN **95 cm**), Başlık **80 pt**, Öğrenci adları **48 pt**, MEB & TÜBİTAK logo yerleşimleriyle **Şekil 2** ölçülerine uygundur.
- [x] **Stant Düzeni ve Yasaklar:** **2,00 × 1,00 × 2,50 m** stant alanı planlanmıştır; **okul flaması, bayrak veya kurumsal afiş asma yasağı** belgede vurgulanmıştır.
- [x] **Sunum Formatı:** Maksimum **10 dakika**, slayt başına **≤ 8 satır**, en fazla **2 yazı tipi**, sol üstte ana mesaj ve jüri sırasında **danışman müdahale yasağı** belirtilmiştir.

---

## 3. Bilimsel Dürüstlük, Güvenlik ve Etik Kontrolü

- [x] **Veri Doğruluğu (Uydurma Veri Yoktur):** Tüm metrikler yalnızca çalıştırılmış veya incelenmiş kaynaklardan alınmıştır (`208` C/C++ PASS, `47` Android birim testi, `23` Python testi, `12/13` placement testi, `154/154` OpenSCAD/özet kasa kontrolü, `12/12` STL manifold + `11+1` PrusaSlicer 2.9.2 G-code, `126/126` BOM XLSX formülü, `59/59` canlı doğrulanmış stoklu bağlantı ve PDF çıktısı, `v61` ve `v63` sayısal modelleri).
- [x] **Yamalar ve Ortam Kısıtlarının Şeffaf Beyanı:** Yapılan 2. tur yazılım yamaları ile PoC `v82 rev2–rev5` mekanik/elektrik/montaj düzeltmeleri (`poc82-deck`, anahtar L-yolu, FPC yarığı, `poc82-adasup.stl` taşıyıcı + 2 katlı FFC, `2. 470 µF` `BST_CAP`, `5 V mini step-up` kumpas kapısı `≤10,5×11,8×6,2 mm`, kilitli `2 × 5` demet `15,4 mm` + pin 1–10 dizilimi, `WCHG`/`WADS`/`WCAP`, `8,5 mm` vida deliği, `TP4056 R_PROG` ön-şarj sırası, `200×200` etek sığması, `v82 rev3` güç yalıtımı) CAD/dilimleyici düzeyinde doğrulanmıştır; fiziksel baskı/ölçüm henüz yapılmadığı, araç zinciri yokluğu nedeniyle güncelliğini yitiren **136** kanıt JSON'u (`89` STM32 + `47` STM32-dışı), `/tmp/rehber-ncs-sdk` bağımlı 6 nRF testi, `pcbnew` bağımlı testler ve `v64` PCB eksikleri şeffaf biçimde raporlanmıştır.
- [x] **Fiziksel Testlerin Ayrımı:** Gerçek 3B baskı, PCB üretimi, gerçek pil çalışma süresi, akustik ses seviyesi ve görme engelli bireylerle saha deneyinin **henüz yapılmadığı** özet, yöntem, bulgular ve poster taslağında açıkça belirtilmiştir.
- [x] **Tıbbi Cihaz Olmama Uyarısı:** `MAX30101`/`MAX30102` PPG sensörünün tıbbi tanı amaçlı veya kalibre edilmiş klinik pulse oksimetre (`ISO 80601-2-61:2017`) olmadığı vurgulanmıştır.
- [ ] **İnsan Katılımlı Gelecek Çalışma İzinleri (Saha Testi Yapılacaksa Zorunlu):**
  - Millî Eğitim Bakanlığı (`arastirmaizinleri.meb.gov.tr`) uygulama izni alınması,
  - Veli izin dilekçesi (18 yaş altı için) ve erişilebilir (sesli/büyük puntolu) bilgilendirilmiş gönüllü onam formlarının toplanması,
  - Üniversite/ilgili kurum etik kurul onayının alınması.
- [x] **İntihal ve Telif Hakkı:** Tüm alıntılar APA 7 standardıyla atıflanmış; üçüncü taraf bileşenlerin (`Helix MP3` vb.) lisans/kaynak bağlamları korunmuştur.
