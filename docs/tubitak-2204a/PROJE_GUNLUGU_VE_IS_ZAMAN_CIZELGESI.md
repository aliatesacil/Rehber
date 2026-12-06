# REHBER — Proje Günlüğü ve İş-Zaman Çizelgesi

Bu belge iki şey içerir: (1) raporun Tablo 4'ü ile aynı **aylık iş-zaman çizelgesi**, (2) jüriye "bu kararı neden verdiniz?" sorusunda gösterilecek **karar günlüğü**. Eski ayrıntılı teknik günlük `docs/archive/tubitak-2204a-2026-11-28/` altında saklanıyor.

> **Kâğıt günlük:** Bu dosyanın yanında elle yazılmış, tarihli ve fotoğraflı bir proje defteri tutun. Standda masada dursun. "Bunu siz mi yaptınız?" sorusunun en güçlü cevabı budur.

## 1. İş-zaman çizelgesi

✓ tamamlandı · ● sürüyor/planlandı. Ay aralıklarını kendi kayıtlarınızla teyit edin.

| İP | Faaliyet | Sorumlu | Başarı ölçütü | Tem | Ağu | Eyl | Eki | Kas | Ara | Oca | Şub | Mar | Nis |
|:-:|---|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| 1 | Problem tanımı, literatür, rakip incelemesi | ⟦Ö3⟧ | Gereksinim tablosu (Rapor Tablo 1) | ✓ | ✓ | | | | ✓ | | | | |
| 2 | Alternatifler, sistem ve bileşen seçimi | ⟦Ö1⟧ | Karar matrisi, malzeme listesi | | ✓ | ✓ | | | | | | | |
| 3 | 1. prototip kasası, dilimleme, montaj rehberi | ⟦Ö3⟧ | Tek tablada basılabilir kasa, montaj adımları | | | ✓ | ✓ | ✓ | | | | | |
| 4 | Okuma sunucusu, telefon uygulaması, cihaz yazılımı | ⟦Ö2⟧ | Otomatik testlerin hepsi geçer | | | ✓ | ✓ | ✓ | ✓ | | | | |
| 5 | Çift okuyucu, kadraj koçu, titreşim sözlüğü | ⟦Ö2⟧ | H1, H2 hesaplamalı deneyleri | | | | | ✓ | ✓ | | | | |
| 6 | 2. kuşak giyilebilir gövde, konfor modeli | ⟦Ö3⟧ | H3 modeli, 7 beden, beden tarağı | | | | | ✓ | ✓ | | | | |
| 7 | Malzeme temini, baskı, montaj | ⟦Ö1⟧ | Çalışan 1. prototip | | | | | | ● | | | | |
| 8 | Deney A, B, C (insan katılımcısız) | Hepsi | Ölçüm tabloları ve şekiller | | | | | | ● | | | | |
| 9 | İzinler; ihtiyaç analizi görüşmeleri; Deney D, E | ⟦Ö3⟧ | İzin belgeleri; kullanıcı verisi | | | | | | ● | ● | ● | | |
| 10 | Rapor ve başvuru (son tarih 4 Ocak) | Hepsi | Biçim denetimi 0 hata, ≤ 20 sayfa | | | | | | ● | ● | | | |
| 11 | Bölge hazırlığı: poster, sunum, stant, prova | Hepsi | 3 tur sahte jüri | | | | | | | ● | ● | | |
| 12 | Final hazırlığı: jüri geri bildirimi, genişletilmiş pilot | Hepsi | Yeni veri, güncel poster | | | | | | | | | ● | ● |

⟦Ö1/Ö2/Ö3⟧: ekip üyelerinin rolleri (donanım / yazılım / mekanik-rapor). Raporda isim yazılmaz.

## 2. Karar günlüğü (ne denedik → ne bulduk → ne karar verdik)

