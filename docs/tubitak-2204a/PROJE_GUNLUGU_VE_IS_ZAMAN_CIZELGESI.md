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
| 25–26 Kas | Malzeme fiyat ve stok taraması | Kamera kablosu uzatması ve demet gereksiz uzun | 100 mm yerine 70 mm kamera kablosu (en kısa yol 63,58 mm), kablolar doğrudan lehim; cihaz parça maliyeti 3.737,93 TL |
| 28 Kas | Eski giyilebilir kasa incelemesi | Kasa kapanmıyor, sızdırmaz değil, üretilemez | Giyilebilir gövdeyi baştan tasarladık |
| 29 Kas | Okuma hızını ölçtük | Büyük fotoğrafta OCR ön işleme 142 ms sürüyordu | Ön işlemeyi 22 ms'ye (6,5 kat) indirdik; karanlık kareyi OCR'a hiç göndermiyoruz |
| 4 Ara | Konfor modeli: düz tabanlı ince gövde | Tepe basınç 13,6–15,0 kPa (eşik 4,3; 22 Aralık’ta 13,1–14,3 olarak düzeltildi); kamera motoru kabukla 33,8 mm³ çakışıyor | Kavisli alt yüz, 7 beden, sabit kamera ve sürgülü mahremiyet kapağı (2. kuşak gövde) |
| 4 Ara | Herkese tek beden | 45 bilekten 20'si eşik altında | Beden tarağı ile görmeden beden seçimi |
| 5 Ara | Yapay zekâ asistanlarının yanlış sayı söyleme sorunu (literatür %22,2) | Tek okuyucu yanlış dozu emin bir sesle söyleyebilir | Çift okuyucu: iki okuyucu uyuşmadan kritik sayı söylenmez |
| 5 Ara | Çift okuyucunun ilk ölçümü (geliştirme verisi) | 900 yanlış okumanın 54'ü sese ulaştı | Birim fiyatın fiyat sanılması gibi 5 hatayı düzelttik → 9.000'de 3 |
| 5 Ara | Kadraj koçunun ilk ölçümü | Üst kenar kesiği %5, alt kenar kesiği %23 yakalanıyordu | Kenar şeridinde yarım harf izi kuralı → %96,2 |
| 5 Ara | Titreşim sözlüğü algısal modeli | Eski sözlükte 55 karışabilir çift | Sözlüğü ritim temelli yeniden tasarladık → 0 |
| 5 Ara | Mesafe algılayıcıyla engel uyarısı benzetimi | Zamanında uyarı %48,9; cam ve baş hizası yakalanmıyor | Engel uyarısı kapsam dışı; cihaz bastonun yerine geçmez |
| 6 Ara | Görülmemiş tohumla yeniden üretim ve en kötü durum analizi | 0/22.500; en kötü durumda bile risk 12–141 kat azalıyor (e = %22–35) | Rapor bu analizle yeniden yazıldı |
| 8 Ara | Kamera kartını USB ile dizüstüne bağlayıp okuma yolunu masada denedik | Kart kareyi dizüstüne veriyor; kartın kamera algılayıcısı OV3660 | Ağ ve kasa olmadan çalışan bir masa düzeneği var; Deney A bununla yapılabilir |
| 11 Ara | Bulut görsel dil modeli yerine bilgisayarda çalışan model (Gemma 4 E4B) | Fotoğraf dışarı gitmiyor, istek ücreti yok; ama ekran kartlı bilgisayar gerekiyor | Üründe bütün model işleri yerel; bulut yolu ve API anahtarı koddan silindi |
| 11 Ara | Modelsiz soru yolunda aynı kareyi ikinci bir OCR ayarıyla okuma | Görülmemiş tohum 43: 9 yanlıştan 1'i geçti. Düzeltmeden sonra görülmemiş tohum 45: 13 yanlıştan 0'ı geçti; doğruların %1,9'u söylenmedi | İki OCR okuması uyuşmazsa sayı söylenmiyor |
| 11 Ara | Kelime kutusu yokken yazı satırı izinden "yaklaş" ipucu | Görülmemiş tohum 44, aynı kareler: %11,7 → %85,3; yazısız karede yanlış "yaklaş" 1/300 → 7/300 | Kural eklendi; raporda asıl H2 sonucundan ayrı verildi |
| 21 Ara | Deney A protokolünü ölçümden önce gözden geçirdik | Toplanmış prototip ve ölçüm kaydı yok | Deney A masa düzeneğinde, yerel modelle yapılacak; hipotez eşikleri aynı kaldı |
| 21–22 Ara | Yapay zekâ oturumları okuma kurallarını bağımsız denemelerle kırmaya çalıştı (ilaç, tarih ve fiyat metinleri) | Doz satırının önemli bölümü ya da bir uyarı sessizce atlanabiliyordu ("haftada 1 kez", "ameliyattan önce kesilmelidir") | İlaç etiketinde tanınmayan satır da okunuyor ya da eksik olduğu söyleniyor |
| 22 Ara | Modelsiz yol görülmemiş tohum 47, 48, 49 ve 50'de birer kez ölçüldü (yapay zekâ oturumunda) | Denetimi geçen yanlış: 1/8, 2/6, 7/9, 0/3. 49'da "75 mg" yerine "5 mg" söylendi | "Kod değişmeyecek" kararından 49'dan sonra dönüldü (`SAPMA-seed49.md`); 50'den sonra okuma kodu donduruldu |
| 22 Ara | Deney C'nin düz tabanlı maketi ve bilek fantomları çizildi, modelle karşılaştırıldı (yapay zekâ oturumunda) | Model, düz tabanlı ara sürümün nabız penceresini boş delik sayıyordu; tepe basıncı ≈%4 yüksek çıkıyordu | 13,6–15,0 yerine 13,1–14,3 kPa; sonuç değişmedi. Parçalar basılmadı |
| 23 Ara | Beyandaki yapay zekâ araçlarını oturum kayıtlarıyla karşılaştırdık (yapay zekâ oturumunda) | Kayıtta altı model, beyanda iki model vardı | Beyan düzeltildi; yüklemeden önce yeniden karşılaştırılacak |
| 23 Ara | Günlük takılacak saat için özel devre kartı ile hazır modülleri hesapta karşılaştırdık (yapay zekâ oturumunda) | Tek adet: özel kart ≈26.000 TL, hazır modül 10.012 TL (en çok 14.942 TL) | Hazır modüllü saat seçildi; henüz yapılmadı |
| 23 Ara | Saatin içinde dönen ayna (hesap ve çizim, yapay zekâ oturumunda) | Saat 70 mm'ye uzuyor; en pahalı hesap 17.474 TL | Bırakıldı |
| 24 Ara | "Rehber" sözüyle uyanma için küçük bir ağ eğitildi (yapay seslerle, yapay zekâ oturumunda) | Duyulmamış yapay seslerde uyanma 427 → 698 / 720; başka sözlerde yanlış uyanma 14 → 36 / 720 | İnsan sesiyle ölçülmedi; rapora alınmadı |
| 25 Ara | Tek kartlı saatin kartı ve kasası çizildi (yapay zekâ oturumunda) | Hesapta tek saat ≈39.000 TL, beşi birlikte ≈16.100 TL/saat | Üretilmedi; sunulacak tasarım hazır modüllü saat olarak kaldı |
| 26 Ara | Raporu kılavuzla ve kaynakların kendisiyle yeniden karşılaştırdık (yapay zekâ oturumunda) | Birkaç cümle kaynağın söylediğinden farklıydı; cam kırılması uyarısı 16 kırılmanın yalnız 4'ünü bulmuştu | Cümleler düzeltildi; cam kırılması uyarısı "gelecek çalışma" oldu |
| 26 Ara | Katılım ve veli formlarını kişisel veri kurallarıyla karşılaştırdık (yapay zekâ oturumunda) | Bilgilendirme ile izin aynı imzadaydı; veri sorumlusu, hukuki sebep ve hakların bir bölümü yoktu | İki bölüm ve iki ayrı imza yapıldı, imzalı formdan katılımcı kodu çıkarıldı; veri sorumlusunu ve hukuki sebebi okul yazacak. Form henüz kullanılmadı |
| 27 Ara | Raporu ham sonuç dosyalarıyla yeniden karşılaştırdık (yapay zekâ oturumunda) | Kadraj koçunun 115 hatasından 51'i yanlış yöndü, rapor "neredeyse tamamı ipucu yok" diyordu; konfor sonucunun varsayımlara duyarlı olduğu yazılmamıştı (sert dokuda 37/45, sıkı kayışta 3/45) | Cümleler düzeltildi, iki sayı rapora ve sayı özetine eklendi |
| ⟦tarih⟧ | ⟦Baskı ve montaj⟧ | ⟦…⟧ | ⟦…⟧ |
| ⟦tarih⟧ | ⟦Deney A / B / C⟧ | ⟦…⟧ | ⟦…⟧ |
