# REHBER — 2204-A Uyumluluk ve Etik Kontrol Listesi (2027)

Başvuruyu yüklemeden önce her maddeyi işaretleyin. Köşeli parantezdeki kısaltmalar kuralın kaynağını gösterir:

| Kısaltma | Kaynak |
|---|---|
| [R] | 2204-A Proje Rehberi 2027 (basılı sayfa no), yerel kopyası [kaynaklar/](kaynaklar/2204A_proje_rehberi_2027.pdf) |
| [Ç] | 2026-2027 Çağrı Duyurusu |
| [Ş] | Proje Yazım Şablonu 2026-2027 |
| [K-ÖD], [K-BF] | Ön değerlendirme ve bölge/final değerlendirme formları |
| [ÜYZ] | TÜBİTAK Üretken Yapay Zekâ Rehberi |
| [F26] | 2026 final sergisi açıklamaları |

`[x]`: belgelerde sağlandı, son kontrol yine yapılmalı · `[ ]`: ekibin yapması gereken.

Otomatik denetim:

```sh
.tools/report-python/bin/python scripts/tubitak/rapor_docx.py
python3 scripts/tubitak/rapor_denetle.py --son --pdf release/tubitak-2204a/REHBER_rapor.pdf
```

---

## 1. Elenme sebepleri (biri bile olursa proje elenir)

- [ ] **Proje tamamlanmış:** Prototip üretildi ve fiziksel ölçümler raporda. Fikir aşamasındaki ya da süren projeler elenir. [Ç 4.1.7]
- [x] **Marka yok:** Kurum, kuruluş, firma, ticari ürün ya da marka öne çıkarılmıyor. Başlıkta ve özette marka yok (denetleyici bunu tarar). [Ç 4.1.11]
- [ ] **İzinsiz insan verisi yok:** İnsan katılımı gerektiren her çalışma için gerekli izinler alındı. Bu rapordaki deneylerin hiçbirinde insan katılımcı yok. [Ç 4.1.12; R s.63]
- [x] **Uydurma veri yok:** Raporun her sayısı bir ölçüm dosyasından üretiliyor ([sekiller/SAYILAR.md](sekiller/SAYILAR.md)). [K-ÖD]
- [ ] **Sahiplik:** Proje ekip tarafından geliştirildi ve her öğrenci bunu anlatabiliyor. Yapay zekâ beyanı eksiksiz. [K-ÖD; K-BF; ÜYZ]
- [ ] **Başka yarışma yok:** Proje bu ya da benzer içerikle başka bir yarışmaya başvurmadı. [Ç 4.1.9]
- [x] **Benzerlik/intihal yok:** Metin kendi cümlelerimizle yazıldı; her alıntının kaynağı gösterildi. İntihal tespit edilirse 3 yıl men cezası var. [R s.59]
- [ ] **Güvenlik:** Halk sağlığı ve güvenliği için risk yok (Li-Po pil, sergi kuralları). [Ç 4.1.10; F26 md.20]
- [x] **Saygılı dil:** Ayrımcı ya da rencide edici ifade yok; "görme engelli birey" kullanılıyor. [Ç 4.1.11; R s.21]

## 2. Rapor biçimi

- [x] Rapor şablona uygun, Türkçe ve tek PDF. [Ç 4.2.4; Ş]
- [ ] **2–20 sayfa, ekler dahil.** Şu anki taslak 18 sayfa; deney sonuçlarından sonra yeniden ölçülecek. [Ç 4.2.4]
- [x] Times New Roman 12 punto, her kenarda 2,5 cm boşluk, tek satır aralığı, iki yana yaslı (DOCX üreticisi uygular). [Ş]
- [x] Proje adı 11 kelime (sınır 15) ve tek cümle. [Ç 4.2.6]
- [ ] Özet 150–250 kelime; şu an 204 kelime, deney cümlesi eklenince yeniden sayılacak. Özette kaynak, tablo ve şekil yok. [Ç 4.2.4; R s.69]
- [x] Anahtar kelime sayısı 5 (sınır 5). [R s.69]
- [x] Bölüm sırası şablondaki gibi. Yapay Zeka Araçları Kullanım Beyanı en başta. [Ş]
- [ ] Yapay zekâ beyanındaki `⟦DOLDUR⟧` alanları dürüstçe dolduruldu. [Ş; ÜYZ s.11–12]
- [x] Tablo ve şekiller sıralı numaralı ve metinde "Tablo 2'de görüldüğü gibi" diye anılıyor. [R s.72]
- [x] Kaynaklar APA 7 biçiminde; metin içi atıflar ile kaynakça iki yönde eşleşiyor; kaynakçada "vd." kısaltması kullanılmadı. [R s.73]
- [x] Raporda öğrenci, okul ya da danışman adı, dosya yolu, kod biçimi ve iç sürüm kodu yok (denetleyici tarar).
- [ ] Raporda hiç `⟦DOLDUR⟧` kalmadı (`--son` denetimi 0 hata).
- [ ] EK BELGELER tek PDF; en çok 10 MB; dosya adı en çok 25 karakter ve kişisel bilgi içermiyor. Rapordaki Ekler bölümü yüklenenleri listeliyor. [Ç 4.2.5]