| Tarih | Ne denedik | Ne bulduk | Karar |
|---|---|---|---|
| Yaz 2026 | Kamera nereye takılmalı: telefon, gözlük, boyun, bilek | Bilekte ürün aynı elde ve kameraya yakın; maliyet ve yapılabilirlik iyi | Bileklik (Rapor Tablo 2) |
| Yaz–Sonbahar 2026 | Çok işlevli ileri mimari (hücresel bağlantı, nabız ölçümü, özel devre kartı) | Okul imkânlarıyla üretilemez; kapsam çok geniş | Hazır modüllerle çalışan bir prototip (PoC) yapmaya karar verdik; ileri mimari "gelecek çalışma" oldu |
| 13–15 Kas | Prototip kasasını gerçek parça ölçülerine göre yeniden çizdik ve dilimledik | Kablo yolları ve parça yerleri baskı öncesi düzeltilmeli | Kasa her değişiklikten sonra otomatik çakışma testlerinden geçiyor |
| 23–24 Kas | İki tur hata incelemesi | GPS rafının baskı yönü, pil anahtarı yolu, servo beslemesi, şarj devresinin montaj sırası | Hepsi baskıdan önce düzeltildi; ilk pilli denemeden önce şarj akımı düşürülecek |
| 25–26 Kas | Malzeme fiyat ve stok taraması | Kamera kablosu uzatması ve demet gereksiz uzun | 40 mm kamera kablosu, kablolar doğrudan lehim; cihaz parça maliyeti 3.737,93 TL |
| 28 Kas | Eski giyilebilir kasa incelemesi | Kasa kapanmıyor, sızdırmaz değil, üretilemez | Giyilebilir gövdeyi baştan tasarladık |
| 29 Kas | Okuma hızını ölçtük | Büyük fotoğrafta OCR ön işleme 142 ms sürüyordu | Ön işlemeyi 22 ms'ye (6,5 kat) indirdik; karanlık kareyi OCR'a hiç göndermiyoruz |
| 4 Ara | Konfor modeli: düz tabanlı ince gövde | Tepe basınç 13,6–15,0 kPa (eşik 4,3); kamera motoru kabukla 33,8 mm³ çakışıyor | Kavisli alt yüz, 7 beden, sabit kamera ve sürgülü mahremiyet kapağı (2. kuşak gövde) |
| 4 Ara | Herkese tek beden | 45 bilekten 20'si eşik altında | Beden tarağı ile görmeden beden seçimi |
| 5 Ara | Yapay zekâ asistanlarının yanlış sayı söyleme sorunu (literatür %22,2) | Tek okuyucu yanlış dozu emin bir sesle söyleyebilir | Çift okuyucu: iki okuyucu uyuşmadan kritik sayı söylenmez |
| 5 Ara | Çift okuyucunun ilk ölçümü (geliştirme verisi) | 900 yanlış okumanın 54'ü sese ulaştı | Birim fiyatın fiyat sanılması gibi 5 hatayı düzelttik → 9.000'de 3 |
| 5 Ara | Kadraj koçunun ilk ölçümü | Üst kenar kesiği %5, alt kenar kesiği %23 yakalanıyordu | Kenar şeridinde yarım harf izi kuralı → %96,2 |
| 5 Ara | Titreşim sözlüğü algısal modeli | Eski sözlükte 55 karışabilir çift | Sözlüğü ritim temelli yeniden tasarladık → 0 |
| 5 Ara | Mesafe algılayıcıyla engel uyarısı benzetimi | Zamanında uyarı %48,9; cam ve baş hizası yakalanmıyor | Engel uyarısı kapsam dışı; cihaz bastonun yerine geçmez |
| 6 Ara | Görülmemiş tohumla yeniden üretim ve en kötü durum analizi | 0/22.500; en kötü durumda bile risk 12–141 kat azalıyor (e = %22–35) | Rapor bu analizle yeniden yazıldı |
| ⟦tarih⟧ | ⟦Baskı ve montaj⟧ | ⟦…⟧ | ⟦…⟧ |
| ⟦tarih⟧ | ⟦Deney A / B / C⟧ | ⟦…⟧ | ⟦…⟧ |