## 3. Bilimsel dürüstlük

- [x] Her sonucun türü belirtildi: hesaplamalı deney (sentetik görüntü), model ya da fiziksel ölçüm.
- [x] Bulut modelinin hatalarının benzetildiği ve gerçek modelin bu deneylerde çağrılmadığı açıkça yazıldı.
- [x] "En az 3.671 kat" sonucu tek başına verilmedi; her zaman en kötü durum analiziyle birlikte veriliyor.
- [x] Geliştirme verisi (tohum 1, 3–5) ile değerlendirme verisi (tohum 6–8) ayrıldı; sonuç yeni bir tohumla (21) yeniden üretildi.
- [x] Olumsuz sonuçlar raporda: "yaklaş" ipucu %13,8; engel uyarısı %48,9.
- [x] Parça maliyetinin satış fiyatı olmadığı yazıldı.
- [x] Cihazın tıbbi cihaz olmadığı yazıldı; doz yalnız doğrulandığında söyleniyor.
- [ ] Deney A, B ve C'nin ham verileri saklanıyor ve EK BELGELER'de özetleniyor.

## 4. İnsan katılımı, izin ve kişisel veri

- [ ] Kurum izni (dernek, federasyon) başvurusu yapıldı. [Ç 4.2.9; R s.63]
- [ ] Okulda öğrenci, veli ya da öğretmenle çalışılacaksa MEB Araştırma Uygulama İzni alındı ve belge TYBS'ye yüklendi. [Ç 4.2.7; R s.63]
- [ ] Bölge Koordinatörlüğüne rehberdeki "etik kurul yazılı izni" ifadesinin kapsamı yazılı olarak soruldu. [R s.62]
- [ ] İmzalı gönüllü katılım formları alındı; 18 yaş altı katılımcılar için ayrıca imzalı veli onamı alındı. Formlar sesli okundu, büyük punto ve isteğe göre Braille biçimde verildi. [Ç 4.2.8; R s.62–63]
- [ ] Katılımcılar kodla anonimleştirildi. Yüz fotoğrafı ve ses kaydı yalnızca açık izinle alındı. Katılımcı verisi yapay zekâ araçlarına girilmedi. [R s.62; ÜYZ s.15–17]
- [x] Formlar ve veri yönetim planı hazır: [etik/](etik/).

## 5. Sergi, poster ve sunum (bölge ve final)

- [ ] Poster 95 + 195 + 95 cm × 120 cm. Başlık 80 punto. İki zorunlu logo var (Sanayi ve Teknoloji Bakanlığı, TÜBİTAK). Okul adı, sponsor ve reklam yok. [R s.49; F26 md.5]
- [ ] Sunum en çok 10 dakika ve yalnız öğrenciler tarafından yapılıyor. Slayt başına en çok 8 satır, en çok 2 yazı tipi; en önemli bilgi sol üstte. [R s.49–50, s.74–75]
- [ ] Bütün öğrenciler sunumda ve sergide hazır. Danışman sorulara müdahale etmiyor. [R s.49, s.62]
- [ ] Okul bayrağı ve flaması yok. Jüri değerlendirmesi sırasında ses ya da görüntü kaydı yapılmıyor. [R s.51; Ç 5.2.9]
- [ ] Li-Po pil konusu Bölge Koordinatörlüğüne önceden yazılı soruldu. Yanmaz torba var; sergide şarj yapılmıyor; kablolu ya da güç bankalı yedek demo hazır. [F26 md.20]
- [ ] Sergide gerçek ilaç yok, yalnız boş kutular var.
